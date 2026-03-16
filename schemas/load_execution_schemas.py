"""
Load Execution Schemas — Phase 5B: Oracle POST Execution + Response Capture

Pydantic v2 schemas for load execution API endpoints.
"""
import enum
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ─── Enums ────────────────────────────────────────────────────────────────────

class LoadExecutionStatus(str, enum.Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"
    CANCELLED = "cancelled"


class LoadExecutionMode(str, enum.Enum):
    SERIAL = "serial"
    PARALLEL = "parallel"


# ─── Request Schemas ──────────────────────────────────────────────────────────

class CreateLoadExecutionRequest(BaseModel):
    """Request to trigger a load execution (POST to Oracle)."""
    endpoint_id: UUID = Field(..., description="Oracle Fusion endpoint to POST to")
    load_table_id: UUID = Field(..., description="Load table definition ID (Client Data DB)")
    project_id: UUID = Field(..., description="Project ID")
    mapping_id: Optional[UUID] = Field(None, description="Source-to-load mapping ID (for traceability)")
    execution_mode: LoadExecutionMode = Field(LoadExecutionMode.SERIAL, description="serial or parallel")
    batch_size: int = Field(50, ge=1, le=500, description="Records per batch")
    max_parallel_threads: int = Field(1, ge=1, le=10, description="Max concurrent requests (parallel mode)")
    dry_run: bool = Field(False, description="Validate payloads without POSTing")
    record_filter: Optional[Dict[str, Any]] = Field(None, description="Filter which load table rows to send")


class CancelLoadExecutionRequest(BaseModel):
    reason: Optional[str] = Field(None, max_length=500)


class RetryFailedLoadRequest(BaseModel):
    max_retries: int = Field(3, ge=1, le=10)
    execution_mode: Optional[LoadExecutionMode] = None


# ─── Response Schemas ─────────────────────────────────────────────────────────

class LoadExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    endpoint_id: UUID
    project_id: Optional[UUID]
    status: str
    execution_mode: str
    total_records: Optional[int]
    records_processed: int
    records_succeeded: int
    records_failed: int
    records_skipped: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    error_summary: Optional[Dict[str, Any]]
    celery_task_id: Optional[str]
    initiated_by: Optional[str]
    created_at: datetime
    updated_at: datetime


class StartLoadExecutionResponse(BaseModel):
    execution_id: UUID
    status: LoadExecutionStatus
    message: str
    total_records: Optional[int]
    celery_task_id: Optional[str]


class LoadExecutionProgressResponse(BaseModel):
    execution_id: UUID
    status: str
    total_records: Optional[int]
    records_processed: int
    records_succeeded: int
    records_failed: int
    records_skipped: int
    progress_percent: float
    started_at: Optional[datetime]
    estimated_completion: Optional[datetime]


class LoadExecutionListResponse(BaseModel):
    items: List[LoadExecutionResponse]
    total: int
    skip: int
    limit: int


class LoadDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    execution_id: UUID
    endpoint_id: UUID
    source_record_id: Optional[str]
    source_row_number: Optional[int]
    request_payload: Optional[Dict[str, Any]]
    response_status_code: Optional[int]
    response_body: Optional[Dict[str, Any]]
    oracle_ids_captured: Optional[Dict[str, str]]
    load_status: str
    error_message: Optional[str]
    error_code: Optional[str]
    retry_count: int
    processing_time_ms: Optional[int]
    created_at: datetime


class LoadDetailListResponse(BaseModel):
    items: List[LoadDetailResponse]
    total: int
    skip: int
    limit: int
