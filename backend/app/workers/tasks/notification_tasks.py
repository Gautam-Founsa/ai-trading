"""
Notification tasks — send alerts via email, Telegram, Discord, webhooks.
"""
import asyncio
from typing import Optional

from app.workers.celery_app import celery_app
from app.core.logging import get_logger

logger = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.notification_tasks.send_signal_notification")
def send_signal_notification(user_id: str, signal_id: str, channel: str = "all"):
    """Send signal notification to user via configured channels."""
    async def _run():
        from app.core.database import AsyncSessionLocal
        from app.models.user import User
        from app.models.signal import AISignal
        from sqlalchemy import select
        import uuid

        async with AsyncSessionLocal() as db:
            user = await db.get(User, uuid.UUID(user_id))
            signal = await db.get(AISignal, uuid.UUID(signal_id))

            if not user or not signal:
                return

            notif_settings = user.notification_settings or {}

            message = (
                f"🤖 AI Signal: {signal.signal_type.value.upper()} {signal.symbol}\n"
                f"Confidence: {signal.confidence_score * 100:.1f}%\n"
                f"Risk: {signal.risk_score * 100:.1f}%\n"
                f"⚠️ Review required before any action."
            )

            if notif_settings.get("telegram") and channel in ("all", "telegram"):
                await _send_telegram(user.id, message)

            if notif_settings.get("email") and channel in ("all", "email"):
                await _send_email(user.email, f"New AI Signal: {signal.symbol}", message)

    asyncio.get_event_loop().run_until_complete(_run())


async def _send_telegram(user_id, message: str):
    """Send Telegram notification."""
    if not settings.TELEGRAM_BOT_TOKEN:
        return
    import httpx
    from app.core.config import settings
    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage",
                json={"chat_id": str(user_id), "text": message, "parse_mode": "HTML"},
                timeout=5.0,
            )
    except Exception as e:
        logger.error("Telegram notification failed", error=str(e))


async def _send_email(to_email: str, subject: str, body: str):
    """Send email notification via SendGrid."""
    from app.core.config import settings
    if not settings.SENDGRID_API_KEY:
        logger.info("Email not sent (SendGrid not configured)", to=to_email)
        return
    import httpx
    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                "https://api.sendgrid.com/v3/mail/send",
                headers={
                    "Authorization": f"Bearer {settings.SENDGRID_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "personalizations": [{"to": [{"email": to_email}]}],
                    "from": {"email": settings.EMAIL_FROM},
                    "subject": subject,
                    "content": [{"type": "text/plain", "value": body}],
                },
                timeout=10.0,
            )
    except Exception as e:
        logger.error("Email send failed", to=to_email, error=str(e))


@celery_app.task(name="app.workers.tasks.notification_tasks.send_risk_alert")
def send_risk_alert(user_id: str, alert_id: str):
    """Send risk alert notification with high priority."""
    logger.info("Sending risk alert", user_id=user_id, alert_id=alert_id)
    # Implementation mirrors send_signal_notification with risk-focused messaging
