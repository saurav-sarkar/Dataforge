"""
DFMiner -- Seed Pack Service
CRUD + queries for DFMinerSeedPackMapping.
"""
from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.models.seed_pack_mapping import DFMinerSeedPackMapping

logger = logging.getLogger(__name__)


class SeedPackService:
    """CRUD and queries for seed pack mappings."""

    def __init__(self, db: Session):
        self.db = db

    def list(
        self,
        connector_type: str | None = None,
        entity_code: str | None = None,
        domain: str | None = None,
        category: str | None = None,
        erp_system_id: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[DFMinerSeedPackMapping], int]:
        q = self.db.query(DFMinerSeedPackMapping)
        if connector_type:
            q = q.filter(DFMinerSeedPackMapping.connector_type == connector_type.upper())
        if entity_code:
            q = q.filter(DFMinerSeedPackMapping.entity_code == entity_code.upper())
        if domain:
            q = q.filter(DFMinerSeedPackMapping.domain == domain.upper())
        if category:
            q = q.filter(DFMinerSeedPackMapping.category == category.upper())
        if erp_system_id:
            q = q.filter(DFMinerSeedPackMapping.erp_system_id == erp_system_id)
        total = q.count()
        items = (
            q.order_by(DFMinerSeedPackMapping.priority, DFMinerSeedPackMapping.display_name)
            .offset(skip)
            .limit(limit)
            .all()
        )
        return items, total

    def get_by_system(
        self,
        connector_type: str,
        domain: str | None = None,
        category: str | None = None,
    ) -> list[DFMinerSeedPackMapping]:
        q = self.db.query(DFMinerSeedPackMapping).filter(
            DFMinerSeedPackMapping.connector_type == connector_type.upper(),
        )
        if domain:
            q = q.filter(DFMinerSeedPackMapping.domain == domain.upper())
        if category:
            q = q.filter(DFMinerSeedPackMapping.category == category.upper())
        return (
            q.order_by(DFMinerSeedPackMapping.priority, DFMinerSeedPackMapping.display_name)
            .all()
        )

    def get(self, mapping_id: str) -> DFMinerSeedPackMapping:
        mapping = (
            self.db.query(DFMinerSeedPackMapping)
            .filter(DFMinerSeedPackMapping.id == mapping_id)
            .first()
        )
        if not mapping:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Seed pack mapping not found",
            )
        return mapping

    def create(self, data: dict[str, Any], user_id: str) -> DFMinerSeedPackMapping:
        mapping = DFMinerSeedPackMapping(
            id=str(uuid4()),
            connector_type=data["connector_type"].upper(),
            erp_system_id=data.get("erp_system_id"),
            source_object_name=data["source_object_name"],
            source_object_type=data.get("source_object_type", "TABLE"),
            source_module=data.get("source_module"),
            entity_type_id=data.get("entity_type_id"),
            entity_code=data["entity_code"].upper(),
            default_query=data.get("default_query"),
            default_columns=data.get("default_columns"),
            column_mappings=data.get("column_mappings"),
            default_filters=data.get("default_filters"),
            expected_row_range=data.get("expected_row_range"),
            display_name=data["display_name"],
            category=data.get("category"),
            domain=data.get("domain"),
            priority=data.get("priority", 100),
            is_system=False,  # user-created
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(mapping)
        self.db.flush()
        return mapping

    def update(
        self, mapping_id: str, data: dict[str, Any], user_id: str,
    ) -> DFMinerSeedPackMapping:
        mapping = self.get(mapping_id)
        if mapping.is_system:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="System seed pack mappings cannot be modified",
            )
        updatable = [
            "source_object_name", "source_object_type", "source_module",
            "entity_type_id", "entity_code", "default_query",
            "default_columns", "column_mappings", "default_filters",
            "expected_row_range", "display_name", "category", "domain",
            "priority",
        ]
        for f in updatable:
            if f in data:
                setattr(mapping, f, data[f])
        mapping.updated_by = user_id
        self.db.flush()
        return mapping

    def delete(self, mapping_id: str) -> None:
        mapping = self.get(mapping_id)
        if mapping.is_system:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="System seed pack mappings cannot be deleted",
            )
        self.db.delete(mapping)
        self.db.flush()
