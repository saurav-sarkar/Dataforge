"""
Reconciliation Models
Database models for Oracle load reconciliation tracking
"""
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, JSON, Numeric, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
import enum

from src.models.base import Base


class ReconciliationStatus(enum.Enum):
    """Reconciliation status enumeration"""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ReconciliationType(enum.Enum):
    """Reconciliation type enumeration"""
    COUNT = "COUNT"              # Count-only reconciliation
    DETAIL = "DETAIL"            # Field-level comparison
    FULL = "FULL"                # Complete reconciliation


class DiscrepancyStatus(enum.Enum):
    """Discrepancy resolution status"""
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    ACCEPTED = "ACCEPTED"          # Known/acceptable discrepancy
    REJECTED = "REJECTED"          # Unacceptable - needs fix


class Reconciliation(Base):
    """
    Reconciliation tracking table
    Stores reconciliation runs for Oracle load jobs
    """
    __tablename__ = "reconciliations"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign Keys
    load_job_id = Column(UUID(as_uuid=True), ForeignKey("oracle_load_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    wave_id = Column(UUID(as_uuid=True), ForeignKey("waves.id", ondelete="SET NULL"), nullable=True, index=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Reconciliation Details
    reconciliation_name = Column(String(200), nullable=True)
    reconciliation_type = Column(Enum(ReconciliationType), nullable=False, default=ReconciliationType.FULL)
    status = Column(Enum(ReconciliationStatus), nullable=False, default=ReconciliationStatus.PENDING, index=True)
    
    # Counts
    source_record_count = Column(Integer, nullable=True)              # Records in source CSV
    oracle_record_count = Column(Integer, nullable=True)              # Records in Oracle
    matched_record_count = Column(Integer, nullable=True)             # Matching records
    discrepancy_count = Column(Integer, nullable=True)                # Discrepancies found
    
    # Percentages
    match_percentage = Column(Numeric(5, 2), nullable=True)           # % of matching records
    
    # Reconciliation Configuration
    config = Column(JSONB, nullable=True)                             # Reconciliation settings
    # Config structure:
    # {
    #   "compare_fields": ["field1", "field2"],
    #   "ignore_fields": ["created_at"],
    #   "tolerance": 0.01,
    #   "download_oracle_data": true
    # }
    
    # Results
    reconciliation_result = Column(JSONB, nullable=True)              # Detailed results
    # Result structure:
    # {
    #   "summary": {...},
    #   "count_comparison": {...},
    #   "field_comparisons": {...},
    #   "discrepancies": [...]
    # }
    
    # Execution Details
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Approval
    approved = Column(Boolean, default=False, nullable=False)
    approved_by = Column(String(100), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approval_comments = Column(Text, nullable=True)
    
    # Rejection
    rejected = Column(Boolean, default=False, nullable=False)
    rejected_by = Column(String(100), nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    
    # Error Tracking
    error_message = Column(Text, nullable=True)
    error_details = Column(JSONB, nullable=True)
    
    # Audit Fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String(100), nullable=False, default="system")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    updated_by = Column(String(100), nullable=True)
    
    # Relationships
    load_job = relationship("OracleLoadJob", back_populates="reconciliations")
    project = relationship("Project", foreign_keys=[project_id])
    wave = relationship("Wave", foreign_keys=[wave_id])
    dataset = relationship("Dataset", foreign_keys=[dataset_id])
    discrepancies = relationship("ReconciliationDiscrepancy", back_populates="reconciliation", cascade="all, delete-orphan")
    
    # Indexes defined in migration file:
    # - idx_reconciliations_load_job_id
    # - idx_reconciliations_status
    # - idx_reconciliations_created_at
    
    def __repr__(self):
        return f"<Reconciliation(id={self.id}, load_job_id={self.load_job_id}, status={self.status})>"


class ReconciliationDiscrepancy(Base):
    """
    Reconciliation discrepancies table
    Stores individual discrepancies found during reconciliation
    """
    __tablename__ = "reconciliation_discrepancies"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign Key
    reconciliation_id = Column(UUID(as_uuid=True), ForeignKey("reconciliations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Discrepancy Details
    source_row_number = Column(Integer, nullable=True)                # Row in CSV
    source_record_id = Column(String(200), nullable=True)             # Record ID in source
    oracle_object_id = Column(String(200), nullable=True)             # Object ID in Oracle
    
    # Discrepancy Type
    discrepancy_type = Column(String(50), nullable=False, index=True)
    # Types: COUNT_MISMATCH, MISSING_IN_ORACLE, MISSING_IN_SOURCE, FIELD_VALUE_MISMATCH, etc.
    
    # Field-Level Details
    field_name = Column(String(200), nullable=True)                   # Field with discrepancy
    source_value = Column(Text, nullable=True)                        # Value in source
    oracle_value = Column(Text, nullable=True)                        # Value in Oracle
    
    # Severity
    severity = Column(String(20), nullable=True, default="MEDIUM")    # LOW, MEDIUM, HIGH, CRITICAL
    
    # Resolution
    status = Column(Enum(DiscrepancyStatus), nullable=False, default=DiscrepancyStatus.OPEN, index=True)
    resolution_notes = Column(Text, nullable=True)
    resolved_by = Column(String(100), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Additional Context
    details = Column(JSONB, nullable=True)                            # Additional details
    
    # Audit Fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String(100), nullable=False, default="system")
    
    # Relationships
    reconciliation = relationship("Reconciliation", back_populates="discrepancies")
    
    # Indexes defined in migration file:
    # - idx_recon_discrepancies_reconciliation_id
    # - idx_recon_discrepancies_status
    # - idx_recon_discrepancies_type
    
    def __repr__(self):
        return f"<ReconciliationDiscrepancy(id={self.id}, type={self.discrepancy_type}, status={self.status})>"


# Update OracleLoadJob model to add reconciliation relationship
# This should be added to src/models/oracle_models.py:
"""
In OracleLoadJob class, add:

    # Relationships
    reconciliations = relationship("Reconciliation", back_populates="load_job", cascade="all, delete-orphan")
"""
