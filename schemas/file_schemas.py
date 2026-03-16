"""
Pydantic schemas for File catalog operations

Comprehensive schemas for file upload, retrieval, and management
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from decimal import Decimal

from pydantic import BaseModel, Field, validator


# ============================================================================
# File Upload Schemas
# ============================================================================

class FileUploadRequest(BaseModel):
    """Request schema for file upload"""
    project_id: UUID = Field(..., description="Project ID")
    wave_id: Optional[UUID] = Field(None, description="Wave ID (optional)")
    operating_company_id: Optional[UUID] = Field(None, description="Operating Company ID (optional)")
    batch_id: Optional[UUID] = Field(None, description="Batch ID (optional)")
    batch_name: Optional[str] = Field(None, description="Batch name (auto-created if not provided)")
    dataset_id: Optional[UUID] = Field(None, description="Dataset ID (optional)")
    entity_type_id: Optional[UUID] = Field(None, description="Entity Type ID (optional)")
    erp_module_id: Optional[UUID] = Field(None, description="ERP Module ID (optional)")

    file_purpose: Optional[str] = Field(None, description="Purpose: source_data, template, report, etc.")
    file_category: Optional[str] = Field(None, description="Category: master, transaction, reference")
    file_type: Optional[str] = Field(None, description="File type: csv, xlsx, json, etc.")
    file_description: Optional[str] = Field(None, description="User-provided description")
    file_tags: Optional[Dict[str, Any]] = Field(None, description="Flexible tags")

    is_confidential: bool = Field(False, description="Is file confidential")
    is_pii: bool = Field(False, description="Contains PII")
    access_level: Optional[str] = Field(None, description="Access level")

    target_erp_system_id: Optional[UUID] = Field(None, description="Target ERP system")
    target_module: Optional[str] = Field(None, description="Target ERP module")
    target_object: Optional[str] = Field(None, description="Target ERP object")
    load_method: Optional[str] = Field(None, description="Load method: FBDI, REST, SOAP")
    load_template: Optional[str] = Field(None, description="FBDI template name")

    source_system: Optional[str] = Field(None, description="Source system name")

    business_owner_id: Optional[UUID] = Field(None, description="Business owner user ID")
    technical_owner_id: Optional[UUID] = Field(None, description="Technical owner user ID")
    data_steward_id: Optional[UUID] = Field(None, description="Data steward user ID")

    custom_attributes: Optional[Dict[str, Any]] = Field(None, description="Custom attributes")


class FileUploadResponse(BaseModel):
    """Response schema for successful file upload"""
    file_id: UUID
    file_path: str
    minio_object_key: str
    minio_object_url: str
    file_size_bytes: int
    file_size_mb: Optional[Decimal]
    sha256_hash: str
    mime_type: Optional[str]
    upload_timestamp: datetime
    processing_status: str
    
    class Config:
        from_attributes = True


# ============================================================================
# File Retrieval Schemas
# ============================================================================

class FileDetailResponse(BaseModel):
    """Comprehensive file details response"""
    # Identity
    file_id: UUID
    original_filename: str
    stored_filename: str
    file_path: str
    
    # Organizational Hierarchy
    project_id: UUID
    project_code: str
    project_name: Optional[str]
    wave_id: Optional[UUID]
    wave_name: Optional[str]
    operating_company_id: Optional[UUID]
    operating_company_code: Optional[str]
    batch_id: Optional[UUID]
    batch_name: Optional[str]
    dataset_id: Optional[UUID]
    dataset_name: Optional[str]
    entity_type_id: Optional[UUID]
    entity_type_name: Optional[str]
    erp_module_id: Optional[UUID] = None
    erp_module_name: Optional[str] = None    
    
    # File Metadata
    file_size_bytes: int
    file_size_mb: Optional[Decimal]
    mime_type: Optional[str]
    file_extension: Optional[str]
    file_type: Optional[str]
    sha256_hash: str
    
    # Classification
    file_purpose: Optional[str]
    file_category: Optional[str]
    file_source: Optional[str]
    file_description: Optional[str]
    file_tags: Optional[Dict[str, Any]]
    
    # Data Profile
    record_count: Optional[int]
    column_count: Optional[int]
    has_header: Optional[bool]
    
    # Processing
    processing_status: str
    processing_stage: Optional[str]
    processing_started_at: Optional[datetime]
    processing_completed_at: Optional[datetime]
    processing_duration_seconds: Optional[float]
    
    # Data Cleaning Status
    cleaning_status: Optional[str] = Field(None, description="Cleaning status: pending, processing, completed, failed")
    cleaning_execution_id: Optional[str] = Field(None, description="Celery task ID for cleaning")
    cleaning_started_at: Optional[datetime] = None
    cleaning_completed_at: Optional[datetime] = None
    cleaning_duration_seconds: Optional[float] = None
    cleaning_records_processed: Optional[int] = None
    cleaning_records_modified: Optional[int] = None
    cleaning_error_message: Optional[str] = None
    quality_score: Optional[Decimal] = None
    
    # Transformation Status
    transformation_status: Optional[str] = Field(None, description="Transformation status: pending, processing, completed, failed")
    transformation_execution_id: Optional[str] = None
    transformation_started_at: Optional[datetime] = None
    transformation_completed_at: Optional[datetime] = None
    
    # OSM Validation Status
    osm_validation_status: Optional[str] = Field(None, description="OSM validation status: pending, queued, processing, completed, failed")
    osm_validation_execution_id: Optional[str] = None
    osm_validation_started_at: Optional[datetime] = None
    osm_validation_completed_at: Optional[datetime] = None
    osm_enriched_file_path: Optional[str] = None
    
    # Validation
    is_validated: bool
    validation_status: Optional[str]
    validation_score: Optional[Decimal]
    validation_timestamp: Optional[datetime]
    validated_by: Optional[UUID]
    
    # Quality Metrics
    completeness_score: Optional[Decimal]
    accuracy_score: Optional[Decimal]
    consistency_score: Optional[Decimal]
    duplicate_count: Optional[int]
    error_record_count: Optional[int]
    
    # Upload Context
    uploaded_by: UUID
    uploaded_by_username: Optional[str]
    upload_timestamp: datetime
    
    # Security
    is_confidential: bool
    is_pii: bool
    access_level: Optional[str]
    
    # Versioning
    version_number: int
    is_latest_version: bool
    parent_file_id: Optional[UUID]
    
    # ERP Context
    target_erp_name: Optional[str]
    target_module: Optional[str]
    target_object: Optional[str]
    load_method: Optional[str]
    
    # Audit
    created_at: datetime
    updated_at: Optional[datetime]
    is_deleted: bool
    
    class Config:
        from_attributes = True


class FileListItemResponse(BaseModel):
    """Lightweight file list item for catalog views"""
    file_id: UUID
    original_filename: str
    file_size_bytes: int
    file_size_mb: Optional[Decimal]
    mime_type: Optional[str]
    file_type: Optional[str]
    
    project_code: str
    wave_name: Optional[str]
    batch_name: Optional[str]
    entity_type_id: Optional[UUID] = None
    entity_type_name: Optional[str] = None

    processing_status: str
    is_validated: bool
    validation_status: Optional[str]
    
    uploaded_by_username: Optional[str]
    upload_timestamp: datetime
    
    version_number: int
    is_latest_version: bool
    
    class Config:
        from_attributes = True


# ============================================================================
# File Search & Filter Schemas
# ============================================================================

class FileSearchRequest(BaseModel):
    """Request schema for file search"""
    # Organizational filters
    project_ids: Optional[List[UUID]] = Field(None, description="Filter by project IDs")
    wave_ids: Optional[List[UUID]] = Field(None, description="Filter by wave IDs")
    batch_ids: Optional[List[UUID]] = Field(None, description="Filter by batch IDs")
    entity_type_ids: Optional[List[UUID]] = Field(None, description="Filter by entity types")
    erp_module_ids: Optional[List[UUID]] = Field(None, description="Filter by ERP module IDs")
    
    # File type filters
    mime_types: Optional[List[str]] = Field(None, description="Filter by MIME types")
    file_extensions: Optional[List[str]] = Field(None, description="Filter by extensions")
    file_purposes: Optional[List[str]] = Field(None, description="Filter by purposes")
    file_categories: Optional[List[str]] = Field(None, description="Filter by categories")
    
    # Status filters
    processing_statuses: Optional[List[str]] = Field(None, description="Filter by processing status")
    validation_statuses: Optional[List[str]] = Field(None, description="Filter by validation status")
    is_validated: Optional[bool] = Field(None, description="Filter by validation flag")
    
    # Size filters
    min_size_bytes: Optional[int] = Field(None, description="Minimum file size")
    max_size_bytes: Optional[int] = Field(None, description="Maximum file size")
    
    # Date filters
    uploaded_after: Optional[datetime] = Field(None, description="Uploaded after date")
    uploaded_before: Optional[datetime] = Field(None, description="Uploaded before date")
    
    # User filters
    uploaded_by: Optional[List[UUID]] = Field(None, description="Filter by uploader")
    
    # Security filters
    is_confidential: Optional[bool] = Field(None, description="Filter confidential files")
    is_pii: Optional[bool] = Field(None, description="Filter PII files")
    access_levels: Optional[List[str]] = Field(None, description="Filter by access level")
    
    # Versioning filters
    is_latest_version: Optional[bool] = Field(True, description="Only latest versions")
    
    # Search
    search_query: Optional[str] = Field(None, description="Full-text search in description")
    
    # Pagination
    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(50, ge=1, le=500, description="Items per page")
    
    # Sorting
    sort_by: str = Field("upload_timestamp", description="Sort field")
    sort_order: str = Field("desc", description="Sort order: asc or desc")
    
    # Include deleted
    include_deleted: bool = Field(False, description="Include soft-deleted files")


class FileSearchResponse(BaseModel):
    """Response schema for file search"""
    files: List[FileListItemResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool


# ============================================================================
# File Update Schemas
# ============================================================================

class FileUpdateRequest(BaseModel):
    """Request schema for file metadata update"""
    file_description: Optional[str] = None
    file_tags: Optional[Dict[str, Any]] = None
    file_purpose: Optional[str] = None
    file_category: Optional[str] = None
    entity_type_id: Optional[UUID] = None
    entity_type_name: Optional[str] = None
    erp_module_id: Optional[UUID] = None
    
    processing_status: Optional[str] = None
    processing_stage: Optional[str] = None
    
    is_validated: Optional[bool] = None
    validation_status: Optional[str] = None
    validation_score: Optional[Decimal] = None
    
    is_confidential: Optional[bool] = None
    is_pii: Optional[bool] = None
    access_level: Optional[str] = None
    
    business_owner: Optional[UUID] = None
    technical_owner: Optional[UUID] = None
    data_steward: Optional[UUID] = None
    
    custom_attributes: Optional[Dict[str, Any]] = None


class FileUpdateResponse(BaseModel):
    """Response schema for file update"""
    file_id: UUID
    updated_at: datetime
    updated_by: UUID
    message: str = "File updated successfully"


# ============================================================================
# File Statistics Schemas
# ============================================================================

class FileStatisticsResponse(BaseModel):
    """File statistics for a project/wave/batch"""
    total_files: int = 0
    total_size_bytes: int = 0
    total_size_mb: Decimal = Decimal("0")
    total_size_gb: Decimal = Decimal("0")

    by_status: Dict[str, int] = Field(default_factory=dict)
    by_type: Dict[str, int] = Field(default_factory=dict)
    by_validation: Dict[str, int] = Field(default_factory=dict)

    average_file_size_mb: Decimal = Decimal("0")
    largest_file_mb: Decimal = Decimal("0")
    smallest_file_mb: Decimal = Decimal("0")

    validated_count: int = 0
    pending_validation_count: int = 0
    error_count: int = 0

    upload_trend: Optional[Dict[str, Any]] = None


# ============================================================================
# File Validation Schemas
# ============================================================================

class FileValidationRequest(BaseModel):
    """Request schema for file validation"""
    validation_rules: Optional[List[str]] = Field(None, description="Specific rules to apply")
    validate_structure: bool = Field(True, description="Validate file structure")
    validate_content: bool = Field(True, description="Validate content quality")
    validate_business_rules: bool = Field(False, description="Apply business rules")


class FileValidationResponse(BaseModel):
    """Response schema for file validation"""
    file_id: UUID
    validation_status: str
    validation_score: Optional[Decimal]
    validation_timestamp: datetime
    
    errors_count: int
    warnings_count: int
    
    validation_results: Dict[str, Any]
    validation_errors: Optional[List[Dict[str, Any]]]
    validation_warnings: Optional[List[Dict[str, Any]]]


# ============================================================================
# File Download Schemas
# ============================================================================

class FileDownloadRequest(BaseModel):
    """Request schema for file download"""
    expires_in_seconds: int = Field(3600, description="URL expiry (default: 1 hour)")


class FileDownloadResponse(BaseModel):
    """Response schema for file download"""
    file_id: UUID
    original_filename: str
    presigned_url: str
    expires_at: datetime
    file_size_bytes: int


# ============================================================================
# File Versioning Schemas
# ============================================================================

class FileVersionCreateRequest(BaseModel):
    """Request schema for creating new file version"""
    parent_file_id: UUID = Field(..., description="Previous version file ID")
    version_notes: Optional[str] = Field(None, description="Notes about this version")


class FileVersionResponse(BaseModel):
    """File version information"""
    file_id: UUID
    original_filename: str
    version_number: int
    is_latest_version: bool
    parent_file_id: Optional[UUID]
    upload_timestamp: datetime
    uploaded_by_username: Optional[str]
    file_size_bytes: int
    
    class Config:
        from_attributes = True


class FileVersionHistoryResponse(BaseModel):
    """File version history"""
    file_id: UUID
    original_filename: str
    versions: List[FileVersionResponse]
    total_versions: int


# ============================================================================
# Context Info Schemas (Denormalized Data for Responses)
# ============================================================================

class ProjectInfo(BaseModel):
    """Project information for file context"""
    project_id: UUID = Field(..., description="Project ID")
    project_code: str = Field(..., description="Project code")
    project_name: str = Field(..., description="Project name")
    
    class Config:
        from_attributes = True


class WaveInfo(BaseModel):
    """Wave information for file context"""
    wave_id: UUID = Field(..., description="Wave ID")
    wave_name: str = Field(..., description="Wave name")
    wave_sequence: Optional[int] = Field(None, description="Wave sequence number")
    
    class Config:
        from_attributes = True


class BatchInfo(BaseModel):
    """Batch information for file context"""
    batch_id: UUID = Field(..., description="Batch ID")
    batch_name: str = Field(..., description="Batch name")
    
    class Config:
        from_attributes = True


class UserInfo(BaseModel):
    """User information for file context"""
    user_id: UUID = Field(..., description="User ID")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="User email")

    class Config:
        from_attributes = True


# ============================================================================
# File Content Save Schemas (Editor → MinIO)
# ============================================================================

class FileSaveContentRequest(BaseModel):
    """Request to save edited file content back to MinIO"""
    columns: List[str] = Field(..., description="Ordered column names")
    rows: List[Dict[str, Any]] = Field(..., description="Row data as list of dicts")
    version: str = Field("cleaned", description="Version label: 'cleaned' or 'transformed'")


class FileSaveContentResponse(BaseModel):
    """Response after saving file content"""
    file_id: str
    version: str
    object_key: str
    row_count: int
    column_count: int
    saved_at: str
    message: str
