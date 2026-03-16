"""
Sign-off Models
Database models for multi-stage business approval workflows

UPDATED: Added in-app notification columns to Notification model
(is_read, read_at, read_by, priority, action_url, icon)
"""
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
import enum

from src.models.base import Base


class SignOffStage(enum.Enum):
    """Sign-off stage enumeration"""
    DATA_MAPPING = "DATA_MAPPING"                      # Stage 1: Data mapping complete
    LOAD_PREPARATION = "LOAD_PREPARATION"              # Stage 2: Load templates ready
    SAMPLE_LOAD = "SAMPLE_LOAD"                        # Stage 3: Sample data (5-10 rows)
    FULL_LOAD = "FULL_LOAD"                            # Stage 4: Full production load
    POST_LOAD_VALIDATION = "POST_LOAD_VALIDATION"      # Stage 5: Post-load checks
    PRODUCTION_RELEASE = "PRODUCTION_RELEASE"          # Stage 6: Final release


class SignOffRole(enum.Enum):
    """Sign-off role enumeration"""
    PROJECT_MANAGER = "PROJECT_MANAGER"
    FUNCTIONAL_CONSULTANT = "FUNCTIONAL_CONSULTANT"
    BUSINESS_OWNER = "BUSINESS_OWNER"
    DATA_STEWARD = "DATA_STEWARD"
    TECHNICAL_LEAD = "TECHNICAL_LEAD"
    COMPLIANCE_OFFICER = "COMPLIANCE_OFFICER"


class SignOffStatus(enum.Enum):
    """Sign-off status enumeration"""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class WorkflowSignOff(Base):
    """
    Workflow sign-off tracking table
    Manages multi-stage approval workflow for data conversion
    """
    __tablename__ = "workflow_sign_offs"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign Keys
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    wave_id = Column(UUID(as_uuid=True), ForeignKey("waves.id", ondelete="CASCADE"), nullable=True, index=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True)
    load_job_id = Column(UUID(as_uuid=True), ForeignKey("oracle_load_jobs.id", ondelete="SET NULL"), nullable=True)
    reconciliation_id = Column(UUID(as_uuid=True), ForeignKey("reconciliations.id", ondelete="SET NULL"), nullable=True)
    
    # Sign-off Details
    stage = Column(Enum(SignOffStage), nullable=False, index=True)
    role = Column(Enum(SignOffRole), nullable=False, index=True)
    status = Column(Enum(SignOffStatus), nullable=False, default=SignOffStatus.PENDING, index=True)
    
    # Approval/Rejection
    signed_by = Column(String(100), nullable=True)                    # User who signed off
    signed_by_email = Column(String(200), nullable=True)              # Email for notifications
    signed_at = Column(DateTime, nullable=True)
    
    # Comments
    comments = Column(Text, nullable=True)                             # Approval/rejection notes
    rejection_reason = Column(Text, nullable=True)                     # Required if rejected
    
    # Prerequisites & Gates
    prerequisites_met = Column(Boolean, default=False, nullable=False) # All prerequisites satisfied
    can_proceed = Column(Boolean, default=False, nullable=False)       # Gate open to next stage
    
    # Evidence & Attachments
    evidence = Column(JSONB, nullable=True)                            # Evidence/attachments metadata
    
    # Metrics (for data-driven sign-offs)
    metrics = Column(JSONB, nullable=True)                             # Key metrics for approval
    
    # Validity Period
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)                      # Sign-off expiration
    
    # Sequence & Dependencies
    sequence_number = Column(Integer, nullable=True)                   # Order in approval chain
    parent_sign_off_id = Column(UUID(as_uuid=True), ForeignKey("workflow_sign_offs.id"), nullable=True)
    
    # Audit Fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String(100), nullable=False, default="system")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    updated_by = Column(String(100), nullable=True)
    
    # Relationships
    project = relationship("Project", foreign_keys=[project_id])
    wave = relationship("Wave", foreign_keys=[wave_id])
    dataset = relationship("Dataset", foreign_keys=[dataset_id])
    load_job = relationship("OracleLoadJob", foreign_keys=[load_job_id])
    reconciliation = relationship("Reconciliation", foreign_keys=[reconciliation_id])
    parent_sign_off = relationship("WorkflowSignOff", remote_side=[id], foreign_keys=[parent_sign_off_id])
    
    def __repr__(self):
        return f"<WorkflowSignOff(id={self.id}, stage={self.stage}, role={self.role}, status={self.status})>"


class ReportSchedule(Base):
    """
    Report scheduling table
    Manages scheduled report generation
    """
    __tablename__ = "report_schedules"
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Report Details
    report_name = Column(String(200), nullable=False)
    report_type = Column(String(50), nullable=False)                   # LOAD_STATISTICS, QUALITY_METRICS, etc.
    description = Column(Text, nullable=True)
    
    # Schedule Configuration
    schedule_type = Column(String(20), nullable=False)                 # DAILY, WEEKLY, MONTHLY, ADHOC
    schedule_config = Column(JSONB, nullable=False)                    # Cron expression or schedule details
    
    # Report Parameters
    parameters = Column(JSONB, nullable=True)                          # Report filters/parameters
    
    # Recipients
    recipients = Column(JSONB, nullable=False)                         # Email recipients
    
    # Status
    enabled = Column(Boolean, default=True, nullable=False)
    last_run_at = Column(DateTime, nullable=True)
    next_run_at = Column(DateTime, nullable=True)
    last_run_status = Column(String(20), nullable=True)                # SUCCESS, FAILED
    last_run_error = Column(Text, nullable=True)
    
    # Audit Fields
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String(100), nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    updated_by = Column(String(100), nullable=True)
    
    def __repr__(self):
        return f"<ReportSchedule(id={self.id}, name={self.report_name}, type={self.report_type})>"



# NOTE: Notification model moved to src/models/notification.py
