"""
AI Signal endpoints — generate, list, retrieve, and manage trading signals.
All signals require human verification before action.
"""
import uuid
from datetime import datetime, timezone, timedelta
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import (
    CurrentUser, DBSession, CurrentSubscription,
    require_tier,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.core.redis_client import get_redis, CacheManager, PubSubManager
from app.models.signal import AISignal, SignalStatus, SignalType, SignalTimeframe
from app.models.subscription import SubscriptionTier, Subscription, UsageRecord
from app.models.verification import TradeVerification, VerificationStatus
from app.services.ai_engine import AIEngineService

logger = get_logger(__name__)
router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────
class GenerateSignalRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=20, example="BTC/USDT")
    timeframe: SignalTimeframe = SignalTimeframe.D1
    asset_class: str = Field("crypto", example="crypto")
    include_sentiment: bool = True
    include_external_factors: bool = True


class SignalResponse(BaseModel):
    id: str
    symbol: str
    signal_type: str
    status: str
    confidence_score: float
    risk_score: float
    sentiment_score: Optional[float]
    technical_score: Optional[float]
    overall_score: Optional[float]
    entry_price: Optional[float]
    stop_loss: Optional[float]
    take_profit_1: Optional[float]
    take_profit_2: Optional[float]
    risk_reward_ratio: Optional[float]
    explanation_summary: str
    technical_reasons: Optional[dict]
    sentiment_reasons: Optional[dict]
    risk_factors: Optional[dict]
    external_factors: Optional[dict]
    indicators_used: Optional[dict]
    market_regime: Optional[str]
    volatility_level: Optional[str]
    timeframe: str
    valid_until: Optional[datetime]
    is_fake_signal: bool
    disclaimer: str
    created_at: datetime

    class Config:
        from_attributes = True


class SignalListResponse(BaseModel):
    signals: List[SignalResponse]
    total: int
    page: int
    page_size: int
    disclaimer: str = (
        "AI-generated analysis only. Not financial advice. "
        "All trading involves substantial risk of loss."
    )


# ── Endpoints ────────────────────────────────────────────────────

@router.post("/generate", response_model=SignalResponse, status_code=status.HTTP_201_CREATED)
async def generate_signal(
    request: GenerateSignalRequest,
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    subscription: CurrentSubscription,
    db: DBSession,
):
    """
    Generate an AI trading signal for a symbol.
    
    The AI analyzes technical indicators, sentiment, and external factors
    to produce an explainable signal. REQUIRES human verification before
    any trade action.
    
    **This is AI-generated analysis only — not financial advice.**
    """
    # ── Usage limit check ─────────────────────────────────
    redis = await get_redis()
    cache = CacheManager(redis)

    usage_key = f"signals_daily:{current_user.id}:{datetime.now(timezone.utc).date()}"
    daily_count = await cache.get(usage_key) or 0

    limit = settings.SIGNALS_LIMIT_FREE
    if subscription.tier == SubscriptionTier.PRO:
        limit = settings.SIGNALS_LIMIT_PRO
    elif subscription.tier == SubscriptionTier.ELITE:
        limit = settings.SIGNALS_LIMIT_ELITE

    if int(daily_count) >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily signal limit ({limit}) reached. Upgrade your plan for more signals.",
        )

    # ── Check sentiment feature gate ──────────────────────
    if request.include_sentiment and not subscription.has_sentiment_analysis:
        request.include_sentiment = False  # Gracefully degrade, don't error

    # ── AI Engine call ─────────────────────────────────────
    ai_service = AIEngineService()
    ai_result = await ai_service.analyze_symbol(
        symbol=request.symbol.upper(),
        timeframe=request.timeframe,
        asset_class=request.asset_class,
        include_sentiment=request.include_sentiment,
        include_external_factors=request.include_external_factors,
        user_risk_tolerance=current_user.risk_tolerance,
    )

    # ── Create signal record ───────────────────────────────
    signal = AISignal(
        user_id=current_user.id,
        symbol=request.symbol.upper(),
        asset_class=request.asset_class,
        signal_type=ai_result["signal_type"],
        timeframe=request.timeframe,
        status=SignalStatus.PENDING_REVIEW,
        entry_price=ai_result.get("entry_price"),
        stop_loss=ai_result.get("stop_loss"),
        take_profit_1=ai_result.get("take_profit_1"),
        take_profit_2=ai_result.get("take_profit_2"),
        take_profit_3=ai_result.get("take_profit_3"),
        risk_reward_ratio=ai_result.get("risk_reward_ratio"),
        confidence_score=ai_result["confidence_score"],
        risk_score=ai_result["risk_score"],
        sentiment_score=ai_result.get("sentiment_score"),
        technical_score=ai_result.get("technical_score"),
        fundamental_score=ai_result.get("fundamental_score"),
        overall_score=ai_result.get("overall_score"),
        explanation_summary=ai_result["explanation_summary"],
        technical_reasons=ai_result.get("technical_reasons"),
        sentiment_reasons=ai_result.get("sentiment_reasons"),
        risk_factors=ai_result.get("risk_factors"),
        external_factors=ai_result.get("external_factors"),
        indicators_used=ai_result.get("indicators_used"),
        shap_values=ai_result.get("shap_values"),
        feature_importance=ai_result.get("feature_importance"),
        market_regime=ai_result.get("market_regime"),
        volatility_level=ai_result.get("volatility_level"),
        market_conditions=ai_result.get("market_conditions"),
        is_fake_signal=ai_result.get("is_fake_signal", False),
        fake_signal_score=ai_result.get("fake_signal_score"),
        model_version=ai_result.get("model_version"),
        valid_until=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db.add(signal)

    # Create verification record (mandatory)
    verification = TradeVerification(
        user_id=current_user.id,
        signal_id=signal.id,
        status=VerificationStatus.PENDING,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db.add(verification)

    # Track usage
    usage = UsageRecord(
        subscription_id=subscription.id,
        feature="signal_generation",
        quantity=1,
    )
    db.add(usage)

    await db.commit()
    await db.refresh(signal)

    # Update daily counter
    await cache.increment(usage_key, ttl=86400)

    # Publish to real-time channel
    pubsub = PubSubManager(redis)
    await pubsub.publish(
        f"signals:{current_user.id}",
        {
            "event": "signal_generated",
            "signal_id": str(signal.id),
            "symbol": signal.symbol,
            "type": signal.signal_type.value,
            "confidence": signal.confidence_score,
        },
    )

    logger.info(
        "Signal generated",
        user_id=str(current_user.id),
        symbol=signal.symbol,
        type=signal.signal_type.value,
        confidence=signal.confidence_score,
    )

    return signal


@router.get("/", response_model=SignalListResponse)
async def list_signals(
    current_user: CurrentUser,
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    symbol: Optional[str] = Query(None),
    signal_type: Optional[SignalType] = Query(None),
    status_filter: Optional[SignalStatus] = Query(None, alias="status"),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
):
    """List AI signals for the current user."""
    filters = [AISignal.user_id == current_user.id]
    if symbol:
        filters.append(AISignal.symbol == symbol.upper())
    if signal_type:
        filters.append(AISignal.signal_type == signal_type)
    if status_filter:
        filters.append(AISignal.status == status_filter)
    if min_confidence is not None:
        filters.append(AISignal.confidence_score >= min_confidence)

    count_result = await db.execute(
        select(func.count()).select_from(AISignal).where(and_(*filters))
    )
    total = count_result.scalar()

    result = await db.execute(
        select(AISignal)
        .where(and_(*filters))
        .order_by(AISignal.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    signals = result.scalars().all()

    return SignalListResponse(
        signals=signals,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{signal_id}", response_model=SignalResponse)
async def get_signal(
    signal_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    """Get a specific signal with full explainability details."""
    result = await db.execute(
        select(AISignal).where(
            AISignal.id == signal_id,
            AISignal.user_id == current_user.id,
        )
    )
    signal = result.scalar_one_or_none()
    if not signal:
        raise HTTPException(status_code=404, detail="Signal not found.")
    return signal


@router.delete("/{signal_id}")
async def cancel_signal(
    signal_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    """Cancel a pending signal."""
    result = await db.execute(
        select(AISignal).where(
            AISignal.id == signal_id,
            AISignal.user_id == current_user.id,
            AISignal.status == SignalStatus.PENDING_REVIEW,
        )
    )
    signal = result.scalar_one_or_none()
    if not signal:
        raise HTTPException(status_code=404, detail="Signal not found or cannot be cancelled.")

    signal.status = SignalStatus.CANCELLED
    await db.commit()
    return {"message": "Signal cancelled."}
