"""
DFSecure — Redis Cache (7.10)
Response caching for role catalog, security contexts, and module summaries.
Uses Redis DB 8 with `dfs:` prefix.
"""
import json
import logging
from typing import Any

import redis

from src.core.config import settings

logger = logging.getLogger(__name__)

# Default TTLs (seconds)
TTL_ROLE_CATALOG = 300       # 5 minutes
TTL_SECURITY_CONTEXTS = 300  # 5 minutes
TTL_MODULE_SUMMARY = 600     # 10 minutes
TTL_TEMPLATES = 3600         # 1 hour (static seed data)

_PREFIX = "dfs:"


def _get_client() -> redis.Redis:
    return redis.Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        password=settings.REDIS_PASSWORD or None,
        db=settings.REDIS_CACHE_DB,
        decode_responses=True,
        socket_timeout=3,
    )


def cache_get(key: str) -> Any | None:
    """Get cached JSON value. Returns None on miss or error."""
    try:
        client = _get_client()
        raw = client.get(f"{_PREFIX}{key}")
        client.close()
        if raw:
            return json.loads(raw)
    except Exception as e:
        logger.debug("Cache GET %s failed: %s", key, e)
    return None


def cache_set(key: str, value: Any, ttl: int = 300) -> None:
    """Set cached JSON value with TTL."""
    try:
        client = _get_client()
        client.setex(f"{_PREFIX}{key}", ttl, json.dumps(value, default=str))
        client.close()
    except Exception as e:
        logger.debug("Cache SET %s failed: %s", key, e)


def cache_delete(key: str) -> None:
    """Delete a cached key."""
    try:
        client = _get_client()
        client.delete(f"{_PREFIX}{key}")
        client.close()
    except Exception as e:
        logger.debug("Cache DEL %s failed: %s", key, e)


def cache_invalidate_pattern(pattern: str) -> None:
    """Delete all keys matching a pattern (e.g., 'roles:*')."""
    try:
        client = _get_client()
        cursor = 0
        while True:
            cursor, keys = client.scan(cursor, match=f"{_PREFIX}{pattern}", count=100)
            if keys:
                client.delete(*keys)
            if cursor == 0:
                break
        client.close()
    except Exception as e:
        logger.debug("Cache invalidate pattern %s failed: %s", pattern, e)
