"""
AI Mapping Schemas (Phase 5B — Week 20)

Pydantic request/response models for AI mapping suggestion endpoints.

Location: schemas/ai_mapping_schemas.py
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# =============================================================================
# REQUEST SCHEMAS
# =============================================================================

class AIMappingSuggestRequest(BaseModel):
    """Request to generate AI mapping suggestions."""
    target_fields: Optional[List[str]] = Field(
        None,
        description="Specific target fields to suggest for. None = all unmapped.",
    )
    model: str = Field(
        "claude-sonnet-4-20250514",
        description="AI model to use for LLM suggestions",
    )
    include_low_confidence: bool = Field(
        False,
        description="Include AI suggestions with confidence < 0.5",
    )


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class MappingAISuggestionResponse(BaseModel):
    """Single AI mapping suggestion."""
    id: UUID
    mapping_id: UUID
    batch_id: UUID
    target_field_name: str
    target_field_type: Optional[str] = None
    is_required: bool = False
    suggested_source_field: Optional[str] = None
    suggested_source_fields: Optional[Dict[str, Any]] = None
    mapping_type: str
    transformation_rule: Optional[Dict[str, Any]] = None
    lookup_config: Optional[Dict[str, Any]] = None
    constant_value: Optional[str] = None
    confidence: float
    reasoning: str
    suggestion_source: str    # 'thesaurus' or 'ai'
    ai_model_used: Optional[str] = None
    status: str               # 'pending', 'accepted', 'rejected', 'modified'
    accepted_by: Optional[str] = None
    accepted_at: Optional[datetime] = None
    rejected_by: Optional[str] = None
    rejected_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class AIMappingSuggestResponse(BaseModel):
    """Response from suggestion generation."""
    batch_id: str
    mapping_id: str
    total_suggestions: int
    suggestions: List[Dict[str, Any]]
    unmapped_source_fields: List[str]
    unmapped_target_fields: List[str]
    message: Optional[str] = None


class AIMappingSuggestionListResponse(BaseModel):
    """List of suggestions for a mapping."""
    mapping_id: str
    total: int
    suggestions: List[MappingAISuggestionResponse]
