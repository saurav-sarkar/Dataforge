"""
Notification Service

Business logic for in-app notification management.
Platform DB — all queries use get_platform_db sessions.

Design principles:
  - Non-blocking: notification creation never fails the parent operation.
  - JSONB recipients: supports username, role-based, and broadcast targeting.
  - Instance pattern: NotificationService(db).method(...)
"""

from datetime import datetime, timedelta, timezone
from typing import Optional, List
from uuid import UUID
import logging

from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_, desc, delete
from fastapi import HTTPException, status

from src.models.notification import Notification, NotificationPreferences
from schemas.notification import (
    NotificationCreate,
    NotificationResponse,
    NotificationListResponse,
    NotificationFilter,
    UnreadCountResponse,
    MarkReadResponse,
    NotificationSeverityEnum,
    NotificationPreferencesResponse,
    NotificationPreferencesUpdate,
)

logger = logging.getLogger(__name__)


class NotificationService:
    """Service for managing in-app notifications."""

    def __init__(self, db: Session):
        self.db = db

    # ════════════════════════════════════════════════════════════════
    # CREATE
    # ════════════════════════════════════════════════════════════════

    def create_notification(self, data: NotificationCreate) -> Notification:
        """
        Create a single notification record.

        Args:
            data: NotificationCreate schema with all notification fields.

        Returns:
            The created Notification ORM instance.
        """
        notification = Notification(
            notification_type=data.notification_type.value if hasattr(data.notification_type, 'value') else data.notification_type,
            severity=data.severity.value if hasattr(data.severity, 'value') else data.severity,
            event_type=data.event_type,
            recipients=data.recipients,
            title=data.title,
            subject=data.subject,
            message=data.message,
            priority=data.priority.value if hasattr(data.priority, 'value') else data.priority,
            icon=data.icon,
            action_url=data.action_url,
            project_id=str(data.project_id) if data.project_id else None,
            wave_id=str(data.wave_id) if data.wave_id else None,
            load_job_id=str(data.load_job_id) if data.load_job_id else None,
            reconciliation_id=str(data.reconciliation_id) if data.reconciliation_id else None,
            sign_off_id=str(data.sign_off_id) if data.sign_off_id else None,
            decision_id=str(data.decision_id) if data.decision_id else None,
            created_by=data.created_by,
            status="SENT",
            sent_at=datetime.now(timezone.utc),
            is_read=False,
        )

        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)

        logger.info(
            "Notification created: id=%s type=%s severity=%s event=%s recipients=%d",
            notification.id, notification.notification_type,
            notification.severity, notification.event_type,
            len(data.recipients),
        )
        return notification

    def create_bulk_notifications(
        self,
        user_ids: List[str],
        data: NotificationCreate,
    ) -> List[Notification]:
        """
        Create one notification per user, each with a single-user recipient list.

        Useful when the same event needs a separate notification row per user
        (e.g. each user gets their own read/unread state).

        Args:
            user_ids: List of usernames to notify.
            data: Base notification data (recipients field is overridden per user).

        Returns:
            List of created Notification ORM instances.
        """
        notifications = []
        now = datetime.now(timezone.utc)

        for username in user_ids:
            notification = Notification(
                notification_type=data.notification_type.value if hasattr(data.notification_type, 'value') else data.notification_type,
                severity=data.severity.value if hasattr(data.severity, 'value') else data.severity,
                event_type=data.event_type,
                recipients=[{"username": username}],
                title=data.title,
                subject=data.subject,
                message=data.message,
                priority=data.priority.value if hasattr(data.priority, 'value') else data.priority,
                icon=data.icon,
                action_url=data.action_url,
                project_id=str(data.project_id) if data.project_id else None,
                wave_id=str(data.wave_id) if data.wave_id else None,
                load_job_id=str(data.load_job_id) if data.load_job_id else None,
                reconciliation_id=str(data.reconciliation_id) if data.reconciliation_id else None,
                sign_off_id=str(data.sign_off_id) if data.sign_off_id else None,
                decision_id=str(data.decision_id) if data.decision_id else None,
                created_by=data.created_by,
                status="SENT",
                sent_at=now,
                is_read=False,
            )
            self.db.add(notification)
            notifications.append(notification)

        self.db.commit()
        for n in notifications:
            self.db.refresh(n)

        logger.info(
            "Bulk notifications created: event=%s count=%d",
            data.event_type, len(notifications),
        )
        return notifications

    # ════════════════════════════════════════════════════════════════
    # READ
    # ════════════════════════════════════════════════════════════════

    def get_user_notifications(
        self,
        username: str,
        *,
        unread_only: bool = False,
        severity: Optional[str] = None,
        priority: Optional[str] = None,
        event_type: Optional[str] = None,
        project_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> NotificationListResponse:
        """
        Get paginated notifications for a user.

        Matches recipients by username OR role-based OR broadcast.
        Excludes soft-deleted (status=DELETED) notifications.

        Args:
            username: The user to fetch notifications for.
            unread_only: If True, only return unread notifications.
            severity: Filter by severity (info, success, warning, error).
            priority: Filter by priority (low, normal, high, urgent).
            event_type: Filter by event type string.
            project_id: Filter by project UUID.
            skip: Pagination offset.
            limit: Pagination page size.

        Returns:
            NotificationListResponse with items, total, unread_count.
        """
        base = self._user_query(username)

        # Apply filters
        if unread_only:
            base = base.filter(Notification.is_read == False)
        if severity:
            base = base.filter(Notification.severity == severity)
        if priority:
            base = base.filter(Notification.priority == priority)
        if event_type:
            base = base.filter(Notification.event_type == event_type)
        if project_id:
            base = base.filter(Notification.project_id == project_id)

        total = base.count()

        # Unread count is always against the full user set (no extra filters)
        unread_count = self._user_query(username).filter(
            Notification.is_read == False,
        ).count()

        items = (
            base
            .order_by(desc(Notification.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )

        return NotificationListResponse(
            items=[NotificationResponse.model_validate(n) for n in items],
            total=total,
            unread_count=unread_count,
            skip=skip,
            limit=limit,
        )

    def get_unread_count(self, username: str) -> UnreadCountResponse:
        """
        Get the unread notification count for the bell badge.

        Args:
            username: The user to count unread for.

        Returns:
            UnreadCountResponse with unread_count.
        """
        count = self._user_query(username).filter(
            Notification.is_read == False,
        ).count()
        return UnreadCountResponse(unread_count=count)

    def get_notification_by_id(self, notification_id: str) -> Optional[Notification]:
        """Get a single notification by ID. Returns None if not found."""
        return self.db.query(Notification).filter(
            Notification.id == str(notification_id),
        ).first()

    # ════════════════════════════════════════════════════════════════
    # UPDATE — mark as read
    # ════════════════════════════════════════════════════════════════

    def mark_as_read(
        self,
        notification_id: str,
        username: str,
    ) -> MarkReadResponse:
        """
        Mark a single notification as read.

        Args:
            notification_id: UUID of the notification.
            username: User performing the action.

        Returns:
            MarkReadResponse with success flag and marked_count.
        """
        notification = self.get_notification_by_id(notification_id)
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Notification '{notification_id}' not found",
            )

        if notification.is_read:
            return MarkReadResponse(success=True, marked_count=0)

        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)
        notification.read_by = username
        self.db.commit()

        return MarkReadResponse(success=True, marked_count=1)

    def mark_all_as_read(self, username: str) -> MarkReadResponse:
        """
        Mark all unread notifications as read for a user.

        Args:
            username: User performing the action.

        Returns:
            MarkReadResponse with total marked_count.
        """
        now = datetime.now(timezone.utc)

        # Build the same recipient filter used in reads
        recipient_filter = self._recipient_conditions(username)

        count = (
            self.db.query(Notification)
            .filter(
                or_(*recipient_filter),
                Notification.is_read == False,
                Notification.status != "DELETED",
            )
            .update(
                {
                    Notification.is_read: True,
                    Notification.read_at: now,
                    Notification.read_by: username,
                },
                synchronize_session="fetch",
            )
        )
        self.db.commit()

        logger.info("Marked %d notifications as read for user=%s", count, username)
        return MarkReadResponse(success=True, marked_count=count)

    # ════════════════════════════════════════════════════════════════
    # DELETE — soft delete (status → DELETED)
    # ════════════════════════════════════════════════════════════════

    def delete_notification(
        self,
        notification_id: str,
        username: str,
    ) -> bool:
        """
        Soft-delete a notification by setting status to DELETED.

        Args:
            notification_id: UUID of the notification.
            username: User performing the delete (for audit trail).

        Returns:
            True if deleted, raises 404 if not found.
        """
        notification = self.get_notification_by_id(notification_id)
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Notification '{notification_id}' not found",
            )

        notification.status = "DELETED"
        self.db.commit()

        logger.info(
            "Notification soft-deleted: id=%s by user=%s",
            notification_id, username,
        )
        return True

    # ════════════════════════════════════════════════════════════════
    # HOUSEKEEPING
    # ════════════════════════════════════════════════════════════════

    def cleanup_old_notifications(self, days_old: int = 90) -> int:
        """
        Hard-delete notifications older than the specified number of days.

        Only deletes notifications that have been read OR soft-deleted.
        Unread notifications are preserved regardless of age.

        Args:
            days_old: Age threshold in days (default 90).

        Returns:
            Number of rows deleted.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=days_old)

        count = (
            self.db.query(Notification)
            .filter(
                Notification.created_at < cutoff,
                or_(
                    Notification.is_read == True,
                    Notification.status == "DELETED",
                ),
            )
            .delete(synchronize_session=False)
        )
        self.db.commit()

        logger.info(
            "Cleaned up %d old notifications (older than %d days)", count, days_old,
        )
        return count

    # ════════════════════════════════════════════════════════════════
    # PREFERENCES
    # ════════════════════════════════════════════════════════════════

    def get_preferences(self, user_id: str) -> NotificationPreferences:
        """
        Get notification preferences for a user.
        Auto-creates default row on first access.

        Args:
            user_id: User UUID string.

        Returns:
            NotificationPreferences ORM instance.
        """
        prefs = self.db.query(NotificationPreferences).filter(
            NotificationPreferences.user_id == user_id,
        ).first()

        if not prefs:
            prefs = NotificationPreferences(user_id=user_id)
            self.db.add(prefs)
            self.db.commit()
            self.db.refresh(prefs)
            logger.info("Created default notification preferences for user=%s", user_id)

        return prefs

    def update_preferences(
        self,
        data: NotificationPreferencesUpdate,
    ) -> NotificationPreferences:
        """
        Update notification preferences for a user.
        Creates the row if it doesn't exist yet.

        Args:
            data: NotificationPreferencesUpdate with fields to change.

        Returns:
            Updated NotificationPreferences ORM instance.
        """
        prefs = self.get_preferences(str(data.user_id))

        update_fields = data.model_dump(exclude_unset=True, exclude={"user_id"})
        for field, value in update_fields.items():
            setattr(prefs, field, value)

        self.db.commit()
        self.db.refresh(prefs)

        logger.info("Updated notification preferences for user=%s", data.user_id)
        return prefs

    def should_notify(
        self,
        user_id: str,
        event_type: str,
        channel: str = "in_app",
    ) -> bool:
        """
        Check whether a user should receive a notification for this event/channel.

        Checks:
          1. Master channel toggle (e.g. in_app_enabled)
          2. Per-event override in event_overrides JSONB

        Args:
            user_id: User UUID string.
            event_type: The event type to check.
            channel: Delivery channel (in_app, email, slack).

        Returns:
            True if the notification should be created.
        """
        prefs = self.db.query(NotificationPreferences).filter(
            NotificationPreferences.user_id == user_id,
        ).first()

        # No preferences row → use defaults (in_app enabled, others disabled)
        if not prefs:
            return channel == "in_app"

        # Check master toggle
        toggle_field = f"{channel}_enabled"
        if not getattr(prefs, toggle_field, False):
            return False

        # Check per-event override
        overrides = prefs.event_overrides or {}
        event_override = overrides.get(event_type)
        if event_override and isinstance(event_override, dict):
            channel_override = event_override.get(channel)
            if channel_override is not None:
                return bool(channel_override)

        return True

    # ════════════════════════════════════════════════════════════════
    # CONVENIENCE METHODS — domain-specific notification creators
    # ════════════════════════════════════════════════════════════════

    def notify_project_created(
        self, *, project_id: UUID, project_code: str, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="info", event_type="PROJECT_CREATED",
            title="New project created",
            message=f'Project "{project_code}" has been created by {triggered_by}.',
            recipients=[{"username": triggered_by, "role": "initiator"}],
            priority="normal", icon="folder-plus",
            action_url=f"/projects/{project_id}",
            project_id=project_id, created_by=triggered_by,
        )

    def notify_project_cancelled(
        self, *, project_id: UUID, project_code: str,
        cancelled_by: str, reason: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="warning", event_type="PROJECT_CANCELLED",
            title="Project cancelled",
            message=f'Project "{project_code}" has been cancelled by {cancelled_by}. Reason: {reason}',
            recipients=[{"role": "super_user"}],
            priority="high", icon="folder-x",
            action_url=f"/projects/{project_id}",
            project_id=project_id, created_by=cancelled_by,
        )

    def notify_file_uploaded(
        self, *, project_id: UUID, file_id: str, filename: str,
        project_code: str, batch_name: str, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="info", event_type="FILE_UPLOADED",
            title="File uploaded",
            message=f'File "{filename}" uploaded to project "{project_code}", batch "{batch_name}".',
            recipients=[{"username": triggered_by, "role": "initiator"}],
            priority="normal", icon="upload",
            action_url=f"/projects/{project_id}/files/{file_id}",
            project_id=project_id, created_by=triggered_by,
        )

    def notify_file_processing_complete(
        self, *, project_id: UUID, file_id: str, filename: str,
        record_count: int, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="success", event_type="FILE_PROCESSING_COMPLETE",
            title="Processing complete",
            message=f'File "{filename}" has been processed successfully. {record_count} records profiled.',
            recipients=[{"username": triggered_by}],
            priority="normal", icon="check-circle",
            action_url=f"/projects/{project_id}/files/{file_id}",
            project_id=project_id, created_by="system",
        )

    def notify_file_processing_failed(
        self, *, project_id: UUID, file_id: str, filename: str,
        error_message: str, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="error", event_type="FILE_PROCESSING_FAILED",
            title="Processing failed",
            message=f'File "{filename}" processing failed: {error_message}',
            recipients=[{"username": triggered_by}, {"role": "project_admin"}],
            priority="high", icon="alert-circle",
            action_url=f"/projects/{project_id}/files/{file_id}",
            project_id=project_id, created_by="system",
        )

    def notify_cleaning_completed(
        self, *, project_id: UUID, file_id: str, filename: str,
        records_cleaned: int, total_records: int,
        issues_found: int, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="success", event_type="DATA_CLEANING_COMPLETED",
            title="Data cleaning complete",
            message=(
                f'Cleaning completed for "{filename}": '
                f'{records_cleaned}/{total_records} records cleaned, '
                f'{issues_found} issues found.'
            ),
            recipients=[{"username": triggered_by}, {"role": "project_admin"}],
            priority="normal", icon="sparkles",
            action_url=f"/projects/{project_id}/files/{file_id}",
            project_id=project_id, created_by="system",
        )

    def notify_cleaning_failed(
        self, *, project_id: UUID, file_id: str, filename: str,
        error_message: str, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="error", event_type="DATA_CLEANING_FAILED",
            title="Data cleaning failed",
            message=f'Cleaning failed for "{filename}": {error_message}',
            recipients=[{"username": triggered_by}, {"role": "project_admin"}],
            priority="high", icon="alert-triangle",
            action_url=f"/projects/{project_id}/files/{file_id}",
            project_id=project_id, created_by="system",
        )

    def notify_sign_off_requested(
        self, *, project_id: UUID, project_code: str,
        stage: str, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="info", event_type="SIGN_OFF_REQUESTED",
            title="Sign-off requested",
            message=f'Sign-off requested for {stage} stage in project "{project_code}" by {triggered_by}.',
            recipients=[{"role": "approver"}],
            priority="high", icon="clipboard-check",
            action_url="/governance?tab=sign-offs",
            project_id=project_id, created_by=triggered_by,
        )

    def notify_sign_off_approved(
        self, *, project_id: UUID, project_code: str,
        stage: str, approved_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="success", event_type="SIGN_OFF_APPROVED",
            title="Sign-off approved",
            message=f'{stage} sign-off approved by {approved_by} for project "{project_code}".',
            recipients=[{"role": "project_admin"}],
            priority="normal", icon="check-circle-2",
            action_url="/governance?tab=sign-offs",
            project_id=project_id, created_by=approved_by,
        )

    def notify_sign_off_rejected(
        self, *, project_id: UUID, project_code: str,
        stage: str, rejected_by: str, reason: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="warning", event_type="SIGN_OFF_REJECTED",
            title="Sign-off rejected",
            message=f'{stage} sign-off rejected by {rejected_by}. Reason: {reason}',
            recipients=[{"role": "project_admin"}],
            priority="high", icon="x-circle",
            action_url="/governance?tab=sign-offs",
            project_id=project_id, created_by=rejected_by,
        )

    def notify_decision_created(
        self, *, project_id: UUID, project_code: str,
        decision_title: str, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="info", event_type="DECISION_CREATED",
            title="New decision",
            message=f'Decision "{decision_title}" created in project "{project_code}" by {triggered_by}.',
            recipients=[{"role": "project_member"}],
            priority="normal", icon="scale",
            action_url="/governance?tab=decisions",
            project_id=project_id, created_by=triggered_by,
        )

    def notify_decision_approved(
        self, *, project_id: UUID, decision_title: str, approved_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="success", event_type="DECISION_APPROVED",
            title="Decision approved",
            message=f'Decision "{decision_title}" approved by {approved_by}.',
            recipients=[{"role": "project_admin"}],
            priority="normal", icon="thumbs-up",
            action_url="/governance?tab=decisions",
            project_id=project_id, created_by=approved_by,
        )

    def notify_decision_rejected(
        self, *, project_id: UUID, decision_title: str,
        rejected_by: str, notes: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="warning", event_type="DECISION_REJECTED",
            title="Decision rejected",
            message=f'Decision "{decision_title}" rejected by {rejected_by}. Notes: {notes}',
            recipients=[{"role": "project_admin"}],
            priority="high", icon="thumbs-down",
            action_url="/governance?tab=decisions",
            project_id=project_id, created_by=rejected_by,
        )

    def notify_load_completed(
        self, *, project_id: UUID, project_code: str,
        success_count: int, total_count: int, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="success", event_type="LOAD_COMPLETED",
            title="Load completed",
            message=(
                f'Oracle Fusion load completed for project "{project_code}": '
                f'{success_count}/{total_count} records loaded.'
            ),
            recipients=[{"role": "project_admin"}],
            priority="high", icon="database",
            action_url=f"/projects/{project_id}",
            project_id=project_id, created_by=triggered_by,
        )

    def notify_load_failed(
        self, *, project_id: UUID, project_code: str,
        error_message: str, triggered_by: str,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="error", event_type="LOAD_FAILED",
            title="Load failed",
            message=f'Oracle Fusion load failed for project "{project_code}": {error_message}',
            recipients=[{"role": "project_admin"}],
            priority="urgent", icon="database-off",
            action_url=f"/projects/{project_id}",
            project_id=project_id, created_by=triggered_by,
        )

    def notify_delete_eligible(
        self, *, project_id: UUID, project_code: str, cancelled_at: datetime,
    ) -> Optional[Notification]:
        return self._safe_create(
            severity="warning", event_type="DELETE_ELIGIBLE",
            title="Delete eligible",
            message=(
                f'The 24-hour cooling-off period for project "{project_code}" has expired. '
                f'The project can now be permanently deleted if the deletion decision is approved.'
            ),
            recipients=[{"role": "super_user"}],
            priority="high", icon="clock",
            action_url=f"/projects/{project_id}",
            project_id=project_id, created_by="system",
        )

    # ════════════════════════════════════════════════════════════════
    # INTERNAL HELPERS
    # ════════════════════════════════════════════════════════════════

    def _safe_create(self, **kwargs) -> Optional[Notification]:
        """
        Wrapper for convenience methods — creates a NotificationCreate
        and calls create_notification inside a try/except so the caller's
        operation is never disrupted.
        """
        try:
            data = NotificationCreate(
                notification_type="in_app",
                **kwargs,
            )
            return self.create_notification(data)
        except Exception as e:
            logger.warning(
                "Failed to create %s notification: %s",
                kwargs.get("event_type", "unknown"), e,
            )
            return None

    def _user_query(self, username: str):
        """
        Base query filtered to notifications visible to a user.

        Matches by:
          - Direct username match: [{"username": "john"}]
          - Any role-based recipient (project_admin, approver, all, etc.)
        Excludes soft-deleted (status=DELETED).
        """
        return self.db.query(Notification).filter(
            or_(*self._recipient_conditions(username)),
            Notification.status != "DELETED",
        )

    def _recipient_conditions(self, username: str) -> list:
        """
        Build JSONB recipient filter conditions for a user.

        Returns a list of SQLAlchemy conditions combined with OR:
          - recipients @> [{"username": "<username>"}]  — direct match
          - recipients @> [{"role": "all"}]             — broadcast
          - Any role-based recipient if the user is a superuser

        Superusers see all notifications regardless of role targeting.
        """
        conditions = [
            Notification.recipients.contains([{"username": username}]),
            Notification.recipients.contains([{"role": "all"}]),
        ]

        # Superusers see all notifications (any role target)
        try:
            from src.models.user_models import User
            user = self.db.query(User).filter(User.username == username).first()
            if user and user.is_superuser:
                conditions.append(Notification.id.isnot(None))
        except Exception:
            pass

        return conditions
