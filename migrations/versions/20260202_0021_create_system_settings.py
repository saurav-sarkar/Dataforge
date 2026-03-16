"""create system_settings table

Revision ID: 20260202_0021_create_system_settings
Revises: 20260201_0020_add_erp_module_to_file_catalog
Create Date: 2026-02-02
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision = '20260202_0021_create_system_settings'
down_revision = '20260201_0020_add_erp_module_to_file_catalog'  # Update this to your latest migration revision ID
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'system_settings',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('category', sa.String(50), nullable=False, index=True),
        sa.Column('setting_key', sa.String(100), nullable=False),
        sa.Column('setting_value', sa.Text(), nullable=True),
        sa.Column('value_type', sa.String(20), nullable=False, server_default='string'),
        sa.Column('display_name', sa.String(200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_secret', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_readonly', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('select_options', sa.Text(), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_by', sa.String(100), nullable=True),
        sa.UniqueConstraint('category', 'setting_key', name='uq_system_settings_cat_key'),
    )


def downgrade():
    op.drop_table('system_settings')
