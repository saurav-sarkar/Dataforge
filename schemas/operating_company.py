"""
Pydantic schemas for Operating Company entity.
Used for request validation and response serialization.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


# Base schema with common fields
class OperatingCompanyBase(BaseModel):
    """Base Operating Company schema with common fields."""
    opco_code: str = Field(..., min_length=1, max_length=50, description="Unique operating company code")
    opco_name: str = Field(..., min_length=1, max_length=255, description="Operating company name")
    short_name: Optional[str] = Field(None, max_length=100, description="Short/display name")
    legal_entity_name: Optional[str] = Field(None, max_length=255, description="Legal entity name")
    country: Optional[str] = Field(None, max_length=100, description="Country")
    region: Optional[str] = Field(None, max_length=100, description="Region")
    currency: Optional[str] = Field(None, max_length=10, description="Currency code")
    business_unit: Optional[str] = Field(None, max_length=100, description="Business unit or division")
    ledger_name: Optional[str] = Field(None, max_length=100, description="Primary ledger in target ERP")
    is_active: Optional[bool] = Field(default=True, description="Whether the OpCo is active")
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
        description="Additional metadata"
    )


# Schema for creating a new operating company
class OperatingCompanyCreate(OperatingCompanyBase):
    """Schema for creating a new operating company."""
    project_id: str = Field(..., description="Project ID (required)")
    parent_opco_id: Optional[str] = Field(None, description="Parent operating company ID (for hierarchy)")
    level: Optional[int] = Field(default=1, description="Hierarchy level")


# Schema for updating an existing operating company
class OperatingCompanyUpdate(BaseModel):
    """Schema for updating an existing operating company."""
    opco_name: Optional[str] = Field(None, min_length=1, max_length=255)
    short_name: Optional[str] = Field(None, max_length=100)
    legal_entity_name: Optional[str] = Field(None, max_length=255)
    country: Optional[str] = Field(None, max_length=100)
    region: Optional[str] = Field(None, max_length=100)
    currency: Optional[str] = Field(None, max_length=10)
    business_unit: Optional[str] = Field(None, max_length=100)
    ledger_name: Optional[str] = Field(None, max_length=100)
    parent_opco_id: Optional[str] = None
    level: Optional[int] = None
    is_active: Optional[bool] = None
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata"
    )


# Schema for operating company responses
class OperatingCompanyResponse(OperatingCompanyBase):
    """Schema for operating company responses."""
    id: str
    project_id: str
    parent_opco_id: Optional[str] = None
    level: int
    path: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # Computed fields
    child_count: Optional[int] = Field(default=0, description="Number of child operating companies")
    dataset_count: Optional[int] = Field(default=0, description="Number of datasets")
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )


# Schema for operating company list responses
class OperatingCompanyListResponse(BaseModel):
    """Schema for paginated operating company list responses."""
    total: int = Field(..., description="Total number of operating companies")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[OperatingCompanyResponse] = Field(..., description="Operating company items")


# Schema for operating company hierarchy (tree structure)
class OperatingCompanyTree(BaseModel):
    """Schema for operating company hierarchy tree."""
    id: str
    opco_code: str
    opco_name: str
    country: Optional[str] = None
    level: int
    is_active: bool
    children: List['OperatingCompanyTree'] = Field(default_factory=list, description="Child operating companies")
    
    model_config = ConfigDict(from_attributes=True)


# Schema for operating company summary (lightweight)
class OperatingCompanySummary(BaseModel):
    """Lightweight operating company summary for listings."""
    id: str
    opco_code: str
    opco_name: str
    project_id: str
    country: Optional[str] = None
    parent_opco_id: Optional[str] = None
    level: int
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
