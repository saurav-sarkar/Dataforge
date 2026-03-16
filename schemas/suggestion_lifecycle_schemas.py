"""
Suggestion Lifecycle Schemas (Phase 5B — Week 21)

Pydantic request/response models for AI suggestion accept/reject/modify,
bulk operations, transform generation, and reference resolution.

Location: schemas/suggestion_lifecycle_schemas.py
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# =============================================================================
# ACCEPT / REJECT / MODIFY
# =============================================================================

class SuggestionAcceptRequest(BaseModel):
    """Accept a pending AI suggestion. User ID comes from auth."""
    pass


class SuggestionAcceptResponse(BaseModel):
    """Response after accepting a suggestion."""
    suggestion_id: UUID
    status: str
    field_mapping_id: UUID
    rule_id: UUID
    rule_code: str
    mapping_completeness: Dict[str, Any]

    model_config = ConfigDict(from_attributes=True)


class SuggestionRejectRequest(BaseModel):
    """Reject a pending AI suggestion with a mandatory reason."""
    reason: str = Field(..., min_length=1, description="Reason for rejection")


class SuggestionRejectResponse(BaseModel):
    """Response after rejecting a suggestion."""
    suggestion_id: UUID
    status: str
    rejected_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SuggestionModifyRequest(BaseModel):
    """Modify suggestion fields before accepting."""
    source_field_name: Optional[str] = None
    mapping_type: Optional[str] = None
    transformation_rule: Optional[Dict[str, Any]] = None
    lookup_config: Optional[Dict[str, Any]] = None
    constant_value: Optional[str] = None


class SuggestionModifyResponse(BaseModel):
    """Response after modifying and accepting a suggestion."""
    suggestion_id: UUID
    status: str
    field_mapping_id: UUID
    rule_id: UUID
    rule_code: str
    modifications_applied: List[str]
    mapping_completeness: Dict[str, Any]

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# BULK ACCEPT
# =============================================================================

class BulkAcceptRequest(BaseModel):
    """Bulk accept suggestions by IDs, batch, or confidence threshold."""
    suggestion_ids: Optional[List[UUID]] = None
    batch_id: Optional[UUID] = None
    min_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)


class BulkAcceptResultItem(BaseModel):
    """Per-suggestion result in a bulk accept operation."""
    suggestion_id: UUID
    status: str
    field_mapping_id: Optional[UUID] = None
    rule_id: Optional[UUID] = None
    rule_code: Optional[str] = None
    error: Optional[str] = None


class BulkAcceptResponse(BaseModel):
    """Response from bulk accept operation."""
    mapping_id: UUID
    total_processed: int
    accepted: int
    failed: int
    results: List[BulkAcceptResultItem]
    mapping_completeness: Dict[str, Any]


# =============================================================================
# BULK SUGGEST (CELERY)
# =============================================================================

class BulkSuggestRequest(BaseModel):
    """Request to generate AI suggestions for all unmapped fields via Celery."""
    model: str = Field(
        "claude-sonnet-4-20250514",
        description="AI model to use",
    )
    include_low_confidence: bool = Field(
        False,
        description="Include suggestions with confidence < 0.5",
    )
    batch_size: int = Field(
        10,
        ge=1,
        le=50,
        description="Number of target fields per AI batch",
    )


class BulkSuggestTaskResponse(BaseModel):
    """Response when a bulk suggest task is queued."""
    task_id: str
    mapping_id: UUID
    total_target_fields: int
    status: str = "queued"


class BulkSuggestStatusResponse(BaseModel):
    """Status of a running/completed bulk suggest task."""
    task_id: str
    state: str
    current: int = 0
    total: int = 0
    percent: float = 0.0
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# =============================================================================
# TRANSFORM GENERATION
# =============================================================================

class TransformGenerateRequest(BaseModel):
    """Request to generate a transformation rule for a field pair."""
    source_field: str
    target_field: str
    source_type: str = "VARCHAR2"
    target_type: str = "VARCHAR2"
    sample_data: List[str] = Field(default_factory=list)


class TransformGenerateResponse(BaseModel):
    """Generated transformation rule with validation results."""
    transformation_rule: Dict[str, Any]
    transform_type: str
    confidence: float
    reasoning: str
    validated: bool
    sample_results: Optional[List[Dict[str, Any]]] = None
    used_ai: bool = False


# =============================================================================
# REFERENCE RESOLUTION
# =============================================================================

class ReferenceResolveRequest(BaseModel):
    """Request to resolve a reference table for a target field."""
    target_field_name: str
    target_field_type: str = "VARCHAR2"
    mapping_id: UUID


class ReferenceResolveResponse(BaseModel):
    """Resolved reference table lookup configuration."""
    lookup_config: Optional[Dict[str, Any]] = None
    reference_table_name: Optional[str] = None
    confidence: float
    reasoning: str
    used_ai: bool = False
    candidates_evaluated: int = 0
