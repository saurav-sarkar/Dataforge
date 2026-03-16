"""
DFSecure — Role Profile Service
CRUD, seed, and apply-to-user operations for role profiles.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.models.role_catalog import DFSecureRoleCatalog
from src.models.role_profile import (
    DFSecureRoleProfile,
    DFSecureRoleProfileItem,
    DFSecureRoleProfileDataAccess,
)

logger = logging.getLogger(__name__)

SEED_DIR = Path(__file__).parent.parent.parent / "seed_data"


class RoleProfileService:
    def __init__(self, db: Session):
        self.db = db

    def list(
        self,
        module: str | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[DFSecureRoleProfile], int]:
        q = self.db.query(DFSecureRoleProfile)
        if module:
            q = q.filter(DFSecureRoleProfile.module == module)
        if is_active is not None:
            q = q.filter(DFSecureRoleProfile.is_active == is_active)
        total = q.count()
        items = q.order_by(DFSecureRoleProfile.module, DFSecureRoleProfile.name).offset(skip).limit(limit).all()
        return items, total

    def get_by_id(self, profile_id: str) -> DFSecureRoleProfile:
        p = self.db.query(DFSecureRoleProfile).filter(DFSecureRoleProfile.id == profile_id).first()
        if not p:
            raise HTTPException(status_code=404, detail="Role profile not found")
        return p

    def create(self, data: dict, user_id: str | None = None) -> DFSecureRoleProfile:
        profile = DFSecureRoleProfile(
            name=data["name"],
            description=data.get("description"),
            module=data["module"],
            is_seeded=data.get("is_seeded", False),
            is_active=True,
            created_by=user_id,
        )
        self.db.add(profile)
        self.db.flush()

        self._set_items(profile, data.get("items", []))
        self._set_data_access(profile, data.get("data_access", []))
        self.db.flush()
        return profile

    def update(self, profile_id: str, data: dict) -> DFSecureRoleProfile:
        profile = self.get_by_id(profile_id)
        for field in ("name", "description", "module", "is_active"):
            if field in data and data[field] is not None:
                setattr(profile, field, data[field])

        if "items" in data and data["items"] is not None:
            # Replace all items
            for item in profile.items:
                self.db.delete(item)
            self.db.flush()
            self._set_items(profile, data["items"])

        if "data_access" in data and data["data_access"] is not None:
            for da in profile.data_access:
                self.db.delete(da)
            self.db.flush()
            self._set_data_access(profile, data["data_access"])

        self.db.flush()
        return profile

    def delete(self, profile_id: str) -> None:
        profile = self.get_by_id(profile_id)
        self.db.delete(profile)
        self.db.flush()

    def apply_to_user(
        self,
        profile_id: str,
        connection_id: str,
        fusion_user_id: str,
        security_values: dict[str, str] | None = None,
        justification: str | None = None,
        user_id: str | None = None,
    ) -> dict:
        """Apply a role profile to a user — submits role assignments through Railguard."""
        from src.services.role_assignment_service import RoleAssignmentService
        from src.services.data_access_service import DataAccessService

        profile = self.get_by_id(profile_id)
        role_svc = RoleAssignmentService(self.db)
        da_svc = DataAccessService(self.db)

        results = []
        roles_submitted = 0
        data_access_submitted = 0

        # Assign each role in the profile
        for item in profile.items:
            try:
                role_svc.request_assign(
                    connection_id=connection_id,
                    fusion_user_id=fusion_user_id,
                    role_code=item.role_code,
                    justification=justification or f"Applied profile: {profile.name}",
                    user_id=user_id or "system",
                )
                roles_submitted += 1
                results.append({"role_code": item.role_code, "status": "submitted"})
            except Exception as e:
                results.append({"role_code": item.role_code, "status": "error", "message": str(e)})

        # Assign data access if security_values provided
        if security_values and profile.data_access:
            for da in profile.data_access:
                value = security_values.get(da.security_context)
                if value:
                    try:
                        da_svc.request_assign(
                            connection_id=connection_id,
                            fusion_user_id=fusion_user_id,
                            security_context=da.security_context,
                            security_value=value,
                            justification=justification or f"Applied profile: {profile.name}",
                            user_id=user_id or "system",
                        )
                        data_access_submitted += 1
                        results.append({"data_access": da.security_context, "value": value, "status": "submitted"})
                    except Exception as e:
                        results.append({"data_access": da.security_context, "status": "error", "message": str(e)})

        return {
            "profile_name": profile.name,
            "roles_submitted": roles_submitted,
            "data_access_submitted": data_access_submitted,
            "results": results,
        }

    def seed(self) -> dict:
        """Seed role profiles from built-in JSON."""
        seed_file = SEED_DIR / "role_profiles.json"
        if not seed_file.exists():
            logger.warning("Seed file not found: %s", seed_file)
            return {"created": 0, "updated": 0}

        profiles_data = json.loads(seed_file.read_text(encoding="utf-8"))
        created = 0
        updated = 0

        for p_data in profiles_data:
            existing = self.db.query(DFSecureRoleProfile).filter(
                DFSecureRoleProfile.name == p_data["name"]
            ).first()

            if existing:
                existing.description = p_data.get("description", existing.description)
                existing.module = p_data.get("module", existing.module)
                # Update items
                for item in existing.items:
                    self.db.delete(item)
                for da in existing.data_access:
                    self.db.delete(da)
                self.db.flush()
                self._set_items(existing, p_data.get("items", []))
                self._set_data_access(existing, p_data.get("data_access", []))
                updated += 1
            else:
                p_data["is_seeded"] = True
                self.create(p_data)
                created += 1

        self.db.flush()
        return {"created": created, "updated": updated}

    def _set_items(self, profile: DFSecureRoleProfile, items: list[dict]) -> None:
        for i, item_data in enumerate(items):
            role_code = item_data.get("role_code", "")
            role = self.db.query(DFSecureRoleCatalog).filter(
                DFSecureRoleCatalog.role_code == role_code
            ).first()

            item = DFSecureRoleProfileItem(
                profile_id=profile.id,
                role_code=role_code,
                role_id=role.id if role else None,
                is_required=item_data.get("is_required", True),
                display_order=item_data.get("display_order", i),
            )
            self.db.add(item)

    def _set_data_access(self, profile: DFSecureRoleProfile, access_items: list[dict]) -> None:
        for i, da_data in enumerate(access_items):
            da = DFSecureRoleProfileDataAccess(
                profile_id=profile.id,
                security_context=da_data.get("security_context", ""),
                description=da_data.get("description"),
                is_required=da_data.get("is_required", True),
                display_order=da_data.get("display_order", i),
            )
            self.db.add(da)
