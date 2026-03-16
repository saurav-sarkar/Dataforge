"""
DFMiner — Table Access Service
Manages allow/block lists and validates SQL against access rules.
"""
import fnmatch
import logging
import re

from sqlalchemy.orm import Session

from src.models.table_access_rule import DFMinerTableAccessRule
from src.schemas.table_access_rule import (
    TableAccessRuleCreate,
    TableAccessRuleUpdate,
    TableAccessRuleResponse,
    TableAccessRuleListResponse,
    TableAccessValidationResult,
)

logger = logging.getLogger(__name__)

# SQL keywords to exclude from table name extraction
_SQL_KEYWORDS = {
    "SELECT", "FROM", "WHERE", "AND", "OR", "NOT", "IN", "EXISTS",
    "BETWEEN", "LIKE", "IS", "NULL", "AS", "ON", "USING", "JOIN",
    "INNER", "LEFT", "RIGHT", "OUTER", "FULL", "CROSS", "NATURAL",
    "GROUP", "BY", "ORDER", "HAVING", "LIMIT", "OFFSET", "UNION",
    "ALL", "DISTINCT", "CASE", "WHEN", "THEN", "ELSE", "END",
    "WITH", "RECURSIVE", "DUAL", "ROWNUM", "SYSDATE", "SYSTIMESTAMP",
}


def _strip_comments(sql: str) -> str:
    """Remove SQL comments."""
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    sql = re.sub(r"--.*$", " ", sql, flags=re.MULTILINE)
    return sql


def _strip_string_literals(sql: str) -> str:
    """Replace string literals with placeholders."""
    return re.sub(r"'[^']*'", "''", sql)


def extract_tables(sql: str) -> set[str]:
    """Extract table names from FROM and JOIN clauses in SQL."""
    cleaned = _strip_comments(sql)
    cleaned = _strip_string_literals(cleaned)

    tables: set[str] = set()

    # Match FROM table_name and JOIN table_name
    # Handles: schema.table, table alias, table AS alias
    pattern = r'(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_$.#]*(?:\.[A-Za-z_][A-Za-z0-9_$.#]*)?)'
    for match in re.finditer(pattern, cleaned, re.IGNORECASE):
        name = match.group(1).upper()
        # Take just the table name if schema-qualified
        if "." in name:
            name = name.split(".")[-1]
        if name not in _SQL_KEYWORDS:
            tables.add(name)

    # Catch comma-separated tables: FROM t1, t2, t3
    from_blocks = re.finditer(
        r'FROM\s+((?:[A-Za-z_][A-Za-z0-9_$.#]*(?:\s+(?:AS\s+)?[A-Za-z_]\w*)?\s*,\s*)+[A-Za-z_][A-Za-z0-9_$.#]*)',
        cleaned, re.IGNORECASE,
    )
    for block_match in from_blocks:
        for part in block_match.group(1).split(","):
            token = part.strip().split()[0] if part.strip() else ""
            if token:
                name = token.upper()
                if "." in name:
                    name = name.split(".")[-1]
                if name not in _SQL_KEYWORDS:
                    tables.add(name)

    return tables


def _match_pattern(table_name: str, pattern: str) -> bool:
    """SQL LIKE pattern matching: % → *, _ → ?."""
    fn_pattern = pattern.upper().replace("%", "*").replace("_", "?")
    return fnmatch.fnmatch(table_name.upper(), fn_pattern)


class TableAccessService:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: TableAccessRuleCreate, user_id: str) -> DFMinerTableAccessRule:
        rule = DFMinerTableAccessRule(
            connection_id=data.connection_id,
            table_pattern=data.table_pattern,
            list_type=data.list_type,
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
        self, rule_id: str, data: TableAccessRuleUpdate, user_id: str
    ) -> DFMinerTableAccessRule:
        rule = self.db.query(DFMinerTableAccessRule).filter_by(id=rule_id).first()
        if not rule:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(rule, field, value)
        rule.updated_by = user_id
        self.db.flush()
        return rule

    def delete(self, rule_id: str) -> bool:
        rule = self.db.query(DFMinerTableAccessRule).filter_by(id=rule_id).first()
        if not rule:
            return False
        self.db.delete(rule)
        self.db.flush()
        return True

    def list(
        self,
        connection_id: str | None = None,
        list_type: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> TableAccessRuleListResponse:
        q = self.db.query(DFMinerTableAccessRule)
        if connection_id:
            q = q.filter(DFMinerTableAccessRule.connection_id == connection_id)
        if list_type:
            q = q.filter(DFMinerTableAccessRule.list_type == list_type)

        total = q.count()
        items = (
            q.order_by(DFMinerTableAccessRule.priority.desc(), DFMinerTableAccessRule.created_at)
            .offset(skip)
            .limit(limit)
            .all()
        )
        return TableAccessRuleListResponse(
            items=[TableAccessRuleResponse.model_validate(r) for r in items],
            total=total,
            skip=skip,
            limit=limit,
        )

    def validate_sql(
        self, connection_id: str, sql: str
    ) -> TableAccessValidationResult:
        """Check if SQL is allowed based on access rules for this connection."""
        tables = extract_tables(sql)
        if not tables:
            return TableAccessValidationResult(allowed=True)

        # Load rules: connection-specific + global (connection_id IS NULL)
        rules = (
            self.db.query(DFMinerTableAccessRule)
            .filter(
                DFMinerTableAccessRule.is_active == True,
                (DFMinerTableAccessRule.connection_id == connection_id)
                | (DFMinerTableAccessRule.connection_id.is_(None)),
            )
            .order_by(DFMinerTableAccessRule.priority.desc())
            .all()
        )

        if not rules:
            return TableAccessValidationResult(allowed=True)

        # Separate allow and block rules
        allow_rules = [r for r in rules if r.list_type == "allow"]
        block_rules = [r for r in rules if r.list_type == "block"]

        blocked_tables: list[str] = []

        for table in tables:
            # Check block rules first
            is_blocked = any(_match_pattern(table, r.table_pattern) for r in block_rules)

            # If in allowlist mode (allow rules exist), table must match an allow rule
            if allow_rules:
                is_allowed = any(_match_pattern(table, r.table_pattern) for r in allow_rules)
                if not is_allowed:
                    blocked_tables.append(table)
                    continue

            if is_blocked:
                # Check if a higher-priority allow rule overrides
                best_block = max(
                    (r.priority for r in block_rules if _match_pattern(table, r.table_pattern)),
                    default=-1,
                )
                best_allow = max(
                    (r.priority for r in allow_rules if _match_pattern(table, r.table_pattern)),
                    default=-1,
                )
                if best_block >= best_allow:
                    blocked_tables.append(table)

        if blocked_tables:
            return TableAccessValidationResult(
                allowed=False,
                blocked_tables=blocked_tables,
                reason=f"Access denied for tables: {', '.join(blocked_tables)}",
            )

        return TableAccessValidationResult(allowed=True)
