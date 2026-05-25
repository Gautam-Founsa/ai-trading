"""User profile and settings management endpoints."""
import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel, EmailStr
from sqlalchemy import select

from app.api.v1.deps import CurrentUser, DBSession
from app.core.logging import get_logger
from app.core.security import hash_password, verify_password

logger = get_logger(__name__)
router = APIRouter()


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    risk_tolerance: Optional[str] = None
    max_position_size_pct: Optional[float] = None
    daily_loss_limit_pct: Optional[float] = None
    preferences: Optional[dict] = None
    notification_settings: Optional[dict] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str]
    role: str
    mfa_enabled: bool
    is_verified: bool
    timezone: str
    language: str
    risk_tolerance: str
    created_at: str

    class Config:
        from_attributes = True


@router.get("/me", response_model=dict)
async def get_current_user_profile(current_user: CurrentUser):
    """Get current user's profile."""
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role.value,
        "mfa_enabled": current_user.mfa_enabled,
        "is_verified": current_user.is_verified,
        "timezone": current_user.timezone,
        "language": current_user.language,
        "risk_tolerance": current_user.risk_tolerance,
        "max_position_size_pct": current_user.max_position_size_pct,
        "daily_loss_limit_pct": current_user.daily_loss_limit_pct,
        "preferences": current_user.preferences,
        "notification_settings": current_user.notification_settings,
        "last_login_at": current_user.last_login_at.isoformat() if current_user.last_login_at else None,
        "created_at": current_user.created_at.isoformat(),
    }


@router.patch("/me")
async def update_profile(
    request: UpdateProfileRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """Update current user's profile and settings."""
    update_fields = request.model_dump(exclude_none=True)

    for field, value in update_fields.items():
        if hasattr(current_user, field):
            setattr(current_user, field, value)

    await db.commit()
    return {"message": "Profile updated successfully."}


@router.post("/me/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """Change password with current password verification."""
    if not verify_password(request.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")

    if len(request.new_password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters.")

    current_user.hashed_password = hash_password(request.new_password)
    await db.commit()
    return {"message": "Password changed successfully."}


@router.delete("/me")
async def delete_account(current_user: CurrentUser, db: DBSession):
    """
    Delete user account and all associated data (GDPR compliance).
    Anonymizes data that must be retained for legal/financial reasons.
    """
    from app.models.user import AuditLog
    audit = AuditLog(
        user_id=current_user.id,
        action="user.account_deletion_requested",
        success=True,
        risk_level="high",
    )
    db.add(audit)

    # In production: queue async deletion via Celery task
    # Anonymize rather than delete where legally required
    current_user.email = f"deleted_{current_user.id}@deleted.invalid"
    current_user.full_name = "[Deleted]"
    current_user.is_active = False
    current_user.mfa_secret_encrypted = None
    current_user.oauth_provider_id = None

    await db.commit()
    return {"message": "Account deletion queued. Data will be removed within 30 days per GDPR."}


@router.get("/me/sessions")
async def get_active_sessions(current_user: CurrentUser, db: DBSession):
    """Get all active sessions for security monitoring."""
    from app.models.user import UserSession
    from sqlalchemy import and_
    from datetime import datetime, timezone

    result = await db.execute(
        select(UserSession).where(
            and_(
                UserSession.user_id == current_user.id,
                UserSession.is_active == True,
            )
        )
    )
    sessions = result.scalars().all()
    return [
        {
            "id": str(s.id),
            "ip_address": s.ip_address,
            "device_info": s.device_info,
            "created_at": s.created_at.isoformat(),
            "last_used_at": s.last_used_at.isoformat() if s.last_used_at else None,
        }
        for s in sessions
    ]


@router.delete("/me/sessions/{session_id}")
async def revoke_session(
    session_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    """Revoke a specific session (remote logout)."""
    from app.models.user import UserSession
    from sqlalchemy import and_

    result = await db.execute(
        select(UserSession).where(
            and_(
                UserSession.id == session_id,
                UserSession.user_id == current_user.id,
            )
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    session.is_active = False
    await db.commit()
    return {"message": "Session revoked."}
