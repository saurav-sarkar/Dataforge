"""
DFMiner -- Source Table DDL Generator
Generates PostgreSQL DDL for creating source tables from extracted data.
Mirrors DASM's SourceTableGenerationService standard columns exactly,
plus two DFMiner tracking columns.
"""
from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Standard source table columns -- matches DASM exactly
SOURCE_STANDARD_COLUMNS = [
    {"name": "_src_id", "type": "UUID", "nullable": False, "default": "gen_random_uuid()", "is_pk": True},
    {"name": "_src_row_num", "type": "INTEGER", "nullable": False, "default": None, "is_pk": False},
    {"name": "_src_file_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
    {"name": "_src_batch_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
    {"name": "_src_hash", "type": "VARCHAR(64)", "nullable": True, "default": None, "is_pk": False},
    {"name": "_src_promotion_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
    {"name": "_src_transform_status", "type": "VARCHAR(20)", "nullable": True, "default": "'raw'", "is_pk": False},
    {"name": "_src_created_at", "type": "TIMESTAMP WITH TIME ZONE", "nullable": False, "default": "CURRENT_TIMESTAMP", "is_pk": False},
    {"name": "_src_updated_at", "type": "TIMESTAMP WITH TIME ZONE", "nullable": False, "default": "CURRENT_TIMESTAMP", "is_pk": False},
]

# DFMiner-specific tracking columns (appended after DASM standard)
DFMINER_TRACKING_COLUMNS = [
    {"name": "_src_connector_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
    {"name": "_src_extraction_job_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
]


def sanitize_column_name(name: str) -> str:
    """Sanitize a column name for PostgreSQL."""
    sanitized = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip())
    sanitized = re.sub(r"_+", "_", sanitized).strip("_").lower()
    if not sanitized or sanitized[0].isdigit():
        sanitized = f"col_{sanitized}"
    return sanitized[:63]


def sanitize_source_table_name(name: str) -> str:
    """Sanitize and prefix a table name for DFMiner source tables."""
    sanitized = re.sub(r"[^a-zA-Z0-9_]", "_", name.strip())
    sanitized = re.sub(r"_+", "_", sanitized).strip("_").lower()
    if not sanitized:
        sanitized = "unnamed"
    if not sanitized.startswith("src_dfm_"):
        sanitized = f"src_dfm_{sanitized}"
    return sanitized[:63]


def generate_source_table_name(
    project_code: str,
    entity_code: str,
    version: str = "v1",
) -> str:
    """Generate a source table name following convention: src_dfm_{project}_{entity}_{version}."""
    project_clean = re.sub(r"[^a-zA-Z0-9]", "_", project_code.lower())
    entity_clean = re.sub(r"[^a-zA-Z0-9]", "_", entity_code.lower())
    version_clean = re.sub(r"[^a-zA-Z0-9]", "", version.lower())
    project_clean = re.sub(r"_+", "_", project_clean).strip("_")
    entity_clean = re.sub(r"_+", "_", entity_clean).strip("_")
    return f"src_dfm_{project_clean}_{entity_clean}_{version_clean}"[:63]


def infer_column_definitions(
    columns: list[str],
    rows: list[list[Any]],
    sample_size: int = 100,
) -> list[dict[str, Any]]:
    """Infer column definitions from extraction result data."""
    sample_rows = rows[:sample_size]
    definitions = []

    for col_idx, col_name in enumerate(columns):
        values = [
            row[col_idx] for row in sample_rows
            if col_idx < len(row)
        ]
        max_len = 0
        for v in values:
            if v is not None:
                max_len = max(max_len, len(str(v)))

        definitions.append({
            "name": sanitize_column_name(col_name),
            "original_name": col_name,
            "data_type": "TEXT",  # always TEXT for source tables
            "max_length": max_len,
            "nullable": True,
        })

    return definitions


def generate_source_table_ddl(
    table_name: str,
    column_definitions: list[dict[str, Any]],
) -> tuple[str, list[str]]:
    """
    Generate PostgreSQL DDL for a source table.

    Returns:
        Tuple of (CREATE TABLE statement, list of CREATE INDEX statements)
    """
    full_name = f'public."{table_name}"'
    col_lines: list[str] = []

    # Standard DASM columns
    for std in SOURCE_STANDARD_COLUMNS:
        parts = [f'    "{std["name"]}" {std["type"]}']
        if not std["nullable"]:
            parts.append("NOT NULL")
        if std["default"]:
            parts.append(f"DEFAULT {std['default']}")
        col_lines.append(" ".join(parts))

    # DFMiner tracking columns
    for trk in DFMINER_TRACKING_COLUMNS:
        parts = [f'    "{trk["name"]}" {trk["type"]}']
        if not trk["nullable"]:
            parts.append("NOT NULL")
        if trk["default"]:
            parts.append(f"DEFAULT {trk['default']}")
        col_lines.append(" ".join(parts))

    # Data columns (all TEXT NULL)
    for col in column_definitions:
        name = col["name"]
        col_lines.append(f'    "{name}" TEXT NULL')

    # Primary key constraint
    col_lines.append('    PRIMARY KEY ("_src_id")')

    ddl = f"CREATE TABLE {full_name} (\n" + ",\n".join(col_lines) + "\n);"

    # Standard indexes
    indexes: list[str] = [
        f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_src_row_num" ON {full_name} ("_src_row_num");',
        f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_src_hash" ON {full_name} ("_src_hash");',
        f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_src_created" ON {full_name} ("_src_created_at");',
        f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_connector" ON {full_name} ("_src_connector_id");',
        f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_job" ON {full_name} ("_src_extraction_job_id");',
    ]

    return ddl, indexes
