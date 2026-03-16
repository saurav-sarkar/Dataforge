"""Phase 5: Mapping Execution Engine Tables

Revision ID: 20260131_0019_mapping_execution
Revises: 20260127_0018_mapping_governance
Create Date: 2026-01-31

Tables Created:
- mapping_executions: Track execution jobs for source-to-load transformations
- mapping_execution_records: Per-record tracking during execution
- mapping_execution_errors: Detailed error logging for failed records
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20260131_0019_mapping_execution'
down_revision = '20260127_0018_mapping_governance'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ==========================================================================
    # ENUM TYPE: mapping_execution_status
    # ==========================================================================
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE mapping_execution_status AS ENUM (
                'pending',
                'queued',
                'running',
                'paused',
                'completed',
                'completed_with_errors',
                'failed',
                'cancelled'
            );
        EXCEPTION WHEN duplicate_object THEN null;
        END $$;
    """)

    # ==========================================================================
    # ENUM TYPE: record_execution_status
    # ==========================================================================
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE record_execution_status AS ENUM (
                'pending',
                'transforming',
                'validating',
                'transformed',
                'skipped',
                'failed'
            );
        EXCEPTION WHEN duplicate_object THEN null;
        END $$;
    """)

    # ==========================================================================
    # Create ENUM references that won't auto-create the type
    # ==========================================================================
    mapping_execution_status_enum = postgresql.ENUM(
        'pending', 'queued', 'running', 'paused', 'completed', 
        'completed_with_errors', 'failed', 'cancelled',
        name='mapping_execution_status',
        create_type=False
    )
    
    record_execution_status_enum = postgresql.ENUM(
        'pending', 'transforming', 'validating', 'transformed', 'skipped', 'failed',
        name='record_execution_status',
        create_type=False
    )

    # ==========================================================================
    # TABLE: mapping_executions
    # ==========================================================================
    op.create_table(
        'mapping_executions',
        # Primary Key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # Foreign Keys - Core References
        sa.Column('mapping_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('source_to_load_mappings.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('mapping_version_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('mapping_versions.id'), nullable=True),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('source_table_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('source_table_definitions.id'), nullable=False),
        sa.Column('load_table_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('load_table_definitions.id'), nullable=False),
        
        # Execution Identity
        sa.Column('execution_name', sa.String(200), nullable=True),
        sa.Column('execution_code', sa.String(100), nullable=True),
        sa.Column('batch_id', sa.String(100), nullable=True, index=True),
        sa.Column('celery_task_id', sa.String(255), nullable=True, index=True),
        
        # Status Tracking - Using postgresql.ENUM with create_type=False
        sa.Column('status', mapping_execution_status_enum,
                  nullable=False, server_default='pending', index=True),
        sa.Column('status_message', sa.Text, nullable=True),
        
        # Execution Scope
        sa.Column('execution_mode', sa.String(50), server_default='full', nullable=False),  # full, incremental, retry_failed
        sa.Column('source_filter', postgresql.JSONB, nullable=True),  # WHERE clause or row IDs for partial execution
        sa.Column('batch_size', sa.Integer, server_default='1000', nullable=False),
        sa.Column('max_errors_before_abort', sa.Integer, server_default='100', nullable=True),
        
        # Progress Tracking
        sa.Column('total_source_records', sa.Integer, nullable=True),
        sa.Column('records_processed', sa.Integer, server_default='0', nullable=False),
        sa.Column('records_transformed', sa.Integer, server_default='0', nullable=False),
        sa.Column('records_skipped', sa.Integer, server_default='0', nullable=False),
        sa.Column('records_failed', sa.Integer, server_default='0', nullable=False),
        sa.Column('progress_percent', sa.Numeric(5, 2), server_default='0', nullable=False),
        sa.Column('current_batch', sa.Integer, server_default='0', nullable=False),
        sa.Column('total_batches', sa.Integer, nullable=True),
        
        # Timing
        sa.Column('queued_at', sa.DateTime, nullable=True),
        sa.Column('started_at', sa.DateTime, nullable=True),
        sa.Column('completed_at', sa.DateTime, nullable=True),
        sa.Column('duration_seconds', sa.Numeric(12, 3), nullable=True),
        sa.Column('estimated_completion', sa.DateTime, nullable=True),
        
        # Performance Metrics
        sa.Column('records_per_second', sa.Numeric(10, 2), nullable=True),
        sa.Column('avg_transform_time_ms', sa.Numeric(10, 3), nullable=True),
        sa.Column('avg_lookup_time_ms', sa.Numeric(10, 3), nullable=True),
        
        # Configuration Snapshot (for reproducibility)
        sa.Column('field_mappings_snapshot', postgresql.JSONB, nullable=True),
        sa.Column('transform_rules_snapshot', postgresql.JSONB, nullable=True),
        sa.Column('reference_joins_snapshot', postgresql.JSONB, nullable=True),
        sa.Column('default_values_snapshot', postgresql.JSONB, nullable=True),
        
        # Error Summary
        sa.Column('error_summary', postgresql.JSONB, nullable=True),
        sa.Column('last_error', sa.Text, nullable=True),
        sa.Column('error_categories', postgresql.JSONB, nullable=True),  # {category: count}
        
        # Retry Configuration
        sa.Column('retry_count', sa.Integer, server_default='0', nullable=False),
        sa.Column('max_retries', sa.Integer, server_default='3', nullable=False),
        sa.Column('parent_execution_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('mapping_executions.id'), nullable=True),
        
        # Output Reference
        sa.Column('output_load_table', sa.String(200), nullable=True),
        sa.Column('output_row_count', sa.Integer, nullable=True),
        
        # Audit
        sa.Column('initiated_by', sa.String(100), nullable=True),
        sa.Column('initiated_by_email', sa.String(200), nullable=True),
        sa.Column('cancelled_by', sa.String(100), nullable=True),
        sa.Column('cancelled_at', sa.DateTime, nullable=True),
        sa.Column('cancellation_reason', sa.Text, nullable=True),
        
        # Timestamps
        sa.Column('created_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        
        # Indexes will be created separately
    )

    # Additional indexes for mapping_executions
    op.create_index('idx_mapping_exec_project_status', 'mapping_executions', ['project_id', 'status'])
    op.create_index('idx_mapping_exec_created_at', 'mapping_executions', ['created_at'])
    op.create_index('idx_mapping_exec_started_at', 'mapping_executions', ['started_at'])
    op.create_index('idx_mapping_exec_completed_at', 'mapping_executions', ['completed_at'])

    # ==========================================================================
    # TABLE: mapping_execution_records
    # ==========================================================================
    op.create_table(
        'mapping_execution_records',
        # Primary Key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # Foreign Keys
        sa.Column('execution_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('mapping_executions.id', ondelete='CASCADE'), nullable=False, index=True),
        
        # Source Record Reference
        sa.Column('source_table_name', sa.String(200), nullable=False),
        sa.Column('source_record_id', postgresql.UUID(as_uuid=True), nullable=True),  # _src_id from source table
        sa.Column('source_row_number', sa.Integer, nullable=True),
        sa.Column('source_record_hash', sa.String(64), nullable=True),
        
        # Status - Using postgresql.ENUM with create_type=False
        sa.Column('status', record_execution_status_enum,
                  nullable=False, server_default='pending', index=True),
        sa.Column('status_message', sa.Text, nullable=True),
        
        # Processing Details
        sa.Column('batch_number', sa.Integer, nullable=True),
        sa.Column('processing_order', sa.Integer, nullable=True),
        
        # Transformation Data
        sa.Column('source_data', postgresql.JSONB, nullable=True),  # Original source record
        sa.Column('transformed_data', postgresql.JSONB, nullable=True),  # After transformation
        sa.Column('lookup_results', postgresql.JSONB, nullable=True),  # Reference lookup results
        sa.Column('applied_defaults', postgresql.JSONB, nullable=True),  # Default values applied
        sa.Column('applied_transforms', postgresql.JSONB, nullable=True),  # Transform rules applied
        
        # Output Reference
        sa.Column('load_table_name', sa.String(200), nullable=True),
        sa.Column('load_record_id', postgresql.UUID(as_uuid=True), nullable=True),  # _load_id in load table
        
        # Validation
        sa.Column('validation_passed', sa.Boolean, nullable=True),
        sa.Column('validation_warnings', postgresql.JSONB, nullable=True),
        sa.Column('validation_errors', postgresql.JSONB, nullable=True),
        
        # Timing (for performance analysis)
        sa.Column('transform_started_at', sa.DateTime, nullable=True),
        sa.Column('transform_completed_at', sa.DateTime, nullable=True),
        sa.Column('transform_duration_ms', sa.Numeric(10, 3), nullable=True),
        sa.Column('lookup_duration_ms', sa.Numeric(10, 3), nullable=True),
        sa.Column('validation_duration_ms', sa.Numeric(10, 3), nullable=True),
        
        # Error Reference
        sa.Column('error_count', sa.Integer, server_default='0', nullable=False),
        sa.Column('has_errors', sa.Boolean, server_default='false', nullable=False),
        
        # Retry Tracking
        sa.Column('retry_count', sa.Integer, server_default='0', nullable=False),
        sa.Column('last_retry_at', sa.DateTime, nullable=True),
        
        # Timestamps
        sa.Column('created_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )

    # Additional indexes for mapping_execution_records
    op.create_index('idx_exec_records_exec_status', 'mapping_execution_records', ['execution_id', 'status'])
    op.create_index('idx_exec_records_source_record', 'mapping_execution_records', ['execution_id', 'source_record_id'])
    op.create_index('idx_exec_records_batch', 'mapping_execution_records', ['execution_id', 'batch_number'])
    op.create_index('idx_exec_records_has_errors', 'mapping_execution_records', ['execution_id', 'has_errors'])
    op.create_index('idx_exec_records_load_record', 'mapping_execution_records', ['load_record_id'])

    # ==========================================================================
    # TABLE: mapping_execution_errors
    # ==========================================================================
    op.create_table(
        'mapping_execution_errors',
        # Primary Key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # Foreign Keys
        sa.Column('execution_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('mapping_executions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('record_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('mapping_execution_records.id', ondelete='CASCADE'), nullable=True, index=True),
        
        # Error Classification
        sa.Column('error_category', sa.String(100), nullable=False, index=True),
        # Categories: transform_error, lookup_error, validation_error, data_type_error, 
        #             required_field_missing, reference_not_found, constraint_violation, system_error
        sa.Column('error_code', sa.String(50), nullable=True, index=True),
        sa.Column('error_severity', sa.String(20), server_default='error', nullable=False),  # warning, error, critical
        
        # Error Details
        sa.Column('error_message', sa.Text, nullable=False),
        sa.Column('error_detail', sa.Text, nullable=True),
        sa.Column('error_hint', sa.Text, nullable=True),  # Suggested fix
        
        # Context
        sa.Column('source_field', sa.String(200), nullable=True),
        sa.Column('target_field', sa.String(200), nullable=True),
        sa.Column('source_value', sa.Text, nullable=True),
        sa.Column('expected_type', sa.String(100), nullable=True),
        sa.Column('actual_type', sa.String(100), nullable=True),
        
        # Location
        sa.Column('source_row_number', sa.Integer, nullable=True),
        sa.Column('batch_number', sa.Integer, nullable=True),
        
        # Transform Context
        sa.Column('transform_rule_name', sa.String(200), nullable=True),
        sa.Column('transform_rule_config', postgresql.JSONB, nullable=True),
        sa.Column('lookup_table', sa.String(200), nullable=True),
        sa.Column('lookup_key', sa.String(200), nullable=True),
        
        # Stack Trace (for debugging)
        sa.Column('stack_trace', sa.Text, nullable=True),
        
        # Resolution Tracking
        sa.Column('is_resolved', sa.Boolean, server_default='false', nullable=False),
        sa.Column('resolved_by', sa.String(100), nullable=True),
        sa.Column('resolved_at', sa.DateTime, nullable=True),
        sa.Column('resolution_notes', sa.Text, nullable=True),
        sa.Column('resolution_action', sa.String(100), nullable=True),  # manual_fix, retry_success, skipped, ignored
        
        # Timestamps
        sa.Column('occurred_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )

    # Additional indexes for mapping_execution_errors
    op.create_index('idx_exec_errors_exec_category', 'mapping_execution_errors', ['execution_id', 'error_category'])
    op.create_index('idx_exec_errors_exec_severity', 'mapping_execution_errors', ['execution_id', 'error_severity'])
    op.create_index('idx_exec_errors_unresolved', 'mapping_execution_errors', ['execution_id', 'is_resolved'])
    op.create_index('idx_exec_errors_occurred_at', 'mapping_execution_errors', ['occurred_at'])
    op.create_index('idx_exec_errors_source_field', 'mapping_execution_errors', ['source_field'])
    op.create_index('idx_exec_errors_target_field', 'mapping_execution_errors', ['target_field'])

    print("✅ Phase 5: Mapping Execution Engine tables created successfully")


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('mapping_execution_errors')
    op.drop_table('mapping_execution_records')
    op.drop_table('mapping_executions')
    
    # Drop enum types
    op.execute("DROP TYPE IF EXISTS record_execution_status")
    op.execute("DROP TYPE IF EXISTS mapping_execution_status")
    
    print("✅ Phase 5: Mapping Execution Engine tables dropped successfully")
