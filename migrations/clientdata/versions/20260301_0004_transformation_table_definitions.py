"""Create transformation_table_definitions table

Revision ID: 20260301_0004_transformation_table_definitions
Revises: 20260228_0003_table_registry_metadata
Create Date: 2026-03-01

Tracks transformation table iterations in Client Data DB.
Each iteration is a physical copy of the source table where
rules execute in WRITE mode. Source tables remain immutable.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260301_0004_transformation_table_definitions"
down_revision = "20260228_0003_table_registry_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "transformation_table_definitions",
        # PK
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=False),
            server_default=sa.text("gen_random_uuid()"),
            primary_key=True,
        ),
        # Cross-DB: Platform project
        sa.Column("project_id", postgresql.UUID(as_uuid=False), nullable=False),
        # FK to source_table_definitions (internal)
        sa.Column(
            "source_table_id",
            postgresql.UUID(as_uuid=False),
            sa.ForeignKey("source_table_definitions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        # Physical table metadata
        sa.Column("table_name", sa.String(200), unique=True, nullable=False),
        sa.Column("display_name", sa.String(300), nullable=True),
        # Iteration tracking
        sa.Column("iteration_number", sa.Integer, nullable=False, server_default="1"),
        sa.Column(
            "previous_iteration_id",
            postgresql.UUID(as_uuid=False),
            sa.ForeignKey(
                "transformation_table_definitions.id", ondelete="SET NULL"
            ),
            nullable=True,
        ),
        # Schema snapshot
        sa.Column("column_definitions", postgresql.JSONB, nullable=True),
        # Row / rule stats
        sa.Column("row_count", sa.Integer, nullable=True),
        sa.Column("records_modified", sa.Integer, nullable=True, server_default="0"),
        sa.Column("rules_applied", sa.Integer, nullable=True, server_default="0"),
        # Quality scoring
        sa.Column("quality_score_before", sa.Float, nullable=True),
        sa.Column("quality_score_after", sa.Float, nullable=True),
        # Status
        sa.Column(
            "status",
            sa.String(50),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column("error_message", sa.Text, nullable=True),
        # Cross-DB: Platform rule execution / transformation result
        sa.Column("rule_execution_run_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("transformation_result_id", sa.String(100), nullable=True),
        # Entity context (cross-DB)
        sa.Column("entity_type_id", postgresql.UUID(as_uuid=False), nullable=True),
        # Version flags
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("is_latest", sa.Boolean, nullable=False, server_default=sa.text("false")),
        # Duration
        sa.Column("duration_seconds", sa.Float, nullable=True),
        # Audit
        sa.Column("created_by", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )

    # Indexes
    op.create_index(
        "ix_trn_table_project_id", "transformation_table_definitions", ["project_id"]
    )
    op.create_index(
        "ix_trn_table_source_table_id",
        "transformation_table_definitions",
        ["source_table_id"],
    )
    op.create_index(
        "ix_trn_table_status", "transformation_table_definitions", ["status"]
    )
    op.create_index(
        "ix_trn_table_created_at", "transformation_table_definitions", ["created_at"]
    )
    op.create_index(
        "ix_trn_table_project_source",
        "transformation_table_definitions",
        ["project_id", "source_table_id"],
    )
    op.create_index(
        "ix_trn_table_source_latest",
        "transformation_table_definitions",
        ["source_table_id", "is_latest"],
    )


def downgrade() -> None:
    op.drop_index("ix_trn_table_source_latest", table_name="transformation_table_definitions")
    op.drop_index("ix_trn_table_project_source", table_name="transformation_table_definitions")
    op.drop_index("ix_trn_table_created_at", table_name="transformation_table_definitions")
    op.drop_index("ix_trn_table_status", table_name="transformation_table_definitions")
    op.drop_index("ix_trn_table_source_table_id", table_name="transformation_table_definitions")
    op.drop_index("ix_trn_table_project_id", table_name="transformation_table_definitions")
    op.drop_table("transformation_table_definitions")
