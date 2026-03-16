"""
Oracle Fusion Loader Pydantic Schemas

Validation schemas for API requests and responses.
Supports SQLAlchemy 2.0 models with Pydantic v2.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ========================================
# Oracle Fusion Endpoint Schemas
# ========================================

class OracleFusionEndpointBase(BaseModel):
    """Base schema for Oracle Fusion Endpoint."""
    endpoint_code: str = Field(..., max_length=100, description="Unique endpoint code")
    endpoint_name: str = Field(..., max_length=200, description="Endpoint display name")
    description: Optional[str] = Field(None, description="Endpoint description")

    # Project scope
    project_id: Optional[UUID] = Field(None, description="Project ID (scopes endpoint to a project)")

    # Entity mapping
    erp_system_id: Optional[UUID] = Field(None, description="ERP system ID")
    erp_module_id: Optional[UUID] = Field(None, description="ERP module ID")
    entity_type_id: Optional[UUID] = Field(None, description="Entity type ID")
    entity_sub_type_id: Optional[UUID] = Field(None, description="Entity sub-type ID")
    
    # Protocol
    protocol: str = Field(..., description="REST or SOAP")
    
    # REST configuration
    rest_endpoint_url: Optional[str] = Field(None, max_length=500)
    rest_method: Optional[str] = Field(None, max_length=10)
    rest_parent_endpoint_id: Optional[UUID] = None
    rest_parent_id_field: Optional[str] = Field(None, max_length=100)
    
    # SOAP configuration
    soap_service_url: Optional[str] = Field(None, max_length=500)
    soap_operation: Optional[str] = Field(None, max_length=200)
    soap_namespace: Optional[str] = Field(None, max_length=500)
    
    # Request/Response
    request_payload_template: Optional[Dict[str, Any]] = None
    request_headers: Optional[Dict[str, Any]] = None
    response_id_field: Optional[str] = Field(None, max_length=100)
    response_mapping: Optional[Dict[str, Any]] = None

    # Response capture configuration
    response_capture_config: Optional[Dict[str, Any]] = Field(
        None, description="Config for capturing POST response fields into reference tables"
    )
    
    # Data source
    clientdata_table_name: str = Field(..., max_length=200)
    clientdata_schema_name: str = Field(default="public", max_length=100)
    
    # Field mappings
    field_mapping_version: str = Field(default="v1", max_length=10)
    field_mappings: Dict[str, Any] = Field(..., description="Field mapping configuration")
    reference_data_joins: Optional[Dict[str, Any]] = None
    
    # Load configuration
    batch_size: int = Field(default=100, ge=1, le=1000)
    max_parallel_threads: int = Field(default=5, ge=1, le=50)
    retry_count: int = Field(default=3, ge=0, le=10)
    retry_delay_seconds: int = Field(default=5, ge=1, le=60)
    timeout_seconds: int = Field(default=300, ge=30, le=3600)
    
    # Dependencies
    depends_on_endpoint_id: Optional[UUID] = None
    dependency_type: Optional[str] = Field(None, max_length=50)
    dependency_field_mapping: Optional[Dict[str, Any]] = None
    
    # Load sequence
    load_sequence: Optional[int] = Field(None, ge=1)
    
    # Validation
    pre_load_validation_rules: Optional[Dict[str, Any]] = None
    post_load_validation_rules: Optional[Dict[str, Any]] = None
    
    # Status
    is_active: bool = Field(default=True)
    is_test_mode: bool = Field(default=False)


class OracleFusionEndpointCreate(OracleFusionEndpointBase):
    """Schema for creating an Oracle Fusion Endpoint."""
    created_by: Optional[str] = Field(None, max_length=100)


class OracleFusionEndpointUpdate(BaseModel):
    """Schema for updating an Oracle Fusion Endpoint."""
    endpoint_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None

    # Project scope
    project_id: Optional[UUID] = Field(None, description="Project ID (re-scope endpoint)")

    # REST config
    rest_endpoint_url: Optional[str] = Field(None, max_length=500)
    rest_method: Optional[str] = Field(None, max_length=10)

    field_mappings: Optional[Dict[str, Any]] = None
    reference_data_joins: Optional[Dict[str, Any]] = None

    # Parent/child relationship
    rest_parent_endpoint_id: Optional[UUID] = None
    rest_parent_id_field: Optional[str] = Field(None, max_length=100)
    depends_on_endpoint_id: Optional[UUID] = None
    load_sequence: Optional[int] = Field(None, ge=1)

    # Response capture
    response_id_field: Optional[str] = Field(None, max_length=100)
    response_capture_config: Optional[Dict[str, Any]] = None

    batch_size: Optional[int] = Field(None, ge=1, le=1000)
    max_parallel_threads: Optional[int] = Field(None, ge=1, le=50)
    retry_count: Optional[int] = Field(None, ge=0, le=10)

    is_active: Optional[bool] = None
    is_test_mode: Optional[bool] = None


class OracleFusionEndpointResponse(OracleFusionEndpointBase):
    """Schema for Oracle Fusion Endpoint response."""
    id: UUID
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========================================
# Oracle Fusion Schema Schemas
# ========================================

class OracleFusionSchemaBase(BaseModel):
    """Base schema for Oracle Fusion Schema."""
    endpoint_code: str = Field(..., max_length=100)
    endpoint_url: str = Field(..., max_length=500)
    protocol: str = Field(..., description="REST or SOAP")

    oracle_environment: Optional[str] = Field(None, max_length=50)
    oracle_pod_url: Optional[str] = Field(None, max_length=500)

    extraction_method: Optional[str] = Field(None, max_length=50)
    raw_schema: Dict[str, Any] = Field(..., description="Raw schema from Oracle")

    fields: Dict[str, Any] = Field(..., description="Parsed field definitions")
    required_fields: Optional[Dict[str, Any]] = None
    optional_fields: Optional[Dict[str, Any]] = None
    nested_structures: Optional[Dict[str, Any]] = None

    # Phase 1: Classified field subsets
    writable_fields: Optional[List[Dict[str, Any]]] = Field(
        None, description="Fields with insertable=true (POST payload)"
    )
    updatable_fields: Optional[List[Dict[str, Any]]] = Field(
        None, description="Fields with updatable=true (PATCH payload)"
    )
    read_only_fields: Optional[List[Dict[str, Any]]] = Field(
        None, description="Fields with readOnly=true (GET response only)"
    )

    sample_request_payload: Optional[Dict[str, Any]] = None
    sample_response_payload: Optional[Dict[str, Any]] = None

    schema_version: Optional[str] = Field(None, max_length=50)

    @field_validator('raw_schema', 'fields', mode='before')
    @classmethod
    def coerce_list_to_dict(cls, v: Any) -> Dict[str, Any]:
        """DB may store [] for empty JSONB — coerce to {}."""
        if isinstance(v, list):
            return {}
        return v if v is not None else {}

    @field_validator('required_fields', 'optional_fields', 'nested_structures',
                     'sample_request_payload', 'sample_response_payload', mode='before')
    @classmethod
    def coerce_optional_list_to_dict(cls, v: Any) -> Optional[Dict[str, Any]]:
        """DB may store [] for empty JSONB — coerce to {}."""
        if isinstance(v, list):
            return {}
        return v


class OracleFusionSchemaCreate(OracleFusionSchemaBase):
    """Schema for creating an Oracle Fusion Schema."""
    extraction_success: bool = Field(default=True)
    extraction_error: Optional[str] = None
    created_by: Optional[str] = Field(None, max_length=100)


class OracleFusionSchemaResponse(OracleFusionSchemaBase):
    """Schema for Oracle Fusion Schema response."""
    id: UUID
    extraction_timestamp: datetime
    extraction_success: bool
    extraction_error: Optional[str]
    is_latest: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========================================
# Oracle Fusion Load Execution Schemas
# ========================================

class OracleFusionLoadExecutionBase(BaseModel):
    """Base schema for Oracle Fusion Load Execution."""
    endpoint_id: UUID
    dataset_version_id: Optional[UUID] = None
    load_file_id: Optional[UUID] = None
    
    project_id: Optional[UUID] = None
    batch_id: Optional[UUID] = None
    execution_mode: str = Field(default="serial")
    thread_count: int = Field(default=1, ge=1, le=50)
    
    oracle_environment: Optional[str] = Field(None, max_length=50)
    oracle_pod_url: Optional[str] = Field(None, max_length=500)
    oracle_username: Optional[str] = Field(None, max_length=200)


class OracleFusionLoadExecutionCreate(OracleFusionLoadExecutionBase):
    """Schema for creating a load execution."""
    initiated_by: Optional[str] = Field(None, max_length=100)


class OracleFusionLoadExecutionResponse(OracleFusionLoadExecutionBase):
    """Schema for load execution response."""
    id: UUID
    status: str
    
    total_records: Optional[int]
    records_processed: int
    records_succeeded: int
    records_failed: int
    records_skipped: int
    
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    
    oracle_job_ids: Optional[Dict[str, Any]]
    success_details: Optional[Dict[str, Any]]
    error_summary: Optional[Dict[str, Any]]
    
    celery_task_id: Optional[str]
    celery_worker_name: Optional[str]
    
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========================================
# Oracle Fusion Validation Issue Schemas
# ========================================

class OracleFusionValidationIssueBase(BaseModel):
    """Base schema for validation issues."""
    endpoint_id: Optional[UUID] = None
    endpoint_code: str = Field(..., max_length=100)
    
    validation_type: str = Field(..., max_length=50)
    severity: str = Field(..., max_length=20)
    
    issue_category: Optional[str] = Field(None, max_length=50)
    issue_description: str
    
    field_name: Optional[str] = Field(None, max_length=200)
    expected_value: Optional[str] = None
    actual_value: Optional[str] = None
    
    suggested_fix: Optional[str] = None
    auto_fixable: bool = Field(default=False)


class OracleFusionValidationIssueCreate(OracleFusionValidationIssueBase):
    """Schema for creating a validation issue."""
    detected_by: Optional[str] = Field(None, max_length=100)


class OracleFusionValidationIssueResponse(OracleFusionValidationIssueBase):
    """Schema for validation issue response."""
    id: UUID
    issue_status: str
    detected_at: datetime
    resolved_at: Optional[datetime]
    resolved_by: Optional[str]
    resolution_notes: Optional[str]
    
    model_config = ConfigDict(from_attributes=True)


# ========================================
# Oracle Fusion Endpoint Test Schemas
# ========================================

class OracleFusionEndpointTestBase(BaseModel):
    """Base schema for endpoint tests."""
    endpoint_id: Optional[UUID] = None
    endpoint_code: str = Field(..., max_length=100)
    
    test_type: str = Field(..., max_length=50)
    test_environment: Optional[str] = Field(None, max_length=50)
    
    test_payload: Dict[str, Any]
    test_headers: Optional[Dict[str, Any]] = None


class OracleFusionEndpointTestCreate(OracleFusionEndpointTestBase):
    """Schema for creating an endpoint test."""
    initiated_by: Optional[str] = Field(None, max_length=100)


class OracleFusionEndpointTestResponse(OracleFusionEndpointTestBase):
    """Schema for endpoint test response."""
    id: UUID
    executed_at: Optional[datetime]
    execution_duration_ms: Optional[int]
    
    test_status: str
    
    http_status_code: Optional[int]
    response_body: Optional[Dict[str, Any]]
    response_headers: Optional[Dict[str, Any]]
    
    validations_passed: Optional[Dict[str, Any]]
    validations_failed: Optional[Dict[str, Any]]
    
    error_details: Optional[str]
    
    oracle_ids_captured: Optional[Dict[str, Any]]
    
    rollback_required: bool
    rollback_completed: bool
    rollback_details: Optional[Dict[str, Any]]
    
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========================================
# Oracle Fusion Reference Data Schemas
# ========================================

class OracleFusionReferenceDataBase(BaseModel):
    """Base schema for reference data."""
    endpoint_code: str = Field(..., max_length=100)
    entity_type: str = Field(..., max_length=100)
    
    source_record_id: str = Field(..., max_length=200)
    source_system_code: Optional[str] = Field(None, max_length=100)
    
    # Core Oracle IDs
    oracle_party_id: Optional[str] = Field(None, max_length=200)
    oracle_supplier_id: Optional[str] = Field(None, max_length=200)
    oracle_customer_id: Optional[str] = Field(None, max_length=200)
    oracle_site_id: Optional[str] = Field(None, max_length=200)
    oracle_address_id: Optional[str] = Field(None, max_length=200)
    oracle_contact_id: Optional[str] = Field(None, max_length=200)
    oracle_bank_account_id: Optional[str] = Field(None, max_length=200)
    
    # v2 enhancements
    oracle_party_name: Optional[str] = Field(None, max_length=500)
    oracle_party_number: Optional[str] = Field(None, max_length=200)
    oracle_account_number: Optional[str] = Field(None, max_length=200)
    oracle_all_ids: Optional[Dict[str, Any]] = None
    
    project_id: Optional[UUID] = None
    load_execution_id: Optional[UUID] = None


class OracleFusionReferenceDataCreate(OracleFusionReferenceDataBase):
    """Schema for creating reference data."""
    pass


class OracleFusionReferenceDataResponse(OracleFusionReferenceDataBase):
    """Schema for reference data response."""
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========================================
# Bulk Operation Schemas
# ========================================

class BulkLoadRequest(BaseModel):
    """Schema for bulk load request."""
    endpoint_code: str = Field(..., description="Endpoint code to use for loading")
    dataset_version_id: Optional[UUID] = Field(None, description="Dataset version to load")
    
    execution_mode: str = Field(default="serial", description="serial or parallel")
    thread_count: int = Field(default=1, ge=1, le=50, description="Number of parallel threads")
    
    oracle_environment: Optional[str] = Field(None, description="Oracle environment (DEV/UAT/PROD)")
    oracle_pod_url: Optional[str] = Field(None, description="Oracle POD URL")
    oracle_username: Optional[str] = Field(None, description="Oracle username")
    
    project_id: Optional[UUID] = None
    batch_id: Optional[UUID] = None
    
    # Filters
    filters: Optional[Dict[str, Any]] = Field(None, description="Optional filters for source data")
    limit: Optional[int] = Field(None, ge=1, description="Limit number of records to load")


class BulkLoadResponse(BaseModel):
    """Schema for bulk load response."""
    execution_id: UUID
    status: str
    message: str
    celery_task_id: Optional[str]
    
    total_records: Optional[int]
    estimated_duration_minutes: Optional[int]


# ========================================
# Schema Extraction Schemas
# ========================================

class SchemaExtractionRequest(BaseModel):
    """Schema for schema extraction request.

    Credentials are resolved automatically from the project's Oracle API config
    (oracle_api_configs table). The frontend only needs to send endpoint info
    and optionally a project_id to identify which config to use.
    """
    endpoint_url: str = Field(..., description="Oracle Fusion endpoint URL")
    protocol: str = Field(..., description="REST or SOAP")

    endpoint_code: str = Field(..., description="Unique code for this endpoint")

    project_id: Optional[UUID] = Field(None, description="Project ID — used to resolve Oracle credentials from oracle_api_configs")
    oracle_environment: Optional[str] = Field(None, description="Oracle environment")
    oracle_pod_url: Optional[str] = Field(None, description="Oracle POD URL")

    # Optional credential overrides (resolved from config if not provided)
    oracle_username: Optional[str] = Field(None, description="Oracle username (resolved from config if omitted)")
    oracle_password: Optional[str] = Field(None, description="Oracle password (resolved from config if omitted)")


class SchemaExtractionResponse(BaseModel):
    """Schema for schema extraction response.
    
    When returned from POST /schemas/extract (202 Accepted):
    - schema_id will be None (async task not yet complete)
    - status will be 'pending'
    - celery_task_id will contain the task ID for tracking
    - Use GET /schemas/{endpoint_code} to retrieve results when complete
    """
    schema_id: Optional[UUID] = None  # None until extraction completes
    endpoint_code: str
    status: str = Field(default="pending", description="pending, extracting, completed, failed")
    message: Optional[str] = Field(None, description="Status message")
    extraction_success: bool = Field(default=False)
    extraction_error: Optional[str] = None
    celery_task_id: Optional[str] = None
    
    fields_count: Optional[int] = None
    required_fields_count: Optional[int] = None
    optional_fields_count: Optional[int] = None


# ========================================
# Template Generation Schemas
# ========================================

class OracleDataFetchRequest(BaseModel):
    """Request to fetch data from an Oracle Fusion REST endpoint."""
    endpoint_url: str = Field(..., description="Oracle Fusion endpoint URL")
    endpoint_code: str = Field(..., description="Unique endpoint code")
    project_id: Optional[UUID] = Field(None, description="Project ID for credential resolution")
    oracle_environment: Optional[str] = Field(None, description="Oracle environment (DEV1, DEV2, etc.)")
    oracle_pod_url: Optional[str] = Field(None, description="Oracle POD URL for template resolution")
    limit: int = Field(default=100, ge=1, le=50000, description="Max records to fetch")
    offset: int = Field(default=0, ge=0, description="Pagination offset")
    only_count: bool = Field(default=False, description="Only fetch total count, no records")


class OracleDataFetchResponse(BaseModel):
    """Response from Oracle data fetch."""
    endpoint_code: str
    total_results: Optional[int] = None
    count: Optional[int] = None
    has_more: Optional[bool] = None
    items: List[Dict[str, Any]] = []
    fetched_at: Optional[str] = None
    error: Optional[str] = None


class PromoteToReferenceRequest(BaseModel):
    """Request to promote fetched Oracle data to a permanent reference table."""
    endpoint_code: str = Field(..., description="Endpoint code")
    endpoint_url: str = Field(..., description="Oracle endpoint URL")
    project_id: Optional[UUID] = Field(None, description="Project ID")
    oracle_environment: Optional[str] = Field(None, description="Oracle environment")
    oracle_pod_url: Optional[str] = Field(None, description="Oracle POD URL")
    table_name_override: Optional[str] = Field(None, description="Custom table name")
    display_name: Optional[str] = Field(None, description="Display name for the table")
    description: Optional[str] = Field(None, description="Table description")
    items: List[Dict[str, Any]] = Field(..., description="The actual data rows")
    column_names: List[str] = Field(..., description="Column names in order")


class PromoteToReferenceResponse(BaseModel):
    """Response from promote-to-reference operation."""
    success: bool
    reference_table_id: Optional[UUID] = None
    table_name: str
    row_count: int
    column_count: int
    error_message: Optional[str] = None


class TemplateGenerationRequest(BaseModel):
    """Schema for template generation request."""
    schema_id: UUID = Field(..., description="Schema ID to generate template from")
    clientdata_table_name: str = Field(..., description="Source table in ClientData DB")

    include_optional_fields: bool = Field(default=False, description="Include optional fields in mapping")


class TemplateGenerationResponse(BaseModel):
    """Schema for template generation response."""
    template_id: UUID
    endpoint_code: str
    confidence_score: Optional[float]

    suggested_mappings_count: int
    required_fields_mapped: int
    optional_fields_mapped: int

    implementation_notes: Optional[str]
    common_issues: Optional[str]


# ========================================
# Endpoint Summary Schemas (Project Settings)
# ========================================

# ========================================
# Response Capture Configuration Schemas
# ========================================

class CaptureFieldConfig(BaseModel):
    """A single field to capture from POST response or GET enrichment."""
    response_path: str = Field(..., description="Field path in Oracle response JSON")
    column_name: str = Field(..., description="Column name in reference table")
    data_type: str = Field(default="varchar", description="PostgreSQL data type")
    is_key: bool = Field(default=False, description="Whether this is the primary key field")


class GetEnrichmentConfig(BaseModel):
    """Configuration for enriching POST response data via GET."""
    enabled: bool = Field(default=False, description="Whether to do a follow-up GET")
    id_field: Optional[str] = Field(None, description="Oracle ID field from POST response to use for GET")
    additional_fields: List[CaptureFieldConfig] = Field(
        default_factory=list, description="Fields to extract from GET response"
    )


class ResponseCaptureConfigSchema(BaseModel):
    """Full response capture configuration for an endpoint."""
    capture_from_post: List[CaptureFieldConfig] = Field(
        default_factory=list, description="Fields to capture from POST response"
    )
    enrich_via_get: Optional[GetEnrichmentConfig] = Field(
        None, description="Optional GET enrichment config"
    )
    reference_table_name: Optional[str] = Field(
        None, description="Custom reference table name (auto-generated if omitted)"
    )
    key_column: Optional[str] = Field(
        None, description="Primary key column in the reference table"
    )
    source_record_link_column: str = Field(
        default="_src_id", description="Column linking back to source table row"
    )


class ResponseCaptureSuggestResponse(BaseModel):
    """Auto-suggested response capture configuration derived from GET/POST schemas."""
    endpoint_code: str
    endpoint_id: str
    suggested_config: ResponseCaptureConfigSchema
    post_response_fields: List[Dict[str, Any]] = Field(
        default_factory=list, description="All fields from POST response (read-only)"
    )
    get_only_fields: List[Dict[str, Any]] = Field(
        default_factory=list, description="Fields only available via GET (for enrichment)"
    )
    writable_field_count: int = 0
    read_only_field_count: int = 0


class EndpointEntitySummary(BaseModel):
    """Summary of endpoints for a single entity/sub-entity."""
    entity_type_id: UUID
    entity_name: str
    entity_code: str
    level: int
    endpoint_count: int
    endpoints: List[OracleFusionEndpointResponse] = []
    sub_entities: List["EndpointEntitySummary"] = []


class EndpointModuleSummary(BaseModel):
    """Summary of endpoints for a single ERP module."""
    module_id: UUID
    module_name: str
    module_code: str
    total_endpoints: int
    entities: List[EndpointEntitySummary] = []


class EndpointSummaryResponse(BaseModel):
    """Hierarchical summary of endpoints for a project + ERP system."""
    project_id: UUID
    erp_system: Dict[str, Any]
    modules: List[EndpointModuleSummary] = []
    total_endpoints: int = 0
