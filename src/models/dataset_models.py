"""
SQLAlchemy models for DataForge AI DASM module - Dataset Models.

Dataset-related tables: Files, Datasets, DatasetVersions, VersionColumns, ColumnTags.

UPDATED: File model now includes 14 new attribution columns for Oracle Fusion integration.
"""

from datetime import datetime, date
from typing import List, TYPE_CHECKING

from sqlalchemy import (
    Boolean, Date, DateTime, Enum, Float, ForeignKey, Index, Integer,
    BigInteger, String, Text, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin, AuditMixin
from .platform_models import (
    Batch, Project, Wave, 
    BatchStatus, FileStatus, FileType, VersionStatus, DataType
)
if TYPE_CHECKING:
    from .oracle_fusion_models import OracleFusionEndpoint
    from .oracle_models import OracleAPIConfig
    from .organization_models import OperatingCompany, ERPSystem, ERPModule, EntityType
    from .file_model import FileCatalog
    from .transform_models import TransformSet
    from .governance_models import ReadinessCheck

class File(Base, UUIDMixin, TimestampMixin):
    """
    File table - Individual files uploaded within a batch.
    Stored in Platform DB.
    
    UPDATED: Added 14 attribution columns for Oracle Fusion integration:
    - Oracle context (endpoint, API config)
    - Dataset & entity type references
    - Load configuration (method, environment, expected counts)
    - Business context (purpose, priority, required date)
    - File dependencies
    """
    __tablename__ = "files"
    
    # ========================================
    # EXISTING COLUMNS (unchanged)
    # ========================================
    
    # Foreign keys
    batch_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("batches.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # File identification
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[FileType] = mapped_column(Enum(FileType), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # File properties
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    
    # Content metadata
    row_count: Mapped[int] = mapped_column(BigInteger, default=0)
    sheet_name: Mapped[str | None] = mapped_column(String(255))  # For Excel files
    detected_delimiter: Mapped[str | None] = mapped_column(String(10))  # For CSV
    encoding: Mapped[str] = mapped_column(String(50), default='utf-8')
    
    # Fingerprinting
    header_signature_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    
    # Object storage
    object_store_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    object_store_bucket: Mapped[str] = mapped_column(String(255), nullable=False)
    object_store_key: Mapped[str] = mapped_column(String(500), nullable=False)
    
    # Processing
    status: Mapped[FileStatus] = mapped_column(
        Enum(FileStatus), nullable=False, default=FileStatus.INGESTED
    )
    processing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processing_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processing_duration_ms: Mapped[int | None] = mapped_column(Integer)
    processing_error: Mapped[str | None] = mapped_column(Text)
    
    # Sample profiling (quick stats from file header)
    sample_profile: Mapped[dict | None] = mapped_column(JSON)
    
    # ========================================
    # NEW COLUMNS - FILE ATTRIBUTION (14 NEW COLUMNS)
    # Added: 2026-01-06 for Oracle Fusion Loader integration
    # ========================================
    
    # Oracle Integration Context (2 columns)
    oracle_fusion_endpoint_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("oracle_fusion_endpoints.id", ondelete="SET NULL"),
        index=True,
        comment="Oracle Fusion endpoint for loading"
    )
    oracle_api_config_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("oracle_api_configs.id", ondelete="SET NULL"),
        index=True,
        comment="Oracle API configuration"
    )
    
    # Dataset & Entity Context (2 columns)
    dataset_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("datasets.id", ondelete="SET NULL"),
        index=True,
        comment="Associated dataset"
    )
    target_entity_type_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("entity_types.id", ondelete="SET NULL"),
        index=True,
        comment="Target entity type for loading"
    )
    
    # Load Configuration (5 columns)
    intended_load_method: Mapped[str | None] = mapped_column(
        String(50),
        comment="Intended load method: REST, SOAP, FBDI"
    )
    load_method_override_reason: Mapped[str | None] = mapped_column(
        Text,
        comment="Reason for load method override"
    )
    target_environment: Mapped[str | None] = mapped_column(
        String(50),
        index=True,
        comment="Target environment: DEV, TEST, UAT, PROD"
    )
    expected_record_count: Mapped[int | None] = mapped_column(
        Integer,
        comment="Expected number of records"
    )
    data_quality_threshold: Mapped[float | None] = mapped_column(
        Float,
        comment="Minimum data quality percentage (0-100)"
    )
    
    # User Intent & Business Context (3 columns)
    upload_purpose: Mapped[str | None] = mapped_column(
        Text,
        comment="Purpose of this upload"
    )
    business_priority: Mapped[str | None] = mapped_column(
        String(20),
        index=True,
        comment="Business priority: LOW, MEDIUM, HIGH, CRITICAL"
    )
    required_by_date: Mapped[date | None] = mapped_column(
        Date,
        index=True,
        comment="Required by date for loading"
    )
    
    # File Dependencies (2 columns)
    depends_on_file_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("files.id", ondelete="SET NULL"),
        index=True,
        comment="File this depends on"
    )
    dependency_type: Mapped[str | None] = mapped_column(
        String(50),
        comment="Dependency type: SEQUENCE, REFERENCE, VALIDATION"
    )
    
    # ========================================
    # RELATIONSHIPS
    # ========================================
    
    # Existing relationships (unchanged)
    batch: Mapped["Batch"] = relationship("Batch", back_populates="files")
    dataset_versions: Mapped[List["DatasetVersion"]] = relationship(
        "DatasetVersion", back_populates="file"
    )
    
    # NEW: Attribution relationships (5 new relationships)
    oracle_endpoint: Mapped["OracleFusionEndpoint | None"] = relationship(
        "OracleFusionEndpoint",
        foreign_keys=[oracle_fusion_endpoint_id],
        backref="files"
    )
    
    oracle_config: Mapped["OracleAPIConfig | None"] = relationship(
        "OracleAPIConfig",
        foreign_keys=[oracle_api_config_id],
        backref="files"
    )
    
    dataset: Mapped["Dataset | None"] = relationship(
        "Dataset",
        foreign_keys=[dataset_id],
        backref="legacy_files"  # Changed from "files" to avoid conflict with FileCatalog
    )
    
    target_entity_type: Mapped["EntityType | None"] = relationship(
        "EntityType",
        foreign_keys=[target_entity_type_id],
        backref="target_files"
    )
    
    depends_on_file: Mapped["File | None"] = relationship(
        "File",
        foreign_keys=[depends_on_file_id],
        remote_side="File.id",
        backref="dependent_files"
    )
    
    # ========================================
    # TABLE ARGUMENTS
    # ========================================
    
    __table_args__ = (
        # Existing indexes (unchanged)
        Index('idx_files_status', 'status'),
        Index('idx_files_hash', 'sha256_hash'),
        
        # NEW: Attribution indexes (8 new indexes)
        Index('idx_files_oracle_endpoint', 'oracle_fusion_endpoint_id'),
        Index('idx_files_oracle_config', 'oracle_api_config_id'),
        Index('idx_files_dataset', 'dataset_id'),
        Index('idx_files_target_entity', 'target_entity_type_id'),
        Index('idx_files_environment', 'target_environment'),
        Index('idx_files_priority', 'business_priority'),
        Index('idx_files_required_by', 'required_by_date'),
        Index('idx_files_depends_on', 'depends_on_file_id'),
    )
    
    def __repr__(self):
        return f"<File(name='{self.original_filename}', type='{self.file_type}')>"


class Dataset(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Dataset table - Logical dataset entity (e.g., "Vendors", "Addresses").
    A dataset can have multiple versions over time.
    Stored in Platform DB.
    
    ENHANCED: Now supports OpCo, ERP System/Module, and Entity Type classification.
    """
    __tablename__ = "datasets"
    
    # Foreign keys
    project_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # NEW: Operating Company assignment
    operating_company_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("operating_companies.id", ondelete="SET NULL"),
        index=True
    )
    
    # NEW: ERP System & Module assignment
    erp_system_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("erp_systems.id", ondelete="SET NULL"),
        index=True
    )
    erp_module_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("erp_modules.id", ondelete="SET NULL"),
        index=True
    )
    
    # NEW: Entity Type assignment
    entity_type_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("entity_types.id", ondelete="SET NULL"),
        index=True
    )
    
    # NEW: Parent dataset for hierarchical entities
    parent_dataset_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("datasets.id", ondelete="SET NULL"),
        index=True
    )
    
    # Dataset identification
    dataset_code: Mapped[str] = mapped_column(String(100), nullable=False)
    dataset_name: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Classification (DEPRECATED - use entity_type_id instead, kept for backward compatibility)
    domain: Mapped[str | None] = mapped_column(String(100))  # e.g., "VENDORS", "ADDRESSES"
    entity_type: Mapped[str | None] = mapped_column(String(100))  # e.g., "MASTER", "TRANSACTION"
    
    # Description
    description: Mapped[str | None] = mapped_column(Text)
    
    # Versioning metadata
    current_version_number: Mapped[int] = mapped_column(Integer, default=0)
    ready_version_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        index=True
    )
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="datasets")
    
    # NEW: OpCo and ERP relationships
    operating_company: Mapped["OperatingCompany | None"] = relationship("OperatingCompany", back_populates="datasets")
    erp_system: Mapped["ERPSystem | None"] = relationship("ERPSystem")
    erp_module: Mapped["ERPModule | None"] = relationship("ERPModule")
    entity_type_ref: Mapped["EntityType | None"] = relationship("EntityType")
    
    # Parent-child dataset relationships
    parent_dataset: Mapped["Dataset | None"] = relationship(
        "Dataset", remote_side="Dataset.id", foreign_keys=[parent_dataset_id]
    )
    
    versions: Mapped[List["DatasetVersion"]] = relationship(
        "DatasetVersion", 
        back_populates="dataset", 
        cascade="all, delete-orphan",
        foreign_keys="DatasetVersion.dataset_id"
    )
    
    # FileCatalog relationship
    files: Mapped[List["FileCatalog"]] = relationship(
        "FileCatalog", back_populates="dataset"
    )
    
    __table_args__ = (
        UniqueConstraint('project_id', 'dataset_code', name='uq_dataset_code_per_project'),
        Index('idx_datasets_domain', 'domain'),
        Index('idx_datasets_opco', 'operating_company_id'),
        Index('idx_datasets_erp_system', 'erp_system_id'),
        Index('idx_datasets_erp_module', 'erp_module_id'),
        Index('idx_datasets_entity_type', 'entity_type_id'),
        Index('idx_datasets_parent', 'parent_dataset_id'),
    )
    
    def __repr__(self):
        return f"<Dataset(code='{self.dataset_code}', name='{self.dataset_name}')>"


class DatasetVersion(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Dataset Version table - Immutable snapshot of dataset at a point in time.
    Each version is created by transforming a parent version or ingesting a file.
    Stored in Platform DB (metadata only - actual data in Client Data DB).
    """
    __tablename__ = "dataset_versions"
    
    # Foreign keys
    dataset_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    batch_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("batches.id", ondelete="SET NULL"),
        index=True
    )
    file_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("files.id", ondelete="SET NULL"),
        index=True
    )
    parent_version_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("dataset_versions.id", ondelete="SET NULL"),
        index=True
    )
    transform_set_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("transform_sets.id", ondelete="SET NULL"),
        index=True
    )
    
    # Version identification
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Status and lifecycle
    status: Mapped[VersionStatus] = mapped_column(
        Enum(VersionStatus), nullable=False, default=VersionStatus.DRAFT
    )
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    
    # Data statistics
    record_count: Mapped[int] = mapped_column(BigInteger, default=0)
    column_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Profiling summary (aggregated from detailed profiles)
    profile_summary: Mapped[dict | None] = mapped_column(JSON)
    
    # Version description/notes
    notes: Mapped[str | None] = mapped_column(Text)
    
    # Load method configuration
    load_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    load_config: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    # Generated artifacts
    load_file_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    
    # Execution tracking
    load_job_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    load_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    load_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    load_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    load_error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Statistics
    load_records_processed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    load_records_success: Mapped[int | None] = mapped_column(Integer, nullable=True)
    load_records_failed: Mapped[int | None] = mapped_column(Integer, nullable=True)    
    
    # Relationships
    dataset: Mapped["Dataset"] = relationship(
        "Dataset", 
        back_populates="versions",
        foreign_keys=[dataset_id]
    )
    batch: Mapped["Batch | None"] = relationship("Batch")
    file: Mapped["File | None"] = relationship("File", back_populates="dataset_versions")
    parent_version: Mapped["DatasetVersion | None"] = relationship(
        "DatasetVersion", remote_side="DatasetVersion.id", foreign_keys=[parent_version_id]
    )
    transform_set: Mapped["TransformSet | None"] = relationship(
        "TransformSet", 
        foreign_keys=[transform_set_id],
        back_populates="result_version"
    )
    
    columns: Mapped[List["VersionColumn"]] = relationship(
        "VersionColumn", back_populates="version", cascade="all, delete-orphan"
    )
    readiness_checks: Mapped[List["ReadinessCheck"]] = relationship(
        "ReadinessCheck", back_populates="version", cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        UniqueConstraint('dataset_id', 'version_number', name='uq_version_number_per_dataset'),
        Index('idx_dataset_versions_status', 'status'),
        Index('idx_dataset_versions_parent', 'parent_version_id'),
    )
    
    def __repr__(self):
        return f"<DatasetVersion(dataset_id='{self.dataset_id}', v={self.version_number}, status='{self.status}')>"


class ColumnTag(Base, UUIDMixin, TimestampMixin):
    """
    Column Tag table - Reusable tags for semantic column labeling.
    Examples: ADDRESS_LINE_1, VENDOR_NAME, TAX_ID, etc.
    Stored in Platform DB.
    """
    __tablename__ = "column_tags"
    
    # Tag identification
    tag_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    tag_group: Mapped[str | None] = mapped_column(String(50))  # e.g., "ADDRESS", "VENDOR"
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Description
    description: Mapped[str | None] = mapped_column(Text)
    
    # Validation hints
    expected_data_type: Mapped[DataType | None] = mapped_column(Enum(DataType))
    validation_pattern: Mapped[str | None] = mapped_column(String(500))  # Regex
    
    # Metadata
    is_system_tag: Mapped[bool] = mapped_column(Boolean, default=False)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    def __repr__(self):
        return f"<ColumnTag(code='{self.tag_code}', group='{self.tag_group}')>"


class VersionColumn(Base, UUIDMixin, TimestampMixin):
    """
    Version Column table - Column schema for a specific dataset version.
    Tracks column evolution across versions (renames, splits, merges, etc.).
    Stored in Platform DB.
    """
    __tablename__ = "version_columns"
    
    # Foreign keys
    version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("dataset_versions.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Column identification
    logical_column_key: Mapped[str] = mapped_column(String(100), nullable=False)
    source_column_name: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Column properties
    ordinal_position: Mapped[int] = mapped_column(Integer, nullable=False)
    data_type: Mapped[DataType] = mapped_column(Enum(DataType), nullable=False)
    format_hint: Mapped[str | None] = mapped_column(String(100))  # e.g., "YYYY-MM-DD"
    
    # Column state
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_required: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Lineage (track origin)
    parent_column_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("version_columns.id", ondelete="SET NULL"),
        index=True
    )
    derivation_expression: Mapped[str | None] = mapped_column(Text)
    
    # Profiling statistics
    null_count: Mapped[int] = mapped_column(BigInteger, default=0)
    null_percentage: Mapped[float | None] = mapped_column()
    distinct_count: Mapped[int | None] = mapped_column(BigInteger)
    min_length: Mapped[int | None] = mapped_column(Integer)
    max_length: Mapped[int | None] = mapped_column(Integer)
    pattern_summary: Mapped[dict | None] = mapped_column(JSON)
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    version: Mapped["DatasetVersion"] = relationship("DatasetVersion", back_populates="columns")
    tags: Mapped[List["VersionColumnTag"]] = relationship(
        "VersionColumnTag", back_populates="column", cascade="all, delete-orphan"
    )
    parent_column: Mapped["VersionColumn | None"] = relationship(
        "VersionColumn", remote_side="VersionColumn.id", foreign_keys=[parent_column_id]
    )
    
    __table_args__ = (
        UniqueConstraint('version_id', 'logical_column_key', name='uq_column_key_per_version'),
        Index('idx_version_columns_position', 'ordinal_position'),
        Index('idx_version_columns_active', 'is_active'),
    )
    
    def __repr__(self):
        return f"<VersionColumn(key='{self.logical_column_key}', display='{self.display_name}')>"


class VersionColumnTag(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Version Column Tag junction table - Links tags to columns in a version.
    Stored in Platform DB.
    """
    __tablename__ = "version_column_tags"
    
    # Foreign keys
    column_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("version_columns.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    tag_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("column_tags.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Tag properties
    confidence_score: Mapped[float | None] = mapped_column()  # 0.0 to 1.0
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Relationships
    column: Mapped["VersionColumn"] = relationship("VersionColumn", back_populates="tags")
    tag: Mapped["ColumnTag"] = relationship("ColumnTag")
    
    __table_args__ = (
        UniqueConstraint('column_id', 'tag_id', name='uq_column_tag'),
    )


