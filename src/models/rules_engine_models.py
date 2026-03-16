"""
Rules Engine Models:
- RuleExecutionRun   — Parent: one run = one "Play All" or individual execution attempt
- RuleDependency
- ProjectRule
- RuleFieldSelection — User-confirmed field mappings per rule per source table
- RuleExecution      — Per-rule result within a run (has run_id FK)
- RuleExecutionDetail
- RuleTemplate
"""
from sqlalchemy import Column, String, Text, Integer, Boolean, TIMESTAMP, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSON, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from .base import Base


# ============================================================================
# RuleExecutionRun Model — parent record for each execution attempt
# ============================================================================
class RuleExecutionRun(Base):
    """
    Groups all RuleExecution records from one user-triggered execution.

    Stores the original request parameters so that a failed run can be
    retried without the user re-specifying everything. Also tracks
    group-level checkpoint progress for fault-tolerant resume.

    Statuses:
        RUNNING   — execution in progress
        COMPLETED — all groups finished successfully
        FAILED    — crashed mid-execution (retryable)
        PARTIAL   — some groups completed, then failed (retryable)
    """
    __tablename__ = "rule_execution_runs"
    __table_args__ = ({'extend_existing': True},)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Request parameters (stored so retry can re-use them)
    source_table_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    project_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    entity_type = Column(String(100), nullable=False, default='CUSTOMER')
    rule_codes = Column(JSONB, nullable=True)  # NULL = Play All
    executed_by = Column(String(255), nullable=True)

    # Overall status
    status = Column(
        String(50), nullable=False, default='RUNNING', index=True,
    )  # RUNNING, COMPLETED, FAILED, PARTIAL
    error_message = Column(Text, nullable=True)

    # Checkpoint progress
    total_groups = Column(Integer, default=0)
    groups_completed = Column(Integer, default=0)
    total_rules = Column(Integer, default=0)
    total_rows = Column(Integer, default=0)
    duration_ms = Column(Integer, nullable=True)

    # Celery task tracking
    celery_task_id = Column(String(255), nullable=True, index=True)
    retry_count = Column(Integer, default=0)
    retry_of_run_id = Column(UUID(as_uuid=True), nullable=True)

    # Timestamps
    started_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    completed_at = Column(TIMESTAMP(timezone=True), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    executions = relationship("RuleExecution", back_populates="run", cascade="all, delete-orphan")

    def __repr__(self):
        return (
            f"<RuleExecutionRun(id={self.id}, status={self.status}, "
            f"groups={self.groups_completed}/{self.total_groups})>"
        )

    def to_dict(self):
        return {
            "id": str(self.id),
            "source_table_id": str(self.source_table_id),
            "project_id": str(self.project_id),
            "entity_type": self.entity_type,
            "rule_codes": self.rule_codes,
            "executed_by": self.executed_by,
            "status": self.status,
            "error_message": self.error_message,
            "total_groups": self.total_groups,
            "groups_completed": self.groups_completed,
            "total_rules": self.total_rules,
            "total_rows": self.total_rows,
            "duration_ms": self.duration_ms,
            "celery_task_id": self.celery_task_id,
            "retry_count": self.retry_count,
            "retry_of_run_id": str(self.retry_of_run_id) if self.retry_of_run_id else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ============================================================================
# RuleDependency Model
# ============================================================================
class RuleDependency(Base):
    __tablename__ = "rule_dependencies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rules.id", ondelete="CASCADE"), nullable=False, index=True)
    depends_on_rule_id = Column(UUID(as_uuid=True), ForeignKey("rules.id", ondelete="CASCADE"), nullable=False, index=True)
    dependency_type = Column(String(50), nullable=False)  # PREREQUISITE, SEQUENCE, CONDITIONAL
    description = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    rule = relationship("Rule", foreign_keys=[rule_id], back_populates="dependencies")
    depends_on_rule = relationship("Rule", foreign_keys=[depends_on_rule_id], back_populates="dependent_on")

    __table_args__ = (
        CheckConstraint('rule_id != depends_on_rule_id', name='chk_no_self_dependency'),
        {'extend_existing': True}
    )

    def __repr__(self):
        return f"<RuleDependency(rule={self.rule_id}, depends_on={self.depends_on_rule_id})>"


# ============================================================================
# ProjectRule Model
# ============================================================================
class ProjectRule(Base):
    __tablename__ = "project_rules"
    __table_args__ = ({'extend_existing': True},)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rules.id", ondelete="CASCADE"), nullable=False, index=True)

    # Project-specific configuration
    is_enabled = Column(Boolean, default=True, index=True)
    override_priority = Column(Integer, nullable=True)
    override_config = Column(JSON, nullable=True)

    # Exceptions
    excluded_datasets = Column(JSON(UUID(as_uuid=True)), nullable=True)
    excluded_batches = Column(JSON(UUID(as_uuid=True)), nullable=True)

    # Approval
    approved_by = Column(String(255), nullable=True)
    approved_at = Column(TIMESTAMP(timezone=True), nullable=True)
    approval_notes = Column(Text, nullable=True)

    # Audit Fields
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    created_by = Column(String(255), nullable=True)
    updated_by = Column(String(255), nullable=True)

    # Relationships
    rule = relationship("Rule", back_populates="project_rules")

    def __repr__(self):
        return f"<ProjectRule(project={self.project_id}, rule={self.rule_id}, enabled={self.is_enabled})>"

    def to_dict(self):
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "rule_id": str(self.rule_id),
            "is_enabled": self.is_enabled,
            "override_priority": self.override_priority,
            "override_config": self.override_config,
            "excluded_datasets": [str(d) for d in self.excluded_datasets] if self.excluded_datasets else [],
            "excluded_batches": [str(b) for b in self.excluded_batches] if self.excluded_batches else [],
            "approved_by": self.approved_by,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "approval_notes": self.approval_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


# ============================================================================
# RuleFieldSelection Model — user-confirmed field mappings per rule
# ============================================================================
class RuleFieldSelection(Base):
    """
    User-driven field selections for rule execution.

    Instead of auto-resolving which source table columns a rule targets
    (via thesaurus/alias), the user must explicitly map rule fields to
    actual source columns and confirm the selection before TRANSFORMATION
    mode execution is allowed.

    QUALIFICATION mode still works without confirmation (uses auto-suggestions).
    """
    __tablename__ = "rule_field_selections"
    __table_args__ = (
        UniqueConstraint('project_id', 'rule_id', 'source_table_id',
                         name='uq_rule_field_selection_project_rule_table'),
        {'extend_existing': True},
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rules.id", ondelete="CASCADE"), nullable=False, index=True)
    source_table_id = Column(UUID(as_uuid=True), nullable=False, index=True)  # Client Data DB ref (no FK)

    # User-selected field mappings
    # e.g. {"source_field": "vendor_name", "target_field": "vendor_name_clean"}
    # or   {"apply_to_fields": ["address1", "address2", "city"]}
    field_mappings = Column(JSONB, nullable=False, server_default='{}')

    # Must be True before TRANSFORMATION mode is allowed
    is_confirmed = Column(Boolean, nullable=False, default=False)

    # Thesaurus auto-suggestions stored for reference
    auto_suggestions = Column(JSONB, server_default='{}')

    # Audit
    created_by = Column(String(255), nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    rule = relationship("Rule", foreign_keys=[rule_id])

    def __repr__(self):
        return (
            f"<RuleFieldSelection(project={self.project_id}, rule={self.rule_id}, "
            f"table={self.source_table_id}, confirmed={self.is_confirmed})>"
        )

    def to_dict(self):
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "rule_id": str(self.rule_id),
            "source_table_id": str(self.source_table_id),
            "field_mappings": self.field_mappings,
            "is_confirmed": self.is_confirmed,
            "auto_suggestions": self.auto_suggestions,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ============================================================================
# RuleExecution Model
# ============================================================================
class RuleExecution(Base):
    __tablename__ = "rule_executions"
    __table_args__ = ({'extend_existing': True},)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("rule_execution_runs.id", ondelete="CASCADE"), nullable=True, index=True)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("rules.id"), nullable=False, index=True)
    dataset_version_id = Column(UUID(as_uuid=True), ForeignKey("dataset_versions.id"), nullable=True, index=True)
    source_table_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    batch_id = Column(UUID(as_uuid=True), ForeignKey("batches.id"), nullable=True, index=True)

    # Group tracking (for checkpoint/resume)
    group_code = Column(String(100), nullable=True)

    # Execution Details
    execution_timestamp = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False, index=True)
    execution_duration_ms = Column(Integer, nullable=True)

    # Results
    records_processed = Column(Integer, default=0)
    records_passed = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    records_modified = Column(Integer, default=0)

    # Status
    execution_status = Column(String(50), nullable=True, index=True)  # RUNNING, COMPLETED, FAILED
    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)

    # Context
    executed_by = Column(String(255), nullable=True)
    execution_mode = Column(String(50), nullable=True)  # BATCH, REALTIME, VALIDATION

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    run = relationship("RuleExecutionRun", back_populates="executions")
    rule = relationship("Rule", back_populates="executions")
    details = relationship("RuleExecutionDetail", back_populates="execution", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<RuleExecution(rule={self.rule_id}, status={self.execution_status})>"

    def to_dict(self):
        return {
            "id": str(self.id),
            "run_id": str(self.run_id) if self.run_id else None,
            "rule_id": str(self.rule_id),
            "dataset_version_id": str(self.dataset_version_id) if self.dataset_version_id else None,
            "source_table_id": str(self.source_table_id) if self.source_table_id else None,
            "batch_id": str(self.batch_id) if self.batch_id else None,
            "group_code": self.group_code,
            "execution_timestamp": self.execution_timestamp.isoformat() if self.execution_timestamp else None,
            "execution_duration_ms": self.execution_duration_ms,
            "records_processed": self.records_processed,
            "records_passed": self.records_passed,
            "records_failed": self.records_failed,
            "records_modified": self.records_modified,
            "execution_status": self.execution_status,
            "error_message": self.error_message,
            "error_details": self.error_details,
            "executed_by": self.executed_by,
            "execution_mode": self.execution_mode,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


# ============================================================================
# RuleExecutionDetail Model
# ============================================================================
class RuleExecutionDetail(Base):
    __tablename__ = "rule_execution_details"
    __table_args__ = ({'extend_existing': True},)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    execution_id = Column(UUID(as_uuid=True), ForeignKey("rule_executions.id", ondelete="CASCADE"), nullable=False, index=True)

    # Record Details
    record_id = Column(String(255), nullable=True, index=True)
    field_name = Column(String(255), nullable=True)

    # Before/After
    value_before = Column(Text, nullable=True)
    value_after = Column(Text, nullable=True)

    # Result
    passed = Column(Boolean, nullable=True)
    validation_message = Column(Text, nullable=True)
    confidence_score = Column(Integer, nullable=True)

    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    execution = relationship("RuleExecution", back_populates="details")

    def __repr__(self):
        return f"<RuleExecutionDetail(execution={self.execution_id}, record={self.record_id})>"


# ============================================================================
# RuleTemplate Model
# ============================================================================
class RuleTemplate(Base):
    __tablename__ = "rule_templates"
    __table_args__ = ({'extend_existing': True},)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    template_code = Column(String(100), unique=True, nullable=False, index=True)
    template_name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=True, index=True)

    # Template Definition
    description = Column(Text, nullable=True)
    rule_type = Column(String(50), nullable=False)
    template_definition = Column(JSON, nullable=False)
    parameters_schema = Column(JSON, nullable=True)

    # Examples
    example_usage = Column(Text, nullable=True)
    example_parameters = Column(JSON, nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    def __repr__(self):
        return f"<RuleTemplate(code={self.template_code}, type={self.rule_type})>"

    def to_dict(self):
        return {
            "id": str(self.id),
            "template_code": self.template_code,
            "template_name": self.template_name,
            "category": self.category,
            "description": self.description,
            "rule_type": self.rule_type,
            "template_definition": self.template_definition,
            "parameters_schema": self.parameters_schema,
            "example_usage": self.example_usage,
            "example_parameters": self.example_parameters,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }



