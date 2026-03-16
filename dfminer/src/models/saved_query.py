"""
DFMiner — Saved Query model.
User-saved SQL queries with optional naming and categorization.
"""
from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFMinerSavedQuery(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "dfminer_saved_queries"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sql_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Owner
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True,
    )

    # Optional connection context
    connection_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True,
    )

    # Categorization
    folder: Mapped[str | None] = mapped_column(
        String(100), nullable=True, default="General",
    )

    # Sort order for user-defined ordering
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
    )

    # Sharing — when true, query is visible to all users
    is_shared: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false",
    )
