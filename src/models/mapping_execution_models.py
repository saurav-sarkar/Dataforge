"""
SQLAlchemy Models for Phase 5: Mapping Execution Engine

Tables:
- MappingExecution: Track execution jobs for source-to-load transformations
- MappingExecutionRecord: Per-record tracking during execution
- MappingExecutionError: Detailed error logging for failed records
"""

import enum
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy import (
    Column, String, Integer, Text, Boolean, DateTime, 
    Numeric, ForeignKey, Enum as SQLAlchemyEnum, Index
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import func

from src.models.base import Base


# =============================================================================
# ENUMS
# =============================================================================

class MappingExecutionStatus(str, enum.Enum):
    """Status values for mapping execution jobs"""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RecordExecutionStatus(str, enum.Enum):
    """Status values for individual record execution"""
    PENDING = "pending"
    TRANSFORMING = "transforming"
    VALIDATING = "validating"
    TRANSFORMED = "transformed"
    SKIPPED = "skipped"
    FAILED = "failed"


class ErrorSeverity(str, enum.Enum):
    """Severity levels for execution errors"""
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ErrorCategory(str, enum.Enum):
    """Categories for execution errors"""
    TRANSFORM_ERROR = "transform_error"
    LOOKUP_ERROR = "lookup_error"
    VALIDATION_ERROR = "validation_error"
    DATA_TYPE_ERROR = "data_type_error"
    REQUIRED_FIELD_MISSING = "required_field_missing"
    REFERENCE_NOT_FOUND = "reference_not_found"
    CONSTRAINT_VIOLATION = "constraint_violation"
    SYSTEM_ERROR = "system_error"


class ExecutionMode(str, enum.Enum):
    """Execution mode for mapping jobs"""
    FULL = "full"
    INCREMENTAL = "incremental"
    RETRY_FAILED = "retry_failed"
    PREVIEW = "preview"


# =============================================================================
# MODEL: MappingExecution
# =============================================================================

class MappingExecution(Base):
    """
    Track execution jobs for source-to-load transformations.
    
    This is the main job tracking table for the mapping execution engine.
    Each record represents one execution of a source-to-load mapping.
    """
    __tablename__ = "mapping_executions"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), 
        primary_key=True,
        server_default=func.gen_random_uuid()
    )
    
    # Foreign Keys - Core References
    # mapping_id, source_table_id, load_table_id are cross-DB UUIDs
    # (those tables are now in Client Data DB)
    mapping_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=False,
        index=True
    )
    mapping_version_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("mapping_versions.id"),
        nullable=True
    )
    project_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    source_table_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=False
    )
    load_table_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=False
    )
    
    # Execution Identity
    execution_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    execution_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    batch_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    
    # Status Tracking
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default="pending",
        index=True
    )
    status_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Execution Scope
    execution_mode: Mapped[str] = mapped_column(String(50), server_default="full", nullable=False)
    source_filter: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    batch_size: Mapped[int] = mapped_column(Integer, server_default="1000", nullable=False)
    max_errors_before_abort: Mapped[Optional[int]] = mapped_column(Integer, server_default="100", nullable=True)
    
    # Progress Tracking
    total_source_records: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    records_processed: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    records_transformed: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    records_skipped: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    records_failed: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    progress_percent: Mapped[float] = mapped_column(Numeric(5, 2), server_default="0", nullable=False)
    current_batch: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    total_batches: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Timing
    queued_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Numeric(12, 3), nullable=True)
    estimated_completion: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Performance Metrics
    records_per_second: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    avg_transform_time_ms: Mapped[Optional[float]] = mapped_column(Numeric(10, 3), nullable=True)
    avg_lookup_time_ms: Mapped[Optional[float]] = mapped_column(Numeric(10, 3), nullable=True)
    
    # Configuration Snapshot (for reproducibility)
    field_mappings_snapshot: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    transform_rules_snapshot: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    reference_joins_snapshot: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    default_values_snapshot: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    
    # Error Summary
    error_summary: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_categories: Mapped[Optional[Dict[str, int]]] = mapped_column(JSONB, nullable=True)
    
    # Retry Configuration
    retry_count: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, server_default="3", nullable=False)
    parent_execution_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("mapping_executions.id"),
        nullable=True
    )
    
    # Output Reference
    output_load_table: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    output_row_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Audit
    initiated_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    initiated_by_email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    cancelled_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        server_default=func.current_timestamp(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
        nullable=False
    )

    # Relationships (cross-DB relationships removed — mapping, source_table, load_table
    # are in Client Data DB and must be loaded via separate queries)
    mapping_version = relationship("MappingVersion", lazy="selectin")
    project = relationship("Project", lazy="selectin")
    records = relationship("MappingExecutionRecord", back_populates="execution", cascade="all, delete-orphan", lazy="dynamic")
    errors = relationship("MappingExecutionError", back_populates="execution", cascade="all, delete-orphan", lazy="dynamic")
    parent_execution = relationship("MappingExecution", remote_side=[id], lazy="selectin")
    
    # Indexes defined in migration
    __table_args__ = (
        Index('idx_mapping_exec_mapping_status', 'mapping_id', 'status'),
        Index('idx_mapping_exec_project_status', 'project_id', 'status'),
        Index('idx_mapping_exec_created_at', 'created_at'),
        Index('idx_mapping_exec_started_at', 'started_at'),
        Index('idx_mapping_exec_completed_at', 'completed_at'),
    )

    def __repr__(self) -> str:
        return f"<MappingExecution(id={self.id}, status={self.status}, progress={self.progress_percent}%)>"
    
    @property
    def is_running(self) -> bool:
        return self.status in [MappingExecutionStatus.RUNNING.value, MappingExecutionStatus.QUEUED.value]
    
    @property
    def is_complete(self) -> bool:
        return self.status in [
            MappingExecutionStatus.COMPLETED.value,
            MappingExecutionStatus.COMPLETED_WITH_ERRORS.value,
            MappingExecutionStatus.FAILED.value,
            MappingExecutionStatus.CANCELLED.value
        ]
    
    @property
    def success_rate(self) -> Optional[float]:
        """Calculate success rate as percentage"""
        if self.records_processed == 0:
            return None
        return (self.records_transformed / self.records_processed) * 100


# =============================================================================
# MODEL: MappingExecutionRecord
# =============================================================================

class MappingExecutionRecord(Base):
    """
    Track individual record processing during mapping execution.
    
    Each record represents the transformation of a single source row.
    """
    __tablename__ = "mapping_execution_records"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid()
    )
    
    # Foreign Keys
    execution_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("mapping_executions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Source Record Reference
    source_table_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_record_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    source_row_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source_record_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    
    # Status
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default="pending",
        index=True
    )
    status_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Processing Details
    batch_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    processing_order: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Transformation Data
    source_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    transformed_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    lookup_results: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    applied_defaults: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    applied_transforms: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    
    # Output Reference
    load_table_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    load_record_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    
    # Validation
    validation_passed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    validation_warnings: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    validation_errors: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    
    # Timing
    transform_started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    transform_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    transform_duration_ms: Mapped[Optional[float]] = mapped_column(Numeric(10, 3), nullable=True)
    lookup_duration_ms: Mapped[Optional[float]] = mapped_column(Numeric(10, 3), nullable=True)
    validation_duration_ms: Mapped[Optional[float]] = mapped_column(Numeric(10, 3), nullable=True)
    
    # Error Reference
    error_count: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    has_errors: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    
    # Retry Tracking
    retry_count: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    last_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
        nullable=False
    )

    # Relationships
    execution = relationship("MappingExecution", back_populates="records", lazy="selectin")
    errors = relationship("MappingExecutionError", back_populates="record", cascade="all, delete-orphan", lazy="dynamic")
    
    # Indexes defined in migration
    __table_args__ = (
        Index('idx_exec_records_exec_status', 'execution_id', 'status'),
        Index('idx_exec_records_source_record', 'execution_id', 'source_record_id'),
        Index('idx_exec_records_batch', 'execution_id', 'batch_number'),
        Index('idx_exec_records_has_errors', 'execution_id', 'has_errors'),
        Index('idx_exec_records_load_record', 'load_record_id'),
    )

    def __repr__(self) -> str:
        return f"<MappingExecutionRecord(id={self.id}, status={self.status}, row={self.source_row_number})>"


# =============================================================================
# MODEL: MappingExecutionError
# =============================================================================

class MappingExecutionError(Base):
    """
    Detailed error logging for failed mapping execution records.
    
    Provides comprehensive error information for debugging and resolution.
    """
    __tablename__ = "mapping_execution_errors"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid()
    )
    
    # Foreign Keys
    execution_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("mapping_executions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    record_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("mapping_execution_records.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    
    # Error Classification
    error_category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    error_severity: Mapped[str] = mapped_column(String(20), server_default="error", nullable=False)
    
    # Error Details
    error_message: Mapped[str] = mapped_column(Text, nullable=False)
    error_detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_hint: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Context
    source_field: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    target_field: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expected_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    actual_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Location
    source_row_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    batch_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Transform Context
    transform_rule_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    transform_rule_config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    lookup_table: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    lookup_key: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    
    # Stack Trace
    stack_trace: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Resolution Tracking
    is_resolved: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    resolved_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolution_action: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Timestamps
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.current_timestamp(),
        nullable=False
    )

    # Relationships
    execution = relationship("MappingExecution", back_populates="errors", lazy="selectin")
    record = relationship("MappingExecutionRecord", back_populates="errors", lazy="selectin")
    
    # Indexes defined in migration
    __table_args__ = (
        Index('idx_exec_errors_exec_category', 'execution_id', 'error_category'),
        Index('idx_exec_errors_exec_severity', 'execution_id', 'error_severity'),
        Index('idx_exec_errors_unresolved', 'execution_id', 'is_resolved'),
        Index('idx_exec_errors_occurred_at', 'occurred_at'),
        Index('idx_exec_errors_source_field', 'source_field'),
        Index('idx_exec_errors_target_field', 'target_field'),
    )

    def __repr__(self) -> str:
        return f"<MappingExecutionError(id={self.id}, category={self.error_category}, severity={self.error_severity})>"
