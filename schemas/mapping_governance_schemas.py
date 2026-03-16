"""
Mapping Governance Pydantic Schemas (Phase 3 Enhanced)

Schemas for:
- DeploymentEnvironment
- MappingVersion
- MappingApprovalRule
- MappingApproval
- MappingTag
- MappingEnvironmentDeployment
- MappingChangelog

Location: schemas/mapping_governance_schemas.py
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, field_validator


# =============================================================================
# DEPLOYMENT ENVIRONMENT SCHEMAS
# =============================================================================

class DeploymentEnvironmentBase(BaseModel):
    """Base schema for deployment environment."""
    environment_code: str = Field(..., max_length=50, description="Environment code (e.g., DEV1, SIT, PROD)")
    environment_name: str = Field(..., max_length=200, description="Display name")
    environment_type: str = Field(..., description="Type: development, testing, staging, production")
    description: Optional[str] = None
    oracle_pod_url: Optional[str] = Field(None, max_length=500)
    oracle_instance_name: Optional[str] = Field(None, max_length=200)
    connection_config: Optional[Dict[str, Any]] = None
    sequence_order: int = Field(default=0, description="Order in deployment pipeline")
    is_production: bool = Field(default=False)
    requires_approval: bool = Field(default=True)
    is_active: bool = Field(default=True)


class DeploymentEnvironmentCreate(DeploymentEnvironmentBase):
    """Schema for creating deployment environment."""
    project_id: UUID


class DeploymentEnvironmentUpdate(BaseModel):
    """Schema for updating deployment environment."""
    environment_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    oracle_pod_url: Optional[str] = Field(None, max_length=500)
    oracle_instance_name: Optional[str] = Field(None, max_length=200)
    connection_config: Optional[Dict[str, Any]] = None
    sequence_order: Optional[int] = None
    is_production: Optional[bool] = None
    requires_approval: Optional[bool] = None
    is_active: Optional[bool] = None


class DeploymentEnvironmentResponse(DeploymentEnvironmentBase):
    """Schema for deployment environment response."""
    id: UUID
    project_id: UUID
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# =============================================================================
# MAPPING VERSION SCHEMAS
# =============================================================================

class MappingVersionBase(BaseModel):
    """Base schema for mapping version."""
    version_label: Optional[str] = Field(None, max_length=100, description="Version label (e.g., v1.0, v1.1-hotfix)")
    version_description: Optional[str] = None


class MappingVersionCreate(MappingVersionBase):
    """Schema for creating mapping version."""
    mapping_id: UUID


class MappingVersionResponse(MappingVersionBase):
    """Schema for mapping version response."""
    id: UUID
    mapping_id: UUID
    version_number: int
    baseline_status: str
    baselined_at: Optional[datetime] = None
    baselined_by: Optional[str] = None
    baseline_reason: Optional[str] = None
    is_forced_baseline: bool = False
    forced_baseline_approver: Optional[str] = None
    change_summary: Optional[str] = None
    breaking_changes: bool = False
    mapped_field_count: int
    total_field_count: int
    mapping_percentage: int
    is_latest: bool
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class MappingVersionDetailResponse(MappingVersionResponse):
    """Detailed version response including snapshots."""
    field_mappings_snapshot: Dict[str, Any]
    transform_rules_snapshot: Optional[Dict[str, Any]] = None
    validation_rules_snapshot: Optional[Dict[str, Any]] = None
    mapping_config_snapshot: Optional[Dict[str, Any]] = None
    changes_from_previous: Optional[Dict[str, Any]] = None


class BaselineRequest(BaseModel):
    """Request to baseline a version."""
    baseline_reason: Optional[str] = None
    is_forced: bool = Field(default=False, description="Force baseline without approvals")
    forced_approver: Optional[str] = Field(None, description="Required if is_forced=True")
    
    @field_validator('forced_approver')
    @classmethod
    def validate_forced_approver(cls, v, info):
        if info.data.get('is_forced') and not v:
            raise ValueError('forced_approver is required when is_forced=True')
        return v


class VersionCompareResponse(BaseModel):
    """Response for version comparison."""
    success: bool
    version_1: Dict[str, Any]
    version_2: Dict[str, Any]
    diff: Dict[str, Any]
    summary: str
    statistics: Dict[str, int]


class RollbackRequest(BaseModel):
    """Request to rollback to a previous version."""
    target_version_number: int
    rollback_reason: str = Field(..., min_length=10, description="Reason for rollback")


# =============================================================================
# MAPPING APPROVAL RULE SCHEMAS
# =============================================================================

class ApprovalStepConfig(BaseModel):
    """Configuration for a single approval step."""
    step: int = Field(..., ge=1)
    role_code: str = Field(..., description="Role code required for this step")
    approval_type: str = Field(default="general", description="Type: technical, functional, governance, financial, final")
    required: bool = Field(default=True, description="Whether this approval is mandatory")
    description: Optional[str] = None


class MappingApprovalRuleBase(BaseModel):
    """Base schema for approval rule."""
    rule_name: str = Field(..., max_length=200)
    rule_code: str = Field(..., max_length=100)
    description: Optional[str] = None
    applies_to_all: bool = Field(default=False, description="Catch-all rule for any mapping")
    approval_sequence: List[ApprovalStepConfig]
    min_approvals_required: int = Field(default=1, ge=1)
    allow_self_approval: bool = Field(default=False)
    require_sequential: bool = Field(default=True, description="Must follow step order")
    auto_approve_on_all: bool = Field(default=True)
    approval_timeout_hours: Optional[int] = Field(None, ge=1)
    escalation_role_code: Optional[str] = None
    priority: int = Field(default=0, description="Higher priority rules checked first")


class MappingApprovalRuleCreate(MappingApprovalRuleBase):
    """Schema for creating approval rule."""
    project_id: Optional[UUID] = Field(None, description="NULL for global rules")
    entity_type_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    operating_company_id: Optional[UUID] = None


class MappingApprovalRuleUpdate(BaseModel):
    """Schema for updating approval rule."""
    rule_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    approval_sequence: Optional[List[ApprovalStepConfig]] = None
    min_approvals_required: Optional[int] = Field(None, ge=1)
    allow_self_approval: Optional[bool] = None
    require_sequential: Optional[bool] = None
    approval_timeout_hours: Optional[int] = Field(None, ge=1)
    priority: Optional[int] = None
    is_active: Optional[bool] = None


class MappingApprovalRuleResponse(MappingApprovalRuleBase):
    """Schema for approval rule response."""
    id: UUID
    project_id: Optional[UUID] = None
    entity_type_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    operating_company_id: Optional[UUID] = None
    is_active: bool
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    # Joined names (optional)
    entity_type_name: Optional[str] = None
    erp_module_name: Optional[str] = None
    operating_company_name: Optional[str] = None
    
    class Config:
        from_attributes = True


# =============================================================================
# MAPPING APPROVAL SCHEMAS
# =============================================================================

class MappingApprovalResponse(BaseModel):
    """Schema for mapping approval response."""
    id: UUID
    mapping_id: UUID
    version_id: UUID
    rule_id: Optional[UUID] = None
    step_number: int
    approval_type: str
    required_role_code: str
    required_role_id: Optional[UUID] = None
    required_role_name: Optional[str] = None
    approver_user_id: Optional[UUID] = None
    approver_username: Optional[str] = None
    approver_role_code: Optional[str] = None
    approval_status: str
    decision_at: Optional[datetime] = None
    decision_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    is_delegated: bool = False
    due_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ApprovalActionRequest(BaseModel):
    """Request to approve or reject."""
    notes: Optional[str] = None


class RejectActionRequest(BaseModel):
    """Request to reject an approval."""
    rejection_reason: str = Field(..., min_length=10, description="Reason for rejection")


class ApprovalStatusResponse(BaseModel):
    """Overall approval status for a version."""
    has_approvals: bool
    total_steps: int
    approved_count: int
    pending_count: int
    rejected: bool
    all_approved: bool = False
    steps: List[Dict[str, Any]] = []


class InitiateApprovalRequest(BaseModel):
    """Request to initiate approval workflow."""
    version_id: UUID


class InitiateApprovalResponse(BaseModel):
    """Response from initiating approval workflow."""
    success: bool
    approval_ids: List[str] = []
    rule_used: Optional[str] = None
    required_approvals: int = 0
    total_steps: int = 0
    message: str
    error_message: Optional[str] = None


# =============================================================================
# MAPPING TAG SCHEMAS
# =============================================================================

class MappingTagBase(BaseModel):
    """Base schema for mapping tag."""
    tag_key: str = Field(..., max_length=100)
    tag_value: Optional[str] = Field(None, max_length=500)
    tag_type: str = Field(default="custom", description="Type: system, custom, metadata")


class MappingTagCreate(MappingTagBase):
    """Schema for creating mapping tag."""
    mapping_id: UUID
    reference_id: Optional[UUID] = Field(None, description="For system tags, the referenced entity")
    reference_type: Optional[str] = Field(None, description="entity_type, erp_module, operating_company")


class MappingTagResponse(MappingTagBase):
    """Schema for mapping tag response."""
    id: UUID
    mapping_id: UUID
    reference_id: Optional[UUID] = None
    reference_type: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class BulkTagRequest(BaseModel):
    """Request to add multiple tags."""
    tags: List[MappingTagBase]


# =============================================================================
# MAPPING ENVIRONMENT DEPLOYMENT SCHEMAS
# =============================================================================

class MappingEnvironmentDeploymentBase(BaseModel):
    """Base schema for environment deployment."""
    deployment_notes: Optional[str] = None


class DeployToEnvironmentRequest(MappingEnvironmentDeploymentBase):
    """Request to deploy a version to an environment."""
    version_id: UUID
    environment_id: UUID


class MappingEnvironmentDeploymentResponse(MappingEnvironmentDeploymentBase):
    """Schema for environment deployment response."""
    id: UUID
    mapping_id: UUID
    version_id: UUID
    environment_id: UUID
    deployment_status: str
    deployed_at: Optional[datetime] = None
    deployed_by: Optional[str] = None
    is_active: bool
    activated_at: Optional[datetime] = None
    deactivated_at: Optional[datetime] = None
    previous_version_id: Optional[UUID] = None
    rollback_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    # Joined fields
    environment_code: Optional[str] = None
    environment_name: Optional[str] = None
    version_number: Optional[int] = None
    version_label: Optional[str] = None
    
    class Config:
        from_attributes = True


class ActivateDeploymentRequest(BaseModel):
    """Request to activate a deployment."""
    pass


class RollbackDeploymentRequest(BaseModel):
    """Request to rollback a deployment."""
    rollback_reason: str = Field(..., min_length=10)
    target_version_id: Optional[UUID] = Field(None, description="If not specified, rollback to previous")


# =============================================================================
# MAPPING CHANGELOG SCHEMAS
# =============================================================================

class MappingChangelogResponse(BaseModel):
    """Schema for changelog entry response."""
    id: UUID
    mapping_id: UUID
    version_id: Optional[UUID] = None
    change_type: str
    change_category: Optional[str] = None
    field_name: Optional[str] = None
    previous_value: Optional[Dict[str, Any]] = None
    new_value: Optional[Dict[str, Any]] = None
    change_description: Optional[str] = None
    from_version_number: Optional[int] = None
    to_version_number: Optional[int] = None
    is_breaking_change: bool = False
    impact_level: Optional[str] = None
    changed_by: Optional[str] = None
    changed_at: datetime
    change_reason: Optional[str] = None
    
    # Joined fields
    version_number: Optional[int] = None
    version_label: Optional[str] = None
    
    class Config:
        from_attributes = True


# =============================================================================
# PROJECT ATTRIBUTE ASSIGNMENT SCHEMAS
# =============================================================================

class AssignProjectAttributesRequest(BaseModel):
    """Request to assign project attributes to a mapping."""
    entity_type_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    operating_company_id: Optional[UUID] = None


# =============================================================================
# SUMMARY/AGGREGATE SCHEMAS
# =============================================================================

class MappingGovernanceSummary(BaseModel):
    """Summary of mapping governance state."""
    mapping_id: UUID
    mapping_name: str
    
    # Project attributes
    entity_type: Optional[str] = None
    erp_module: Optional[str] = None
    operating_company: Optional[str] = None
    
    # Version info
    current_version_number: int
    current_version_status: str
    total_versions: int
    
    # Approval info
    requires_approval: bool
    approval_status: Optional[ApprovalStatusResponse] = None
    
    # Deployment info
    active_deployments: List[Dict[str, Any]] = []
    
    # Tags
    tags: List[Dict[str, str]] = []


class PendingApprovalsForUser(BaseModel):
    """List of pending approvals for a user."""
    user_id: UUID
    username: str
    user_roles: List[str]
    pending_approvals: List[MappingApprovalResponse]
    total_count: int
