"""
Teams Notification Service — Adaptive Card builder and delivery router.

Builds event-specific Adaptive Cards for Teams delivery and determines
whether to send to a personal chat, project channel, or alert channel.

Instance pattern: TeamsNotificationService(db).method(...)
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from src.models.notification import Notification, NotificationPreferences
from src.models.teams_models import TeamsChannelMapping
from src.models.user_models import User
from services.teams_service import TeamsService, GraphAPIError

logger = logging.getLogger(__name__)

# Base URL for deep links (frontend)
DATAFORGE_BASE_URL = "http://localhost:3001"


class TeamsNotificationService:
    """Builds Adaptive Cards and delivers notifications to Teams."""

    def __init__(self, db: Session):
        self.db = db
        self._teams = TeamsService(db)

    # ════════════════════════════════════════════════════════════════
    # PUBLIC: DELIVER
    # ════════════════════════════════════════════════════════════════

    def deliver_to_teams(
        self,
        notification: Notification,
        user: User,
    ) -> Optional[str]:
        """
        Build an Adaptive Card and deliver to the appropriate Teams target.

        Returns the Graph message ID on success, None on skip/failure.
        """
        if not user.ms_teams_user_id:
            logger.warning(
                "User %s has no ms_teams_user_id — skipping Teams delivery",
                user.username,
            )
            return None

        card = self.build_adaptive_card(notification)
        if card is None:
            logger.warning(
                "No card template for event_type=%s — skipping",
                notification.event_type,
            )
            return None

        target = self.resolve_delivery_target(notification, user)
        if target is None:
            logger.info(
                "No Teams delivery target resolved for notification %s",
                notification.id,
            )
            return None

        try:
            if target["type"] == "channel":
                result = self._teams.send_channel_message(
                    team_id=target["team_id"],
                    channel_id=target["channel_id"],
                    adaptive_card=card,
                )
            elif target["type"] == "personal":
                result = self._teams.send_personal_message(
                    user_id=user.ms_teams_user_id,
                    adaptive_card=card,
                )
            else:
                return None

            message_id = result.get("id")
            logger.info(
                "Teams notification delivered: notification=%s, target=%s, msg=%s",
                notification.id, target["type"], message_id,
            )
            return message_id

        except GraphAPIError as e:
            logger.error(
                "Teams delivery failed for notification %s: %s",
                notification.id, e.message,
            )
            return None

    # ════════════════════════════════════════════════════════════════
    # DELIVERY TARGET RESOLUTION
    # ════════════════════════════════════════════════════════════════

    def resolve_delivery_target(
        self,
        notification: Notification,
        user: User,
    ) -> Optional[dict]:
        """
        Determine where to send: personal chat, project channel, or alert channel.

        Priority:
        1. If notification has project_id → look up channel mapping
        2. If user prefers personal chat → send 1:1
        3. Fallback to default alert channel
        """
        # 1. Project channel
        if notification.project_id:
            mapping = (
                self.db.query(TeamsChannelMapping)
                .filter(
                    TeamsChannelMapping.project_id == notification.project_id,
                    TeamsChannelMapping.channel_type == "project",
                    TeamsChannelMapping.is_active == True,
                )
                .first()
            )
            if mapping:
                return {
                    "type": "channel",
                    "team_id": mapping.teams_team_id,
                    "channel_id": mapping.teams_channel_id,
                }

        # 2. Personal chat (check user preferences)
        prefs = (
            self.db.query(NotificationPreferences)
            .filter(NotificationPreferences.user_id == str(user.id))
            .first()
        )
        if prefs and prefs.teams_personal_chat and user.ms_teams_user_id:
            return {"type": "personal", "user_id": user.ms_teams_user_id}

        # 3. Default: personal chat if user has Teams ID
        if user.ms_teams_user_id:
            return {"type": "personal", "user_id": user.ms_teams_user_id}

        return None

    # ════════════════════════════════════════════════════════════════
    # ADAPTIVE CARD BUILDER — routes to event-specific builders
    # ════════════════════════════════════════════════════════════════

    def build_adaptive_card(self, notification: Notification) -> Optional[dict]:
        """Route to the correct card builder based on event_type."""
        builders = {
            "SIGN_OFF_REQUESTED": self._card_sign_off_request,
            "SIGN_OFF_APPROVED": self._card_sign_off_request,
            "SIGN_OFF_REJECTED": self._card_sign_off_request,
            "DECISION_CREATED": self._card_governance_approval,
            "DECISION_APPROVED": self._card_governance_approval,
            "DECISION_REJECTED": self._card_governance_approval,
            "FILE_UPLOADED": self._card_file_processing,
            "FILE_PROCESSING_COMPLETE": self._card_file_processing,
            "FILE_PROCESSING_FAILED": self._card_file_processing,
            "LOAD_COMPLETED": self._card_load_job_status,
            "LOAD_FAILED": self._card_load_job_status,
            "PROJECT_CANCELLED": self._card_project_cancellation,
            "mention": self._card_mention,
            "shoutout": self._card_shoutout,
        }

        builder = builders.get(notification.event_type)
        if builder:
            return builder(notification)

        # Fallback: generic card
        return self._card_generic(notification)

    # ════════════════════════════════════════════════════════════════
    # CARD TEMPLATES
    # ════════════════════════════════════════════════════════════════

    def _card_governance_approval(self, n: Notification) -> dict:
        return self._wrap_card(
            title=n.title or "Governance Decision",
            subtitle=n.event_type.replace("_", " ").title(),
            facts=[
                {"title": "Project", "value": str(n.project_id or "—")},
                {"title": "Priority", "value": n.priority},
            ],
            message=n.message,
            action_url=n.action_url,
            accent_color=self._severity_color(n.severity),
        )

    def _card_file_processing(self, n: Notification) -> dict:
        return self._wrap_card(
            title=n.title or "File Processing",
            subtitle=n.event_type.replace("_", " ").title(),
            facts=[
                {"title": "Status", "value": n.severity},
            ],
            message=n.message,
            action_url=n.action_url,
            accent_color=self._severity_color(n.severity),
        )

    def _card_sign_off_request(self, n: Notification) -> dict:
        return self._wrap_card(
            title=n.title or "Sign-Off",
            subtitle=n.event_type.replace("_", " ").title(),
            facts=[
                {"title": "Project", "value": str(n.project_id or "—")},
                {"title": "Priority", "value": n.priority},
            ],
            message=n.message,
            action_url=n.action_url,
            accent_color=self._severity_color(n.severity),
        )

    def _card_load_job_status(self, n: Notification) -> dict:
        return self._wrap_card(
            title=n.title or "Oracle Load Job",
            subtitle=n.event_type.replace("_", " ").title(),
            facts=[
                {"title": "Status", "value": n.severity},
            ],
            message=n.message,
            action_url=n.action_url,
            accent_color=self._severity_color(n.severity),
        )

    def _card_project_cancellation(self, n: Notification) -> dict:
        return self._wrap_card(
            title=n.title or "Project Cancellation",
            subtitle="Project Cancelled",
            facts=[
                {"title": "Project", "value": str(n.project_id or "—")},
            ],
            message=n.message,
            action_url=n.action_url,
            accent_color="attention",
        )

    def _card_generic(self, n: Notification) -> dict:
        return self._wrap_card(
            title=n.title or "DataForge AI Notification",
            subtitle=n.event_type.replace("_", " ").title(),
            facts=[],
            message=n.message,
            action_url=n.action_url,
            accent_color=self._severity_color(n.severity),
        )

    # ════════════════════════════════════════════════════════════════
    # MENTION & SHOUTOUT CARDS (called from outside with extra data)
    # ════════════════════════════════════════════════════════════════

    def _card_mention(self, n: Notification) -> dict:
        """Mention card — uses notification fields for context."""
        return self._wrap_card(
            title="You were mentioned",
            subtitle=f"in {n.event_type}",
            facts=[
                {"title": "By", "value": n.created_by or "someone"},
                {"title": "Module", "value": n.event_type},
            ],
            message=n.message,
            action_url=n.action_url,
            accent_color="accent",
        )

    def build_mention_card(
        self,
        mentioner_name: str,
        source_module: str,
        source_description: str,
        project_name: str,
        text_excerpt: str,
        deep_link_url: str,
        mentioner_avatar: Optional[str] = None,
    ) -> dict:
        """Build an @mention Adaptive Card with full context."""
        card: dict = {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.5",
            "body": [
                {
                    "type": "ColumnSet",
                    "columns": [
                        {
                            "type": "Column",
                            "width": "auto",
                            "items": [
                                {
                                    "type": "Image",
                                    "url": mentioner_avatar or "",
                                    "size": "Small",
                                    "style": "Person",
                                }
                            ],
                        },
                        {
                            "type": "Column",
                            "width": "stretch",
                            "items": [
                                {
                                    "type": "TextBlock",
                                    "text": f"{mentioner_name} mentioned you",
                                    "weight": "Bolder",
                                },
                                {
                                    "type": "TextBlock",
                                    "text": datetime.now(timezone.utc).strftime(
                                        "%Y-%m-%d %H:%M UTC"
                                    ),
                                    "isSubtle": True,
                                    "size": "Small",
                                },
                            ],
                        },
                    ],
                },
                {
                    "type": "FactSet",
                    "facts": [
                        {"title": "Module", "value": source_module},
                        {"title": "Context", "value": source_description},
                        {"title": "Project", "value": project_name},
                    ],
                },
                {
                    "type": "TextBlock",
                    "text": text_excerpt,
                    "wrap": True,
                    "isSubtle": True,
                },
            ],
            "actions": [
                {
                    "type": "Action.OpenUrl",
                    "title": "View in DataForge",
                    "url": deep_link_url,
                },
            ],
        }
        return card

    def build_shoutout_card(
        self,
        sender_name: str,
        recipient_name: str,
        message: str,
        category: str,
        project_name: Optional[str] = None,
        sender_avatar: Optional[str] = None,
    ) -> dict:
        """Build a Shoutout Adaptive Card."""
        facts = [
            {"title": "Category", "value": category.title()},
        ]
        if project_name:
            facts.append({"title": "Project", "value": project_name})

        return self._wrap_card(
            title=f"Shoutout from {sender_name}",
            subtitle=f"To: {recipient_name}",
            facts=facts,
            message=message,
            action_url=f"{DATAFORGE_BASE_URL}/shoutouts",
            accent_color="good",
        )

    def _card_shoutout(self, n: Notification) -> dict:
        return self._wrap_card(
            title="Shoutout Received!",
            subtitle=n.event_type,
            facts=[],
            message=n.message,
            action_url=n.action_url or f"{DATAFORGE_BASE_URL}/shoutouts",
            accent_color="good",
        )

    # ════════════════════════════════════════════════════════════════
    # CARD WRAPPER
    # ════════════════════════════════════════════════════════════════

    @staticmethod
    def _wrap_card(
        title: str,
        subtitle: str,
        facts: list[dict],
        message: str,
        action_url: Optional[str] = None,
        accent_color: str = "default",
    ) -> dict:
        """Build a standardized Adaptive Card shell."""
        body: list[dict] = [
            {
                "type": "TextBlock",
                "text": title,
                "weight": "Bolder",
                "size": "Medium",
                "color": accent_color,
            },
            {
                "type": "TextBlock",
                "text": subtitle,
                "isSubtle": True,
                "spacing": "None",
            },
        ]

        if facts:
            body.append({"type": "FactSet", "facts": facts})

        body.append({
            "type": "TextBlock",
            "text": message,
            "wrap": True,
        })

        actions = []
        if action_url:
            url = action_url
            if not url.startswith("http"):
                url = f"{DATAFORGE_BASE_URL}{url}"
            actions.append({
                "type": "Action.OpenUrl",
                "title": "View in DataForge",
                "url": url,
            })

        card: dict = {
            "type": "AdaptiveCard",
            "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.5",
            "body": body,
        }
        if actions:
            card["actions"] = actions

        return card

    @staticmethod
    def _severity_color(severity: str) -> str:
        """Map notification severity to Adaptive Card color."""
        return {
            "info": "accent",
            "success": "good",
            "warning": "warning",
            "error": "attention",
        }.get(severity, "default")
