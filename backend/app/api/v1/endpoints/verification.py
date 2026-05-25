"""
Human-in-the-Loop verification endpoints.
The central gate that prevents any automated trading.
Users MUST explicitly approve before any trade execution.
"""
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload

from app.api.v1.deps import CurrentUser, DBSession
from app.core.config import settings
from app.core.logging import get_logger
from app.core.redis_client import get_redis, PubSubManager
from app.core.security import verify_mfa_token, decrypt_value
from app.models.signal import AISignal, SignalStatus
from app.models.user import User, AuditLog
from app.models.verification import TradeVerification, VerificationStatus, ExecutionMode

logger = get_logger(__name__)
router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────
class ApproveSignalRequest(BaseModel):
    """
    User explicitly approves a signal.
    Risk and disclaimer acknowledgements are REQUIRED.
    """
    risk_acknowledged: bool
    disclaimer_acknowledged: bool
    decision_reason: Optional[str] = None

    # Optional user overrides
    override_entry_price: Optional[float] = None
    override_stop_loss: Optional[float] = None
    override_take_profit: Optional[float] = None
    override_position_size: Optional[float] = None
    override_risk_level: Optional[str] = None
    override_notes: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "risk_acknowledged": True,
                "disclaimer_acknowledged": True,
                "decision_reason": "Agree with the analysis. Good risk/reward setup.",
            }
        }


class RejectSignalRequest(BaseModel):
    decision_reason: Optional[str] = None


class RequestExecutionRequest(BaseModel):
    """
    User explicitly requests broker execution.
    Requires MFA verification.
    NEVER automatic — always explicit user intent.
    """
    mfa_token: str
    broker_name: str
    position_size: Optional[float] = None
    notes: Optional[str] = None


class VerificationResponse(BaseModel):
    id: str
    signal_id: str
    status: str
    execution_mode: str
    risk_acknowledged: bool
    disclaimer_acknowledged: bool
    execution_requested: bool
    broker_order_id: Optional[str]
    decided_at: Optional[datetime]
    decision_reason: Optional[str]
    expires_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Endpoints ────────────────────────────────────────────────────

@router.get("/pending", response_model=List[VerificationResponse])
async def list_pending_verifications(
    current_user: CurrentUser,
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """List all pending signals awaiting human verification."""
    result = await db.execute(
        select(TradeVerification)
        .where(
            and_(
                TradeVerification.user_id == current_user.id,
                TradeVerification.status == VerificationStatus.PENDING,
            )
        )
        .order_by(TradeVerification.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return result.scalars().all()


@router.get("/{verification_id}", response_model=VerificationResponse)
async def get_verification(
    verification_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    """Get details of a specific verification request."""
    result = await db.execute(
        select(TradeVerification).where(
            and_(
                TradeVerification.id == verification_id,
                TradeVerification.user_id == current_user.id,
            )
        )
    )
    verification = result.scalar_one_or_none()
    if not verification:
        raise HTTPException(status_code=404, detail="Verification not found.")
    return verification


@router.post("/{verification_id}/approve", response_model=VerificationResponse)
async def approve_signal(
    verification_id: uuid.UUID,
    request: ApproveSignalRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """
    Human approves an AI signal.
    
    ⚠️ You MUST acknowledge:
    - risk_acknowledged: You understand trading involves risk of loss
    - disclaimer_acknowledged: This is AI analysis, not financial advice
    
    Approval does NOT execute a trade — it only marks your intent.
    You must separately request execution if desired.
    """
    if not request.risk_acknowledged or not request.disclaimer_acknowledged:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "You must acknowledge risk and disclaimer to approve a signal. "
                "Set risk_acknowledged=true and disclaimer_acknowledged=true."
            ),
        )

    result = await db.execute(
        select(TradeVerification).where(
            and_(
                TradeVerification.id == verification_id,
                TradeVerification.user_id == current_user.id,
                TradeVerification.status == VerificationStatus.PENDING,
            )
        )
    )
    verification = result.scalar_one_or_none()
    if not verification:
        raise HTTPException(
            status_code=404,
            detail="Verification not found or already processed.",
        )

    # Check expiry
    if verification.expires_at and datetime.now(timezone.utc) > verification.expires_at:
        verification.status = VerificationStatus.EXPIRED
        await db.commit()
        raise HTTPException(status_code=400, detail="Verification has expired.")

    # Apply overrides
    verification.status = VerificationStatus.APPROVED
    verification.risk_acknowledged = True
    verification.disclaimer_acknowledged = True
    verification.acknowledged_at = datetime.now(timezone.utc)
    verification.decided_at = datetime.now(timezone.utc)
    verification.decision_reason = request.decision_reason

    if request.override_entry_price:
        verification.override_entry_price = request.override_entry_price
        verification.status = VerificationStatus.MODIFIED
    if request.override_stop_loss:
        verification.override_stop_loss = request.override_stop_loss
    if request.override_take_profit:
        verification.override_take_profit = request.override_take_profit
    if request.override_position_size:
        verification.override_position_size = request.override_position_size
    if request.override_risk_level:
        verification.override_risk_level = request.override_risk_level
    if request.override_notes:
        verification.override_notes = request.override_notes

    # Update signal status
    sig_result = await db.execute(
        select(AISignal).where(AISignal.id == verification.signal_id)
    )
    signal = sig_result.scalar_one_or_none()
    if signal:
        signal.status = SignalStatus.APPROVED
        signal.reviewed_by = current_user.id
        signal.reviewed_at = datetime.now(timezone.utc)

    # Audit
    audit = AuditLog(
        user_id=current_user.id,
        action="verification.approved",
        resource_type="verification",
        resource_id=str(verification_id),
        details={
            "signal_id": str(verification.signal_id),
            "has_overrides": any([
                request.override_entry_price,
                request.override_stop_loss,
                request.override_take_profit,
            ]),
        },
        success=True,
        risk_level="medium",
    )
    db.add(audit)
    await db.commit()
    await db.refresh(verification)

    # Notify via WebSocket
    redis = await get_redis()
    pubsub = PubSubManager(redis)
    await pubsub.publish(
        f"verifications:{current_user.id}",
        {"event": "signal_approved", "verification_id": str(verification_id)},
    )

    logger.info(
        "Signal approved by user",
        user_id=str(current_user.id),
        verification_id=str(verification_id),
    )

    return verification


@router.post("/{verification_id}/reject", response_model=VerificationResponse)
async def reject_signal(
    verification_id: uuid.UUID,
    request: RejectSignalRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """Human rejects an AI signal."""
    result = await db.execute(
        select(TradeVerification).where(
            and_(
                TradeVerification.id == verification_id,
                TradeVerification.user_id == current_user.id,
                TradeVerification.status == VerificationStatus.PENDING,
            )
        )
    )
    verification = result.scalar_one_or_none()
    if not verification:
        raise HTTPException(status_code=404, detail="Verification not found or already processed.")

    verification.status = VerificationStatus.REJECTED
    verification.decided_at = datetime.now(timezone.utc)
    verification.decision_reason = request.decision_reason

    sig_result = await db.execute(
        select(AISignal).where(AISignal.id == verification.signal_id)
    )
    signal = sig_result.scalar_one_or_none()
    if signal:
        signal.status = SignalStatus.REJECTED

    audit = AuditLog(
        user_id=current_user.id,
        action="verification.rejected",
        resource_type="verification",
        resource_id=str(verification_id),
        success=True,
        risk_level="low",
    )
    db.add(audit)
    await db.commit()
    await db.refresh(verification)

    return verification


@router.post("/{verification_id}/execute")
async def request_execution(
    verification_id: uuid.UUID,
    request: RequestExecutionRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """
    Request broker execution for an approved signal.
    
    ⚠️ IMPORTANT:
    - This is OPTIONAL — you can always execute manually.
    - Requires MFA verification for security.
    - Auto-execution is NEVER enabled by default.
    - Platform does NOT guarantee execution price or success.
    """
    if not settings.ENABLE_BROKER_EXECUTION:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Broker execution is not currently available. "
                "Please execute the trade manually through your broker."
            ),
        )

    result = await db.execute(
        select(TradeVerification).where(
            and_(
                TradeVerification.id == verification_id,
                TradeVerification.user_id == current_user.id,
            )
        )
    )
    verification = result.scalar_one_or_none()
    if not verification:
        raise HTTPException(status_code=404, detail="Verification not found.")

    if not verification.can_execute:
        raise HTTPException(
            status_code=400,
            detail="Signal must be approved with all acknowledgements before execution.",
        )

    # MFA verification required for execution
    if not current_user.mfa_enabled:
        raise HTTPException(
            status_code=400,
            detail="MFA must be enabled to request trade execution.",
        )

    from app.core.security import decrypt_value, verify_mfa_token
    secret = decrypt_value(current_user.mfa_secret_encrypted)
    if not verify_mfa_token(secret, request.mfa_token):
        raise HTTPException(status_code=401, detail="Invalid MFA token.")

    verification.execution_requested = True
    verification.mfa_verified = True
    verification.broker_name = request.broker_name

    audit = AuditLog(
        user_id=current_user.id,
        action="verification.execution_requested",
        resource_type="verification",
        resource_id=str(verification_id),
        details={"broker": request.broker_name},
        success=True,
        risk_level="high",
    )
    db.add(audit)
    await db.commit()

    # TODO: Queue broker execution via Celery task

    return {
        "message": "Execution request submitted. Check your broker account for order status.",
        "verification_id": str(verification_id),
        "broker": request.broker_name,
        "disclaimer": "Platform is not responsible for execution prices or broker failures.",
    }
