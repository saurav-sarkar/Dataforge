"""
Email Notification Celery Tasks.

Tasks:
  - deliver_email_notification: Send notification email via SMTP
"""

from celery.utils.log import get_task_logger
from datetime import datetime, timezone

from src.workers.celery_app import celery_app
from src.core.database import db_config

logger = get_task_logger(__name__)


def _get_session():
    """Create a fresh platform DB session for the task."""
    return db_config.PlatformSession()


@celery_app.task(bind=True, name="email.deliver_notification",
                 max_retries=3, default_retry_delay=60)
def deliver_email_notification(self, notification_id: str, user_id: str) -> dict:
    """
    Deliver a notification to a user via SMTP email.

    Retries on transient SMTP errors (connection, timeout).
    Updates notification status on success.
    """
    session = _get_session()
    try:
        from src.models.notification import Notification
        from src.models.user_models import User
        from services.email_notification_service import EmailNotificationService

        notification = session.query(Notification).get(notification_id)
        if not notification:
            logger.warning("Notification %s not found — skipping email", notification_id)
            return {"status": "skipped", "reason": "notification_not_found"}

        user = session.query(User).get(user_id)
        if not user:
            logger.warning("User %s not found — skipping email", user_id)
            return {"status": "skipped", "reason": "user_not_found"}

        if not user.email:
            logger.info("User %s has no email — skipping", user.username)
            return {"status": "skipped", "reason": "no_email"}

        svc = EmailNotificationService(session)
        if not svc.is_configured():
            logger.debug("SMTP not configured — skipping email delivery")
            return {"status": "skipped", "reason": "smtp_not_configured"}

        result_status = svc.deliver_notification(notification, user)

        if result_status == "sent":
            return {
                "status": "delivered",
                "to": user.email,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        return {"status": "failed", "reason": "delivery_returned_none"}

    except Exception as e:
        import smtplib
        # Retry on transient SMTP errors
        if isinstance(e, (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected,
                          ConnectionRefusedError, TimeoutError, OSError)):
            delay = 60 * (2 ** self.request.retries)
            logger.warning("Transient SMTP error — retry in %ds: %s", delay, e)
            raise self.retry(countdown=delay, exc=e)

        logger.exception("Unexpected error delivering email notification")
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()
