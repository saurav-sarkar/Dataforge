"""
DFMiner — Event Bus (Redis Pub/Sub)
Cross-process notification system: Celery workers publish, API SSE subscribes.

Channels:
  dfminer:events:{user_id}  — per-user notification stream

Message format (JSON):
  { "type": "query_complete", "query_id": "...", "status": "completed", ... }
"""
import json
import logging
from typing import Any

import redis

from src.core.config import settings

logger = logging.getLogger(__name__)

CHANNEL_PREFIX = "dfminer:events"


def _get_sync_redis() -> redis.Redis | None:
    """Get a synchronous Redis client for publishing (used by Celery workers)."""
    try:
        auth = f":{settings.REDIS_PASSWORD}@" if settings.REDIS_PASSWORD else ""
        url = f"redis://{auth}{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_CACHE_DB}"
        client = redis.from_url(url, decode_responses=True, socket_connect_timeout=2)
        client.ping()
        return client
    except Exception as e:
        logger.warning("Event bus Redis unavailable: %s", e)
        return None


def publish_event(user_id: str, event: dict[str, Any]) -> bool:
    """
    Publish an event to a user's notification channel.
    Called from Celery workers after task completion.
    Returns True if published successfully.
    """
    client = _get_sync_redis()
    if not client:
        return False

    channel = f"{CHANNEL_PREFIX}:{user_id}"
    try:
        payload = json.dumps(event)
        client.publish(channel, payload)
        logger.debug("Published event to %s: %s", channel, event.get("type"))
        return True
    except Exception as e:
        logger.warning("Failed to publish event: %s", e)
        return False
    finally:
        client.close()
