"""
Subscription management endpoints with Stripe integration.
Handles plan upgrades, downgrades, billing, and usage metering.
"""
import stripe
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, Header, status
from pydantic import BaseModel
from sqlalchemy import select

from app.api.v1.deps import CurrentUser, DBSession
from app.core.config import settings
from app.core.logging import get_logger
from app.models.subscription import (
    Subscription, SubscriptionTier, SubscriptionStatus, UsageRecord
)
from app.models.user import AuditLog

logger = get_logger(__name__)
router = APIRouter()

stripe.api_key = settings.STRIPE_SECRET_KEY

TIER_FEATURES = {
    SubscriptionTier.FREE: {
        "signals_limit_daily": 5,
        "api_calls_limit_hourly": 100,
        "scans_limit_daily": 10,
        "has_realtime_data": False,
        "has_sentiment_analysis": False,
        "has_advanced_ai": False,
        "has_portfolio_ai": False,
        "has_api_access": False,
        "has_webhooks": False,
        "has_broker_integration": False,
        "has_priority_alerts": False,
        "price_id": settings.STRIPE_FREE_PRICE_ID,
    },
    SubscriptionTier.PRO: {
        "signals_limit_daily": 50,
        "api_calls_limit_hourly": 1000,
        "scans_limit_daily": 100,
        "has_realtime_data": True,
        "has_sentiment_analysis": True,
        "has_advanced_ai": True,
        "has_portfolio_ai": False,
        "has_api_access": False,
        "has_webhooks": False,
        "has_broker_integration": True,
        "has_priority_alerts": True,
        "price_id": settings.STRIPE_PRO_PRICE_ID,
    },
    SubscriptionTier.ELITE: {
        "signals_limit_daily": 999999,
        "api_calls_limit_hourly": 10000,
        "scans_limit_daily": 999999,
        "has_realtime_data": True,
        "has_sentiment_analysis": True,
        "has_advanced_ai": True,
        "has_portfolio_ai": True,
        "has_api_access": True,
        "has_webhooks": True,
        "has_broker_integration": True,
        "has_priority_alerts": True,
        "price_id": settings.STRIPE_ELITE_PRICE_ID,
    },
}


class SubscriptionResponse(BaseModel):
    tier: str
    status: str
    signals_limit_daily: int
    api_calls_limit_hourly: int
    has_realtime_data: bool
    has_sentiment_analysis: bool
    has_advanced_ai: bool
    has_portfolio_ai: bool
    has_api_access: bool
    has_webhooks: bool
    current_period_end: Optional[datetime]
    stripe_subscription_id: Optional[str]

    class Config:
        from_attributes = True


class CheckoutRequest(BaseModel):
    tier: SubscriptionTier
    success_url: str
    cancel_url: str


class PortalRequest(BaseModel):
    return_url: str


@router.get("/current", response_model=SubscriptionResponse)
async def get_current_subscription(
    current_user: CurrentUser,
    db: DBSession,
):
    """Get the current user's subscription details."""
    result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    subscription = result.scalar_one_or_none()
    if not subscription:
        raise HTTPException(status_code=404, detail="No subscription found.")
    return subscription


@router.post("/checkout")
async def create_checkout_session(
    request: CheckoutRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """
    Create a Stripe Checkout session for subscription upgrade.
    Returns a URL to redirect the user to for payment.
    """
    if request.tier == SubscriptionTier.FREE:
        raise HTTPException(status_code=400, detail="Cannot checkout to free tier.")

    features = TIER_FEATURES[request.tier]
    price_id = features["price_id"]

    if not price_id:
        raise HTTPException(
            status_code=503,
            detail="Stripe pricing not configured. Contact support.",
        )

    # Get or create Stripe customer
    result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    subscription = result.scalar_one_or_none()

    customer_id = subscription.stripe_customer_id if subscription else None

    if not customer_id:
        customer = stripe.Customer.create(
            email=current_user.email,
            name=current_user.full_name,
            metadata={"user_id": str(current_user.id)},
        )
        customer_id = customer.id
        if subscription:
            subscription.stripe_customer_id = customer_id
            await db.commit()

    session = stripe.checkout.Session.create(
        customer=customer_id,
        payment_method_types=["card"],
        line_items=[{"price": price_id, "quantity": 1}],
        mode="subscription",
        success_url=request.success_url + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=request.cancel_url,
        metadata={
            "user_id": str(current_user.id),
            "tier": request.tier.value,
        },
        subscription_data={
            "trial_period_days": 14 if request.tier == SubscriptionTier.PRO else None,
        },
    )

    return {"checkout_url": session.url, "session_id": session.id}


@router.post("/portal")
async def create_billing_portal(
    request: PortalRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """Create a Stripe Customer Portal session for billing management."""
    result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    subscription = result.scalar_one_or_none()

    if not subscription or not subscription.stripe_customer_id:
        raise HTTPException(
            status_code=400,
            detail="No Stripe customer found. Please subscribe first.",
        )

    session = stripe.billing_portal.Session.create(
        customer=subscription.stripe_customer_id,
        return_url=request.return_url,
    )

    return {"portal_url": session.url}


@router.get("/usage")
async def get_usage(current_user: CurrentUser, db: DBSession):
    """Get current usage statistics for the user."""
    from sqlalchemy import func
    from datetime import date

    today = date.today()
    result = await db.execute(
        select(
            UsageRecord.feature,
            func.sum(UsageRecord.quantity).label("total"),
        )
        .join(Subscription)
        .where(
            Subscription.user_id == current_user.id,
            func.date(UsageRecord.created_at) == today,
        )
        .group_by(UsageRecord.feature)
    )
    usage = {row.feature: row.total for row in result.all()}

    sub_result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    subscription = sub_result.scalar_one_or_none()

    return {
        "tier": subscription.tier.value if subscription else "free",
        "today": usage,
        "limits": {
            "signals_daily": subscription.signals_limit_daily if subscription else 5,
            "api_calls_hourly": subscription.api_calls_limit_hourly if subscription else 100,
            "scans_daily": subscription.scans_limit_daily if subscription else 10,
        },
    }


@router.post("/cancel")
async def cancel_subscription(
    current_user: CurrentUser,
    db: DBSession,
):
    """Cancel the current subscription at period end."""
    result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
    )
    subscription = result.scalar_one_or_none()

    if not subscription or not subscription.stripe_subscription_id:
        raise HTTPException(status_code=400, detail="No active subscription found.")

    # Cancel at period end (not immediately)
    stripe.Subscription.modify(
        subscription.stripe_subscription_id,
        cancel_at_period_end=True,
    )

    audit = AuditLog(
        user_id=current_user.id,
        action="subscription.cancelled",
        resource_type="subscription",
        resource_id=str(subscription.id),
        success=True,
        risk_level="low",
    )
    db.add(audit)
    await db.commit()

    return {
        "message": "Subscription will be cancelled at end of current billing period.",
        "period_end": subscription.current_period_end,
    }
