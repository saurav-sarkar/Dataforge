"""
Shoutout Service — team recognition CRUD, reactions, and leaderboard.

Handles the full lifecycle of shoutout/recognition messages:
  - CRUD (create, list, get, delete)
  - Reactions (toggle like, increment counter)
  - Pin/unpin (PM/admin only)
  - Leaderboard (aggregate by recipient over time periods)
  - Teams webhook (incoming shoutout from Teams bot command)
  - Automatic @mention parsing in shoutout messages

Instance pattern: ShoutoutService(db).method(...)
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import and_, func
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from src.models.shoutout_models import Shoutout, ShoutoutReaction
from src.models.user_models import User
from src.models.platform_models import Project

logger = logging.getLogger(__name__)


class ShoutoutService:
    """Team recognition / shoutout manager."""

    def __init__(self, db: Session):
        self.db = db

    # ════════════════════════════════════════════════════════════════
    # CREATE
    # ════════════════════════════════════════════════════════════════

    def create_shoutout(
        self, data: dict, current_user_id: str
    ) -> Shoutout:
        """
        Create a new shoutout, parse @mentions in message,
        dispatch notifications, and queue Teams cross-post.
        """
        # Validate recipient exists
        recipient = self.db.query(User).get(data["recipient_id"])
        if not recipient:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recipient user not found",
            )

        # Prevent self-shoutout
        if str(data["recipient_id"]) == str(current_user_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot send a shoutout to yourself",
            )

        shoutout = Shoutout(
            sender_id=current_user_id,
            recipient_id=data["recipient_id"],
            message=data["message"],
            category=data.get("category", "teamwork"),
            project_id=data.get("project_id"),
            wave_id=data.get("wave_id"),
            visibility=data.get("visibility", "public"),
            source="dataforge",
        )
        self.db.add(shoutout)
        self.db.flush()

        # Parse @mentions in the shoutout message
        mention_result = self._parse_shoutout_mentions(
            shoutout, current_user_id)
        if mention_result:
            shoutout.message_mentions = {
                "tokens": mention_result.get("tokens", []),
                "resolved_count": mention_result.get("resolved_count", 0),
            }

        # Queue Teams cross-post (async via Celery)
        self._queue_teams_crosspost(shoutout.id)

        self.db.flush()
        logger.info("Created shoutout %s from %s to %s",
                     shoutout.id, current_user_id, data["recipient_id"])
        return shoutout

    # ════════════════════════════════════════════════════════════════
    # LIST
    # ════════════════════════════════════════════════════════════════

    def list_shoutouts(
        self,
        project_id: Optional[str] = None,
        sender_id: Optional[str] = None,
        recipient_id: Optional[str] = None,
        category: Optional[str] = None,
        visibility: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
        current_user_id: Optional[str] = None,
    ) -> dict:
        """Paginated list of shoutouts with optional filters."""
        query = self.db.query(Shoutout)

        if project_id:
            query = query.filter(Shoutout.project_id == project_id)
        if sender_id:
            query = query.filter(Shoutout.sender_id == sender_id)
        if recipient_id:
            query = query.filter(Shoutout.recipient_id == recipient_id)
        if category:
            query = query.filter(Shoutout.category == category)
        if visibility:
            query = query.filter(Shoutout.visibility == visibility)

        total = query.count()
        shoutouts = (
            query
            .order_by(Shoutout.is_pinned.desc(), Shoutout.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

        items = [
            self._to_response(s, current_user_id) for s in shoutouts
        ]

        return {"items": items, "total": total, "skip": skip, "limit": limit}

    # ════════════════════════════════════════════════════════════════
    # GET SINGLE
    # ════════════════════════════════════════════════════════════════

    def get_shoutout(
        self, shoutout_id: str, current_user_id: Optional[str] = None
    ) -> dict:
        """Get a single shoutout with reactions."""
        shoutout = self.db.query(Shoutout).get(shoutout_id)
        if not shoutout:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shoutout not found",
            )
        return self._to_response(shoutout, current_user_id)

    # ════════════════════════════════════════════════════════════════
    # REACTIONS
    # ════════════════════════════════════════════════════════════════

    def add_reaction(
        self, shoutout_id: str, user_id: str, reaction_type: str = "like"
    ) -> dict:
        """
        Toggle a reaction: add if not present, remove if already reacted.

        Returns {action: 'added'|'removed', reaction_count: int}.
        """
        shoutout = self.db.query(Shoutout).get(shoutout_id)
        if not shoutout:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shoutout not found",
            )

        existing = (
            self.db.query(ShoutoutReaction)
            .filter(
                ShoutoutReaction.shoutout_id == shoutout_id,
                ShoutoutReaction.user_id == user_id,
            )
            .first()
        )

        if existing:
            # Remove reaction (toggle off)
            self.db.delete(existing)
            shoutout.reaction_count = max(0, shoutout.reaction_count - 1)
            action = "removed"
        else:
            # Add reaction
            reaction = ShoutoutReaction(
                shoutout_id=shoutout_id,
                user_id=user_id,
                reaction_type=reaction_type,
            )
            self.db.add(reaction)
            shoutout.reaction_count = shoutout.reaction_count + 1
            action = "added"

        self.db.flush()
        return {"action": action, "reaction_count": shoutout.reaction_count}

    # ════════════════════════════════════════════════════════════════
    # PIN / UNPIN
    # ════════════════════════════════════════════════════════════════

    def toggle_pin(self, shoutout_id: str, user_id: str) -> dict:
        """
        Pin or unpin a shoutout.

        Only the sender, project managers, or superusers can pin.
        """
        shoutout = self.db.query(Shoutout).get(shoutout_id)
        if not shoutout:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shoutout not found",
            )

        user = self.db.query(User).get(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Authorization: sender, superuser
        if str(shoutout.sender_id) != str(user_id) and not user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the sender or an admin can pin/unpin",
            )

        shoutout.is_pinned = not shoutout.is_pinned
        self.db.flush()

        return {
            "shoutout_id": shoutout_id,
            "is_pinned": shoutout.is_pinned,
        }

    # ════════════════════════════════════════════════════════════════
    # DELETE (SOFT)
    # ════════════════════════════════════════════════════════════════

    def delete_shoutout(self, shoutout_id: str, user_id: str) -> None:
        """
        Delete a shoutout. Only sender or superuser can delete.

        Hard-deletes the record (cascades to reactions).
        """
        shoutout = self.db.query(Shoutout).get(shoutout_id)
        if not shoutout:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shoutout not found",
            )

        user = self.db.query(User).get(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        if str(shoutout.sender_id) != str(user_id) and not user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the sender or an admin can delete",
            )

        self.db.delete(shoutout)
        self.db.flush()
        logger.info("Deleted shoutout %s by user %s", shoutout_id, user_id)

    # ════════════════════════════════════════════════════════════════
    # LEADERBOARD
    # ════════════════════════════════════════════════════════════════

    def get_leaderboard(
        self,
        project_id: Optional[str] = None,
        period: str = "month",
        limit: int = 10,
    ) -> dict:
        """
        Aggregate shoutout counts by recipient, ranked.

        Periods: 'week', 'month', 'all_time'.
        """
        query = self.db.query(
            Shoutout.recipient_id,
            func.count(Shoutout.id).label("shoutout_count"),
            func.sum(Shoutout.reaction_count).label("reaction_count"),
        )

        if project_id:
            query = query.filter(Shoutout.project_id == project_id)

        # Time filter
        now = datetime.now(timezone.utc)
        if period == "week":
            cutoff = now - timedelta(days=7)
            query = query.filter(Shoutout.created_at >= cutoff)
        elif period == "month":
            cutoff = now - timedelta(days=30)
            query = query.filter(Shoutout.created_at >= cutoff)
        # else: all_time — no filter

        rows = (
            query
            .group_by(Shoutout.recipient_id)
            .order_by(func.count(Shoutout.id).desc())
            .limit(limit)
            .all()
        )

        entries = []
        for recipient_id, shoutout_count, reaction_count in rows:
            user = self.db.query(User).get(recipient_id)
            if user:
                entries.append({
                    "user_id": str(user.id),
                    "username": user.username,
                    "full_name": user.full_name,
                    "avatar_url": user.avatar_url,
                    "shoutout_count": shoutout_count,
                    "reaction_count": int(reaction_count or 0),
                })

        return {"period": period, "entries": entries}

    # ════════════════════════════════════════════════════════════════
    # TEAMS WEBHOOK (incoming from bot command)
    # ════════════════════════════════════════════════════════════════

    def handle_teams_webhook(self, payload: dict) -> Shoutout:
        """
        Process an incoming shoutout from Teams bot /shoutout command.

        Resolves Teams user IDs to DataForge users, creates shoutout.
        """
        sender = (
            self.db.query(User)
            .filter(User.ms_teams_user_id == payload["teams_user_id"])
            .first()
        )
        if not sender:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sender not found in DataForge (Teams ID not linked)",
            )

        recipient = (
            self.db.query(User)
            .filter(
                User.ms_teams_user_id == payload["recipient_teams_user_id"])
            .first()
        )
        if not recipient:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recipient not found in DataForge (Teams ID not linked)",
            )

        shoutout = Shoutout(
            sender_id=str(sender.id),
            recipient_id=str(recipient.id),
            message=payload["message"],
            category=payload.get("category", "teamwork"),
            visibility="public",
            source="teams",
            teams_message_id=payload.get("teams_message_id"),
        )
        self.db.add(shoutout)
        self.db.flush()

        logger.info("Created shoutout from Teams webhook: %s → %s",
                     sender.username, recipient.username)
        return shoutout

    # ════════════════════════════════════════════════════════════════
    # INTERNAL HELPERS
    # ════════════════════════════════════════════════════════════════

    def _to_response(
        self, shoutout: Shoutout, current_user_id: Optional[str] = None
    ) -> dict:
        """Build a response dict with sender/recipient info."""
        sender = self.db.query(User).get(shoutout.sender_id)
        recipient = self.db.query(User).get(shoutout.recipient_id)

        # Check if current user has reacted
        user_has_reacted = False
        if current_user_id:
            user_has_reacted = (
                self.db.query(ShoutoutReaction)
                .filter(
                    ShoutoutReaction.shoutout_id == shoutout.id,
                    ShoutoutReaction.user_id == current_user_id,
                )
                .first()
            ) is not None

        return {
            "id": shoutout.id,
            "sender_id": shoutout.sender_id,
            "sender_username": sender.username if sender else None,
            "sender_full_name": sender.full_name if sender else None,
            "sender_avatar_url": sender.avatar_url if sender else None,
            "recipient_id": shoutout.recipient_id,
            "recipient_username": recipient.username if recipient else None,
            "recipient_full_name": recipient.full_name if recipient else None,
            "recipient_avatar_url": recipient.avatar_url if recipient else None,
            "message": shoutout.message,
            "message_mentions": shoutout.message_mentions,
            "category": shoutout.category,
            "project_id": shoutout.project_id,
            "wave_id": shoutout.wave_id,
            "visibility": shoutout.visibility,
            "source": shoutout.source,
            "reaction_count": shoutout.reaction_count,
            "is_pinned": shoutout.is_pinned,
            "created_at": shoutout.created_at,
            "user_has_reacted": user_has_reacted,
        }

    def _parse_shoutout_mentions(
        self, shoutout: Shoutout, current_user_id: str
    ) -> Optional[dict]:
        """Parse @mentions in shoutout message text."""
        from services.mention_service import MentionService

        try:
            svc = MentionService(self.db)
            return svc.parse_mentions(
                text_body=shoutout.message,
                current_user_id=current_user_id,
                source_module="shoutouts",
                source_entity_type="shoutout",
                source_entity_id=shoutout.id,
                source_field="message",
                project_id=shoutout.project_id,
            )
        except Exception as e:
            logger.warning("Failed to parse mentions in shoutout %s: %s",
                           shoutout.id, e)
            return None

    def _queue_teams_crosspost(self, shoutout_id: str) -> None:
        """Queue async Teams cross-post via Celery (best-effort)."""
        try:
            from src.workers.tasks.teams_tasks import (
                crosspost_shoutout_to_teams,
            )
            crosspost_shoutout_to_teams.delay(shoutout_id)
        except Exception as e:
            logger.debug("Teams crosspost task not queued: %s", e)
