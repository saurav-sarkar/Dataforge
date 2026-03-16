"""
Project-Rule Association API Schemas
Pydantic schemas for Project-Rule relationship endpoints
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# Project-Rule Association Schemas
# ============================================================================

class ProjectRuleBase(BaseModel):
    """Base schema for Project-Rule association"""
    project_id: UUID = Field(..., description="Project identifier")
    rule_id: UUID = Field(..., description="Rule identifier")
    execution_order: Optional[int] = Field(
        None,
        ge=1,
        description="Execution order within project"
    )
    is_mandatory: bool = Field(
        True,
        description="Whether rule is mandatory for this project"
    )
    configuration: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Project-specific rule configuration"
    )


class ProjectRuleCreate(ProjectRuleBase):
    """Schema for creating a project-rule association"""
    pass


class ProjectRuleUpdate(BaseModel):
    """Schema for updating a project-rule association"""
    execution_order: Optional[int] = Field(None, ge=1)
    is_mandatory: Optional[bool] = None
    is_active: Optional[bool] = None
    configuration: Optional[Dict[str, Any]] = None


class ProjectRuleResponse(ProjectRuleBase):
    """Schema for Project-Rule association response"""
    id: UUID
    is_active: bool = Field(True, validation_alias="is_enabled", description="Association active status")
    added_by: Optional[str] = Field(None, validation_alias="created_by", description="User who added the association")
    added_at: Optional[datetime] = Field(None, validation_alias="created_at", description="When association was created")
    updated_at: datetime

    # Extended information
    project_name: Optional[str] = Field(None, description="Project name")
    rule_code: Optional[str] = Field(None, description="Rule code")
    rule_name: Optional[str] = Field(None, description="Rule name")
    rule_description: Optional[str] = Field(None, description="Rule description")
    rule_category: Optional[str] = Field(None, description="Rule category")
    rule_scope: Optional[str] = Field(None, description="Rule scope")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ProjectRuleListResponse(BaseModel):
    """Schema for paginated list of project-rule associations"""
    items: List[ProjectRuleResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# Bulk Association Schemas
# ============================================================================

class BulkProjectRuleCreate(BaseModel):
    """Schema for bulk project-rule association"""
    project_id: UUID = Field(..., description="Project identifier")
    rule_ids: List[UUID] = Field(
        ...,
        min_length=1,
        description="List of rule identifiers to associate"
    )
    is_mandatory: bool = Field(True, description="Default mandatory flag")
    start_order: int = Field(
        1,
        ge=1,
        description="Starting execution order number"
    )
    added_by: str = Field(..., description="User adding associations")


class BulkProjectRuleResponse(BaseModel):
    """Schema for bulk association response"""
    project_id: UUID
    total_rules: int
    associations_created: int
    associations: List[ProjectRuleResponse]
    skipped: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Rules that were skipped with reasons"
    )


class RulesetAssociationRequest(BaseModel):
    """Schema for associating all rules from a ruleset"""
    project_id: UUID
    ruleset_id: UUID
    is_mandatory: bool = Field(True)
    preserve_order: bool = Field(
        True,
        description="Preserve ruleset execution order"
    )
    added_by: str


# ============================================================================
# Project Rules Summary Schemas
# ============================================================================

class ProjectRulesSummary(BaseModel):
    """Schema for project rules summary"""
    project_id: UUID
    project_name: str
    total_rules: int
    active_rules: int
    inactive_rules: int
    mandatory_rules: int
    optional_rules: int
    categories: Dict[str, int] = Field(
        default_factory=dict,
        description="Rule count by category"
    )


class RuleProjectsSummary(BaseModel):
    """Schema for rule's project associations summary"""
    rule_id: UUID
    rule_name: str
    total_projects: int
    active_associations: int
    mandatory_in_projects: int
    project_names: List[str] = Field(
        default_factory=list,
        description="List of associated project names"
    )


# ============================================================================
# Validation Schemas
# ============================================================================

class AssociationValidation(BaseModel):
    """Schema for validating an association"""
    is_valid: bool
    validation_errors: List[str] = Field(default_factory=list)
    validation_warnings: List[str] = Field(default_factory=list)
    can_associate: bool


class AssociationConflict(BaseModel):
    """Schema for association conflict detection"""
    has_conflicts: bool
    conflicts: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of conflicting associations"
    )
    resolution_suggestions: List[str] = Field(default_factory=list)


# ============================================================================
# Reordering Schemas
# ============================================================================

class ReorderRequest(BaseModel):
    """Schema for reordering project rules"""
    rule_order: List[UUID] = Field(
        ...,
        min_length=1,
        description="Ordered list of rule IDs"
    )


class ReorderResponse(BaseModel):
    """Schema for reorder operation response"""
    project_id: UUID
    rules_reordered: int
    new_order: List[Dict[str, Any]]


# ============================================================================
# Export/Import Schemas
# ============================================================================

class ProjectRulesExport(BaseModel):
    """Schema for exporting project rules configuration"""
    project_id: UUID
    project_name: str
    export_date: datetime
    rules: List[ProjectRuleResponse]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ProjectRulesImport(BaseModel):
    """Schema for importing project rules configuration"""
    target_project_id: UUID
    rules: List[ProjectRuleCreate]
    overwrite_existing: bool = Field(
        False,
        description="Overwrite existing associations"
    )
    imported_by: str
