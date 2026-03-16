"""
DFMiner — Table Access Rule model.
Allow/block lists for controlling which Oracle tables can be queried.
"""
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin, AuditMixin


class DFMinerTableAccessRule(UUIDMixin, TimestampMixin, AuditMixin, Base):
    __tablename__ = "dfminer_table_access_rules"

    connection_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("dfminer_connections.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="NULL = global rule applied to all connections",
    )
    table_pattern: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Table name or SQL LIKE pattern, e.g. PER_ALL_PEOPLE%, %_SALARY_%",
    )
    list_type: Mapped[str] = mapped_column(
        String(10), nullable=False,
        comment="allow or block",
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    priority: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="Higher priority wins when allow and block conflict",
    )
