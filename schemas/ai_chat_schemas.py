"""
AI Chat Schemas — Week 25
Pydantic models for AI chat streaming endpoint.
"""
from typing import Optional, List, Literal
from uuid import UUID
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Single chat message."""
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequest(BaseModel):
    """Request to stream AI chat completion."""
    messages: List[ChatMessage] = Field(..., description="Conversation messages")
    project_id: Optional[UUID] = Field(None, description="Project context for domain-aware responses")
    context: Optional[str] = Field(None, description="Additional context injection")
