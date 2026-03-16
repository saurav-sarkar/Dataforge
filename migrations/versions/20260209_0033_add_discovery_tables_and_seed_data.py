"""Add discovery tables and columns

Creates:
- discovery_runs table (endpoint discovery orchestration)
- discovery_run_results table (individual discovery results per resource)

Alters:
- oracle_fusion_endpoints: adds discovery_run_id, discovered_at, is_discovered
- oracle_fusion_schemas: adds discovery_run_id
- entity_types: adds discovery_run_id, is_discovered, oracle_resource_name

Seed data is NOT in this migration — see:
  migrations/seed_data/08-seed-platformdb-oracle-fusion-discovery.sql

Revision ID: 20260209_0033_add_discovery_tables_and_seed_data
Revises: 20260209_0032_governance_tracker_v2
Create Date: 2026-02-09
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM

# revision identifiers
revision = '20260209_0033_add_discovery_tables_and_seed_data'
down_revision = '20260209_0032_governance_tracker_v2'
branch_labels = None
depends_on = None

# ──────────────────────────────────────────────────────────────
# Enum values
# ──────────────────────────────────────────────────────────────
DISCOVERY_STATUS_VALUES = (
    'pending', 'in_progress', 'completed', 'failed', 'cancelled'
)
DISCOVERY_TYPE_VALUES = (
    'rest', 'soap', 'both'
)
RESULT_ACTION_VALUES = (
    'new', 'updated', 'unchanged', 'deprecated'
)
REVIEW_STATUS_VALUES = (
    'pending', 'approved', 'rejected', 'deferred'
)


def upgrade() -> None:
    # ──────────────────────────────────────────────────────────
    # 1. Create ENUMs via raw SQL (IF NOT EXISTS for idempotency)
    # ──────────────────────────────────────────────────────────
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'discoverystatus') THEN
                CREATE TYPE discoverystatus AS ENUM (
                    'pending', 'in_progress', 'completed', 'failed', 'cancelled'
                );
            END IF;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'discoverytype') THEN
                CREATE TYPE discoverytype AS ENUM (
                    'rest', 'soap', 'both'
                );
            END IF;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'resultaction') THEN
                CREATE TYPE resultaction AS ENUM (
                    'new', 'updated', 'unchanged', 'deprecated'
                );
            END IF;
        END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'reviewstatus') THEN
                CREATE TYPE reviewstatus AS ENUM (
                    'pending', 'approved', 'rejected', 'deferred'
                );
            END IF;
        END $$;
    """)

    # PG_ENUM references (create_type=False since we created above)
    discovery_status = PG_ENUM(*DISCOVERY_STATUS_VALUES, name='discoverystatus', create_type=False)
    discovery_type = PG_ENUM(*DISCOVERY_TYPE_VALUES, name='discoverytype', create_type=False)
    result_action = PG_ENUM(*RESULT_ACTION_VALUES, name='resultaction', create_type=False)
    review_status = PG_ENUM(*REVIEW_STATUS_VALUES, name='reviewstatus', create_type=False)

    # ──────────────────────────────────────────────────────────
    # 2. Create discovery_runs table
    # ──────────────────────────────────────────────────────────
    op.create_table(
        'discovery_runs',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),

        # Scope
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('oracle_config_id', UUID(as_uuid=True), sa.ForeignKey('oracle_api_configs.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('erp_system_id', UUID(as_uuid=True), sa.ForeignKey('erp_systems.id', ondelete='SET NULL'), nullable=True),

        # Discovery params
        sa.Column('discovery_type', discovery_type, nullable=False, server_default='rest'),
        sa.Column('pod_base_url', sa.String(500), nullable=False),
        sa.Column('rest_version', sa.String(50), nullable=True, comment='e.g. 11.13.18.05'),
        sa.Column('auth_type', sa.String(50), nullable=False, server_default='BASIC'),
        sa.Column('auth_credentials_encrypted', sa.Text, nullable=True, comment='Encrypted JSON blob'),

        # Rate limiting / throttle
        sa.Column('max_requests_per_second', sa.Integer, nullable=False, server_default='5'),
        sa.Column('max_concurrent_requests', sa.Integer, nullable=False, server_default='3'),
        sa.Column('timeout_seconds', sa.Integer, nullable=False, server_default='120'),

        # Status
        sa.Column('status', discovery_status, nullable=False, server_default='pending'),
        sa.Column('status_message', sa.Text, nullable=True),
        sa.Column('progress_pct', sa.Integer, nullable=False, server_default='0'),

        # Metrics
        sa.Column('total_resources_found', sa.Integer, nullable=False, server_default='0'),
        sa.Column('new_resources', sa.Integer, nullable=False, server_default='0'),
        sa.Column('updated_resources', sa.Integer, nullable=False, server_default='0'),
        sa.Column('unchanged_resources', sa.Integer, nullable=False, server_default='0'),
        sa.Column('deprecated_resources', sa.Integer, nullable=False, server_default='0'),
        sa.Column('errors_count', sa.Integer, nullable=False, server_default='0'),

        # Execution
        sa.Column('started_at', sa.DateTime, nullable=True),
        sa.Column('completed_at', sa.DateTime, nullable=True),
        sa.Column('duration_seconds', sa.Integer, nullable=True),
        sa.Column('celery_task_id', sa.String(255), nullable=True),

        # Audit
        sa.Column('initiated_by', sa.String(100), nullable=False, server_default='system'),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),

        # Metadata
        sa.Column('metadata_', JSONB, nullable=True),
    )

    op.create_index('idx_discovery_runs_status', 'discovery_runs', ['status'])
    op.create_index('idx_discovery_runs_project_status', 'discovery_runs', ['project_id', 'status'])

    # ──────────────────────────────────────────────────────────
    # 3. Create discovery_run_results table
    # ──────────────────────────────────────────────────────────
    op.create_table(
        'discovery_run_results',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),

        # Parent
        sa.Column('discovery_run_id', UUID(as_uuid=True), sa.ForeignKey('discovery_runs.id', ondelete='CASCADE'), nullable=False, index=True),

        # Resource identification
        sa.Column('resource_name', sa.String(500), nullable=False, comment='Oracle resource path e.g. invoices'),
        sa.Column('resource_url', sa.String(1000), nullable=True),
        sa.Column('protocol', sa.String(10), nullable=False, server_default='REST'),

        # Classification
        sa.Column('suggested_entity_code', sa.String(100), nullable=True),
        sa.Column('suggested_entity_name', sa.String(255), nullable=True),
        sa.Column('suggested_module_code', sa.String(50), nullable=True),
        sa.Column('suggested_domain', sa.String(100), nullable=True),
        sa.Column('classification_confidence', sa.Numeric(5, 2), nullable=True),

        # Diff
        sa.Column('action', result_action, nullable=False, server_default='new'),
        sa.Column('diff_summary', sa.Text, nullable=True),
        sa.Column('diff_details', JSONB, nullable=True, comment='Field-level diff'),
        sa.Column('is_breaking_change', sa.Boolean, nullable=False, server_default='false'),

        # Schema snapshot
        sa.Column('discovered_schema', JSONB, nullable=True, comment='Raw /describe response'),
        sa.Column('discovered_fields', JSONB, nullable=True),
        sa.Column('discovered_child_resources', JSONB, nullable=True),

        # Matching to existing
        sa.Column('matched_endpoint_id', UUID(as_uuid=True), sa.ForeignKey('oracle_fusion_endpoints.id', ondelete='SET NULL'), nullable=True),
        sa.Column('matched_entity_type_id', UUID(as_uuid=True), sa.ForeignKey('entity_types.id', ondelete='SET NULL'), nullable=True),

        # Review
        sa.Column('review_status', review_status, nullable=False, server_default='pending'),
        sa.Column('reviewed_by', sa.String(100), nullable=True),
        sa.Column('reviewed_at', sa.DateTime, nullable=True),
        sa.Column('review_notes', sa.Text, nullable=True),

        # Commit tracking
        sa.Column('committed', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('committed_at', sa.DateTime, nullable=True),
        sa.Column('committed_endpoint_id', UUID(as_uuid=True), nullable=True),
        sa.Column('committed_entity_type_id', UUID(as_uuid=True), nullable=True),

        # Audit
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
    )

    op.create_index('idx_drr_run_action', 'discovery_run_results', ['discovery_run_id', 'action'])
    op.create_index('idx_drr_review_status', 'discovery_run_results', ['review_status'])
    op.create_index('idx_drr_resource_name', 'discovery_run_results', ['resource_name'])

    # ──────────────────────────────────────────────────────────
    # 4. ALTER oracle_fusion_endpoints — add discovery columns
    # ──────────────────────────────────────────────────────────
    op.add_column('oracle_fusion_endpoints', sa.Column('discovery_run_id', UUID(as_uuid=True), sa.ForeignKey('discovery_runs.id', ondelete='SET NULL'), nullable=True))
    op.add_column('oracle_fusion_endpoints', sa.Column('discovered_at', sa.DateTime, nullable=True))
    op.add_column('oracle_fusion_endpoints', sa.Column('is_discovered', sa.Boolean, nullable=False, server_default='false'))

    # ──────────────────────────────────────────────────────────
    # 5. ALTER oracle_fusion_schemas — add discovery_run_id
    # ──────────────────────────────────────────────────────────
    op.add_column('oracle_fusion_schemas', sa.Column('discovery_run_id', UUID(as_uuid=True), sa.ForeignKey('discovery_runs.id', ondelete='SET NULL'), nullable=True))

    # ──────────────────────────────────────────────────────────
    # 6. ALTER entity_types — add discovery columns
    # ──────────────────────────────────────────────────────────
    op.add_column('entity_types', sa.Column('discovery_run_id', UUID(as_uuid=True), sa.ForeignKey('discovery_runs.id', ondelete='SET NULL'), nullable=True))
    op.add_column('entity_types', sa.Column('is_discovered', sa.Boolean, nullable=False, server_default='false'))
    op.add_column('entity_types', sa.Column('oracle_resource_name', sa.String(500), nullable=True))


def downgrade() -> None:
    # Drop discovery columns from entity_types
    op.drop_column('entity_types', 'oracle_resource_name')
    op.drop_column('entity_types', 'is_discovered')
    op.drop_column('entity_types', 'discovery_run_id')

    # Drop discovery column from oracle_fusion_schemas
    op.drop_column('oracle_fusion_schemas', 'discovery_run_id')

    # Drop discovery columns from oracle_fusion_endpoints
    op.drop_column('oracle_fusion_endpoints', 'is_discovered')
    op.drop_column('oracle_fusion_endpoints', 'discovered_at')
    op.drop_column('oracle_fusion_endpoints', 'discovery_run_id')

    # Drop tables
    op.drop_table('discovery_run_results')
    op.drop_table('discovery_runs')

    # Drop enums
    op.execute("DROP TYPE IF EXISTS reviewstatus;")
    op.execute("DROP TYPE IF EXISTS resultaction;")
    op.execute("DROP TYPE IF EXISTS discoverytype;")
    op.execute("DROP TYPE IF EXISTS discoverystatus;")
