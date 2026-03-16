"""
DFMiner -- Extraction Pydantic schemas.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ─── Request ────────────────────────────────────────────────────────────────

class ExtractToSourceTableRequest(BaseModel):
    """Request to extract data from a source system into a source table."""
    connector_id: str = Field(..., description="Source connector UUID")
    project_id: str = Field(..., description="Target DASM project UUID")
    entity_type_id: Optional[str] = Field(None, description="Target entity type UUID")
    entity_code: str = Field(..., min_length=1, max_length=100, description="Entity code (SUPPLIER_MASTER, etc.)")
    extraction_query: Optional[str] = Field(None, description="SQL/SOQL query")
    source_object: Optional[str] = Field(None, max_length=500, description="Source table/object name")
    extraction_filters: Optional[dict[str, Any]] = Field(None, description="Filter conditions")
    seed_pack_mapping_id: Optional[str] = Field(None, description="Seed pack mapping UUID")
    table_name_override: Optional[str] = Field(None, max_length=200, description="Custom table name")
    max_rows: Optional[int] = Field(None, ge=1, le=1000000, description="Max rows to extract")
    background: bool = Field(True, description="Run as Celery background task")


class ExtractionPreviewRequest(BaseModel):
    """Request to preview extraction (dry run with sample)."""
    connector_id: str
    extraction_query: Optional[str] = None
    source_object: Optional[str] = None
    max_rows: int = Field(100, ge=1, le=1000, description="Sample size")


class ExportToSourceTableRequest(BaseModel):
    """Request to save existing query results as a source table."""
    query_id: str = Field(..., description="ID of the completed query to export")
    project_id: str = Field(..., description="DASM project UUID")
    entity_type_id: Optional[str] = Field(None, description="Entity type UUID")
    entity_code: str = Field(..., min_length=1, max_length=100)
    table_name_override: Optional[str] = Field(None, max_length=200)


# ─── Response ───────────────────────────────────────────────────────────────

class ExtractToSourceTableResponse(BaseModel):
    """Response after source table extraction."""
    success: bool = True
    job_id: Optional[str] = None
    source_table_def_id: Optional[str] = None
    table_name: Optional[str] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    duration_ms: Optional[int] = None
    column_definitions: Optional[list[dict[str, Any]]] = None
    message: str = ""
    # For background tasks
    celery_task_id: Optional[str] = None
    is_background: bool = False


class ExtractionJobResponse(BaseModel):
    id: str
    connector_id: str
    project_id: str
    entity_type_id: Optional[str] = None
    entity_code: Optional[str] = None
    extraction_type: str
    source_object: Optional[str] = None
    status: str
    target_table_name: Optional[str] = None
    source_table_def_id: Optional[str] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    progress_pct: Optional[int] = None
    progress_detail: Optional[str] = None
    celery_task_id: Optional[str] = None
    is_background: bool = True
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ExtractionJobListResponse(BaseModel):
    items: list[ExtractionJobResponse]
    total: int
    skip: int
    limit: int


class ExtractionPreviewResponse(BaseModel):
    success: bool
    columns: list[str] = []
    sample_rows: list[list[Any]] = []
    row_count: int = 0
    message: str = ""
