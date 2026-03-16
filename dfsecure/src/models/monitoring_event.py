"""
DFSecure — Monitoring Event Model
Change detection events from continuous monitoring.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin


class DFSecureMonitoringEvent(Base, UUIDMixin):
    __tablename__ = "dfsecure_monitoring_events"

    connection_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    fusion_user_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    username: Mapped[str] = mapped_column(String(200), nullable=False)
    detail: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    is_authorized: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    acknowledged_by: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    # v2 Phase 1 — Governance Bridge
    governance_issue_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    governance_issue_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
