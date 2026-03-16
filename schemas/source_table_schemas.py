"""
Phase 2 Source Table Schemas

Additional Pydantic schemas for source table generation and management.
These extend the base schemas from Phase 1.

Location: schemas/source_table_schemas.py
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict


# ==============================================================================
# ENUMS
# ==============================================================================

class SourceTableGenerationStatus(str, Enum):
    """Status of source table generation."""
    PENDING = "pending"
    EXTRACTING = "extracting"
    CREATING = "creating"
    LOADING = "loading"
    CREATED = "created"
    FAILED = "failed"
    DROPPED = "dropped"


class InferredDataType(str, Enum):
    """Inferred data types from schema extraction."""
    STRING = "string"
    TEXT = "text"
    INTEGER = "integer"
    BIGINT = "bigint"
    DECIMAL = "decimal"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    UUID = "uuid"
    JSON = "json"


# ==============================================================================
# COLUMN SCHEMA MODELS
# ==============================================================================

class ColumnDefinition(BaseModel):
    """Definition of a single column extracted from source file."""
    model_config = ConfigDict(protected_namespaces=())
    
    position: int = Field(..., description="Column position (1-based)")
    name: str = Field(..., description="Cleaned column name for PostgreSQL")
    original_name: str = Field(..., description="Original column name from file")
    inferred_type: InferredDataType = Field(..., description="Inferred data type")
    pg_type: str = Field(..., description="PostgreSQL type definition")
    type_confidence: float = Field(..., ge=0, le=1, description="Confidence score for type inference")
    type_details: Optional[Dict[str, Any]] = Field(default=None, description="Additional type inference details")
    is_nullable: bool = Field(default=True, description="Whether column allows NULL values")
    null_count: int = Field(default=0, description="Number of NULL values in sample")
    null_percentage: float = Field(default=0, description="Percentage of NULL values")
    non_null_count: int = Field(default=0, description="Number of non-NULL values")
    max_length: Optional[int] = Field(default=None, description="Maximum string length")
    unique_count: Optional[int] = Field(default=None, description="Count of unique values")
    patterns_detected: Optional[List[str]] = Field(default=None, description="Detected data patterns")
    sample_values: Optional[List[str]] = Field(default=None, description="Sample values from column")


class SchemaExtractionResult(BaseModel):
    """Result of schema extraction from a source file."""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether extraction succeeded")
    columns: Optional[List[ColumnDefinition]] = Field(default=None, description="Extracted column definitions")
    row_count: Optional[int] = Field(default=None, description="Total rows in file")
    column_count: Optional[int] = Field(default=None, description="Number of columns")
    sample_data: Optional[List[Dict[str, Any]]] = Field(default=None, description="Sample rows for preview")
    file_hash: Optional[str] = Field(default=None, description="SHA256 hash of file")
    original_headers: Optional[List[str]] = Field(default=None, description="Original column headers")
    extracted_at: Optional[datetime] = Field(default=None, description="Extraction timestamp")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


# ==============================================================================
# SOURCE TABLE GENERATION REQUEST/RESPONSE
# ==============================================================================

class GenerateSourceTableRequest(BaseModel):
    """Request to generate a source table from a file."""
    model_config = ConfigDict(protected_namespaces=())
    
    file_id: UUID = Field(..., description="UUID of the file in file_catalog")
    project_id: UUID = Field(..., description="UUID of the project")
    entity_name: str = Field(
        ..., 
        min_length=1, 
        max_length=50,
        description="Entity name for table naming (e.g., 'customers', 'suppliers')"
    )
    table_name_override: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Optional custom table name (overrides generated name)"
    )
    version: str = Field(
        default="v1",
        max_length=10,
        description="Version string for table naming"
    )
    load_data: bool = Field(
        default=True,
        description="Whether to load data into the created table"
    )


class GenerateSourceTableResponse(BaseModel):
    """Response from source table generation."""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether generation succeeded")
    source_table_id: Optional[str] = Field(default=None, description="UUID of created source table definition")
    table_name: Optional[str] = Field(default=None, description="Name of created table")
    schema: Optional[str] = Field(default="public", description="Database schema")
    column_count: Optional[int] = Field(default=None, description="Number of columns")
    row_count: Optional[int] = Field(default=None, description="Number of rows loaded")
    columns: Optional[List[ColumnDefinition]] = Field(default=None, description="Column definitions")
    ddl: Optional[str] = Field(default=None, description="Generated DDL statement")
    generation_status: Optional[SourceTableGenerationStatus] = Field(default=None, description="Generation status")
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


class PreviewSourceTableRequest(BaseModel):
    """Request to preview source table DDL without creating."""
    model_config = ConfigDict(protected_namespaces=())
    
    file_id: UUID = Field(..., description="UUID of the file in file_catalog")
    project_id: UUID = Field(..., description="UUID of the project")
    entity_name: str = Field(..., min_length=1, max_length=50, description="Entity name")
    table_name_override: Optional[str] = Field(default=None, max_length=100, description="Custom table name")
    version: str = Field(default="v1", max_length=10, description="Version string")


class PreviewSourceTableResponse(BaseModel):
    """Response from source table DDL preview."""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether preview succeeded")
    table_name: Optional[str] = Field(default=None, description="Generated table name")
    table_exists: Optional[bool] = Field(default=None, description="Whether table already exists")
    ddl: Optional[str] = Field(default=None, description="Generated DDL statement")
    columns: Optional[List[ColumnDefinition]] = Field(default=None, description="Column definitions")
    column_count: Optional[int] = Field(default=None, description="Number of columns")
    estimated_row_count: Optional[int] = Field(default=None, description="Estimated row count")
    sample_data: Optional[List[Dict[str, Any]]] = Field(default=None, description="Sample data preview")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


# ==============================================================================
# SOURCE TABLE DATA OPERATIONS
# ==============================================================================

class ReloadSourceTableRequest(BaseModel):
    """Request to reload data into an existing source table."""
    model_config = ConfigDict(protected_namespaces=())
    
    source_table_id: UUID = Field(..., description="UUID of the source table definition")
    truncate_first: bool = Field(default=True, description="Whether to truncate existing data first")


class ReloadSourceTableResponse(BaseModel):
    """Response from source table data reload."""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether reload succeeded")
    rows_loaded: Optional[int] = Field(default=None, description="Number of rows loaded")
    table_name: Optional[str] = Field(default=None, description="Table name")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


class DropSourceTableRequest(BaseModel):
    """Request to drop a source table."""
    model_config = ConfigDict(protected_namespaces=())
    
    source_table_id: UUID = Field(..., description="UUID of the source table definition")
    force: bool = Field(default=False, description="Force drop even if mappings exist")


class DropSourceTableResponse(BaseModel):
    """Response from source table drop."""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether drop succeeded")
    table_name: Optional[str] = Field(default=None, description="Dropped table name")
    message: Optional[str] = Field(default=None, description="Success message")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


# ==============================================================================
# SCHEMA EXTRACTION ENDPOINT
# ==============================================================================

class ExtractSchemaRequest(BaseModel):
    """Request to extract schema from a file without creating table."""
    model_config = ConfigDict(protected_namespaces=())
    
    file_id: UUID = Field(..., description="UUID of the file in file_catalog")
    sheet_name: Optional[str] = Field(default=None, description="Excel sheet name (optional)")
    sample_rows: int = Field(default=1000, ge=100, le=10000, description="Number of rows to sample")
    header_row: int = Field(default=0, ge=0, description="Row index containing headers")


class ExtractSchemaResponse(BaseModel):
    """Response from schema extraction."""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether extraction succeeded")
    file_id: Optional[str] = Field(default=None, description="File ID")
    columns: Optional[List[ColumnDefinition]] = Field(default=None, description="Extracted columns")
    row_count: Optional[int] = Field(default=None, description="Total rows")
    column_count: Optional[int] = Field(default=None, description="Total columns")
    sample_data: Optional[List[Dict[str, Any]]] = Field(default=None, description="Sample data")
    file_hash: Optional[str] = Field(default=None, description="File hash")
    extracted_at: Optional[datetime] = Field(default=None, description="Extraction timestamp")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


# ==============================================================================
# SOURCE TABLE QUERY/LIST RESPONSES
# ==============================================================================

class SourceTableSummary(BaseModel):
    """Summary information for a source table."""
    model_config = ConfigDict(protected_namespaces=())
    
    id: UUID = Field(..., description="Source table definition ID")
    project_id: UUID = Field(..., description="Project ID")
    table_name: str = Field(..., description="Table name in clientdata")
    entity_name: str = Field(..., description="Entity name")
    table_version: str = Field(..., description="Version string")
    column_count: int = Field(..., description="Number of columns")
    row_count: int = Field(..., description="Number of rows")
    generation_status: SourceTableGenerationStatus = Field(..., description="Generation status")
    is_active: bool = Field(..., description="Whether table is active")
    created_at: datetime = Field(..., description="Creation timestamp")
    file_id: Optional[UUID] = Field(default=None, description="Source file ID")


class SourceTableDetail(BaseModel):
    """Detailed information for a source table."""
    model_config = ConfigDict(protected_namespaces=())
    
    id: UUID = Field(..., description="Source table definition ID")
    project_id: UUID = Field(..., description="Project ID")
    file_catalog_id: Optional[UUID] = Field(default=None, description="Source file ID")
    entity_name: str = Field(..., description="Entity name")
    table_name: str = Field(..., description="Table name in clientdata")
    table_schema: str = Field(default="public", description="Database schema")
    table_version: str = Field(..., description="Version string")
    column_definitions: List[ColumnDefinition] = Field(..., description="Column definitions")
    column_count: int = Field(..., description="Number of columns")
    row_count: int = Field(..., description="Number of rows")
    generation_status: SourceTableGenerationStatus = Field(..., description="Generation status")
    ddl_statement: Optional[str] = Field(default=None, description="Original DDL")
    is_active: bool = Field(..., description="Whether table is active")
    last_refreshed_at: Optional[datetime] = Field(default=None, description="Last data refresh")
    created_at: datetime = Field(..., description="Creation timestamp")
    created_by: Optional[str] = Field(default=None, description="Creator username")
    updated_at: Optional[datetime] = Field(default=None, description="Last update timestamp")


class ListSourceTablesResponse(BaseModel):
    """Response for listing source tables."""
    model_config = ConfigDict(protected_namespaces=())
    
    tables: List[SourceTableSummary] = Field(..., description="List of source tables")
    total_count: int = Field(..., description="Total count")
    page: int = Field(default=1, description="Current page")
    page_size: int = Field(default=50, description="Page size")


# ==============================================================================
# SOURCE TABLE DATA QUERY
# ==============================================================================

class QuerySourceTableRequest(BaseModel):
    """Request to query data from a source table."""
    model_config = ConfigDict(protected_namespaces=())
    
    source_table_id: UUID = Field(..., description="Source table definition ID")
    columns: Optional[List[str]] = Field(default=None, description="Columns to select (None = all)")
    where_clause: Optional[str] = Field(default=None, description="WHERE clause (sanitized)")
    order_by: Optional[str] = Field(default=None, description="ORDER BY column")
    order_desc: bool = Field(default=False, description="Order descending")
    limit: int = Field(default=100, ge=1, le=10000, description="Row limit")
    offset: int = Field(default=0, ge=0, description="Row offset")


class QuerySourceTableResponse(BaseModel):
    """Response from source table query."""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether query succeeded")
    table_name: Optional[str] = Field(default=None, description="Table name")
    rows: Optional[List[Dict[str, Any]]] = Field(default=None, description="Query results")
    row_count: Optional[int] = Field(default=None, description="Rows returned")
    total_rows: Optional[int] = Field(default=None, description="Total rows in table")
    columns: Optional[List[str]] = Field(default=None, description="Columns returned")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")
