"""Add rule_field_selections table for user-driven field mapping.

Users must explicitly select which source table columns each rule
targets before TRANSFORMATION mode execution is allowed.

Revision ID: 20260304_0062_rule_field_selections
Revises: 20260303_0061_fusion_extraction_templates
Create Date: 2026-03-04
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260304_0062_rule_field_selections'
down_revision = '20260303_0061_fusion_extraction_templates'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'rule_field_selections',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('rule_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('rules.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('source_table_id', postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column('field_mappings', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('is_confirmed', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('auto_suggestions', postgresql.JSONB, server_default='{}'),
        sa.Column('created_by', sa.String(255), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.UniqueConstraint('project_id', 'rule_id', 'source_table_id', name='uq_rule_field_selection_project_rule_table'),
    )


def downgrade() -> None:
    op.drop_table('rule_field_selections')
