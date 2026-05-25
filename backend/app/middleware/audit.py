"""
Audit logging middleware — records all sensitive API actions.
Sensitive fields are never logged (scrubbed by logging config).
"""
import time
import uuid
from typing import Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger

logger = get_logger(__name__)

# Paths that require detailed audit logging
AUDIT_PATHS = frozenset({
    "/api/v1/auth/login",
    "/api/v1/auth/logout",
    "/api/v1/auth/register",
    "/api/v1/auth/mfa",
    "/api/v1/verification",
    "/api/v1/subscriptions",
    "/api/v1/admin",
    "/api/v1/api-keys",
})


class AuditMiddleware(BaseHTTPMiddleware):
    """Records audit events for sensitive API operations."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.time()
        request_id = str(uuid.uuid4())

        response = await call_next(request)

        duration_ms = (time.time() - start) * 1000
        path = request.url.path

        # Log all requests at DEBUG, sensitive paths at INFO
        should_audit = any(path.startswith(p) for p in AUDIT_PATHS)
        log_level = "info" if should_audit else "debug"

        getattr(logger, log_level)(
            "API request",
            request_id=request_id,
            method=request.method,
            path=path,
            status_code=response.status_code,
            duration_ms=f"{duration_ms:.2f}",
            ip=request.client.host if request.client else "unknown",
        )

        return response
