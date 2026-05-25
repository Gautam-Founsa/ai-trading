"""
Redis client for caching, pub/sub, rate limiting, and session management.
"""
import json
from typing import Any, Optional, Union

import redis.asyncio as aioredis
from redis.asyncio import Redis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis_client: Optional[Redis] = None


async def get_redis() -> Redis:
    """Get or create the Redis client singleton."""
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            max_connections=50,
        )
    return _redis_client


async def close_redis() -> None:
    """Close the Redis connection."""
    global _redis_client
    if _redis_client:
        await _redis_client.aclose()
        _redis_client = None
        logger.info("Redis connection closed")


class CacheManager:
    """High-level cache operations with automatic serialization."""

    def __init__(self, redis: Redis):
        self.redis = redis

    async def get(self, key: str) -> Optional[Any]:
        value = await self.redis.get(key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        ttl = ttl or settings.REDIS_CACHE_TTL
        serialized = json.dumps(value) if not isinstance(value, str) else value
        return await self.redis.set(key, serialized, ex=ttl)

    async def delete(self, key: str) -> int:
        return await self.redis.delete(key)

    async def exists(self, key: str) -> bool:
        return bool(await self.redis.exists(key))

    async def invalidate_pattern(self, pattern: str) -> int:
        """Delete all keys matching a pattern."""
        keys = await self.redis.keys(pattern)
        if keys:
            return await self.redis.delete(*keys)
        return 0

    async def increment(self, key: str, ttl: Optional[int] = None) -> int:
        """Atomic increment with optional TTL (for rate limiting)."""
        pipe = self.redis.pipeline()
        await pipe.incr(key)
        if ttl:
            await pipe.expire(key, ttl)
        results = await pipe.execute()
        return results[0]


class RateLimiter:
    """Sliding window rate limiter using Redis."""

    def __init__(self, redis: Redis):
        self.redis = redis

    async def is_allowed(
        self,
        identifier: str,
        limit: int,
        window_seconds: int = 3600,
    ) -> tuple[bool, int, int]:
        """
        Check if request is within rate limit.
        Returns: (is_allowed, current_count, remaining)
        """
        key = f"rate_limit:{identifier}"
        pipe = self.redis.pipeline()
        await pipe.incr(key)
        await pipe.ttl(key)
        results = await pipe.execute()

        count = results[0]
        ttl = results[1]

        if ttl == -1:
            await self.redis.expire(key, window_seconds)

        remaining = max(0, limit - count)
        allowed = count <= limit
        return allowed, count, remaining


class PubSubManager:
    """Redis Pub/Sub for real-time event broadcasting."""

    def __init__(self, redis: Redis):
        self.redis = redis

    async def publish(self, channel: str, message: Any) -> int:
        """Publish a message to a channel."""
        data = json.dumps(message) if not isinstance(message, str) else message
        return await self.redis.publish(channel, data)

    async def subscribe(self, *channels: str):
        """Subscribe to channels and return pubsub instance."""
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(*channels)
        return pubsub
