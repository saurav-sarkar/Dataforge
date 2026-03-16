"""
DFMiner — Data Masking Service
Applies column-level masking to query results for data protection.
Post-processing approach (not SQL rewriting) — applied after BIP returns results.
"""
from __future__ import annotations

import hashlib
import logging

from sqlalchemy.orm import Session

from src.models.data_masking_rule import DFMinerDataMaskingRule
from src.schemas.data_masking_rule import (
    DataMaskingRuleCreate,
    DataMaskingRuleUpdate,
    DataMaskingRuleResponse,
    DataMaskingRuleListResponse,
)
from src.services.table_access_service import extract_tables, _match_pattern

logger = logging.getLogger(__name__)


class DataMaskingService:
    def __init__(self, db: Session):
        self.db = db

    # ── CRUD ────────────────────────────────────────────────────────────────

    def create(self, data: DataMaskingRuleCreate, user_id: str) -> DFMinerDataMaskingRule:
        rule = DFMinerDataMaskingRule(
            connection_id=data.connection_id,
            table_pattern=data.table_pattern,
            column_pattern=data.column_pattern,
            masking_type=data.masking_type,
            masking_config=data.masking_config,
            reason=data.reason,
            is_active=data.is_active,
            priority=data.priority,
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(rule)
        self.db.flush()
        return rule

    def update(
        self, rule_id: str, data: DataMaskingRuleUpdate, user_id: str
    ) -> DFMinerDataMaskingRule | None:
        rule = self.db.query(DFMinerDataMaskingRule).filter_by(id=rule_id).first()
        if not rule:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(rule, field, value)
        rule.updated_by = user_id
        self.db.flush()
        return rule

    def delete(self, rule_id: str) -> bool:
        rule = self.db.query(DFMinerDataMaskingRule).filter_by(id=rule_id).first()
        if not rule:
            return False
        self.db.delete(rule)
        self.db.flush()
        return True

    def list(
        self,
        connection_id: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> DataMaskingRuleListResponse:
        q = self.db.query(DFMinerDataMaskingRule)
        if connection_id:
            q = q.filter(DFMinerDataMaskingRule.connection_id == connection_id)

        total = q.count()
        items = (
            q.order_by(DFMinerDataMaskingRule.priority.desc(), DFMinerDataMaskingRule.created_at)
            .offset(skip)
            .limit(limit)
            .all()
        )
        return DataMaskingRuleListResponse(
            items=[DataMaskingRuleResponse.model_validate(r) for r in items],
            total=total,
            skip=skip,
            limit=limit,
        )

    # ── Masking Engine ──────────────────────────────────────────────────────

    def apply_masking(
        self,
        connection_id: str,
        sql: str,
        columns: list[str],
        rows: list[list],
    ) -> list[list]:
        """Apply masking rules to query result columns. Returns masked rows."""
        # Load active rules: connection-specific + global
        rules = (
            self.db.query(DFMinerDataMaskingRule)
            .filter(
                DFMinerDataMaskingRule.is_active == True,
                (DFMinerDataMaskingRule.connection_id == connection_id)
                | (DFMinerDataMaskingRule.connection_id.is_(None)),
            )
            .order_by(DFMinerDataMaskingRule.priority.desc())
            .all()
        )

        if not rules:
            return rows

        tables = extract_tables(sql)

        # Build column→masking_type map
        column_masks: dict[int, tuple[str, dict]] = {}  # col_index → (type, config)

        for col_idx, col_name in enumerate(columns):
            best_priority = -1
            best_mask = None
            for rule in rules:
                # Check if any extracted table matches the rule's table pattern
                table_match = any(
                    _match_pattern(t, rule.table_pattern) for t in tables
                )
                if not table_match:
                    continue
                # Check column pattern
                if _match_pattern(col_name.upper(), rule.column_pattern.upper()):
                    if rule.priority > best_priority:
                        best_priority = rule.priority
                        best_mask = (rule.masking_type, rule.masking_config or {})

            if best_mask:
                column_masks[col_idx] = best_mask

        if not column_masks:
            return rows

        logger.info(
            "Applying data masking to %d columns: %s",
            len(column_masks),
            {columns[i]: m[0] for i, m in column_masks.items()},
        )

        # Apply masking
        masked_rows = []
        for row in rows:
            new_row = list(row)
            for col_idx, (mask_type, config) in column_masks.items():
                if col_idx < len(new_row):
                    new_row[col_idx] = _mask_value(new_row[col_idx], mask_type, config)
            masked_rows.append(new_row)

        return masked_rows


def _mask_value(value, masking_type: str, config: dict):
    """Apply a masking function to a single value."""
    if value is None:
        return None

    if masking_type == "full":
        return "***"
    elif masking_type == "partial":
        return _mask_partial(str(value), config)
    elif masking_type == "hash":
        return _mask_hash(str(value))
    elif masking_type == "null":
        return None
    elif masking_type == "redact":
        return config.get("replacement", "[REDACTED]")
    else:
        return "***"


def _mask_partial(value: str, config: dict) -> str:
    """Show first N and last N characters, mask the rest."""
    show_first = config.get("show_first", 0)
    show_last = config.get("show_last", 0)

    if len(value) <= show_first + show_last:
        return "***"

    prefix = value[:show_first] if show_first > 0 else ""
    suffix = value[-show_last:] if show_last > 0 else ""
    masked_len = len(value) - show_first - show_last
    return prefix + "*" * min(masked_len, 10) + suffix


def _mask_hash(value: str) -> str:
    """Return truncated SHA-256 hash."""
    return hashlib.sha256(value.encode()).hexdigest()[:12]
