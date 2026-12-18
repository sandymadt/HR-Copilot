"""Redis client wrapper with graceful in-memory fallback for local/test runs."""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Optional

from app.config import get_settings

logger = logging.getLogger(__name__)

try:
    import redis  # type: ignore
except ImportError:  # pragma: no cover
    redis = None  # type: ignore


class InMemoryCache:
    """Thread-unsafe lightweight TTL fallback when Redis is unavailable."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[str, Optional[float]]] = {}

    def get(self, key: str) -> Optional[str]:
        item = self._store.get(key)
        if not item:
            return None
        val, expires_at = item
        if expires_at is not None and time.time() > expires_at:
            self._store.pop(key, None)
            return None
        return val

    def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        expires_at = (time.time() + ex) if ex else None
        self._store[key] = (value, expires_at)
        return True

    def delete(self, key: str) -> int:
        return 1 if self._store.pop(key, None) is not None else 0

    def ping(self) -> bool:
        return True


class RedisClient:
    """Unified cache/session helper backed by Redis or InMemoryCache fallback."""

    def __init__(self) -> None:
        settings = get_settings()
        self._fallback = InMemoryCache()
        self._client: Any = None
        if redis is not None:
            try:
                client = redis.Redis.from_url(
                    settings.redis_url,
                    decode_responses=True,
                    socket_connect_timeout=1.5,
                )
                client.ping()
                self._client = client
            except Exception as exc:  # pragma: no cover
                logger.warning("Redis unavailable (%s); using in-memory cache fallback.", exc)
                self._client = None

    @property
    def is_redis_connected(self) -> bool:
        if self._client is None:
            return False
        try:
            return bool(self._client.ping())
        except Exception:
            return False

    def get_json(self, key: str) -> Optional[Any]:
        raw = self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    def set_json(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> bool:
        ttl = ttl_seconds if ttl_seconds is not None else get_settings().redis_ttl_seconds
        return self.set(key, json.dumps(value, default=str), ex=ttl)

    def get(self, key: str) -> Optional[str]:
        if self._client is not None:
            try:
                return self._client.get(key)
            except Exception:
                pass
        return self._fallback.get(key)

    def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        if self._client is not None:
            try:
                return bool(self._client.set(key, value, ex=ex))
            except Exception:
                pass
        return self._fallback.set(key, value, ex=ex)

    def delete(self, key: str) -> int:
        if self._client is not None:
            try:
                return int(self._client.delete(key))
            except Exception:
                pass
        return self._fallback.delete(key)


_redis_client: Optional[RedisClient] = None


def get_redis_client() -> RedisClient:
    """Return singleton RedisClient instance."""
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client
