"""Create mapping_ai_suggestions table and seed mapping rule
categories + templates.

Revision ID: 20260226_0055_mapping_ai_and_rules
Revises: 20260226_0054_drop_sha256_unique_constraint
"""
import os
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260226_0055_mapping_ai_and_rules'
down_revision = '20260226_0054_drop_sha256_unique_constraint'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 1. Create mapping_ai_suggestions table ────────────────────────────
    op.create_table(
        'mapping_ai_suggestions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('mapping_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('batch_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('target_field_name', sa.String(200), nullable=False),
        sa.Column('target_field_type', sa.String(50), nullable=True),
        sa.Column('is_required', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('suggested_source_field', sa.String(200), nullable=True),
        sa.Column('suggested_source_fields', postgresql.JSONB(), nullable=True),
        sa.Column('mapping_type', sa.String(50), server_default='direct', nullable=False),
        sa.Column('transformation_rule', postgresql.JSONB(), nullable=True),
        sa.Column('lookup_config', postgresql.JSONB(), nullable=True),
        sa.Column('constant_value', sa.String(500), nullable=True),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('reasoning', sa.Text(), nullable=False),
        sa.Column('suggestion_source', sa.String(30), server_default='ai', nullable=False),
        sa.Column('ai_model_used', sa.String(100), nullable=True),
        sa.Column('status', sa.String(30), server_default='pending', nullable=False),
        sa.Column('accepted_by', sa.String(255), nullable=True),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('rejected_by', sa.String(255), nullable=True),
        sa.Column('rejected_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        sa.Column('applied_field_mapping_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('applied_rule_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    # Indexes
    op.create_index('ix_mapping_ai_sugg_mapping_id', 'mapping_ai_suggestions', ['mapping_id'])
    op.create_index('ix_mapping_ai_sugg_mapping_status', 'mapping_ai_suggestions', ['mapping_id', 'status'])
    op.create_index('ix_mapping_ai_sugg_batch', 'mapping_ai_suggestions', ['batch_id'])
    op.create_index('ix_mapping_ai_sugg_status', 'mapping_ai_suggestions', ['status'])

    # ── 2. Run seed files ─────────────────────────────────────────────────
    seed_dir = os.path.join(os.path.dirname(__file__), '..', 'seed_data')

    for seed_file in [
        '26-seed-mapping-rule-categories.sql',
        '27-seed-mapping-rule-templates.sql',
    ]:
        path = os.path.join(seed_dir, seed_file)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                sql = f.read()
            # Execute each statement separated by semicolons
            for statement in sql.split(';'):
                cleaned = statement.strip()
                if cleaned and not cleaned.startswith('--'):
                    op.execute(sa.text(cleaned))


def downgrade() -> None:
    op.drop_index('ix_mapping_ai_sugg_status', 'mapping_ai_suggestions')
    op.drop_index('ix_mapping_ai_sugg_batch', 'mapping_ai_suggestions')
    op.drop_index('ix_mapping_ai_sugg_mapping_status', 'mapping_ai_suggestions')
    op.drop_index('ix_mapping_ai_sugg_mapping_id', 'mapping_ai_suggestions')
    op.drop_table('mapping_ai_suggestions')

    # Note: seed data (categories + templates) is not removed on downgrade
    # to avoid breaking existing rules that reference them.
