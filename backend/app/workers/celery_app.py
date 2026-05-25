"""
Celery application configuration for background task processing.
Workers handle: AI inference, notifications, data ingestion, reporting.
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "ai_trading",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.workers.tasks.ai_tasks",
        "app.workers.tasks.notification_tasks",
        "app.workers.tasks.data_tasks",
        "app.workers.tasks.subscription_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.workers.tasks.ai_tasks.*": {"queue": "ai"},
        "app.workers.tasks.notification_tasks.*": {"queue": "notifications"},
        "app.workers.tasks.data_tasks.*": {"queue": "data"},
        "app.workers.tasks.subscription_tasks.*": {"queue": "subscriptions"},
    },
    # ── Scheduled Tasks ──────────────────────────────────
    beat_schedule={
        # Refresh market scanner every 5 minutes
        "refresh-market-scanner": {
            "task": "app.workers.tasks.data_tasks.refresh_market_scanner",
            "schedule": crontab(minute="*/5"),
        },
        # Update macro indicators every hour
        "update-macro-indicators": {
            "task": "app.workers.tasks.data_tasks.update_macro_indicators",
            "schedule": crontab(minute=0),
        },
        # Expire stale signals every 15 minutes
        "expire-stale-signals": {
            "task": "app.workers.tasks.ai_tasks.expire_stale_signals",
            "schedule": crontab(minute="*/15"),
        },
        # Retrain models daily at 2 AM UTC
        "retrain-models-daily": {
            "task": "app.workers.tasks.ai_tasks.trigger_model_retraining",
            "schedule": crontab(hour=2, minute=0),
        },
        # Send subscription usage reports
        "daily-usage-report": {
            "task": "app.workers.tasks.subscription_tasks.send_daily_usage_reports",
            "schedule": crontab(hour=8, minute=0),
        },
        # Monitor risk alerts
        "risk-monitoring": {
            "task": "app.workers.tasks.ai_tasks.run_risk_monitoring",
            "schedule": crontab(minute="*/10"),
        },
    },
)
