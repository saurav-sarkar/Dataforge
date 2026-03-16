"""
v2 Phase 4 Break 1 — AI Risk Assessment columns on fusion_users.

Adds risk_score, risk_assessment (JSONB), risk_assessed_at to dfsecure_fusion_users.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "20260312_0013_v2_phase4_break1_ai_risk"
down_revision = "20260312_0012_v2_phase3_break3_elevated_access"
branch_labels = None
depends_on = None


def upgrade():
    # AI Risk columns on fusion_users
    op.add_column(
        "dfsecure_fusion_users",
        sa.Column("risk_score", sa.Integer(), nullable=True),
    )
    op.add_column(
        "dfsecure_fusion_users",
        sa.Column("risk_assessment", JSONB(), nullable=True),
    )
    op.add_column(
        "dfsecure_fusion_users",
        sa.Column("risk_assessed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade():
    op.drop_column("dfsecure_fusion_users", "risk_assessed_at")
    op.drop_column("dfsecure_fusion_users", "risk_assessment")
    op.drop_column("dfsecure_fusion_users", "risk_score")
