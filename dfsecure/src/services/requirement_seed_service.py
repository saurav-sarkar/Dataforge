"""
DFSecure — Requirement Seed Service
Seeds the entity-role requirements matrix from built-in JSON data.
Also provides query methods for the requirements table.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import func, distinct
from sqlalchemy.orm import Session

from src.models.entity_role_requirement import DFSecureEntityRoleRequirement
from src.models.role_catalog import DFSecureRoleCatalog
from src.services.role_service import RoleService

logger = logging.getLogger(__name__)

SEED_DIR = Path(__file__).parent.parent.parent / "seed_data"


class RequirementService:
    def __init__(self, db: Session):
        self.db = db

    def list(
        self,
        module: str | None = None,
        entity_code: str | None = None,
        operation_type: str | None = None,
        skip: int = 0,
        limit: int = 200,
    ) -> tuple[list[DFSecureEntityRoleRequirement], int]:
        q = self.db.query(DFSecureEntityRoleRequirement).filter(
            DFSecureEntityRoleRequirement.is_active.is_(True)
        )
        if module:
            q = q.filter(DFSecureEntityRoleRequirement.module == module)
        if entity_code:
            q = q.filter(DFSecureEntityRoleRequirement.entity_code == entity_code)
        if operation_type:
            q = q.filter(DFSecureEntityRoleRequirement.operation_type == operation_type)
        total = q.count()
        items = q.order_by(
            DFSecureEntityRoleRequirement.module,
            DFSecureEntityRoleRequirement.entity_code,
            DFSecureEntityRoleRequirement.display_order,
        ).offset(skip).limit(limit).all()
        return items, total

    def get_by_id(self, requirement_id: str) -> DFSecureEntityRoleRequirement:
        req = self.db.query(DFSecureEntityRoleRequirement).filter(
            DFSecureEntityRoleRequirement.id == requirement_id
        ).first()
        if not req:
            raise HTTPException(status_code=404, detail="Requirement not found")
        return req

    def create(self, data: dict) -> DFSecureEntityRoleRequirement:
        # Link to role catalog if exists
        role = self.db.query(DFSecureRoleCatalog).filter(
            DFSecureRoleCatalog.role_code == data["role_code"]
        ).first()

        req = DFSecureEntityRoleRequirement(
            entity_code=data["entity_code"],
            entity_name=data["entity_name"],
            module=data["module"],
            operation_type=data["operation_type"],
            operation_name=data["operation_name"],
            fbdi_template=data.get("fbdi_template"),
            ess_job_definition=data.get("ess_job_definition"),
            rest_endpoint=data.get("rest_endpoint"),
            role_id=role.id if role else None,
            role_code=data["role_code"],
            role_requirement=data.get("role_requirement", "REQUIRED"),
            data_access_needed=data.get("data_access_needed", "NONE"),
            notes=data.get("notes"),
            display_order=data.get("display_order", 0),
            is_active=True,
        )
        self.db.add(req)
        self.db.flush()
        return req

    def update(self, requirement_id: str, data: dict) -> DFSecureEntityRoleRequirement:
        req = self.get_by_id(requirement_id)
        for key, value in data.items():
            if value is not None and hasattr(req, key):
                setattr(req, key, value)
        # Re-link role catalog if role_code changed
        if "role_code" in data and data["role_code"] is not None:
            role = self.db.query(DFSecureRoleCatalog).filter(
                DFSecureRoleCatalog.role_code == data["role_code"]
            ).first()
            req.role_id = role.id if role else None
        self.db.flush()
        return req

    def delete(self, requirement_id: str) -> None:
        req = self.get_by_id(requirement_id)
        self.db.delete(req)
        self.db.flush()

    def get_roles_for_entity(self, entity_code: str) -> list[DFSecureEntityRoleRequirement]:
        return self.db.query(DFSecureEntityRoleRequirement).filter(
            DFSecureEntityRoleRequirement.entity_code == entity_code,
            DFSecureEntityRoleRequirement.is_active.is_(True),
        ).order_by(DFSecureEntityRoleRequirement.display_order).all()

    def summary(self) -> list[dict]:
        """Entity summary: entity_code, entity_name, module, role_count, operations."""
        rows = (
            self.db.query(
                DFSecureEntityRoleRequirement.entity_code,
                DFSecureEntityRoleRequirement.entity_name,
                DFSecureEntityRoleRequirement.module,
                func.count(distinct(DFSecureEntityRoleRequirement.role_code)).label("role_count"),
                func.array_agg(distinct(DFSecureEntityRoleRequirement.operation_type)).label("operations"),
            )
            .filter(DFSecureEntityRoleRequirement.is_active.is_(True))
            .group_by(
                DFSecureEntityRoleRequirement.entity_code,
                DFSecureEntityRoleRequirement.entity_name,
                DFSecureEntityRoleRequirement.module,
            )
            .order_by(DFSecureEntityRoleRequirement.module, DFSecureEntityRoleRequirement.entity_code)
            .all()
        )
        return [
            {
                "entity_code": r.entity_code,
                "entity_name": r.entity_name,
                "module": r.module,
                "role_count": r.role_count,
                "operations": r.operations or [],
            }
            for r in rows
        ]

    def modules(self) -> list[dict]:
        """Module summary: module, entity_count, role_count."""
        rows = (
            self.db.query(
                DFSecureEntityRoleRequirement.module,
                func.count(distinct(DFSecureEntityRoleRequirement.entity_code)).label("entity_count"),
                func.count(distinct(DFSecureEntityRoleRequirement.role_code)).label("role_count"),
            )
            .filter(DFSecureEntityRoleRequirement.is_active.is_(True))
            .group_by(DFSecureEntityRoleRequirement.module)
            .order_by(DFSecureEntityRoleRequirement.module)
            .all()
        )
        return [
            {"module": r.module, "entity_count": r.entity_count, "role_count": r.role_count}
            for r in rows
        ]

    def seed_all(self) -> dict:
        """Seed both role catalog and entity-role requirements from built-in JSON."""
        role_svc = RoleService(self.db)

        # Seed roles
        role_file = SEED_DIR / "role_catalog.json"
        if role_file.exists():
            role_data = json.loads(role_file.read_text(encoding="utf-8"))
            role_stats = role_svc.seed_from_data(role_data)
        else:
            role_stats = {"created": 0, "updated": 0}
            logger.warning("Seed file not found: %s", role_file)

        # Seed requirements
        req_file = SEED_DIR / "entity_role_matrix.json"
        if req_file.exists():
            req_data = json.loads(req_file.read_text(encoding="utf-8"))
            req_stats = self._seed_requirements(req_data)
        else:
            req_stats = {"created": 0, "updated": 0}
            logger.warning("Seed file not found: %s", req_file)

        return {
            "roles_created": role_stats["created"],
            "roles_updated": role_stats["updated"],
            "requirements_created": req_stats["created"],
            "requirements_updated": req_stats["updated"],
        }

    def _seed_requirements(self, requirements: list[dict]) -> dict:
        """Seed entity-role requirements from JSON data."""
        created = 0
        updated = 0

        for r in requirements:
            entity_code = r.get("entity_code", "")
            role_code = r.get("role_code", "")
            operation_type = r.get("operation_type", "")
            if not entity_code or not role_code:
                continue

            existing = self.db.query(DFSecureEntityRoleRequirement).filter(
                DFSecureEntityRoleRequirement.entity_code == entity_code,
                DFSecureEntityRoleRequirement.role_code == role_code,
                DFSecureEntityRoleRequirement.operation_type == operation_type,
            ).first()

            # Link to role catalog if exists
            role = self.db.query(DFSecureRoleCatalog).filter(
                DFSecureRoleCatalog.role_code == role_code
            ).first()

            if existing:
                existing.entity_name = r.get("entity_name", existing.entity_name)
                existing.module = r.get("module", existing.module)
                existing.operation_name = r.get("operation_name", existing.operation_name)
                existing.fbdi_template = r.get("fbdi_template", existing.fbdi_template)
                existing.ess_job_definition = r.get("ess_job_definition", existing.ess_job_definition)
                existing.rest_endpoint = r.get("rest_endpoint", existing.rest_endpoint)
                existing.role_requirement = r.get("role_requirement", existing.role_requirement)
                existing.data_access_needed = r.get("data_access_needed", existing.data_access_needed)
                existing.notes = r.get("notes", existing.notes)
                existing.display_order = r.get("display_order", existing.display_order)
                if role:
                    existing.role_id = role.id
                updated += 1
            else:
                req = DFSecureEntityRoleRequirement(
                    entity_code=entity_code,
                    entity_name=r.get("entity_name", entity_code),
                    module=r.get("module", ""),
                    operation_type=operation_type,
                    operation_name=r.get("operation_name", ""),
                    fbdi_template=r.get("fbdi_template"),
                    ess_job_definition=r.get("ess_job_definition"),
                    rest_endpoint=r.get("rest_endpoint"),
                    role_id=role.id if role else None,
                    role_code=role_code,
                    role_requirement=r.get("role_requirement", "REQUIRED"),
                    data_access_needed=r.get("data_access_needed", "NONE"),
                    notes=r.get("notes"),
                    display_order=r.get("display_order", 0),
                    is_active=True,
                )
                self.db.add(req)
                created += 1

        self.db.flush()
        return {"created": created, "updated": updated}
