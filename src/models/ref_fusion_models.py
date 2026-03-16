"""
DataForge AI — Fusion Instance & Snapshot Models (Client Data DB).

Phase 2 of Reference Data Framework:
- FusionInstance: Tracks Fusion Cloud environments per project
- RefSnapshot: Point-in-time extractions of Fusion configuration
- RefSnapshotObject: Per-object extraction status within a snapshot

All models use ClientDataBase (Client Data DB) with UUID(as_uuid=True).
Cross-DB references (project_id, dfminer_connection_id) are plain UUID columns.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import ClientDataBase


class FusionInstance(ClientDataBase):
    """A Fusion Cloud environment connected to a DASM project."""

    __tablename__ = "fusion_instances"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # Cross-DB reference to Platform DB project (no FK)
    project_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), nullable=False
    )

    instance_name: Mapped[str] = mapped_column(String(200), nullable=False)
    instance_code: Mapped[str] = mapped_column(String(50), nullable=False)
    environment_type: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="DEV"
    )
    pod_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    fusion_release: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    bip_service: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="BIP pod: FSCM, HCM, CRM"
    )

    # Cross-DB reference to DFMiner connection (no FK)
    dfminer_connection_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )

    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("NOW()")
    )

    # Relationships
    snapshots: Mapped[List["RefSnapshot"]] = relationship(
        "RefSnapshot",
        back_populates="instance",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    __table_args__ = (
        UniqueConstraint(
            "project_id", "instance_code",
            name="uq_fusion_instance_project_code",
        ),
        Index("ix_fusion_instance_project", "project_id"),
        Index("ix_fusion_instance_env_type", "environment_type"),
        Index("ix_fusion_instance_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<FusionInstance({self.instance_code} - {self.environment_type})>"


class RefSnapshot(ClientDataBase):
    """A point-in-time extraction of Fusion configuration data. Immutable."""

    __tablename__ = "ref_snapshots"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    instance_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("fusion_instances.id", ondelete="CASCADE"),
        nullable=False,
    )

    snapshot_label: Mapped[str] = mapped_column(String(200), nullable=False)
    snapshot_type: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="FULL",
        comment="FULL, INCREMENTAL, SELECTIVE",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="PENDING",
        comment="PENDING, RUNNING, SUCCESS, PARTIAL, FAILED",
    )

    extracted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    extracted_by: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )

    object_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    total_rows: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    checksum: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="SHA-256 content hash for diff"
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSONB, nullable=True
    )

    # Audit
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("NOW()")
    )

    # Relationships
    instance: Mapped["FusionInstance"] = relationship(
        "FusionInstance", back_populates="snapshots"
    )
    objects: Mapped[List["RefSnapshotObject"]] = relationship(
        "RefSnapshotObject",
        back_populates="snapshot",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint(
            "instance_id", "snapshot_label",
            name="uq_ref_snapshot_instance_label",
        ),
        Index("ix_ref_snapshot_instance", "instance_id"),
        Index("ix_ref_snapshot_status", "status"),
        Index("ix_ref_snapshot_extracted_at", "extracted_at"),
    )

    def __repr__(self) -> str:
        return f"<RefSnapshot({self.snapshot_label} - {self.status})>"


class RefSnapshotObject(ClientDataBase):
    """Per-object extraction status within a snapshot."""

    __tablename__ = "ref_snapshot_objects"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    snapshot_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )

    object_name: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="e.g. BUSINESS_UNIT, LEDGER, LOOKUP_TYPE",
    )
    object_category: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True,
        comment="ENTERPRISE_STRUCTURE, FINANCIALS, HCM, INVENTORY, LOOKUP, VALUE_SET, HIERARCHY",
    )

    record_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="PENDING",
        comment="PENDING, RUNNING, SUCCESS, FAILED, SKIPPED",
    )

    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Cross-DB reference to DFMiner saved query (no FK)
    dfminer_query_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    bip_sql_hash: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, comment="SHA-256 of the BIP SQL executed"
    )
    target_table: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="ref_fusion_* table data was loaded into"
    )

    # Audit
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("NOW()")
    )

    # Relationship
    snapshot: Mapped["RefSnapshot"] = relationship(
        "RefSnapshot", back_populates="objects"
    )

    __table_args__ = (
        UniqueConstraint(
            "snapshot_id", "object_name",
            name="uq_ref_snapshot_object_name",
        ),
        Index("ix_ref_snapshot_object_snapshot", "snapshot_id"),
        Index("ix_ref_snapshot_object_category", "object_category"),
        Index("ix_ref_snapshot_object_status", "status"),
    )

    def __repr__(self) -> str:
        return f"<RefSnapshotObject({self.object_name} - {self.status})>"
