"""
Notification Models

Database models for in-app notifications and user notification preferences.
Platform DB — stores delivery tracking, read state, and per-user settings.

Tables:
  - notifications (exists since migration 0005, extended by 0023 + 0026)
  - notification_preferences (created by migration 0025)
"""
from datetime import datetime, time
from typing import Optional, TYPE_CHECKING
import enum

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer,
    String, Text, Time,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from .base import Base, UUIDMixin, TimestampMixin

if TYPE_CHECKING:
    from .platform_models import Project, Wave
    from .oracle_models import OracleLoadJob
    from .reconciliation_models import Reconciliation
    from .sign_off_models import WorkflowSignOff
    from .governance_models import Decision
    from .user_models import User


# ==================== ENUMS ====================

class NotificationTypeEnum(str, enum.Enum):
    """Delivery channel for the notification."""
    IN_APP = "in_app"
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    TEAMS = "teams"


class NotificationSeverityEnum(str, enum.Enum):
    """Event severity — drives frontend styling (icon color, badge variant)."""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class NotificationPriorityEnum(str, enum.Enum):
    """Delivery urgency — controls ordering and quiet-hours bypass."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class NotificationStatusEnum(str, enum.Enum):
    """Delivery status."""
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"
    DELETED = "DELETED"


# ==================== NOTIFICATION MODEL ====================

class Notification(Base, UUIDMixin):
    """
    Notification tracking table.

    Stores in-app notifications and (future) external delivery records.
    Columns span migrations 0005, 0023, and 0026.
    """
    __tablename__ = "notifications"

    # ── Notification classification ──────────────────────────
    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
    )
    severity: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="info",
    )
    event_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
    )

    # ── Related entities (all optional FKs) ──────────────────
    project_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    wave_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("waves.id", ondelete="CASCADE"),
        nullable=True,
    )
    load_job_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("oracle_load_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    reconciliation_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("reconciliations.id", ondelete="SET NULL"),
        nullable=True,
    )
    sign_off_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("workflow_sign_offs.id", ondelete="SET NULL"),
        nullable=True,
    )
    decision_id: Mapped[Optional[str]] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("decisions.id", ondelete="SET NULL"),
        nullable=True,
    )

    # ── Content ──────────────────────────────────────────────
    recipients: Mapped[dict] = mapped_column(JSONB, nullable=False)
    subject: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    # ── Delivery status ──────────────────────────────────────
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="PENDING", index=True,
    )
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    request_payload: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    response_payload: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, server_default="3")

    # ── In-app fields (migration 0023) ───────────────────────
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false",
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    read_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="normal",
    )
    action_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    icon: Mapped[str] = mapped_column(
        String(50), nullable=False, server_default="info",
    )

    # ── Audit ────────────────────────────────────────────────
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), index=True,
    )
    created_by: Mapped[str] = mapped_column(
        String(100), nullable=False, server_default="system",
    )

    # ── Relationships ────────────────────────────────────────
    project: Mapped[Optional["Project"]] = relationship(
        "Project", foreign_keys=[project_id],
    )
    wave: Mapped[Optional["Wave"]] = relationship(
        "Wave", foreign_keys=[wave_id],
    )
    load_job: Mapped[Optional["OracleLoadJob"]] = relationship(
        "OracleLoadJob", foreign_keys=[load_job_id],
    )
    reconciliation: Mapped[Optional["Reconciliation"]] = relationship(
        "Reconciliation", foreign_keys=[reconciliation_id],
    )
    sign_off: Mapped[Optional["WorkflowSignOff"]] = relationship(
        "WorkflowSignOff", foreign_keys=[sign_off_id],
    )
    decision: Mapped[Optional["Decision"]] = relationship(
        "Decision", foreign_keys=[decision_id],
    )

    # ── Constraints & Indexes ────────────────────────────────
    __table_args__ = (
        CheckConstraint(
            "severity IN ('info', 'success', 'warning', 'error')",
            name="ck_notifications_severity",
        ),
        Index("idx_notifications_severity", "severity"),
        Index("idx_notifications_is_read", "is_read", postgresql_where="is_read = false"),
        Index("idx_notifications_priority", "priority"),
    )

    def __repr__(self) -> str:
        return (
            f"<Notification(id='{self.id}', type='{self.notification_type}', "
            f"severity='{self.severity}', is_read={self.is_read})>"
        )


# ==================== NOTIFICATION PREFERENCES MODEL ====================

class NotificationPreferences(Base, UUIDMixin, TimestampMixin):
    """
    User-level notification delivery settings.

    One row per user. Auto-created with defaults on first access.
    Created by migration 0025.
    """
    __tablename__ = "notification_preferences"

    # ── Foreign Keys ─────────────────────────────────────────
    user_id: Mapped[str] = mapped_column(
        PGUUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, unique=True, index=True,
    )

    # ── Channel toggles ─────────────────────────────────────
    in_app_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true",
    )
    email_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false",
    )
    slack_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false",
    )

    # ── Quiet hours (Phase 2) ────────────────────────────────
    quiet_hours_start: Mapped[Optional[time]] = mapped_column(
        Time, nullable=True,
    )
    quiet_hours_end: Mapped[Optional[time]] = mapped_column(
        Time, nullable=True,
    )

    # ── Teams delivery settings ────────────────────────────────
    teams_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false",
    )
    teams_personal_chat: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true",
    )
    teams_activity_feed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true",
    )
    teams_mention_notify: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true",
    )
    teams_quiet_hours_override: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false",
    )

    # ── Per-event overrides ──────────────────────────────────
    event_overrides: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default="'{}'::jsonb",
    )

    # ── Relationships ────────────────────────────────────────
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])

    # ── Constraints ──────────────────────────────────────────
    __table_args__ = (
        Index("ix_notification_preferences_user_id", "user_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<NotificationPreferences(user_id='{self.user_id}', "
            f"in_app={self.in_app_enabled})>"
        )
