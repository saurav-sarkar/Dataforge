"""
Rule Field Selection Service — CRUD + auto-suggest for user-driven field mappings.

Users must explicitly map rule fields to source table columns.
TRANSFORMATION mode is blocked until selections are confirmed.
QUALIFICATION mode uses auto-suggestions when no confirmation exists.
"""
import logging
from typing import Optional, List, Dict, Any
from uuid import UUID

from sqlalchemy.orm import Session

from src.models.rules_engine_models import RuleFieldSelection
from src.models.rule_model import Rule
from src.models.table_registry_clientdata_models import SourceTableDefinition
from services.column_alias_service import ColumnAliasService

logger = logging.getLogger(__name__)


class RuleFieldSelectionService:
    """Manages user-driven field selections for rule execution."""

    def __init__(self, platform_db: Session, clientdata_db: Optional[Session] = None):
        self.db = platform_db
        self.clientdata_db = clientdata_db or platform_db

    # ── Required Fields ────────────────────────────────────────

    def get_required_fields(self, rule_id: UUID) -> Dict[str, Any]:
        """
        Extract the fields a rule handler expects from its config.
        Returns { rule_id, rule_code, rule_name, required_fields: [...] }.
        """
        rule = self.db.query(Rule).filter(Rule.id == rule_id).first()
        if not rule:
            return {"rule_id": str(rule_id), "rule_code": "", "rule_name": "", "required_fields": []}

        rule_def = rule.rule_definition or {}
        config = rule_def.get('config', {})
        fields = []

        # Single source/target field references
        for key, label in [
            ('source_field', 'Source Field'),
            ('target_field', 'Target Field'),
            ('flag_field', 'Flag Field'),
        ]:
            if key in config:
                fields.append({
                    "field_key": key,
                    "field_label": label,
                    "current_value": config[key],
                    "is_multi": False,
                })

        # Multi-field references
        for key, label in [
            ('apply_to_fields', 'Apply to Fields'),
            ('required_fields', 'Required Fields'),
        ]:
            val = config.get(key)
            if val:
                fields.append({
                    "field_key": key,
                    "field_label": label,
                    "current_value": val if isinstance(val, list) else [val],
                    "is_multi": True,
                })

        return {
            "rule_id": str(rule.id),
            "rule_code": rule.rule_code,
            "rule_name": rule.rule_name,
            "required_fields": fields,
        }

    # ── Auto-Suggestions ──────────────────────────────────────

    def get_suggestions(
        self, rule_id: UUID, source_table_id: UUID
    ) -> Dict[str, Any]:
        """
        Use the column alias thesaurus to suggest which source columns
        match each field the rule expects.
        """
        rule = self.db.query(Rule).filter(Rule.id == rule_id).first()
        if not rule:
            return {"rule_id": str(rule_id), "source_table_id": str(source_table_id), "suggestions": []}

        # Get source columns
        source_columns = self._get_source_columns(source_table_id)
        source_lower_map = {col.lower(): col for col in source_columns}

        # Build thesaurus lookup
        alias_lookup = ColumnAliasService(self.db).build_alias_lookup()

        rule_def = rule.rule_definition or {}
        config = rule_def.get('config', {})
        suggestions = []

        # Check each config field reference
        field_keys = []
        for key in ('source_field', 'target_field', 'flag_field'):
            if key in config:
                field_keys.append((key, config[key], False))
        for key in ('apply_to_fields', 'required_fields'):
            val = config.get(key)
            if val:
                vals = val if isinstance(val, list) else [val]
                for v in vals:
                    field_keys.append((key, v, True))

        for field_key, expected_name, is_multi in field_keys:
            expected_lower = expected_name.lower() if isinstance(expected_name, str) else str(expected_name).lower()

            # Direct match
            if expected_lower in source_lower_map:
                suggestions.append({
                    "field_key": field_key,
                    "suggested_column": source_lower_map[expected_lower],
                    "all_candidates": [source_lower_map[expected_lower]],
                    "confidence": "high",
                })
                continue

            # Thesaurus match
            aliases = alias_lookup.get(expected_lower, set())
            candidates = []
            for alias in aliases:
                if alias in source_lower_map:
                    candidates.append(source_lower_map[alias])

            if candidates:
                suggestions.append({
                    "field_key": field_key,
                    "suggested_column": candidates[0],
                    "all_candidates": candidates,
                    "confidence": "medium",
                })
            else:
                suggestions.append({
                    "field_key": field_key,
                    "suggested_column": None,
                    "all_candidates": [],
                    "confidence": "low",
                })

        return {
            "rule_id": str(rule_id),
            "source_table_id": str(source_table_id),
            "suggestions": suggestions,
        }

    # ── CRUD ──────────────────────────────────────────────────

    def list_selections(
        self, project_id: UUID, source_table_id: UUID
    ) -> List[RuleFieldSelection]:
        """Get all field selections for a project + source table."""
        return (
            self.db.query(RuleFieldSelection)
            .filter(
                RuleFieldSelection.project_id == project_id,
                RuleFieldSelection.source_table_id == source_table_id,
            )
            .all()
        )

    def get_selection(
        self, project_id: UUID, rule_id: UUID, source_table_id: UUID
    ) -> Optional[RuleFieldSelection]:
        """Get a specific field selection."""
        return (
            self.db.query(RuleFieldSelection)
            .filter(
                RuleFieldSelection.project_id == project_id,
                RuleFieldSelection.rule_id == rule_id,
                RuleFieldSelection.source_table_id == source_table_id,
            )
            .first()
        )

    def upsert_selection(
        self,
        project_id: UUID,
        rule_id: UUID,
        source_table_id: UUID,
        field_mappings: Dict[str, Any],
        is_confirmed: bool = False,
        created_by: Optional[str] = None,
    ) -> RuleFieldSelection:
        """Create or update a field selection."""
        existing = self.get_selection(project_id, rule_id, source_table_id)

        if existing:
            existing.field_mappings = field_mappings
            existing.is_confirmed = is_confirmed
            self.db.commit()
            self.db.refresh(existing)
            return existing

        # Also compute and store auto-suggestions
        auto_suggestions = self.get_suggestions(rule_id, source_table_id)

        selection = RuleFieldSelection(
            project_id=project_id,
            rule_id=rule_id,
            source_table_id=source_table_id,
            field_mappings=field_mappings,
            is_confirmed=is_confirmed,
            auto_suggestions=auto_suggestions,
            created_by=created_by,
        )
        self.db.add(selection)
        self.db.commit()
        self.db.refresh(selection)
        return selection

    def get_confirmed_selections_map(
        self, project_id: UUID, source_table_id: UUID
    ) -> Dict[UUID, RuleFieldSelection]:
        """
        Return a map of { rule_id: RuleFieldSelection } for all confirmed
        selections for this project + source table. Used by executor.
        """
        selections = (
            self.db.query(RuleFieldSelection)
            .filter(
                RuleFieldSelection.project_id == project_id,
                RuleFieldSelection.source_table_id == source_table_id,
            )
            .all()
        )
        return {s.rule_id: s for s in selections}

    # ── Source Columns ────────────────────────────────────────

    def get_source_columns(self, source_table_id: UUID) -> List[Dict[str, Any]]:
        """Get column names from a source table definition."""
        columns = self._get_source_columns(source_table_id)
        return [{"name": col, "position": i + 1} for i, col in enumerate(columns)]

    def _get_source_columns(self, source_table_id: UUID) -> List[str]:
        """Get raw column name list from source table definition."""
        st = (
            self.clientdata_db.query(SourceTableDefinition)
            .filter(SourceTableDefinition.id == source_table_id)
            .first()
        )
        if not st or not st.column_definitions:
            return []

        col_defs = st.column_definitions
        if isinstance(col_defs, list):
            return [cd.get('name', cd.get('column_name', '')) for cd in col_defs if isinstance(cd, dict)]
        return []
