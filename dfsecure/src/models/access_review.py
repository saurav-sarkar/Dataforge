"""
DFSecure — Access Review Model
Periodic access recertification campaigns.
"""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureAccessReview(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_access_reviews"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="DRAFT", index=True)
    review_type: Mapped[str] = mapped_column(String(50), nullable=False, default="FULL")
    target_modules: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    target_user_ids: Mapped[list[str] | None] = mapped_column(ARRAY(UUID(as_uuid=False)), nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    export_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    import_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    total_items: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_certified: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_revoked: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_pending: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
