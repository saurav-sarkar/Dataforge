"""
DFMiner — Query History model.
Tracks every SQL execution: status, timing, results.
"""
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFMinerQueryHistory(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "dfminer_query_history"

    connection_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("dfminer_connections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sql_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending"
    )  # pending | running | completed | failed | cancelled

    row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    column_names: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    result_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    executed_by: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True
    )
    is_background: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
