"""
DFSecure — Base models and common mixins.
Independent copy — decoupled from DASM's base.
"""
from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for all DFSecure models."""
    pass


class UUIDMixin:
    """UUID primary key mixin."""

    @staticmethod
    def _generate_uuid() -> str:
        return str(uuid4())

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=_generate_uuid.__func__,
        nullable=False,
    )


class TimestampMixin:
    """created_at / updated_at mixin."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        index=True,
    )


class AuditMixin:
    """created_by / updated_by mixin."""

    created_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True
    )
    updated_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True
    )
