"""Add missing audit columns to user_roles table

Revision ID: 20260113_0011_add_user_roles_audit_columns
Revises: 20260112_0010_add_file_cleaning_metadata
Create Date: 2026-01-13 05:30:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20260113_0011_add_user_roles_audit_columns'
down_revision = '20260112_0010_add_file_cleaning_metadata'
branch_labels = None
depends_on = None


def upgrade():
    """Add missing audit and control columns to user_roles table"""
    
    # Add is_active column (default True for existing records)
    op.add_column('user_roles', 
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true')
    )
    
    # Add created_at column (default to NOW() for existing records)
    op.add_column('user_roles',
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()'))
    )
    
    # Add updated_at column (default to NOW() for existing records)
    op.add_column('user_roles',
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()'))
    )
    
    # Add created_by column (nullable for existing records, will be populated by trigger/seed)
    op.add_column('user_roles',
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True)
    )
    
    # Add updated_by column (nullable for existing records)
    op.add_column('user_roles',
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True)
    )
    
    # Add foreign key constraints for created_by and updated_by
    op.create_foreign_key(
        'fk_user_roles_created_by',
        'user_roles', 'users',
        ['created_by'], ['id'],
        ondelete='SET NULL'
    )
    
    op.create_foreign_key(
        'fk_user_roles_updated_by',
        'user_roles', 'users',
        ['updated_by'], ['id'],
        ondelete='SET NULL'
    )
    
    # Add indexes for the new columns
    op.create_index('idx_user_roles_is_active', 'user_roles', ['is_active'])
    op.create_index('idx_user_roles_created_at', 'user_roles', ['created_at'])
    op.create_index('idx_user_roles_updated_at', 'user_roles', ['updated_at'])
    op.create_index('idx_user_roles_created_by', 'user_roles', ['created_by'])
    op.create_index('idx_user_roles_updated_by', 'user_roles', ['updated_by'])


def downgrade():
    """Remove the audit columns from user_roles table"""
    
    # Drop indexes
    op.drop_index('idx_user_roles_updated_by', table_name='user_roles')
    op.drop_index('idx_user_roles_created_by', table_name='user_roles')
    op.drop_index('idx_user_roles_updated_at', table_name='user_roles')
    op.drop_index('idx_user_roles_created_at', table_name='user_roles')
    op.drop_index('idx_user_roles_is_active', table_name='user_roles')
    
    # Drop foreign key constraints
    op.drop_constraint('fk_user_roles_updated_by', 'user_roles', type_='foreignkey')
    op.drop_constraint('fk_user_roles_created_by', 'user_roles', type_='foreignkey')
    
    # Drop columns
    op.drop_column('user_roles', 'updated_by')
    op.drop_column('user_roles', 'created_by')
    op.drop_column('user_roles', 'updated_at')
    op.drop_column('user_roles', 'created_at')
    op.drop_column('user_roles', 'is_active')
