"""
Pydantic v2 schemas for Qualification & Profiling API.
"""
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# Rule Schemas
# ============================================================================

class QualificationRuleCreate(BaseModel):
    entity_type_id: UUID = Field(..., description="Entity type UUID")
    load_method: str = Field(default='REST_API', max_length=50)
    dimension_code: str = Field(..., max_length=10, description="D1..D7")
    dimension_name: str = Field(..., max_length=100)
    weight: float = Field(..., ge=0, le=1, description="Weight 0.0 - 1.0")
    is_active: bool = True
    is_stub: bool = False
    config: Dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = None
    version: int = 1


class QualificationRuleUpdate(BaseModel):
    dimension_name: Optional[str] = Field(None, max_length=100)
    weight: Optional[float] = Field(None, ge=0, le=1)
    is_active: Optional[bool] = None
    is_stub: Optional[bool] = None
    config: Optional[Dict[str, Any]] = None
    description: Optional[str] = None


class QualificationRuleResponse(BaseModel):
    id: UUID
    entity_type_id: UUID
    load_method: str
    dimension_code: str
    dimension_name: str
    weight: float
    is_active: bool
    is_stub: bool
    config: Dict[str, Any]
    description: Optional[str] = None
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CloneRulesRequest(BaseModel):
    source_entity_id: UUID
    target_entity_id: UUID
    target_load_method: Optional[str] = None


class WeightValidationResponse(BaseModel):
    entity_type_id: UUID
    total_weight: float
    is_valid: bool
    active_dimensions: int
    stub_dimensions: int
    dimensions: List[Dict[str, Any]]


# ============================================================================
# Profile Schemas
# ============================================================================

class ColumnProfileResponse(BaseModel):
    col_name: str
    dtype_inferred: Optional[str] = None
    null_count: int = 0
    null_pct: float = 0
    distinct_count: int = 0
    distinct_pct: float = 0
    min_length: int = 0
    max_length: int = 0
    avg_length: float = 0
    special_char_count: int = 0
    special_char_pct: float = 0
    multiline_count: int = 0
    multiline_pct: float = 0
    comma_in_cell_count: int = 0
    comma_in_cell_pct: float = 0
    top_values: List[Dict[str, Any]] = Field(default_factory=list)


class QualificationProfileResponse(BaseModel):
    id: UUID
    file_id: UUID
    entity_type_id: Optional[UUID] = None
    project_id: UUID
    profiling_status: str
    profiling_started_at: Optional[datetime] = None
    profiling_completed_at: Optional[datetime] = None
    profiling_duration_ms: Optional[int] = None
    profiling_error: Optional[str] = None
    celery_task_id: Optional[str] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    file_encoding: Optional[str] = None
    has_header: Optional[bool] = None
    delimiter: Optional[str] = None
    column_profiles: List[Dict[str, Any]] = Field(default_factory=list)
    total_null_pct: Optional[float] = None
    total_duplicate_pct: Optional[float] = None
    total_duplicate_rows: Optional[int] = None
    special_char_pct: Optional[float] = None
    multiline_pct: Optional[float] = None
    comma_in_cell_pct: Optional[float] = None
    empty_column_count: Optional[int] = None
    malformed_row_count: Optional[int] = None
    row_shift_count: Optional[int] = None
    encoding_errors: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Score Schemas
# ============================================================================

class QualificationScoreResponse(BaseModel):
    id: UUID
    file_id: UUID
    profile_id: UUID
    entity_type_id: UUID
    project_id: UUID
    d1_structural_integrity: Optional[float] = None
    d2_mandatory_completeness: Optional[float] = None
    d3_domain_validity: Optional[float] = None
    d4_reference_validity: Optional[float] = None
    d5_uniqueness_duplicates: Optional[float] = None
    d6_mapping_coverage: Optional[float] = None
    d7_date_effectivity: Optional[float] = None
    d8_business_rule_compliance: Optional[float] = None
    dimension_details: Dict[str, Any] = Field(default_factory=dict)
    readiness_score: Optional[float] = None
    confidence_score: Optional[float] = None
    decision: str
    decision_reason: Optional[str] = None
    hard_blocks: List[Dict[str, Any]] = Field(default_factory=list)
    confidence_penalties: List[Dict[str, Any]] = Field(default_factory=list)
    weights_snapshot: Dict[str, Any] = Field(default_factory=dict)
    recommended_actions: List[str] = Field(default_factory=list)
    issues_created_count: int = 0
    issue_ids: List[str] = Field(default_factory=list)
    scored_at: Optional[datetime] = None
    # Decision Override
    decision_override: Optional[str] = None
    decision_override_reason: Optional[str] = None
    decision_overridden_by: Optional[str] = None
    decision_overridden_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DecisionOverrideRequest(BaseModel):
    decision: str = Field(
        ...,
        pattern=r'^(REVIEW|EXCEPTION_APPROVED|BLOCKED|READY_FOR_LOAD|READY_WITH_FIXES)$',
        description="Override decision status",
    )
    reason: str = Field(..., min_length=1, max_length=2000)


# ============================================================================
# Qualify Request/Response
# ============================================================================

class QualifyFileRequest(BaseModel):
    file_id: UUID
    entity_type_id: Optional[UUID] = None
    project_id: Optional[UUID] = None
    load_method: Optional[str] = None


class QualifyBatchRequest(BaseModel):
    file_ids: List[UUID]
    entity_type_id: Optional[UUID] = None
    project_id: Optional[UUID] = None
    load_method: Optional[str] = None


class QualifyFileResponse(BaseModel):
    task_id: str
    file_id: UUID
    status: str = "QUEUED"


class QualifyBatchResponse(BaseModel):
    total: int
    queued: int
    failed: int
    tasks: List[Dict[str, Any]]


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    progress: Optional[int] = None
    step: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# ============================================================================
# Summary / Dashboard
# ============================================================================

class QualificationSummaryResponse(BaseModel):
    project_id: UUID
    total_files: int = 0
    qualified_files: int = 0
    avg_readiness: Optional[float] = None
    blocked_count: int = 0
    ready_for_load_count: int = 0
    ready_with_fixes_count: int = 0
    pending_count: int = 0


class ScoreListResponse(BaseModel):
    items: List[QualificationScoreResponse]
    total: int
    skip: int
    limit: int


# ============================================================================
# Source Schema (auto-published from profiling)
# ============================================================================

class SourceSchemaResponse(BaseModel):
    id: UUID
    project_id: UUID
    table_name: str
    display_name: Optional[str] = None
    description: Optional[str] = None
    entity_type_id: Optional[UUID] = None
    file_catalog_id: Optional[UUID] = None
    column_definitions: List[Dict[str, Any]]
    total_columns: int
    row_count: Optional[int] = None
    version: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
