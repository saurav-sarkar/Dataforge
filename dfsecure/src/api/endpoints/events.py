"""
DFSecure — SSE Events Endpoint
Long-lived Server-Sent Events connection for real-time notification push.
"""
import json
import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from src.core.auth import get_current_user_id
from src.core.event_bus import subscribe

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["events"])


@router.get("/stream")
async def sse_stream(
    request: Request,
    user_id: str = Depends(get_current_user_id),
):
    """
    SSE endpoint — pushes notifications in real-time.
    Client connects with Authorization header; receives events as text/event-stream.
    """

    def event_generator():
        # Send initial keepalive
        yield f"event: connected\ndata: {json.dumps({'user_id': user_id})}\n\n"

        for event in subscribe(user_id):
            if event.get("type") == "keepalive":
                yield ": keepalive\n\n"
                continue
            yield f"event: notification\ndata: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
