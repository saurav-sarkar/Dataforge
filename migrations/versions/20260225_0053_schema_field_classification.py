"""Add writable/updatable/read_only field classification to oracle_fusion_schemas
and response_capture_config to oracle_fusion_endpoints.

Phase 1 of Load Table & Response Capture Pipeline:
- oracle_fusion_schemas: writable_fields, updatable_fields, read_only_fields (JSONB)
  Stores POST-insertable, PATCH-updatable, and GET-only fields from /describe
- oracle_fusion_endpoints: response_capture_config (JSONB)
  Defines which response fields to capture after POST (Phase 2 will use this)

Includes data backfill: classifies fields on existing schema rows from raw_schema.

Revision ID: 20260225_0053_schema_field_classification
Revises: 20260223_0052_issue_number_per_project
"""
import json
import logging

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

logger = logging.getLogger(__name__)

revision = '20260225_0053_schema_field_classification'
down_revision = '20260223_0052_issue_number_per_project'
branch_labels = None
depends_on = None


def _classify_fields(raw_schema: dict) -> dict:
    """Classify /describe attributes into writable/updatable/read_only lists."""
    writable, updatable, read_only = [], [], []
    attrs = raw_schema.get("attributes", [])
    if isinstance(attrs, list):
        for attr in attrs:
            field_info = {
                "name": attr.get("name", ""),
                "type": attr.get("type", "string"),
                "required": attr.get("required", False),
                "insertable": attr.get("insertable", False),
                "updatable": attr.get("updatable", False),
                "readOnly": attr.get("readOnly", False),
                "max_length": attr.get("maxLength"),
                "title": attr.get("title", ""),
                "description": attr.get("description", ""),
            }
            if attr.get("insertable", False):
                writable.append(field_info)
            if attr.get("updatable", False):
                updatable.append(field_info)
            if attr.get("readOnly", False) or (
                not attr.get("insertable", False) and not attr.get("updatable", False)
            ):
                read_only.append(field_info)
    return {"writable": writable, "updatable": updatable, "read_only": read_only}


def upgrade() -> None:
    # --- oracle_fusion_schemas: field classification columns ---
    op.add_column(
        'oracle_fusion_schemas',
        sa.Column('writable_fields', JSONB, nullable=True,
                  comment='Fields with insertable=true (POST payload)')
    )
    op.add_column(
        'oracle_fusion_schemas',
        sa.Column('updatable_fields', JSONB, nullable=True,
                  comment='Fields with updatable=true (PATCH payload)')
    )
    op.add_column(
        'oracle_fusion_schemas',
        sa.Column('read_only_fields', JSONB, nullable=True,
                  comment='Fields with readOnly=true (GET response only)')
    )

    # --- oracle_fusion_endpoints: response capture config ---
    op.add_column(
        'oracle_fusion_endpoints',
        sa.Column('response_capture_config', JSONB, nullable=True,
                  comment='Config for capturing POST response fields into reference tables')
    )

    # --- Backfill: classify fields on existing schema rows ---
    conn = op.get_bind()
    rows = conn.execute(
        sa.text("SELECT id, raw_schema FROM oracle_fusion_schemas WHERE raw_schema IS NOT NULL")
    ).fetchall()

    backfilled = 0
    for row in rows:
        schema_id = row[0]
        raw = row[1]
        if not isinstance(raw, dict):
            try:
                raw = json.loads(raw) if isinstance(raw, str) else {}
            except (json.JSONDecodeError, TypeError):
                continue

        if not raw.get("attributes"):
            continue

        classified = _classify_fields(raw)
        conn.execute(
            sa.text("""
                UPDATE oracle_fusion_schemas
                SET writable_fields = :writable,
                    updatable_fields = :updatable,
                    read_only_fields = :read_only
                WHERE id = :id
            """),
            {
                "id": schema_id,
                "writable": json.dumps(classified["writable"]) if classified["writable"] else None,
                "updatable": json.dumps(classified["updatable"]) if classified["updatable"] else None,
                "read_only": json.dumps(classified["read_only"]) if classified["read_only"] else None,
            }
        )
        backfilled += 1

    if backfilled:
        logger.info(f"Backfilled field classification for {backfilled} existing schema(s)")


def downgrade() -> None:
    op.drop_column('oracle_fusion_endpoints', 'response_capture_config')
    op.drop_column('oracle_fusion_schemas', 'read_only_fields')
    op.drop_column('oracle_fusion_schemas', 'updatable_fields')
    op.drop_column('oracle_fusion_schemas', 'writable_fields')
