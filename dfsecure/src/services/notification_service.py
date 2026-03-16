"""
DFSecure — Notification Service
Create, query, and manage notifications. Sends email + SSE push based on user preferences.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.notification import DFSecureNotification, DFSecureNotificationPreference
from src.core.event_bus import publish_event

logger = logging.getLogger(__name__)

# Mapping from notification_type → preference column name
_PREF_MAP = {
    "APPROVAL_PENDING": "email_on_approval_pending",
    "APPROVAL_DECIDED": "email_on_approval_decided",
    "EXPIRY_WARNING": "email_on_expiry_warning",
    "SOD_VIOLATION": "email_on_sod_violation",
    "SCAN_COMPLETE": "email_on_scan_complete",
    "MONITORING_ALERT": "email_on_monitoring_alert",
    "ASSIGNMENT_EXPIRED": "email_on_expiry_warning",  # reuse expiry pref
    "LEAVER_DETECTED": "email_on_monitoring_alert",   # reuse monitoring pref
}


class NotificationService:
    def __init__(self, db: Session):
        self.db = db

    # ── Create ──────────────────────────────────────────────────────

    def notify(
        self,
        user_id: str,
        notification_type: str,
        title: str,
        message: str,
        resource_type: str | None = None,
        resource_id: str | None = None,
    ) -> DFSecureNotification | None:
        """
        Create an in-app notification and push via SSE.
        Email is NOT sent here — the Celery Beat task handles batch email.
        Respects user's in_app_enabled preference.
        """
        prefs = self._get_preferences(user_id)

        # If user disabled in-app notifications, skip
        if not prefs.in_app_enabled:
            logger.debug("In-app notifications disabled for user %s", user_id)
            return None

        notification = DFSecureNotification(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            message=message,
            resource_type=resource_type,
            resource_id=resource_id,
        )
        self.db.add(notification)
        self.db.flush()

        # Push via SSE (non-blocking, best-effort)
        publish_event(user_id, {
            "type": "notification",
            "notification_id": notification.id,
            "notification_type": notification_type,
            "title": title,
            "message": message,
            "resource_type": resource_type,
            "resource_id": resource_id,
        })

        # Deliver to webhooks (best-effort, non-blocking)
        try:
            from src.services.webhook_service import WebhookService
            # Map notification_type to webhook event_type
            event_map = {
                "APPROVAL_PENDING": "approval.pending",
                "APPROVAL_DECIDED": "approval.decided",
                "SCAN_COMPLETE": "scan.completed",
                "SOD_VIOLATION": "sod.violation",
                "MONITORING_ALERT": "monitoring.alert",
                "ASSIGNMENT_EXPIRED": "assignment.expired",
                "LEAVER_DETECTED": "leaver.detected",
                "EXPIRY_WARNING": "assignment.expired",
            }
            event_type = event_map.get(notification_type)
            if event_type:
                wsvc = WebhookService(self.db)
                wsvc.deliver(event_type, {
                    "notification_id": notification.id,
                    "title": title,
                    "message": message,
                    "resource_type": resource_type,
                    "resource_id": resource_id,
                    "user_id": user_id,
                })
        except Exception as we:
            logger.warning("Webhook delivery failed: %s", we)

        return notification

    # ── Queries ─────────────────────────────────────────────────────

    def list_notifications(
        self,
        user_id: str,
        unread_only: bool = False,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[DFSecureNotification], int]:
        q = self.db.query(DFSecureNotification).filter(
            DFSecureNotification.user_id == user_id
        )
        if unread_only:
            q = q.filter(DFSecureNotification.is_read.is_(False))
        total = q.count()
        items = q.order_by(DFSecureNotification.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def unread_count(self, user_id: str) -> int:
        return (
            self.db.query(DFSecureNotification)
            .filter(
                DFSecureNotification.user_id == user_id,
                DFSecureNotification.is_read.is_(False),
            )
            .count()
        )

    # ── Actions ─────────────────────────────────────────────────────

    def mark_read(self, notification_id: str, user_id: str) -> bool:
        n = (
            self.db.query(DFSecureNotification)
            .filter_by(id=notification_id, user_id=user_id)
            .first()
        )
        if not n:
            return False
        n.is_read = True
        n.read_at = datetime.now(timezone.utc)
        self.db.flush()
        return True

    def mark_all_read(self, user_id: str) -> int:
        now = datetime.now(timezone.utc)
        count = (
            self.db.query(DFSecureNotification)
            .filter(
                DFSecureNotification.user_id == user_id,
                DFSecureNotification.is_read.is_(False),
            )
            .update({"is_read": True, "read_at": now})
        )
        self.db.flush()
        return count

    # ── Preferences ─────────────────────────────────────────────────

    def _get_preferences(self, user_id: str) -> DFSecureNotificationPreference:
        """Get or create default preferences for a user."""
        pref = (
            self.db.query(DFSecureNotificationPreference)
            .filter_by(user_id=user_id)
            .first()
        )
        if not pref:
            pref = DFSecureNotificationPreference(user_id=user_id)
            self.db.add(pref)
            self.db.flush()
        return pref

    def get_preferences(self, user_id: str) -> DFSecureNotificationPreference:
        return self._get_preferences(user_id)

    def update_preferences(self, user_id: str, updates: dict) -> DFSecureNotificationPreference:
        pref = self._get_preferences(user_id)
        allowed = {
            "email_enabled", "email_on_approval_pending", "email_on_approval_decided",
            "email_on_expiry_warning", "email_on_sod_violation", "email_on_scan_complete",
            "email_on_monitoring_alert", "in_app_enabled",
        }
        for k, v in updates.items():
            if k in allowed and isinstance(v, bool):
                setattr(pref, k, v)
        self.db.flush()
        return pref

    # ── Email helpers (used by Celery Beat task) ────────────────────

    def should_email(self, user_id: str, notification_type: str) -> bool:
        """Check if email should be sent for this notification type."""
        prefs = self._get_preferences(user_id)
        if not prefs.email_enabled:
            return False
        col = _PREF_MAP.get(notification_type)
        if not col:
            return False
        return getattr(prefs, col, False)

    def get_pending_emails(self, limit: int = 50) -> list[DFSecureNotification]:
        """Get notifications where email has not been sent yet."""
        return (
            self.db.query(DFSecureNotification)
            .filter(DFSecureNotification.email_sent.is_(False))
            .order_by(DFSecureNotification.created_at)
            .limit(limit)
            .all()
        )

    def mark_email_sent(self, notification_id: str) -> None:
        n = self.db.query(DFSecureNotification).filter_by(id=notification_id).first()
        if n:
            n.email_sent = True
            n.email_sent_at = datetime.now(timezone.utc)
            self.db.flush()
