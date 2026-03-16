"""
DFSecure — User Discovery Service
Discover and sync Oracle Fusion users via REST API.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.fusion_user import DFSecureFusionUser
from src.models.connection import DFSecureConnection
from src.services.fusion_http_client import FusionHTTPClient

logger = logging.getLogger(__name__)

# Oracle Fusion userAccounts REST path
USER_ACCOUNTS_PATH = "/hcmRestApi/resources/11.13.18.05/userAccounts"


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def list(
        self,
        connection_id: str,
        skip: int = 0,
        limit: int = 50,
        search: str | None = None,
    ) -> tuple[list[DFSecureFusionUser], int]:
        q = self.db.query(DFSecureFusionUser).filter(
            DFSecureFusionUser.connection_id == connection_id
        )
        if search:
            pattern = f"%{search}%"
            q = q.filter(
                (DFSecureFusionUser.username.ilike(pattern))
                | (DFSecureFusionUser.display_name.ilike(pattern))
                | (DFSecureFusionUser.email.ilike(pattern))
            )
        total = q.count()
        items = q.order_by(DFSecureFusionUser.username).offset(skip).limit(limit).all()
        return items, total

    def get(self, user_id: str) -> DFSecureFusionUser | None:
        return self.db.query(DFSecureFusionUser).filter(
            DFSecureFusionUser.id == user_id
        ).first()

    async def discover_users(
        self,
        client: FusionHTTPClient,
        connection_id: str,
        username_filter: str | None = None,
        max_users: int | None = None,
    ) -> dict:
        """
        Discover users from Oracle Fusion REST API and upsert into local DB.
        Returns stats: { discovered, created, updated }.
        """
        params: dict = {"onlyData": "true"}
        if username_filter:
            params["q"] = f"Username LIKE '{username_filter}%'"

        logger.info("Discovering users for connection %s (filter=%s)", connection_id, username_filter)

        if max_users and max_users <= 500:
            params["limit"] = max_users
            data = await client.get(USER_ACCOUNTS_PATH, params=params)
            oracle_users = data.get("items", [])
        else:
            oracle_users = await client.get_all_pages(USER_ACCOUNTS_PATH, params=params)

        if max_users:
            oracle_users = oracle_users[:max_users]

        created = 0
        updated = 0

        for ou in oracle_users:
            username = ou.get("Username", "")
            if not username:
                continue

            existing = self.db.query(DFSecureFusionUser).filter(
                DFSecureFusionUser.connection_id == connection_id,
                DFSecureFusionUser.username == username,
            ).first()

            now = datetime.now(timezone.utc)

            if existing:
                existing.fusion_user_id = ou.get("UserAccountId")
                existing.display_name = ou.get("DisplayName")
                existing.email = ou.get("EmailAddress")
                existing.person_number = ou.get("PersonNumber")
                existing.user_category = ou.get("UserCategory")
                existing.account_status = ou.get("SuspendedFlag", "N") == "Y" and "SUSPENDED" or "ACTIVE"
                existing.last_synced_at = now
                existing.raw_api_response = ou
                updated += 1
            else:
                user = DFSecureFusionUser(
                    connection_id=connection_id,
                    fusion_user_id=ou.get("UserAccountId"),
                    username=username,
                    display_name=ou.get("DisplayName"),
                    email=ou.get("EmailAddress"),
                    person_number=ou.get("PersonNumber"),
                    user_category=ou.get("UserCategory"),
                    account_status="SUSPENDED" if ou.get("SuspendedFlag") == "Y" else "ACTIVE",
                    last_synced_at=now,
                    raw_api_response=ou,
                )
                self.db.add(user)
                created += 1

        self.db.flush()

        stats = {
            "discovered": len(oracle_users),
            "created": created,
            "updated": updated,
        }
        logger.info("User discovery complete: %s", stats)
        return stats

    async def sync_single_user(
        self,
        client: FusionHTTPClient,
        user: DFSecureFusionUser,
    ) -> DFSecureFusionUser:
        """Re-sync a single user from Oracle Fusion."""
        if user.fusion_user_id:
            data = await client.get(f"{USER_ACCOUNTS_PATH}/{user.fusion_user_id}")
        else:
            data = await client.get(USER_ACCOUNTS_PATH, params={
                "q": f"Username='{user.username}'",
                "onlyData": "true",
                "limit": 1,
            })
            items = data.get("items", [])
            if not items:
                return user
            data = items[0]

        user.fusion_user_id = data.get("UserAccountId")
        user.display_name = data.get("DisplayName")
        user.email = data.get("EmailAddress")
        user.person_number = data.get("PersonNumber")
        user.user_category = data.get("UserCategory")
        user.account_status = "SUSPENDED" if data.get("SuspendedFlag") == "Y" else "ACTIVE"
        user.last_synced_at = datetime.now(timezone.utc)
        user.raw_api_response = data

        self.db.flush()
        return user

    async def get_user_roles(
        self,
        client: FusionHTTPClient,
        user: DFSecureFusionUser,
    ) -> list[dict]:
        """Get a user's current role assignments from Oracle Fusion."""
        if not user.fusion_user_id:
            return []
        data = await client.get(
            f"{USER_ACCOUNTS_PATH}/{user.fusion_user_id}/child/UserAccountRoleRequests",
            params={"onlyData": "true"},
        )
        return data.get("items", [])

    async def get_user_data_access(
        self,
        client: FusionHTTPClient,
        user: DFSecureFusionUser,
    ) -> list[dict]:
        """Get a user's data security roles from Oracle Fusion."""
        if not user.fusion_user_id:
            return []
        data = await client.get(
            f"{USER_ACCOUNTS_PATH}/{user.fusion_user_id}/child/UserDataSecurityRoles",
            params={"onlyData": "true"},
        )
        return data.get("items", [])
