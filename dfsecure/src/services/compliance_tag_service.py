"""
DFSecure — Compliance Tag Service
CRUD for SOX/ITGC/GDPR/HIPAA/ISO27001 compliance tags, seed from JSON.
"""
import json
import logging
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.models.compliance_tag import DFSecureComplianceTag

logger = logging.getLogger(__name__)

SEED_DIR = Path(__file__).parent.parent.parent / "seed_data"


class ComplianceTagService:
    def __init__(self, db: Session):
        self.db = db

    def list_tags(
        self,
        framework: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 200,
    ) -> tuple[list[DFSecureComplianceTag], int]:
        q = self.db.query(DFSecureComplianceTag)
        if framework:
            q = q.filter(DFSecureComplianceTag.framework == framework)
        if resource_type:
            q = q.filter(DFSecureComplianceTag.resource_type == resource_type)
        if resource_id:
            q = q.filter(DFSecureComplianceTag.resource_id == resource_id)
        if is_active is not None:
            q = q.filter(DFSecureComplianceTag.is_active == is_active)
        total = q.count()
        items = q.order_by(DFSecureComplianceTag.framework, DFSecureComplianceTag.control_id).offset(skip).limit(limit).all()
        return items, total

    def get_tags_for_resource(self, resource_type: str, resource_id: str) -> list[DFSecureComplianceTag]:
        return (
            self.db.query(DFSecureComplianceTag)
            .filter(
                DFSecureComplianceTag.resource_type == resource_type,
                DFSecureComplianceTag.resource_id == resource_id,
                DFSecureComplianceTag.is_active.is_(True),
            )
            .order_by(DFSecureComplianceTag.framework, DFSecureComplianceTag.control_id)
            .all()
        )

    def get_tag(self, tag_id: str) -> DFSecureComplianceTag:
        tag = self.db.query(DFSecureComplianceTag).filter(DFSecureComplianceTag.id == tag_id).first()
        if not tag:
            raise HTTPException(status_code=404, detail="Compliance tag not found")
        return tag

    def create_tag(self, data: dict) -> DFSecureComplianceTag:
        tag = DFSecureComplianceTag(
            framework=data["framework"],
            control_id=data["control_id"],
            control_name=data["control_name"],
            description=data.get("description"),
            resource_type=data.get("resource_type"),
            resource_id=data.get("resource_id"),
            is_active=data.get("is_active", True),
            created_by=data.get("created_by"),
        )
        self.db.add(tag)
        self.db.flush()
        return tag

    def update_tag(self, tag_id: str, data: dict) -> DFSecureComplianceTag:
        tag = self.get_tag(tag_id)
        for field in ("framework", "control_id", "control_name", "description", "resource_type", "resource_id", "is_active"):
            if field in data and data[field] is not None:
                setattr(tag, field, data[field])
        self.db.flush()
        return tag

    def delete_tag(self, tag_id: str) -> None:
        tag = self.get_tag(tag_id)
        self.db.delete(tag)
        self.db.flush()

    def bulk_tag(self, resource_type: str, resource_id: str, tag_ids: list[str]) -> list[DFSecureComplianceTag]:
        """Link existing tags (by ID) to a resource by cloning them with resource_type/resource_id."""
        created = []
        for tid in tag_ids:
            source = self.get_tag(tid)
            tag = DFSecureComplianceTag(
                framework=source.framework,
                control_id=source.control_id,
                control_name=source.control_name,
                description=source.description,
                resource_type=resource_type,
                resource_id=resource_id,
                is_active=True,
                created_by=source.created_by,
            )
            self.db.add(tag)
            created.append(tag)
        self.db.flush()
        return created

    def seed(self) -> dict:
        """Seed compliance tags from built-in JSON."""
        seed_file = SEED_DIR / "compliance_tags.json"
        if not seed_file.exists():
            logger.warning("Seed file not found: %s", seed_file)
            return {"created": 0, "skipped": 0}

        tags_data = json.loads(seed_file.read_text(encoding="utf-8"))
        created = 0
        skipped = 0

        for t in tags_data:
            existing = (
                self.db.query(DFSecureComplianceTag)
                .filter(
                    DFSecureComplianceTag.framework == t["framework"],
                    DFSecureComplianceTag.control_id == t["control_id"],
                    DFSecureComplianceTag.resource_type.is_(None),
                )
                .first()
            )
            if existing:
                skipped += 1
                continue

            self.create_tag(t)
            created += 1

        self.db.flush()
        return {"created": created, "skipped": skipped}
