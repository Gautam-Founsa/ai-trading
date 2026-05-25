"""
API rate limiting middleware using Redis sliding window.
Different limits per subscription tier.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.logging import get_logger
from app.core.redis_client import get_redis, RateLimiter

logger = get_logger(__name__)

# Default rate limits (requests per hour)
DEFAULT_LIMITS = {
    "free": 100,
    "pro": 1000,
    "elite": 10000,
    "anonymous": 20,
}

# Paths exempt from rate limiting
EXEMPT_PATHS = {"/health", "/metrics", "/api/v1/webhooks/stripe"}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-backed API rate limiting."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        if path in EXEMPT_PATHS:
            return await call_next(request)

        redis = await get_redis()
        limiter = RateLimiter(redis)

        # Identify caller — use user ID if authenticated, else IP
        client_id = request.client.host if request.client else "unknown"
        tier = getattr(request.state, "subscription_tier", "anonymous")
        limit = DEFAULT_LIMITS.get(tier, DEFAULT_LIMITS["anonymous"])

        identifier = f"{tier}:{client_id}"
        allowed, count, remaining = await limiter.is_allowed(
            identifier, limit=limit, window_seconds=3600
        )

        if not allowed:
            logger.warning(
                "Rate limit exceeded",
                client=client_id,
                tier=tier,
                count=count,
                limit=limit,
            )
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please upgrade your plan or try again later.",
                    "limit": limit,
                    "current": count,
                    "retry_after": "3600",
                },
                headers={
                    "Retry-After": "3600",
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
