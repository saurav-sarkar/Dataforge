"""DataForge AI - Oracle Fusion Integration

Revision ID: 20260102_0004_oracle_integration_v1
Revises: 20260102_0003_rules_governance_v1
Create Date: 2026-01-02 00:00:00

Oracle endpoints, schemas, validations, load jobs
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260102_0004_oracle_integration_v1'
down_revision = '20260102_0003_rules_governance_v1'
branch_labels = None
depends_on = None


def upgrade():
    """Create oracle fusion integration"""
    
    print("=" * 80)
    print("🚀 DataForge AI - Oracle Fusion Integration")
    print("=" * 80)
    
    
    # ========================================================================
    # Create tables and indexes
    # ========================================================================
    
    op.execute("""
CREATE TABLE oracle_api_configs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    config_name character varying(200) NOT NULL,
    oracle_cloud_version character varying(50) NOT NULL,
    rest_api_version character varying(50) NOT NULL,
    instance_url character varying(500) NOT NULL,
    environment character varying(50) NOT NULL,
    pod_name character varying(100),
    auth_type character varying(50) NOT NULL,
    auth_url character varying(500),
    client_id character varying(200),
    client_secret_encrypted character varying(500),
    username character varying(200),
    password_encrypted character varying(500),
    scope character varying(200),
    token_expiry_seconds int4 DEFAULT 3600,
    entity_type character varying(100) NOT NULL,
    sub_entity_type character varying(100),
    api_base_path character varying(500),
    api_version_path character varying(100),
    api_entity_path character varying(200),
    http_method character varying(10) NOT NULL DEFAULT 'POST'::character varying,
    content_type character varying(100) DEFAULT 'application/json'::character varying,
    accept_header character varying(100) DEFAULT 'application/json'::character varying,
    supports_batch bool DEFAULT false,
    max_batch_size int4 DEFAULT 100,
    supports_pagination bool DEFAULT true,
    page_size int4 DEFAULT 50,
    supports_merge bool DEFAULT false,
    supports_delete bool DEFAULT false,
    requires_finder bool DEFAULT false,
    finder_name character varying(100),
    max_retries int4 DEFAULT 3,
    retry_delay_seconds int4 DEFAULT 5,
    timeout_seconds int4 DEFAULT 120,
    api_documentation_url character varying(500),
    api_release_notes_url character varying(500),
    last_tested_at timestamp,
    last_test_status character varying(50),
    last_test_message text,
    is_active bool DEFAULT true,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL,
    updated_at timestamp NOT NULL DEFAULT now(),
    updated_by character varying(100) NOT NULL
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_oracle_config_entity_env_version ON public.oracle_api_configs USING btree (entity_type, environment, oracle_cloud_version, rest_api_version);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_configs_entity ON public.oracle_api_configs USING btree (entity_type);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_configs_environment ON public.oracle_api_configs USING btree (environment);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_configs_active ON public.oracle_api_configs USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_configs_cloud_version ON public.oracle_api_configs USING btree (oracle_cloud_version);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_configs_api_version ON public.oracle_api_configs USING btree (rest_api_version);
    """)
    
    op.execute("""
CREATE TABLE oracle_fusion_endpoints (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    endpoint_code character varying(100) NOT NULL,
    endpoint_name character varying(200) NOT NULL,
    description text,
    erp_system_id uuid,
    erp_module_id uuid,
    entity_type_id uuid,
    entity_sub_type_id uuid,
    protocol character varying(10) NOT NULL,
    rest_endpoint_url character varying(500),
    rest_method character varying(10),
    rest_parent_endpoint_id uuid,
    rest_parent_id_field character varying(100),
    soap_service_url character varying(500),
    soap_operation character varying(200),
    soap_namespace character varying(500),
    request_payload_template jsonb,
    request_headers jsonb,
    response_id_field character varying(100),
    response_mapping jsonb,
    clientdata_table_name character varying(200) NOT NULL,
    clientdata_schema_name character varying(100) NOT NULL DEFAULT 'public'::character varying,
    field_mapping_version character varying(10) NOT NULL DEFAULT 'v1'::character varying,
    field_mappings jsonb NOT NULL,
    reference_data_joins jsonb,
    batch_size int4 NOT NULL DEFAULT 100,
    max_parallel_threads int4 NOT NULL DEFAULT 5,
    retry_count int4 NOT NULL DEFAULT 3,
    retry_delay_seconds int4 NOT NULL DEFAULT 5,
    timeout_seconds int4 NOT NULL DEFAULT 300,
    depends_on_endpoint_id uuid,
    dependency_type character varying(50),
    dependency_field_mapping jsonb,
    load_sequence int4,
    pre_load_validation_rules jsonb,
    post_load_validation_rules jsonb,
    is_active bool NOT NULL DEFAULT true,
    is_test_mode bool NOT NULL DEFAULT false,
    created_by character varying(100),
    created_at timestamp NOT NULL DEFAULT now(),
    updated_at timestamp NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX oracle_fusion_endpoints_endpoint_code_key ON public.oracle_fusion_endpoints USING btree (endpoint_code);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_endpoints_code ON public.oracle_fusion_endpoints USING btree (endpoint_code);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_endpoints_entity ON public.oracle_fusion_endpoints USING btree (entity_type_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_endpoints_protocol ON public.oracle_fusion_endpoints USING btree (protocol);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_endpoints_active ON public.oracle_fusion_endpoints USING btree (is_active);
    """)
    
    op.execute("""
CREATE TABLE oracle_fusion_endpoint_templates (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    schema_id uuid NOT NULL,
    endpoint_code character varying(100) NOT NULL,
    suggested_field_mappings jsonb NOT NULL,
    suggested_response_mapping jsonb,
    required_source_fields jsonb,
    optional_source_fields jsonb,
    template_request_payload jsonb,
    validation_rules jsonb,
    implementation_notes text,
    common_issues text,
    is_recommended bool NOT NULL DEFAULT true,
    confidence_score numeric,
    generated_at timestamp NOT NULL DEFAULT now(),
    generated_by character varying(100) NOT NULL DEFAULT 'system'::character varying
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_templates_schema ON public.oracle_fusion_endpoint_templates USING btree (schema_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_templates_endpoint ON public.oracle_fusion_endpoint_templates USING btree (endpoint_code);
    """)
    
    op.execute("""
CREATE TABLE oracle_fusion_endpoint_tests (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    endpoint_id uuid,
    endpoint_code character varying(100) NOT NULL,
    test_type character varying(50) NOT NULL,
    test_environment character varying(50),
    test_payload jsonb NOT NULL,
    test_headers jsonb,
    executed_at timestamp,
    execution_duration_ms int4,
    test_status character varying(50) NOT NULL,
    http_status_code int4,
    response_body jsonb,
    response_headers jsonb,
    validations_passed jsonb,
    validations_failed jsonb,
    error_details text,
    oracle_ids_captured jsonb,
    rollback_required bool NOT NULL DEFAULT false,
    rollback_completed bool NOT NULL DEFAULT false,
    rollback_details jsonb,
    initiated_by character varying(100),
    created_at timestamp NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_tests_endpoint ON public.oracle_fusion_endpoint_tests USING btree (endpoint_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_tests_status ON public.oracle_fusion_endpoint_tests USING btree (test_status);
    """)
    
    op.execute("""
CREATE TABLE oracle_fusion_schemas (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    endpoint_code character varying(100) NOT NULL,
    endpoint_url character varying(500) NOT NULL,
    protocol character varying(10) NOT NULL,
    oracle_environment character varying(50),
    oracle_pod_url character varying(500),
    extraction_method character varying(50),
    raw_schema jsonb NOT NULL,
    fields jsonb NOT NULL,
    required_fields jsonb,
    optional_fields jsonb,
    nested_structures jsonb,
    sample_request_payload jsonb,
    sample_response_payload jsonb,
    extraction_timestamp timestamp NOT NULL DEFAULT now(),
    extraction_success bool NOT NULL DEFAULT true,
    extraction_error text,
    schema_version character varying(50),
    is_latest bool NOT NULL DEFAULT true,
    created_by character varying(100),
    created_at timestamp NOT NULL DEFAULT now(),
    updated_at timestamp NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_schemas_endpoint ON public.oracle_fusion_schemas USING btree (endpoint_code);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_schemas_protocol ON public.oracle_fusion_schemas USING btree (protocol);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_schemas_latest ON public.oracle_fusion_schemas USING btree (is_latest);
    """)
    
    op.execute("""
CREATE TABLE oracle_fusion_validation_issues (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    endpoint_id uuid,
    endpoint_code character varying(100) NOT NULL,
    validation_type character varying(50) NOT NULL,
    severity character varying(20) NOT NULL,
    issue_category character varying(50),
    issue_description text NOT NULL,
    field_name character varying(200),
    expected_value text,
    actual_value text,
    clientdata_table_name character varying(200),
    source_field_name character varying(200),
    suggested_fix text,
    auto_fixable bool NOT NULL DEFAULT false,
    test_payload jsonb,
    test_response jsonb,
    error_message text,
    issue_status character varying(50) NOT NULL DEFAULT 'open'::character varying,
    resolved_at timestamp,
    resolved_by character varying(100),
    resolution_notes text,
    detected_at timestamp NOT NULL DEFAULT now(),
    detected_by character varying(100),
    last_checked_at timestamp
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_validation_endpoint ON public.oracle_fusion_validation_issues USING btree (endpoint_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_validation_status ON public.oracle_fusion_validation_issues USING btree (issue_status);
    """)
    
    op.execute("""
CREATE TABLE oracle_fusion_reference_data (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    endpoint_code character varying(100) NOT NULL,
    entity_type character varying(100) NOT NULL,
    source_record_id character varying(200) NOT NULL,
    source_system_code character varying(100),
    oracle_party_id character varying(200),
    oracle_supplier_id character varying(200),
    oracle_customer_id character varying(200),
    oracle_site_id character varying(200),
    oracle_address_id character varying(200),
    oracle_contact_id character varying(200),
    oracle_bank_account_id character varying(200),
    oracle_party_name character varying(500),
    oracle_party_number character varying(200),
    oracle_account_number character varying(200),
    oracle_all_ids jsonb,
    project_id uuid,
    load_execution_id uuid,
    is_active bool NOT NULL DEFAULT true,
    created_at timestamp NOT NULL DEFAULT now(),
    updated_at timestamp NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_refdata_endpoint ON public.oracle_fusion_reference_data USING btree (endpoint_code);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_refdata_entity ON public.oracle_fusion_reference_data USING btree (entity_type);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_refdata_source ON public.oracle_fusion_reference_data USING btree (source_record_id);
    """)
    
    op.execute("""
CREATE TABLE oracle_load_jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    job_name character varying(200),
    project_id uuid,
    wave_id uuid,
    dataset_id uuid,
    oracle_api_config_id uuid NOT NULL,
    oracle_template_id uuid,
    job_type character varying(50),
    load_mode character varying(50),
    batch_number int4,
    payload_json jsonb,
    payload_size_kb int4,
    record_count int4,
    status character varying(50),
    submitted_at timestamp,
    submitted_by character varying(100),
    completed_at timestamp,
    oracle_job_id character varying(200),
    oracle_request_id character varying(200),
    oracle_response jsonb,
    records_submitted int4,
    records_loaded int4,
    records_failed int4,
    error_count int4,
    error_details jsonb,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_jobs_project ON public.oracle_load_jobs USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_jobs_wave ON public.oracle_load_jobs USING btree (wave_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_jobs_dataset ON public.oracle_load_jobs USING btree (dataset_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_jobs_config ON public.oracle_load_jobs USING btree (oracle_api_config_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_jobs_status ON public.oracle_load_jobs USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_jobs_submitted_at ON public.oracle_load_jobs USING btree (submitted_at);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_jobs_oracle_job_id ON public.oracle_load_jobs USING btree (oracle_job_id);
    """)
    
    op.execute("""
CREATE TABLE oracle_load_results (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    load_job_id uuid NOT NULL,
    source_row_number int4,
    source_record_id character varying(200),
    entity_type character varying(100),
    oracle_object_id character varying(200),
    oracle_object_number character varying(200),
    load_status character varying(50),
    error_message text,
    error_code character varying(50),
    reconciled bool DEFAULT false,
    reconciled_at timestamp,
    reconciled_by character varying(100),
    created_at timestamp NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_results_job ON public.oracle_load_results USING btree (load_job_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_results_status ON public.oracle_load_results USING btree (load_status);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_results_source_row ON public.oracle_load_results USING btree (source_row_number);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_results_oracle_id ON public.oracle_load_results USING btree (oracle_object_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_results_reconciled ON public.oracle_load_results USING btree (reconciled);
    """)
    
    op.execute("""
CREATE TABLE oracle_payload_templates (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    template_name character varying(200) NOT NULL,
    oracle_api_config_id uuid NOT NULL,
    oracle_cloud_version character varying(50) NOT NULL,
    rest_api_version character varying(50) NOT NULL,
    entity_type character varying(100) NOT NULL,
    sub_entity_type character varying(100),
    payload_template jsonb NOT NULL,
    sample_payload jsonb,
    field_mappings jsonb NOT NULL,
    required_fields _text NOT NULL,
    optional_fields _text,
    conditional_fields jsonb,
    default_values jsonb,
    field_max_lengths jsonb,
    field_data_types jsonb,
    value_set_validations jsonb,
    min_api_version character varying(50),
    max_api_version character varying(50),
    deprecated_fields _text,
    new_fields_in_version jsonb,
    description text,
    documentation_url character varying(500),
    is_active bool DEFAULT true,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL,
    updated_at timestamp NOT NULL DEFAULT now(),
    updated_by character varying(100) NOT NULL
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_template_entity_version_name ON public.oracle_payload_templates USING btree (entity_type, oracle_cloud_version, rest_api_version, template_name);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_templates_entity ON public.oracle_payload_templates USING btree (entity_type);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_templates_config ON public.oracle_payload_templates USING btree (oracle_api_config_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_templates_active ON public.oracle_payload_templates USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_templates_cloud_version ON public.oracle_payload_templates USING btree (oracle_cloud_version);
    """)
    
    op.execute("""
CREATE TABLE oracle_fusion_load_executions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    endpoint_id uuid NOT NULL,
    dataset_version_id uuid,
    load_file_id uuid,
    project_id uuid,
    batch_id uuid,
    execution_mode character varying(50) NOT NULL DEFAULT 'serial'::character varying,
    thread_count int4 NOT NULL DEFAULT 1,
    oracle_environment character varying(50),
    oracle_pod_url character varying(500),
    oracle_username character varying(200),
    status character varying(50) NOT NULL DEFAULT 'pending'::character varying,
    total_records int4,
    records_processed int4 NOT NULL DEFAULT 0,
    records_succeeded int4 NOT NULL DEFAULT 0,
    records_failed int4 NOT NULL DEFAULT 0,
    records_skipped int4 NOT NULL DEFAULT 0,
    started_at timestamp,
    completed_at timestamp,
    duration_seconds int4,
    oracle_job_ids jsonb,
    success_details jsonb,
    error_summary jsonb,
    celery_task_id character varying(255),
    celery_worker_name character varying(200),
    initiated_by character varying(100),
    created_at timestamp NOT NULL DEFAULT now(),
    updated_at timestamp NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_executions_endpoint ON public.oracle_fusion_load_executions USING btree (endpoint_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_executions_status ON public.oracle_fusion_load_executions USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_executions_project ON public.oracle_fusion_load_executions USING btree (project_id);
    """)
    
    op.execute("""
CREATE TABLE oracle_fusion_load_details (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id uuid NOT NULL,
    endpoint_id uuid NOT NULL,
    source_record_id character varying(200),
    source_row_number int4,
    request_payload jsonb,
    request_headers jsonb,
    response_status_code int4,
    response_body jsonb,
    response_headers jsonb,
    oracle_ids_captured jsonb,
    load_status character varying(50) NOT NULL,
    error_message text,
    error_code character varying(100),
    retry_count int4 NOT NULL DEFAULT 0,
    last_retry_at timestamp,
    processing_time_ms int4,
    created_at timestamp NOT NULL DEFAULT now(),
    updated_at timestamp NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_details_execution ON public.oracle_fusion_load_details USING btree (execution_id);
    """)
    
    op.execute("""
CREATE INDEX idx_oracle_fusion_details_status ON public.oracle_fusion_load_details USING btree (load_status);
    """)
    
    print("✅ Oracle Fusion Integration created successfully")
    print(f"   Tables: 12")
    print(f"   ENUMs: 0")


def downgrade():
    """Drop oracle fusion integration"""
    
    op.execute("DROP TABLE IF EXISTS oracle_fusion_load_details CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_fusion_load_executions CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_payload_templates CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_load_results CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_load_jobs CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_fusion_reference_data CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_fusion_validation_issues CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_fusion_schemas CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_fusion_endpoint_tests CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_fusion_endpoint_templates CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_fusion_endpoints CASCADE")
    op.execute("DROP TABLE IF EXISTS oracle_api_configs CASCADE")
