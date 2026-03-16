"""
SQLAlchemy models for DataForge AI DASM module - Transform Models.

Transform-related tables: TransformSets, TransformOperations, Templates, ReadinessChecks.
"""

from datetime import datetime
from typing import List

from sqlalchemy import (
    Boolean, DateTime, Enum, ForeignKey, Index, Integer,
    String, Text, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin, AuditMixin
from .platform_models import (
    TransformOperationType, ScopeType, TransformStatus, ReadinessCheckStatus
)


class TransformSet(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Transform Set table - Ordered collection of transform operations.
    Represents a pipeline to transform one dataset version into another.
    Stored in Platform DB.
    """
    __tablename__ = "transform_sets"
    
    # Foreign keys
    dataset_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    parent_version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("dataset_versions.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    template_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("transform_templates.id", ondelete="SET NULL"),
        index=True
    )
    
    # Transform set identification
    set_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Execution metadata
    status: Mapped[TransformStatus] = mapped_column(
        Enum(TransformStatus), nullable=False, default=TransformStatus.DRAFT
    )
    
    # Job tracking
    job_id: Mapped[str | None] = mapped_column(String(100), index=True)  # Celery task ID
    execution_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    execution_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    execution_duration_ms: Mapped[int | None] = mapped_column(Integer)
    execution_error: Mapped[str | None] = mapped_column(Text)
    
    # Statistics
    operations_count: Mapped[int] = mapped_column(Integer, default=0)
    rows_processed: Mapped[int] = mapped_column(Integer, default=0)
    rows_affected: Mapped[int] = mapped_column(Integer, default=0)
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    dataset: Mapped["Dataset"] = relationship("Dataset")
    parent_version: Mapped["DatasetVersion"] = relationship(
        "DatasetVersion", foreign_keys=[parent_version_id]
    )
    result_version: Mapped["DatasetVersion | None"] = relationship(
        "DatasetVersion", back_populates="transform_set", foreign_keys="DatasetVersion.transform_set_id"
    )
    template: Mapped["TransformTemplate | None"] = relationship(
        "TransformTemplate",
        foreign_keys=[template_id]
    )
    operations: Mapped[List["TransformOperation"]] = relationship(
        "TransformOperation", back_populates="transform_set", cascade="all, delete-orphan",
        order_by="TransformOperation.step_order"
    )
    
    __table_args__ = (
        Index('idx_transform_sets_status', 'status'),
        Index('idx_transform_sets_job', 'job_id'),
    )
    
    def __repr__(self):
        return f"<TransformSet(name='{self.set_name}', status='{self.status}')>"


class TransformOperation(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Transform Operation table - Individual operations within a transform set.
    Each operation represents a specific data transformation step.
    Stored in Platform DB.
    """
    __tablename__ = "transform_operations"
    
    # Foreign keys
    transform_set_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("transform_sets.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Operation ordering
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Operation details
    operation_type: Mapped[TransformOperationType] = mapped_column(
        Enum(TransformOperationType), nullable=False
    )
    operation_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Scope definition
    scope_type: Mapped[ScopeType] = mapped_column(
        Enum(ScopeType), nullable=False, default=ScopeType.ALL_ROWS
    )
    scope_filter_expression: Mapped[str | None] = mapped_column(Text)
    scope_row_ids: Mapped[list | None] = mapped_column(JSON)  # For SPECIFIC_ROWS
    
    # Operation parameters (type-specific)
    parameters: Mapped[dict] = mapped_column(JSON, nullable=False)
    """
    Examples:
    - RENAME: {"source_column": "old_name", "target_column": "new_name"}
    - SPLIT: {"source_column": "full_name", "delimiter": " ", "new_columns": ["first_name", "last_name"]}
    - MERGE: {"source_columns": ["city", "state"], "target_column": "location", "separator": ", "}
    - DERIVE: {"target_column": "full_address", "expression": "CONCAT(street, ', ', city, ', ', state)"}
    - STANDARDIZE: {"column": "phone", "pattern": "(###) ###-####"}
    """
    
    # Execution tracking
    is_executed: Mapped[bool] = mapped_column(Boolean, default=False)
    execution_order: Mapped[int | None] = mapped_column(Integer)
    rows_affected: Mapped[int] = mapped_column(Integer, default=0)
    execution_error: Mapped[str | None] = mapped_column(Text)
    
    # Validation
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    validation_errors: Mapped[list | None] = mapped_column(JSON)
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    transform_set: Mapped["TransformSet"] = relationship(
        "TransformSet", back_populates="operations"
    )
    
    __table_args__ = (
        UniqueConstraint('transform_set_id', 'step_order', name='uq_step_order_per_set'),
        Index('idx_transform_operations_type', 'operation_type'),
    )
    
    def __repr__(self):
        return f"<TransformOperation(type='{self.operation_type}', order={self.step_order})>"


class TransformTemplate(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Transform Template table - Reusable transform patterns.
    Templates capture decisions and can be reapplied across batches.
    Stored in Platform DB.
    """
    __tablename__ = "transform_templates"
    
    # Foreign keys
    project_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    source_transform_set_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("transform_sets.id", ondelete="SET NULL")
    )
    decision_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("decisions.id", ondelete="SET NULL"),
        index=True
    )
    
    # Template identification
    template_code: Mapped[str] = mapped_column(String(100), nullable=False)
    template_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    
    # Template scope
    domain: Mapped[str | None] = mapped_column(String(100))  # e.g., "VENDORS", "ADDRESSES"
    entity_type: Mapped[str | None] = mapped_column(String(100))
    
    # Template content
    operations_definition: Mapped[list] = mapped_column(JSON, nullable=False)
    """
    Serialized operations with placeholders for source/target column names.
    Can be instantiated with different column mappings.
    """
    
    # Usage tracking
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    project: Mapped["Project"] = relationship("Project")
    source_transform_set: Mapped["TransformSet | None"] = relationship(
        "TransformSet",
        foreign_keys=[source_transform_set_id]
    )
    decision: Mapped["Decision | None"] = relationship("Decision")
    
    __table_args__ = (
        UniqueConstraint('project_id', 'template_code', name='uq_template_code_per_project'),
        Index('idx_transform_templates_domain', 'domain'),
    )
    
    def __repr__(self):
        return f"<TransformTemplate(code='{self.template_code}', name='{self.template_name}')>"


class ReadinessCheck(Base, UUIDMixin, TimestampMixin):
    """
    Readiness Check table - Quality gates for dataset versions.
    Each check validates a specific aspect of data quality.
    Stored in Platform DB.
    """
    __tablename__ = "readiness_checks"
    
    # Foreign keys
    version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("dataset_versions.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Check definition
    check_code: Mapped[str] = mapped_column(String(100), nullable=False)
    check_name: Mapped[str] = mapped_column(String(255), nullable=False)
    check_type: Mapped[str] = mapped_column(String(50), nullable=False)
    """
    Check types:
    - REQUIRED_TAGS_PRESENT
    - NO_MIXED_PURPOSE_COLUMNS
    - SPLIT_SUCCESS_RATE
    - NULL_PERCENTAGE_THRESHOLD
    - DUPLICATE_CHECK
    - REFERENTIAL_INTEGRITY
    - CUSTOM
    """
    
    # Check configuration
    check_parameters: Mapped[dict | None] = mapped_column(JSON)
    
    # Execution
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[ReadinessCheckStatus] = mapped_column(
        Enum(ReadinessCheckStatus), nullable=False, default=ReadinessCheckStatus.NOT_RUN
    )
    
    # Results
    result_message: Mapped[str | None] = mapped_column(Text)
    result_details: Mapped[dict | None] = mapped_column(JSON)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)
    warning_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Evidence
    evidence_summary: Mapped[dict | None] = mapped_column(JSON)
    
    # Relationships
    version: Mapped["DatasetVersion"] = relationship(
        "DatasetVersion", back_populates="readiness_checks"
    )
    
    __table_args__ = (
        UniqueConstraint('version_id', 'check_code', name='uq_check_code_per_version'),
        Index('idx_readiness_checks_status', 'status'),
    )
    
    def __repr__(self):
        return f"<ReadinessCheck(code='{self.check_code}', status='{self.status}')>"


