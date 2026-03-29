"""
Redis connection management.

Provides a shared async Redis client that is created on application
startup and closed on shutdown via the FastAPI lifespan context.
"""

import redis.asyncio as aioredis

from app.config import REDIS_URL

# Module-level reference populated by ``init`` / cleared by ``close``.
_client: aioredis.Redis | None = None


async def init() -> aioredis.Redis:
    """Create the async Redis connection pool and return the client."""
    global _client
    _client = aioredis.from_url(REDIS_URL, decode_responses=True)
    return _client


async def close() -> None:
    """Gracefully close the Redis connection pool."""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


def get() -> aioredis.Redis:
    """
    Return the current Redis client.

    Raises RuntimeError if called before ``init()``.
    """
    if _client is None:
        raise RuntimeError("Redis client is not initialized. Call redis_client.init() first.")
    return _client
