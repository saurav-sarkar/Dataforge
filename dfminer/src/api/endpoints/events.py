"""
DFMiner — Server-Sent Events (SSE) Endpoint
Streams real-time notifications to the browser (query completion, etc.).

Uses Redis Pub/Sub to receive events from Celery workers.
No extra dependencies — uses FastAPI's StreamingResponse.
"""
import asyncio
import json
import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from src.core.auth import get_current_user_id
from src.core.config import settings
from src.core.event_bus import CHANNEL_PREFIX

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["events"])


async def _subscribe_redis(user_id: str):
    """
    Async generator that subscribes to a Redis Pub/Sub channel
    and yields SSE-formatted events.
    """
    import redis.asyncio as aioredis

    auth = f":{settings.REDIS_PASSWORD}@" if settings.REDIS_PASSWORD else ""
    url = f"redis://{auth}{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_CACHE_DB}"

    try:
        client = aioredis.from_url(url, decode_responses=True, socket_connect_timeout=3)
        pubsub = client.pubsub()
        channel = f"{CHANNEL_PREFIX}:{user_id}"
        await pubsub.subscribe(channel)
        logger.debug("SSE: subscribed to %s", channel)

        # Send initial keepalive
        yield f"event: connected\ndata: {json.dumps({'type': 'connected'})}\n\n"

        while True:
            try:
                message = await asyncio.wait_for(
                    pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0),
                    timeout=30.0,
                )
                if message and message["type"] == "message":
                    data = message["data"]
                    try:
                        event = json.loads(data)
                        event_type = event.get("type", "notification")
                        yield f"event: {event_type}\ndata: {data}\n\n"
                    except json.JSONDecodeError:
                        yield f"event: notification\ndata: {data}\n\n"
                else:
                    # Send keepalive comment every 30s to prevent timeout
                    yield ": keepalive\n\n"
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"

    except asyncio.CancelledError:
        logger.debug("SSE: client disconnected for user %s", user_id)
    except Exception as e:
        logger.warning("SSE: Redis subscription error: %s", e)
        yield f"event: error\ndata: {json.dumps({'type': 'error', 'message': 'Connection lost'})}\n\n"
    finally:
        try:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
            await client.close()
        except Exception:
            pass


@router.get("/stream")
async def event_stream(
    request: Request,
    user_id: str = Depends(get_current_user_id),
):
    """
    Server-Sent Events stream for real-time notifications.

    Events:
    - `connected` — Initial handshake
    - `query_complete` — Background query finished (completed/failed)

    Usage: `new EventSource('/api/dfminer/events/stream')`
    """
    async def generate():
        async for event in _subscribe_redis(user_id):
            # Check if client disconnected
            if await request.is_disconnected():
                break
            yield event

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable Nginx buffering
        },
    )
