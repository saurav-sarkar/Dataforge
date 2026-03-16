"""
Pydantic v2 schemas for File Promotion & Source Table Management API.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# Promotion Recommendation
# ============================================================================

class PromotionRecommendation(BaseModel):
    """Read-only recommendation — no side effects."""
    file_id: UUID
    eligible: bool
    readiness_score: Optional[float] = None
    qualification_decision: Optional[str] = None
    reason: str
    threshold: float
    already_promoted: bool = False
    promotion_status: Optional[str] = None


# ============================================================================
# Promote File Request / Response
# ============================================================================

class PromoteFileRequest(BaseModel):
    file_id: UUID
    project_id: UUID
    entity_name: str = Field(..., min_length=1, max_length=200)
    table_name_override: Optional[str] = Field(None, max_length=200)
    version: str = Field(default='v1', max_length=20)
    promoted_by: str = Field(default='admin', max_length=255)


class FilePromotionResponse(BaseModel):
    id: UUID
    file_id: UUID
    project_id: UUID
    entity_type_id: Optional[UUID] = None
    qualification_score_id: Optional[UUID] = None
    readiness_score: Optional[float] = None
    qualification_decision: Optional[str] = None
    source_table_id: Optional[UUID] = None
    source_table_name: Optional[str] = None
    schema_name: Optional[str] = None
    original_filename: Optional[str] = None
    file_size_bytes: Optional[int] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    promotion_status: str
    promotion_trigger: Optional[str] = None
    promoted_at: Optional[datetime] = None
    promotion_duration_secs: Optional[int] = None
    error_message: Optional[str] = None
    celery_task_id: Optional[str] = None
    promoted_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FilePromotionListResponse(BaseModel):
    items: List[FilePromotionResponse]
    total: int
    skip: int
    limit: int


class PromotionTaskProgressResponse(BaseModel):
    """Real-time progress from Celery task via AsyncResult."""
    task_id: str
    status: str
    progress: int = 0
    step: Optional[str] = None
    rows_loaded: Optional[int] = None
    total_rows: Optional[int] = None
    elapsed_secs: Optional[int] = None
    estimated_remaining_secs: Optional[int] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None


class PromotionThresholdResponse(BaseModel):
    threshold: float


class PromotionThresholdUpdate(BaseModel):
    threshold: float = Field(..., ge=0, le=100)


# ============================================================================
# Source Table Management Schemas
# ============================================================================

class SourceTableListItem(BaseModel):
    id: UUID
    project_id: UUID
    table_name: str
    display_name: Optional[str] = None
    description: Optional[str] = None
    entity_type_id: Optional[UUID] = None
    file_catalog_id: Optional[UUID] = None
    original_filename: Optional[str] = None
    total_columns: int = 0
    row_count: Optional[int] = None
    version: int = 1
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SourceTableListResponse(BaseModel):
    items: List[SourceTableListItem]
    total: int
    skip: int
    limit: int


class SourceTableDetail(BaseModel):
    id: UUID
    project_id: UUID
    table_name: str
    display_name: Optional[str] = None
    description: Optional[str] = None
    entity_type_id: Optional[UUID] = None
    file_catalog_id: Optional[UUID] = None
    original_filename: Optional[str] = None
    column_definitions: List[Dict[str, Any]] = Field(default_factory=list)
    total_columns: int = 0
    row_count: Optional[int] = None
    version: int = 1
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SourceTableDataResponse(BaseModel):
    table_name: str
    rows: List[Dict[str, Any]]
    total: int
    page: int
    page_size: int
    columns: List[str] = Field(default_factory=list)


class ColumnDefinition(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    data_type: str = Field(..., min_length=1, max_length=100)
    nullable: bool = True
    default_value: Optional[str] = None


class AddColumnRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    data_type: str = Field(..., min_length=1, max_length=100)
    nullable: bool = True
    default_value: Optional[str] = None


class RenameColumnRequest(BaseModel):
    new_name: str = Field(..., min_length=1, max_length=200)


class ChangeColumnTypeRequest(BaseModel):
    new_type: str = Field(..., min_length=1, max_length=100)


class ReorderColumnsRequest(BaseModel):
    ordered_names: List[str]


class RowUpdate(BaseModel):
    row_id: str = Field(..., description="The _src_id of the row to update")
    column: str = Field(..., min_length=1, max_length=200)
    value: Any = None


class UpdateRowsRequest(BaseModel):
    updates: List[RowUpdate] = Field(..., min_items=1)


class UpdateRowsResponse(BaseModel):
    updated: int


class FormatColumnRequest(BaseModel):
    column: str = Field(..., min_length=1, max_length=200)
    operation: str = Field(..., description="One of: trim, uppercase, lowercase, titlecase, snakecase, remove_linebreaks, remove_special_chars")


class FormatColumnResponse(BaseModel):
    affected: int


class SourceTableStatsResponse(BaseModel):
    table_name: str
    row_count: int
    column_count: int
    column_stats: List[Dict[str, Any]] = Field(default_factory=list)
