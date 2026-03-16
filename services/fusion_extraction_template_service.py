"""
FusionExtractionTemplateService — Platform DB service for BIP SQL extraction templates.

Provides CRUD operations on fusion_extraction_templates and SQL validation
against DFMiner's schema discovery.
"""

from typing import Any, Optional

import structlog
from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.fusion_extraction_template import FusionExtractionTemplate

logger = structlog.get_logger(__name__)


class FusionExtractionTemplateService:
    """Service for managing Fusion extraction templates."""

    def __init__(self, db: Session):
        self.db = db

    def list_templates(
        self,
        category: Optional[str] = None,
        active_only: bool = True,
        bip_service: Optional[str] = None,
    ) -> list[FusionExtractionTemplate]:
        """List all templates, optionally filtered by category/active/bip_service."""
        query = self.db.query(FusionExtractionTemplate)

        if active_only:
            query = query.filter(FusionExtractionTemplate.is_active == True)
        if category:
            query = query.filter(FusionExtractionTemplate.object_category == category)
        if bip_service:
            query = query.filter(FusionExtractionTemplate.bip_service == bip_service)

        return (
            query
            .order_by(
                FusionExtractionTemplate.object_category,
                FusionExtractionTemplate.display_order,
            )
            .all()
        )

    def get_template(self, template_id: str) -> FusionExtractionTemplate:
        """Get a single template by ID."""
        template = (
            self.db.query(FusionExtractionTemplate)
            .filter(FusionExtractionTemplate.id == template_id)
            .first()
        )
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Template not found: {template_id}",
            )
        return template

    def get_template_by_object_name(self, object_name: str) -> Optional[FusionExtractionTemplate]:
        """Get a template by its object_name."""
        return (
            self.db.query(FusionExtractionTemplate)
            .filter(FusionExtractionTemplate.object_name == object_name)
            .first()
        )

    def update_template(
        self, template_id: str, updates: dict[str, Any]
    ) -> FusionExtractionTemplate:
        """Update a template (PATCH semantics — only set non-None fields)."""
        template = self.get_template(template_id)

        for field, value in updates.items():
            if value is not None and hasattr(template, field):
                setattr(template, field, value)

        self.db.commit()
        self.db.refresh(template)
        logger.info(
            "fusion_extraction_template.updated",
            template_id=template_id,
            fields=list(updates.keys()),
        )
        return template

    def get_categories(self) -> list[dict[str, Any]]:
        """Get distinct categories with template counts."""
        rows = (
            self.db.query(
                FusionExtractionTemplate.object_category,
                func.count(FusionExtractionTemplate.id).label("count"),
            )
            .group_by(FusionExtractionTemplate.object_category)
            .order_by(FusionExtractionTemplate.object_category)
            .all()
        )
        return [
            {"category": row[0], "count": row[1]}
            for row in rows
        ]
