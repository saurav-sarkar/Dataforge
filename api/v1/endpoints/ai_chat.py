"""
AI Chat Streaming Endpoint — Week 25
Wraps AIGatewayClient.chat_completion_stream() with SSE response.
"""
import json
import logging
from fastapi import APIRouter, HTTPException
from starlette.responses import StreamingResponse

from schemas.ai_chat_schemas import ChatRequest
from services.ai_gateway_client import AIGatewayClient

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI Chat"])

DATAFORGE_SYSTEM_PROMPT = """You are the DataForge AI Assistant, an expert in enterprise data conversion and ERP migration projects.

You specialize in:
- Data conversion lifecycle: acquisition → profiling → cleansing → enrichment → mapping → loading → reconciliation → sign-off
- Oracle Fusion Cloud ERP integration (REST APIs, FBDI templates, data import)
- Data quality analysis, pattern detection, and anomaly identification
- Schema mapping between source systems and Oracle Fusion load tables
- Data governance: issues, decisions, approval workflows, and sign-off processes
- Rule-based data transformation and validation

Project hierarchy: Project → Wave → OpCos → Entities → Sub-Entities → Batches → Files

Provide specific, actionable advice. Reference Oracle Fusion entity names and API endpoints when relevant.
When analyzing data quality, suggest specific cleansing rules and transformation patterns.
Keep responses concise and focused on the user's question."""


@router.get("/status")
async def ai_status():
    """Check AI Gateway availability."""
    try:
        client = AIGatewayClient()
        return {
            "available": True,
            "provider": "anthropic",
            "model": "claude-sonnet-4-20250514",
        }
    except Exception:
        return {"available": False}


@router.post("/chat/stream")
async def stream_chat(request: ChatRequest):
    """Stream AI chat completion via SSE."""
    client = AIGatewayClient()

    # Build context-enriched system prompt
    system_prompt = DATAFORGE_SYSTEM_PROMPT
    if request.context:
        system_prompt += f"\n\nAdditional context:\n{request.context}"

    messages = [{"role": m.role, "content": m.content} for m in request.messages]

    async def event_generator():
        try:
            async for chunk in client.chat_completion_stream(
                messages=messages,
                system_prompt=system_prompt,
            ):
                yield f"data: {json.dumps({'content': chunk})}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            logger.error(f"AI chat stream error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
