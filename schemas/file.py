"""
DataForge AI - File Management Schemas
Pydantic models for file upload API request/response
"""
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, validator


# ============================================================================
# Enums and Constants
# ============================================================================

class LoadMethod(str):
    """Load method options"""
    REST = "REST"
    SOAP = "SOAP"
    FBDI = "FBDI"


class TargetEnvironment(str):
    """Target environment options"""
    DEV = "DEV"
    TEST = "TEST"
    UAT = "UAT"
    PROD = "PROD"


class BusinessPriority(str):
    """Business priority levels"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class DependencyType(str):
    """File dependency types"""
    SEQUENCE = "SEQUENCE"
    REFERENCE = "REFERENCE"
    VALIDATION = "VALIDATION"


class FileStatus(str):
    """File processing status"""
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    PROFILING = "PROFILING"
    READY = "READY"
    FAILED = "FAILED"


# ============================================================================
# Input Schemas
# ============================================================================

class FileAttributesInput(BaseModel):
    """
    File attributes input schema.
    All attributes are optional except project_id.
    """
    # Project context (required)
    project_id: UUID = Field(..., description="Project ID (auto-assigned from context)")
    
    # Batch & Wave context
    wave_id: Optional[UUID] = Field(None, description="Wave ID")
    batch_id: Optional[UUID] = Field(None, description="Existing batch ID")
    batch_name: Optional[str] = Field(None, description="New batch name")
    
    # Organizational context
    operating_company_id: Optional[UUID] = Field(None, description="Operating company ID")
    
    # ERP context
    erp_system_id: Optional[UUID] = Field(None, description="ERP system ID")
    erp_module_id: Optional[UUID] = Field(None, description="ERP module ID")
    entity_type_id: Optional[UUID] = Field(None, description="Entity type ID")
    
    # Oracle Fusion context
    oracle_fusion_endpoint_id: Optional[UUID] = Field(None, description="Oracle Fusion endpoint ID")
    oracle_api_config_id: Optional[UUID] = Field(None, description="Oracle API config ID")
    
    # Dataset context
    dataset_id: Optional[UUID] = Field(None, description="Dataset ID")
    dataset_code: Optional[str] = Field(None, description="Dataset code")
    
    # Load configuration
    intended_load_method: Optional[str] = Field(None, description="Load method: REST, SOAP, FBDI")
    target_environment: Optional[str] = Field(None, description="Target environment")
    expected_record_count: Optional[int] = Field(None, ge=0, description="Expected record count")
    data_quality_threshold: Optional[float] = Field(None, ge=0, le=100, description="Data quality threshold %")
    
    # User intent
    upload_purpose: Optional[str] = Field(None, description="Purpose of upload")
    business_priority: Optional[str] = Field(None, description="Business priority")
    required_by_date: Optional[str] = Field(None, description="Required by date (ISO format)")
    
    # Source system
    source_system: Optional[str] = Field(None, description="Source system name")
    extract_date: Optional[str] = Field(None, description="Extract date (ISO format)")
    
    # Dependencies
    depends_on_file_id: Optional[UUID] = Field(None, description="Dependent file ID")
    dependency_type: Optional[str] = Field(None, description="Dependency type")
    
    # Metadata
    notes: Optional[str] = Field(None, description="Additional notes")
    
    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "123e4567-e89b-12d3-a456-426614174000",
                "wave_id": "223e4567-e89b-12d3-a456-426614174001",
                "entity_type_id": "323e4567-e89b-12d3-a456-426614174002",
                "oracle_fusion_endpoint_id": "423e4567-e89b-12d3-a456-426614174003",
                "intended_load_method": "REST",
                "target_environment": "TEST",
                "business_priority": "HIGH",
                "upload_purpose": "Customer master data for Wave 1 testing"
            }
        }


# ============================================================================
# Response Schemas - Nested Objects
# ============================================================================

class ProjectInfo(BaseModel):
    """Project information"""
    id: UUID
    project_code: str
    project_name: str
    client_name: Optional[str]
    
    class Config:
        from_attributes = True


class WaveInfo(BaseModel):
    """Wave information"""
    id: UUID
    wave_code: str
    wave_name: str
    wave_number: int
    status: str
    
    class Config:
        from_attributes = True


class OperatingCompanyInfo(BaseModel):
    """Operating company information"""
    id: UUID
    opco_code: str
    opco_name: str
    country: Optional[str]
    region: Optional[str]
    currency: Optional[str]
    
    class Config:
        from_attributes = True


class BatchInfo(BaseModel):
    """Batch information"""
    id: UUID
    batch_name: str
    status: str
    file_count: int
    
    class Config:
        from_attributes = True


class ERPSystemInfo(BaseModel):
    """ERP system information"""
    id: UUID
    system_code: str
    system_name: str
    vendor: str
    
    class Config:
        from_attributes = True


class ERPModuleInfo(BaseModel):
    """ERP module information"""
    id: UUID
    module_code: str
    module_name: str
    functional_area: Optional[str]
    
    class Config:
        from_attributes = True


class EntityTypeInfo(BaseModel):
    """Entity type information"""
    id: UUID
    entity_code: str
    entity_name: str
    domain: Optional[str]
    category: Optional[str]
    
    class Config:
        from_attributes = True


class OracleEndpointInfo(BaseModel):
    """Oracle Fusion endpoint information"""
    id: UUID
    endpoint_code: str
    endpoint_name: str
    protocol: str
    load_sequence: Optional[int]
    
    class Config:
        from_attributes = True


class OracleAPIConfigInfo(BaseModel):
    """Oracle API configuration information"""
    id: UUID
    config_name: str
    environment: str
    instance_url: str
    oracle_cloud_version: str
    
    class Config:
        from_attributes = True


class DatasetInfo(BaseModel):
    """Dataset information"""
    id: UUID
    dataset_code: str
    dataset_name: str
    current_version_number: int
    
    class Config:
        from_attributes = True


class UserInfo(BaseModel):
    """User information"""
    id: UUID
    username: str
    full_name: str
    email: str
    
    class Config:
        from_attributes = True


# ============================================================================
# Main Response Schemas
# ============================================================================

class FileAttributesResponse(BaseModel):
    """File attributes in response"""
    # Project context
    project: Optional[ProjectInfo] = None
    wave: Optional[WaveInfo] = None
    operating_company: Optional[OperatingCompanyInfo] = None
    batch: Optional[BatchInfo] = None
    
    # ERP context
    erp_system: Optional[ERPSystemInfo] = None
    erp_module: Optional[ERPModuleInfo] = None
    entity_type: Optional[EntityTypeInfo] = None
    
    # Oracle context
    oracle_endpoint: Optional[OracleEndpointInfo] = None
    oracle_api_config: Optional[OracleAPIConfigInfo] = None
    
    # Dataset context
    dataset: Optional[DatasetInfo] = None
    
    # Load configuration
    load_config: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Load configuration details"
    )
    
    # User intent
    intent: Optional[Dict[str, Any]] = Field(
        default=None,
        description="User intent and business context"
    )
    
    # Custom attributes
    custom: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Custom attributes"
    )


class NextActionsResponse(BaseModel):
    """Next possible actions for the file"""
    can_profile: bool = Field(default=True, description="Can profile this file")
    can_validate: bool = Field(default=False, description="Can validate this file")
    can_load: bool = Field(default=False, description="Can load this file")
    required_dependencies: Optional[List[str]] = Field(
        default=None,
        description="Required dependencies before loading"
    )


class FileUploadResponse(BaseModel):
    """File upload success response"""
    success: bool = True
    message: str = "File uploaded successfully"
    
    data: Dict[str, Any] = Field(..., description="File and attribution data")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "File uploaded successfully",
                "data": {
                    "file_id": "523e4567-e89b-12d3-a456-426614174005",
                    "original_filename": "customer_master.xlsx",
                    "file_type": "XLSX",
                    "file_size_bytes": 1048576,
                    "sha256_hash": "abc123...",
                    "object_store_url": "http://minio:9000/dataforge-files/...",
                    "status": "UPLOADED",
                    "row_count": None,
                    "attributes": {
                        "project": {
                            "id": "123e4567-e89b-12d3-a456-426614174000",
                            "project_code": "PROJ001",
                            "project_name": "Oracle Fusion Migration"
                        }
                    },
                    "uploaded_by": {
                        "id": "user-123",
                        "username": "john.doe",
                        "full_name": "John Doe"
                    },
                    "uploaded_at": "2024-01-05T10:30:00Z",
                    "next_actions": {
                        "can_profile": True,
                        "can_validate": False,
                        "can_load": False
                    }
                }
            }
        }


class FileDetailResponse(BaseModel):
    """Detailed file information response"""
    file_id: UUID
    original_filename: str
    file_type: str
    mime_type: str
    file_size_bytes: int
    sha256_hash: str
    
    # Storage information
    object_store_url: str
    object_store_bucket: str
    object_store_key: str
    
    # Processing status
    status: str
    row_count: Optional[int] = None
    encoding: Optional[str] = None
    detected_delimiter: Optional[str] = None
    sheet_name: Optional[str] = None
    
    # Timestamps
    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    processing_duration_ms: Optional[int] = None
    
    # Attribution
    attributes: FileAttributesResponse
    
    # Audit
    uploaded_by: UserInfo
    uploaded_at: datetime
    
    # Next actions
    next_actions: NextActionsResponse
    
    class Config:
        from_attributes = True


class FileSummary(BaseModel):
    """Summary information for file list"""
    file_id: UUID
    original_filename: str
    file_type: str
    file_size_bytes: int
    status: str
    row_count: Optional[int] = None
    
    # Basic attribution
    project_name: str
    wave_name: Optional[str] = None
    batch_name: Optional[str] = None
    entity_type_name: Optional[str] = None
    
    # Upload info
    uploaded_by_name: str
    uploaded_at: datetime
    
    # Priority
    business_priority: Optional[str] = None
    
    class Config:
        from_attributes = True


class PaginationInfo(BaseModel):
    """Pagination information"""
    page: int
    page_size: int
    total_records: int
    total_pages: int
    has_next: bool
    has_previous: bool


class FileListSummary(BaseModel):
    """Summary statistics for file list"""
    total_files: int
    total_size_bytes: int
    by_status: Dict[str, int]
    by_environment: Optional[Dict[str, int]] = None


class FileListResponse(BaseModel):
    """File list response with pagination"""
    success: bool = True
    data: Dict[str, Any] = Field(..., description="Files and pagination data")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "data": {
                    "files": [],
                    "pagination": {
                        "page": 1,
                        "page_size": 50,
                        "total_records": 150,
                        "total_pages": 3,
                        "has_next": True,
                        "has_previous": False
                    },
                    "summary": {
                        "total_files": 150,
                        "total_size_bytes": 157286400,
                        "by_status": {
                            "UPLOADED": 50,
                            "PROCESSING": 10,
                            "READY": 85,
                            "FAILED": 5
                        }
                    }
                }
            }
        }


# ============================================================================
# Error Response Schemas
# ============================================================================

class ErrorDetail(BaseModel):
    """Error detail"""
    field: str
    message: str


class ErrorResponse(BaseModel):
    """Error response"""
    success: bool = False
    error: Dict[str, Any]
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid request data",
                    "details": [
                        {
                            "field": "project_id",
                            "message": "Project not found"
                        }
                    ]
                }
            }
        }
