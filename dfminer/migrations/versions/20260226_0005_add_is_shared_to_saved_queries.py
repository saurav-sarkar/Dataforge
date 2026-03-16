"""Add is_shared column to dfminer_saved_queries

Revision ID: 20260226_0005_add_is_shared_to_saved_queries
Revises: 20260225_0004_saved_queries
Create Date: 2026-02-26 00:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = '20260226_0005_add_is_shared_to_saved_queries'
down_revision = '20260225_0004_saved_queries'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'dfminer_saved_queries',
        sa.Column('is_shared', sa.Boolean(), nullable=False, server_default='false'),
    )


def downgrade() -> None:
    op.drop_column('dfminer_saved_queries', 'is_shared')
