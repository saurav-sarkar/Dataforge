"""
DFMiner — AI SQL Validator
Validates AI-generated SQL against schema metadata before execution.

Safety layers:
1. DML Guard (existing) — blocks INSERT/UPDATE/DELETE/DDL
2. Schema validation — verify tables/columns exist in cache or Fusion catalog
3. Join validity — detect missing ON clauses (Cartesian products)
4. Effective-date checks — warn if _F tables lack date filters
5. Correctness scoring — 0-100 composite score
6. Configurable blocking — block execution if score < threshold

Mode: Advisory by default, blocking configurable via AI_SQL_BLOCK_THRESHOLD.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from src.core.config import settings
from src.services.dml_guard import validate_sql, DMLGuardError
from src.services.fusion_catalog import get_catalog_tables, detect_module
from src.services.schema_cache import schema_cache

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of SQL validation."""

    valid: bool = True
    score: int = 100  # 0-100 correctness score
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    tables_found: list[str] = field(default_factory=list)
    tables_missing: list[str] = field(default_factory=list)
    columns_found: list[str] = field(default_factory=list)
    columns_missing: list[str] = field(default_factory=list)
    blocked: bool = False  # True if score < threshold

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "score": self.score,
            "errors": self.errors,
            "warnings": self.warnings,
            "suggestions": self.suggestions,
            "tables_found": self.tables_found,
            "tables_missing": self.tables_missing,
            "columns_found": self.columns_found,
            "columns_missing": self.columns_missing,
            "blocked": self.blocked,
        }


_ORACLE_TYPES = {"ORACLE_FUSION", "ORACLE_DB", "ORACLE_EBS"}


class AISQLValidator:
    """Validates AI-generated SQL against cached schema metadata."""

    def __init__(self, connection_id: str, connector_type: str | None = None):
        self.connection_id = connection_id
        self.connector_type = connector_type or "ORACLE_FUSION"
        self._table_names: set[str] | None = None
        self._catalog_names: set[str] | None = None

    def validate(self, sql: str) -> ValidationResult:
        """Run all validation checks and return a scored result.

        Scoring:
        - Starts at 100
        - DML violation: -100 (fatal)
        - Missing table: -20 each
        - Missing column: -10 each
        - Cartesian product: -15
        - Missing effective-date filter on _F table: -5
        - No tables referenced: -30
        """
        result = ValidationResult()

        # Step 1: DML Safety (dialect-aware)
        try:
            validate_sql(sql, connector_type=self.connector_type)
        except DMLGuardError as e:
            result.valid = False
            result.score = 0
            result.errors.append(f"Blocked: {e}")
            result.blocked = True
            return result

        # Step 2: Extract table references
        referenced_tables = self._extract_table_names(sql)

        if not referenced_tables:
            result.score -= 30
            result.warnings.append("No table references detected in SQL")
            result.blocked = result.score < settings.AI_SQL_BLOCK_THRESHOLD
            return result

        # Step 3: Table existence check
        for table in referenced_tables:
            if self._table_exists(table):
                result.tables_found.append(table)
            else:
                result.tables_missing.append(table)
                result.errors.append(f"Table not found: {table}")
                result.score -= 20

        # Step 4: Column existence check (only for found tables)
        referenced_columns = self._extract_column_references(sql, referenced_tables)
        for table, col in referenced_columns:
            if self._column_exists(table, col):
                result.columns_found.append(f"{table}.{col}")
            else:
                result.columns_missing.append(f"{table}.{col}")
                result.warnings.append(f"Column not found: {table}.{col}")
                result.score -= 10

        # Step 5: Cartesian product detection
        if self._has_cartesian_product(sql, referenced_tables):
            result.warnings.append(
                "Potential Cartesian product: multiple tables without explicit JOIN conditions"
            )
            result.score -= 15
            result.suggestions.append(
                "Add JOIN conditions between tables to avoid Cartesian products"
            )

        # Step 6: Dialect-specific checks

        # Oracle: Effective-date filter check for _F tables
        if self.connector_type in _ORACLE_TYPES:
            f_tables = [t for t in result.tables_found if t.endswith("_F")]
            for ft in f_tables:
                if not self._has_effective_date_filter(sql, ft):
                    result.warnings.append(
                        f"Table {ft} is effective-dated but no date filter found"
                    )
                    result.score -= 5
                    result.suggestions.append(
                        f"Add WHERE EFFECTIVE_START_DATE <= SYSDATE "
                        f"AND EFFECTIVE_END_DATE >= SYSDATE for {ft}"
                    )

        # PostgreSQL: Warn about missing schema qualification
        if self.connector_type == "POSTGRESQL":
            for table in result.tables_found:
                if "." not in table and not table.startswith("pg_"):
                    result.suggestions.append(
                        f"Consider schema-qualifying table {table} (e.g., public.{table})"
                    )

        # MSSQL: Suggest NOLOCK for large table scans
        if self.connector_type == "MSSQL":
            clean_upper = sql.upper()
            if len(result.tables_found) > 0 and "NOLOCK" not in clean_upper:
                result.suggestions.append(
                    "Consider adding WITH (NOLOCK) hint for read-only queries on large tables"
                )

        # Clamp score
        result.score = max(0, min(100, result.score))
        result.valid = len(result.errors) == 0
        result.blocked = result.score < settings.AI_SQL_BLOCK_THRESHOLD

        return result

    def _extract_table_names(self, sql: str) -> list[str]:
        """Extract table names from SQL using regex.

        Handles: FROM table, JOIN table, FROM table alias, comma-separated tables.
        """
        # Normalize whitespace
        clean = re.sub(r"--[^\n]*", "", sql)  # Remove line comments
        clean = re.sub(r"/\*.*?\*/", "", clean, flags=re.DOTALL)  # Remove block comments
        clean = re.sub(r"'[^']*'", "''", clean)  # Remove string literals
        clean = " ".join(clean.split())  # Normalize whitespace

        tables: list[str] = []
        seen: set[str] = set()

        # FROM clause tables (including comma-separated)
        from_match = re.search(
            r"\bFROM\s+([\w.,\s]+?)(?:\s+WHERE\b|\s+GROUP\b|\s+ORDER\b|\s+HAVING\b|\s+UNION\b|\s*$|\s*\))",
            clean,
            re.IGNORECASE,
        )
        if from_match:
            from_text = from_match.group(1)
            for part in from_text.split(","):
                # Extract table name (first word, ignore alias)
                part = part.strip()
                tokens = part.split()
                if tokens:
                    tname = tokens[0].strip().upper()
                    if re.match(r"^[A-Z_][A-Z0-9_]*$", tname) and tname not in seen:
                        tables.append(tname)
                        seen.add(tname)

        # JOIN tables
        for match in re.finditer(
            r"\bJOIN\s+(\w+)", clean, re.IGNORECASE
        ):
            tname = match.group(1).upper()
            if re.match(r"^[A-Z_][A-Z0-9_]*$", tname) and tname not in seen:
                tables.append(tname)
                seen.add(tname)

        return tables

    def _extract_column_references(
        self,
        sql: str,
        tables: list[str],
    ) -> list[tuple[str, str]]:
        """Extract table.column references from SQL.

        Only extracts qualified references (table.column or alias.column).
        Returns (table_name, column_name) pairs.
        """
        refs: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()

        # Build alias map: alias → table
        alias_map = self._build_alias_map(sql, tables)

        # Find table.column or alias.column patterns
        for match in re.finditer(r"\b(\w+)\.(\w+)\b", sql):
            qualifier = match.group(1).upper()
            column = match.group(2).upper()

            # Resolve alias to table name
            table = alias_map.get(qualifier, qualifier)

            if table in {t.upper() for t in tables}:
                key = (table, column)
                if key not in seen:
                    refs.append(key)
                    seen.add(key)

        return refs

    def _build_alias_map(self, sql: str, tables: list[str]) -> dict[str, str]:
        """Build a map of alias → table_name from FROM/JOIN clauses."""
        alias_map: dict[str, str] = {}
        clean = " ".join(sql.split())

        # FROM table alias
        for match in re.finditer(
            r"\bFROM\s+(\w+)\s+(\w+)", clean, re.IGNORECASE
        ):
            table = match.group(1).upper()
            alias = match.group(2).upper()
            if alias not in ("WHERE", "GROUP", "ORDER", "HAVING", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "FULL", "CROSS", "ON", "AND", "OR"):
                alias_map[alias] = table

        # JOIN table alias
        for match in re.finditer(
            r"\bJOIN\s+(\w+)\s+(\w+)", clean, re.IGNORECASE
        ):
            table = match.group(1).upper()
            alias = match.group(2).upper()
            if alias not in ("ON", "WHERE", "GROUP", "ORDER", "HAVING", "AND", "OR"):
                alias_map[alias] = table

        # Also add table → table (for unaliased references)
        for t in tables:
            alias_map[t.upper()] = t.upper()

        return alias_map

    def _table_exists(self, table_name: str) -> bool:
        """Check if a table exists in schema cache or Fusion catalog."""
        # Check schema cache first
        if self._table_names is None:
            tables_data, _ = schema_cache.get_tables(self.connection_id)
            if tables_data:
                self._table_names = {
                    t.get("table_name", "").upper() for t in tables_data
                }
            else:
                self._table_names = set()

        if table_name.upper() in self._table_names:
            return True

        # Fallback: check Fusion catalog
        if self._catalog_names is None:
            catalog = get_catalog_tables()
            self._catalog_names = {
                t["table_name"].upper() for t in catalog
            }

        return table_name.upper() in self._catalog_names

    def _column_exists(self, table_name: str, column_name: str) -> bool:
        """Check if a column exists in the cached schema for a table."""
        columns = schema_cache.get_columns(self.connection_id, table_name)
        if columns is None:
            # No column data cached — can't validate, assume OK
            return True

        col_names = {c.get("column_name", "").upper() for c in columns}
        return column_name.upper() in col_names

    def _has_cartesian_product(self, sql: str, tables: list[str]) -> bool:
        """Detect potential Cartesian products.

        If there are 2+ tables in FROM (comma-separated, no JOIN) and no WHERE clause
        joining them, it's likely a Cartesian product.
        """
        if len(tables) < 2:
            return False

        clean = sql.upper()

        # Check for explicit JOINs — if present, assume user knows what they're doing
        if re.search(r"\bJOIN\b", clean):
            return False

        # Multiple tables in FROM without JOIN — check if WHERE has join conditions
        # Look for table.col = table.col patterns in WHERE
        where_match = re.search(r"\bWHERE\b(.+?)(?:\bGROUP\b|\bORDER\b|\bHAVING\b|$)", clean, re.DOTALL)
        if where_match:
            where_clause = where_match.group(1)
            # Check for join-like conditions: t1.col = t2.col
            join_conditions = re.findall(r"(\w+)\.\w+\s*=\s*(\w+)\.\w+", where_clause)
            if join_conditions:
                return False

        return True

    def _has_effective_date_filter(self, sql: str, table_name: str) -> bool:
        """Check if effective-dated table has a current-date filter.

        Recognizes: SYSDATE (Oracle), NOW() (PostgreSQL/MySQL),
        GETDATE() (MSSQL), CURRENT_DATE (ANSI), CURRENT_TIMESTAMP.
        """
        clean = sql.upper()
        has_start = "EFFECTIVE_START_DATE" in clean
        has_end = "EFFECTIVE_END_DATE" in clean
        has_current_date = any(fn in clean for fn in (
            "SYSDATE", "NOW()", "GETDATE()", "CURRENT_DATE", "CURRENT_TIMESTAMP",
        ))

        return (has_start and has_end and has_current_date) or (has_start and has_current_date)
