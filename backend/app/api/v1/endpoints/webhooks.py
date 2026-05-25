"""
Webhook endpoints for Stripe and outbound webhooks.
Handles Stripe billing events to update subscription state.
"""
import stripe
from fastapi import APIRouter, Header, HTTPException, Request, status

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.logging import get_logger
from app.models.subscription import (
    Subscription, SubscriptionStatus, SubscriptionTier, UsageRecord
)
from app.api.v1.endpoints.subscriptions import TIER_FEATURES
from sqlalchemy import select

logger = get_logger(__name__)
router = APIRouter()

stripe.api_key = settings.STRIPE_SECRET_KEY


@router.post("/stripe", include_in_schema=False)
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias="stripe-signature"),
):
    """
    Stripe webhook handler.
    Processes billing events to update subscription status and features.
    """
    payload = await request.body()

    try:
        event = stripe.Webhook.construct_event(
            payload, stripe_signature, settings.STRIPE_WEBHOOK_SECRET
        )
    except stripe.error.SignatureVerificationError:
        logger.warning("Invalid Stripe webhook signature")
        raise HTTPException(status_code=400, detail="Invalid signature")
    except Exception as e:
        logger.error("Stripe webhook error", error=str(e))
        raise HTTPException(status_code=400, detail="Webhook error")

    async with AsyncSessionLocal() as db:
        try:
            await _handle_stripe_event(event, db)
            await db.commit()
        except Exception as e:
            await db.rollback()
            logger.error("Failed to process Stripe event", event_type=event["type"], error=str(e))
            raise HTTPException(status_code=500, detail="Failed to process event")

    return {"received": True}


async def _handle_stripe_event(event: dict, db):
    """Route Stripe events to appropriate handlers."""
    event_type = event["type"]
    data = event["data"]["object"]

    logger.info("Processing Stripe event", event_type=event_type)

    if event_type == "checkout.session.completed":
        await _handle_checkout_completed(data, db)
    elif event_type == "customer.subscription.updated":
        await _handle_subscription_updated(data, db)
    elif event_type == "customer.subscription.deleted":
        await _handle_subscription_deleted(data, db)
    elif event_type == "invoice.payment_succeeded":
        await _handle_payment_succeeded(data, db)
    elif event_type == "invoice.payment_failed":
        await _handle_payment_failed(data, db)


async def _handle_checkout_completed(session: dict, db):
    user_id = session.get("metadata", {}).get("user_id")
    tier_str = session.get("metadata", {}).get("tier")

    if not user_id or not tier_str:
        return

    tier = SubscriptionTier(tier_str)
    features = TIER_FEATURES[tier]

    result = await db.execute(
        select(Subscription).where(Subscription.user_id == user_id)
    )
    subscription = result.scalar_one_or_none()

    if not subscription:
        logger.error("Subscription not found for user", user_id=user_id)
        return

    stripe_sub_id = session.get("subscription")
    stripe_customer_id = session.get("customer")

    subscription.tier = tier
    subscription.status = SubscriptionStatus.ACTIVE
    subscription.stripe_subscription_id = stripe_sub_id
    subscription.stripe_customer_id = stripe_customer_id

    # Apply feature flags
    for key, value in features.items():
        if key != "price_id" and hasattr(subscription, key):
            setattr(subscription, key, value)

    logger.info("Subscription activated", user_id=user_id, tier=tier_str)


async def _handle_subscription_updated(stripe_sub: dict, db):
    sub_id = stripe_sub.get("id")
    result = await db.execute(
        select(Subscription).where(Subscription.stripe_subscription_id == sub_id)
    )
    subscription = result.scalar_one_or_none()
    if not subscription:
        return

    status_map = {
        "active": SubscriptionStatus.ACTIVE,
        "trialing": SubscriptionStatus.TRIALING,
        "past_due": SubscriptionStatus.PAST_DUE,
        "canceled": SubscriptionStatus.CANCELED,
        "paused": SubscriptionStatus.PAUSED,
        "incomplete": SubscriptionStatus.INCOMPLETE,
    }
    new_status = status_map.get(stripe_sub.get("status"), SubscriptionStatus.ACTIVE)
    subscription.status = new_status

    from datetime import datetime, timezone
    if stripe_sub.get("current_period_start"):
        subscription.current_period_start = datetime.fromtimestamp(
            stripe_sub["current_period_start"], tz=timezone.utc
        )
    if stripe_sub.get("current_period_end"):
        subscription.current_period_end = datetime.fromtimestamp(
            stripe_sub["current_period_end"], tz=timezone.utc
        )


async def _handle_subscription_deleted(stripe_sub: dict, db):
    sub_id = stripe_sub.get("id")
    result = await db.execute(
        select(Subscription).where(Subscription.stripe_subscription_id == sub_id)
    )
    subscription = result.scalar_one_or_none()
    if not subscription:
        return

    # Downgrade to free
    subscription.tier = SubscriptionTier.FREE
    subscription.status = SubscriptionStatus.CANCELED

    free_features = TIER_FEATURES[SubscriptionTier.FREE]
    for key, value in free_features.items():
        if key != "price_id" and hasattr(subscription, key):
            setattr(subscription, key, value)

    logger.info("Subscription cancelled, downgraded to free",
                stripe_sub_id=sub_id)


async def _handle_payment_succeeded(invoice: dict, db):
    logger.info("Payment succeeded", invoice_id=invoice.get("id"))


async def _handle_payment_failed(invoice: dict, db):
    logger.warning("Payment failed", invoice_id=invoice.get("id"))
    sub_id = invoice.get("subscription")
    result = await db.execute(
        select(Subscription).where(Subscription.stripe_subscription_id == sub_id)
    )
    subscription = result.scalar_one_or_none()
    if subscription:
        subscription.status = SubscriptionStatus.PAST_DUE
