"""
Pydantic schemas for ERP Module entity.
Used for request validation and response serialization.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


# Base schema with common fields
class ERPModuleBase(BaseModel):
    """Base ERP Module schema with common fields."""
    module_code: str = Field(..., min_length=1, max_length=50, description="Module code (e.g., 'GL', 'AP')")
    module_name: str = Field(..., min_length=1, max_length=255, description="Module name (e.g., 'General Ledger')")
    functional_area: Optional[str] = Field(None, max_length=100, description="Functional area (e.g., 'Finance')")
    sub_area: Optional[str] = Field(None, max_length=100, description="Sub-area within functional area")
    level: Optional[int] = Field(default=1, ge=1, description="Hierarchy level")
    description: Optional[str] = Field(None, description="Module description")
    is_active: Optional[bool] = Field(default=True, description="Whether module is active")
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
        description="Additional metadata"
    )


# Schema for creating a new ERP module
class ERPModuleCreate(ERPModuleBase):
    """Schema for creating a new ERP module."""
    erp_system_id: str = Field(..., description="Parent ERP system ID (required)")
    parent_module_id: Optional[str] = Field(None, description="Parent module ID for sub-modules (optional)")


# Schema for updating an existing ERP module
class ERPModuleUpdate(BaseModel):
    """Schema for updating an existing ERP module."""
    module_code: Optional[str] = Field(None, min_length=1, max_length=50)
    module_name: Optional[str] = Field(None, min_length=1, max_length=255)
    functional_area: Optional[str] = Field(None, max_length=100)
    sub_area: Optional[str] = Field(None, max_length=100)
    level: Optional[int] = Field(None, ge=1)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    parent_module_id: Optional[str] = None
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata"
    )


# Schema for ERP module responses
class ERPModuleResponse(ERPModuleBase):
    """Schema for ERP module responses."""
    id: str
    erp_system_id: str
    parent_module_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    # Computed fields
    erp_system_name: Optional[str] = Field(default=None, description="ERP system name")
    parent_module_name: Optional[str] = Field(default=None, description="Parent module name")
    child_count: Optional[int] = Field(default=None, description="Number of child modules")
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )


# Schema for ERP module list responses
class ERPModuleListResponse(BaseModel):
    """Schema for paginated ERP module list responses."""
    total: int = Field(..., description="Total number of ERP modules")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[ERPModuleResponse] = Field(..., description="ERP module items")


# Schema for module tree node
class ERPModuleTreeNode(BaseModel):
    """Hierarchical tree node for ERP module."""
    id: str
    module_code: str
    module_name: str
    functional_area: Optional[str] = None
    parent_module_id: Optional[str] = None
    level: int
    children: List['ERPModuleTreeNode'] = Field(default_factory=list)
    
    model_config = ConfigDict(from_attributes=True)


# Schema for ERP module statistics
class ERPModuleStatistics(BaseModel):
    """Schema for ERP module statistics."""
    module_id: str
    module_code: str
    module_name: str
    erp_system_name: str
    child_module_count: int = Field(default=0, description="Number of child modules")
    is_active: bool
    level: int
