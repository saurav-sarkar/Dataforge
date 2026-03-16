"""
Teams User Sync Service — Entra ID user provisioning.

Handles full and delta user synchronisation from Microsoft Entra ID
into the DataForge users table, including mention-handle generation
and deactivation policy enforcement.

Instance pattern: TeamsUserSyncService(db).method(...)
"""

import logging
import re
import unicodedata
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from src.models.user_models import User, Role, UserRole
from src.models.teams_models import TeamsConfig
from services.teams_service import TeamsService, GraphAPIError

logger = logging.getLogger(__name__)


class TeamsUserSyncService:
    """Synchronises Entra ID users into DataForge."""

    def __init__(self, db: Session):
        self.db = db
        self._teams = TeamsService(db)

    # ════════════════════════════════════════════════════════════════
    # FULL SYNC
    # ════════════════════════════════════════════════════════════════

    def full_sync(self, teams_config_id: Optional[str] = None) -> dict:
        """
        Fetch ALL users from Entra ID, create/update in DataForge.

        Stores the @odata.deltaLink for future delta syncs.
        """
        config = self._load_config(teams_config_id)
        token = self._teams.get_app_token()

        created = 0
        updated = 0
        errors = 0
        total_processed = 0

        # Build initial request
        select = ("id,userPrincipalName,displayName,mail,"
                  "jobTitle,department,officeLocation,accountEnabled")
        filter_expr = config.sync_filter if config.sync_scope == "attribute_filter" else None

        response = self._teams.list_users(
            token=token, select=select, filter_expr=filter_expr)

        while True:
            users = response.get("value", [])
            c, u, e = self._process_user_batch(users, config)
            created += c
            updated += u
            errors += e
            total_processed += len(users)

            next_link = response.get("@odata.nextLink")
            if not next_link:
                break
            response = self._teams.list_users(token=token, delta_link=next_link)

        # Store delta link for future delta syncs
        delta_link = response.get("@odata.deltaLink")
        if delta_link:
            config.delta_link = delta_link

        # Update sync state
        config.last_full_sync_at = datetime.now(timezone.utc)
        config.last_sync_status = "completed"
        config.last_sync_error = None
        config.last_sync_user_count = total_processed
        self.db.commit()

        result = {
            "status": "completed",
            "users_created": created,
            "users_updated": updated,
            "users_errors": errors,
            "total_processed": total_processed,
        }
        logger.info("Full sync completed: %s", result)
        return result

    # ════════════════════════════════════════════════════════════════
    # DELTA SYNC
    # ════════════════════════════════════════════════════════════════

    def delta_sync(self, teams_config_id: Optional[str] = None) -> dict:
        """
        Incremental sync using stored @odata.deltaLink.

        Falls back to full sync if no delta_link is stored.
        """
        config = self._load_config(teams_config_id)

        if not config.delta_link:
            logger.info("No delta_link stored — falling back to full sync")
            return self.full_sync(teams_config_id)

        token = self._teams.get_app_token()

        created = 0
        updated = 0
        deactivated = 0
        errors = 0

        response = self._teams.list_users_delta(
            token=token, delta_link=config.delta_link)

        while True:
            users = response.get("value", [])

            for entra_user in users:
                try:
                    # Check if user was removed
                    if "@removed" in entra_user:
                        if self._handle_removal(entra_user, config):
                            deactivated += 1
                        continue

                    existing = self._find_user_by_oid(entra_user.get("id"))
                    if existing:
                        self._update_user(existing, entra_user)
                        updated += 1
                    elif config.auto_provision:
                        self._provision_user(entra_user, config)
                        created += 1
                except Exception as e:
                    logger.warning("Error processing user %s: %s",
                                   entra_user.get("id"), e)
                    errors += 1

            next_link = response.get("@odata.nextLink")
            if not next_link:
                break
            response = self._teams.list_users_delta(
                token=token, delta_link=next_link)

        # Store new delta link
        new_delta = response.get("@odata.deltaLink")
        if new_delta:
            config.delta_link = new_delta

        config.last_delta_sync_at = datetime.now(timezone.utc)
        config.last_sync_status = "completed"
        config.last_sync_error = None
        self.db.commit()

        result = {
            "status": "completed",
            "new_count": created,
            "updated_count": updated,
            "removed_count": deactivated,
            "errors": errors,
        }
        logger.info("Delta sync completed: %s", result)
        return result

    # ════════════════════════════════════════════════════════════════
    # BATCH PROCESSING
    # ════════════════════════════════════════════════════════════════

    def _process_user_batch(
        self,
        users: list[dict],
        config: TeamsConfig,
    ) -> tuple[int, int, int]:
        """
        Process a page of Entra users — create or update each.

        Returns (created_count, updated_count, error_count).
        """
        created = 0
        updated = 0
        errors = 0

        for entra_user in users:
            try:
                oid = entra_user.get("id")
                if not oid:
                    continue

                existing = self._find_user_by_oid(oid)
                if existing:
                    self._update_user(existing, entra_user)
                    updated += 1
                elif config.auto_provision:
                    self._provision_user(entra_user, config)
                    created += 1
            except Exception as e:
                logger.warning("Error processing user %s: %s",
                               entra_user.get("id"), e)
                errors += 1
                self.db.rollback()

        self.db.commit()
        return created, updated, errors

    # ════════════════════════════════════════════════════════════════
    # PROVISION
    # ════════════════════════════════════════════════════════════════

    def _provision_user(self, entra_user: dict, config: TeamsConfig) -> User:
        """
        Create a new DataForge user from Entra data.

        Assigns the default role from config.default_role_code.
        """
        email = entra_user.get("mail") or entra_user.get("userPrincipalName", "")
        if not email:
            logger.warning("Entra user %s has no email — skipping provision",
                           entra_user.get("id"))
            raise ValueError("No email available for user")

        upn = entra_user.get("userPrincipalName", email)
        display_name = entra_user.get("displayName", upn.split("@")[0])

        username = self._generate_username(upn)
        mention_handle = self._generate_mention_handle(
            entra_user, config.mention_handle_strategy)

        # SSO-only user — no password hash (use placeholder)
        from passlib.context import CryptContext
        pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        placeholder_hash = pwd_ctx.hash("!entra-sso-no-password!")

        user = User(
            username=username,
            email=email,
            password_hash=placeholder_hash,
            full_name=display_name,
            department=entra_user.get("department"),
            location=entra_user.get("officeLocation"),
            is_active=entra_user.get("accountEnabled", True),
            ms_entra_oid=entra_user.get("id"),
            ms_tenant_id=config.tenant_id,
            ms_display_name=display_name,
            ms_job_title=entra_user.get("jobTitle"),
            ms_department=entra_user.get("department"),
            ms_office_location=entra_user.get("officeLocation"),
            ms_last_synced_at=datetime.now(timezone.utc),
            auth_provider="microsoft",
            mention_handle=mention_handle,
        )
        self.db.add(user)
        self.db.flush()  # get user.id

        # Assign default role
        self._assign_default_role(user, config.default_role_code)

        logger.info("Provisioned user: %s (%s) from Entra %s",
                     username, email, entra_user.get("id"))
        return user

    # ════════════════════════════════════════════════════════════════
    # UPDATE
    # ════════════════════════════════════════════════════════════════

    def _update_user(self, user: User, entra_user: dict) -> None:
        """Update profile fields from Entra for an existing user."""
        display_name = entra_user.get("displayName")
        if display_name:
            user.full_name = display_name
            user.ms_display_name = display_name

        job_title = entra_user.get("jobTitle")
        if job_title is not None:
            user.ms_job_title = job_title

        department = entra_user.get("department")
        if department is not None:
            user.ms_department = department
            user.department = department

        office = entra_user.get("officeLocation")
        if office is not None:
            user.ms_office_location = office

        # Handle account disable in Entra
        account_enabled = entra_user.get("accountEnabled")
        if account_enabled is not None:
            user.is_active = account_enabled

        user.ms_last_synced_at = datetime.now(timezone.utc)

    # ════════════════════════════════════════════════════════════════
    # DEACTIVATION
    # ════════════════════════════════════════════════════════════════

    def _handle_removal(self, entra_user: dict, config: TeamsConfig) -> bool:
        """Handle a user removed from Entra scope."""
        oid = entra_user.get("id")
        if not oid:
            return False

        user = self._find_user_by_oid(oid)
        if not user:
            return False

        return self._deactivate_user(user, config)

    def _deactivate_user(self, user: User, config: TeamsConfig) -> bool:
        """
        Deactivate a user based on the configured policy.

        'auto_deactivate' → immediate is_active = False
        'flag_for_review'  → leave active, log warning for admin
        """
        if config.deactivation_policy == "auto_deactivate":
            user.is_active = False
            user.ms_last_synced_at = datetime.now(timezone.utc)
            logger.info("Auto-deactivated user %s (Entra removal)", user.username)
            return True
        else:
            # flag_for_review — leave active but log
            logger.warning(
                "User %s removed from Entra scope — flagged for review "
                "(deactivation_policy=flag_for_review)", user.username)
            return False

    # ════════════════════════════════════════════════════════════════
    # MENTION HANDLE GENERATION
    # ════════════════════════════════════════════════════════════════

    def _generate_mention_handle(self, entra_user: dict, strategy: str) -> str:
        """
        Generate a unique @mention handle.

        Strategies:
          upn_prefix   — john.smith@company.com → john.smith
          display_name — "John Smith" → john.smith
        """
        if strategy == "display_name":
            raw = entra_user.get("displayName", "")
            # Normalize unicode → ASCII, lowercase
            normalized = unicodedata.normalize("NFKD", raw)
            ascii_str = normalized.encode("ascii", "ignore").decode()
            handle = re.sub(r"[^a-z0-9]+", ".", ascii_str.lower()).strip(".")
        else:
            # upn_prefix (default)
            upn = entra_user.get("userPrincipalName", "")
            handle = upn.split("@")[0].lower()
            handle = re.sub(r"[^a-z0-9._-]", ".", handle).strip(".")

        if len(handle) < 3:
            handle = f"user.{handle}" if handle else "user"

        # Ensure uniqueness
        base_handle = handle
        suffix = 0
        while self.db.query(User).filter(User.mention_handle == handle).first():
            suffix += 1
            handle = f"{base_handle}.{suffix}"

        return handle[:100]

    def _generate_username(self, upn: str) -> str:
        """
        Generate a unique DataForge username from Entra UPN.

        john.smith@company.com → john.smith
        Appends numeric suffix on collision.
        """
        local_part = upn.split("@")[0].lower()
        base = re.sub(r"[^a-z0-9._-]", "_", local_part).strip("._-")

        if len(base) < 3:
            base = f"user_{base}" if base else "user"

        username = base
        suffix = 0
        while self.db.query(User).filter(User.username == username).first():
            suffix += 1
            username = f"{base}_{suffix}"

        return username[:100]

    # ════════════════════════════════════════════════════════════════
    # SYNC STATUS
    # ════════════════════════════════════════════════════════════════

    def get_sync_status(self, teams_config_id: Optional[str] = None) -> dict:
        """Return current sync state for admin dashboard."""
        config = self._load_config(teams_config_id)

        total_synced = (
            self.db.query(func.count(User.id))
            .filter(User.auth_provider == "microsoft")
            .scalar() or 0
        )
        active_synced = (
            self.db.query(func.count(User.id))
            .filter(User.auth_provider == "microsoft", User.is_active == True)
            .scalar() or 0
        )

        return {
            "is_configured": True,
            "sync_enabled": True,
            "last_full_sync_at": (config.last_full_sync_at.isoformat()
                                  if config.last_full_sync_at else None),
            "last_delta_sync_at": (config.last_delta_sync_at.isoformat()
                                   if config.last_delta_sync_at else None),
            "last_sync_user_count": config.last_sync_user_count,
            "last_sync_status": config.last_sync_status,
            "last_sync_error": config.last_sync_error,
            "delta_link_stored": bool(config.delta_link),
            "users_synced_total": total_synced,
            "users_active": active_synced,
            "users_deactivated": total_synced - active_synced,
            "sync_schedule": config.sync_schedule,
        }

    # ════════════════════════════════════════════════════════════════
    # INTERNAL HELPERS
    # ════════════════════════════════════════════════════════════════

    def _load_config(self, teams_config_id: Optional[str] = None) -> TeamsConfig:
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

    def _find_user_by_oid(self, oid: str) -> Optional[User]:
        """Find a DataForge user by Entra Object ID."""
        return (
            self.db.query(User)
            .filter(User.ms_entra_oid == oid)
            .first()
        )

    def _assign_default_role(self, user: User, role_code: str) -> None:
        """Assign the default role to a newly provisioned user."""
        role = (
            self.db.query(Role)
            .filter(Role.role_code == role_code, Role.is_active == True)
            .first()
        )
        if not role:
            logger.warning("Default role '%s' not found — skipping role assignment",
                           role_code)
            return

        user_role = UserRole(
            user_id=user.id,
            role_id=role.id,
            valid_from=datetime.now(timezone.utc),
            notes="Auto-provisioned via Entra ID sync",
        )
        self.db.add(user_role)
