"""
Mention Service — platform-wide @mention parsing, resolution, and tracking.

Handles @mention parsing across all DataForge text surfaces (comments, notes,
status updates, governance decisions, shoutout messages, etc.).

Features:
  - Regex-based token extraction
  - Batch user resolution (mention_handle → user)
  - Group token expansion (@all, @team, @admins, @signers)
  - Trigram fuzzy autocomplete (pg_trgm)
  - Read tracking with badge counts
  - Notification dispatch for in-app + Teams channels

Instance pattern: MentionService(db).method(...)
"""

import logging
import re
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import and_, func, text
from sqlalchemy.orm import Session

from src.models.mention_models import Mention
from src.models.notification import Notification, NotificationPreferences
from src.models.user_models import User, UserRole

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════════
# CONSTANTS
# ════════════════════════════════════════════════════════════════

# Matches @handle tokens (2–100 chars, alphanumeric + dots/underscores/hyphens)
MENTION_PATTERN = re.compile(
    r"@([a-zA-Z0-9][a-zA-Z0-9._-]{0,98}[a-zA-Z0-9])")

# Special group tokens that expand to multiple users
GROUP_TOKENS = {"all", "team", "admins", "signers"}

EXCERPT_RADIUS = 100  # chars before/after mention for context


class MentionService:
    """Core @mention parser, resolver, and tracker."""

    def __init__(self, db: Session):
        self.db = db

    # ════════════════════════════════════════════════════════════════
    # MAIN ENTRY — PARSE MENTIONS
    # ════════════════════════════════════════════════════════════════

    def parse_mentions(
        self,
        text_body: str,
        current_user_id: str,
        source_module: str,
        source_entity_type: str,
        source_entity_id: Optional[str] = None,
        source_field: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> dict:
        """
        Main entry point: extract @tokens from text, resolve to users,
        create mention records, dispatch notifications.

        Returns {tokens, resolved_count, unresolved_count, mention_ids}.
        """
        raw_tokens = self._extract_tokens(text_body)
        if not raw_tokens:
            return {
                "tokens": [],
                "resolved_count": 0,
                "unresolved_count": 0,
                "mention_ids": [],
            }

        # Separate group tokens from individual tokens
        group_tokens = []
        individual_tokens = []
        for token_info in raw_tokens:
            if token_info["token"].lower() in GROUP_TOKENS:
                group_tokens.append(token_info)
            else:
                individual_tokens.append(token_info)

        # Resolve individual tokens to users
        resolved = self._resolve_tokens(individual_tokens)

        # Expand group tokens
        for gt in group_tokens:
            expanded = self._expand_group_token(
                gt["token"].lower(), project_id)
            for user in expanded:
                resolved.append({
                    **gt,
                    "user_id": str(user.id),
                    "username": user.username,
                    "full_name": user.full_name,
                    "resolved": True,
                    "is_group": True,
                })

        # Deduplicate and remove self-mentions
        resolved = self._deduplicate(resolved, current_user_id)

        # Build deep link
        from services.mention_deeplink_service import MentionDeepLinkService
        deep_link_svc = MentionDeepLinkService()

        # Create mention records
        mention_ids = []
        for item in resolved:
            if not item.get("resolved"):
                continue

            excerpt = self._generate_excerpt(
                text_body, item.get("offset", 0), item.get("length", 0))

            deep_link = deep_link_svc.generate_link(
                source_module=source_module,
                source_entity_type=source_entity_type,
                project_id=project_id,
                entity_id=source_entity_id,
                field_id=source_field,
            )

            mention = Mention(
                mentioner_id=current_user_id,
                mentioned_user_id=item["user_id"],
                source_module=source_module,
                source_entity_type=source_entity_type,
                source_entity_id=source_entity_id,
                source_field=source_field,
                text_excerpt=excerpt,
                mention_offset=item.get("offset"),
                mention_length=item.get("length"),
                deep_link_url=deep_link,
            )
            self.db.add(mention)
            self.db.flush()
            mention_ids.append(mention.id)

            # Create in-app notification
            self._create_mention_notification(
                mention, current_user_id, project_id)

        self.db.flush()

        resolved_count = sum(1 for r in resolved if r.get("resolved"))
        unresolved_count = len(raw_tokens) - resolved_count

        return {
            "tokens": resolved,
            "resolved_count": resolved_count,
            "unresolved_count": unresolved_count,
            "mention_ids": mention_ids,
        }

    # ════════════════════════════════════════════════════════════════
    # TOKEN EXTRACTION
    # ════════════════════════════════════════════════════════════════

    def _extract_tokens(self, text_body: str) -> list[dict]:
        """
        Extract @mention tokens from text using regex.

        Returns list of {token, offset, length}.
        """
        results = []
        for match in MENTION_PATTERN.finditer(text_body):
            results.append({
                "token": match.group(1),
                "offset": match.start(),
                "length": len(match.group(0)),
                "resolved": False,
            })
        return results

    # ════════════════════════════════════════════════════════════════
    # TOKEN RESOLUTION
    # ════════════════════════════════════════════════════════════════

    def _resolve_tokens(self, tokens: list[dict]) -> list[dict]:
        """
        Batch-resolve tokens to users by mention_handle or username.
        """
        if not tokens:
            return []

        handles = [t["token"].lower() for t in tokens]

        # Query all matching users in one shot
        users = (
            self.db.query(User)
            .filter(
                User.is_active == True,
                func.lower(
                    func.coalesce(User.mention_handle, User.username)
                ).in_(handles)
            )
            .all()
        )

        # Build lookup: lower(handle_or_username) → user
        user_map = {}
        for u in users:
            key = (u.mention_handle or u.username).lower()
            user_map[key] = u

        results = []
        for t in tokens:
            key = t["token"].lower()
            user = user_map.get(key)
            results.append({
                **t,
                "user_id": str(user.id) if user else None,
                "username": user.username if user else None,
                "full_name": user.full_name if user else None,
                "resolved": user is not None,
                "is_group": False,
            })

        return results

    # ════════════════════════════════════════════════════════════════
    # GROUP TOKEN EXPANSION
    # ════════════════════════════════════════════════════════════════

    def _expand_group_token(
        self, token: str, project_id: Optional[str] = None
    ) -> list[User]:
        """
        Expand special group tokens to user lists:
          @all     → all active project members
          @team    → wave-assigned members (falls back to project)
          @admins  → superusers
          @signers → users with sign-off authority
        """
        if token == "all" and project_id:
            return (
                self.db.query(User)
                .join(UserRole, UserRole.user_id == User.id)
                .filter(
                    UserRole.project_id == project_id,
                    User.is_active == True,
                    UserRole.valid_until.is_(None),
                )
                .all()
            )

        if token == "team" and project_id:
            # Same as @all for now — scope to wave when wave_id available
            return (
                self.db.query(User)
                .join(UserRole, UserRole.user_id == User.id)
                .filter(
                    UserRole.project_id == project_id,
                    User.is_active == True,
                    UserRole.valid_until.is_(None),
                )
                .all()
            )

        if token == "admins":
            return (
                self.db.query(User)
                .filter(User.is_superuser == True, User.is_active == True)
                .all()
            )

        if token == "signers":
            from src.models.user_models import Role
            return (
                self.db.query(User)
                .join(UserRole, UserRole.user_id == User.id)
                .join(Role, Role.id == UserRole.role_id)
                .filter(
                    Role.can_sign_off == True,
                    User.is_active == True,
                    UserRole.valid_until.is_(None),
                )
                .all()
            )

        return []

    # ════════════════════════════════════════════════════════════════
    # DEDUPLICATION
    # ════════════════════════════════════════════════════════════════

    def _deduplicate(
        self, mentions: list[dict], current_user_id: str
    ) -> list[dict]:
        """Remove duplicates and self-mentions."""
        seen: set[str] = set()
        result = []
        for m in mentions:
            uid = m.get("user_id")
            if not uid:
                result.append(m)  # keep unresolved for reporting
                continue
            if uid == current_user_id:
                continue  # skip self-mentions
            if uid in seen:
                continue
            seen.add(uid)
            result.append(m)
        return result

    # ════════════════════════════════════════════════════════════════
    # EXCERPT GENERATION
    # ════════════════════════════════════════════════════════════════

    def _generate_excerpt(
        self, text_body: str, offset: int, length: int
    ) -> str:
        """Extract ±100 chars around the mention for context."""
        start = max(0, offset - EXCERPT_RADIUS)
        end = min(len(text_body), offset + length + EXCERPT_RADIUS)
        excerpt = text_body[start:end].strip()
        if start > 0:
            excerpt = "..." + excerpt
        if end < len(text_body):
            excerpt = excerpt + "..."
        return excerpt[:500]

    # ════════════════════════════════════════════════════════════════
    # NOTIFICATION DISPATCH
    # ════════════════════════════════════════════════════════════════

    def _create_mention_notification(
        self,
        mention: Mention,
        mentioner_id: str,
        project_id: Optional[str] = None,
    ) -> None:
        """Create an in-app notification for a mention."""
        mentioner = self.db.query(User).get(mentioner_id)
        mentioner_name = mentioner.full_name if mentioner else "Someone"

        notification = Notification(
            notification_type="in_app",
            severity="info",
            event_type="mention",
            project_id=project_id,
            recipients={"user_ids": [mention.mentioned_user_id]},
            title="New @mention",
            message=(
                f"{mentioner_name} mentioned you in "
                f"{mention.source_module}/{mention.source_entity_type}"
            ),
            action_url=mention.deep_link_url,
            created_by=mentioner_id,
        )
        self.db.add(notification)
        self.db.flush()

        # Link mention to notification
        mention.notification_id = notification.id

    # ════════════════════════════════════════════════════════════════
    # AUTOCOMPLETE (TRIGRAM FUZZY SEARCH)
    # ════════════════════════════════════════════════════════════════

    def autocomplete(
        self,
        query: str,
        project_id: Optional[str] = None,
        limit: int = 10,
    ) -> list[dict]:
        """
        Fuzzy autocomplete using pg_trgm similarity.

        Boosts project members to the top when project_id is provided.
        """
        sql = text("""
            SELECT
                u.id::text         AS user_id,
                u.username,
                u.full_name,
                u.mention_handle,
                u.avatar_url,
                u.department,
                u.ms_presence_status,
                GREATEST(
                    similarity(u.username, :query),
                    similarity(u.full_name, :query),
                    similarity(COALESCE(u.mention_handle, ''), :query)
                ) AS score,
                CASE
                    WHEN :project_id IS NOT NULL
                         AND u.id IN (
                             SELECT ur.user_id FROM user_roles ur
                             WHERE ur.project_id = CAST(:project_id AS uuid)
                               AND ur.valid_until IS NULL
                         )
                    THEN 0 ELSE 1
                END AS member_rank
            FROM users u
            WHERE u.is_active = true
              AND (
                  u.username %% :query
                  OR u.full_name %% :query
                  OR u.mention_handle %% :query
              )
            ORDER BY member_rank, score DESC
            LIMIT :limit
        """)

        rows = self.db.execute(sql, {
            "query": query,
            "project_id": project_id,
            "limit": limit,
        }).fetchall()

        return [
            {
                "user_id": row.user_id,
                "username": row.username,
                "full_name": row.full_name,
                "mention_handle": row.mention_handle,
                "avatar_url": row.avatar_url,
                "department": row.department,
                "ms_presence_status": row.ms_presence_status,
                "is_project_member": row.member_rank == 0,
            }
            for row in rows
        ]

    # ════════════════════════════════════════════════════════════════
    # READ TRACKING
    # ════════════════════════════════════════════════════════════════

    def get_received_mentions(
        self,
        user_id: str,
        source_module: Optional[str] = None,
        is_read: Optional[bool] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> dict:
        """Paginated list of mentions received by a user."""
        query = (
            self.db.query(Mention)
            .filter(Mention.mentioned_user_id == user_id)
        )

        if source_module:
            query = query.filter(Mention.source_module == source_module)
        if is_read is not None:
            query = query.filter(Mention.is_read == is_read)

        total = query.count()
        mentions = (
            query
            .order_by(Mention.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

        items = []
        for m in mentions:
            mentioner = self.db.query(User).get(m.mentioner_id)
            items.append({
                "id": m.id,
                "mentioner_id": m.mentioner_id,
                "mentioner_username": mentioner.username if mentioner else None,
                "mentioner_full_name": mentioner.full_name if mentioner else None,
                "mentioner_avatar_url": mentioner.avatar_url if mentioner else None,
                "mentioned_user_id": m.mentioned_user_id,
                "source_module": m.source_module,
                "source_entity_type": m.source_entity_type,
                "source_entity_id": m.source_entity_id,
                "source_field": m.source_field,
                "text_excerpt": m.text_excerpt,
                "deep_link_url": m.deep_link_url,
                "is_read": m.is_read,
                "read_at": m.read_at,
                "created_at": m.created_at,
            })

        return {"items": items, "total": total, "skip": skip, "limit": limit}

    def get_unread_count(self, user_id: str) -> int:
        """Count unread mentions for badge display."""
        return (
            self.db.query(func.count(Mention.id))
            .filter(
                Mention.mentioned_user_id == user_id,
                Mention.is_read == False,
            )
            .scalar() or 0
        )

    def mark_as_read(self, mention_ids: list[str], user_id: str) -> int:
        """Mark specific mentions as read. Returns count updated."""
        now = datetime.now(timezone.utc)
        count = (
            self.db.query(Mention)
            .filter(
                Mention.id.in_(mention_ids),
                Mention.mentioned_user_id == user_id,
                Mention.is_read == False,
            )
            .update(
                {"is_read": True, "read_at": now},
                synchronize_session="fetch",
            )
        )
        self.db.flush()
        return count

    def mark_all_read(self, user_id: str) -> int:
        """Mark all unread mentions as read for a user."""
        now = datetime.now(timezone.utc)
        count = (
            self.db.query(Mention)
            .filter(
                Mention.mentioned_user_id == user_id,
                Mention.is_read == False,
            )
            .update(
                {"is_read": True, "read_at": now},
                synchronize_session="fetch",
            )
        )
        self.db.flush()
        return count

    # ════════════════════════════════════════════════════════════════
    # STATS
    # ════════════════════════════════════════════════════════════════

    def get_stats(self, user_id: str) -> dict:
        """Aggregate mention statistics for a user."""
        total_received = (
            self.db.query(func.count(Mention.id))
            .filter(Mention.mentioned_user_id == user_id)
            .scalar() or 0
        )
        total_sent = (
            self.db.query(func.count(Mention.id))
            .filter(Mention.mentioner_id == user_id)
            .scalar() or 0
        )
        unread = self.get_unread_count(user_id)

        # Top mentioners (who mentions this user most)
        top_raw = (
            self.db.query(
                Mention.mentioner_id,
                func.count(Mention.id).label("count"),
            )
            .filter(Mention.mentioned_user_id == user_id)
            .group_by(Mention.mentioner_id)
            .order_by(func.count(Mention.id).desc())
            .limit(5)
            .all()
        )

        top_mentioners = []
        for mentioner_id, count in top_raw:
            u = self.db.query(User).get(mentioner_id)
            if u:
                top_mentioners.append({
                    "user_id": str(u.id),
                    "username": u.username,
                    "full_name": u.full_name,
                    "count": count,
                })

        return {
            "total_received": total_received,
            "total_sent": total_sent,
            "unread_count": unread,
            "top_mentioners": top_mentioners,
        }
