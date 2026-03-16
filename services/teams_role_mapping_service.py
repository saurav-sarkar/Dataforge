"""
Teams Role Mapping Service — Entra group → DataForge role sync.

Maps Entra ID security groups to DataForge roles with priority-based
conflict resolution, scope filtering (global/project/wave), and
auto-revocation when users leave mapped groups.

Instance pattern: TeamsRoleMappingService(db).method(...)
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import and_
from fastapi import HTTPException, status

from src.models.user_models import User, Role, UserRole
from src.models.teams_models import TeamsConfig, TeamsRoleMapping
from services.teams_service import TeamsService, GraphAPIError

logger = logging.getLogger(__name__)


class TeamsRoleMappingService:
    """Synchronises Entra group memberships to DataForge RBAC roles."""

    def __init__(self, db: Session):
        self.db = db
        self._teams = TeamsService(db)

    # ════════════════════════════════════════════════════════════════
    # SYNC ALL USERS
    # ════════════════════════════════════════════════════════════════

    def sync_all_roles(self, teams_config_id: Optional[str] = None) -> dict:
        """
        Bulk role sync for all Entra-synced users.

        Called after full_user_sync or delta_user_sync completes.
        """
        self._load_config(teams_config_id)

        mappings = self._get_active_mappings()
        if not mappings:
            return {
                "status": "completed",
                "message": "No active role mappings configured",
                "users_processed": 0,
            }

        token = self._teams.get_app_token()

        users = (
            self.db.query(User)
            .filter(User.auth_provider == "microsoft", User.is_active == True)
            .all()
        )

        applied = 0
        revoked = 0
        errors = 0

        for user in users:
            try:
                a, r = self._sync_user(user, mappings, token)
                applied += a
                revoked += r
            except Exception as e:
                logger.warning("Error syncing roles for user %s: %s",
                               user.username, e)
                errors += 1

        self.db.commit()

        result = {
            "status": "completed",
            "users_processed": len(users),
            "roles_applied": applied,
            "roles_revoked": revoked,
            "errors": errors,
        }
        logger.info("Bulk role sync completed: %s", result)
        return result

    # ════════════════════════════════════════════════════════════════
    # SYNC SINGLE USER
    # ════════════════════════════════════════════════════════════════

    def sync_user_roles(self, user_id: str,
                        teams_config_id: Optional[str] = None) -> dict:
        """
        Fetch a single user's Entra group memberships and apply
        all matching role mappings with conflict resolution.
        """
        user = self.db.query(User).get(user_id)
        if not user or not user.ms_entra_oid:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found or not linked to Entra ID",
            )

        mappings = self._get_active_mappings()
        if not mappings:
            return {"status": "completed", "roles_applied": 0, "roles_revoked": 0}

        token = self._teams.get_app_token()
        applied, revoked = self._sync_user(user, mappings, token)
        self.db.commit()

        return {
            "status": "completed",
            "user_id": str(user_id),
            "roles_applied": applied,
            "roles_revoked": revoked,
        }

    # ════════════════════════════════════════════════════════════════
    # CORE SYNC LOGIC
    # ════════════════════════════════════════════════════════════════

    def _sync_user(
        self,
        user: User,
        mappings: list[TeamsRoleMapping],
        token: str,
    ) -> tuple[int, int]:
        """
        Fetch user's Entra groups, resolve against mappings,
        apply new assignments, revoke stale ones.

        Returns (applied_count, revoked_count).
        """
        if not user.ms_entra_oid:
            return 0, 0

        # Fetch group memberships from Entra
        try:
            groups_resp = self._teams.get_user_groups(
                token, user.ms_entra_oid)
            user_group_ids: set[str] = {
                g["id"]
                for g in groups_resp.get("value", [])
                if g.get("@odata.type") == "#microsoft.graph.group"
            }
        except GraphAPIError as e:
            logger.warning("Cannot fetch groups for %s: %s",
                           user.username, e)
            return 0, 0

        applied = 0
        revoked = 0

        # Resolve conflicts → winning mappings to apply
        resolved = self._resolve_conflicts(mappings, user_group_ids)

        for mapping in resolved:
            if self._apply_mapping(user, mapping):
                applied += 1

        # Auto-revoke: roles from groups the user has left
        for mapping in mappings:
            if not mapping.auto_revoke:
                continue
            if mapping.entra_group_id in user_group_ids:
                continue  # still a member
            if self._revoke_mapping(user, mapping):
                revoked += 1

        return applied, revoked

    # ════════════════════════════════════════════════════════════════
    # CONFLICT RESOLUTION
    # ════════════════════════════════════════════════════════════════

    def _resolve_conflicts(
        self,
        mappings: list[TeamsRoleMapping],
        user_group_ids: set[str],
    ) -> list[TeamsRoleMapping]:
        """
        Filter mappings to the user's groups, then deduplicate by
        (role, project_scope, wave_scope) — highest priority wins.
        """
        relevant = [m for m in mappings
                     if m.entra_group_id in user_group_ids]
        if not relevant:
            return []

        # Higher priority first
        relevant.sort(key=lambda m: m.priority, reverse=True)

        seen: set[tuple] = set()
        resolved: list[TeamsRoleMapping] = []
        for m in relevant:
            key = (
                str(m.dataforge_role_id),
                str(m.project_scope) if m.project_scope else None,
                str(m.wave_scope) if m.wave_scope else None,
            )
            if key not in seen:
                seen.add(key)
                resolved.append(m)

        return resolved

    # ════════════════════════════════════════════════════════════════
    # APPLY MAPPING
    # ════════════════════════════════════════════════════════════════

    def _apply_mapping(self, user: User, mapping: TeamsRoleMapping) -> bool:
        """
        Create a UserRole record if one doesn't already exist.

        Re-activates expired assignments (clears valid_until).
        Returns True if a new or re-activated assignment was created.
        """
        role = (
            self.db.query(Role)
            .filter(Role.id == mapping.dataforge_role_id)
            .first()
        )
        if not role:
            logger.warning("Role %s in mapping %s not found — skipping",
                           mapping.dataforge_role_id, mapping.id)
            return False

        # Build filter for exact (user, role, project, wave)
        filters = [
            UserRole.user_id == user.id,
            UserRole.role_id == role.id,
        ]
        if mapping.project_scope:
            filters.append(UserRole.project_id == mapping.project_scope)
        else:
            filters.append(UserRole.project_id.is_(None))

        if mapping.wave_scope:
            filters.append(UserRole.wave_id == mapping.wave_scope)
        else:
            filters.append(UserRole.wave_id.is_(None))

        existing = self.db.query(UserRole).filter(and_(*filters)).first()

        if existing:
            # Re-activate if it was soft-revoked
            if existing.valid_until is not None:
                existing.valid_until = None
                existing.notes = (
                    f"Re-activated via Entra group "
                    f"'{mapping.entra_group_name}'"
                )
                return True
            return False  # already active — no-op

        # Create new assignment
        user_role = UserRole(
            user_id=user.id,
            role_id=role.id,
            project_id=mapping.project_scope,
            wave_id=mapping.wave_scope,
            valid_from=datetime.now(timezone.utc),
            notes=(
                f"Auto-assigned via Entra group "
                f"'{mapping.entra_group_name}'"
            ),
        )
        self.db.add(user_role)

        logger.info("Applied role %s to user %s (group: %s)",
                     role.role_code, user.username,
                     mapping.entra_group_name)
        return True

    # ════════════════════════════════════════════════════════════════
    # REVOKE MAPPING
    # ════════════════════════════════════════════════════════════════

    def _revoke_mapping(self, user: User, mapping: TeamsRoleMapping) -> bool:
        """
        Soft-revoke: set valid_until = now() on the matching UserRole.

        Only targets roles auto-assigned via Entra sync (notes LIKE
        '%Entra group%') to avoid revoking manually-assigned roles.
        Returns True if a role was revoked.
        """
        role = (
            self.db.query(Role)
            .filter(Role.id == mapping.dataforge_role_id)
            .first()
        )
        if not role:
            return False

        filters = [
            UserRole.user_id == user.id,
            UserRole.role_id == role.id,
            UserRole.valid_until.is_(None),
            UserRole.notes.like("%Entra group%"),
        ]
        if mapping.project_scope:
            filters.append(UserRole.project_id == mapping.project_scope)
        else:
            filters.append(UserRole.project_id.is_(None))

        if mapping.wave_scope:
            filters.append(UserRole.wave_id == mapping.wave_scope)
        else:
            filters.append(UserRole.wave_id.is_(None))

        assignment = self.db.query(UserRole).filter(and_(*filters)).first()
        if not assignment:
            return False

        assignment.valid_until = datetime.now(timezone.utc)
        assignment.notes = (
            f"{assignment.notes or ''} | Revoked: user left Entra group "
            f"'{mapping.entra_group_name}'"
        )

        logger.info("Revoked role %s from user %s (left group: %s)",
                     role.role_code, user.username,
                     mapping.entra_group_name)
        return True

    # ════════════════════════════════════════════════════════════════
    # CRUD — for admin endpoints (Build 5)
    # ════════════════════════════════════════════════════════════════

    def get_mappings(
        self, include_inactive: bool = False
    ) -> list[TeamsRoleMapping]:
        """List all role mappings for admin UI."""
        query = self.db.query(TeamsRoleMapping)
        if not include_inactive:
            query = query.filter(TeamsRoleMapping.is_active == True)
        return query.order_by(TeamsRoleMapping.priority.desc()).all()

    def create_mapping(self, data: dict) -> TeamsRoleMapping:
        """Create a new Entra group → DataForge role mapping."""
        role = (
            self.db.query(Role)
            .filter(Role.id == data["dataforge_role_id"])
            .first()
        )
        if not role:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Role {data['dataforge_role_id']} not found",
            )

        mapping = TeamsRoleMapping(
            entra_group_id=data["entra_group_id"],
            entra_group_name=data["entra_group_name"],
            dataforge_role_id=data["dataforge_role_id"],
            project_scope=data.get("project_scope"),
            wave_scope=data.get("wave_scope"),
            priority=data.get("priority", 0),
            auto_revoke=data.get("auto_revoke", True),
            created_by=data.get("created_by"),
        )
        self.db.add(mapping)
        self.db.flush()

        logger.info("Created role mapping: %s -> %s (priority=%d)",
                     mapping.entra_group_name, role.role_code,
                     mapping.priority)
        return mapping

    def update_mapping(self, mapping_id: str, data: dict) -> TeamsRoleMapping:
        """Update an existing role mapping."""
        mapping = self.db.query(TeamsRoleMapping).get(mapping_id)
        if not mapping:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role mapping not found",
            )

        allowed_fields = (
            "entra_group_id", "entra_group_name", "dataforge_role_id",
            "project_scope", "wave_scope", "priority", "auto_revoke",
            "is_active", "updated_by",
        )
        for field in allowed_fields:
            if field in data:
                setattr(mapping, field, data[field])

        self.db.flush()
        return mapping

    def delete_mapping(self, mapping_id: str) -> None:
        """Soft-delete by setting is_active=False."""
        mapping = self.db.query(TeamsRoleMapping).get(mapping_id)
        if not mapping:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Role mapping not found",
            )
        mapping.is_active = False
        self.db.flush()
        logger.info("Soft-deleted role mapping %s", mapping_id)

    # ════════════════════════════════════════════════════════════════
    # INTERNAL HELPERS
    # ════════════════════════════════════════════════════════════════

    def _load_config(
        self, teams_config_id: Optional[str] = None
    ) -> TeamsConfig:
        """Load the active TeamsConfig row."""
        if teams_config_id:
            config = self.db.query(TeamsConfig).get(teams_config_id)
        else:
            config = (
                self.db.query(TeamsConfig)
                .filter(TeamsConfig.is_active == True)
                .first()
            )
        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Teams configuration not found",
            )
        return config

    def _get_active_mappings(self) -> list[TeamsRoleMapping]:
        """Get all active role mappings, ordered by priority desc."""
        return (
            self.db.query(TeamsRoleMapping)
            .filter(TeamsRoleMapping.is_active == True)
            .order_by(TeamsRoleMapping.priority.desc())
            .all()
        )
