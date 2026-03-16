"""
Wave-OpCo Assignment Model

Junction table linking Operating Companies to specific Waves.
OpCos remain master data at the project level (operating_companies table)
but are assigned to waves through this junction table.

File Location: src/models/wave_opco_assignment.py
"""
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from .platform_models import Wave
    from .organization_models import OperatingCompany


class WaveOpCoAssignment(Base, UUIDMixin, TimestampMixin):
    """
    Associates an Operating Company with a specific Wave.

    Business rules:
    - An OpCo can only be assigned to a wave once (unique constraint)
    - OpCo must belong to the same project as the wave
    - is_active allows soft-disabling without removing the record
    """
    __tablename__ = "wave_opco_assignments"

    # ── Foreign Keys ─────────────────────────────────────────
    wave_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("waves.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    operating_company_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("operating_companies.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )

    # ── Fields ───────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    """Active/inactive toggle — allows soft-disable without deleting."""

    assigned_by: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    """User who created this assignment."""

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    """Free-text notes about why this OpCo is in scope for the wave."""

    # ── Relationships ────────────────────────────────────────
    wave: Mapped["Wave"] = relationship(
        "Wave", back_populates="opco_assignments",
    )
    operating_company: Mapped["OperatingCompany"] = relationship(
        "OperatingCompany",
    )

    # ── Constraints & Indexes ────────────────────────────────
    __table_args__ = (
        UniqueConstraint("wave_id", "operating_company_id", name="uq_wave_opco"),
        Index("ix_wave_opco_wave_id", "wave_id"),
        Index("ix_wave_opco_opco_id", "operating_company_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<WaveOpCoAssignment(wave_id='{self.wave_id}', "
            f"opco_id='{self.operating_company_id}', active={self.is_active})>"
        )
