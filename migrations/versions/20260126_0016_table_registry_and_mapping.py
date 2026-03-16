"""Phase 1: Table Registry and Field Mapping Tables

This migration creates the foundational tables for:
1. Source table definitions (registry for tables created from MinIO files)
2. Load table definitions (registry for tables created from API schemas)
3. Reference table definitions (registry for tables extracted from Oracle Fusion)
4. Source-to-load mappings (field mapping configurations)
5. Field mapping details (individual field-level mappings)
6. AI provider configs (super user only - hidden from regular users)
7. AI use case configs (super user only)
8. AI usage logs (super user only)

Revision ID: 20260126_0016_table_registry_and_mapping
Revises: 20260118_0015_create_osm_validation_results
Create Date: 2026-01-26
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '20260126_0016_table_registry_and_mapping'
down_revision = '20260118_0015_create_osm_validation_results'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # =========================================================================
    # 1. SOURCE TABLE DEFINITIONS
    # Registry of source tables created in clientdata from MinIO files
    # =========================================================================
    op.create_table(
        'source_table_definitions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('table_name', sa.String(200), nullable=False),
        sa.Column('schema_name', sa.String(100), nullable=False, server_default='public'),
        sa.Column('display_name', sa.String(200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        
        # Source file reference
        sa.Column('source_file_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('source_file_path', sa.String(500), nullable=True),
        sa.Column('source_file_name', sa.String(255), nullable=True),
        
        # Entity classification
        sa.Column('entity_type_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('entity_type_code', sa.String(100), nullable=True),
        
        # Table schema definition
        sa.Column('column_definitions', postgresql.JSONB(), nullable=False),
        sa.Column('primary_key_columns', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('row_count', sa.Integer(), nullable=True, server_default='0'),
        
        # Generation metadata
        sa.Column('generation_status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('generation_error', sa.Text(), nullable=True),
        sa.Column('generated_ddl', sa.Text(), nullable=True),
        
        # Version tracking
        sa.Column('table_version', sa.String(20), nullable=False, server_default='v1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('replaced_by_id', postgresql.UUID(as_uuid=True), nullable=True),
        
        # Audit columns
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name='fk_source_table_def_project'),
        sa.ForeignKeyConstraint(['entity_type_id'], ['entity_types.id'], name='fk_source_table_def_entity_type'),
        sa.UniqueConstraint('project_id', 'table_name', 'table_version', name='uq_source_table_project_name_version')
    )
    
    op.create_index('idx_source_table_def_project', 'source_table_definitions', ['project_id'])
    op.create_index('idx_source_table_def_status', 'source_table_definitions', ['generation_status'])
    op.create_index('idx_source_table_def_active', 'source_table_definitions', ['is_active'])
    
    # =========================================================================
    # 2. LOAD TABLE DEFINITIONS
    # Registry of load tables created in clientdata from Oracle API schemas
    # =========================================================================
    op.create_table(
        'load_table_definitions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('endpoint_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('table_name', sa.String(200), nullable=False),
        sa.Column('schema_name', sa.String(100), nullable=False, server_default='public'),
        sa.Column('display_name', sa.String(200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        
        # Schema source reference
        sa.Column('source_schema_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('api_endpoint_url', sa.String(500), nullable=True),
        sa.Column('api_protocol', sa.String(20), nullable=True),
        
        # Table schema definition
        sa.Column('column_definitions', postgresql.JSONB(), nullable=False),
        sa.Column('api_field_mappings', postgresql.JSONB(), nullable=True),
        sa.Column('required_columns', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('optional_columns', postgresql.ARRAY(sa.String()), nullable=True),
        
        # Standard columns included
        sa.Column('standard_columns_included', postgresql.JSONB(), nullable=True),
        
        # Generation metadata
        sa.Column('generation_status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('generation_error', sa.Text(), nullable=True),
        sa.Column('generated_ddl', sa.Text(), nullable=True),
        sa.Column('generated_at', sa.DateTime(), nullable=True),
        
        # Version tracking
        sa.Column('table_version', sa.String(20), nullable=False, server_default='v1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('replaced_by_id', postgresql.UUID(as_uuid=True), nullable=True),
        
        # Audit columns
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['endpoint_id'], ['oracle_fusion_endpoints.id'], name='fk_load_table_def_endpoint'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name='fk_load_table_def_project'),
        sa.ForeignKeyConstraint(['source_schema_id'], ['oracle_fusion_schemas.id'], name='fk_load_table_def_schema'),
        sa.UniqueConstraint('endpoint_id', 'table_version', name='uq_load_table_endpoint_version')
    )
    
    op.create_index('idx_load_table_def_endpoint', 'load_table_definitions', ['endpoint_id'])
    op.create_index('idx_load_table_def_project', 'load_table_definitions', ['project_id'])
    op.create_index('idx_load_table_def_status', 'load_table_definitions', ['generation_status'])
    
    # =========================================================================
    # 3. REFERENCE TABLE DEFINITIONS
    # Registry of reference tables extracted from Oracle Fusion
    # =========================================================================
    op.create_table(
        'reference_table_definitions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('table_name', sa.String(200), nullable=False),
        sa.Column('schema_name', sa.String(100), nullable=False, server_default='public'),
        sa.Column('display_name', sa.String(200), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        
        # Oracle source information
        sa.Column('oracle_object_name', sa.String(200), nullable=False),
        sa.Column('oracle_object_type', sa.String(50), nullable=True),
        sa.Column('oracle_environment', sa.String(50), nullable=True),
        sa.Column('oracle_api_config_id', postgresql.UUID(as_uuid=True), nullable=True),
        
        # Extraction configuration
        sa.Column('extraction_query', sa.Text(), nullable=True),
        sa.Column('extraction_api_endpoint', sa.String(500), nullable=True),
        sa.Column('extraction_filters', postgresql.JSONB(), nullable=True),
        sa.Column('extraction_fields', postgresql.ARRAY(sa.String()), nullable=True),
        
        # Table schema definition
        sa.Column('column_definitions', postgresql.JSONB(), nullable=False),
        sa.Column('primary_key_columns', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('row_count', sa.Integer(), nullable=True, server_default='0'),
        
        # Extraction status
        sa.Column('extraction_status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('extraction_error', sa.Text(), nullable=True),
        sa.Column('last_extracted_at', sa.DateTime(), nullable=True),
        sa.Column('extraction_duration_seconds', sa.Integer(), nullable=True),
        
        # Refresh configuration
        sa.Column('auto_refresh_enabled', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('refresh_schedule_cron', sa.String(100), nullable=True),
        sa.Column('next_refresh_at', sa.DateTime(), nullable=True),
        
        # Generation metadata
        sa.Column('generated_ddl', sa.Text(), nullable=True),
        
        # Version tracking
        sa.Column('table_version', sa.String(20), nullable=False, server_default='v1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        
        # Audit columns
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name='fk_ref_table_def_project'),
        sa.ForeignKeyConstraint(['oracle_api_config_id'], ['oracle_api_configs.id'], name='fk_ref_table_def_oracle_config'),
        sa.UniqueConstraint('oracle_object_name', 'oracle_environment', 'table_version', name='uq_ref_table_oracle_env_version')
    )
    
    op.create_index('idx_ref_table_def_project', 'reference_table_definitions', ['project_id'])
    op.create_index('idx_ref_table_def_oracle_object', 'reference_table_definitions', ['oracle_object_name'])
    op.create_index('idx_ref_table_def_status', 'reference_table_definitions', ['extraction_status'])
    
    # =========================================================================
    # 4. SOURCE TO LOAD MAPPINGS
    # Field mapping configurations between source and load tables
    # =========================================================================
    op.create_table(
        'source_to_load_mappings',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_table_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('load_table_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('endpoint_id', postgresql.UUID(as_uuid=True), nullable=True),
        
        # Mapping identification
        sa.Column('mapping_name', sa.String(200), nullable=False),
        sa.Column('mapping_code', sa.String(100), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        
        # Relationship configuration
        sa.Column('relationship_type', sa.String(20), nullable=False, server_default='one_to_one'),
        sa.Column('source_key_columns', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('cardinality_config', postgresql.JSONB(), nullable=True),
        
        # Field mappings (summary)
        sa.Column('field_mappings', postgresql.JSONB(), nullable=False),
        sa.Column('mapped_field_count', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('unmapped_source_fields', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('unmapped_required_targets', postgresql.ARRAY(sa.String()), nullable=True),
        
        # Reference table joins
        sa.Column('reference_joins', postgresql.JSONB(), nullable=True),
        
        # AI suggestions (hidden from regular users)
        sa.Column('ai_suggestions', postgresql.JSONB(), nullable=True),
        sa.Column('ai_suggestion_timestamp', sa.DateTime(), nullable=True),
        sa.Column('ai_provider_used', sa.String(50), nullable=True),
        
        # Transform rules
        sa.Column('transform_rules', postgresql.JSONB(), nullable=True),
        sa.Column('default_values', postgresql.JSONB(), nullable=True),
        
        # Validation
        sa.Column('validation_rules', postgresql.JSONB(), nullable=True),
        sa.Column('last_validation_at', sa.DateTime(), nullable=True),
        sa.Column('validation_errors', postgresql.JSONB(), nullable=True),
        
        # Status and workflow
        sa.Column('status', sa.String(50), nullable=False, server_default='draft'),
        sa.Column('mapping_version', sa.String(20), nullable=False, server_default='v1'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        
        # Approval workflow
        sa.Column('submitted_for_review_at', sa.DateTime(), nullable=True),
        sa.Column('submitted_by', sa.String(100), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(), nullable=True),
        sa.Column('reviewed_by', sa.String(100), nullable=True),
        sa.Column('approved_at', sa.DateTime(), nullable=True),
        sa.Column('approved_by', sa.String(100), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        
        # Audit columns
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name='fk_mapping_project'),
        sa.ForeignKeyConstraint(['source_table_id'], ['source_table_definitions.id'], name='fk_mapping_source_table'),
        sa.ForeignKeyConstraint(['load_table_id'], ['load_table_definitions.id'], name='fk_mapping_load_table'),
        sa.ForeignKeyConstraint(['endpoint_id'], ['oracle_fusion_endpoints.id'], name='fk_mapping_endpoint'),
        sa.UniqueConstraint('source_table_id', 'load_table_id', 'mapping_version', name='uq_mapping_source_load_version')
    )
    
    op.create_index('idx_mapping_project', 'source_to_load_mappings', ['project_id'])
    op.create_index('idx_mapping_source', 'source_to_load_mappings', ['source_table_id'])
    op.create_index('idx_mapping_load', 'source_to_load_mappings', ['load_table_id'])
    op.create_index('idx_mapping_status', 'source_to_load_mappings', ['status'])
    
    # =========================================================================
    # 5. FIELD MAPPING DETAILS
    # Individual field-level mapping records
    # =========================================================================
    op.create_table(
        'field_mapping_details',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('mapping_config_id', postgresql.UUID(as_uuid=True), nullable=False),
        
        # Source field info
        sa.Column('source_field_name', sa.String(200), nullable=True),
        sa.Column('source_field_type', sa.String(50), nullable=True),
        sa.Column('source_field_position', sa.Integer(), nullable=True),
        
        # Target field info
        sa.Column('target_field_name', sa.String(200), nullable=False),
        sa.Column('target_field_type', sa.String(50), nullable=True),
        sa.Column('target_api_path', sa.String(500), nullable=True),
        sa.Column('is_required', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('max_length', sa.Integer(), nullable=True),
        
        # Mapping configuration
        sa.Column('mapping_type', sa.String(50), nullable=False, server_default='direct'),
        sa.Column('transform_rule', postgresql.JSONB(), nullable=True),
        sa.Column('default_value', sa.Text(), nullable=True),
        sa.Column('lookup_config', postgresql.JSONB(), nullable=True),
        sa.Column('conditional_logic', postgresql.JSONB(), nullable=True),
        
        # AI suggestion info (hidden from regular users)
        sa.Column('ai_confidence', sa.Numeric(5, 2), nullable=True),
        sa.Column('ai_reasoning', sa.Text(), nullable=True),
        sa.Column('ai_alternatives', postgresql.JSONB(), nullable=True),
        
        # User modification tracking
        sa.Column('user_modified', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('modified_by', sa.String(100), nullable=True),
        sa.Column('modified_at', sa.DateTime(), nullable=True),
        sa.Column('modification_reason', sa.Text(), nullable=True),
        
        # Validation
        sa.Column('validation_status', sa.String(50), nullable=True),
        sa.Column('validation_message', sa.Text(), nullable=True),
        
        # Audit columns
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['mapping_config_id'], ['source_to_load_mappings.id'], 
                               name='fk_field_mapping_config', ondelete='CASCADE')
    )
    
    op.create_index('idx_field_mapping_config', 'field_mapping_details', ['mapping_config_id'])
    op.create_index('idx_field_mapping_target', 'field_mapping_details', ['target_field_name'])
    op.create_index('idx_field_mapping_type', 'field_mapping_details', ['mapping_type'])
    
    # =========================================================================
    # 6. AI PROVIDER CONFIGS (SUPER USER ONLY)
    # Configuration for AI providers - completely hidden from regular users
    # =========================================================================
    op.create_table(
        'ai_provider_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('provider_code', sa.String(50), nullable=False),
        sa.Column('provider_name', sa.String(200), nullable=False),
        sa.Column('provider_type', sa.String(50), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        
        # Connection settings
        sa.Column('api_endpoint', sa.String(500), nullable=False),
        sa.Column('api_key_encrypted', sa.Text(), nullable=True),
        sa.Column('api_key_env_var', sa.String(100), nullable=True),
        sa.Column('auth_type', sa.String(50), nullable=False, server_default='api_key'),
        sa.Column('auth_header_name', sa.String(100), nullable=True, server_default='Authorization'),
        sa.Column('auth_header_prefix', sa.String(50), nullable=True, server_default='Bearer'),
        
        # Model settings
        sa.Column('model_name', sa.String(100), nullable=False),
        sa.Column('model_version', sa.String(50), nullable=True),
        sa.Column('max_tokens', sa.Integer(), nullable=False, server_default='4096'),
        sa.Column('temperature', sa.Numeric(3, 2), nullable=False, server_default='0.1'),
        sa.Column('top_p', sa.Numeric(3, 2), nullable=True),
        
        # Rate limiting
        sa.Column('rate_limit_rpm', sa.Integer(), nullable=True),
        sa.Column('rate_limit_tpm', sa.Integer(), nullable=True),
        sa.Column('timeout_seconds', sa.Integer(), nullable=False, server_default='60'),
        sa.Column('max_retries', sa.Integer(), nullable=False, server_default='3'),
        
        # Cost tracking
        sa.Column('cost_per_1k_input_tokens', sa.Numeric(10, 6), nullable=True),
        sa.Column('cost_per_1k_output_tokens', sa.Numeric(10, 6), nullable=True),
        
        # Status
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('is_default', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('last_tested_at', sa.DateTime(), nullable=True),
        sa.Column('last_test_status', sa.String(50), nullable=True),
        sa.Column('last_test_error', sa.Text(), nullable=True),
        
        # Audit columns
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('provider_code', name='uq_ai_provider_code')
    )
    
    op.create_index('idx_ai_provider_active', 'ai_provider_configs', ['is_active'])
    op.create_index('idx_ai_provider_default', 'ai_provider_configs', ['is_default'])
    
    # =========================================================================
    # 7. AI USE CASE CONFIGS (SUPER USER ONLY)
    # Maps AI use cases to providers with prompts
    # =========================================================================
    op.create_table(
        'ai_use_case_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('use_case_code', sa.String(50), nullable=False),
        sa.Column('use_case_name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(50), nullable=True),
        
        # Provider assignment
        sa.Column('provider_id', postgresql.UUID(as_uuid=True), nullable=False),
        
        # Prompt configuration
        sa.Column('system_prompt', sa.Text(), nullable=True),
        sa.Column('prompt_template', sa.Text(), nullable=False),
        sa.Column('response_format', sa.String(50), nullable=False, server_default='json'),
        sa.Column('response_schema', postgresql.JSONB(), nullable=True),
        
        # Model overrides (optional)
        sa.Column('model_override', sa.String(100), nullable=True),
        sa.Column('temperature_override', sa.Numeric(3, 2), nullable=True),
        sa.Column('max_tokens_override', sa.Integer(), nullable=True),
        
        # Feature flags
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('requires_approval', sa.Boolean(), nullable=False, server_default='false'),
        
        # Usage limits
        sa.Column('daily_limit', sa.Integer(), nullable=True),
        sa.Column('monthly_limit', sa.Integer(), nullable=True),
        
        # Audit columns
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['provider_id'], ['ai_provider_configs.id'], name='fk_ai_use_case_provider'),
        sa.UniqueConstraint('use_case_code', name='uq_ai_use_case_code')
    )
    
    op.create_index('idx_ai_use_case_enabled', 'ai_use_case_configs', ['is_enabled'])
    op.create_index('idx_ai_use_case_category', 'ai_use_case_configs', ['category'])
    
    # =========================================================================
    # 8. AI USAGE LOGS (SUPER USER ONLY)
    # Tracks AI usage for monitoring and cost tracking
    # =========================================================================
    op.create_table(
        'ai_usage_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('provider_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('use_case_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('use_case_code', sa.String(50), nullable=True),
        
        # Request context
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_name', sa.String(100), nullable=True),
        sa.Column('request_source', sa.String(100), nullable=True),
        
        # Request details
        sa.Column('model_used', sa.String(100), nullable=True),
        sa.Column('input_tokens', sa.Integer(), nullable=True),
        sa.Column('output_tokens', sa.Integer(), nullable=True),
        sa.Column('total_tokens', sa.Integer(), nullable=True),
        
        # Timing
        sa.Column('request_timestamp', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('response_timestamp', sa.DateTime(), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        
        # Cost
        sa.Column('estimated_cost', sa.Numeric(10, 6), nullable=True),
        
        # Status
        sa.Column('status', sa.String(50), nullable=False, server_default='pending'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_code', sa.String(50), nullable=True),
        
        # Request/Response (for debugging - may be truncated)
        sa.Column('request_hash', sa.String(64), nullable=True),
        sa.Column('response_hash', sa.String(64), nullable=True),
        
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['provider_id'], ['ai_provider_configs.id'], name='fk_ai_usage_provider'),
        sa.ForeignKeyConstraint(['use_case_id'], ['ai_use_case_configs.id'], name='fk_ai_usage_use_case'),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name='fk_ai_usage_project')
    )
    
    op.create_index('idx_ai_usage_provider', 'ai_usage_logs', ['provider_id'])
    op.create_index('idx_ai_usage_use_case', 'ai_usage_logs', ['use_case_code'])
    op.create_index('idx_ai_usage_timestamp', 'ai_usage_logs', ['request_timestamp'])
    op.create_index('idx_ai_usage_project', 'ai_usage_logs', ['project_id'])
    op.create_index('idx_ai_usage_status', 'ai_usage_logs', ['status'])


def downgrade() -> None:
    # Drop tables in reverse order due to foreign key dependencies
    op.drop_table('ai_usage_logs')
    op.drop_table('ai_use_case_configs')
    op.drop_table('ai_provider_configs')
    op.drop_table('field_mapping_details')
    op.drop_table('source_to_load_mappings')
    op.drop_table('reference_table_definitions')
    op.drop_table('load_table_definitions')
    op.drop_table('source_table_definitions')
