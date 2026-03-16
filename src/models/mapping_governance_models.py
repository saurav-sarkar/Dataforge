"""
Mapping Governance Database Models (Phase 3 Enhanced)

SQLAlchemy 2.0 models for:
- DeploymentEnvironment
- MappingVersion
- MappingApprovalRule
- MappingApproval
- MappingTag
- MappingEnvironmentDeployment
- MappingChangelog

File Location: src/models/mapping_governance_models.py
"""
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    text,
    Index,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base

# TYPE_CHECKING imports - only used by Pylance/mypy, not at runtime
if TYPE_CHECKING:
    from .organization_models import Project, OperatingCompany
    from .platform_models import EntityType, ERPModule
    from .user_models import User
    from .governance_models import Role


# =============================================================================
# DEPLOYMENT ENVIRONMENTS
# =============================================================================

class DeploymentEnvironment(Base):
    """
    Deployment Environment
    
    Tracks deployment environments (DEV, SIT, UAT, PREPROD, PROD, etc.)
    for mapping version deployments.
    """
    __tablename__ = "deployment_environments"
    
    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    # Project Association
    project_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("projects.id"),
        nullable=False
    )
    
    # Environment Identification
    environment_code: Mapped[str] = mapped_column(String(50), nullable=False)
    environment_name: Mapped[str] = mapped_column(String(200), nullable=False)
    environment_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # Values: development, testing, staging, production
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Environment Details
    oracle_pod_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    oracle_instance_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    connection_config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Ordering and Status
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    is_production: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    
    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )
    
    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="deployment_environments")
    deployments: Mapped[List["MappingEnvironmentDeployment"]] = relationship(
        "MappingEnvironmentDeployment", back_populates="environment", lazy="dynamic"
    )
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('project_id', 'environment_code', name='uq_deployment_env_project_code'),
        Index('ix_deployment_env_project', 'project_id'),
        Index('ix_deployment_env_type', 'environment_type'),
    )
    
    def __repr__(self) -> str:
        return f"<DeploymentEnvironment(code='{self.environment_code}', type='{self.environment_type}')>"


# =============================================================================
# MAPPING VERSIONS
# =============================================================================

class MappingVersion(Base):
    """
    Mapping Version
    
    Stores version history for source-to-load mappings.
    Each version contains a frozen snapshot of the mapping configuration.
    """
    __tablename__ = "mapping_versions"
    
    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    # Parent Mapping (cross-DB UUID — source_to_load_mappings is in Client Data DB)
    mapping_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False
    )

    # Version Identification
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    version_label: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    version_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Snapshot of mapping at this version
    field_mappings_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    transform_rules_snapshot: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    validation_rules_snapshot: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    mapping_config_snapshot: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Baseline Status
    baseline_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default="draft"
    )

    # Baseline Details
    baselined_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    baselined_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    baseline_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_forced_baseline: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    forced_baseline_approver: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Change Tracking
    changes_from_previous: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    change_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    breaking_changes: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Statistics
    mapped_field_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    total_field_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    mapping_percentage: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Status
    is_latest: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )

    # Relationships (no cross-DB relationships)
    approvals: Mapped[List["MappingApproval"]] = relationship(
        "MappingApproval", back_populates="version", lazy="dynamic"
    )
    deployments: Mapped[List["MappingEnvironmentDeployment"]] = relationship(
        "MappingEnvironmentDeployment", back_populates="version", lazy="dynamic"
    )
    changelogs: Mapped[List["MappingChangelog"]] = relationship(
        "MappingChangelog", back_populates="version", lazy="dynamic"
    )
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('mapping_id', 'version_number', name='uq_mapping_version_number'),
        Index('ix_mapping_version_mapping', 'mapping_id'),
        Index('ix_mapping_version_status', 'baseline_status'),
        Index('ix_mapping_version_latest', 'mapping_id', 'is_latest'),
    )
    
    def __repr__(self) -> str:
        return f"<MappingVersion(mapping={self.mapping_id}, v{self.version_number}, status='{self.baseline_status}')>"


# =============================================================================
# MAPPING APPROVAL RULES
# =============================================================================

class MappingApprovalRule(Base):
    """
    Mapping Approval Rule
    
    Configures which roles are required to approve mappings
    based on entity type, ERP module, or operating company.
    """
    __tablename__ = "mapping_approval_rules"
    
    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    # Project Association (NULL = global rule)
    project_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("projects.id"),
        nullable=True
    )
    
    # Rule Identification
    rule_name: Mapped[str] = mapped_column(String(200), nullable=False)
    rule_code: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Scope
    entity_type_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("entity_types.id"),
        nullable=True
    )
    erp_module_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("erp_modules.id"),
        nullable=True
    )
    operating_company_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("operating_companies.id"),
        nullable=True
    )
    applies_to_all: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    
    # Approval Sequence
    approval_sequence: Mapped[dict] = mapped_column(JSONB, nullable=False)
    # Structure: [{"step": 1, "role_code": "TECH_LEAD", "approval_type": "technical", "required": true}, ...]
    
    # Rule Settings
    min_approvals_required: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    allow_self_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    require_sequential: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    auto_approve_on_all: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    
    # Timeout
    approval_timeout_hours: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    escalation_role_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Priority
    priority: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    
    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )
    
    # Relationships
    project: Mapped[Optional["Project"]] = relationship("Project")
    entity_type: Mapped[Optional["EntityType"]] = relationship("EntityType")
    erp_module: Mapped[Optional["ERPModule"]] = relationship("ERPModule")
    operating_company: Mapped[Optional["OperatingCompany"]] = relationship("OperatingCompany")
    approvals: Mapped[List["MappingApproval"]] = relationship(
        "MappingApproval", back_populates="rule", lazy="dynamic"
    )
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('project_id', 'rule_code', name='uq_approval_rule_project_code'),
        Index('ix_approval_rule_project', 'project_id'),
        Index('ix_approval_rule_entity', 'entity_type_id'),
        Index('ix_approval_rule_module', 'erp_module_id'),
        Index('ix_approval_rule_priority', 'priority', 'is_active'),
    )
    
    def __repr__(self) -> str:
        return f"<MappingApprovalRule(code='{self.rule_code}', priority={self.priority})>"


# =============================================================================
# MAPPING APPROVALS
# =============================================================================

class MappingApproval(Base):
    """
    Mapping Approval
    
    Tracks individual approval decisions for mapping versions.
    """
    __tablename__ = "mapping_approvals"
    
    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    # References — mapping_id is cross-DB UUID (Client Data DB)
    mapping_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False
    )
    version_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("mapping_versions.id", ondelete="CASCADE"),
        nullable=False
    )
    rule_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("mapping_approval_rules.id"),
        nullable=True
    )

    # Approval Step
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    approval_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # Required Role
    required_role_code: Mapped[str] = mapped_column(String(50), nullable=False)
    required_role_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("roles.id"),
        nullable=True
    )

    # Approver
    approver_user_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True
    )
    approver_username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    approver_role_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Status
    approval_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default="pending"
    )

    # Decision Details
    decision_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    decision_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Delegation
    delegated_from_user_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True
    )
    is_delegated: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Timeout
    due_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    reminder_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    escalated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Audit
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )

    # Relationships (no cross-DB relationships)
    version: Mapped["MappingVersion"] = relationship(
        "MappingVersion", back_populates="approvals"
    )
    rule: Mapped[Optional["MappingApprovalRule"]] = relationship(
        "MappingApprovalRule", back_populates="approvals"
    )
    required_role: Mapped[Optional["Role"]] = relationship("Role", foreign_keys=[required_role_id])
    approver: Mapped[Optional["User"]] = relationship("User", foreign_keys=[approver_user_id])
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('version_id', 'step_number', name='uq_approval_version_step'),
        Index('ix_approval_mapping', 'mapping_id'),
        Index('ix_approval_version', 'version_id'),
        Index('ix_approval_status', 'approval_status'),
        Index('ix_approval_approver', 'approver_user_id'),
        Index('ix_approval_pending', 'approval_status', 'required_role_code'),
    )
    
    def __repr__(self) -> str:
        return f"<MappingApproval(version={self.version_id}, step={self.step_number}, status='{self.approval_status}')>"


# =============================================================================
# MAPPING TAGS
# =============================================================================

class MappingTag(Base):
    """
    Mapping Tag
    
    Flexible tagging system for mappings supporting both
    system tags (entity_type, erp_module, opco) and custom tags.
    """
    __tablename__ = "mapping_tags"
    
    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    # Parent Mapping (cross-DB UUID — source_to_load_mappings is in Client Data DB)
    mapping_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False
    )

    # Tag Identification
    tag_key: Mapped[str] = mapped_column(String(100), nullable=False)
    tag_value: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    tag_type: Mapped[str] = mapped_column(String(50), nullable=False, server_default="custom")

    # Reference (for system tags)
    reference_id: Mapped[Optional[UUID]] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    reference_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint('mapping_id', 'tag_key', 'tag_value', name='uq_mapping_tag'),
        Index('ix_mapping_tag_mapping', 'mapping_id'),
        Index('ix_mapping_tag_key', 'tag_key'),
        Index('ix_mapping_tag_type', 'tag_type'),
        Index('ix_mapping_tag_key_value', 'tag_key', 'tag_value'),
    )
    
    def __repr__(self) -> str:
        return f"<MappingTag(key='{self.tag_key}', value='{self.tag_value}')>"


# =============================================================================
# MAPPING ENVIRONMENT DEPLOYMENTS
# =============================================================================

class MappingEnvironmentDeployment(Base):
    """
    Mapping Environment Deployment
    
    Tracks which mapping versions are deployed to which environments.
    """
    __tablename__ = "mapping_environment_deployments"
    
    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    # References — mapping_id is cross-DB UUID (Client Data DB)
    mapping_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False
    )
    version_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("mapping_versions.id", ondelete="CASCADE"),
        nullable=False
    )
    environment_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("deployment_environments.id"),
        nullable=False
    )

    # Deployment Status
    deployment_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default="pending"
    )

    # Deployment Details
    deployed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    deployed_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    deployment_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Activation
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    activated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    deactivated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Rollback Tracking
    previous_version_id: Mapped[Optional[UUID]] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    rollback_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Audit
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )

    # Relationships (no cross-DB relationships)
    version: Mapped["MappingVersion"] = relationship(
        "MappingVersion", back_populates="deployments"
    )
    environment: Mapped["DeploymentEnvironment"] = relationship(
        "DeploymentEnvironment", back_populates="deployments"
    )
    
    # Constraints
    __table_args__ = (
        Index('ix_env_deploy_mapping', 'mapping_id'),
        Index('ix_env_deploy_version', 'version_id'),
        Index('ix_env_deploy_env', 'environment_id'),
        Index('ix_env_deploy_active', 'mapping_id', 'environment_id', 'is_active'),
    )
    
    def __repr__(self) -> str:
        return f"<MappingEnvironmentDeployment(mapping={self.mapping_id}, env={self.environment_id}, active={self.is_active})>"


# =============================================================================
# MAPPING CHANGELOGS
# =============================================================================

class MappingChangelog(Base):
    """
    Mapping Changelog
    
    Detailed change tracking between mapping versions.
    """
    __tablename__ = "mapping_changelogs"
    
    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    # References — mapping_id is cross-DB UUID (Client Data DB)
    mapping_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False
    )
    version_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("mapping_versions.id", ondelete="CASCADE"),
        nullable=True
    )

    # Change Identification
    change_type: Mapped[str] = mapped_column(String(50), nullable=False)
    change_category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    field_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Before/After
    previous_value: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    new_value: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    change_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Version Context
    from_version_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    to_version_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Impact Assessment
    is_breaking_change: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    impact_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Audit
    changed_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    change_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships (no cross-DB relationships)
    version: Mapped[Optional["MappingVersion"]] = relationship(
        "MappingVersion", back_populates="changelogs"
    )
    
    # Constraints
    __table_args__ = (
        Index('ix_changelog_mapping', 'mapping_id'),
        Index('ix_changelog_version', 'version_id'),
        Index('ix_changelog_type', 'change_type'),
        Index('ix_changelog_time', 'changed_at'),
    )
    
    def __repr__(self) -> str:
        return f"<MappingChangelog(mapping={self.mapping_id}, type='{self.change_type}')>"
