"""
Add wave assignment tables and batch entity_type_id

Creates:
  - wave_opco_assignments: Links Operating Companies to Waves
  - wave_entity_assignments: Assigns Entity Types to Waves
  
Modifies:
  - batches: Adds entity_type_id column (nullable FK to entity_types)

Revision ID: 20260205_0024_wave_assignments
Revises: 20260205_0023_add_notification_inapp_fields
Create Date: 2026-02-05
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers
revision = '20260205_0024_wave_assignments'
down_revision = '20260205_0023_add_notification_inapp_fields'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # =========================================================================
    # 1. CREATE wave_opco_assignments TABLE
    # =========================================================================
    op.create_table(
        'wave_opco_assignments',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('wave_id', UUID(as_uuid=False), sa.ForeignKey('waves.id', ondelete='CASCADE'), nullable=False),
        sa.Column('operating_company_id', UUID(as_uuid=False), sa.ForeignKey('operating_companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('assigned_by', UUID(as_uuid=False), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # Unique constraint: one OpCo can only be assigned to a wave once
    op.create_unique_constraint(
        'uq_wave_opco_assignment',
        'wave_opco_assignments',
        ['wave_id', 'operating_company_id']
    )

    # Indexes for lookup performance
    op.create_index('ix_wave_opco_wave_id', 'wave_opco_assignments', ['wave_id'])
    op.create_index('ix_wave_opco_opco_id', 'wave_opco_assignments', ['operating_company_id'])
    op.create_index('ix_wave_opco_active', 'wave_opco_assignments', ['is_active'])

    # =========================================================================
    # 2. CREATE wave_entity_assignments TABLE
    # =========================================================================
    op.create_table(
        'wave_entity_assignments',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('wave_id', UUID(as_uuid=False), sa.ForeignKey('waves.id', ondelete='CASCADE'), nullable=False),
        sa.Column('entity_type_id', UUID(as_uuid=False), sa.ForeignKey('entity_types.id', ondelete='CASCADE'), nullable=False),
        sa.Column('operating_company_id', UUID(as_uuid=False), sa.ForeignKey('operating_companies.id', ondelete='SET NULL'), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default=sa.text("'active'")),
        sa.Column('priority', sa.Integer(), nullable=True, server_default=sa.text('0')),
        sa.Column('scope_notes', sa.Text(), nullable=True),
        sa.Column('target_record_count', sa.Integer(), nullable=True),
        sa.Column('assigned_by', UUID(as_uuid=False), nullable=True),
        sa.Column('assigned_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # Unique constraint: entity assigned once per wave+opco combo (NULL opco = all)
    op.create_unique_constraint(
        'uq_wave_entity_assignment',
        'wave_entity_assignments',
        ['wave_id', 'entity_type_id', 'operating_company_id']
    )

    # Indexes for lookup performance
    op.create_index('ix_wave_entity_wave_id', 'wave_entity_assignments', ['wave_id'])
    op.create_index('ix_wave_entity_entity_type_id', 'wave_entity_assignments', ['entity_type_id'])
    op.create_index('ix_wave_entity_opco_id', 'wave_entity_assignments', ['operating_company_id'])
    op.create_index('ix_wave_entity_status', 'wave_entity_assignments', ['status'])
    op.create_index('ix_wave_entity_priority', 'wave_entity_assignments', ['priority'])

    # =========================================================================
    # 3. ADD entity_type_id TO batches TABLE
    # =========================================================================
    op.add_column(
        'batches',
        sa.Column('entity_type_id', UUID(as_uuid=False), nullable=True)
    )
    op.create_foreign_key(
        'fk_batches_entity_type',
        'batches', 'entity_types',
        ['entity_type_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_index('ix_batches_entity_type_id', 'batches', ['entity_type_id'])


def downgrade() -> None:
    # Remove batch column
    op.drop_index('ix_batches_entity_type_id', table_name='batches')
    op.drop_constraint('fk_batches_entity_type', 'batches', type_='foreignkey')
    op.drop_column('batches', 'entity_type_id')

    # Drop wave_entity_assignments
    op.drop_index('ix_wave_entity_priority', table_name='wave_entity_assignments')
    op.drop_index('ix_wave_entity_status', table_name='wave_entity_assignments')
    op.drop_index('ix_wave_entity_opco_id', table_name='wave_entity_assignments')
    op.drop_index('ix_wave_entity_entity_type_id', table_name='wave_entity_assignments')
    op.drop_index('ix_wave_entity_wave_id', table_name='wave_entity_assignments')
    op.drop_table('wave_entity_assignments')

    # Drop wave_opco_assignments
    op.drop_index('ix_wave_opco_active', table_name='wave_opco_assignments')
    op.drop_index('ix_wave_opco_opco_id', table_name='wave_opco_assignments')
    op.drop_index('ix_wave_opco_wave_id', table_name='wave_opco_assignments')
    op.drop_table('wave_opco_assignments')
