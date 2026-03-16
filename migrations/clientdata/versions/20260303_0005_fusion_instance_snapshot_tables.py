"""Create Fusion instance and snapshot infrastructure tables.

Phase 2 of Reference Data Framework:
- fusion_instances: Fusion Cloud environments per project
- ref_snapshots: Point-in-time extractions (immutable)
- ref_snapshot_objects: Per-object extraction status

Revision ID: 20260303_0005_fusion_instance_snapshot_tables
Revises: 20260301_0004_transformation_table_definitions

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = '20260303_0005_fusion_instance_snapshot_tables'
down_revision = '20260301_0004_transformation_table_definitions'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── fusion_instances ────────────────────────────────────────────────
    op.create_table(
        'fusion_instances',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column('project_id', UUID(as_uuid=True), nullable=False),
        sa.Column('instance_name', sa.String(200), nullable=False),
        sa.Column('instance_code', sa.String(50), nullable=False),
        sa.Column('environment_type', sa.String(20), nullable=False, server_default='DEV'),
        sa.Column('pod_url', sa.String(500), nullable=True),
        sa.Column('fusion_release', sa.String(50), nullable=True),
        sa.Column('bip_service', sa.String(20), nullable=True, comment='BIP pod: FSCM, HCM, CRM'),
        sa.Column('dfminer_connection_id', UUID(as_uuid=True), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint('project_id', 'instance_code', name='uq_fusion_instance_project_code'),
    )
    op.create_index('ix_fusion_instance_project', 'fusion_instances', ['project_id'])
    op.create_index('ix_fusion_instance_env_type', 'fusion_instances', ['environment_type'])
    op.create_index('ix_fusion_instance_active', 'fusion_instances', ['is_active'])

    # ── ref_snapshots ───────────────────────────────────────────────────
    op.create_table(
        'ref_snapshots',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column('instance_id', UUID(as_uuid=True), sa.ForeignKey('fusion_instances.id', ondelete='CASCADE'), nullable=False),
        sa.Column('snapshot_label', sa.String(200), nullable=False),
        sa.Column('snapshot_type', sa.String(20), nullable=False, server_default='FULL', comment='FULL, INCREMENTAL, SELECTIVE'),
        sa.Column('status', sa.String(20), nullable=False, server_default='PENDING', comment='PENDING, RUNNING, SUCCESS, PARTIAL, FAILED'),
        sa.Column('extracted_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('extracted_by', sa.String(100), nullable=True),
        sa.Column('object_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_rows', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('checksum', sa.String(100), nullable=True, comment='SHA-256 content hash'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('metadata', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint('instance_id', 'snapshot_label', name='uq_ref_snapshot_instance_label'),
    )
    op.create_index('ix_ref_snapshot_instance', 'ref_snapshots', ['instance_id'])
    op.create_index('ix_ref_snapshot_status', 'ref_snapshots', ['status'])
    op.create_index('ix_ref_snapshot_extracted_at', 'ref_snapshots', ['extracted_at'])

    # ── ref_snapshot_objects ────────────────────────────────────────────
    op.create_table(
        'ref_snapshot_objects',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column('snapshot_id', UUID(as_uuid=True), sa.ForeignKey('ref_snapshots.id', ondelete='CASCADE'), nullable=False),
        sa.Column('object_name', sa.String(100), nullable=False, comment='e.g. BUSINESS_UNIT, LEDGER'),
        sa.Column('object_category', sa.String(50), nullable=True, comment='ENTERPRISE_STRUCTURE, FINANCIALS, HCM, etc.'),
        sa.Column('record_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', sa.String(20), nullable=False, server_default='PENDING', comment='PENDING, RUNNING, SUCCESS, FAILED, SKIPPED'),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('dfminer_query_id', UUID(as_uuid=True), nullable=True),
        sa.Column('bip_sql_hash', sa.String(64), nullable=True, comment='SHA-256 of BIP SQL'),
        sa.Column('target_table', sa.String(200), nullable=True, comment='ref_fusion_* table'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint('snapshot_id', 'object_name', name='uq_ref_snapshot_object_name'),
    )
    op.create_index('ix_ref_snapshot_object_snapshot', 'ref_snapshot_objects', ['snapshot_id'])
    op.create_index('ix_ref_snapshot_object_category', 'ref_snapshot_objects', ['object_category'])
    op.create_index('ix_ref_snapshot_object_status', 'ref_snapshot_objects', ['status'])


def downgrade() -> None:
    op.drop_table('ref_snapshot_objects')
    op.drop_table('ref_snapshots')
    op.drop_table('fusion_instances')
