"""
Pydantic schemas for Dataset entity.
Used for request validation and response serialization.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


# Base schema with common fields
class DatasetBase(BaseModel):
    """Base Dataset schema with common fields."""
    dataset_code: str = Field(..., min_length=1, max_length=100, description="Dataset code (unique per project)")
    dataset_name: str = Field(..., min_length=1, max_length=255, description="Dataset name")
    domain: Optional[str] = Field(None, max_length=100, description="Domain (DEPRECATED - use entity_type_id)")
    entity_type: Optional[str] = Field(None, max_length=100, description="Entity type string (DEPRECATED)")
    description: Optional[str] = Field(None, description="Dataset description")
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata",
        description="Additional metadata"
    )


# Schema for creating a new dataset
class DatasetCreate(DatasetBase):
    """Schema for creating a new dataset."""
    project_id: str = Field(..., description="Parent project ID (required)")
    operating_company_id: Optional[str] = Field(None, description="Operating company ID (optional)")
    erp_system_id: Optional[str] = Field(None, description="ERP system ID (optional)")
    erp_module_id: Optional[str] = Field(None, description="ERP module ID (optional)")
    entity_type_id: Optional[str] = Field(None, description="Entity type ID (optional)")
    parent_dataset_id: Optional[str] = Field(None, description="Parent dataset ID for hierarchical datasets (optional)")


# Schema for updating an existing dataset
class DatasetUpdate(BaseModel):
    """Schema for updating an existing dataset."""
    dataset_code: Optional[str] = Field(None, min_length=1, max_length=100)
    dataset_name: Optional[str] = Field(None, min_length=1, max_length=255)
    domain: Optional[str] = Field(None, max_length=100)
    entity_type: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    operating_company_id: Optional[str] = None
    erp_system_id: Optional[str] = None
    erp_module_id: Optional[str] = None
    entity_type_id: Optional[str] = None
    parent_dataset_id: Optional[str] = None
    ready_version_id: Optional[str] = Field(None, description="Set the ready version")
    metadata_: Optional[Dict[str, Any]] = Field(
        default=None,
        validation_alias="metadata_",
        serialization_alias="metadata"
    )


# Schema for dataset responses
class DatasetResponse(DatasetBase):
    """Schema for dataset responses."""
    id: str
    project_id: str
    operating_company_id: Optional[str] = None
    erp_system_id: Optional[str] = None
    erp_module_id: Optional[str] = None
    entity_type_id: Optional[str] = None
    parent_dataset_id: Optional[str] = None
    current_version_number: int
    ready_version_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # Computed fields (from relationships)
    project_name: Optional[str] = Field(default=None, description="Project name")
    opco_name: Optional[str] = Field(default=None, description="Operating company name")
    erp_system_name: Optional[str] = Field(default=None, description="ERP system name")
    erp_module_name: Optional[str] = Field(default=None, description="ERP module name")
    entity_type_name: Optional[str] = Field(default=None, description="Entity type name")
    parent_dataset_name: Optional[str] = Field(default=None, description="Parent dataset name")
    version_count: Optional[int] = Field(default=None, description="Number of versions")
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )


# Schema for dataset list responses
class DatasetListResponse(BaseModel):
    """Schema for paginated dataset list responses."""
    total: int = Field(..., description="Total number of datasets")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[DatasetResponse] = Field(..., description="Dataset items")


# Schema for dataset summary (lightweight)
class DatasetSummary(BaseModel):
    """Lightweight dataset summary for listings."""
    id: str
    dataset_code: str
    dataset_name: str
    project_id: str
    operating_company_id: Optional[str] = None
    erp_module_id: Optional[str] = None
    entity_type_id: Optional[str] = None
    parent_dataset_id: Optional[str] = None
    current_version_number: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Schema for dataset hierarchy tree
class DatasetTreeNode(BaseModel):
    """Hierarchical tree node for dataset."""
    id: str
    dataset_code: str
    dataset_name: str
    parent_dataset_id: Optional[str] = None
    current_version_number: int
    entity_type_name: Optional[str] = None
    children: List['DatasetTreeNode'] = Field(default_factory=list)
    
    model_config = ConfigDict(from_attributes=True)


# Schema for dataset statistics
class DatasetStatistics(BaseModel):
    """Schema for dataset statistics."""
    dataset_id: str
    dataset_code: str
    dataset_name: str
    current_version_number: int
    version_count: int = Field(default=0, description="Total number of versions")
    ready_version_number: Optional[int] = Field(default=None, description="Version number that is ready")
    child_dataset_count: int = Field(default=0, description="Number of child datasets")
    total_records: int = Field(default=0, description="Total records across all versions")
    versions_summary: Dict[str, int] = Field(default_factory=dict, description="Version counts by status")
