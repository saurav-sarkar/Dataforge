"""
Pydantic schemas for Load Method Management.
Used for configuring and executing data loads.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


# Schema for load method information
class LoadMethodInfo(BaseModel):
    """Information about a specific load method."""
    method: str = Field(..., description="Load method name (FBDI, REST_API, etc.)")
    is_default: bool = Field(default=False, description="Is this the default method")
    config: Optional[Dict[str, Any]] = Field(None, description="Method-specific configuration")
    
    model_config = ConfigDict(from_attributes=True)


# Schema for entity type load methods response
class EntityTypeLoadMethodsResponse(BaseModel):
    """Response showing all supported load methods for an entity type."""
    entity_type_id: str
    entity_code: str
    entity_name: str
    default_load_method: Optional[str] = None
    supported_load_methods: List[str] = Field(default_factory=list)
    load_method_configs: Dict[str, Any] = Field(default_factory=dict)
    methods: List[LoadMethodInfo] = Field(default_factory=list, description="Detailed method information")


# Schema for configuring load on a dataset version
class ConfigureLoadRequest(BaseModel):
    """Request to configure load method for a dataset version."""
    load_method: str = Field(..., description="Load method to use (FBDI, REST_API, etc.)")
    load_config: Optional[Dict[str, Any]] = Field(None, description="Method-specific configuration")
    
    # FBDI-specific
    template_name: Optional[str] = Field(None, description="FBDI template name")
    import_process: Optional[str] = Field(None, description="Import process name")
    batch_size: Optional[int] = Field(None, description="Batch size for processing")
    
    # REST API-specific
    endpoint: Optional[str] = Field(None, description="REST API endpoint")
    method: Optional[str] = Field(None, description="HTTP method (POST, PUT)")
    
    # HDL-specific
    business_object: Optional[str] = Field(None, description="HDL business object")
    
    # Common
    notification_email: Optional[str] = Field(None, description="Email for notifications")
    auto_submit: Optional[bool] = Field(default=False, description="Auto-submit to ERP")


# Schema for load configuration response
class LoadConfigurationResponse(BaseModel):
    """Response after configuring load."""
    version_id: str
    version_number: int
    dataset_code: str
    load_method: str
    load_config: Dict[str, Any]
    configured_at: datetime
    configured_by: Optional[str] = None


# Schema for generating FBDI file
class GenerateFBDIRequest(BaseModel):
    """Request to generate FBDI file."""
    include_validation: Optional[bool] = Field(default=True, description="Include validation sheet")
    compress: Optional[bool] = Field(default=True, description="Create ZIP file")
    file_name: Optional[str] = Field(None, description="Custom file name")


# Schema for FBDI generation response
class GenerateFBDIResponse(BaseModel):
    """Response after generating FBDI file."""
    version_id: str
    file_path: str
    file_name: str
    file_size_bytes: int
    record_count: int
    generated_at: datetime
    download_url: Optional[str] = None


# Schema for executing load
class ExecuteLoadRequest(BaseModel):
    """Request to execute data load."""
    auto_submit: Optional[bool] = Field(default=False, description="Auto-submit import process")
    notification_email: Optional[str] = Field(None, description="Email for notifications")
    validate_only: Optional[bool] = Field(default=False, description="Only validate, don't import")
    batch_name: Optional[str] = Field(None, description="Batch name for tracking")


# Schema for load execution response
class ExecuteLoadResponse(BaseModel):
    """Response after initiating load execution."""
    version_id: str
    load_job_id: Optional[str] = None
    load_status: str
    load_file_path: Optional[str] = None
    load_started_at: datetime
    message: str


# Schema for load status
class LoadStatusResponse(BaseModel):
    """Response with load execution status."""
    version_id: str
    version_number: int
    dataset_code: str
    load_method: Optional[str] = None
    load_status: Optional[str] = None
    load_job_id: Optional[str] = None
    load_file_path: Optional[str] = None
    load_started_at: Optional[datetime] = None
    load_completed_at: Optional[datetime] = None
    load_error_message: Optional[str] = None
    load_records_processed: Optional[int] = None
    load_records_success: Optional[int] = None
    load_records_failed: Optional[int] = None
    duration_seconds: Optional[float] = None


# Schema for load method configuration update
class UpdateLoadMethodConfigRequest(BaseModel):
    """Request to update load method configuration for an entity type."""
    default_load_method: Optional[str] = None
    supported_load_methods: Optional[List[str]] = None
    load_method_configs: Optional[Dict[str, Any]] = None


# Schema for load method validation
class ValidateLoadConfigRequest(BaseModel):
    """Request to validate load configuration."""
    load_method: str
    load_config: Dict[str, Any]


# Schema for validation response
class ValidateLoadConfigResponse(BaseModel):
    """Response from load configuration validation."""
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
