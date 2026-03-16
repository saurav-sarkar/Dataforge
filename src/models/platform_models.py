"""
SQLAlchemy models for DataForge AI DASM module - Platform Database.

Platform DB stores: Projects, Waves, Datasets metadata, Rulesets, Issues, Decisions.
These tables contain governance, configuration, and audit information.
"""

from datetime import date, datetime
from typing import List, TYPE_CHECKING

from sqlalchemy import (
    Boolean, Date, DateTime, Enum, ForeignKey, Index, Integer,
    JSON, String, Text, UniqueConstraint, text
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship


from .base import Base, TimestampMixin, UUIDMixin, AuditMixin

import enum

# Type checking imports for relationships
if TYPE_CHECKING:
    from src.models.wave_opco_assignment import WaveOpCoAssignment
    from src.models.wave_entity_assignment import WaveEntityAssignment
    from src.models.organization_models import EntityType


# ==================== ENUMS ====================

class ProjectStatus(str, enum.Enum):
    """Project status enum."""
    DRAFT = "draft"
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class WaveStatus(str, enum.Enum):
    """Wave status enum."""
    DRAFT = "draft"
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class BatchStatus(str, enum.Enum):
    """Batch processing status - matches database enum (lowercase)."""
    DRAFT = "draft"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class FileStatus(str, enum.Enum):
    """File processing status - lowercase for database compatibility."""
    INGESTED = "ingested"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class FileType(str, enum.Enum):
    """Supported file types - lowercase for database compatibility."""
    CSV = "csv"
    XLSX = "xlsx"


class VersionStatus(str, enum.Enum):
    """Dataset version status - lowercase for database compatibility."""
    DRAFT = "draft"
    READY = "ready"
    LOCKED = "locked"
    ARCHIVED = "archived"


class DataType(str, enum.Enum):
    """Column data types - lowercase for database compatibility."""
    STRING = "string"
    INTEGER = "integer"
    DECIMAL = "decimal"
    DATE = "date"
    BOOLEAN = "boolean"


class TransformOperationType(str, enum.Enum):
    """Transform operation types - lowercase for database compatibility."""
    RENAME = "rename"
    SPLIT = "split"
    MERGE = "merge"
    DERIVE = "derive"
    CALCULATE = "calculate"
    DROP = "drop"
    REORDER = "reorder"
    STANDARDIZE = "standardize"


class ScopeType(str, enum.Enum):
    """Operation scope types - lowercase for database compatibility."""
    ALL_ROWS = "all_rows"
    FILTERED_ROWS = "filtered_rows"
    SPECIFIC_ROWS = "specific_rows"


class TransformStatus(str, enum.Enum):
    """Transform set status - lowercase for database compatibility."""
    DRAFT = "draft"
    VALIDATED = "validated"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


class ReadinessCheckStatus(str, enum.Enum):
    """Readiness check result status - lowercase for database compatibility."""
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    NOT_RUN = "not_run"


class IssueStatus(str, enum.Enum):
    """Issue status - lowercase for database compatibility."""
    OPEN = "open"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"
    DEFERRED = "deferred"
    CLOSED = "closed"


class IssueSeverity(str, enum.Enum):
    """Issue severity - lowercase for database compatibility."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DecisionStatus(str, enum.Enum):
    """Decision status - lowercase for database compatibility."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


# ==================== CORE PROJECT MODELS ====================

class Project(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Project table - Top-level entity for data conversion programs.
    Stored in Platform DB.
    """
    __tablename__ = "projects"
    
    # Project identification
    project_code: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)
    client_name: Mapped[str | None] = mapped_column(String(255))
    
    # Project details
    description: Mapped[str | None] = mapped_column(Text)
    target_system: Mapped[str | None] = mapped_column(String(100))
    go_live_date: Mapped[date | None] = mapped_column(Date)
    
    # Status
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(
            ProjectStatus,
            values_callable=lambda x: [e.value for e in x],
            name="projectstatus"
        ),
        nullable=False,
        default=ProjectStatus.DRAFT
    )
    completion_notes: Mapped[str | None] = mapped_column(Text)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    # NOTE: source_tables and source_to_load_mappings relationships removed —
    # those models are now in Client Data DB (table_registry_clientdata_models.py)

    waves: Mapped[List["Wave"]] = relationship(
        "Wave", back_populates="project", cascade="all, delete-orphan"
    )
    batches: Mapped[List["Batch"]] = relationship(
        "Batch", back_populates="project", cascade="all, delete-orphan"
    )
    datasets: Mapped[List["Dataset"]] = relationship(
        "Dataset", back_populates="project", cascade="all, delete-orphan"
    )
    issues: Mapped[List["Issue"]] = relationship(
        "Issue", back_populates="project"
    )
    decisions: Mapped[List["Decision"]] = relationship(
        "Decision", back_populates="project"
    )
    rulesets: Mapped[List["Ruleset"]] = relationship(
        "Ruleset", back_populates="project"
    )
    # FileCatalog relationship
    files: Mapped[List["FileCatalog"]] = relationship(
        "FileCatalog", back_populates="project"
    )
    # Deployment Environments relationship (for mapping governance)
    deployment_environments: Mapped[List["DeploymentEnvironment"]] = relationship(
        "DeploymentEnvironment", back_populates="project"
    )
    # Multi-target-system junction
    project_erp_systems: Mapped[List["ProjectERPSystem"]] = relationship(
        "ProjectERPSystem", back_populates="project", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index('idx_projects_status', 'status'),
        Index('idx_projects_client', 'client_name'),
    )

    def __repr__(self):
        return f"<Project(code='{self.project_code}', name='{self.project_name}')>"


class ProjectERPSystem(Base):
    """
    Junction table: links a Project to one or more ERP systems (multi-select).
    Stored in Platform DB.
    """
    __tablename__ = "project_erp_systems"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, server_default=text('gen_random_uuid()')
    )
    project_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    erp_system_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("erp_systems.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, server_default="false", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text('now()'), nullable=False
    )
    created_by: Mapped[str | None] = mapped_column(String(100))

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="project_erp_systems")
    erp_system: Mapped["ERPSystem"] = relationship("ERPSystem")

    __table_args__ = (
        UniqueConstraint('project_id', 'erp_system_id', name='uq_project_erp_system'),
    )

    def __repr__(self):
        return f"<ProjectERPSystem(project_id='{self.project_id}', erp_system_id='{self.erp_system_id}')>"


class Wave(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Wave table - Conversion waves within a project.
    Stored in Platform DB.
    
    ENHANCED: Now supports OpCo and Entity Type assignments via junction tables.
    """
    __tablename__ = "waves"
    
    # Foreign keys
    project_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Wave identification
    wave_code: Mapped[str] = mapped_column(String(50), nullable=False)
    wave_name: Mapped[str] = mapped_column(String(255), nullable=False)
    wave_number: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Wave details
    description: Mapped[str | None] = mapped_column(Text)
    planned_start_date: Mapped[date | None] = mapped_column(Date)
    planned_end_date: Mapped[date | None] = mapped_column(Date)
    actual_start_date: Mapped[date | None] = mapped_column(Date)
    actual_end_date: Mapped[date | None] = mapped_column(Date)
    
    # Status
    status: Mapped[WaveStatus] = mapped_column(
        Enum(
            WaveStatus,
            values_callable=lambda x: [e.value for e in x],
            name="wavestatus"
        ),
        nullable=False,
        default=WaveStatus.DRAFT
    )
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="waves")
    batches: Mapped[List["Batch"]] = relationship(
        "Batch", back_populates="wave"
    )
    # FileCatalog relationship
    files: Mapped[List["FileCatalog"]] = relationship(
        "FileCatalog", back_populates="wave"
    )
    
    # =========================================================================
    # Wave Assignment Relationships (Entity Hierarchy Refactoring)
    # =========================================================================
    opco_assignments: Mapped[List["WaveOpCoAssignment"]] = relationship(
        "WaveOpCoAssignment", back_populates="wave", cascade="all, delete-orphan"
    )
    entity_assignments: Mapped[List["WaveEntityAssignment"]] = relationship(
        "WaveEntityAssignment", back_populates="wave", cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        UniqueConstraint('project_id', 'wave_code', name='uq_wave_code_per_project'),
        Index('idx_waves_status', 'status'),
    )
    
    def __repr__(self):
        return f"<Wave(code='{self.wave_code}', name='{self.wave_name}')>"


class Batch(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Batch table - Collection of files uploaded together.
    Stored in Platform DB.
    
    ENHANCED: Now supports Operating Company and Entity Type assignment.
    """
    __tablename__ = "batches"
    
    # Foreign keys
    project_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    wave_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("waves.id", ondelete="SET NULL"),
        index=True
    )
    
    # Operating Company assignment
    operating_company_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("operating_companies.id", ondelete="SET NULL"),
        index=True
    )
    
    # =========================================================================
    # Entity Type Assignment (Entity Hierarchy Refactoring)
    # =========================================================================
    entity_type_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("entity_types.id", ondelete="SET NULL"),
        nullable=True, index=True
    )
    
    # Batch identification
    batch_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_system: Mapped[str | None] = mapped_column(String(100))
    
    # Dates
    extract_date: Mapped[date | None] = mapped_column(Date)
    received_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    
    # Upload tracking
    uploader_user_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    notes: Mapped[str | None] = mapped_column(Text)
    
    # Status
    status: Mapped[BatchStatus] = mapped_column(
        Enum(
            BatchStatus,
            values_callable=lambda x: [e.value for e in x],
            name="batchstatus"
        ),
        nullable=False,
        default=BatchStatus.UPLOADED
    )
    
    # Statistics
    file_count: Mapped[int] = mapped_column(Integer, default=0)
    total_record_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="batches")
    wave: Mapped["Wave | None"] = relationship("Wave", back_populates="batches")
    operating_company: Mapped["OperatingCompany | None"] = relationship("OperatingCompany", back_populates="batches")
    entity_type: Mapped["EntityType | None"] = relationship("EntityType")
    files: Mapped[List["File"]] = relationship(
        "File", back_populates="batch", cascade="all, delete-orphan"
    )
    # FileCatalog relationship (different from File model above)
    catalog_files: Mapped[List["FileCatalog"]] = relationship(
        "FileCatalog", back_populates="batch"
    )
    
    __table_args__ = (
        Index('idx_batches_status', 'status'),
        Index('idx_batches_dates', 'extract_date', 'received_date'),
        Index('idx_batches_opco', 'operating_company_id'),
        Index('idx_batches_entity_type', 'entity_type_id'),
    )
    
    def __repr__(self):
        return f"<Batch(name='{self.batch_name}', status='{self.status}')>"
