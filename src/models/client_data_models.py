"""
SQLAlchemy models for DataForge AI DASM module - Client Data Models.

Client Data DB stores: VersionRows, CellOverrides, RowAnomalies.
These tables contain actual customer data and are isolated from platform metadata.
"""

from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Index, Integer, BigInteger,
    String, Text, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import ClientDataBase, TimestampMixin, UUIDMixin


class VersionRow(ClientDataBase, UUIDMixin, TimestampMixin):
    """
    Version Row table - Actual data rows for a dataset version.
    Stored in Client Data DB with full isolation.
    
    IMPORTANT: This table lives in the separate CLIENT DATA DATABASE.
    Each row's data is stored as JSON for schema flexibility.
    """
    __tablename__ = "version_rows"
    
    # Foreign keys (reference Platform DB, but data lives here)
    version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True
    )
    
    # Row identification
    row_number: Mapped[int] = mapped_column(BigInteger, nullable=False)
    """Sequential row number within the version (1-based)."""
    
    # Row data (JSON for flexibility)
    row_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    """
    JSON structure: {"column_key": "value", ...}
    Example: {
        "vendor_name": "Acme Corp",
        "vendor_id": "V001",
        "address_line_1": "123 Main St",
        "city": "San Francisco"
    }
    """
    
    # Row metadata
    source_file_row_number: Mapped[int | None] = mapped_column(BigInteger)
    """Original row number in source file."""
    
    row_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    """Hash of row_data for duplicate detection."""
    
    # Lineage
    parent_row_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), index=True
    )
    """Parent row ID if this row was derived from a previous version."""
    
    # Flags
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    """Active rows are included in counts and processing."""
    
    has_anomalies: Mapped[bool] = mapped_column(Boolean, default=False)
    """Quick flag to check if row has associated anomalies."""
    
    has_overrides: Mapped[bool] = mapped_column(Boolean, default=False)
    """Quick flag to check if row has cell overrides."""
    
    # Relationships (Note: Cross-database relationships should be handled in application logic)
    # We cannot use SQLAlchemy relationships across databases
    
    __table_args__ = (
        UniqueConstraint('version_id', 'row_number', name='uq_row_number_per_version'),
        Index('idx_version_rows_version', 'version_id'),
        Index('idx_version_rows_hash', 'row_hash'),
        Index('idx_version_rows_active', 'is_active'),
        Index('idx_version_rows_anomalies', 'has_anomalies'),
        # Partial index for rows with anomalies
        Index(
            'idx_version_rows_anomalies_active',
            'version_id', 'has_anomalies',
            postgresql_where=(has_anomalies == True)
        ),
    )
    
    def __repr__(self):
        return f"<VersionRow(version_id='{self.version_id}', row={self.row_number})>"


class CellOverride(ClientDataBase, UUIDMixin, TimestampMixin):
    """
    Cell Override table - Manual corrections to specific cells.
    Allows users to override automated transformations or fix data issues.
    Stored in Client Data DB.
    """
    __tablename__ = "cell_overrides"
    
    # Target cell identification
    version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True
    )
    row_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("version_rows.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    column_key: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Override details
    original_value: Mapped[str | None] = mapped_column(Text)
    override_value: Mapped[str | None] = mapped_column(Text)
    
    # Justification
    reason: Mapped[str | None] = mapped_column(Text)
    issue_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), index=True)
    """Link to Issue in Platform DB that prompted this override."""
    
    # Override metadata
    applied_by: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    
    # Approval tracking
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    approved_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    superseded_by_override_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), index=True
    )
    
    __table_args__ = (
        Index('idx_cell_overrides_version', 'version_id'),
        Index('idx_cell_overrides_row', 'row_id'),
        Index('idx_cell_overrides_active', 'is_active'),
    )
    
    def __repr__(self):
        return f"<CellOverride(row_id='{self.row_id}', column='{self.column_key}')>"


class RowAnomaly(ClientDataBase, UUIDMixin, TimestampMixin):
    """
    Row Anomaly table - Detected issues with specific rows.
    Stores validation failures, outliers, and other data quality issues.
    Stored in Client Data DB.
    """
    __tablename__ = "row_anomalies"
    
    # Target row identification
    version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True
    )
    row_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("version_rows.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Anomaly classification
    anomaly_type: Mapped[str] = mapped_column(String(100), nullable=False)
    """
    Examples:
    - VALIDATION_FAILURE
    - OUTLIER
    - MISSING_REQUIRED_FIELD
    - REFERENTIAL_INTEGRITY
    - DUPLICATE
    - PATTERN_MISMATCH
    - ORPHAN_RECORD
    """
    
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    """CRITICAL, HIGH, MEDIUM, LOW"""
    
    # Anomaly details
    affected_columns: Mapped[list | None] = mapped_column(JSON)
    """List of column keys involved in the anomaly."""
    
    description: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict | None] = mapped_column(JSON)
    """
    Detailed information about the anomaly:
    - Expected values
    - Actual values
    - Validation rule violated
    - Related row IDs (for duplicates/referential issues)
    """
    
    # Detection metadata
    detected_by_check_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    """ReadinessCheck ID that detected this anomaly."""
    
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    
    # Resolution
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='OPEN')
    """OPEN, INVESTIGATING, RESOLVED, IGNORED, DEFERRED"""
    
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Evidence/context
    evidence_snapshot: Mapped[dict | None] = mapped_column(JSON)
    """Snapshot of the row data when anomaly was detected."""
    
    __table_args__ = (
        Index('idx_row_anomalies_version', 'version_id'),
        Index('idx_row_anomalies_row', 'row_id'),
        Index('idx_row_anomalies_type', 'anomaly_type'),
        Index('idx_row_anomalies_severity', 'severity'),
        Index('idx_row_anomalies_status', 'status'),
        # Composite index for common queries
        Index('idx_row_anomalies_version_status', 'version_id', 'status'),
    )
    
    def __repr__(self):
        return f"<RowAnomaly(type='{self.anomaly_type}', severity='{self.severity}')>"


# ==================== DATA PROFILING ====================

class ColumnProfile(ClientDataBase, UUIDMixin, TimestampMixin):
    """
    Column Profile table - Detailed statistics for columns in a version.
    Stores profiling results separately from version_columns for performance.
    Stored in Client Data DB (since it requires scanning actual data).
    """
    __tablename__ = "column_profiles"
    
    # Foreign keys
    version_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True
    )
    column_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True
    )
    
    # Basic statistics
    row_count: Mapped[int] = mapped_column(BigInteger, nullable=False)
    null_count: Mapped[int] = mapped_column(BigInteger, default=0)
    null_percentage: Mapped[float] = mapped_column(default=0.0)
    distinct_count: Mapped[int | None] = mapped_column(BigInteger)
    distinct_percentage: Mapped[float | None] = mapped_column()
    
    # String statistics (if applicable)
    min_length: Mapped[int | None] = mapped_column(Integer)
    max_length: Mapped[int | None] = mapped_column(Integer)
    avg_length: Mapped[float | None] = mapped_column()
    
    # Numeric statistics (if applicable)
    min_value: Mapped[float | None] = mapped_column()
    max_value: Mapped[float | None] = mapped_column()
    mean_value: Mapped[float | None] = mapped_column()
    median_value: Mapped[float | None] = mapped_column()
    std_dev: Mapped[float | None] = mapped_column()
    
    # Pattern analysis
    top_patterns: Mapped[list | None] = mapped_column(JSON)
    """
    List of detected patterns with counts:
    [
        {"pattern": "###-##-####", "count": 450, "example": "123-45-6789"},
        {"pattern": "##-#######", "count": 50, "example": "12-3456789"}
    ]
    """
    
    # Frequency analysis
    top_values: Mapped[list | None] = mapped_column(JSON)
    """
    Most common values:
    [
        {"value": "Active", "count": 1250, "percentage": 62.5},
        {"value": "Inactive", "count": 750, "percentage": 37.5}
    ]
    """
    
    # Quality indicators
    outlier_count: Mapped[int] = mapped_column(Integer, default=0)
    outlier_percentage: Mapped[float] = mapped_column(default=0.0)
    
    # Full profiling results
    profile_data: Mapped[dict | None] = mapped_column(JSON)
    """Complete profiling results for advanced analytics."""
    
    __table_args__ = (
        UniqueConstraint('version_id', 'column_id', name='uq_profile_per_column'),
        Index('idx_column_profiles_version', 'version_id'),
    )
    
    def __repr__(self):
        return f"<ColumnProfile(version_id='{self.version_id}', column_id='{self.column_id}')>"


