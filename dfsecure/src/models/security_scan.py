"""
DFSecure — Security Scan Model
Tracks security compliance scan runs.
"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureSecurityScan(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_security_scans"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    project_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    scan_type: Mapped[str] = mapped_column(String(50), nullable=False, default="FULL")
    target_entity_codes: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    target_user_ids: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")
    total_users: Mapped[int | None] = mapped_column(Integer, nullable=True)
    users_compliant: Mapped[int | None] = mapped_column(Integer, nullable=True)
    users_non_compliant: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
