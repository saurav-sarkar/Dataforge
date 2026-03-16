"""
v2 Phase 4 Break 3 — Webhook Connectors.

Creates dfsecure_webhook_configs table.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

revision = "20260312_0014_v2_phase4_break3_webhooks"
down_revision = "20260312_0013_v2_phase4_break1_ai_risk"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "dfsecure_webhook_configs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("secret", sa.String(500), nullable=True),
        sa.Column("event_types", ARRAY(sa.Text), nullable=False),
        sa.Column("headers", JSONB(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("last_triggered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_status_code", sa.Integer(), nullable=True),
        sa.Column("failure_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_by", sa.String(36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )


def downgrade():
    op.drop_table("dfsecure_webhook_configs")
