"""
Column Alias Service — CRUD + alias lookup for D2 scoring.
"""
import logging
from typing import Optional
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.models.column_alias_models import ColumnAliasGroup, ColumnAliasEntry

logger = logging.getLogger(__name__)


class ColumnAliasService:
    """Manages column alias groups and builds lookup maps for scoring."""

    def __init__(self, db: Session):
        self.db = db

    # ── Read ───────────────────────────────────────────────────

    def list_groups(self) -> list[ColumnAliasGroup]:
        return (
            self.db.query(ColumnAliasGroup)
            .order_by(ColumnAliasGroup.group_name)
            .all()
        )

    def get_group(self, group_id: UUID) -> Optional[ColumnAliasGroup]:
        return self.db.query(ColumnAliasGroup).filter(
            ColumnAliasGroup.id == str(group_id)
        ).first()

    # ── Create ─────────────────────────────────────────────────

    def create_group(
        self,
        group_name: str,
        description: Optional[str] = None,
        entries: Optional[list[str]] = None,
    ) -> ColumnAliasGroup:
        existing = self.db.query(ColumnAliasGroup).filter(
            ColumnAliasGroup.group_name == group_name
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail=f"Group '{group_name}' already exists")

        group = ColumnAliasGroup(group_name=group_name, description=description)
        self.db.add(group)
        self.db.flush()

        if entries:
            seen = set()
            for col_name in entries:
                col_lower = str(col_name).strip()
                if col_lower and col_lower.lower() not in seen:
                    seen.add(col_lower.lower())
                    entry = ColumnAliasEntry(group_id=group.id, col_name=col_lower)
                    self.db.add(entry)

        self.db.commit()
        self.db.refresh(group)
        return group

    # ── Update ─────────────────────────────────────────────────

    def update_group(self, group_id: UUID, data: dict) -> Optional[ColumnAliasGroup]:
        group = self.get_group(group_id)
        if not group:
            return None

        for key, val in data.items():
            if val is not None and hasattr(group, key):
                setattr(group, key, val)

        self.db.commit()
        self.db.refresh(group)
        return group

    # ── Delete ─────────────────────────────────────────────────

    def delete_group(self, group_id: UUID) -> bool:
        group = self.get_group(group_id)
        if not group:
            return False
        self.db.delete(group)
        self.db.commit()
        return True

    # ── Entry Management ───────────────────────────────────────

    def add_entry(self, group_id: UUID, col_name: str) -> ColumnAliasEntry:
        group = self.get_group(group_id)
        if not group:
            raise HTTPException(status_code=404, detail=f"Group {group_id} not found")

        col_name = str(col_name).strip()
        existing = self.db.query(ColumnAliasEntry).filter(
            ColumnAliasEntry.group_id == str(group_id),
            ColumnAliasEntry.col_name == col_name,
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail=f"Entry '{col_name}' already exists in group")

        entry = ColumnAliasEntry(group_id=str(group_id), col_name=col_name)
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def remove_entry(self, group_id: UUID, entry_id: UUID) -> bool:
        entry = self.db.query(ColumnAliasEntry).filter(
            ColumnAliasEntry.id == str(entry_id),
            ColumnAliasEntry.group_id == str(group_id),
        ).first()
        if not entry:
            return False
        self.db.delete(entry)
        self.db.commit()
        return True

    # ── Auto-Map from Profile ───────────────────────────────────

    def auto_map_from_profile(
        self,
        column_names: list[str],
        entity_label: str | None = None,
    ) -> dict:
        """
        Auto-map file columns into the alias thesaurus.

        For each column name that doesn't already exist in any alias group,
        creates a new group with the column name as both group_name and
        first entry. Returns summary of created/skipped.
        """
        # Build set of all existing entries (case-insensitive)
        all_entries = self.db.query(ColumnAliasEntry).all()
        existing_names = {e.col_name.lower().strip() for e in all_entries}

        created_groups = []
        skipped_columns = []

        for col_name in column_names:
            col_clean = str(col_name).strip()
            col_key = col_clean.lower()

            if not col_clean:
                continue

            if col_key in existing_names:
                skipped_columns.append(col_clean)
                continue

            # Create a new alias group
            group_label = col_clean.replace('_', ' ').title()
            if entity_label:
                group_label = f"{entity_label} — {group_label}"

            # Check if group_name already exists (edge case)
            existing_group = self.db.query(ColumnAliasGroup).filter(
                ColumnAliasGroup.group_name == group_label
            ).first()
            if existing_group:
                # Just add the entry to the existing group
                entry = ColumnAliasEntry(group_id=existing_group.id, col_name=col_clean)
                self.db.add(entry)
                existing_names.add(col_key)
                skipped_columns.append(col_clean)
                continue

            group = ColumnAliasGroup(group_name=group_label, description=f"Auto-mapped from file column '{col_clean}'")
            self.db.add(group)
            self.db.flush()

            entry = ColumnAliasEntry(group_id=group.id, col_name=col_clean)
            self.db.add(entry)

            existing_names.add(col_key)
            created_groups.append({
                'group_name': group_label,
                'col_name': col_clean,
            })

        self.db.commit()

        return {
            'created_count': len(created_groups),
            'skipped_count': len(skipped_columns),
            'created_groups': created_groups,
            'skipped_columns': skipped_columns,
        }

    # ── Alias Lookup (used by D2 scoring) ──────────────────────

    def build_alias_lookup(self) -> dict[str, set[str]]:
        """
        Build a lookup dict: { lower(col_name): set(lower(all_aliases_in_same_group)) }.

        For each alias group, every entry maps to all other entries in that group.
        """
        groups = (
            self.db.query(ColumnAliasGroup)
            .all()
        )

        lookup: dict[str, set[str]] = {}
        for group in groups:
            all_names = {e.col_name.lower().strip() for e in group.entries}
            for name in all_names:
                if name not in lookup:
                    lookup[name] = set()
                lookup[name].update(all_names)

        return lookup
