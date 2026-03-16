"""Create transformation_results table with per-rule timing tracking

Revision ID: 20260118_0014_create_transformation_results
Revises: 20260118_0013_add_osm_validation_tracking
Create Date: 2026-01-18 10:30:00

ENHANCED VERSION - Includes per-rule execution timing for performance analysis
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB, TIMESTAMP

# revision identifiers, used by Alembic.
revision = '20260118_0014_create_transformation_results'
down_revision = '20260118_0013_add_osm_validation_tracking'
branch_labels = None
depends_on = None


def upgrade():
    """Create transformation_results table with comprehensive tracking including per-rule timing"""
    
    op.create_table(
        'transformation_results',
        
        # Primary identification
        sa.Column('id', UUID(as_uuid=True), 
                  primary_key=True, 
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Unique identifier for transformation result record'),
        
        # Foreign key to file_catalog
        sa.Column('file_id', UUID(as_uuid=True), 
                  sa.ForeignKey('file_catalog.file_id', ondelete='CASCADE'),
                  nullable=False,
                  index=True,
                  comment='Reference to file in file_catalog'),
        
        # Execution tracking
        sa.Column('execution_id', UUID(as_uuid=True),
                  nullable=True,
                  index=True,
                  comment='Celery task execution ID for tracking async operations'),
        
        sa.Column('execution_timestamp', TIMESTAMP(timezone=True),
                  server_default=sa.func.now(),
                  nullable=False,
                  index=True,
                  comment='When this transformation was executed'),
        
        # Transformation type and configuration
        sa.Column('transformation_type', sa.VARCHAR(100),
                  nullable=False,
                  comment='Type of transformation: rules_engine, manual, bulk_edit, ai_assisted, etc.'),
        
        sa.Column('entity_types', JSONB,
                  nullable=True,
                  comment='Array of entity types processed (ADDRESS, CUSTOMER, SUPPLIER, etc.)'),
        
        sa.Column('configuration', JSONB,
                  nullable=True,
                  comment='Complete transformation configuration used (for reproducibility)'),
        
        # Processing statistics
        sa.Column('records_total', sa.INTEGER,
                  nullable=True,
                  comment='Total number of records in file'),
        
        sa.Column('records_processed', sa.INTEGER,
                  nullable=True,
                  comment='Number of records actually processed'),
        
        sa.Column('records_modified', sa.INTEGER,
                  nullable=True,
                  comment='Number of records that were changed'),
        
        sa.Column('records_unchanged', sa.INTEGER,
                  nullable=True,
                  comment='Number of records that passed through unchanged'),
        
        sa.Column('records_failed', sa.INTEGER,
                  nullable=True,
                  comment='Number of records that failed transformation'),
        
        # Rules execution details
        sa.Column('rules_applied_count', sa.INTEGER,
                  nullable=True,
                  comment='Total number of distinct rules applied'),
        
        sa.Column('rules_execution_summary', JSONB,
                  nullable=True,
                  comment='''Detailed summary of which rules were executed:
                  {
                    "rules_by_category": {"address": 5, "entity_name": 3},
                    "rules_by_priority": [{"rule_code": "R001", "executions": 1200}],
                    "total_rule_executions": 8500,
                    "average_rules_per_record": 0.71
                  }'''),
        
        sa.Column('rules_list', JSONB,
                  nullable=True,
                  comment='Array of rule_codes that were applied: ["R001", "R005", "R012"]'),
        
        # ⭐ NEW: Per-rule timing and performance metrics
        sa.Column('rules_timing_details', JSONB,
                  nullable=True,
                  comment='''Execution time for EACH individual rule:
                  {
                    "R001_standardize_address": {
                      "execution_time_ms": 1250,
                      "execution_time_seconds": 1.25,
                      "records_processed": 5000,
                      "records_modified": 4200,
                      "records_per_second": 4000,
                      "average_time_per_record_ms": 0.25,
                      "category": "address",
                      "priority": 1,
                      "success_rate": 0.84
                    },
                    "R005_normalize_city": {
                      "execution_time_ms": 850,
                      "execution_time_seconds": 0.85,
                      "records_processed": 5000,
                      "records_modified": 1100,
                      "records_per_second": 5882,
                      "average_time_per_record_ms": 0.17,
                      "category": "address",
                      "priority": 2,
                      "success_rate": 0.22
                    }
                  }'''),
        
        # ⭐ NEW: Rule performance analytics
        sa.Column('slowest_rules', JSONB,
                  nullable=True,
                  comment='''Top 10 slowest rules for performance optimization:
                  [
                    {"rule_code": "R001", "execution_time_ms": 1250, "records_modified": 4200},
                    {"rule_code": "R005", "execution_time_ms": 850, "records_modified": 1100}
                  ]'''),
        
        sa.Column('most_effective_rules', JSONB,
                  nullable=True,
                  comment='''Top 10 rules by number of modifications:
                  [
                    {"rule_code": "R001", "records_modified": 4200, "modification_rate": 0.84},
                    {"rule_code": "R005", "records_modified": 1100, "modification_rate": 0.22}
                  ]'''),
        
        # ⭐ NEW: Timing breakdown by phase
        sa.Column('timing_breakdown', JSONB,
                  nullable=True,
                  comment='''Time breakdown by processing phase:
                  {
                    "file_load_ms": 450,
                    "data_preparation_ms": 230,
                    "rule_execution_ms": 2100,
                    "quality_calculation_ms": 180,
                    "file_save_ms": 520,
                    "database_update_ms": 45,
                    "total_ms": 3525
                  }'''),
        
        # Quality metrics - Before/After comparison
        sa.Column('quality_before', JSONB,
                  nullable=True,
                  comment='''Quality scores before transformation:
                  {
                    "completeness": 0.75,
                    "accuracy": 0.68,
                    "consistency": 0.82,
                    "overall": 0.75
                  }'''),
        
        sa.Column('quality_after', JSONB,
                  nullable=True,
                  comment='''Quality scores after transformation:
                  {
                    "completeness": 0.92,
                    "accuracy": 0.88,
                    "consistency": 0.95,
                    "overall": 0.92
                  }'''),
        
        sa.Column('quality_improvement', JSONB,
                  nullable=True,
                  comment='''Calculated improvement delta:
                  {
                    "completeness_delta": +0.17,
                    "accuracy_delta": +0.20,
                    "consistency_delta": +0.13,
                    "overall_improvement": +0.17
                  }'''),
        
        # Performance metrics
        sa.Column('execution_started_at', TIMESTAMP(timezone=True),
                  nullable=True,
                  comment='When transformation execution started'),
        
        sa.Column('execution_completed_at', TIMESTAMP(timezone=True),
                  nullable=True,
                  comment='When transformation execution completed'),
        
        sa.Column('execution_duration_ms', sa.INTEGER,
                  nullable=True,
                  comment='Total execution time in milliseconds'),
        
        sa.Column('processing_rate_records_per_sec', sa.NUMERIC(10, 2),
                  nullable=True,
                  comment='Processing throughput (records/second)'),
        
        # Field-level changes tracking
        sa.Column('fields_modified', JSONB,
                  nullable=True,
                  comment='''Summary of field modifications:
                  {
                    "address_line1": 1200,
                    "city": 450,
                    "postal_code": 800
                  }'''),
        
        sa.Column('modifications_by_rule', JSONB,
                  nullable=True,
                  comment='''Breakdown of modifications by rule:
                  {
                    "R001_standardize_address": 1200,
                    "R005_normalize_city": 450
                  }'''),
        
        # ⭐ NEW: Field-level timing
        sa.Column('field_processing_times', JSONB,
                  nullable=True,
                  comment='''Time spent processing each field type:
                  {
                    "address_line1": {"total_ms": 580, "avg_ms_per_record": 0.12},
                    "city": {"total_ms": 320, "avg_ms_per_record": 0.06},
                    "postal_code": {"total_ms": 450, "avg_ms_per_record": 0.09}
                  }'''),
        
        # Execution status and errors
        sa.Column('execution_status', sa.VARCHAR(50),
                  nullable=False,
                  server_default='queued',
                  index=True,
                  comment='Status: queued, running, completed, failed, cancelled'),
        
        sa.Column('error_message', sa.TEXT,
                  nullable=True,
                  comment='Error message if transformation failed'),
        
        sa.Column('error_details', JSONB,
                  nullable=True,
                  comment='Detailed error information including stack trace'),
        
        sa.Column('warnings', JSONB,
                  nullable=True,
                  comment='Array of warning messages during transformation'),
        
        # User tracking
        sa.Column('executed_by', UUID(as_uuid=True),
                  nullable=True,
                  comment='User ID who triggered the transformation'),
        
        sa.Column('execution_mode', sa.VARCHAR(50),
                  nullable=True,
                  comment='How was it executed: api, scheduled, manual, batch, etc.'),
        
        # Audit trail
        sa.Column('created_at', TIMESTAMP(timezone=True),
                  server_default=sa.func.now(),
                  nullable=False,
                  comment='When this record was created'),
        
        sa.Column('created_by', UUID(as_uuid=True),
                  nullable=True,
                  comment='User who created this record'),
        
        # Additional metadata
        sa.Column('metadata', JSONB,
                  nullable=True,
                  comment='Additional metadata for extensibility'),
        
        # Version tracking
        sa.Column('ruleset_version', sa.VARCHAR(50),
                  nullable=True,
                  comment='Version of ruleset used for transformation'),
        
        sa.Column('engine_version', sa.VARCHAR(50),
                  nullable=True,
                  comment='Version of transformation engine used')
    )
    
    # Create indexes for common query patterns
    op.create_index('idx_transformation_results_file_id', 
                    'transformation_results', 
                    ['file_id'])
    
    op.create_index('idx_transformation_results_execution_id', 
                    'transformation_results', 
                    ['execution_id'])
    
    op.create_index('idx_transformation_results_execution_timestamp', 
                    'transformation_results', 
                    ['execution_timestamp'])
    
    op.create_index('idx_transformation_results_execution_status', 
                    'transformation_results', 
                    ['execution_status'])
    
    op.create_index('idx_transformation_results_transformation_type', 
                    'transformation_results', 
                    ['transformation_type'])
    
    op.create_index('idx_transformation_results_file_status', 
                    'transformation_results', 
                    ['file_id', 'execution_status'])
    
    # ⭐ NEW: Index for performance analysis queries
    op.create_index('idx_transformation_results_performance', 
                    'transformation_results', 
                    ['execution_timestamp', 'execution_duration_ms'])


def downgrade():
    """Drop transformation_results table and all indexes"""
    
    op.drop_index('idx_transformation_results_performance', 'transformation_results')
    op.drop_index('idx_transformation_results_file_status', 'transformation_results')
    op.drop_index('idx_transformation_results_transformation_type', 'transformation_results')
    op.drop_index('idx_transformation_results_execution_status', 'transformation_results')
    op.drop_index('idx_transformation_results_execution_timestamp', 'transformation_results')
    op.drop_index('idx_transformation_results_execution_id', 'transformation_results')
    op.drop_index('idx_transformation_results_file_id', 'transformation_results')
    
    op.drop_table('transformation_results')
