"""Subscription management background tasks."""
import asyncio
from app.workers.celery_app import celery_app
from app.core.logging import get_logger

logger = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.subscription_tasks.send_daily_usage_reports")
def send_daily_usage_reports():
    """Send daily usage summary emails to Pro/Elite users."""
    logger.info("Sending daily usage reports")


@celery_app.task(name="app.workers.tasks.subscription_tasks.check_trial_expirations")
def check_trial_expirations():
    """Check and notify users whose trials are expiring soon."""
    async def _run():
        from app.core.database import AsyncSessionLocal
        from app.models.subscription import Subscription, SubscriptionStatus
        from sqlalchemy import select, and_
        from datetime import datetime, timezone, timedelta

        async with AsyncSessionLocal() as db:
            trial_end_threshold = datetime.now(timezone.utc) + timedelta(days=3)
            result = await db.execute(
                select(Subscription).where(
                    and_(
                        Subscription.status == SubscriptionStatus.TRIALING,
                        Subscription.trial_end <= trial_end_threshold,
                    )
                )
            )
            expiring = result.scalars().all()
            logger.info("Trial expirations found", count=len(expiring))

    asyncio.get_event_loop().run_until_complete(_run())
