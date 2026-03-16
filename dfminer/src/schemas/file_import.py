"""
DFMiner — File Import schemas (upload, list, preview, export actions).
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ─── Upload Response ────────────────────────────────────────────────────────

class FileImportResponse(BaseModel):
    """Returned after successful file upload + parse."""
    id: str
    original_filename: str
    file_format: str
    file_size_bytes: int
    status: str
    row_count: int
    column_count: int
    columns: list[str] = Field(default_factory=list)
    sheet_name: Optional[str] = None
    minio_object_key: Optional[str] = None
    display_name: Optional[str] = None
    message: str = ""


# ─── List ───────────────────────────────────────────────────────────────────

class FileImportListItem(BaseModel):
    """Summary for list view."""
    id: str
    original_filename: str
    file_format: str
    file_size_bytes: int
    status: str
    row_count: int
    column_count: int
    sheet_name: Optional[str] = None
    display_name: Optional[str] = None
    created_at: datetime


class FileImportListResponse(BaseModel):
    """Paginated list of file imports."""
    items: list[FileImportListItem]
    total: int
    skip: int
    limit: int


# ─── Preview ────────────────────────────────────────────────────────────────

class FileImportPreviewResponse(BaseModel):
    """Preview: columns + first N rows."""
    id: str
    original_filename: str
    columns: list[str]
    rows: list[list[Any]]
    total_rows: int
    preview_rows: int


# ─── Export Actions ─────────────────────────────────────────────────────────

class CreateRefTableFromFileRequest(BaseModel):
    """Create a reference table from an uploaded file."""
    table_name: str = Field(
        ..., min_length=1, max_length=50,
        description="Table name (auto-prefixed ref_dfm_)",
    )
    project_id: Optional[str] = Field(None, description="NULL = global reference table")
    display_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, max_length=500)
    key_columns: Optional[list[str]] = Field(None, description="Key/lookup columns to index")
    oracle_environment: Optional[str] = Field(None, max_length=50)
    # Organizational metadata
    wave_id: Optional[str] = None
    operating_company_id: Optional[str] = None
    batch_id: Optional[str] = None
    sub_entity_id: Optional[str] = None
    entity_type_id: Optional[str] = None
    erp_system_id: Optional[str] = None
    connector_type: Optional[str] = None
    source_system_name: Optional[str] = None


class CreateSourceTableFromFileRequest(BaseModel):
    """Create a source table from an uploaded file."""
    project_id: str = Field(..., description="DASM project UUID (required)")
    entity_code: str = Field(..., min_length=1, max_length=100)
    entity_type_id: Optional[str] = None
    table_name_override: Optional[str] = Field(None, max_length=200)
    display_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, max_length=500)
    # Organizational metadata
    wave_id: Optional[str] = None
    operating_company_id: Optional[str] = None
    batch_id: Optional[str] = None
    sub_entity_id: Optional[str] = None
    erp_system_id: Optional[str] = None
    connector_type: Optional[str] = None
    source_system_name: Optional[str] = None
