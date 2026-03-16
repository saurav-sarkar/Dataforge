"""
Pydantic schemas for ERP System entity.
Used for request validation and response serialization.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


# Base schema with common fields
class ERPSystemBase(BaseModel):
    """Base ERP System schema with common fields."""
    system_code: str = Field(..., min_length=1, max_length=50, description="Unique system code (e.g., 'ORACLE_FUSION')")
    system_name: str = Field(..., min_length=1, max_length=255, description="Display name (e.g., 'Oracle Fusion Cloud')")
    vendor: str = Field(..., min_length=1, max_length=100, description="Vendor name (e.g., 'Oracle', 'SAP')")
    version: Optional[str] = Field(None, max_length=50, description="Version/release")
    description: Optional[str] = Field(None, description="System description")
    supports_fbdi: Optional[bool] = Field(default=False, description="Supports File-Based Data Import")
    supports_rest_api: Optional[bool] = Field(default=False, description="Supports REST API")
    supports_soap_api: Optional[bool] = Field(default=False, description="Supports SOAP/Web Services")
    is_active: Optional[bool] = Field(default=True, description="Whether system is active")
    is_supported: Optional[bool] = Field(default=True, description="Whether DASM supports this system")
    documentation_url: Optional[str] = Field(None, max_length=500, description="Documentation URL")
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
        description="Additional metadata"
    )


# Schema for creating a new ERP system
class ERPSystemCreate(ERPSystemBase):
    """Schema for creating a new ERP system."""
    pass


# Schema for updating an existing ERP system
class ERPSystemUpdate(BaseModel):
    """Schema for updating an existing ERP system."""
    system_code: Optional[str] = Field(None, min_length=1, max_length=50)
    system_name: Optional[str] = Field(None, min_length=1, max_length=255)
    vendor: Optional[str] = Field(None, min_length=1, max_length=100)
    version: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    supports_fbdi: Optional[bool] = None
    supports_rest_api: Optional[bool] = None
    supports_soap_api: Optional[bool] = None
    is_active: Optional[bool] = None
    is_supported: Optional[bool] = None
    documentation_url: Optional[str] = Field(None, max_length=500)
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata"
    )


# Schema for ERP system responses
class ERPSystemResponse(ERPSystemBase):
    """Schema for ERP system responses."""
    id: str
    created_at: datetime
    updated_at: datetime
    
    # Computed fields
    module_count: Optional[int] = Field(default=None, description="Number of modules")
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )


# Schema for ERP system list responses
class ERPSystemListResponse(BaseModel):
    """Schema for paginated ERP system list responses."""
    total: int = Field(..., description="Total number of ERP systems")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[ERPSystemResponse] = Field(..., description="ERP system items")


# Schema for ERP system statistics
class ERPSystemStatistics(BaseModel):
    """Schema for ERP system statistics."""
    system_id: str
    system_code: str
    system_name: str
    vendor: str
    module_count: int = Field(default=0, description="Number of modules")
    active_module_count: int = Field(default=0, description="Number of active modules")
    supports_fbdi: bool
    supports_rest_api: bool
    supports_soap_api: bool
