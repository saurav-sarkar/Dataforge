"""
DFMiner — Data Masking Rule model.
Controls which columns are masked in query results for data protection.
"""
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin, AuditMixin


class DFMinerDataMaskingRule(UUIDMixin, TimestampMixin, AuditMixin, Base):
    __tablename__ = "dfminer_data_masking_rules"

    connection_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("dfminer_connections.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="NULL = global rule applied to all connections",
    )
    table_pattern: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Table name or LIKE pattern",
    )
    column_pattern: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Column name or LIKE pattern, e.g. %EMAIL%, PHONE_NUMBER, %SSN%",
    )
    masking_type: Mapped[str] = mapped_column(
        String(50), nullable=False,
        comment="full | partial | hash | null | redact",
    )
    masking_config: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True,
        comment='Extra params, e.g. {"show_first": 3, "show_last": 2} for partial',
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    priority: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="Higher priority wins on conflicts",
    )
