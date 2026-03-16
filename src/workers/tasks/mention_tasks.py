"""
Mention Celery Tasks — async processing for @mention parsing and delivery.

Tasks:
  - process_mentions: Parse text for @mentions, create records, fan out delivery
  - deliver_mention_teams: Build mention Adaptive Card, deliver via Teams
  - deliver_mention_inapp: Create in-app notification record
  - expand_group_mention: Expand @all/@team/@admins/@signers to individuals
  - sync_mention_read_status: Bidirectional read-state sync (DataForge ↔ Teams)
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
# PROCESS MENTIONS (main entry)
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="mentions.process",
                 max_retries=2, default_retry_delay=30)
def process_mentions(
    self,
    text: str,
    current_user_id: str,
    source_module: str,
    source_entity_type: str,
    source_entity_id: str = None,
    source_field: str = None,
    project_id: str = None,
) -> dict:
    """
    Parse text for @mentions, create mention records, and fan out
    delivery tasks for each resolved user.
    """
    session = _get_session()
    try:
        from services.mention_service import MentionService

        svc = MentionService(session)
        result = svc.parse_mentions(
            text_body=text,
            current_user_id=current_user_id,
            source_module=source_module,
            source_entity_type=source_entity_type,
            source_entity_id=source_entity_id,
            source_field=source_field,
            project_id=project_id,
        )
        session.commit()

        # Fan out Teams delivery for each mention
        for mention_id in result.get("mention_ids", []):
            deliver_mention_teams.delay(mention_id)

        logger.info("Processed mentions: %d resolved, %d unresolved",
                     result.get("resolved_count", 0),
                     result.get("unresolved_count", 0))
        return result

    except Exception as e:
        session.rollback()
        logger.exception("Failed to process mentions")
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()


# ════════════════════════════════════════════════════════════════
# TEAMS DELIVERY
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="mentions.deliver_teams",
                 max_retries=3, default_retry_delay=30)
def deliver_mention_teams(self, mention_id: str) -> dict:
    """
    Build an @mention Adaptive Card and deliver to the mentioned user
    via Teams personal chat.
    """
    session = _get_session()
    try:
        from src.models.mention_models import Mention
        from src.models.user_models import User
        from src.models.notification import NotificationPreferences
        from services.teams_notification_service import TeamsNotificationService
        from services.teams_service import TeamsService, GraphAPIError

        mention = session.query(Mention).get(mention_id)
        if not mention:
            return {"status": "skipped", "reason": "mention_not_found"}

        # Check if mentioned user has Teams notifications enabled
        prefs = (
            session.query(NotificationPreferences)
            .filter(NotificationPreferences.user_id == mention.mentioned_user_id)
            .first()
        )
        if not prefs or not prefs.teams_enabled or not prefs.teams_mention_notify:
            return {"status": "skipped", "reason": "teams_mentions_disabled"}

        mentioned_user = session.query(User).get(mention.mentioned_user_id)
        if not mentioned_user or not mentioned_user.ms_entra_oid:
            return {"status": "skipped", "reason": "no_teams_identity"}

        mentioner = session.query(User).get(mention.mentioner_id)
        mentioner_name = mentioner.full_name if mentioner else "Someone"

        # Build and deliver card
        notif_svc = TeamsNotificationService(session)
        card = notif_svc.build_mention_card(
            mentioner_name=mentioner_name,
            text_excerpt=mention.text_excerpt or "",
            source_module=mention.source_module,
            deep_link_url=mention.deep_link_url,
        )

        teams_svc = TeamsService(session)
        token = teams_svc.get_app_token()

        result = teams_svc.send_personal_message(
            token=token,
            user_oid=mentioned_user.ms_entra_oid,
            adaptive_card=card,
        )

        msg_id = result.get("id")
        if msg_id:
            mention.teams_message_id = msg_id
            session.commit()

        return {
            "status": "delivered",
            "teams_message_id": msg_id,
            "mention_id": mention_id,
        }

    except GraphAPIError as e:
        if e.status_code in (429, 500, 502, 503, 504):
            delay = 30 * (2 ** self.request.retries)
            logger.warning("Transient Graph error %d — retry in %ds",
                           e.status_code, delay)
            raise self.retry(countdown=delay, exc=e)
        logger.error("Non-retryable Graph error: %s", e)
        return {"status": "failed", "error": str(e)}

    except Exception as e:
        logger.exception("Failed to deliver mention Teams notification")
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()


# ════════════════════════════════════════════════════════════════
# IN-APP DELIVERY
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="mentions.deliver_inapp")
def deliver_mention_inapp(self, mention_id: str) -> dict:
    """
    Create an in-app notification for a mention.

    Note: MentionService.parse_mentions already creates the in-app
    notification synchronously. This task is for cases where the
    notification needs to be (re-)created asynchronously.
    """
    session = _get_session()
    try:
        from src.models.mention_models import Mention
        from src.models.notification import Notification
        from src.models.user_models import User

        mention = session.query(Mention).get(mention_id)
        if not mention:
            return {"status": "skipped", "reason": "mention_not_found"}

        if mention.notification_id:
            return {"status": "skipped", "reason": "notification_exists"}

        mentioner = session.query(User).get(mention.mentioner_id)
        mentioner_name = mentioner.full_name if mentioner else "Someone"

        notification = Notification(
            notification_type="in_app",
            severity="info",
            event_type="mention",
            recipients={"user_ids": [mention.mentioned_user_id]},
            title="New @mention",
            message=(
                f"{mentioner_name} mentioned you in "
                f"{mention.source_module}/{mention.source_entity_type}"
            ),
            action_url=mention.deep_link_url,
            created_by=mention.mentioner_id,
        )
        session.add(notification)
        session.flush()

        mention.notification_id = notification.id
        session.commit()

        return {"status": "created", "notification_id": notification.id}

    except Exception as e:
        session.rollback()
        logger.exception("Failed to create in-app mention notification")
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()


# ════════════════════════════════════════════════════════════════
# GROUP MENTION EXPANSION
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="mentions.expand_group")
def expand_group_mention(
    self,
    group_token: str,
    current_user_id: str,
    source_module: str,
    source_entity_type: str,
    source_entity_id: str = None,
    source_field: str = None,
    project_id: str = None,
    text_excerpt: str = "",
) -> dict:
    """
    Expand a group token (@all, @team, @admins, @signers) into
    individual mention records.
    """
    session = _get_session()
    try:
        from services.mention_service import MentionService
        from services.mention_deeplink_service import MentionDeepLinkService
        from src.models.mention_models import Mention

        svc = MentionService(session)
        users = svc._expand_group_token(group_token, project_id)

        deep_link_svc = MentionDeepLinkService()
        deep_link = deep_link_svc.generate_link(
            source_module=source_module,
            source_entity_type=source_entity_type,
            project_id=project_id,
            entity_id=source_entity_id,
            field_id=source_field,
        )

        created = 0
        for user in users:
            if str(user.id) == current_user_id:
                continue  # skip self

            mention = Mention(
                mentioner_id=current_user_id,
                mentioned_user_id=str(user.id),
                source_module=source_module,
                source_entity_type=source_entity_type,
                source_entity_id=source_entity_id,
                source_field=source_field,
                text_excerpt=text_excerpt[:500] if text_excerpt else None,
                deep_link_url=deep_link,
            )
            session.add(mention)
            created += 1

        session.commit()

        logger.info("Expanded @%s to %d users", group_token, created)
        return {"status": "completed", "group_token": group_token,
                "users_expanded": created}

    except Exception as e:
        session.rollback()
        logger.exception("Failed to expand group mention @%s", group_token)
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()


# ════════════════════════════════════════════════════════════════
# READ STATUS SYNC
# ════════════════════════════════════════════════════════════════

@celery_app.task(bind=True, name="mentions.sync_read_status")
def sync_mention_read_status(
    self, mention_id: str, is_read: bool = True
) -> dict:
    """
    Bidirectional sync of mention read state.

    Called when a user reads a mention in DataForge or interacts
    with a Teams adaptive card action.
    """
    session = _get_session()
    try:
        from src.models.mention_models import Mention

        mention = session.query(Mention).get(mention_id)
        if not mention:
            return {"status": "skipped", "reason": "mention_not_found"}

        if mention.is_read == is_read:
            return {"status": "no_change"}

        from datetime import datetime, timezone
        mention.is_read = is_read
        mention.read_at = datetime.now(timezone.utc) if is_read else None
        session.commit()

        return {"status": "synced", "is_read": is_read}

    except Exception as e:
        session.rollback()
        logger.exception("Failed to sync mention read status")
        return {"status": "failed", "error": str(e)}

    finally:
        session.close()
