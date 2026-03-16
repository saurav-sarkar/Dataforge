"""Create qualification profiling & scoring tables

Creates three tables for data profiling and qualification scoring:
- qualification_rules: Global per-entity scoring dimensions & weights
- qualification_profiles: Per-file EDA profiling results
- qualification_scores: Per-file scoring results with dimension breakdown

Also adds 4 columns to file_catalog for qualification status tracking.
Seeds baseline rules for SUPPLIER, CUSTOMER, EMPLOYEE entities.

Revision ID: 20260210_0039_qualification_tables
Revises: 20260210_0038_create_ai_gateway_governance_tables
Create Date: 2026-02-10
"""
import json
import os

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers
revision = "20260210_0039_qualification_tables"
down_revision = "20260210_0038_create_ai_gateway_governance_tables"
branch_labels = None
depends_on = None


def _seed_qualification_rules():
    """Seed baseline qualification rules from JSON file."""
    seed_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'seed_data', 'qualification_rules_seed.json'
    )
    if not os.path.exists(seed_path):
        print(f"  Seed file not found: {seed_path} — skipping")
        return

    with open(seed_path, 'r') as f:
        seed_data = json.load(f)

    conn = op.get_bind()
    seeded = 0

    for entity_code, entity_config in seed_data.get('entities', {}).items():
        # Look up entity_type_id by entity_code
        result = conn.execute(
            sa.text("SELECT id FROM entity_types WHERE entity_code = :code"),
            {"code": entity_code}
        ).fetchone()

        if not result:
            print(f"  Entity type '{entity_code}' not found — skipping seed")
            continue

        entity_type_id = str(result[0])
        print(f"  Seeding rules for {entity_code} (id={entity_type_id})")

        for dim in entity_config.get('dimensions', []):
            conn.execute(
                sa.text("""
                    INSERT INTO qualification_rules
                        (id, entity_type_id, dimension_code, dimension_name,
                         weight, is_active, is_stub, config, description, version,
                         created_at, updated_at)
                    VALUES
                        (gen_random_uuid(), :entity_type_id, :dimension_code,
                         :dimension_name, :weight, true, :is_stub,
                         CAST(:config AS jsonb), :description, 1, NOW(), NOW())
                    ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_ver
                    DO NOTHING
                """),
                {
                    "entity_type_id": entity_type_id,
                    "dimension_code": dim["dimension_code"],
                    "dimension_name": dim["dimension_name"],
                    "weight": dim["weight"],
                    "is_stub": dim.get("is_stub", False),
                    "config": json.dumps(dim.get("config", {})),
                    "description": dim.get("description", ""),
                }
            )
            seeded += 1

    # Explicit commit — required in some Alembic/SQLAlchemy 2.0 configurations
    if seeded > 0:
        conn.commit()

    print(f"  Qualification rules seeded successfully ({seeded} dimensions)")


def upgrade() -> None:
    # =========================================================================
    # qualification_rules — Global per-entity scoring dimensions & weights
    # =========================================================================
    op.create_table(
        "qualification_rules",
        sa.Column("id", UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("entity_type_id", UUID(as_uuid=False),
                  sa.ForeignKey("entity_types.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("dimension_code", sa.String(10), nullable=False),
        sa.Column("dimension_name", sa.String(100), nullable=False),
        sa.Column("weight", sa.Numeric(5, 4), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_stub", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("config", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_by", UUID(as_uuid=False), nullable=True),
        sa.Column("updated_by", UUID(as_uuid=False), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("NOW()")),
        sa.UniqueConstraint("entity_type_id", "dimension_code", "version",
                            name="uq_qualification_rule_entity_dim_ver"),
    )
    op.create_index("ix_qualification_rules_entity_type_id",
                    "qualification_rules", ["entity_type_id"])

    # =========================================================================
    # qualification_profiles — Per-file EDA profiling results
    # =========================================================================
    op.create_table(
        "qualification_profiles",
        sa.Column("id", UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("file_id", UUID(as_uuid=True),
                  sa.ForeignKey("file_catalog.file_id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("entity_type_id", UUID(as_uuid=False),
                  sa.ForeignKey("entity_types.id"), nullable=True),
        sa.Column("project_id", UUID(as_uuid=False),
                  sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("profiling_status", sa.String(30), nullable=False,
                  server_default="pending"),
        sa.Column("profiling_started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("profiling_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("profiling_duration_ms", sa.Integer(), nullable=True),
        sa.Column("profiling_error", sa.Text(), nullable=True),
        sa.Column("celery_task_id", sa.String(255), nullable=True),
        sa.Column("row_count", sa.Integer(), nullable=True),
        sa.Column("column_count", sa.Integer(), nullable=True),
        sa.Column("file_encoding", sa.String(50), nullable=True),
        sa.Column("has_header", sa.Boolean(), nullable=True),
        sa.Column("delimiter", sa.String(10), nullable=True),
        sa.Column("column_profiles", JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column("total_null_pct", sa.Numeric(7, 4), nullable=True),
        sa.Column("total_duplicate_pct", sa.Numeric(7, 4), nullable=True),
        sa.Column("total_duplicate_rows", sa.Integer(), nullable=True),
        sa.Column("special_char_pct", sa.Numeric(7, 4), nullable=True),
        sa.Column("multiline_pct", sa.Numeric(7, 4), nullable=True),
        sa.Column("comma_in_cell_pct", sa.Numeric(7, 4), nullable=True),
        sa.Column("empty_column_count", sa.Integer(), nullable=True),
        sa.Column("malformed_row_count", sa.Integer(), nullable=True),
        sa.Column("row_shift_count", sa.Integer(), nullable=True),
        sa.Column("encoding_errors", sa.Integer(), nullable=True),
        sa.Column("raw_profile", JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("NOW()")),
    )
    op.create_index("ix_qualification_profiles_file_id",
                    "qualification_profiles", ["file_id"])
    op.create_index("ix_qualification_profiles_project_id",
                    "qualification_profiles", ["project_id"])
    op.create_index("ix_qualification_profiles_status",
                    "qualification_profiles", ["profiling_status"])

    # =========================================================================
    # qualification_scores — Per-file scoring results
    # =========================================================================
    op.create_table(
        "qualification_scores",
        sa.Column("id", UUID(as_uuid=False), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("file_id", UUID(as_uuid=True),
                  sa.ForeignKey("file_catalog.file_id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("profile_id", UUID(as_uuid=False),
                  sa.ForeignKey("qualification_profiles.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("entity_type_id", UUID(as_uuid=False),
                  sa.ForeignKey("entity_types.id"), nullable=False),
        sa.Column("project_id", UUID(as_uuid=False),
                  sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("d1_structural_integrity", sa.Numeric(7, 4), nullable=True),
        sa.Column("d2_mandatory_completeness", sa.Numeric(7, 4), nullable=True),
        sa.Column("d3_domain_validity", sa.Numeric(7, 4), nullable=True),
        sa.Column("d4_reference_validity", sa.Numeric(7, 4), nullable=True),
        sa.Column("d5_uniqueness_duplicates", sa.Numeric(7, 4), nullable=True),
        sa.Column("d6_mapping_coverage", sa.Numeric(7, 4), nullable=True),
        sa.Column("d7_date_effectivity", sa.Numeric(7, 4), nullable=True),
        sa.Column("dimension_details", JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("readiness_score", sa.Numeric(7, 4), nullable=True),
        sa.Column("confidence_score", sa.Numeric(7, 4), nullable=True),
        sa.Column("decision", sa.String(30), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("hard_blocks", JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column("confidence_penalties", JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column("weights_snapshot", JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("recommended_actions", JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column("issues_created_count", sa.Integer(), server_default="0"),
        sa.Column("issue_ids", JSONB(), server_default=sa.text("'[]'::jsonb")),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("NOW()")),
    )
    op.create_index("ix_qualification_scores_file_id",
                    "qualification_scores", ["file_id"])
    op.create_index("ix_qualification_scores_project_id",
                    "qualification_scores", ["project_id"])
    op.create_index("ix_qualification_scores_decision",
                    "qualification_scores", ["decision"])

    # =========================================================================
    # Add qualification columns to file_catalog
    # =========================================================================
    op.add_column("file_catalog",
                  sa.Column("qualification_status", sa.String(30), nullable=True))
    op.add_column("file_catalog",
                  sa.Column("qualification_score", sa.Numeric(7, 4), nullable=True))
    op.add_column("file_catalog",
                  sa.Column("qualification_decision", sa.String(30), nullable=True))
    op.add_column("file_catalog",
                  sa.Column("qualification_completed_at",
                            sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_file_catalog_qualification_status",
                    "file_catalog", ["qualification_status"])
    op.create_index("ix_file_catalog_qualification_decision",
                    "file_catalog", ["qualification_decision"])

    # =========================================================================
    # Seed baseline qualification rules
    # =========================================================================
    _seed_qualification_rules()


def downgrade() -> None:
    # Drop file_catalog columns
    op.drop_index("ix_file_catalog_qualification_decision", table_name="file_catalog")
    op.drop_index("ix_file_catalog_qualification_status", table_name="file_catalog")
    op.drop_column("file_catalog", "qualification_completed_at")
    op.drop_column("file_catalog", "qualification_decision")
    op.drop_column("file_catalog", "qualification_score")
    op.drop_column("file_catalog", "qualification_status")

    # Drop tables (reverse order of creation)
    op.drop_index("ix_qualification_scores_decision", table_name="qualification_scores")
    op.drop_index("ix_qualification_scores_project_id", table_name="qualification_scores")
    op.drop_index("ix_qualification_scores_file_id", table_name="qualification_scores")
    op.drop_table("qualification_scores")

    op.drop_index("ix_qualification_profiles_status", table_name="qualification_profiles")
    op.drop_index("ix_qualification_profiles_project_id", table_name="qualification_profiles")
    op.drop_index("ix_qualification_profiles_file_id", table_name="qualification_profiles")
    op.drop_table("qualification_profiles")

    op.drop_index("ix_qualification_rules_entity_type_id", table_name="qualification_rules")
    op.drop_table("qualification_rules")
