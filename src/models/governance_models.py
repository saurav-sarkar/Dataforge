"""
SQLAlchemy models for DataForge AI DASM module - Governance Models (COMPLETE MERGED VERSION).

This file contains ALL governance-related models:
- Enhanced Issue tracking (Issue, IssueComment, IssueHistory)
- Enhanced Decision management (Decision, DecisionComment, DecisionHistory)
- Task management (Task, TaskComment, TaskHistory, TaskDependency)
- Rulesets & Rules (Ruleset, RulesetRule)
- Audit Trail (AuditLog)

Total: 14 tables + 12 enums
Stored in Platform DB.

Changelog:
- Added PROJECT_DELETION to DecisionType enum (project cancellation workflow)
- Added assigned_to, assigned_at columns to Decision model (role-based assignment)
- Added Task management: Task, TaskComment, TaskHistory, TaskDependency models
- Added TaskStatus, TaskType, GovernanceItemType, DependencyType enums
"""

import enum
from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from sqlalchemy import (
    Boolean, Column, DateTime, Enum as SQLEnum, ForeignKey, 
    Index, Integer, String, Text, UniqueConstraint, Date
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column

from .base import Base, TimestampMixin, UUIDMixin, AuditMixin


# ============================================================================
# ENUMS - Issue & Decision Classification
# ============================================================================

class IssueSeverity(str, enum.Enum):
    """Issue severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueStatus(str, enum.Enum):
    """Issue lifecycle status"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    PENDING_REVIEW = "pending_review"
    RESOLVED = "resolved"
    CLOSED = "closed"
    DEFERRED = "deferred"
    REOPENED = "reopened"


class IssueType(str, enum.Enum):
    """Issue type classification"""
    DATA_QUALITY = "data_quality"
    VALIDATION = "validation"
    TRANSFORMATION = "transformation"
    BUSINESS_RULE = "business_rule"
    TECHNICAL = "technical"
    MAPPING = "mapping"
    RECONCILIATION = "reconciliation"
    PERFORMANCE = "performance"
    SECURITY = "security"
    OTHER = "other"


class IssueSource(str, enum.Enum):
    """Source of issue creation"""
    MANUAL = "manual"
    AUTO_VALIDATION = "auto_validation"
    AUTO_RULE = "auto_rule"
    AUTO_PROFILING = "auto_profiling"
    AUTO_RECONCILIATION = "auto_reconciliation"
    INTEGRATION = "integration"
    MONITORING = "monitoring"


class DecisionStatus(str, enum.Enum):
    """Decision lifecycle status"""
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    IMPLEMENTED = "implemented"
    SUPERSEDED = "superseded"


class DecisionType(str, enum.Enum):
    """Decision type classification"""
    DATA_MAPPING = "data_mapping"
    BUSINESS_RULE = "business_rule"
    VALIDATION_RULE = "validation_rule"
    TRANSFORMATION_LOGIC = "transformation_logic"
    DATA_QUALITY = "data_quality"
    ENRICHMENT = "enrichment"
    DEDUPLICATION = "deduplication"
    EXCEPTION_HANDLING = "exception_handling"
    TECHNICAL = "technical"
    PROJECT_DELETION = "project_deletion"      # Auto-created when project is cancelled
    OTHER = "other"


class DecisionImpact(str, enum.Enum):
    """Decision impact assessment"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CommentType(str, enum.Enum):
    """Comment type classification"""
    COMMENT = "comment"
    RESOLUTION = "resolution"
    STATUS_CHANGE = "status_change"
    ASSIGNMENT = "assignment"
    SYSTEM = "system"


class TaskStatus(str, enum.Enum):
    """Task lifecycle status"""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    BLOCKED = "blocked"
    IN_REVIEW = "in_review"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskType(str, enum.Enum):
    """Task type classification"""
    DATA_MAPPING = "data_mapping"
    DATA_VALIDATION = "data_validation"
    DATA_CLEANSING = "data_cleansing"
    CONFIGURATION = "configuration"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    REVIEW = "review"
    APPROVAL = "approval"
    DEPLOYMENT = "deployment"
    OTHER = "other"


class GovernanceItemType(str, enum.Enum):
    """Polymorphic item type for cross-linking"""
    ISSUE = "issue"
    DECISION = "decision"
    TASK = "task"


class DependencyType(str, enum.Enum):
    """Task dependency relationship type"""
    FINISH_TO_START = "finish_to_start"
    START_TO_START = "start_to_start"
    FINISH_TO_FINISH = "finish_to_finish"


class LinkType(str, enum.Enum):
    """Cross-link relationship type between governance items"""
    RELATED = "related"
    BLOCKS = "blocks"
    CAUSED_BY = "caused_by"
    IMPLEMENTS = "implements"
    DERIVED_FROM = "derived_from"
    DUPLICATE = "duplicate"
    TRANSFERRED = "transferred"


class LabelCategory(str, enum.Enum):
    """Governance label category"""
    PRIORITY = "priority"
    STATUS = "status"
    AREA = "area"
    WORKFLOW = "workflow"
    CUSTOM = "custom"


# ============================================================================
# ISSUE TRACKING - Enhanced with Comments and History
# ============================================================================

class Issue(Base):
    """
    Enhanced Issue table - JIRA-style issue tracking with auto-generation support.
    Tracks data quality issues, validation failures, and manual issues.
    Supports fine-grained tracking to row/column/cell level.
    """
    __tablename__ = "issues"
    __table_args__ = (
        UniqueConstraint("issue_number", "project_id", name="uq_issues_number_project"),
    )

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Human-readable issue number (AIR-0001, etc.) — unique per project
    issue_number = Column(String(50), nullable=False, index=True)
    
    # Foreign keys
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), 
                       nullable=False, index=True)
    wave_id = Column(UUID(as_uuid=True), ForeignKey("waves.id", ondelete="SET NULL"), 
                    nullable=True, index=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="SET NULL"), 
                       nullable=True, index=True)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rules.id", ondelete="SET NULL"),
                    nullable=True, index=True)
    batch_id = Column(UUID(as_uuid=True), nullable=True, index=True)

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id = Column(UUID(as_uuid=True), ForeignKey("operating_companies.id", ondelete="SET NULL"),
                                  nullable=True, index=True)
    erp_system_id = Column(UUID(as_uuid=True), ForeignKey("erp_systems.id", ondelete="SET NULL"),
                           nullable=True, index=True)
    erp_module_id = Column(UUID(as_uuid=True), ForeignKey("erp_modules.id", ondelete="SET NULL"),
                           nullable=True, index=True)
    entity_type_id = Column(UUID(as_uuid=True), ForeignKey("entity_types.id", ondelete="SET NULL"),
                            nullable=True, index=True)
    sub_entity_type_id = Column(UUID(as_uuid=True), ForeignKey("entity_types.id", ondelete="SET NULL"),
                                nullable=True, index=True)

    # Parent-child hierarchy for sub-issues
    parent_issue_id = Column(UUID(as_uuid=True), ForeignKey("issues.id", ondelete="SET NULL"),
                            nullable=True, index=True)
    
    # Issue identification
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    
    # Classification
    issue_type = Column(SQLEnum(IssueType, values_callable=lambda x: [e.value for e in x]), nullable=False, default=IssueType.DATA_QUALITY, index=True)
    category = Column(String(100), nullable=True)  # Custom category
    severity = Column(SQLEnum(IssueSeverity, values_callable=lambda x: [e.value for e in x]), nullable=False, default=IssueSeverity.MEDIUM, index=True)
    priority = Column(Integer, default=3, nullable=False)  # 1=highest, 5=lowest
    
    # Source tracking
    source = Column(SQLEnum(IssueSource, values_callable=lambda x: [e.value for e in x]), nullable=False, default=IssueSource.MANUAL, index=True)
    is_auto_generated = Column(Boolean, default=False, nullable=False, index=True)
    
    # Status and lifecycle
    status = Column(SQLEnum(IssueStatus, values_callable=lambda x: [e.value for e in x]), nullable=False, default=IssueStatus.OPEN, index=True)
    raised_by = Column(String(100), nullable=False, index=True)
    raised_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Assignment
    assigned_to = Column(String(100), nullable=True, index=True)
    assigned_at = Column(DateTime, nullable=True)
    
    # Resolution
    resolved_by = Column(String(100), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    
    # Fine-grained data tracking (JSONB for flexibility)
    affected_records = Column(Integer, nullable=True)
    affected_fields = Column(JSONB, nullable=True)  # List of column names
    affected_data = Column(JSONB, nullable=True)  # Detailed tracking: {table, rows[], columns[], cells[], query}
    
    # Validation context (for auto-generated issues)
    validation_context = Column(JSONB, nullable=True)  # Rule execution details
    
    # Evidence and attachments
    evidence = Column(JSONB, nullable=True)  # Screenshots, queries, examples
    attachments = Column(JSONB, nullable=True)  # File references
    
    # Flexible metadata
    tags = Column(JSONB, nullable=True)  # List of tags
    watchers = Column(JSONB, nullable=True)  # List of user emails watching this issue
    due_date = Column(DateTime, nullable=True)
    estimated_hours = Column(Integer, nullable=True)
    actual_hours = Column(Integer, nullable=True)
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(100), nullable=False)
    updated_by = Column(String(100), nullable=False)
    
    # Soft delete
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(String(100), nullable=True)
    
    # Relationships
    project = relationship("Project", back_populates="issues")
    wave = relationship("Wave", foreign_keys=[wave_id])
    dataset = relationship("Dataset", foreign_keys=[dataset_id])
    rule = relationship("Rule", foreign_keys=[rule_id])
    decisions = relationship("Decision", back_populates="issue", foreign_keys="[Decision.issue_id]")
    comments = relationship("IssueComment", back_populates="issue", cascade="all, delete-orphan")
    history = relationship("IssueHistory", back_populates="issue", cascade="all, delete-orphan")
    parent_issue = relationship("Issue", remote_side=[id], backref="sub_issues")

    __table_args__ = (
        Index('idx_issue_number', 'issue_number'),
        Index('idx_issue_project_status', 'project_id', 'status'),
        Index('idx_issue_dataset_type', 'dataset_id', 'issue_type'),
        Index('idx_issue_severity_status', 'severity', 'status'),
        Index('idx_issue_assigned', 'assigned_to', 'status'),
        Index('idx_issue_created', 'created_at'),
        Index('idx_issue_auto_generated', 'is_auto_generated'),
    )


class IssueComment(Base):
    """Comments on issues with threading support"""
    __tablename__ = "issue_comments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    issue_id = Column(UUID(as_uuid=True), ForeignKey("issues.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    
    # Comment threading
    parent_comment_id = Column(UUID(as_uuid=True), ForeignKey("issue_comments.id", ondelete="CASCADE"),
                               nullable=True, index=True)
    
    # Comment content
    comment_type = Column(SQLEnum(CommentType, values_callable=lambda x: [e.value for e in x]), nullable=False, default=CommentType.COMMENT)
    comment_text = Column(Text, nullable=False)
    
    # Mentions and notifications
    mentions = Column(JSONB, nullable=True)  # List of @mentioned users
    
    # Status tracking (for status_change comments)
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=True)
    
    # Attachments
    attachments = Column(JSONB, nullable=True)
    
    # Audit
    created_by = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_deleted = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    issue = relationship("Issue", back_populates="comments")
    parent_comment = relationship("IssueComment", remote_side=[id], backref="replies")
    
    __table_args__ = (
        Index('idx_comment_issue_created', 'issue_id', 'created_at'),
        Index('idx_comment_type', 'comment_type'),
    )


class IssueHistory(Base):
    """Complete audit trail for issues - tracks all field changes"""
    __tablename__ = "issue_history"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    issue_id = Column(UUID(as_uuid=True), ForeignKey("issues.id", ondelete="CASCADE"), 
                     nullable=False, index=True)
    
    # What changed
    field_name = Column(String(100), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    
    # For complex fields (JSONB)
    old_value_json = Column(JSONB, nullable=True)
    new_value_json = Column(JSONB, nullable=True)
    
    # Change metadata
    change_type = Column(String(50), nullable=False)  # created, updated, status_changed, assigned, etc.
    change_description = Column(Text, nullable=True)
    
    # Who and when
    changed_by = Column(String(100), nullable=False, index=True)
    changed_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Additional context
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    meta_data = Column(JSONB, default=dict)
    
    # Relationship
    issue = relationship("Issue", back_populates="history")
    
    __table_args__ = (
        Index('idx_history_issue_time', 'issue_id', 'changed_at'),
        Index('idx_history_field', 'field_name'),
        Index('idx_history_user', 'changed_by'),
    )


# ============================================================================
# DECISION MANAGEMENT - Enhanced with Comments and History
# ============================================================================

class Decision(Base):
    """
    Enhanced Decision table - Tracks data conversion decisions with approval workflow.
    Supports multi-level approvals (business, technical, client).
    """
    __tablename__ = "decisions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # Human-readable decision number (DEC-0001, DEC-0002, etc.)
    decision_number = Column(String(50), unique=True, nullable=False, index=True)
    
    # Foreign keys
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), 
                       nullable=False, index=True)
    wave_id = Column(UUID(as_uuid=True), ForeignKey("waves.id", ondelete="SET NULL"), 
                    nullable=True, index=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="SET NULL"), 
                       nullable=True, index=True)
    issue_id = Column(UUID(as_uuid=True), ForeignKey("issues.id", ondelete="SET NULL"),
                     nullable=True, index=True)

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id = Column(UUID(as_uuid=True), ForeignKey("operating_companies.id", ondelete="SET NULL"),
                                  nullable=True, index=True)
    erp_system_id = Column(UUID(as_uuid=True), ForeignKey("erp_systems.id", ondelete="SET NULL"),
                           nullable=True, index=True)
    erp_module_id = Column(UUID(as_uuid=True), ForeignKey("erp_modules.id", ondelete="SET NULL"),
                           nullable=True, index=True)
    entity_type_id = Column(UUID(as_uuid=True), ForeignKey("entity_types.id", ondelete="SET NULL"),
                            nullable=True, index=True)
    sub_entity_type_id = Column(UUID(as_uuid=True), ForeignKey("entity_types.id", ondelete="SET NULL"),
                                nullable=True, index=True)

    # Decision supersession (for decision chains)
    superseded_by_id = Column(UUID(as_uuid=True), ForeignKey("decisions.id", ondelete="SET NULL"),
                             nullable=True)
    supersedes_id = Column(UUID(as_uuid=True), ForeignKey("decisions.id", ondelete="SET NULL"),
                          nullable=True)
    
    # Decision identification
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    
    # Classification
    decision_type = Column(
        SQLEnum(DecisionType, values_callable=lambda x: [e.value for e in x]),
        nullable=False, index=True
    )
    impact = Column(
        SQLEnum(DecisionImpact, values_callable=lambda x: [e.value for e in x]),
        nullable=False, default=DecisionImpact.MEDIUM, index=True
    )
    
    # Decision content
    rationale = Column(Text, nullable=False)
    alternatives_considered = Column(JSONB, nullable=True)
    implementation_notes = Column(Text, nullable=True)
    
    # Status
    status = Column(
        SQLEnum(DecisionStatus, values_callable=lambda x: [e.value for e in x]),
        nullable=False, default=DecisionStatus.DRAFT, index=True
    )
    
    # Proposal
    proposed_by = Column(String(100), nullable=False, index=True)
    proposed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Assignment (role-based, e.g. super_user for PROJECT_DELETION decisions)
    assigned_to = Column(String(100), nullable=True, index=True)
    assigned_at = Column(DateTime, nullable=True)
    
    # Multi-level approval workflow
    requires_business_approval = Column(Boolean, default=False, nullable=False)
    requires_technical_approval = Column(Boolean, default=False, nullable=False)
    requires_client_approval = Column(Boolean, default=False, nullable=False)
    
    # Business approval
    approved_by = Column(String(100), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approval_notes = Column(Text, nullable=True)
    
    # Technical approval
    technical_approved_by = Column(String(100), nullable=True)
    technical_approved_at = Column(DateTime, nullable=True)
    technical_approval_notes = Column(Text, nullable=True)
    
    # Client approval
    client_approved_by = Column(String(100), nullable=True)
    client_approved_at = Column(DateTime, nullable=True)
    client_approval_notes = Column(Text, nullable=True)
    
    # Implementation
    implemented_by = Column(String(100), nullable=True)
    implemented_at = Column(DateTime, nullable=True)
    implementation_evidence = Column(JSONB, nullable=True)
    
    # Impact tracking
    affected_entities = Column(JSONB, nullable=True)
    affected_records_estimate = Column(Integer, nullable=True)
    
    # Evidence and attachments
    attachments = Column(JSONB, nullable=True)
    
    # Metadata
    tags = Column(JSONB, nullable=True)
    due_date = Column(DateTime, nullable=True)

    # Audit
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(100), nullable=False)
    updated_by = Column(String(100), nullable=False)

    # Soft delete
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(String(100), nullable=True)

    # Relationships
    project = relationship("Project", back_populates="decisions")
    issue = relationship("Issue", back_populates="decisions", foreign_keys=[issue_id])
    comments = relationship("DecisionComment", back_populates="decision", cascade="all, delete-orphan")
    history = relationship("DecisionHistory", back_populates="decision", cascade="all, delete-orphan")

    __table_args__ = (
        Index('idx_decision_number', 'decision_number'),
        Index('idx_decision_project_status', 'project_id', 'status'),
        Index('idx_decision_type_impact', 'decision_type', 'impact'),
        Index('idx_decision_proposed', 'proposed_by', 'proposed_at'),
    )


class DecisionComment(Base):
    """Comments on decisions"""
    __tablename__ = "decision_comments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    decision_id = Column(UUID(as_uuid=True), ForeignKey("decisions.id", ondelete="CASCADE"), 
                        nullable=False, index=True)
    
    parent_comment_id = Column(UUID(as_uuid=True), ForeignKey("decision_comments.id", ondelete="CASCADE"),
                               nullable=True, index=True)
    
    comment_type = Column(SQLEnum(CommentType, values_callable=lambda x: [e.value for e in x]), nullable=False, default=CommentType.COMMENT)
    comment_text = Column(Text, nullable=False)
    
    mentions = Column(JSONB, nullable=True)
    attachments = Column(JSONB, nullable=True)
    
    created_by = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_deleted = Column(Boolean, default=False, nullable=False)
    
    decision = relationship("Decision", back_populates="comments")
    parent_comment = relationship("DecisionComment", remote_side=[id], backref="replies")
    
    __table_args__ = (
        Index('idx_decision_comment_created', 'decision_id', 'created_at'),
    )


class DecisionHistory(Base):
    """Audit trail for decisions"""
    __tablename__ = "decision_history"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    decision_id = Column(UUID(as_uuid=True), ForeignKey("decisions.id", ondelete="CASCADE"), 
                        nullable=False, index=True)
    
    field_name = Column(String(100), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    old_value_json = Column(JSONB, nullable=True)
    new_value_json = Column(JSONB, nullable=True)
    
    change_type = Column(String(50), nullable=False)
    change_description = Column(Text, nullable=True)
    
    changed_by = Column(String(100), nullable=False, index=True)
    changed_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    meta_data = Column(JSONB, default=dict)
    
    decision = relationship("Decision", back_populates="history")
    
    __table_args__ = (
        Index('idx_decision_history_time', 'decision_id', 'changed_at'),
    )


# ============================================================================
# TASK MANAGEMENT - Sub-tasks, Dependencies, Comments, History
# ============================================================================

class Task(Base):
    """
    Task table - Work item tracking with sub-tasks and dependencies.
    Supports auto-generation from decisions and issues.
    """
    __tablename__ = "tasks"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Human-readable task number (TSK-0001, TSK-0002, etc.)
    task_number = Column(String(50), unique=True, nullable=False, index=True)

    # Foreign keys
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"),
                       nullable=False, index=True)
    wave_id = Column(UUID(as_uuid=True), ForeignKey("waves.id", ondelete="SET NULL"),
                    nullable=True, index=True)

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id = Column(UUID(as_uuid=True), ForeignKey("operating_companies.id", ondelete="SET NULL"),
                                  nullable=True, index=True)
    erp_system_id = Column(UUID(as_uuid=True), ForeignKey("erp_systems.id", ondelete="SET NULL"),
                           nullable=True, index=True)
    erp_module_id = Column(UUID(as_uuid=True), ForeignKey("erp_modules.id", ondelete="SET NULL"),
                           nullable=True, index=True)
    entity_type_id = Column(UUID(as_uuid=True), ForeignKey("entity_types.id", ondelete="SET NULL"),
                            nullable=True, index=True)
    sub_entity_type_id = Column(UUID(as_uuid=True), ForeignKey("entity_types.id", ondelete="SET NULL"),
                                nullable=True, index=True)

    # Parent-child hierarchy for sub-tasks
    parent_task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="SET NULL"),
                           nullable=True, index=True)

    # Task identification
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)

    # Classification
    task_type = Column(
        SQLEnum(TaskType, values_callable=lambda x: [e.value for e in x]),
        nullable=False, index=True
    )
    status = Column(
        SQLEnum(TaskStatus, values_callable=lambda x: [e.value for e in x]),
        nullable=False, default=TaskStatus.TODO, index=True
    )
    priority = Column(Integer, default=3, nullable=False)  # 1=highest, 5=lowest

    # Source tracking (what spawned this task)
    source_type = Column(
        SQLEnum(GovernanceItemType, values_callable=lambda x: [e.value for e in x]),
        nullable=True
    )
    source_id = Column(UUID(as_uuid=True), nullable=True)

    # Assignment
    assigned_to = Column(String(100), nullable=True, index=True)
    assigned_at = Column(DateTime, nullable=True)

    # Scheduling and effort
    due_date = Column(DateTime, nullable=True)
    estimated_hours = Column(Integer, nullable=True)
    actual_hours = Column(Integer, nullable=True)
    completion_pct = Column(Integer, default=0, nullable=False)  # 0-100

    # Flexible metadata
    tags = Column(JSONB, nullable=True)
    watchers = Column(JSONB, nullable=True)
    attachments = Column(JSONB, nullable=True)

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(100), nullable=False)
    updated_by = Column(String(100), nullable=False)

    # Soft delete
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(String(100), nullable=True)

    # Relationships
    project = relationship("Project", backref="tasks")
    comments = relationship("TaskComment", back_populates="task", cascade="all, delete-orphan")
    history = relationship("TaskHistory", back_populates="task", cascade="all, delete-orphan")
    parent_task = relationship("Task", remote_side=[id], backref="sub_tasks")
    dependencies = relationship(
        "TaskDependency",
        foreign_keys="TaskDependency.task_id",
        back_populates="task",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index('idx_task_project_status', 'project_id', 'status'),
        Index('idx_task_assigned_status', 'assigned_to', 'status'),
        Index('idx_task_source', 'source_type', 'source_id'),
    )


class TaskComment(Base):
    """Comments on tasks with threading support"""
    __tablename__ = "task_comments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"),
                    nullable=False, index=True)

    # Comment threading
    parent_comment_id = Column(UUID(as_uuid=True), ForeignKey("task_comments.id", ondelete="CASCADE"),
                               nullable=True, index=True)

    # Comment content
    comment_type = Column(SQLEnum(CommentType, values_callable=lambda x: [e.value for e in x]), nullable=False, default=CommentType.COMMENT)
    comment_text = Column(Text, nullable=False)

    # Mentions
    mentions = Column(JSONB, nullable=True)

    # Status tracking
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=True)

    # Attachments
    attachments = Column(JSONB, nullable=True)

    # Audit
    created_by = Column(String(100), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_deleted = Column(Boolean, default=False, nullable=False)

    # Relationships
    task = relationship("Task", back_populates="comments")
    parent_comment = relationship("TaskComment", remote_side=[id], backref="replies")

    __table_args__ = (
        Index('idx_task_comment_task_created', 'task_id', 'created_at'),
    )


class TaskHistory(Base):
    """Audit trail for tasks - tracks all field changes"""
    __tablename__ = "task_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"),
                    nullable=False, index=True)

    # What changed
    field_name = Column(String(100), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)

    # For complex fields (JSONB)
    old_value_json = Column(JSONB, nullable=True)
    new_value_json = Column(JSONB, nullable=True)

    # Change metadata
    change_type = Column(String(50), nullable=False)
    change_description = Column(Text, nullable=True)

    # Who and when
    changed_by = Column(String(100), nullable=False, index=True)
    changed_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Additional context
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    meta_data = Column(JSONB, default=dict)

    # Relationship
    task = relationship("Task", back_populates="history")

    __table_args__ = (
        Index('idx_task_history_task_time', 'task_id', 'changed_at'),
        Index('idx_task_history_field', 'field_name'),
        Index('idx_task_history_user', 'changed_by'),
    )


class TaskDependency(Base):
    """Task dependency/blocking relationships"""
    __tablename__ = "task_dependencies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"),
                    nullable=False, index=True)
    depends_on_task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"),
                               nullable=False, index=True)

    dependency_type = Column(
        SQLEnum(DependencyType, values_callable=lambda x: [e.value for e in x]),
        nullable=False, default=DependencyType.FINISH_TO_START
    )

    notes = Column(Text, nullable=True)
    created_by = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    task = relationship("Task", foreign_keys=[task_id], back_populates="dependencies")
    depends_on_task = relationship("Task", foreign_keys=[depends_on_task_id])

    __table_args__ = (
        UniqueConstraint('task_id', 'depends_on_task_id', name='uq_task_dependency'),
    )


# ============================================================================
# GOVERNANCE CROSS-LINKING - Polymorphic links between Issues/Decisions/Tasks
# ============================================================================

class GovernanceItemLink(Base):
    """
    Cross-link between governance items (Issues, Decisions, Tasks).
    Uses polymorphic source/target with GovernanceItemType enum.
    """
    __tablename__ = "governance_item_links"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    source_type = Column(
        SQLEnum(GovernanceItemType, values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )
    source_id = Column(UUID(as_uuid=True), nullable=False)

    target_type = Column(
        SQLEnum(GovernanceItemType, values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )
    target_id = Column(UUID(as_uuid=True), nullable=False)

    link_type = Column(
        SQLEnum(LinkType, values_callable=lambda x: [e.value for e in x]),
        nullable=False, default=LinkType.RELATED
    )

    notes = Column(Text, nullable=True)
    created_by = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint('source_type', 'source_id', 'target_type', 'target_id', 'link_type',
                         name='uq_governance_item_link'),
        Index('idx_gov_link_source', 'source_type', 'source_id'),
        Index('idx_gov_link_target', 'target_type', 'target_id'),
        Index('idx_gov_link_type', 'link_type'),
    )


# ============================================================================
# GOVERNANCE LABELS - Project-scoped, colored, categorized labels
# ============================================================================

class GovernanceLabel(Base):
    """
    Structured governance label with color and category.
    Project-scoped for organizational flexibility.
    """
    __tablename__ = "governance_labels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"),
                       nullable=False, index=True)

    name = Column(String(100), nullable=False)
    color_hex = Column(String(7), nullable=False, default="#6B7280")  # Tailwind gray-500
    category = Column(
        SQLEnum(LabelCategory, values_callable=lambda x: [e.value for e in x]),
        nullable=False, default=LabelCategory.CUSTOM
    )
    icon = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)

    is_active = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)

    created_by = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint('project_id', 'name', name='uq_governance_label_name'),
        Index('idx_gov_label_project', 'project_id'),
        Index('idx_gov_label_category', 'category'),
    )


class GovernanceItemLabel(Base):
    """
    Junction table: assigns labels to governance items (issues, decisions, tasks).
    Polymorphic via item_type + item_id.
    """
    __tablename__ = "governance_item_labels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    item_type = Column(
        SQLEnum(GovernanceItemType, values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )
    item_id = Column(UUID(as_uuid=True), nullable=False)

    label_id = Column(UUID(as_uuid=True), ForeignKey("governance_labels.id", ondelete="CASCADE"),
                     nullable=False, index=True)

    assigned_by = Column(String(100), nullable=False)
    assigned_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint('item_type', 'item_id', 'label_id', name='uq_governance_item_label'),
        Index('idx_gov_item_label_item', 'item_type', 'item_id'),
        Index('idx_gov_item_label_label', 'label_id'),
    )


# ============================================================================
# SLA CONFIGURATION - Service Level Agreements for Governance Items
# ============================================================================

class SLAConfiguration(Base):
    """
    SLA configuration for governance items.
    Defines response and resolution time targets per item_type, severity, and priority.
    """
    __tablename__ = "sla_configurations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"),
                       nullable=False, index=True)

    item_type = Column(
        SQLEnum(GovernanceItemType, values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )

    # Matching criteria (nullable = applies to all)
    severity = Column(String(50), nullable=True)  # e.g. "critical", "high"
    priority = Column(Integer, nullable=True)  # 1-5

    # SLA targets
    response_time_hours = Column(Integer, nullable=False, default=24)
    resolution_time_hours = Column(Integer, nullable=False, default=72)

    is_active = Column(Boolean, default=True, nullable=False)

    created_by = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index('idx_sla_project_type', 'project_id', 'item_type'),
    )


# ============================================================================
# GOVERNANCE SAVED FILTERS - User-saved filter presets
# ============================================================================

class GovernanceSavedFilter(Base):
    """
    Saved filter presets for governance item lists.
    Users can save and recall named filter configurations.
    """
    __tablename__ = "governance_saved_filters"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"),
                       nullable=False, index=True)

    user_id = Column(String(100), nullable=False)
    filter_name = Column(String(200), nullable=False)

    item_type = Column(
        SQLEnum(GovernanceItemType, values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )

    filter_config = Column(JSONB, nullable=False, default=dict)
    is_default = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint('project_id', 'user_id', 'filter_name', 'item_type',
                         name='uq_governance_saved_filter'),
        Index('idx_gov_saved_filter_user', 'project_id', 'user_id', 'item_type'),
    )


# ============================================================================
# RULESETS & RULES - Validation and Transformation Rules
# ============================================================================

class Ruleset(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Ruleset table - Collection of validation/transformation rules.
    Rulesets can be versioned and locked per project for immutability.
    Stored in Platform DB.
    """
    __tablename__ = "rulesets"
    
    # Foreign keys
    project_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Ruleset identification
    ruleset_code: Mapped[str] = mapped_column(String(100), nullable=False)
    ruleset_name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    
    # Ruleset details
    description: Mapped[str | None] = mapped_column(Text)
    rule_type: Mapped[str] = mapped_column(String(50), nullable=False)
    """
    Rule types:
    - VALIDATION
    - TRANSFORMATION
    - ENRICHMENT
    - QUALITY_CHECK
    """
    
    # Scope
    applies_to_domain: Mapped[str | None] = mapped_column(String(100))
    
    # Lifecycle
    is_locked: Mapped[bool] = mapped_column(Boolean, default=False)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Metadata
    meta_data: Mapped[dict | None] = mapped_column("meta_data", JSONB)
    
    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="rulesets")
    rules: Mapped[List["RulesetRule"]] = relationship(
        "RulesetRule", back_populates="ruleset", cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        UniqueConstraint('project_id', 'ruleset_code', 'version', name='uq_ruleset_version'),
        Index('idx_rulesets_locked', 'is_locked'),
        Index('idx_rulesets_type', 'rule_type'),
    )
    
    def __repr__(self):
        return f"<Ruleset(code='{self.ruleset_code}', v={self.version}, locked={self.is_locked})>"


class RulesetRule(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Rule table - Individual rule within a ruleset.
    Stores deterministic logic for validation, transformation, or enrichment.
    Stored in Platform DB.
    """
    __tablename__ = "ruleset_rules"
    
    # Foreign keys
    ruleset_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("rulesets.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Rule identification
    rule_code: Mapped[str] = mapped_column(String(100), nullable=False)
    rule_name: Mapped[str] = mapped_column(String(255), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=100)
    
    # Rule details
    description: Mapped[str | None] = mapped_column(Text)
    rule_expression: Mapped[str] = mapped_column(Text, nullable=False)
    """
    Rule logic in format:
    - SQL WHERE clause
    - Python expression
    - Regex pattern
    - Custom DSL
    """
    
    # Target
    applies_to_column: Mapped[str | None] = mapped_column(String(255))
    applies_to_columns: Mapped[list | None] = mapped_column(JSONB)
    
    # Failure handling
    on_failure: Mapped[str] = mapped_column(String(50), default="LOG")
    """
    Options:
    - LOG (log and continue)
    - REJECT (reject record)
    - FIX (attempt auto-fix)
    """
    
    # Execution control
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    execution_order: Mapped[int] = mapped_column(Integer, default=100)
    
    # Metadata
    meta_data: Mapped[dict | None] = mapped_column("meta_data", JSONB)
    
    # Relationships
    ruleset: Mapped["Ruleset"] = relationship("Ruleset", back_populates="rules")
    
    __table_args__ = (
        UniqueConstraint('ruleset_id', 'rule_code', name='uq_rule_code_per_ruleset'),
        Index('idx_rules_priority', 'priority'),
        Index('idx_rules_active', 'is_active'),
    )
    
    def __repr__(self):
        return f"<Rule(code='{self.rule_code}', priority={self.priority})>"

# ============================================================================
# AUDIT LOG - Comprehensive System Audit Trail
# ============================================================================

class AuditLog(Base, UUIDMixin, TimestampMixin):
    """
    Audit Log table - Comprehensive audit trail of all actions.
    Captures user actions, system events, and data changes.
    Stored in Platform DB.
    """
    __tablename__ = "audit_logs"
    
    # Event details
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    """
    Examples:
    - USER_LOGIN
    - PROJECT_CREATED
    - FILE_UPLOADED
    - TRANSFORM_EXECUTED
    - VERSION_PUBLISHED
    - DECISION_APPROVED
    """
    
    entity_type: Mapped[str | None] = mapped_column(String(100))
    entity_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), index=True)
    
    # Actor
    user_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), index=True)
    user_name: Mapped[str | None] = mapped_column(String(255))
    
    # Event details
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Before/after state
    before_state: Mapped[dict | None] = mapped_column(JSONB)
    after_state: Mapped[dict | None] = mapped_column(JSONB)
    changes: Mapped[dict | None] = mapped_column(JSONB)
    
    # Context
    ip_address: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(500))
    session_id: Mapped[str | None] = mapped_column(String(255))
    
    # Metadata
    meta_data: Mapped[dict | None] = mapped_column("meta_data", JSONB)
    
    __table_args__ = (
        Index('idx_audit_logs_type', 'event_type'),
        Index('idx_audit_logs_entity', 'entity_type', 'entity_id'),
        Index('idx_audit_logs_user', 'user_id'),
        Index('idx_audit_logs_created', 'created_at'),
    )
    
    def __repr__(self):
        return f"<AuditLog(type='{self.event_type}', action='{self.action}')>"
