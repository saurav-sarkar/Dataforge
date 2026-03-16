"""
Pydantic schemas for Table Registry and Field Mapping System

These schemas support:
- Source table definitions (Phase 1 + Phase 2 generation)
- Load table definitions  
- Reference table definitions
- Source-to-load mappings
- Field mapping details
"""
from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from enum import Enum


# =============================================================================
# ENUMS
# =============================================================================

class TableGenerationStatus(str, Enum):
    """Status of table generation in clientdata"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    EXTRACTING = "extracting"
    CREATING = "creating"
    LOADING = "loading"
    CREATED = "created"
    FAILED = "failed"
    DROPPED = "dropped"


class ExtractionStatus(str, Enum):
    """Status of reference data extraction"""
    PENDING = "pending"
    EXTRACTING = "extracting"
    COMPLETED = "completed"
    FAILED = "failed"
    STALE = "stale"
    ACTIVE = "active"


class MappingStatus(str, Enum):
    """Status of field mapping configuration"""
    DRAFT = "draft"
    REVIEW = "review"
    APPROVED = "approved"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    REJECTED = "rejected"


class MappingType(str, Enum):
    """Types of field mappings"""
    DIRECT = "direct"
    TRANSFORM = "transform"
    CONSTANT = "constant"
    LOOKUP = "lookup"
    CONCATENATE = "concatenate"
    CONDITIONAL = "conditional"
    EXPRESSION = "expression"
    UNMAPPED = "unmapped"


class RelationshipType(str, Enum):
    """Relationship type between source and load tables"""
    ONE_TO_ONE = "one_to_one"
    ONE_TO_MANY = "one_to_many"


class ColumnDataType(str, Enum):
    """Standard column data types"""
    STRING = "string"
    INTEGER = "integer"
    BIGINT = "bigint"
    DECIMAL = "decimal"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    TEXT = "text"
    JSON = "json"
    UUID = "uuid"


class InferredDataType(str, Enum):
    """Inferred data types from schema extraction (Phase 2)"""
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


# =============================================================================
# COLUMN DEFINITION SCHEMAS
# =============================================================================

class ColumnDefinition(BaseModel):
    """Schema for a single column definition"""
    name: str = Field(..., max_length=200, description="Column name")
    data_type: str = Field(..., max_length=50, description="SQL data type")
    max_length: Optional[int] = Field(None, description="Max length for varchar")
    precision: Optional[int] = Field(None, description="Numeric precision")
    scale: Optional[int] = Field(None, description="Numeric scale")
    nullable: bool = Field(True, description="Whether column allows NULL")
    default_value: Optional[str] = Field(None, description="Default value")
    is_primary_key: bool = Field(False, description="Is part of primary key")
    position: int = Field(..., description="Column position/order")
    description: Optional[str] = Field(None, description="Column description")
    
    # Source metadata (for source tables)
    source_column_name: Optional[str] = Field(None, description="Original column name from source")
    detected_pattern: Optional[str] = Field(None, description="Detected data pattern")
    sample_values: Optional[List[str]] = Field(None, description="Sample values")
    
    # API metadata (for load tables)
    api_field_path: Optional[str] = Field(None, description="Path in API payload")
    is_required_by_api: Optional[bool] = Field(None, description="Required by Oracle API")

    model_config = ConfigDict(from_attributes=True)


class ExtractedColumnDefinition(BaseModel):
    """Column definition extracted from source file (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    position: int = Field(..., description="Column position (1-based)")
    name: str = Field(..., description="Cleaned column name for PostgreSQL")
    original_name: Optional[str] = Field(default=None, description="Original column name from file")
    inferred_type: Optional[str] = Field(default=None, description="Inferred data type")
    pg_type: str = Field(..., description="PostgreSQL type definition")
    type_confidence: Optional[float] = Field(default=None, ge=0, le=1, description="Type inference confidence")
    type_details: Optional[Dict[str, Any]] = Field(default=None, description="Type inference details")
    is_nullable: bool = Field(default=True, description="Whether column allows NULL")
    null_count: Optional[int] = Field(default=None, description="Number of NULL values")
    null_percentage: Optional[float] = Field(default=None, description="Percentage of NULL values")
    non_null_count: Optional[int] = Field(default=None, description="Number of non-NULL values")
    max_length: Optional[int] = Field(default=None, description="Maximum string length")
    unique_count: Optional[int] = Field(default=None, description="Count of unique values")
    patterns_detected: Optional[List[str]] = Field(default=None, description="Detected patterns")
    sample_values: Optional[List[str]] = Field(default=None, description="Sample values")


# =============================================================================
# SOURCE TABLE DEFINITIONS
# =============================================================================

class SourceTableDefinitionBase(BaseModel):
    """Base schema for source table definitions"""
    table_name: str = Field(..., max_length=200, description="Table name in clientdata")
    schema_name: str = Field("public", max_length=100, description="Schema name")
    display_name: Optional[str] = Field(None, max_length=200, description="Display name")
    description: Optional[str] = Field(None, description="Description")
    entity_type_id: Optional[UUID] = Field(None, description="Entity type reference")
    entity_type_code: Optional[str] = Field(None, max_length=100, description="Entity type code")


class SourceTableDefinitionCreate(SourceTableDefinitionBase):
    """Schema for creating a source table definition"""
    project_id: UUID = Field(..., description="Project ID")
    source_file_id: Optional[UUID] = Field(None, description="Source file reference")
    source_file_path: Optional[str] = Field(None, max_length=500, description="MinIO file path")
    source_file_name: Optional[str] = Field(None, max_length=255, description="Original file name")
    column_definitions: List[ColumnDefinition] = Field(..., description="Column definitions")
    primary_key_columns: Optional[List[str]] = Field(None, description="Primary key columns")
    created_by: Optional[str] = Field(None, max_length=100, description="Creator")


class SourceTableDefinitionUpdate(BaseModel):
    """Schema for updating a source table definition"""
    display_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    column_definitions: Optional[List[ColumnDefinition]] = None
    primary_key_columns: Optional[List[str]] = None
    is_active: Optional[bool] = None


class SourceTableDefinitionResponse(SourceTableDefinitionBase):
    """Schema for source table definition response"""
    id: UUID
    project_id: UUID
    source_file_id: Optional[UUID] = None
    source_file_path: Optional[str] = None
    source_file_name: Optional[str] = None
    column_definitions: Optional[List[Dict[str, Any]]] = None
    primary_key_columns: Optional[List[str]] = None
    row_count: Optional[int] = 0
    column_count: Optional[int] = None
    total_columns: Optional[int] = None
    generation_status: Optional[TableGenerationStatus] = TableGenerationStatus.CREATED
    generation_error: Optional[str] = None
    generated_ddl: Optional[str] = None
    table_version: Optional[str] = "v1"
    version: Optional[int] = None
    entity_name: Optional[str] = None
    file_catalog_id: Optional[UUID] = None
    is_active: bool = True
    last_refreshed_at: Optional[datetime] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# LOAD TABLE DEFINITIONS
# =============================================================================

class LoadTableDefinitionBase(BaseModel):
    """Base schema for load table definitions"""
    table_name: str = Field(..., max_length=200, description="Table name in clientdata")
    schema_name: str = Field("public", max_length=100, description="Schema name")
    display_name: Optional[str] = Field(None, max_length=200, description="Display name")
    description: Optional[str] = Field(None, description="Description")


class LoadTableDefinitionCreate(LoadTableDefinitionBase):
    """Schema for creating a load table definition"""
    endpoint_id: UUID = Field(..., description="Oracle Fusion endpoint ID")
    project_id: Optional[UUID] = Field(None, description="Project ID")
    source_schema_id: Optional[UUID] = Field(None, description="Source schema ID")
    column_definitions: List[ColumnDefinition] = Field(..., description="Column definitions")
    api_field_mappings: Optional[Dict[str, Any]] = Field(None, description="API field mappings")
    required_columns: Optional[List[str]] = Field(None, description="Required columns")
    created_by: Optional[str] = Field(None, max_length=100, description="Creator")


class LoadTableDefinitionUpdate(BaseModel):
    """Schema for updating a load table definition"""
    display_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    column_definitions: Optional[List[ColumnDefinition]] = None
    api_field_mappings: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class LoadTableDefinitionResponse(LoadTableDefinitionBase):
    """Schema for load table definition response"""
    id: UUID
    project_id: Optional[UUID] = None
    endpoint_id: Optional[UUID] = None
    oracle_object_name: Optional[str] = None
    oracle_api_name: Optional[str] = None
    column_definitions: Optional[List[Dict[str, Any]]] = None
    required_fields: Optional[Any] = None
    reference_data_requirements: Optional[Dict[str, Any]] = None
    is_active: bool = True
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# REFERENCE TABLE DEFINITIONS
# =============================================================================

class ReferenceTableDefinitionBase(BaseModel):
    """Base schema for reference table definitions"""
    table_name: str = Field(..., max_length=200, description="Table name in clientdata")
    display_name: Optional[str] = Field(None, max_length=200, description="Display name")
    description: Optional[str] = Field(None, description="Description")
    source_object_name: Optional[str] = Field(None, max_length=200, description="Oracle source object name")


class ReferenceTableDefinitionCreate(ReferenceTableDefinitionBase):
    """Schema for creating a reference table definition"""
    oracle_api_config_id: UUID = Field(..., description="Oracle API config ID")
    project_id: Optional[UUID] = Field(None, description="Project ID")
    extraction_query: Optional[str] = Field(None, description="Custom extraction query")
    extraction_filters: Optional[Dict[str, Any]] = Field(None, description="Extraction filters")
    extraction_fields: Optional[List[str]] = Field(None, description="Fields to extract")
    column_definitions: Optional[List[ColumnDefinition]] = Field(None, description="Column definitions")
    created_by: Optional[str] = Field(None, max_length=100, description="Creator")


class ReferenceTableDefinitionUpdate(BaseModel):
    """Schema for updating a reference table definition"""
    display_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    extraction_query: Optional[str] = None
    extraction_filters: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class ReferenceTableDefinitionResponse(ReferenceTableDefinitionBase):
    """Schema for reference table definition response"""
    id: UUID
    oracle_api_config_id: Optional[UUID] = None
    config_id: Optional[UUID] = None  # Alias for oracle_api_config_id
    project_id: Optional[UUID] = None
    reference_type: str = "oracle_data"
    extraction_query: Optional[str] = None
    extraction_filters: Optional[Dict[str, Any]] = None
    extraction_fields: Optional[List[str]] = None
    column_definitions: Optional[Union[List[Dict[str, Any]], Dict[str, Any]]] = None
    key_columns: Optional[List[str]] = None
    column_count: int = 0
    row_count: int = 0
    extraction_status: ExtractionStatus
    extraction_error: Optional[str] = None
    last_extracted_at: Optional[datetime] = None
    table_version: str = "v1"
    is_active: bool = True
    is_system: bool = False
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# FIELD MAPPING DETAIL
# =============================================================================

class FieldMappingDetailBase(BaseModel):
    """Base schema for field mapping details"""
    source_column: str = Field(..., max_length=200, description="Source column name")
    target_column: str = Field(..., max_length=200, description="Target/load column name")
    mapping_type: MappingType = Field(MappingType.DIRECT, description="Mapping type")
    is_required: bool = Field(False, description="Is target column required")


class FieldMappingDetailCreate(FieldMappingDetailBase):
    """Schema for creating a field mapping detail"""
    mapping_id: UUID = Field(..., description="Parent mapping ID")
    max_length: Optional[int] = Field(None, description="Max length constraint")
    transform_rule: Optional[Dict[str, Any]] = Field(None, description="Transform rule config")
    default_value: Optional[str] = Field(None, max_length=500, description="Default value")
    lookup_config: Optional[Dict[str, Any]] = Field(None, description="Lookup configuration")
    conditional_logic: Optional[Dict[str, Any]] = Field(None, description="Conditional logic")
    ai_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="AI confidence score")
    ai_reasoning: Optional[str] = Field(None, description="AI reasoning")
    ai_alternatives: Optional[List[Dict[str, Any]]] = Field(None, description="AI alternatives")
    created_by: Optional[str] = Field(None, max_length=100, description="Creator")


class FieldMappingDetailUpdate(BaseModel):
    """Schema for updating a field mapping detail"""
    source_column: Optional[str] = Field(None, max_length=200)
    target_column: Optional[str] = Field(None, max_length=200)
    mapping_type: Optional[MappingType] = None
    is_required: Optional[bool] = None
    max_length: Optional[int] = None
    transform_rule: Optional[Dict[str, Any]] = None
    default_value: Optional[str] = Field(None, max_length=500)
    lookup_config: Optional[Dict[str, Any]] = None
    conditional_logic: Optional[Dict[str, Any]] = None
    user_modified: Optional[bool] = None
    modification_reason: Optional[str] = None


class FieldMappingDetailResponse(FieldMappingDetailBase):
    """Schema for field mapping detail response"""
    id: UUID
    mapping_id: UUID
    is_required: bool
    max_length: Optional[int] = None
    transform_rule: Optional[Dict[str, Any]] = None
    default_value: Optional[str] = None
    lookup_config: Optional[Dict[str, Any]] = None
    conditional_logic: Optional[Dict[str, Any]] = None
    ai_confidence: Optional[float] = None
    ai_reasoning: Optional[str] = None
    ai_alternatives: Optional[List[Dict[str, Any]]] = None
    user_modified: bool
    modified_by: Optional[str] = None
    modified_at: Optional[datetime] = None
    modification_reason: Optional[str] = None
    validation_status: Optional[str] = None
    validation_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# SOURCE TO LOAD MAPPINGS
# =============================================================================

class SourceToLoadMappingBase(BaseModel):
    """Base schema for source-to-load mapping configuration"""
    mapping_name: str = Field(..., max_length=200, description="Mapping name")
    mapping_code: Optional[str] = Field(None, max_length=100, description="Mapping code")
    description: Optional[str] = Field(None, description="Description")
    relationship_type: RelationshipType = Field(RelationshipType.ONE_TO_ONE, description="Relationship type")


class SourceToLoadMappingCreate(SourceToLoadMappingBase):
    """Schema for creating a source-to-load mapping"""
    project_id: UUID = Field(..., description="Project ID")
    source_table_id: UUID = Field(..., description="Source table definition ID")
    load_table_id: UUID = Field(..., description="Load table definition ID")
    endpoint_id: Optional[UUID] = Field(None, description="Endpoint ID")
    source_key_columns: Optional[List[str]] = Field(None, description="Source key columns")
    cardinality_config: Optional[Dict[str, Any]] = Field(None, description="Cardinality config")
    field_mappings: Dict[str, Any] = Field(..., description="Field mappings summary")
    reference_joins: Optional[Dict[str, Any]] = Field(None, description="Reference table joins")
    transform_rules: Optional[Dict[str, Any]] = Field(None, description="Transform rules")
    default_values: Optional[Dict[str, Any]] = Field(None, description="Default values")
    validation_rules: Optional[Dict[str, Any]] = Field(None, description="Validation rules")
    created_by: Optional[str] = Field(None, max_length=100, description="Creator")


class SourceToLoadMappingUpdate(BaseModel):
    """Schema for updating a source-to-load mapping"""
    mapping_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    relationship_type: Optional[RelationshipType] = None
    source_key_columns: Optional[List[str]] = None
    cardinality_config: Optional[Dict[str, Any]] = None
    field_mappings: Optional[Dict[str, Any]] = None
    reference_joins: Optional[Dict[str, Any]] = None
    transform_rules: Optional[Dict[str, Any]] = None
    default_values: Optional[Dict[str, Any]] = None
    validation_rules: Optional[Dict[str, Any]] = None
    status: Optional[MappingStatus] = None
    is_active: Optional[bool] = None


class SourceToLoadMappingResponse(SourceToLoadMappingBase):
    """Schema for source-to-load mapping response"""
    id: UUID
    project_id: UUID
    source_table_id: UUID
    load_table_id: UUID
    endpoint_id: Optional[UUID] = None
    source_key_columns: Optional[List[str]] = None
    cardinality_config: Optional[Dict[str, Any]] = None
    field_mappings: Dict[str, Any]
    mapped_field_count: int = 0
    unmapped_source_fields: Optional[List[str]] = None
    unmapped_required_targets: Optional[List[str]] = None
    reference_joins: Optional[Dict[str, Any]] = None
    transform_rules: Optional[Dict[str, Any]] = None
    default_values: Optional[Dict[str, Any]] = None
    validation_rules: Optional[Dict[str, Any]] = None
    last_validation_at: Optional[datetime] = None
    validation_errors: Optional[Dict[str, Any]] = None
    status: MappingStatus
    mapping_version: str
    is_active: bool
    submitted_for_review_at: Optional[datetime] = None
    submitted_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    approved_by: Optional[str] = None
    rejection_reason: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# MAPPING APPROVAL WORKFLOW
# =============================================================================

class MappingSubmitForReview(BaseModel):
    """Schema for submitting mapping for review"""
    notes: Optional[str] = Field(None, description="Submission notes")


class MappingApproval(BaseModel):
    """Schema for approving/rejecting a mapping"""
    approved: bool = Field(..., description="Approve or reject")
    rejection_reason: Optional[str] = Field(None, description="Reason if rejected")
    notes: Optional[str] = Field(None, description="Approval notes")


# =============================================================================
# MAPPING VALIDATION
# =============================================================================

class MappingValidationResult(BaseModel):
    """Result of mapping validation"""
    is_valid: bool = Field(..., description="Overall validity")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="Validation errors")
    warnings: List[Dict[str, Any]] = Field(default_factory=list, description="Validation warnings")
    unmapped_required_fields: List[str] = Field(default_factory=list, description="Unmapped required fields")
    unmapped_source_fields: List[str] = Field(default_factory=list, description="Unmapped source fields")
    mapping_coverage_percent: float = Field(0.0, description="Percentage of fields mapped")


# =============================================================================
# GENERATE TABLE REQUEST/RESPONSE (Phase 1)
# =============================================================================

class GenerateLoadTableRequest(BaseModel):
    """Request to generate a load table from endpoint schema"""
    endpoint_id: UUID = Field(..., description="Endpoint ID")
    project_id: Optional[UUID] = Field(None, description="Project ID")
    table_name_override: Optional[str] = Field(None, max_length=200, description="Override table name")
    include_standard_columns: bool = Field(True, description="Include standard tracking columns")
    created_by: Optional[str] = Field(None, max_length=100)


class GenerateLoadTableResponse(BaseModel):
    """Response from load table generation"""
    success: bool
    load_table_id: Optional[UUID] = None
    table_name: Optional[str] = None
    schema_name: Optional[str] = None
    column_count: int = 0
    required_column_count: int = 0
    generated_ddl: Optional[str] = None
    error_message: Optional[str] = None


class ExtractReferenceDataRequest(BaseModel):
    """Request to extract reference data from Oracle Fusion"""
    config_id: UUID = Field(..., description="Oracle API config ID")
    object_name: str = Field(..., max_length=200, description="Object to extract")
    project_id: Optional[UUID] = Field(None, description="Project ID")
    extraction_query: Optional[str] = Field(None, description="Custom extraction query")
    extraction_filters: Optional[Dict[str, Any]] = Field(None, description="Filters")
    extraction_fields: Optional[List[str]] = Field(None, description="Fields to extract")
    table_name_override: Optional[str] = Field(None, max_length=200, description="Override table name")
    created_by: Optional[str] = Field(None, max_length=100)


class ExtractReferenceDataResponse(BaseModel):
    """Response from reference data extraction"""
    success: bool
    reference_table_id: Optional[UUID] = None
    table_name: Optional[str] = None
    row_count: int = 0
    column_count: int = 0
    extraction_status: Optional[ExtractionStatus] = None
    extraction_duration_seconds: Optional[int] = None
    error_message: Optional[str] = None


# =============================================================================
# PHASE 2: SOURCE TABLE GENERATION SCHEMAS
# =============================================================================

class GenerateSourceTableRequest(BaseModel):
    """Request to generate a source table from a file (Phase 2)"""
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
    """Response from source table generation (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether generation succeeded")
    source_table_id: Optional[str] = Field(default=None, description="UUID of created source table definition")
    table_name: Optional[str] = Field(default=None, description="Name of created table")
    schema_name: Optional[str] = Field(default="public", description="Database schema")
    column_count: Optional[int] = Field(default=None, description="Number of columns")
    row_count: Optional[int] = Field(default=None, description="Number of rows loaded")
    columns: Optional[List[ExtractedColumnDefinition]] = Field(default=None, description="Column definitions")
    ddl: Optional[str] = Field(default=None, description="Generated DDL statement")
    generation_status: Optional[TableGenerationStatus] = Field(default=None, description="Generation status")
    created_at: Optional[datetime] = Field(default=None, description="Creation timestamp")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


class PreviewSourceTableRequest(BaseModel):
    """Request to preview source table DDL without creating (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    file_id: UUID = Field(..., description="UUID of the file in file_catalog")
    project_id: UUID = Field(..., description="UUID of the project")
    entity_name: str = Field(..., min_length=1, max_length=50, description="Entity name")
    table_name_override: Optional[str] = Field(default=None, max_length=100, description="Custom table name")
    version: str = Field(default="v1", max_length=10, description="Version string")


class PreviewSourceTableResponse(BaseModel):
    """Response from source table DDL preview (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether preview succeeded")
    table_name: Optional[str] = Field(default=None, description="Generated table name")
    table_exists: Optional[bool] = Field(default=None, description="Whether table already exists")
    ddl: Optional[str] = Field(default=None, description="Generated DDL statement")
    columns: Optional[List[ExtractedColumnDefinition]] = Field(default=None, description="Column definitions")
    column_count: Optional[int] = Field(default=None, description="Number of columns")
    estimated_row_count: Optional[int] = Field(default=None, description="Estimated row count")
    sample_data: Optional[List[Dict[str, Any]]] = Field(default=None, description="Sample data preview")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


class ExtractSchemaRequest(BaseModel):
    """Request to extract schema from a file without creating table (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    file_id: UUID = Field(..., description="UUID of the file in file_catalog")
    sheet_name: Optional[str] = Field(default=None, description="Excel sheet name (optional)")
    sample_rows: int = Field(default=1000, ge=100, le=10000, description="Number of rows to sample")
    header_row: int = Field(default=0, ge=0, description="Row index containing headers")


class ExtractSchemaResponse(BaseModel):
    """Response from schema extraction (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether extraction succeeded")
    file_id: Optional[str] = Field(default=None, description="File ID")
    columns: Optional[List[ExtractedColumnDefinition]] = Field(default=None, description="Extracted columns")
    row_count: Optional[int] = Field(default=None, description="Total rows")
    column_count: Optional[int] = Field(default=None, description="Total columns")
    sample_data: Optional[List[Dict[str, Any]]] = Field(default=None, description="Sample data")
    file_hash: Optional[str] = Field(default=None, description="File hash")
    extracted_at: Optional[datetime] = Field(default=None, description="Extraction timestamp")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


class ReloadSourceTableRequest(BaseModel):
    """Request to reload data into an existing source table (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    source_table_id: UUID = Field(..., description="UUID of the source table definition")
    truncate_first: bool = Field(default=True, description="Whether to truncate existing data first")


class ReloadSourceTableResponse(BaseModel):
    """Response from source table data reload (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether reload succeeded")
    rows_loaded: Optional[int] = Field(default=None, description="Number of rows loaded")
    table_name: Optional[str] = Field(default=None, description="Table name")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


class DropSourceTableRequest(BaseModel):
    """Request to drop a source table (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    source_table_id: UUID = Field(..., description="UUID of the source table definition")
    force: bool = Field(default=False, description="Force drop even if mappings exist")


class DropSourceTableResponse(BaseModel):
    """Response from source table drop (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    success: bool = Field(..., description="Whether drop succeeded")
    table_name: Optional[str] = Field(default=None, description="Dropped table name")
    message: Optional[str] = Field(default=None, description="Success message")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


class QuerySourceTableRequest(BaseModel):
    """Request to query data from a source table (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())
    
    source_table_id: UUID = Field(..., description="Source table definition ID")
    columns: Optional[List[str]] = Field(default=None, description="Columns to select (None = all)")
    where_clause: Optional[str] = Field(default=None, description="WHERE clause (sanitized)")
    order_by: Optional[str] = Field(default=None, description="ORDER BY column")
    order_desc: bool = Field(default=False, description="Order descending")
    limit: int = Field(default=100, ge=1, le=10000, description="Row limit")
    offset: int = Field(default=0, ge=0, description="Row offset")


class QuerySourceTableResponse(BaseModel):
    """Response from source table query (Phase 2)"""
    model_config = ConfigDict(protected_namespaces=())

    success: bool = Field(..., description="Whether query succeeded")
    table_name: Optional[str] = Field(default=None, description="Table name")
    rows: Optional[List[Dict[str, Any]]] = Field(default=None, description="Query results")
    row_count: Optional[int] = Field(default=None, description="Rows returned")
    total_rows: Optional[int] = Field(default=None, description="Total rows in table")
    columns: Optional[List[str]] = Field(default=None, description="Columns returned")
    error_message: Optional[str] = Field(default=None, description="Error message if failed")


# =============================================================================
# PHASE 4: MAPPING CRUD SCHEMAS
# =============================================================================

class CreateMappingRequest(BaseModel):
    """Request to create a source-to-load mapping with auto-scaffolded field details"""
    project_id: UUID = Field(..., description="Project ID")
    source_table_id: UUID = Field(..., description="Source table definition ID")
    load_table_id: UUID = Field(..., description="Load table definition ID")
    mapping_name: str = Field(..., max_length=200, description="Mapping name")
    description: Optional[str] = Field(None, description="Description")


class FieldMappingBulkItem(BaseModel):
    """Single field mapping item for bulk save"""
    id: Optional[UUID] = Field(None, description="Field mapping ID (None = new)")
    target_field_name: str = Field(..., max_length=200, description="Target column name")
    target_field_type: str = Field("VARCHAR", max_length=50, description="Target column type")
    source_field_name: Optional[str] = Field(None, max_length=200, description="Source column name")
    mapping_type: str = Field("unmapped", max_length=50, description="Mapping type")
    is_required: bool = Field(False, description="Is target column required")
    constant_value: Optional[str] = Field(None, max_length=500, description="Constant value")
    default_value: Optional[str] = Field(None, max_length=500, description="Default value if source is null")
    lookup_config: Optional[Dict[str, Any]] = Field(None, description="Lookup configuration")
    transformation_rule: Optional[Dict[str, Any]] = Field(None, description="Transformation rule")
    reference_table_id: Optional[UUID] = Field(None, description="Reference table for lookup")
    source_fields: Optional[Dict[str, Any]] = Field(None, description="Multi-source field config (e.g. concatenate)")


class FieldMappingBulkSaveRequest(BaseModel):
    """Bulk save all field mappings for a mapping"""
    field_mappings: List[FieldMappingBulkItem] = Field(..., description="Field mapping items")
