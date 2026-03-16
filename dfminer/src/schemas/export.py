"""
DFMiner — Export schemas (Send to DASM + Save as Reference/Source Table).
"""
from typing import Any, Optional

from pydantic import BaseModel, Field


# ─── Send to DASM (MinIO) ────────────────────────────────────────────────────

class SendToDASMRequest(BaseModel):
    """Request to export DFMiner query results to DASM file catalog."""
    query_id: str = Field(..., description="ID of the completed query to export")
    project_id: str = Field(..., description="Target DASM project UUID")
    project_code: str = Field(..., max_length=50, description="Project code (e.g., 'PROJ001')")
    entity_type_id: Optional[str] = Field(None, description="Optional entity type UUID")
    wave_id: Optional[str] = Field(None, description="Optional wave UUID")
    description: Optional[str] = Field(None, max_length=500, description="File description")
    file_format: str = Field("csv", pattern="^(csv|xlsx)$", description="Export format")


class SendToDASMResponse(BaseModel):
    """Response after exporting to DASM."""
    success: bool
    file_id: Optional[str] = None
    rows_exported: int = 0
    file_size_bytes: int = 0
    minio_object_key: Optional[str] = None
    message: str = ""


# ─── Save as Reference Table ─────────────────────────────────────────────────

class SaveAsRefTableRequest(BaseModel):
    """Request to save DFMiner query results as a reference table in Client Data DB."""
    query_id: str = Field(..., description="ID of the completed query to export")
    table_name: str = Field(
        ..., min_length=1, max_length=50,
        description="Table name (will be prefixed with ref_dfm_ automatically)",
    )
    display_name: Optional[str] = Field(None, max_length=200, description="Human-readable display name")
    description: Optional[str] = Field(None, max_length=500, description="Table description")
    project_id: Optional[str] = Field(None, description="DASM project UUID (NULL = global reference table)")
    key_columns: Optional[list[str]] = Field(None, description="Key/lookup columns to index")
    oracle_environment: Optional[str] = Field(None, max_length=50, description="Oracle environment label (e.g., DEV, PROD)")
    # Organizational metadata (FileCatalog-aligned)
    wave_id: Optional[str] = Field(None, description="Wave UUID")
    operating_company_id: Optional[str] = Field(None, description="Operating company UUID")
    batch_id: Optional[str] = Field(None, description="Batch UUID")
    sub_entity_id: Optional[str] = Field(None, description="Sub-entity UUID")
    entity_type_id: Optional[str] = Field(None, description="Entity type UUID")
    erp_system_id: Optional[str] = Field(None, description="ERP system UUID")
    connector_type: Optional[str] = Field(None, max_length=50, description="Source connector type")
    source_system_name: Optional[str] = Field(None, max_length=200, description="Source system name")


class SaveAsRefTableResponse(BaseModel):
    """Response after creating a reference table."""
    success: bool = True
    ref_table_id: str
    table_name: str
    display_name: str
    column_count: int
    row_count: int
    column_definitions: list[dict[str, Any]]
    message: str


# ─── Save as Source Table ───────────────────────────────────────────────────

class SaveAsSourceTableRequest(BaseModel):
    """Request to save DFMiner query results as a source table in Client Data DB."""
    query_id: str = Field(..., description="ID of the completed query to export")
    project_id: str = Field(..., description="DASM project UUID")
    entity_type_id: Optional[str] = Field(None, description="Entity type UUID")
    entity_code: str = Field(..., min_length=1, max_length=100, description="Entity code (SUPPLIER_MASTER, etc.)")
    table_name_override: Optional[str] = Field(None, max_length=200, description="Custom table name")
    display_name: Optional[str] = Field(None, max_length=200, description="Human-readable display name")
    description: Optional[str] = Field(None, max_length=500, description="Table description")
    # Organizational metadata (FileCatalog-aligned)
    wave_id: Optional[str] = Field(None, description="Wave UUID")
    operating_company_id: Optional[str] = Field(None, description="Operating company UUID")
    batch_id: Optional[str] = Field(None, description="Batch UUID")
    sub_entity_id: Optional[str] = Field(None, description="Sub-entity UUID")
    erp_system_id: Optional[str] = Field(None, description="ERP system UUID")
    connector_type: Optional[str] = Field(None, max_length=50, description="Source connector type")
    source_system_name: Optional[str] = Field(None, max_length=200, description="Source system name")


class SaveAsSourceTableResponse(BaseModel):
    """Response after creating a source table."""
    success: bool = True
    source_table_def_id: Optional[str] = None
    table_name: Optional[str] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    column_definitions: Optional[list[dict[str, Any]]] = None
    message: str = ""
