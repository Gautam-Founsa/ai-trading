"""
Structured logging configuration using structlog + loguru.
Ensures NO sensitive data (passwords, tokens, PII) appears in logs.
"""
import logging
import sys
from typing import Any, Dict

import structlog
from loguru import logger as loguru_logger

from app.core.config import settings

# ── Sensitive Field Scrubbing ───────────────────────────────────
SENSITIVE_FIELDS = frozenset({
    "password", "passwd", "secret", "token", "api_key", "apikey",
    "access_token", "refresh_token", "credit_card", "card_number",
    "cvv", "ssn", "social_security", "mfa_secret", "encryption_key",
    "private_key", "authorization", "cookie", "session",
})


def scrub_sensitive_data(
    logger: Any, method: str, event_dict: Dict[str, Any]
) -> Dict[str, Any]:
    """Processor that redacts sensitive fields from log entries."""
    for key in list(event_dict.keys()):
        if any(sensitive in key.lower() for sensitive in SENSITIVE_FIELDS):
            event_dict[key] = "[REDACTED]"
    return event_dict


def add_app_context(
    logger: Any, method: str, event_dict: Dict[str, Any]
) -> Dict[str, Any]:
    """Add application context to all log entries."""
    event_dict["app"] = settings.APP_NAME
    event_dict["env"] = settings.APP_ENV
    event_dict["version"] = settings.APP_VERSION
    return event_dict


# ── Configure structlog ─────────────────────────────────────────
def configure_logging() -> None:
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        scrub_sensitive_data,
        add_app_context,
    ]

    if settings.APP_ENV == "production":
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=shared_processors + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(settings.LOG_LEVEL.upper())

    # Suppress noisy third-party loggers
    for noisy in ["uvicorn.access", "sqlalchemy.engine", "httpx", "httpcore"]:
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a named structured logger."""
    return structlog.get_logger(name)


# Initialize on import
configure_logging()
