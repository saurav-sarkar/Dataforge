"""Create crosswalk mapping tables.

Phase 4 of Reference Data Framework:
- crosswalk_set: Source-to-target mapping groups per project
- crosswalk_rule: Individual code-to-code mappings with approval workflow

Revision ID: 20260303_0060_crosswalk_mapping_tables
Revises: 20260303_0059_global_reference_tables
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = '20260303_0060_crosswalk_mapping_tables'
down_revision = '20260303_0059_global_reference_tables'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── crosswalk_set ──────────────────────────────────────────────────
    op.create_table(
        'crosswalk_set',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('project_id', UUID(as_uuid=False), nullable=False, comment='DASM project UUID (cross-DB ref)'),
        sa.Column('crosswalk_key', sa.String(200), nullable=False, comment='e.g. LEGACY_DEPT_TO_FUSION_BU'),
        sa.Column('display_name', sa.String(300), nullable=True),
        sa.Column('source_system', sa.String(100), nullable=False, comment='Legacy system name'),
        sa.Column('target_system', sa.String(100), nullable=False, server_default='FUSION', comment='Target system'),
        sa.Column('object_name', sa.String(100), nullable=False, comment='What is being mapped'),
        sa.Column('source_ref_table', sa.String(200), nullable=True, comment='Source reference table name'),
        sa.Column('target_ref_table', sa.String(200), nullable=True, comment='Target reference table (e.g. ref_fusion_business_unit)'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='ACTIVE', comment='ACTIVE, ARCHIVED'),
        sa.Column('is_locked', sa.Boolean(), nullable=False, server_default='false', comment='Lock after approval'),
        # Audit (UUIDMixin + TimestampMixin + AuditMixin)
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('project_id', 'crosswalk_key', name='uq_crosswalk_set_project_key'),
    )
    op.create_index('ix_crosswalk_set_project', 'crosswalk_set', ['project_id'])
    op.create_index('ix_crosswalk_set_status', 'crosswalk_set', ['status'])
    op.create_index('ix_crosswalk_set_object', 'crosswalk_set', ['object_name'])
    op.create_index('ix_crosswalk_set_source', 'crosswalk_set', ['source_system'])
    op.create_index('ix_crosswalk_set_created_at', 'crosswalk_set', ['created_at'])
    op.create_index('ix_crosswalk_set_updated_at', 'crosswalk_set', ['updated_at'])

    # ── crosswalk_rule ─────────────────────────────────────────────────
    op.create_table(
        'crosswalk_rule',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('crosswalk_set_id', UUID(as_uuid=False), sa.ForeignKey('crosswalk_set.id', ondelete='CASCADE'), nullable=False, comment='FK to crosswalk_set'),
        sa.Column('source_code', sa.String(500), nullable=False),
        sa.Column('source_label', sa.String(500), nullable=True, comment='Human-readable source description'),
        sa.Column('target_code', sa.String(500), nullable=True, comment='Fusion target code (NULL = unmapped)'),
        sa.Column('target_label', sa.String(500), nullable=True, comment='Human-readable target description'),
        # AI / confidence
        sa.Column('confidence_score', sa.Numeric(5, 4), nullable=True, server_default='1.0', comment='0.0000-1.0000'),
        sa.Column('suggested_by', sa.String(20), nullable=False, server_default='USER', comment='USER, AI, RULE'),
        sa.Column('suggestion_reason', sa.Text(), nullable=True, comment='AI explanation or rule name'),
        # Approval workflow
        sa.Column('approval_status', sa.String(20), nullable=False, server_default='PENDING', comment='PENDING, APPROVED, REJECTED'),
        sa.Column('approved_by', UUID(as_uuid=False), nullable=True, comment='User UUID who approved/rejected'),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        # Display
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        # Audit (UUIDMixin + TimestampMixin + AuditMixin)
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('crosswalk_set_id', 'source_code', name='uq_crosswalk_rule_set_source'),
    )
    op.create_index('ix_crosswalk_rule_set', 'crosswalk_rule', ['crosswalk_set_id'])
    op.create_index('ix_crosswalk_rule_approval', 'crosswalk_rule', ['approval_status'])
    op.create_index('ix_crosswalk_rule_suggested_by', 'crosswalk_rule', ['suggested_by'])
    op.create_index('ix_crosswalk_rule_active', 'crosswalk_rule', ['is_active'])
    op.create_index('ix_crosswalk_rule_target', 'crosswalk_rule', ['target_code'])
    op.create_index('ix_crosswalk_rule_created_at', 'crosswalk_rule', ['created_at'])
    op.create_index('ix_crosswalk_rule_updated_at', 'crosswalk_rule', ['updated_at'])


def downgrade() -> None:
    op.drop_table('crosswalk_rule')
    op.drop_table('crosswalk_set')
