"""
SnapshotDiffService — Compare two Fusion snapshots.

Phase 7 of Reference Data Framework.
Provides object-level summary diffs and record-level diffs for specific object types.
"""

from typing import Any, Optional
from uuid import UUID

import structlog
from sqlalchemy import text
from sqlalchemy.orm import Session

from services.fusion_extraction_template_service import FusionExtractionTemplateService
from services.fusion_snapshot_service import FusionSnapshotService
from src.models.ref_fusion_models import RefSnapshotObject

logger = structlog.get_logger(__name__)


class SnapshotDiffService:
    """Compare two snapshots of the same Fusion instance."""

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
        self.snapshot_svc = FusionSnapshotService(clientdata_db)
        self.template_svc = FusionExtractionTemplateService(platform_db)

    def diff_snapshots(
        self,
        base_snapshot_id: str,
        compare_snapshot_id: str,
    ) -> dict[str, Any]:
        """
        Compare two snapshots — per-object summary.
        Returns object-level differences (ADDED, REMOVED, CHANGED, UNCHANGED).
        """
        # Validate snapshots exist
        base = self.snapshot_svc.get_snapshot(base_snapshot_id)
        if not base:
            raise ValueError(f"Base snapshot not found: {base_snapshot_id}")

        compare = self.snapshot_svc.get_snapshot(compare_snapshot_id)
        if not compare:
            raise ValueError(f"Compare snapshot not found: {compare_snapshot_id}")

        # Load objects from both snapshots
        base_objects = self.snapshot_svc.list_snapshot_objects(base_snapshot_id)
        compare_objects = self.snapshot_svc.list_snapshot_objects(compare_snapshot_id)

        # Index by object_name
        base_map: dict[str, RefSnapshotObject] = {
            o.object_name: o for o in base_objects
        }
        compare_map: dict[str, RefSnapshotObject] = {
            o.object_name: o for o in compare_objects
        }

        all_names = set(base_map.keys()) | set(compare_map.keys())

        summary = []
        total_added = 0
        total_removed = 0
        total_changed = 0
        total_unchanged = 0

        for name in sorted(all_names):
            base_obj = base_map.get(name)
            compare_obj = compare_map.get(name)

            base_count = base_obj.record_count if base_obj else 0
            compare_count = compare_obj.record_count if compare_obj else 0
            category = (
                (compare_obj or base_obj).object_category
                if (compare_obj or base_obj) else None
            )

            if base_obj and not compare_obj:
                diff_status = "REMOVED"
                total_removed += 1
            elif compare_obj and not base_obj:
                diff_status = "ADDED"
                total_added += 1
            elif base_count != compare_count:
                diff_status = "CHANGED"
                total_changed += 1
            else:
                diff_status = "UNCHANGED"
                total_unchanged += 1

            summary.append({
                "object_name": name,
                "object_category": category,
                "base_count": base_count,
                "compare_count": compare_count,
                "status": diff_status,
            })

        return {
            "base_snapshot_id": base_snapshot_id,
            "compare_snapshot_id": compare_snapshot_id,
            "summary": summary,
            "total_added": total_added,
            "total_removed": total_removed,
            "total_changed": total_changed,
            "total_unchanged": total_unchanged,
        }

    def diff_records(
        self,
        base_snapshot_id: str,
        compare_snapshot_id: str,
        object_name: str,
        limit: int = 500,
    ) -> dict[str, Any]:
        """
        Record-level diff for a specific object type.
        Uses the template's natural_keys to identify matching records.
        """
        # Get template for this object (Platform DB)
        template = self.template_svc.get_template_by_object_name(object_name)
        if not template:
            raise ValueError(f"No template found for object: {object_name}")

        target_table = template.target_table
        natural_keys = template.natural_keys or []

        if not natural_keys:
            raise ValueError(
                f"Template '{object_name}' has no natural_keys defined for diff"
            )

        # Get all value columns from column_mapping (exclude lookup cols)
        column_mapping = template.column_mapping or {}
        value_cols = [
            col for col in column_mapping.values()
            if not col.startswith("_lookup_") and col not in natural_keys
        ]

        # Build natural key expression
        nk_cols = ", ".join(natural_keys)

        # Query base records
        base_records = self._fetch_records(
            target_table, base_snapshot_id, natural_keys, value_cols,
        )
        # Query compare records
        compare_records = self._fetch_records(
            target_table, compare_snapshot_id, natural_keys, value_cols,
        )

        # Build diffs
        records = []
        added = 0
        removed = 0
        modified = 0

        # Index by natural key tuple
        base_by_key = {self._make_key(r, natural_keys): r for r in base_records}
        compare_by_key = {self._make_key(r, natural_keys): r for r in compare_records}

        all_keys = set(base_by_key.keys()) | set(compare_by_key.keys())

        for key in sorted(all_keys):
            if len(records) >= limit:
                break

            base_rec = base_by_key.get(key)
            compare_rec = compare_by_key.get(key)
            nk_dict = dict(zip(natural_keys, key))

            if base_rec and not compare_rec:
                records.append({
                    "natural_key": nk_dict,
                    "status": "REMOVED",
                    "changes": None,
                })
                removed += 1

            elif compare_rec and not base_rec:
                records.append({
                    "natural_key": nk_dict,
                    "status": "ADDED",
                    "changes": None,
                })
                added += 1

            else:
                # Both exist — check for changes
                changes = {}
                for col in value_cols:
                    old_val = base_rec.get(col)
                    new_val = compare_rec.get(col)
                    if str(old_val) != str(new_val):
                        changes[col] = {"old": old_val, "new": new_val}

                if changes:
                    records.append({
                        "natural_key": nk_dict,
                        "status": "MODIFIED",
                        "changes": changes,
                    })
                    modified += 1

        return {
            "object_name": object_name,
            "added": added,
            "removed": removed,
            "modified": modified,
            "records": records,
        }

    def _fetch_records(
        self,
        target_table: str,
        snapshot_id: str,
        natural_keys: list[str],
        value_cols: list[str],
    ) -> list[dict[str, Any]]:
        """Fetch records from a ref_fusion_* table for a given snapshot."""
        all_cols = natural_keys + value_cols
        col_list = ", ".join(all_cols)

        sql = text(
            f"SELECT {col_list} FROM {target_table} "
            f"WHERE snapshot_id = :snapshot_id "
            f"ORDER BY {', '.join(natural_keys)}"
        )

        result = self.clientdata_db.execute(
            sql, {"snapshot_id": snapshot_id}
        )
        rows = result.fetchall()

        return [dict(zip(all_cols, row)) for row in rows]

    @staticmethod
    def _make_key(record: dict, keys: list[str]) -> tuple:
        """Create a hashable key from a record's natural key columns."""
        return tuple(str(record.get(k, "")) for k in keys)
