"""
DFSecure — Bulk Operation Models
Tracks bulk role assignment operations from spreadsheet uploads or profile applications.
"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureBulkOperation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_bulk_operations"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    operation_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING", index=True)
    total_items: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_succeeded: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_failed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source_file_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    result_summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)


class DFSecureBulkOperationItem(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_bulk_operation_items"

    bulk_operation_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    fusion_user_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    username: Mapped[str] = mapped_column(String(200), nullable=False)
    role_code: Mapped[str] = mapped_column(String(200), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False, default="ASSIGN")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING", index=True)
    approval_request_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
