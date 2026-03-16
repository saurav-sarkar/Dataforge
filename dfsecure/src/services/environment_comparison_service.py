"""
DFSecure — Environment Comparison Service
Compare role assignments between two Oracle Fusion environments (e.g., DEV vs PROD).
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.role_assignment import DFSecureRoleAssignment
from src.models.fusion_user import DFSecureFusionUser
from src.services.fusion_http_client import FusionHTTPClient

logger = logging.getLogger(__name__)


class EnvironmentComparisonService:
    def __init__(self, db: Session):
        self.db = db

    def compare_local(
        self,
        source_connection_id: str,
        target_connection_id: str,
        username_filter: str | None = None,
    ) -> dict:
        """Compare role assignments between two connections using local DB data
        (from previously discovered/scanned users)."""
        # Get users from both environments
        source_users = self._get_user_roles(source_connection_id, username_filter)
        target_users = self._get_user_roles(target_connection_id, username_filter)

        all_usernames = sorted(set(source_users.keys()) | set(target_users.keys()))

        diffs = []
        summary = {"users_compared": len(all_usernames), "users_matching": 0, "users_different": 0, "only_in_source": 0, "only_in_target": 0}

        for username in all_usernames:
            src_roles = source_users.get(username, set())
            tgt_roles = target_users.get(username, set())

            if src_roles == tgt_roles:
                summary["users_matching"] += 1
                continue

            summary["users_different"] += 1
            only_source = sorted(src_roles - tgt_roles)
            only_target = sorted(tgt_roles - src_roles)
            common = sorted(src_roles & tgt_roles)

            if not tgt_roles:
                summary["only_in_source"] += 1
            if not src_roles:
                summary["only_in_target"] += 1

            diffs.append({
                "username": username,
                "only_in_source": only_source,
                "only_in_target": only_target,
                "common_roles": common,
                "source_role_count": len(src_roles),
                "target_role_count": len(tgt_roles),
            })

        return {
            "source_connection_id": source_connection_id,
            "target_connection_id": target_connection_id,
            "compared_at": datetime.now(timezone.utc).isoformat(),
            "summary": summary,
            "differences": diffs,
        }

    async def compare_live(
        self,
        source_client: FusionHTTPClient,
        target_client: FusionHTTPClient,
        source_connection_id: str,
        target_connection_id: str,
        usernames: list[str] | None = None,
    ) -> dict:
        """Compare role assignments by live-querying both Oracle environments."""
        if not usernames:
            # Fall back to locally known users
            src_users = (
                self.db.query(DFSecureFusionUser.username)
                .filter_by(connection_id=source_connection_id)
                .all()
            )
            tgt_users = (
                self.db.query(DFSecureFusionUser.username)
                .filter_by(connection_id=target_connection_id)
                .all()
            )
            usernames = sorted({u.username for u in src_users} | {u.username for u in tgt_users})

        diffs = []
        summary = {"users_compared": len(usernames), "users_matching": 0, "users_different": 0}

        for username in usernames:
            src_roles = await self._fetch_user_roles(source_client, username)
            tgt_roles = await self._fetch_user_roles(target_client, username)

            if src_roles == tgt_roles:
                summary["users_matching"] += 1
                continue

            summary["users_different"] += 1
            diffs.append({
                "username": username,
                "only_in_source": sorted(src_roles - tgt_roles),
                "only_in_target": sorted(tgt_roles - src_roles),
                "common_roles": sorted(src_roles & tgt_roles),
                "source_role_count": len(src_roles),
                "target_role_count": len(tgt_roles),
            })

        return {
            "source_connection_id": source_connection_id,
            "target_connection_id": target_connection_id,
            "compared_at": datetime.now(timezone.utc).isoformat(),
            "summary": summary,
            "differences": diffs,
        }

    # ── Helpers ──────────────────────────────────────

    def _get_user_roles(self, connection_id: str, username_filter: str | None = None) -> dict[str, set[str]]:
        """Get username → {role_codes} from local assignment data."""
        q = (
            self.db.query(DFSecureFusionUser.username, DFSecureRoleAssignment.role_code)
            .join(DFSecureRoleAssignment, DFSecureRoleAssignment.fusion_user_id == DFSecureFusionUser.id)
            .filter(
                DFSecureRoleAssignment.connection_id == connection_id,
                DFSecureRoleAssignment.assignment_status.in_(["ASSIGNED", "APPROVED"]),
            )
        )
        if username_filter:
            q = q.filter(DFSecureFusionUser.username.ilike(f"%{username_filter}%"))

        result: dict[str, set[str]] = {}
        for username, role_code in q.all():
            result.setdefault(username, set()).add(role_code)
        return result

    async def _fetch_user_roles(self, client: FusionHTTPClient, username: str) -> set[str]:
        """Fetch role assignments for a user from Oracle Fusion REST API."""
        try:
            resp = await client.get(
                "/hcmRestApi/resources/11.13.18.05/userAccounts",
                params={"q": f"Username={username}", "expand": "roleRequests", "fields": "Username,roleRequests"},
            )
            roles = set()
            items = resp.get("items", []) if isinstance(resp, dict) else []
            for item in items:
                for rr in item.get("roleRequests", []):
                    rc = rr.get("RoleCode")
                    if rc:
                        roles.add(rc)
            return roles
        except Exception as e:
            logger.warning("Failed to fetch roles for %s: %s", username, e)
            return set()
