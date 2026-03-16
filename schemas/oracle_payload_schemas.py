"""
Oracle Payload Generation Schemas
Pydantic models for Oracle payload generation and validation
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID


# ============================================================================
# Payload Generation Schemas
# ============================================================================

class GeneratePayloadRequest(BaseModel):
    """Schema for generating Oracle payload from dataset"""
    dataset_id: UUID = Field(..., description="Dataset ID to generate payload from")
    template_id: UUID = Field(..., description="Payload template ID to use")
    batch_size: Optional[int] = Field(None, ge=1, le=1000, description="Batch size for processing")
    start_row: Optional[int] = Field(0, ge=0, description="Start row number")
    end_row: Optional[int] = Field(None, ge=1, description="End row number (None for all)")
    validate_before_generate: Optional[bool] = Field(True, description="Validate data before generating")
    include_metadata: Optional[bool] = Field(True, description="Include metadata in response")


class GeneratePayloadResponse(BaseModel):
    """Schema for payload generation result"""
    success: bool
    payload_id: Optional[UUID] = None
    total_records: int
    records_processed: int
    records_succeeded: int
    records_failed: int
    payload: Optional[Dict[str, Any]] = None
    payload_size_kb: Optional[int] = None
    validation_summary: Optional[Dict[str, Any]] = None
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[Dict[str, Any]] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Batch Payload Generation Schemas
# ============================================================================

class BatchGeneratePayloadRequest(BaseModel):
    """Schema for generating multiple payloads in batches"""
    dataset_id: UUID = Field(..., description="Dataset ID")
    template_id: UUID = Field(..., description="Template ID")
    batch_size: int = Field(100, ge=1, le=1000, description="Records per batch")
    max_batches: Optional[int] = Field(None, ge=1, le=100, description="Maximum number of batches")
    validate_before_generate: Optional[bool] = Field(True)


class BatchGeneratePayloadResponse(BaseModel):
    """Schema for batch payload generation result"""
    success: bool
    total_batches: int
    batches_generated: int
    total_records: int
    records_succeeded: int
    records_failed: int
    batch_payloads: List[Dict[str, Any]] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Payload Validation Schemas
# ============================================================================

class ValidatePayloadRequest(BaseModel):
    """Schema for validating generated payload"""
    payload: Dict[str, Any] = Field(..., description="Payload to validate")
    template_id: UUID = Field(..., description="Template ID for validation rules")
    strict_validation: Optional[bool] = Field(True, description="Enable strict validation")


class ValidatePayloadResponse(BaseModel):
    """Schema for payload validation result"""
    is_valid: bool
    validation_errors: List[str] = Field(default_factory=list)
    validation_warnings: List[str] = Field(default_factory=list)
    field_errors: Dict[str, List[str]] = Field(default_factory=dict)
    missing_required_fields: List[str] = Field(default_factory=list)
    invalid_data_types: Dict[str, str] = Field(default_factory=dict)
    field_length_violations: Dict[str, Dict[str, int]] = Field(default_factory=dict)
    value_set_violations: Dict[str, List[str]] = Field(default_factory=dict)
    validated_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Payload Preview Schemas
# ============================================================================

class PreviewPayloadRequest(BaseModel):
    """Schema for previewing payload transformation"""
    dataset_id: UUID = Field(..., description="Dataset ID")
    template_id: UUID = Field(..., description="Template ID")
    preview_count: Optional[int] = Field(5, ge=1, le=100, description="Number of records to preview")
    include_validation: Optional[bool] = Field(True, description="Include validation in preview")


class PreviewPayloadResponse(BaseModel):
    """Schema for payload preview result"""
    total_records_in_dataset: int
    preview_count: int
    sample_payloads: List[Dict[str, Any]]
    validation_summary: Optional[Dict[str, Any]] = None
    field_coverage: Dict[str, int] = Field(
        default_factory=dict,
        description="Percentage of records with each field populated"
    )
    data_quality_metrics: Optional[Dict[str, Any]] = None
    previewed_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Payload Download Schemas
# ============================================================================

class DownloadPayloadRequest(BaseModel):
    """Schema for downloading generated payload"""
    payload_id: UUID = Field(..., description="Payload ID to download")
    format: Optional[str] = Field("json", description="Download format (json, xml)")
    pretty_print: Optional[bool] = Field(True, description="Format with indentation")
    include_metadata: Optional[bool] = Field(False, description="Include generation metadata")


class DownloadPayloadResponse(BaseModel):
    """Schema for payload download result"""
    filename: str
    file_size_kb: int
    format: str
    download_url: Optional[str] = None
    generated_at: datetime


# ============================================================================
# Payload Storage Schemas
# ============================================================================

class SavedPayload(BaseModel):
    """Schema for saved payload record"""
    id: UUID
    dataset_id: UUID
    template_id: UUID
    payload: Dict[str, Any]
    payload_size_kb: int
    record_count: int
    validation_status: str  # VALID, INVALID, WARNING
    validation_summary: Optional[Dict[str, Any]] = None
    created_at: datetime
    created_by: str
    
    class Config:
        from_attributes = True


# ============================================================================
# Field Mapping Helpers
# ============================================================================

class FieldMappingInfo(BaseModel):
    """Schema for field mapping information"""
    csv_column: str
    oracle_path: str
    is_required: bool
    data_type: Optional[str] = None
    max_length: Optional[int] = None
    default_value: Optional[Any] = None
    valid_values: Optional[List[str]] = None
    transformation_rules: Optional[List[str]] = None


class FieldMappingList(BaseModel):
    """Schema for list of field mappings"""
    mappings: List[FieldMappingInfo]
    total_fields: int
    required_fields: int
    optional_fields: int


# ============================================================================
# Transformation Summary Schemas
# ============================================================================

class TransformationSummary(BaseModel):
    """Schema for transformation summary"""
    dataset_id: UUID
    template_id: UUID
    total_records: int
    successful_transformations: int
    failed_transformations: int
    transformation_rate: float = Field(..., description="Success rate percentage")
    common_errors: List[Dict[str, Any]] = Field(default_factory=list)
    field_statistics: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Statistics per field (completeness, validity, etc.)"
    )
    transformation_duration_ms: Optional[int] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Payload Comparison Schemas
# ============================================================================

class ComparePayloadsRequest(BaseModel):
    """Schema for comparing two payloads"""
    payload_1_id: UUID
    payload_2_id: UUID
    compare_structure: Optional[bool] = Field(True, description="Compare JSON structure")
    compare_values: Optional[bool] = Field(True, description="Compare field values")
    ignore_fields: Optional[List[str]] = Field(default_factory=list, description="Fields to ignore in comparison")


class ComparePayloadsResponse(BaseModel):
    """Schema for payload comparison result"""
    are_identical: bool
    structure_differences: List[str] = Field(default_factory=list)
    value_differences: List[Dict[str, Any]] = Field(default_factory=list)
    added_fields: List[str] = Field(default_factory=list)
    removed_fields: List[str] = Field(default_factory=list)
    modified_fields: List[str] = Field(default_factory=list)
    similarity_percentage: float
    compared_at: datetime = Field(default_factory=datetime.utcnow)
