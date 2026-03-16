"""
Wave-Entity Assignment Model

Junction table linking Entity Types to specific Waves.
This is the core scoping mechanism that determines which data entities
(e.g., CUSTOMER_MASTER, SUPPLIER, JOURNAL) are in scope for a wave.

File Location: src/models/wave_entity_assignment.py
"""
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from .platform_models import Wave
    from .organization_models import EntityType, OperatingCompany


class WaveEntityAssignment(Base, UUIDMixin, TimestampMixin):
    """
    Assigns an Entity Type to a specific Wave, optionally scoped to an OpCo.

    Business rules:
    - Entity must be active (is_active=true) to be assigned
    - When a parent entity is assigned, child entities are auto-in-scope
    - Cannot remove an assignment if batches reference it within the wave
    - Unique on (wave_id, entity_type_id, operating_company_id)
    """
    __tablename__ = "wave_entity_assignments"

    # ── Foreign Keys ─────────────────────────────────────────
    wave_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("waves.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    entity_type_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("entity_types.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    operating_company_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("operating_companies.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    """Optional OpCo scoping — NULL means 'all OpCos in this wave'."""

    # ── Fields ───────────────────────────────────────────────
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False,
    )
    """Assignment status: active, paused, completed, cancelled."""

    priority: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
    )
    """Processing priority (0 = normal, higher = more urgent)."""

    scope_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    """Notes about the scope or special handling for this entity in this wave."""

    target_record_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True,
    )
    """Expected number of records for planning/progress tracking."""

    assigned_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    """User who created this assignment."""

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )

    # ── Relationships ────────────────────────────────────────
    wave: Mapped["Wave"] = relationship(
        "Wave", back_populates="entity_assignments",
    )
    entity_type: Mapped["EntityType"] = relationship(
        "EntityType",
    )
    operating_company: Mapped[Optional["OperatingCompany"]] = relationship(
        "OperatingCompany",
    )

    # ── Constraints & Indexes ────────────────────────────────
    __table_args__ = (
        UniqueConstraint(
            "wave_id", "entity_type_id", "operating_company_id",
            name="uq_wave_entity_opco",
        ),
        Index("ix_wave_entity_wave_id", "wave_id"),
        Index("ix_wave_entity_entity_type_id", "entity_type_id"),
        Index("ix_wave_entity_opco_id", "operating_company_id"),
        Index("ix_wave_entity_status", "status"),
    )

    def __repr__(self) -> str:
        return (
            f"<WaveEntityAssignment(wave_id='{self.wave_id}', "
            f"entity_type_id='{self.entity_type_id}', "
            f"status='{self.status}')>"
        )
