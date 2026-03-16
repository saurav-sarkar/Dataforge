"""
DFSecure — Event Bus (Redis Pub/Sub)
Cross-process notification system: services/Celery workers publish, API SSE subscribes.

Channels:
  dfs:sse:{user_id}  — per-user notification stream

Message format (JSON):
  { "type": "notification", "notification_id": "...", "notification_type": "...", "title": "...", "message": "..." }
"""
import json
import logging
from typing import Any, Generator

import redis

from src.core.config import settings

logger = logging.getLogger(__name__)

CHANNEL_PREFIX = "dfs:sse"


def _get_sync_redis() -> redis.Redis | None:
    """Get a synchronous Redis client for publishing."""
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
    Publish an event to a user's SSE channel.
    Called from services or Celery workers.
    Returns True if published successfully.
    """
    client = _get_sync_redis()
    if not client:
        return False

    channel = f"{CHANNEL_PREFIX}:{user_id}"
    try:
        payload = json.dumps(event)
        client.publish(channel, payload)
        logger.debug("Published SSE event to %s: %s", channel, event.get("type"))
        return True
    except Exception as e:
        logger.warning("Failed to publish SSE event: %s", e)
        return False
    finally:
        client.close()


def subscribe(user_id: str) -> Generator[dict[str, Any], None, None]:
    """
    Subscribe to a user's SSE channel. Yields events as dicts.
    Blocks until a message arrives or timeout. Used by the SSE endpoint.
    """
    client = _get_sync_redis()
    if not client:
        return

    channel = f"{CHANNEL_PREFIX}:{user_id}"
    pubsub = client.pubsub()
    pubsub.subscribe(channel)

    try:
        while True:
            message = pubsub.get_message(ignore_subscribe_messages=True, timeout=30)
            if message is None:
                # No message within timeout — yield keepalive so Starlette can check disconnect
                yield {"type": "keepalive"}
                continue
            if message["type"] == "message":
                try:
                    data = json.loads(message["data"])
                    yield data
                except (json.JSONDecodeError, TypeError):
                    continue
    except GeneratorExit:
        pass
    except Exception as e:
        logger.warning("SSE subscription error for %s: %s", user_id, e)
    finally:
        pubsub.unsubscribe(channel)
        pubsub.close()
        client.close()
