"""
DFSecure — Role Catalog Service
Discover roles from Oracle Fusion and manage the local role catalog.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.role_catalog import DFSecureRoleCatalog
from src.services.fusion_http_client import FusionHTTPClient
from src.core.cache import cache_get, cache_set

logger = logging.getLogger(__name__)

ROLES_PATH = "/hcmRestApi/resources/11.13.18.05/roles"
ROLE_MEMBERSHIPS_PATH = "/hcmRestApi/resources/11.13.18.05/roleMemberships"
TTL_ROLE_HIERARCHY = 600  # 10 minutes


class RoleService:
    def __init__(self, db: Session):
        self.db = db

    def list(
        self,
        skip: int = 0,
        limit: int = 100,
        module: str | None = None,
        search: str | None = None,
        is_seeded: bool | None = None,
    ) -> tuple[list[DFSecureRoleCatalog], int]:
        q = self.db.query(DFSecureRoleCatalog)
        if module:
            q = q.filter(DFSecureRoleCatalog.module == module)
        if is_seeded is not None:
            q = q.filter(DFSecureRoleCatalog.is_seeded.is_(is_seeded))
        if search:
            pattern = f"%{search}%"
            q = q.filter(
                (DFSecureRoleCatalog.role_code.ilike(pattern))
                | (DFSecureRoleCatalog.role_name.ilike(pattern))
            )
        total = q.count()
        items = q.order_by(DFSecureRoleCatalog.module, DFSecureRoleCatalog.role_name).offset(skip).limit(limit).all()
        return items, total

    def get(self, role_id: str) -> DFSecureRoleCatalog | None:
        return self.db.query(DFSecureRoleCatalog).filter(DFSecureRoleCatalog.id == role_id).first()

    def get_by_code(self, role_code: str) -> DFSecureRoleCatalog | None:
        return self.db.query(DFSecureRoleCatalog).filter(DFSecureRoleCatalog.role_code == role_code).first()

    async def discover_roles(self, client: FusionHTTPClient) -> dict:
        """
        Discover roles from Oracle Fusion REST API and upsert into catalog.
        Returns stats: { discovered, created, updated }.
        """
        logger.info("Discovering roles from Oracle Fusion...")
        oracle_roles = await client.get_all_pages(
            ROLES_PATH,
            params={"onlyData": "true"},
        )

        created = 0
        updated = 0

        for orole in oracle_roles:
            role_code = orole.get("RoleCode", "")
            if not role_code:
                continue

            existing = self.get_by_code(role_code)

            if existing:
                existing.role_name = orole.get("RoleName", existing.role_name)
                existing.role_type = orole.get("RoleCategory")
                existing.oracle_role_id = orole.get("RoleId")
                existing.description = orole.get("Description")
                existing.raw_api_response = orole
                existing.is_seeded = False  # Discovered from Oracle, not seeded
                updated += 1
            else:
                role = DFSecureRoleCatalog(
                    role_code=role_code,
                    role_name=orole.get("RoleName", role_code),
                    role_type=orole.get("RoleCategory"),
                    description=orole.get("Description"),
                    oracle_role_id=orole.get("RoleId"),
                    is_seeded=False,
                    requires_data_access=False,
                    raw_api_response=orole,
                )
                self.db.add(role)
                created += 1

        self.db.flush()

        stats = {"discovered": len(oracle_roles), "created": created, "updated": updated}
        logger.info("Role discovery complete: %s", stats)
        return stats

    def seed_from_data(self, roles: list[dict]) -> dict:
        """
        Seed roles from built-in JSON data.
        Only creates/updates seeded roles (is_seeded=True).
        """
        created = 0
        updated = 0

        for r in roles:
            role_code = r.get("role_code", "")
            if not role_code:
                continue

            existing = self.get_by_code(role_code)

            if existing:
                existing.role_name = r.get("role_name", existing.role_name)
                existing.role_type = r.get("role_type", existing.role_type)
                existing.module = r.get("module", existing.module)
                existing.description = r.get("description", existing.description)
                existing.requires_data_access = r.get("requires_data_access", existing.requires_data_access)
                existing.is_seeded = True
                updated += 1
            else:
                role = DFSecureRoleCatalog(
                    role_code=role_code,
                    role_name=r.get("role_name", role_code),
                    role_type=r.get("role_type"),
                    module=r.get("module"),
                    description=r.get("description"),
                    is_seeded=True,
                    requires_data_access=r.get("requires_data_access", False),
                )
                self.db.add(role)
                created += 1

        self.db.flush()
        return {"created": created, "updated": updated, "total": created + updated}

    async def discover_hierarchy(
        self,
        client: FusionHTTPClient,
        connection_id: str,
        role_code: str,
        max_depth: int = 5,
    ) -> dict:
        """
        Discover role hierarchy from Oracle Fusion REST API (roleMemberships).
        Recursively fetches child roles and returns a tree structure.
        Results are cached in Redis for 10 minutes.

        Returns: {
            role_code, role_name, role_type,
            children: [{role_code, role_name, role_type, children: [...]}]
        }
        """
        cache_key = f"role_hierarchy:{connection_id}:{role_code}"
        cached = cache_get(cache_key)
        if cached:
            logger.debug("Role hierarchy cache hit: %s", cache_key)
            return cached

        # Look up role name from catalog
        catalog_role = self.get_by_code(role_code)
        root_name = catalog_role.role_name if catalog_role else role_code
        root_type = catalog_role.role_type if catalog_role else "UNKNOWN"

        tree = await self._fetch_hierarchy_recursive(
            client, role_code, root_name, root_type, depth=0, max_depth=max_depth,
        )

        cache_set(cache_key, tree, ttl=TTL_ROLE_HIERARCHY)
        return tree

    async def _fetch_hierarchy_recursive(
        self,
        client: FusionHTTPClient,
        role_code: str,
        role_name: str,
        role_type: str | None,
        depth: int,
        max_depth: int,
    ) -> dict:
        """Recursively fetch child roles via roleMemberships endpoint."""
        node: dict = {
            "role_code": role_code,
            "role_name": role_name,
            "role_type": role_type or "UNKNOWN",
            "depth": depth,
            "children": [],
        }

        if depth >= max_depth:
            return node

        try:
            memberships = await client.get_all_pages(
                ROLE_MEMBERSHIPS_PATH,
                params={
                    "q": f"RoleCode={role_code}",
                    "onlyData": "true",
                    "limit": "100",
                },
            )

            for m in memberships:
                child_code = m.get("MemberRoleCode") or m.get("ChildRoleCode", "")
                if not child_code or child_code == role_code:
                    continue  # Skip self-references

                child_name = m.get("MemberRoleName") or m.get("ChildRoleName", child_code)
                child_type = m.get("MemberRoleCategory") or m.get("ChildRoleCategory", "UNKNOWN")

                child_node = await self._fetch_hierarchy_recursive(
                    client, child_code, child_name, child_type,
                    depth=depth + 1, max_depth=max_depth,
                )
                node["children"].append(child_node)

        except Exception as e:
            logger.warning(
                "Failed to fetch hierarchy for %s at depth %d: %s",
                role_code, depth, e,
            )

        return node
