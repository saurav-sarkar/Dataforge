"""
DFMiner — Rate Limiter (Redis-backed)
Per-user query execution rate limiting using Redis sliding window.

Key: dfm:ratelimit:{user_id} → counter with 1-hour TTL
Default limit: 120 queries/hour (configurable via DFMINER_RATE_LIMIT_PER_HOUR)

Falls back to in-memory if Redis is unavailable.
"""
import logging
import time
from typing import Any

import redis

from src.core.config import settings

logger = logging.getLogger(__name__)

_PREFIX = "dfm:ratelimit"


def _key(user_id: str) -> str:
    return f"{_PREFIX}:{user_id}"


class RateLimiter:
    """Per-user query rate limiter backed by Redis."""

    def __init__(self):
        self._redis: redis.Redis | None = None
        self._redis_available: bool | None = None
        # In-memory fallback: user_id → list of timestamps
        self._mem: dict[str, list[float]] = {}

    def _get_redis(self) -> redis.Redis | None:
        if self._redis_available is False:
            return None
        if self._redis is not None:
            return self._redis
        try:
            pool = redis.ConnectionPool.from_url(
                settings.redis_cache_url,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            r = redis.Redis(connection_pool=pool)
            r.ping()
            self._redis = r
            self._redis_available = True
            return r
        except Exception as e:
            self._redis_available = False
            logger.warning("Rate limiter Redis unavailable, using in-memory fallback: %s", e)
            return None

    def check(self, user_id: str) -> dict[str, Any]:
        """
        Check if user is within rate limit.

        Returns dict with:
          allowed: bool - whether the request should proceed
          limit: int - max queries per hour
          remaining: int - queries remaining in this window
          retry_after: int - seconds until rate limit resets (only if not allowed)
        """
        limit = settings.RATE_LIMIT_PER_HOUR
        r = self._get_redis()

        if r is not None:
            return self._check_redis(r, user_id, limit)
        return self._check_memory(user_id, limit)

    def _check_redis(self, r: redis.Redis, user_id: str, limit: int) -> dict[str, Any]:
        key = _key(user_id)
        try:
            pipe = r.pipeline()
            pipe.incr(key)
            pipe.ttl(key)
            count, ttl = pipe.execute()

            # Set TTL on first request in the window
            if ttl == -1:
                r.expire(key, 3600)
                ttl = 3600

            remaining = max(0, limit - count)
            if count > limit:
                return {
                    "allowed": False,
                    "limit": limit,
                    "remaining": 0,
                    "retry_after": ttl,
                }
            return {
                "allowed": True,
                "limit": limit,
                "remaining": remaining,
                "retry_after": 0,
            }
        except redis.RedisError as e:
            logger.warning("Redis rate limit error: %s", e)
            # On Redis failure, allow the request (fail-open)
            return {"allowed": True, "limit": limit, "remaining": limit, "retry_after": 0}

    def _check_memory(self, user_id: str, limit: int) -> dict[str, Any]:
        now = time.time()
        window_start = now - 3600

        timestamps = self._mem.get(user_id, [])
        # Prune old entries
        timestamps = [t for t in timestamps if t > window_start]
        timestamps.append(now)
        self._mem[user_id] = timestamps

        count = len(timestamps)
        remaining = max(0, limit - count)

        if count > limit:
            oldest = min(timestamps)
            retry_after = int(oldest + 3600 - now) + 1
            return {
                "allowed": False,
                "limit": limit,
                "remaining": 0,
                "retry_after": max(1, retry_after),
            }
        return {
            "allowed": True,
            "limit": limit,
            "remaining": remaining,
            "retry_after": 0,
        }


# Global singleton
rate_limiter = RateLimiter()
