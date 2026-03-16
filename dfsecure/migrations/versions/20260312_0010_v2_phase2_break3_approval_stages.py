"""DFSecure v2 Phase 2 Break 3 — Multi-stage approval routing.

Creates dfsecure_approval_stages and dfsecure_approval_stage_decisions
tables. Adds current_stage + total_stages columns to approval_requests.

Revision ID: 20260312_0010_v2_phase2_break3_approval_stages
Revises: 20260312_0009_v2_phase2_break2_dormant_hierarchy
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, ENUM as PG_ENUM

revision = "20260312_0010_v2_phase2_break3_approval_stages"
down_revision = "20260312_0009_v2_phase2_break2_dormant_hierarchy"
branch_labels = None
depends_on = None

APPROVAL_MODE_ENUM = "dfsecure_approval_mode"
STAGE_DECISION_ENUM = "dfsecure_stage_decision"


def upgrade() -> None:
    # --- Enums ---
    op.execute(f"""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = '{APPROVAL_MODE_ENUM}') THEN
                CREATE TYPE {APPROVAL_MODE_ENUM} AS ENUM ('ANY_ONE', 'ALL');
            END IF;
        END $$;
    """)
    op.execute(f"""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = '{STAGE_DECISION_ENUM}') THEN
                CREATE TYPE {STAGE_DECISION_ENUM} AS ENUM ('APPROVED', 'REJECTED', 'AUTO_ADVANCED');
            END IF;
        END $$;
    """)

    # --- dfsecure_approval_stages ---
    op.create_table(
        "dfsecure_approval_stages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("policy_id", sa.String(36), sa.ForeignKey("dfsecure_railguard_policies.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("stage_order", sa.Integer, nullable=False),
        sa.Column("stage_name", sa.String(100), nullable=False),
        sa.Column("approver_user_ids", ARRAY(sa.String(36)), nullable=False),
        sa.Column("approval_mode", PG_ENUM(APPROVAL_MODE_ENUM, name=APPROVAL_MODE_ENUM, create_type=False), nullable=False, server_default="ANY_ONE"),
        sa.Column("auto_approve_after_hours", sa.Integer, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=True),
        sa.UniqueConstraint("policy_id", "stage_order", name="uq_dfsecure_approval_stages_policy_order"),
    )

    # --- dfsecure_approval_stage_decisions ---
    op.create_table(
        "dfsecure_approval_stage_decisions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("request_id", sa.String(36), sa.ForeignKey("dfsecure_approval_requests.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("stage_id", sa.String(36), sa.ForeignKey("dfsecure_approval_stages.id", ondelete="SET NULL"), nullable=True),
        sa.Column("stage_order", sa.Integer, nullable=False),
        sa.Column("stage_name", sa.String(100), nullable=False),
        sa.Column("decision", PG_ENUM(STAGE_DECISION_ENUM, name=STAGE_DECISION_ENUM, create_type=False), nullable=False),
        sa.Column("decided_by", sa.String(36), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("comment", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # --- Add columns to approval_requests ---
    op.add_column(
        "dfsecure_approval_requests",
        sa.Column("current_stage", sa.Integer, nullable=False, server_default="1"),
    )
    op.add_column(
        "dfsecure_approval_requests",
        sa.Column("total_stages", sa.Integer, nullable=False, server_default="1"),
    )


def downgrade() -> None:
    op.drop_column("dfsecure_approval_requests", "total_stages")
    op.drop_column("dfsecure_approval_requests", "current_stage")
    op.drop_table("dfsecure_approval_stage_decisions")
    op.drop_table("dfsecure_approval_stages")
    op.execute(f"DROP TYPE IF EXISTS {STAGE_DECISION_ENUM}")
    op.execute(f"DROP TYPE IF EXISTS {APPROVAL_MODE_ENUM}")
