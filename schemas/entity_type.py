"""
Pydantic schemas for Entity Type entity.
Used for request validation and response serialization.

UPDATED: Added 3 load method configuration fields
- default_load_method: str (FBDI, REST_API, HDL, etc.)
- supported_load_methods: List[str]
- load_method_configs: Dict[str, Any]
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


# Base schema with common fields
class EntityTypeBase(BaseModel):
    """Base Entity Type schema with common fields."""
    entity_type_code: str = Field(..., min_length=1, max_length=100, description="Unique entity code", validation_alias="entity_code", serialization_alias="entity_code")
    entity_type_name: str = Field(..., min_length=1, max_length=255, description="Entity display name", validation_alias="entity_name", serialization_alias="entity_name")
    category: Optional[str] = Field(None, max_length=100, description="Category (e.g., 'MASTER', 'TRANSACTION')")
    domain: Optional[str] = Field(None, max_length=100, description="Business domain (e.g., 'PROCUREMENT', 'HCM')")
    level: Optional[int] = Field(default=1, ge=1, description="Hierarchy level")
    is_standalone: Optional[bool] = Field(default=True, description="Can exist independently")
    description: Optional[str] = Field(None, description="Entity description")
    erp_object_name: Optional[str] = Field(None, max_length=255, description="ERP object name")
    fbdi_template_name: Optional[str] = Field(None, max_length=255, description="FBDI template name")
    api_endpoint: Optional[str] = Field(None, max_length=500, description="REST API endpoint")
    expected_row_count_range: Optional[str] = Field(None, max_length=50, description="Expected volume")
    
    # NEW: Load method configuration fields
    default_load_method: Optional[str] = Field(None, max_length=50, description="Default load method (FBDI, REST_API, etc.)")
    supported_load_methods: Optional[List[str]] = Field(None, description="Supported load methods")
    load_method_configs: Optional[Dict[str, Any]] = Field(None, description="Load method configurations")


# Schema for creating a new entity type
class EntityTypeCreate(EntityTypeBase):
    """Schema for creating a new entity type."""
    erp_module_id: Optional[str] = Field(None, description="ERP module ID (optional)")
    parent_entity_type_id: Optional[str] = Field(None, description="Parent entity type ID (optional)")


# Schema for updating an existing entity type
class EntityTypeUpdate(BaseModel):
    """Schema for updating an existing entity type."""
    entity_type_code: Optional[str] = Field(None, min_length=1, max_length=100, validation_alias="entity_code")
    entity_type_name: Optional[str] = Field(None, min_length=1, max_length=255, validation_alias="entity_name")
    category: Optional[str] = Field(None, max_length=100)
    domain: Optional[str] = Field(None, max_length=100)
    level: Optional[int] = Field(None, ge=1)
    is_standalone: Optional[bool] = None
    description: Optional[str] = None
    erp_object_name: Optional[str] = Field(None, max_length=255)
    fbdi_template_name: Optional[str] = Field(None, max_length=255)
    api_endpoint: Optional[str] = Field(None, max_length=500)
    expected_row_count_range: Optional[str] = Field(None, max_length=50)
    erp_module_id: Optional[str] = None
    parent_entity_type_id: Optional[str] = None
    
    # NEW: Load method fields can also be updated
    default_load_method: Optional[str] = Field(None, max_length=50)
    supported_load_methods: Optional[List[str]] = None
    load_method_configs: Optional[Dict[str, Any]] = None


# Schema for entity type responses
class EntityTypeResponse(BaseModel):
    """Schema for entity type responses."""
    id: str
    entity_code: str
    entity_name: str
    erp_module_id: Optional[str] = None
    parent_entity_type_id: Optional[str] = None
    category: Optional[str] = None
    domain: Optional[str] = None
    level: int
    is_standalone: bool
    description: Optional[str] = None
    erp_object_name: Optional[str] = None
    fbdi_template_name: Optional[str] = None
    api_endpoint: Optional[str] = None
    expected_row_count_range: Optional[str] = None
    
    # NEW: Load method configuration in response
    default_load_method: Optional[str] = None
    supported_load_methods: Optional[List[str]] = None
    load_method_configs: Optional[Dict[str, Any]] = None
    
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    
    # Computed fields
    erp_module_name: Optional[str] = Field(default=None, description="ERP module name")
    parent_entity_name: Optional[str] = Field(default=None, description="Parent entity type name")
    child_count: Optional[int] = Field(default=None, description="Number of child entity types")
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )


# Schema for entity type list responses
class EntityTypeListResponse(BaseModel):
    """Schema for paginated entity type list responses."""
    total: int = Field(..., description="Total number of entity types")
    skip: int = Field(..., description="Number of records skipped")
    limit: int = Field(..., description="Number of records returned")
    items: list[EntityTypeResponse] = Field(..., description="Entity type items")


# Schema for entity type tree node
class EntityTypeTreeNode(BaseModel):
    """Hierarchical tree node for entity type."""
    id: str
    entity_code: str
    entity_name: str
    category: Optional[str] = None
    domain: Optional[str] = None
    parent_entity_type_id: Optional[str] = None
    level: int
    children: List['EntityTypeTreeNode'] = Field(default_factory=list)
    
    model_config = ConfigDict(from_attributes=True)


# Schema for entity type statistics
class EntityTypeStatistics(BaseModel):
    """Schema for entity type statistics."""
    entity_type_id: str
    entity_code: str
    entity_name: str
    category: Optional[str] = None
    domain: Optional[str] = None
    child_entity_count: int = Field(default=0, description="Number of child entity types")
    is_standalone: bool
    level: int
