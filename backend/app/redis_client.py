"""Pooled async Redis client and FastAPI dependency.

Mentor note:
Centralizing Redis access behind `get_redis()` makes it trivial to swap in
`FakeRedis` during tests via `app.dependency_overrides[get_redis]`.
"""

from collections.abc import AsyncGenerator
from typing import Optional

import redis.asyncio as aioredis

from app.config import get_settings

_redis_pool: Optional[aioredis.Redis] = None


def get_redis_pool() -> aioredis.Redis:
    """Return singleton pooled async Redis client."""
    global _redis_pool
    if _redis_pool is None:
        settings = get_settings()
        _redis_pool = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_pool


async def get_redis() -> AsyncGenerator[aioredis.Redis, None]:
    """FastAPI dependency returning the shared async Redis client."""
    yield get_redis_pool()


async def close_redis_pool() -> None:
    """Close Redis connection pool cleanly on application shutdown."""
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.aclose()
        _redis_pool = None
