"""
Load Orchestration Schemas — Phase 6: Parent-Child Load Orchestration
Entity-wise load sequencing with dependency resolution.
"""
from typing import Optional, List, Literal, Dict, Any
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class LoadSequenceEntityResponse(BaseModel):
    """Single entity/endpoint in the load sequence."""
    endpoint_id: UUID
    endpoint_code: Optional[str] = None
    endpoint_name: str
    entity_name: str
    load_table_id: Optional[UUID] = None
    load_table_name: Optional[str] = None
    load_sequence: int
    depends_on_endpoint_id: Optional[UUID] = None
    dependency_type: Optional[str] = None
    rest_parent_endpoint_id: Optional[UUID] = None
    rest_parent_id_field: Optional[str] = None
    pending_records: int = 0
    total_records: int = 0
    is_parent: bool = True

    model_config = ConfigDict(from_attributes=True)


class LoadSequenceResponse(BaseModel):
    """Full load sequence for a project."""
    project_id: UUID
    entities: List[LoadSequenceEntityResponse]
    total: int


class LevelSummary(BaseModel):
    """Summary of a dependency level in the orchestration."""
    level: int
    endpoints: List[str]
    total_records: int


class StartOrchestrationRequest(BaseModel):
    """Request to start an orchestrated multi-entity load."""
    project_id: UUID = Field(..., description="Project to orchestrate loads for")
    entity_ids: Optional[List[UUID]] = Field(None, description="Subset of endpoints to load (all if None)")
    execution_mode: Literal["serial", "parallel"] = Field(default="serial")
    batch_size: int = Field(default=50, ge=1, le=1000)
    dry_run: bool = Field(default=False, description="Validate payloads without POSTing to Oracle")
    skip_approval_check: bool = Field(default=False, description="Admin override for approval gates")


class EntityExecutionStatusResponse(BaseModel):
    """Status of a single entity in the orchestration."""
    endpoint_id: UUID
    endpoint_name: str
    status: str
    execution_id: Optional[UUID] = None
    records_processed: int = 0
    records_succeeded: int = 0
    records_failed: int = 0
    total_records: int = 0
    level: Optional[int] = None
    error: Optional[str] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class OrchestrationStatusResponse(BaseModel):
    """Overall orchestration progress."""
    orchestration_id: str
    project_id: Optional[str] = None
    status: str
    total_entities: Optional[int] = 0
    total_levels: Optional[int] = 0
    current_level: Optional[int] = 0
    completed_entities: Optional[int] = 0
    failed_entities: Optional[int] = 0
    entity_statuses: Optional[List[Dict[str, Any]]] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None
    message: Optional[str] = None


class OrchestrationResponse(BaseModel):
    """Response when starting an orchestration."""
    orchestration_id: str
    project_id: str
    total_entities: int
    total_levels: int = 0
    sequence: List[LoadSequenceEntityResponse]
    levels_summary: Optional[List[LevelSummary]] = None
    status: str = "queued"
    celery_task_id: Optional[str] = None
    dry_run: bool = False
