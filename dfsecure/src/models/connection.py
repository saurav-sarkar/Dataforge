"""
DFSecure — Connection Model
Stores Oracle Fusion connection details for security operations.
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDMixin, TimestampMixin, AuditMixin


class DFSecureConnection(Base, UUIDMixin, TimestampMixin, AuditMixin):
    __tablename__ = "dfsecure_connections"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    dfminer_connection_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True
    )
    pod_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    environment: Mapped[str | None] = mapped_column(String(50), nullable=True)
    username: Mapped[str | None] = mapped_column(String(200), nullable=True)
    password_encrypted: Mapped[str | None] = mapped_column(String(500), nullable=True)
    auth_type: Mapped[str] = mapped_column(String(50), nullable=False, default="BASIC")
    oauth_client_id_encrypted: Mapped[str | None] = mapped_column(String(500), nullable=True)
    oauth_client_secret_encrypted: Mapped[str | None] = mapped_column(String(500), nullable=True)
    oauth_token_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    proxy_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    project_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_test_status: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # v2 Phase 1 — Continuous Monitoring
    monitoring_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    monitoring_interval_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    last_monitored_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # v2 Phase 1 — JML Leaver + Governance Bridge
    leaver_revocation_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="MANUAL_REVIEW")
    leaver_grace_period_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    create_governance_issues: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
