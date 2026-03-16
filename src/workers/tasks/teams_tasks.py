"""
Teams Integration Celery Tasks.

Tasks:
  - deliver_teams_notification: Build Adaptive Card, deliver via Graph API
  - full_user_sync: Fetch ALL users from Entra ID
  - delta_user_sync: Incremental user sync (Celery Beat every 15 min)
  - sync_user_roles: Apply role mappings based on group memberships
  - crosspost_shoutout_to_teams: Post shoutout card to project channel
"""

from celery.utils.log import get_task_logger
from datetime import datetime, timezone

from src.workers.celery_app import celery_app
from src.core.database import db_config

logger = get_task_logger(__name__)


def _get_session():
    """Create a fresh platform DB session for the task."""
    return db_config.PlatformSession()


# ════════════════════════════════════════════════════════════════
# NOTIFICATION DELIVERY
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="teams.deliver_notification",
                 max_retries=3, default_retry_delay=30)
def deliver_teams_notification(self, notification_id: str, user_id: str) -> dict:
    """
    Build an Adaptive Card from a notification and deliver to Teams.

    Retries with exponential backoff on transient Graph errors (500, 503, 429).
    """
    session = _get_session()
    try:
        from src.models.notification import Notification
        from src.models.user_models import User
        from services.teams_notification_service import TeamsNotificationService
        from services.teams_service import GraphAPIError, GraphAPIRateLimitError

        notification = session.query(Notification).get(notification_id)
        if not notification:
            logger.warning("Notification %s not found — skipping", notification_id)
            return {"status": "skipped", "reason": "notification_not_found"}

        user = session.query(User).get(user_id)
        if not user:
            logger.warning("User %s not found — skipping", user_id)
            return {"status": "skipped", "reason": "user_not_found"}

        svc = TeamsNotificationService(session)
        message_id = svc.deliver_to_teams(notification, user)

        if message_id:
            notification.sent_at = datetime.now(timezone.utc)
            notification.status = "SENT"
            session.commit()
            return {
                "status": "delivered",
                "message_id": message_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        return {"status": "skipped", "reason": "no_target"}

    except GraphAPIRateLimitError as e:
        logger.warning("Rate limited — retry after %ds", e.retry_after)
        raise self.retry(countdown=e.retry_after, exc=e)

    except GraphAPIError as e:
        if e.status_code in (500, 502, 503, 504):
            delay = 30 * (2 ** self.request.retries)
            logger.warning("Transient Graph error %d — retry in %ds",
                           e.status_code, delay)
            raise self.retry(countdown=delay, exc=e)
        logger.error("Non-retryable Graph error: %s", e)
        return {"status": "failed", "error": str(e)}

    except Exception as e:
        logger.exception("Unexpected error delivering Teams notification")
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()


# ════════════════════════════════════════════════════════════════
# USER SYNC
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="teams.full_user_sync",
                 max_retries=1, default_retry_delay=300)
def full_user_sync(self, teams_config_id: str = None) -> dict:
    """
    Fetch ALL users from Entra ID, create/update DataForge users.

    Triggered manually by admin from the Teams Settings page.
    """
    session = _get_session()
    try:
        from services.teams_user_sync_service import TeamsUserSyncService

        svc = TeamsUserSyncService(session)
        result = svc.full_sync(teams_config_id)
        session.commit()

        logger.info("Full user sync completed: %s", result)
        return result

    except Exception as e:
        session.rollback()
        logger.exception("Full user sync failed")
        # Update sync status
        try:
            from src.models.teams_models import TeamsConfig
            config = session.query(TeamsConfig).filter(
                TeamsConfig.is_active == True).first()
            if config:
                config.last_sync_status = "failed"
                config.last_sync_error = str(e)[:1000]
                session.commit()
        except Exception:
            pass
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()


@celery_app.task(bind=True, name="teams.delta_user_sync",
                 max_retries=2, default_retry_delay=300)
def delta_user_sync(self, teams_config_id: str = None) -> dict:
    """
    Incremental user sync using stored delta_link.

    Triggered by Celery Beat every 15 minutes.
    """
    session = _get_session()
    try:
        from services.teams_user_sync_service import TeamsUserSyncService

        svc = TeamsUserSyncService(session)
        result = svc.delta_sync(teams_config_id)
        session.commit()

        logger.info("Delta user sync completed: %s", result)
        return result

    except Exception as e:
        session.rollback()
        logger.exception("Delta user sync failed")
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()


# ════════════════════════════════════════════════════════════════
# ROLE SYNC
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="teams.sync_user_roles")
def sync_user_roles(self, teams_config_id: str = None) -> dict:
    """
    Apply role mappings for all Entra-synced users based on group memberships.

    Called after full_user_sync or delta_user_sync completes.
    """
    session = _get_session()
    try:
        from services.teams_role_mapping_service import TeamsRoleMappingService

        svc = TeamsRoleMappingService(session)
        result = svc.sync_all_roles(teams_config_id)
        session.commit()

        logger.info("Role sync completed: %s", result)
        return result

    except Exception as e:
        session.rollback()
        logger.exception("Role sync failed")
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()


# ════════════════════════════════════════════════════════════════
# SHOUTOUT CROSSPOST
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="teams.crosspost_shoutout")
def crosspost_shoutout_to_teams(self, shoutout_id: str) -> dict:
    """
    Build a Shoutout Adaptive Card and post to the project's mapped channel.

    Silently skips if no project or no channel mapping (not an error).
    """
    session = _get_session()
    try:
        from src.models.shoutout_models import Shoutout
        from src.models.teams_models import TeamsChannelMapping
        from src.models.user_models import User
        from src.models.platform_models import Project
        from services.teams_notification_service import TeamsNotificationService
        from services.teams_service import TeamsService

        shoutout = session.query(Shoutout).get(shoutout_id)
        if not shoutout:
            return {"status": "skipped", "reason": "shoutout_not_found"}

        if not shoutout.project_id:
            return {"status": "skipped", "reason": "no_project"}

        # Find channel mapping
        mapping = (
            session.query(TeamsChannelMapping)
            .filter(
                TeamsChannelMapping.project_id == shoutout.project_id,
                TeamsChannelMapping.channel_type == "project",
                TeamsChannelMapping.is_active == True,
            )
            .first()
        )
        if not mapping:
            return {"status": "skipped", "reason": "no_channel_mapping"}

        # Build card
        sender = session.query(User).get(shoutout.sender_id)
        recipient = session.query(User).get(shoutout.recipient_id)
        project = session.query(Project).get(shoutout.project_id)

        notif_svc = TeamsNotificationService(session)
        card = notif_svc.build_shoutout_card(
            sender_name=sender.full_name if sender else "Unknown",
            recipient_name=recipient.full_name if recipient else "Unknown",
            message=shoutout.message,
            category=shoutout.category,
            project_name=project.project_code if project else None,
            sender_avatar=sender.avatar_url if sender else None,
        )

        # Deliver
        teams_svc = TeamsService(session)
        result = teams_svc.send_channel_message(
            team_id=mapping.teams_team_id,
            channel_id=mapping.teams_channel_id,
            adaptive_card=card,
        )

        # Store Teams message ID
        teams_msg_id = result.get("id")
        if teams_msg_id:
            shoutout.teams_message_id = teams_msg_id
            session.commit()

        return {
            "status": "crossposted",
            "teams_message_id": teams_msg_id,
        }

    except Exception as e:
        session.rollback()
        logger.exception("Shoutout crosspost failed for %s", shoutout_id)
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()
