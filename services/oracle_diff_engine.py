"""
Oracle Diff Engine

Compares discovered Oracle Fusion resources against the existing endpoint repository.
Produces field-level diffs and detects breaking changes.
"""

import logging
from typing import Any, Dict, List, Optional, Set
from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy.orm import Session

from src.models.oracle_fusion_models import OracleFusionEndpoint, OracleFusionSchema
from src.models.organization_models import EntityType

logger = logging.getLogger(__name__)


@dataclass
class FieldDiff:
    """A single field-level change."""
    field_name: str
    change_type: str  # added, removed, modified
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    is_breaking: bool = False


@dataclass
class ResourceDiff:
    """Diff result for a single resource."""
    resource_name: str
    action: str  # new, updated, unchanged, deprecated
    matched_endpoint_id: Optional[UUID] = None
    matched_entity_type_id: Optional[UUID] = None
    field_diffs: List[FieldDiff] = field(default_factory=list)
    is_breaking_change: bool = False
    summary: str = ""


class OracleDiffEngine:
    """
    Compares discovered resources against existing oracle_fusion_endpoints
    and entity_types to determine what is new, updated, unchanged, or deprecated.
    """

    def __init__(self, db: Session):
        self.db = db
        self._endpoint_cache: Dict[str, OracleFusionEndpoint] = {}
        self._entity_cache: Dict[str, EntityType] = {}
        self._schema_cache: Dict[str, OracleFusionSchema] = {}

    def load_existing(self, erp_system_id: Optional[UUID] = None):
        """Pre-load existing endpoints and entity types for comparison."""
        # Load endpoints
        query = self.db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.is_active == True  # noqa: E712
        )
        if erp_system_id:
            query = query.filter(OracleFusionEndpoint.erp_system_id == erp_system_id)

        for ep in query.all():
            # Index by resource name extracted from URL
            resource_name = self._extract_resource_from_url(ep.rest_endpoint_url or "")
            if resource_name:
                self._endpoint_cache[resource_name] = ep
            # Also index by endpoint_code for exact matching
            self._endpoint_cache[ep.endpoint_code] = ep

        # Load entity types
        entity_query = self.db.query(EntityType).filter(
            EntityType.is_active == True  # noqa: E712
        )
        for et in entity_query.all():
            self._entity_cache[et.entity_code] = et
            if et.oracle_resource_name:
                self._entity_cache[et.oracle_resource_name] = et

        # Load schemas
        for schema in self.db.query(OracleFusionSchema).filter(OracleFusionSchema.is_latest == True).all():  # noqa: E712
            self._schema_cache[schema.endpoint_code] = schema

        logger.info(
            f"Loaded {len(self._endpoint_cache)} endpoints, "
            f"{len(self._entity_cache)} entity types, "
            f"{len(self._schema_cache)} schemas for diffing"
        )

    def diff_resource(
        self,
        resource_name: str,
        discovered_fields: List[Dict[str, Any]],
        entity_code: Optional[str] = None,
    ) -> ResourceDiff:
        """
        Diff a single discovered resource against the existing repo.

        Returns a ResourceDiff with action and field-level changes.
        """
        # Try to match existing endpoint
        existing_ep = self._endpoint_cache.get(resource_name)
        existing_entity = None
        if entity_code:
            existing_entity = self._entity_cache.get(entity_code)

        # No match → NEW
        if existing_ep is None and existing_entity is None:
            return ResourceDiff(
                resource_name=resource_name,
                action="new",
                summary=f"New resource: {resource_name}",
            )

        # Match found → compare schemas
        existing_schema = None
        if existing_ep and hasattr(existing_ep, "endpoint_code"):
            existing_schema = self._schema_cache.get(existing_ep.endpoint_code)

        if existing_schema is None:
            # We have an endpoint but no schema to compare → treat as updated
            return ResourceDiff(
                resource_name=resource_name,
                action="updated",
                matched_endpoint_id=existing_ep.id if existing_ep else None,
                matched_entity_type_id=existing_entity.id if existing_entity else None,
                summary=f"Endpoint exists but no schema to diff: {resource_name}",
            )

        # Compare fields
        existing_fields = existing_schema.fields or []
        field_diffs = self._diff_fields(existing_fields, discovered_fields)

        if not field_diffs:
            return ResourceDiff(
                resource_name=resource_name,
                action="unchanged",
                matched_endpoint_id=existing_ep.id if existing_ep else None,
                matched_entity_type_id=existing_entity.id if existing_entity else None,
                summary=f"No changes detected for {resource_name}",
            )

        is_breaking = any(d.is_breaking for d in field_diffs)
        return ResourceDiff(
            resource_name=resource_name,
            action="updated",
            matched_endpoint_id=existing_ep.id if existing_ep else None,
            matched_entity_type_id=existing_entity.id if existing_entity else None,
            field_diffs=field_diffs,
            is_breaking_change=is_breaking,
            summary=self._build_diff_summary(field_diffs),
        )

    def diff_batch(
        self,
        resources: List[Dict[str, Any]],
    ) -> List[ResourceDiff]:
        """Diff a batch of discovered resources."""
        diffs = []
        for r in resources:
            diff = self.diff_resource(
                resource_name=r.get("name", ""),
                discovered_fields=r.get("fields", []),
                entity_code=r.get("entity_code"),
            )
            diffs.append(diff)
        return diffs

    def find_deprecated(
        self, discovered_names: Set[str]
    ) -> List[ResourceDiff]:
        """Find existing endpoints not present in discovery results."""
        deprecated = []
        for name, ep in self._endpoint_cache.items():
            # Skip code-based keys (only check URL-extracted resource names)
            if "_" in name and name == name.upper():
                continue
            if name not in discovered_names:
                deprecated.append(ResourceDiff(
                    resource_name=name,
                    action="deprecated",
                    matched_endpoint_id=ep.id if isinstance(ep, OracleFusionEndpoint) else None,
                    summary=f"Endpoint not found in current discovery: {name}",
                ))
        return deprecated

    # ──────────────────────────────────────────────────────────
    # Private helpers
    # ──────────────────────────────────────────────────────────

    @staticmethod
    def _diff_fields(
        existing: List[Dict[str, Any]],
        discovered: List[Dict[str, Any]],
    ) -> List[FieldDiff]:
        """Compare two lists of field definitions."""
        diffs = []

        existing_map = {f.get("name", ""): f for f in existing if isinstance(f, dict)}
        discovered_map = {f.get("name", ""): f for f in discovered if isinstance(f, dict)}

        # Added fields
        for name in discovered_map:
            if name not in existing_map:
                diffs.append(FieldDiff(
                    field_name=name,
                    change_type="added",
                    new_value=discovered_map[name],
                ))

        # Removed fields (potentially breaking)
        for name in existing_map:
            if name not in discovered_map:
                diffs.append(FieldDiff(
                    field_name=name,
                    change_type="removed",
                    old_value=existing_map[name],
                    is_breaking=existing_map[name].get("required", False),
                ))

        # Modified fields
        for name in existing_map:
            if name in discovered_map:
                old = existing_map[name]
                new = discovered_map[name]
                if old != new:
                    # Check if type changed (breaking)
                    type_changed = old.get("type") != new.get("type")
                    required_added = not old.get("required") and new.get("required")
                    diffs.append(FieldDiff(
                        field_name=name,
                        change_type="modified",
                        old_value=old,
                        new_value=new,
                        is_breaking=type_changed or required_added,
                    ))

        return diffs

    @staticmethod
    def _build_diff_summary(field_diffs: List[FieldDiff]) -> str:
        """Build a human-readable diff summary."""
        added = sum(1 for d in field_diffs if d.change_type == "added")
        removed = sum(1 for d in field_diffs if d.change_type == "removed")
        modified = sum(1 for d in field_diffs if d.change_type == "modified")
        breaking = sum(1 for d in field_diffs if d.is_breaking)

        parts = []
        if added:
            parts.append(f"+{added} fields")
        if removed:
            parts.append(f"-{removed} fields")
        if modified:
            parts.append(f"~{modified} fields")
        if breaking:
            parts.append(f"({breaking} breaking)")

        return ", ".join(parts) if parts else "No changes"

    @staticmethod
    def _extract_resource_from_url(url: str) -> Optional[str]:
        """Extract resource name from an endpoint URL template."""
        if not url:
            return None
        # Strip {pod_base_url} prefix and version
        parts = url.replace("{pod_base_url}", "").split("/")
        # Find the last meaningful segment
        for segment in reversed(parts):
            if segment and not segment.startswith("{") and segment not in ("resources", "child"):
                return segment
        return None
