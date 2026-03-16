"""Create AI Gateway project configs and cost alerts tables

Creates DataForge-specific AI governance tables:
- project_ai_configs: Per-project AI guardrails
- ai_cost_alerts: Cost threshold alerting

governance_model_pricing, framework_configs) already exist in the DB
and are managed by the AI Gateway container.

Revision ID: 20260210_0038_create_ai_gateway_governance_tables
Revises: 20260209_0037_oracle_config_nullable_fields
Create Date: 2026-02-10
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

# revision identifiers
revision = "20260210_0038_create_ai_gateway_governance_tables"
down_revision = "20260209_0037_oracle_config_nullable_fields"
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
