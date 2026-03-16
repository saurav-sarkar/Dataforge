"""
DFSecure — ESS Job Model
Tracks ESS job execution for security operations.
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin


class DFSecureESSJob(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "dfsecure_ess_jobs"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    job_type: Mapped[str] = mapped_column(String(50), nullable=False)
    job_definition_name: Mapped[str] = mapped_column(String(300), nullable=False)
    ess_request_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="SUBMITTED")
    submitted_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    result_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_api_response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
