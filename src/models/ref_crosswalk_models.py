"""
DataForge AI — Crosswalk Mapping Models (Platform DB).

Phase 4 of Reference Data Framework:
- CrosswalkSet: A mapping group between source and target systems
- CrosswalkRule: Individual code-to-code mappings within a set

All models use Platform DB Base with standard UUIDMixin, TimestampMixin, AuditMixin.
project_id is a plain UUID (no FK — cross-DB reference to Platform DB projects).
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import AuditMixin, Base, TimestampMixin, UUIDMixin


class CrosswalkSet(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """A crosswalk mapping group — maps source system codes to Fusion target codes."""

    __tablename__ = "crosswalk_set"

    project_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False), nullable=False, index=True,
        comment="DASM project UUID (cross-DB ref)",
    )

    crosswalk_key: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="e.g. LEGACY_DEPT_TO_FUSION_BU",
    )
    display_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    source_system: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="Legacy system name",
    )
    target_system: Mapped[str] = mapped_column(
        String(100), nullable=False, server_default="FUSION",
        comment="Target system (default: FUSION)",
    )
    object_name: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="What is being mapped (e.g. DEPARTMENT, BUSINESS_UNIT, CURRENCY)",
    )
    source_ref_table: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True,
        comment="Source reference table (e.g. legacy lookup table name)",
    )
    target_ref_table: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True,
        comment="Target reference table (e.g. ref_fusion_business_unit)",
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="ACTIVE",
        comment="ACTIVE, ARCHIVED",
    )
    is_locked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false",
        comment="Lock after approval to prevent edits",
    )

    # Relationships
    rules: Mapped[List["CrosswalkRule"]] = relationship(
        "CrosswalkRule", back_populates="crosswalk_set",
        cascade="all, delete-orphan", lazy="dynamic",
    )

    __table_args__ = (
        UniqueConstraint("project_id", "crosswalk_key", name="uq_crosswalk_set_project_key"),
        Index("ix_crosswalk_set_project", "project_id"),
        Index("ix_crosswalk_set_status", "status"),
        Index("ix_crosswalk_set_object", "object_name"),
        Index("ix_crosswalk_set_source", "source_system"),
    )

    def __repr__(self) -> str:
        return f"<CrosswalkSet({self.crosswalk_key} [{self.source_system} → {self.target_system}])>"


class CrosswalkRule(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """An individual source-to-target code mapping within a crosswalk set."""

    __tablename__ = "crosswalk_rule"

    crosswalk_set_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False),
        ForeignKey("crosswalk_set.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="FK to crosswalk_set",
    )

    source_code: Mapped[str] = mapped_column(String(500), nullable=False)
    source_label: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
        comment="Human-readable source description",
    )
    target_code: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
        comment="Fusion target code (NULL = unmapped)",
    )
    target_label: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
        comment="Human-readable target description",
    )

    # AI / confidence
    confidence_score: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 4), nullable=True, server_default="1.0",
        comment="0.0000-1.0000 confidence score",
    )
    suggested_by: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="USER",
        comment="USER, AI, RULE",
    )
    suggestion_reason: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="AI explanation or rule name that generated this mapping",
    )

    # Approval workflow
    approval_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="PENDING",
        comment="PENDING, APPROVED, REJECTED",
    )
    approved_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), nullable=True,
        comment="User UUID who approved/rejected",
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    rejection_reason: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )

    # Display ordering
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true",
    )

    # Relationship
    crosswalk_set: Mapped["CrosswalkSet"] = relationship(
        "CrosswalkSet", back_populates="rules"
    )

    __table_args__ = (
        UniqueConstraint("crosswalk_set_id", "source_code", name="uq_crosswalk_rule_set_source"),
        Index("ix_crosswalk_rule_set", "crosswalk_set_id"),
        Index("ix_crosswalk_rule_approval", "approval_status"),
        Index("ix_crosswalk_rule_suggested_by", "suggested_by"),
        Index("ix_crosswalk_rule_active", "is_active"),
        Index("ix_crosswalk_rule_target", "target_code"),
    )

    def __repr__(self) -> str:
        return f"<CrosswalkRule({self.source_code} → {self.target_code} [{self.approval_status}])>"
