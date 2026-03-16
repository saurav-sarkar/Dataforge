"""
DFMiner — Reference Table DDL Generator
Generates PostgreSQL DDL for creating reference tables from DFMiner query results.
Follows the same standard column pattern as DASM's DDLGeneratorService.
"""
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Standard tracking columns for reference tables (matches DASM pattern)
REFERENCE_STANDARD_COLUMNS = [
    {"name": "_ref_id", "type": "UUID", "nullable": False, "default": "gen_random_uuid()", "is_pk": True},
    {"name": "_extracted_at", "type": "TIMESTAMP", "nullable": False, "default": "CURRENT_TIMESTAMP", "is_pk": False},
    {"name": "_oracle_environment", "type": "VARCHAR(50)", "nullable": True, "default": None, "is_pk": False},
    {"name": "_is_active", "type": "BOOLEAN", "nullable": False, "default": "true", "is_pk": False},
]


def sanitize_column_name(name: str) -> str:
    """Sanitize a column name for PostgreSQL (lowercase, underscores, no special chars)."""
    sanitized = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip())
    sanitized = re.sub(r"_+", "_", sanitized).strip("_").lower()
    if not sanitized or sanitized[0].isdigit():
        sanitized = f"col_{sanitized}"
    # Truncate to 63 chars (PG identifier limit)
    return sanitized[:63]


def sanitize_table_name(name: str) -> str:
    """Sanitize and prefix a table name for DFMiner reference tables."""
    sanitized = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip())
    sanitized = re.sub(r"_+", "_", sanitized).strip("_").lower()
    if not sanitized:
        sanitized = "unnamed"
    # Add prefix if not already present
    if not sanitized.startswith("ref_dfm_"):
        sanitized = f"ref_dfm_{sanitized}"
    # Truncate to 63 chars
    return sanitized[:63]


def infer_pg_type(values: list[Any]) -> str:
    """
    Return the PostgreSQL data type for a reference table column.

    Always returns TEXT — BIP/Oracle data arrives as strings and type
    inference from a sample is unreliable (e.g. phone numbers that look
    numeric in the first 100 rows but contain hyphens later).  Keeping
    all data columns as TEXT mirrors DASM's source-table pattern: raw
    data preserved as-is, type metadata stored separately.
    """
    return "TEXT"


def infer_column_definitions(
    columns: list[str],
    rows: list[list[Any]],
    sample_size: int = 100,
) -> list[dict[str, Any]]:
    """
    Infer column definitions from query result data.
    Samples up to `sample_size` rows for type inference.
    """
    sample_rows = rows[:sample_size]
    definitions = []

    for col_idx, col_name in enumerate(columns):
        values = [
            row[col_idx] for row in sample_rows
            if col_idx < len(row)
        ]
        pg_type = infer_pg_type(values)
        max_len = 0
        for v in values:
            if v is not None:
                max_len = max(max_len, len(str(v)))

        definitions.append({
            "name": sanitize_column_name(col_name),
            "original_name": col_name,
            "data_type": pg_type,
            "max_length": max_len,
            "nullable": True,
        })

    return definitions


def generate_reference_table_ddl(
    table_name: str,
    column_definitions: list[dict[str, Any]],
    key_columns: list[str] | None = None,
) -> tuple[str, list[str]]:
    """
    Generate PostgreSQL DDL for a reference table.

    Returns:
        Tuple of (CREATE TABLE statement, list of CREATE INDEX statements)
    """
    full_name = f"public.{table_name}"
    col_lines: list[str] = []

    # Standard columns first
    for std in REFERENCE_STANDARD_COLUMNS:
        parts = [f"    {std['name']} {std['type']}"]
        if not std["nullable"]:
            parts.append("NOT NULL")
        if std["default"]:
            parts.append(f"DEFAULT {std['default']}")
        col_lines.append(" ".join(parts))

    # Data columns
    for col in column_definitions:
        name = col["name"]
        dtype = col.get("data_type", "TEXT")
        nullable = col.get("nullable", True)
        parts = [f"    {name} {dtype}"]
        if not nullable:
            parts.append("NOT NULL")
        col_lines.append(" ".join(parts))

    # Primary key constraint
    col_lines.append("    PRIMARY KEY (_ref_id)")

    ddl = f"CREATE TABLE {full_name} (\n" + ",\n".join(col_lines) + "\n);"

    # Indexes
    indexes: list[str] = [
        f"CREATE INDEX idx_{table_name}_extracted ON {full_name} (_extracted_at);",
        f"CREATE INDEX idx_{table_name}_active ON {full_name} (_is_active);",
    ]

    if key_columns:
        for key_col in key_columns:
            safe_col = sanitize_column_name(key_col)
            indexes.append(
                f"CREATE INDEX idx_{table_name}_{safe_col} ON {full_name} ({safe_col});"
            )

    return ddl, indexes
