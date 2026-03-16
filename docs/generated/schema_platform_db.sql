-- Database: dataforge_platform
-- Extracted: 2026-01-18T09:46:35.408423
-- Total Tables: 61


-- Table: alembic_version
-- Rows: 1

CREATE TABLE alembic_version (
    version_num character varying(255) NOT NULL
);

CREATE UNIQUE INDEX alembic_version_pkc ON public.alembic_version USING btree (version_num);


-- Table: audit_logs
-- Rows: 1

CREATE TABLE audit_logs (
    event_type character varying(100) NOT NULL,
    entity_type character varying(100),
    entity_id uuid,
    user_id uuid,
    user_name character varying(255),
    action character varying(255) NOT NULL,
    description text,
    before_state jsonb,
    after_state jsonb,
    changes jsonb,
    ip_address character varying(45),
    user_agent character varying(500),
    session_id character varying(255),
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    meta_data jsonb
);

CREATE INDEX idx_audit_logs_user ON public.audit_logs USING btree (user_id);
CREATE INDEX idx_audit_logs_created ON public.audit_logs USING btree (created_at);
CREATE INDEX ix_audit_logs_event_type ON public.audit_logs USING btree (event_type);
CREATE INDEX ix_audit_logs_user_id ON public.audit_logs USING btree (user_id);
CREATE INDEX ix_audit_logs_created_at ON public.audit_logs USING btree (created_at);
CREATE INDEX idx_audit_logs_type ON public.audit_logs USING btree (event_type);
CREATE INDEX ix_audit_logs_entity_id ON public.audit_logs USING btree (entity_id);
CREATE INDEX idx_audit_logs_entity ON public.audit_logs USING btree (entity_type, entity_id);
CREATE INDEX ix_audit_logs_updated_at ON public.audit_logs USING btree (updated_at);


-- Table: batches
-- Rows: 1

CREATE TABLE batches (
    project_id uuid NOT NULL,
    wave_id uuid,
    operating_company_id uuid,
    batch_name character varying(255) NOT NULL,
    source_system character varying(100),
    extract_date date,
    received_date date NOT NULL,
    uploader_user_id uuid,
    notes text,
    status batchstatus NOT NULL,
    file_count int4 NOT NULL,
    total_record_count int4 NOT NULL,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE INDEX ix_batches_operating_company_id ON public.batches USING btree (operating_company_id);
CREATE INDEX ix_batches_wave_id ON public.batches USING btree (wave_id);
CREATE INDEX idx_batches_dates ON public.batches USING btree (extract_date, received_date);
CREATE INDEX idx_batches_status ON public.batches USING btree (status);
CREATE INDEX ix_batches_updated_by ON public.batches USING btree (updated_by);
CREATE INDEX idx_batches_opco ON public.batches USING btree (operating_company_id);
CREATE INDEX ix_batches_created_at ON public.batches USING btree (created_at);
CREATE INDEX ix_batches_created_by ON public.batches USING btree (created_by);
CREATE INDEX ix_batches_updated_at ON public.batches USING btree (updated_at);
CREATE INDEX ix_batches_project_id ON public.batches USING btree (project_id);


-- Table: cell_overrides
-- Rows: 0

CREATE TABLE cell_overrides (
    version_id uuid NOT NULL,
    row_id uuid NOT NULL,
    column_key character varying(100) NOT NULL,
    original_value text,
    override_value text,
    reason text,
    issue_id uuid,
    applied_by uuid NOT NULL,
    applied_at timestamptz NOT NULL,
    requires_approval bool NOT NULL,
    is_approved bool NOT NULL,
    approved_by uuid,
    approved_at timestamptz,
    is_active bool NOT NULL,
    superseded_by_override_id uuid,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_cell_overrides_issue_id ON public.cell_overrides USING btree (issue_id);
CREATE INDEX idx_cell_overrides_version ON public.cell_overrides USING btree (version_id);
CREATE INDEX ix_cell_overrides_version_id ON public.cell_overrides USING btree (version_id);
CREATE INDEX ix_cell_overrides_row_id ON public.cell_overrides USING btree (row_id);
CREATE INDEX idx_cell_overrides_row ON public.cell_overrides USING btree (row_id);
CREATE INDEX ix_cell_overrides_created_at ON public.cell_overrides USING btree (created_at);
CREATE INDEX ix_cell_overrides_updated_at ON public.cell_overrides USING btree (updated_at);
CREATE INDEX idx_cell_overrides_active ON public.cell_overrides USING btree (is_active);
CREATE INDEX ix_cell_overrides_superseded_by_override_id ON public.cell_overrides USING btree (superseded_by_override_id);


-- Table: column_profiles
-- Rows: 0

CREATE TABLE column_profiles (
    version_id uuid NOT NULL,
    column_id uuid NOT NULL,
    row_count int8 NOT NULL,
    null_count int8 NOT NULL,
    null_percentage float8 NOT NULL,
    distinct_count int8,
    distinct_percentage float8,
    min_length int4,
    max_length int4,
    avg_length float8,
    min_value float8,
    max_value float8,
    mean_value float8,
    median_value float8,
    std_dev float8,
    top_patterns jsonb,
    top_values jsonb,
    outlier_count int4 NOT NULL,
    outlier_percentage float8 NOT NULL,
    profile_data jsonb,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX uq_profile_per_column ON public.column_profiles USING btree (version_id, column_id);
CREATE INDEX ix_column_profiles_column_id ON public.column_profiles USING btree (column_id);
CREATE INDEX idx_column_profiles_version ON public.column_profiles USING btree (version_id);
CREATE INDEX ix_column_profiles_created_at ON public.column_profiles USING btree (created_at);
CREATE INDEX ix_column_profiles_version_id ON public.column_profiles USING btree (version_id);
CREATE INDEX ix_column_profiles_updated_at ON public.column_profiles USING btree (updated_at);


-- Table: column_tags
-- Rows: 0

CREATE TABLE column_tags (
    tag_code character varying(100) NOT NULL,
    tag_group character varying(50),
    display_name character varying(255) NOT NULL,
    description text,
    expected_data_type datatype,
    validation_pattern character varying(500),
    is_system_tag bool NOT NULL,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_column_tags_updated_at ON public.column_tags USING btree (updated_at);
CREATE UNIQUE INDEX ix_column_tags_tag_code ON public.column_tags USING btree (tag_code);
CREATE INDEX ix_column_tags_created_at ON public.column_tags USING btree (created_at);


-- Table: dataset_versions
-- Rows: 0

CREATE TABLE dataset_versions (
    dataset_id uuid NOT NULL,
    batch_id uuid,
    file_id uuid,
    parent_version_id uuid,
    transform_set_id uuid,
    version_number int4 NOT NULL,
    status versionstatus NOT NULL,
    locked_at timestamptz,
    locked_by uuid,
    record_count int8 NOT NULL,
    column_count int4 NOT NULL,
    profile_summary json,
    notes text,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid,
    load_method character varying(50),
    load_config json,
    load_file_path character varying(1000),
    load_job_id character varying(255),
    load_status character varying(50),
    load_started_at timestamptz,
    load_completed_at timestamptz,
    load_error_message text,
    load_records_processed int4,
    load_records_success int4,
    load_records_failed int4
);

CREATE UNIQUE INDEX uq_version_number_per_dataset ON public.dataset_versions USING btree (dataset_id, version_number);
CREATE INDEX idx_dataset_versions_status ON public.dataset_versions USING btree (status);
CREATE INDEX idx_dataset_versions_parent ON public.dataset_versions USING btree (parent_version_id);
CREATE INDEX ix_dataset_versions_dataset_id ON public.dataset_versions USING btree (dataset_id);
CREATE INDEX ix_dataset_versions_transform_set_id ON public.dataset_versions USING btree (transform_set_id);
CREATE INDEX ix_dataset_versions_updated_at ON public.dataset_versions USING btree (updated_at);
CREATE INDEX ix_dataset_versions_created_by ON public.dataset_versions USING btree (created_by);
CREATE INDEX ix_dataset_versions_parent_version_id ON public.dataset_versions USING btree (parent_version_id);
CREATE INDEX ix_dataset_versions_created_at ON public.dataset_versions USING btree (created_at);
CREATE INDEX ix_dataset_versions_batch_id ON public.dataset_versions USING btree (batch_id);
CREATE INDEX ix_dataset_versions_file_id ON public.dataset_versions USING btree (file_id);
CREATE INDEX ix_dataset_versions_updated_by ON public.dataset_versions USING btree (updated_by);


-- Table: datasets
-- Rows: 0

CREATE TABLE datasets (
    project_id uuid NOT NULL,
    operating_company_id uuid,
    erp_system_id uuid,
    erp_module_id uuid,
    entity_type_id uuid,
    parent_dataset_id uuid,
    dataset_code character varying(100) NOT NULL,
    dataset_name character varying(255) NOT NULL,
    domain character varying(100),
    entity_type character varying(100),
    description text,
    current_version_number int4 NOT NULL,
    ready_version_id uuid,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE UNIQUE INDEX uq_dataset_code_per_project ON public.datasets USING btree (project_id, dataset_code);
CREATE INDEX idx_datasets_domain ON public.datasets USING btree (domain);
CREATE INDEX idx_datasets_erp_module ON public.datasets USING btree (erp_module_id);
CREATE INDEX ix_datasets_erp_module_id ON public.datasets USING btree (erp_module_id);
CREATE INDEX ix_datasets_entity_type_id ON public.datasets USING btree (entity_type_id);
CREATE INDEX ix_datasets_updated_by ON public.datasets USING btree (updated_by);
CREATE INDEX idx_datasets_parent ON public.datasets USING btree (parent_dataset_id);
CREATE INDEX ix_datasets_operating_company_id ON public.datasets USING btree (operating_company_id);
CREATE INDEX ix_datasets_erp_system_id ON public.datasets USING btree (erp_system_id);
CREATE INDEX ix_datasets_created_by ON public.datasets USING btree (created_by);
CREATE INDEX ix_datasets_updated_at ON public.datasets USING btree (updated_at);
CREATE INDEX idx_datasets_opco ON public.datasets USING btree (operating_company_id);
CREATE INDEX idx_datasets_erp_system ON public.datasets USING btree (erp_system_id);
CREATE INDEX idx_datasets_entity_type ON public.datasets USING btree (entity_type_id);
CREATE INDEX ix_datasets_project_id ON public.datasets USING btree (project_id);
CREATE INDEX ix_datasets_ready_version_id ON public.datasets USING btree (ready_version_id);
CREATE INDEX ix_datasets_parent_dataset_id ON public.datasets USING btree (parent_dataset_id);
CREATE INDEX ix_datasets_created_at ON public.datasets USING btree (created_at);


-- Table: decision_comments
-- Rows: 0

CREATE TABLE decision_comments (
    id uuid NOT NULL,
    decision_id uuid NOT NULL,
    parent_comment_id uuid,
    comment_type commenttype NOT NULL,
    comment_text text NOT NULL,
    mentions jsonb,
    attachments jsonb,
    created_by character varying(100) NOT NULL,
    created_at timestamp NOT NULL,
    updated_at timestamp,
    is_deleted bool NOT NULL
);

CREATE INDEX idx_decision_comment_created ON public.decision_comments USING btree (decision_id, created_at);
CREATE INDEX ix_decision_comments_created_at ON public.decision_comments USING btree (created_at);
CREATE INDEX ix_decision_comments_created_by ON public.decision_comments USING btree (created_by);
CREATE INDEX ix_decision_comments_decision_id ON public.decision_comments USING btree (decision_id);
CREATE INDEX ix_decision_comments_parent_comment_id ON public.decision_comments USING btree (parent_comment_id);


-- Table: decision_history
-- Rows: 0

CREATE TABLE decision_history (
    id uuid NOT NULL,
    decision_id uuid NOT NULL,
    field_name character varying(100) NOT NULL,
    old_value text,
    new_value text,
    old_value_json jsonb,
    new_value_json jsonb,
    change_type character varying(50) NOT NULL,
    change_description text,
    changed_by character varying(100) NOT NULL,
    changed_at timestamp NOT NULL,
    ip_address character varying(45),
    user_agent character varying(500),
    meta_data jsonb
);

CREATE INDEX idx_decision_history_time ON public.decision_history USING btree (decision_id, changed_at);
CREATE INDEX ix_decision_history_changed_at ON public.decision_history USING btree (changed_at);
CREATE INDEX ix_decision_history_changed_by ON public.decision_history USING btree (changed_by);
CREATE INDEX ix_decision_history_decision_id ON public.decision_history USING btree (decision_id);


-- Table: decisions
-- Rows: 0

CREATE TABLE decisions (
    project_id uuid NOT NULL,
    issue_id uuid,
    title character varying(500) NOT NULL,
    description text NOT NULL,
    rationale text NOT NULL,
    status decisionstatus NOT NULL,
    proposed_by character varying(100) NOT NULL,
    proposed_at timestamp NOT NULL,
    approved_by character varying(100),
    approved_at timestamp,
    approval_notes text,
    requires_client_approval bool NOT NULL,
    client_approved_by character varying(100),
    client_approved_at timestamp,
    id uuid NOT NULL,
    created_at timestamp NOT NULL DEFAULT now(),
    updated_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL,
    updated_by character varying(100) NOT NULL,
    decision_number character varying(50) NOT NULL,
    wave_id uuid,
    dataset_id uuid,
    superseded_by_id uuid,
    supersedes_id uuid,
    impact decisionimpact NOT NULL,
    alternatives_considered jsonb,
    implementation_notes text,
    requires_business_approval bool NOT NULL,
    requires_technical_approval bool NOT NULL,
    technical_approved_by character varying(100),
    technical_approved_at timestamp,
    technical_approval_notes text,
    client_approval_notes text,
    implemented_by character varying(100),
    implemented_at timestamp,
    implementation_evidence jsonb,
    affected_entities jsonb,
    affected_records_estimate int4,
    attachments jsonb,
    tags jsonb,
    is_deleted bool NOT NULL,
    deleted_at timestamp,
    deleted_by character varying(100),
    decision_type decisiontype NOT NULL
);

CREATE INDEX ix_decisions_issue_id ON public.decisions USING btree (issue_id);
CREATE INDEX ix_decisions_project_id ON public.decisions USING btree (project_id);
CREATE INDEX ix_decisions_created_at ON public.decisions USING btree (created_at);
CREATE INDEX idx_decision_number ON public.decisions USING btree (decision_number);
CREATE INDEX idx_decision_project_status ON public.decisions USING btree (project_id, status);
CREATE INDEX idx_decision_proposed ON public.decisions USING btree (proposed_by, proposed_at);
CREATE INDEX idx_decision_type_impact ON public.decisions USING btree (decision_type, impact);
CREATE INDEX ix_decisions_dataset_id ON public.decisions USING btree (dataset_id);
CREATE UNIQUE INDEX ix_decisions_decision_number ON public.decisions USING btree (decision_number);
CREATE INDEX ix_decisions_decision_type ON public.decisions USING btree (decision_type);
CREATE INDEX ix_decisions_impact ON public.decisions USING btree (impact);
CREATE INDEX ix_decisions_proposed_by ON public.decisions USING btree (proposed_by);
CREATE INDEX ix_decisions_status ON public.decisions USING btree (status);
CREATE INDEX ix_decisions_wave_id ON public.decisions USING btree (wave_id);


-- Table: entity_relationships
-- Rows: 6

CREATE TABLE entity_relationships (
    parent_entity_type_id uuid NOT NULL,
    child_entity_type_id uuid NOT NULL,
    relationship_type character varying(50) NOT NULL,
    cardinality character varying(20),
    is_mandatory bool NOT NULL,
    load_order_priority int4 NOT NULL,
    parent_key_column character varying(100),
    child_foreign_key_column character varying(100),
    description text,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX uq_entity_relationship ON public.entity_relationships USING btree (parent_entity_type_id, child_entity_type_id);
CREATE INDEX idx_entity_relationships_type ON public.entity_relationships USING btree (relationship_type);
CREATE INDEX ix_entity_relationships_child_entity_type_id ON public.entity_relationships USING btree (child_entity_type_id);
CREATE INDEX ix_entity_relationships_created_at ON public.entity_relationships USING btree (created_at);
CREATE INDEX idx_entity_relationships_load_order ON public.entity_relationships USING btree (load_order_priority);
CREATE INDEX ix_entity_relationships_parent_entity_type_id ON public.entity_relationships USING btree (parent_entity_type_id);
CREATE INDEX ix_entity_relationships_updated_at ON public.entity_relationships USING btree (updated_at);


-- Table: entity_types
-- Rows: 11

CREATE TABLE entity_types (
    erp_module_id uuid,
    parent_entity_type_id uuid,
    entity_code character varying(100) NOT NULL,
    entity_name character varying(255) NOT NULL,
    category character varying(100),
    domain character varying(100),
    level int4 NOT NULL,
    is_standalone bool NOT NULL,
    description text,
    erp_object_name character varying(255),
    fbdi_template_name character varying(255),
    api_endpoint character varying(500),
    expected_row_count_range character varying(50),
    typical_columns json,
    required_columns json,
    is_active bool NOT NULL,
    is_system_defined bool NOT NULL,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid,
    default_load_method character varying(50),
    supported_load_methods json,
    load_method_configs json
);

CREATE INDEX idx_entity_types_system_defined ON public.entity_types USING btree (is_system_defined);
CREATE INDEX idx_entity_types_level ON public.entity_types USING btree (level);
CREATE INDEX ix_entity_types_parent_entity_type_id ON public.entity_types USING btree (parent_entity_type_id);
CREATE INDEX ix_entity_types_created_at ON public.entity_types USING btree (created_at);
CREATE INDEX idx_entity_types_category ON public.entity_types USING btree (category);
CREATE INDEX ix_entity_types_erp_module_id ON public.entity_types USING btree (erp_module_id);
CREATE UNIQUE INDEX ix_entity_types_entity_code ON public.entity_types USING btree (entity_code);
CREATE INDEX ix_entity_types_updated_by ON public.entity_types USING btree (updated_by);
CREATE INDEX idx_entity_types_domain ON public.entity_types USING btree (domain);
CREATE INDEX ix_entity_types_created_by ON public.entity_types USING btree (created_by);
CREATE INDEX ix_entity_types_updated_at ON public.entity_types USING btree (updated_at);


-- Table: erp_modules
-- Rows: 21

CREATE TABLE erp_modules (
    erp_system_id uuid NOT NULL,
    parent_module_id uuid,
    module_code character varying(50) NOT NULL,
    module_name character varying(255) NOT NULL,
    functional_area character varying(100),
    sub_area character varying(100),
    level int4 NOT NULL,
    description text,
    is_active bool NOT NULL,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX uq_module_code_per_system ON public.erp_modules USING btree (erp_system_id, module_code);
CREATE INDEX ix_erp_modules_updated_at ON public.erp_modules USING btree (updated_at);
CREATE INDEX idx_erp_modules_functional_area ON public.erp_modules USING btree (functional_area);
CREATE INDEX ix_erp_modules_erp_system_id ON public.erp_modules USING btree (erp_system_id);
CREATE INDEX ix_erp_modules_parent_module_id ON public.erp_modules USING btree (parent_module_id);
CREATE INDEX ix_erp_modules_created_at ON public.erp_modules USING btree (created_at);


-- Table: erp_systems
-- Rows: 4

CREATE TABLE erp_systems (
    system_code character varying(50) NOT NULL,
    system_name character varying(255) NOT NULL,
    vendor character varying(100) NOT NULL,
    version character varying(50),
    description text,
    supports_fbdi bool NOT NULL,
    supports_rest_api bool NOT NULL,
    supports_soap_api bool NOT NULL,
    is_active bool NOT NULL,
    is_supported bool NOT NULL,
    documentation_url character varying(500),
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_erp_systems_active ON public.erp_systems USING btree (is_active);
CREATE INDEX ix_erp_systems_created_at ON public.erp_systems USING btree (created_at);
CREATE INDEX ix_erp_systems_updated_at ON public.erp_systems USING btree (updated_at);
CREATE UNIQUE INDEX ix_erp_systems_system_code ON public.erp_systems USING btree (system_code);
CREATE INDEX idx_erp_systems_supported ON public.erp_systems USING btree (is_supported);


-- Table: file_catalog
-- Rows: 1

CREATE TABLE file_catalog (
    file_id uuid NOT NULL DEFAULT gen_random_uuid(),
    project_id uuid NOT NULL,
    project_code character varying(50) NOT NULL,
    project_name character varying(200),
    wave_id uuid,
    wave_name character varying(100),
    wave_sequence int4,
    operating_company_id uuid,
    operating_company_code character varying(50),
    operating_company_name character varying(200),
    batch_id uuid,
    batch_name character varying(100),
    dataset_id uuid,
    dataset_name character varying(200),
    entity_type_id uuid,
    entity_type_name character varying(100),
    original_filename character varying(255) NOT NULL,
    stored_filename character varying(500) NOT NULL,
    file_path text NOT NULL,
    minio_bucket character varying(100) NOT NULL,
    minio_object_key text NOT NULL,
    minio_object_url text,
    file_size_bytes int8 NOT NULL,
    file_size_mb numeric,
    mime_type character varying(100),
    file_extension character varying(10),
    file_encoding character varying(50),
    sha256_hash character varying(64) NOT NULL,
    md5_hash character varying(32),
    file_purpose character varying(100),
    file_category character varying(50),
    file_type character varying(50),
    file_source character varying(100),
    file_description text,
    file_tags jsonb,
    record_count int4,
    column_count int4,
    has_header bool,
    delimiter character varying(5),
    sheet_name character varying(100),
    data_profile jsonb,
    processing_status character varying(50) NOT NULL,
    processing_stage character varying(50),
    processing_started_at timestamptz,
    processing_completed_at timestamptz,
    processing_duration_seconds int4,
    processing_error text,
    processing_logs jsonb,
    is_validated bool NOT NULL,
    validation_status character varying(50),
    validation_score numeric,
    validation_timestamp timestamptz,
    validated_by uuid,
    validation_rules_applied jsonb,
    validation_results jsonb,
    validation_errors jsonb,
    validation_warnings jsonb,
    completeness_score numeric,
    accuracy_score numeric,
    consistency_score numeric,
    duplicate_count int4,
    null_count int4,
    error_record_count int4,
    uploaded_by uuid NOT NULL,
    uploaded_by_username character varying(100),
    uploaded_by_email character varying(255),
    upload_timestamp timestamptz NOT NULL DEFAULT now(),
    upload_ip_address character varying(45),
    upload_user_agent text,
    upload_session_id character varying(100),
    is_confidential bool,
    is_pii bool,
    is_encrypted bool,
    encryption_algorithm character varying(50),
    access_level character varying(50),
    retention_days int4,
    expiry_date timestamptz,
    parent_file_id uuid,
    version_number int4,
    is_latest_version bool,
    replaced_by_file_id uuid,
    source_file_ids _uuid,
    lineage_path text,
    business_owner uuid,
    business_owner_name character varying(200),
    technical_owner uuid,
    technical_owner_name character varying(200),
    data_steward uuid,
    data_steward_name character varying(200),
    target_erp_system_id uuid,
    target_erp_name character varying(100),
    target_module character varying(100),
    target_object character varying(100),
    load_method character varying(50),
    load_template character varying(200),
    download_count int4,
    last_downloaded_at timestamptz,
    last_downloaded_by uuid,
    view_count int4,
    last_viewed_at timestamptz,
    custom_attributes jsonb,
    metadata jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid NOT NULL,
    updated_at timestamptz,
    updated_by uuid,
    is_deleted bool NOT NULL,
    deleted_at timestamptz,
    deleted_by uuid,
    deletion_reason text,
    cleaning_execution_id uuid,
    quality_score numeric,
    cleaning_status character varying(50),
    cleaning_started_at timestamptz,
    cleaning_completed_at timestamptz,
    cleaning_duration_seconds numeric,
    cleaning_records_processed int4,
    cleaning_records_modified int4,
    cleaning_error_message text
);

CREATE UNIQUE INDEX file_catalog_minio_object_key_key ON public.file_catalog USING btree (minio_object_key);
CREATE UNIQUE INDEX file_catalog_sha256_hash_key ON public.file_catalog USING btree (sha256_hash);
CREATE INDEX idx_file_catalog_project_id ON public.file_catalog USING btree (project_id);
CREATE INDEX idx_file_catalog_wave_id ON public.file_catalog USING btree (wave_id);
CREATE INDEX idx_file_catalog_batch_id ON public.file_catalog USING btree (batch_id);
CREATE INDEX idx_file_catalog_dataset_id ON public.file_catalog USING btree (dataset_id);
CREATE INDEX idx_file_catalog_entity_type_id ON public.file_catalog USING btree (entity_type_id);
CREATE INDEX idx_file_catalog_processing_status ON public.file_catalog USING btree (processing_status);
CREATE INDEX idx_file_catalog_validation_status ON public.file_catalog USING btree (validation_status);
CREATE INDEX idx_file_catalog_is_validated ON public.file_catalog USING btree (is_validated);
CREATE INDEX idx_file_catalog_uploaded_by ON public.file_catalog USING btree (uploaded_by);
CREATE INDEX idx_file_catalog_upload_timestamp ON public.file_catalog USING btree (upload_timestamp);
CREATE INDEX idx_file_catalog_created_at ON public.file_catalog USING btree (created_at);
CREATE INDEX idx_file_catalog_original_filename ON public.file_catalog USING btree (original_filename);
CREATE INDEX idx_file_catalog_mime_type ON public.file_catalog USING btree (mime_type);
CREATE INDEX idx_file_catalog_file_type ON public.file_catalog USING btree (file_type);
CREATE INDEX idx_file_catalog_is_deleted ON public.file_catalog USING btree (is_deleted);
CREATE INDEX idx_file_catalog_is_latest_version ON public.file_catalog USING btree (is_latest_version);
CREATE INDEX idx_file_catalog_version_number ON public.file_catalog USING btree (version_number);
CREATE INDEX idx_file_catalog_project_status ON public.file_catalog USING btree (project_id, processing_status);
CREATE INDEX idx_file_catalog_project_upload ON public.file_catalog USING btree (project_id, upload_timestamp);
CREATE INDEX idx_file_catalog_wave_status ON public.file_catalog USING btree (wave_id, processing_status);
CREATE INDEX idx_file_catalog_active ON public.file_catalog USING btree (is_deleted, is_latest_version);
CREATE INDEX idx_file_catalog_custom_attributes ON public.file_catalog USING gin (custom_attributes);
CREATE INDEX idx_file_catalog_metadata ON public.file_catalog USING gin (metadata);
CREATE INDEX idx_file_catalog_tags ON public.file_catalog USING gin (file_tags);
CREATE INDEX idx_file_catalog_description_fts ON public.file_catalog USING gin (to_tsvector('english'::regconfig, COALESCE(file_description, ''::text)));
CREATE INDEX ix_file_catalog_cleaning_status ON public.file_catalog USING btree (cleaning_status);
CREATE INDEX ix_file_catalog_quality_score ON public.file_catalog USING btree (quality_score);
CREATE INDEX ix_file_catalog_cleaning_started_at ON public.file_catalog USING btree (cleaning_started_at);
CREATE INDEX ix_file_catalog_cleaning_completed_at ON public.file_catalog USING btree (cleaning_completed_at);


-- Table: files
-- Rows: 0

CREATE TABLE files (
    batch_id uuid NOT NULL,
    original_filename character varying(500) NOT NULL,
    file_type filetype NOT NULL,
    mime_type character varying(100) NOT NULL,
    file_size_bytes int8 NOT NULL,
    sha256_hash character varying(64) NOT NULL,
    row_count int8 NOT NULL,
    sheet_name character varying(255),
    detected_delimiter character varying(10),
    encoding character varying(50) NOT NULL,
    header_signature_hash character varying(64),
    object_store_url character varying(1000) NOT NULL,
    object_store_bucket character varying(255) NOT NULL,
    object_store_key character varying(500) NOT NULL,
    status filestatus NOT NULL,
    processing_started_at timestamptz,
    processing_completed_at timestamptz,
    processing_duration_ms int4,
    processing_error text,
    sample_profile json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    oracle_fusion_endpoint_id uuid,
    oracle_api_config_id uuid,
    dataset_id uuid,
    target_entity_type_id uuid,
    intended_load_method character varying(50),
    load_method_override_reason text,
    target_environment character varying(50),
    expected_record_count int4,
    data_quality_threshold float8,
    upload_purpose text,
    business_priority character varying(20),
    required_by_date date,
    depends_on_file_id uuid,
    dependency_type character varying(50)
);

CREATE UNIQUE INDEX ix_files_sha256_hash ON public.files USING btree (sha256_hash);
CREATE INDEX ix_files_created_at ON public.files USING btree (created_at);
CREATE INDEX idx_files_status ON public.files USING btree (status);
CREATE INDEX ix_files_batch_id ON public.files USING btree (batch_id);
CREATE INDEX ix_files_header_signature_hash ON public.files USING btree (header_signature_hash);
CREATE INDEX idx_files_hash ON public.files USING btree (sha256_hash);
CREATE INDEX ix_files_updated_at ON public.files USING btree (updated_at);
CREATE INDEX idx_files_oracle_endpoint ON public.files USING btree (oracle_fusion_endpoint_id);
CREATE INDEX idx_files_oracle_config ON public.files USING btree (oracle_api_config_id);
CREATE INDEX idx_files_dataset ON public.files USING btree (dataset_id);
CREATE INDEX idx_files_target_entity ON public.files USING btree (target_entity_type_id);
CREATE INDEX idx_files_environment ON public.files USING btree (target_environment);
CREATE INDEX idx_files_priority ON public.files USING btree (business_priority);
CREATE INDEX idx_files_required_by ON public.files USING btree (required_by_date);
CREATE INDEX idx_files_depends_on ON public.files USING btree (depends_on_file_id);


-- Table: issue_comments
-- Rows: 0

CREATE TABLE issue_comments (
    id uuid NOT NULL,
    issue_id uuid NOT NULL,
    parent_comment_id uuid,
    comment_type commenttype NOT NULL,
    comment_text text NOT NULL,
    mentions jsonb,
    old_status character varying(50),
    new_status character varying(50),
    attachments jsonb,
    created_by character varying(100) NOT NULL,
    created_at timestamp NOT NULL,
    updated_at timestamp,
    is_deleted bool NOT NULL
);

CREATE INDEX idx_comment_issue_created ON public.issue_comments USING btree (issue_id, created_at);
CREATE INDEX idx_comment_type ON public.issue_comments USING btree (comment_type);
CREATE INDEX ix_issue_comments_created_at ON public.issue_comments USING btree (created_at);
CREATE INDEX ix_issue_comments_created_by ON public.issue_comments USING btree (created_by);
CREATE INDEX ix_issue_comments_issue_id ON public.issue_comments USING btree (issue_id);
CREATE INDEX ix_issue_comments_parent_comment_id ON public.issue_comments USING btree (parent_comment_id);


-- Table: issue_history
-- Rows: 0

CREATE TABLE issue_history (
    id uuid NOT NULL,
    issue_id uuid NOT NULL,
    field_name character varying(100) NOT NULL,
    old_value text,
    new_value text,
    old_value_json jsonb,
    new_value_json jsonb,
    change_type character varying(50) NOT NULL,
    change_description text,
    changed_by character varying(100) NOT NULL,
    changed_at timestamp NOT NULL,
    ip_address character varying(45),
    user_agent character varying(500),
    meta_data jsonb
);

CREATE INDEX idx_history_field ON public.issue_history USING btree (field_name);
CREATE INDEX idx_history_issue_time ON public.issue_history USING btree (issue_id, changed_at);
CREATE INDEX idx_history_user ON public.issue_history USING btree (changed_by);
CREATE INDEX ix_issue_history_changed_at ON public.issue_history USING btree (changed_at);
CREATE INDEX ix_issue_history_changed_by ON public.issue_history USING btree (changed_by);
CREATE INDEX ix_issue_history_issue_id ON public.issue_history USING btree (issue_id);


-- Table: issues
-- Rows: 0

CREATE TABLE issues (
    project_id uuid NOT NULL,
    dataset_id uuid,
    title character varying(500) NOT NULL,
    description text NOT NULL,
    severity issueseverity NOT NULL,
    category character varying(100),
    tags jsonb,
    status issuestatus NOT NULL,
    assigned_to character varying(100),
    assigned_at timestamp,
    resolved_by character varying(100),
    resolved_at timestamp,
    resolution_notes text,
    evidence jsonb,
    id uuid NOT NULL,
    created_at timestamp NOT NULL DEFAULT now(),
    updated_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL,
    updated_by character varying(100) NOT NULL,
    issue_number character varying(50) NOT NULL,
    wave_id uuid,
    rule_id uuid,
    batch_id uuid,
    parent_issue_id uuid,
    priority int4 NOT NULL,
    source issuesource NOT NULL,
    is_auto_generated bool NOT NULL,
    raised_by character varying(100) NOT NULL,
    raised_at timestamp NOT NULL,
    affected_records int4,
    affected_fields jsonb,
    affected_data jsonb,
    validation_context jsonb,
    attachments jsonb,
    watchers jsonb,
    due_date timestamp,
    estimated_hours int4,
    actual_hours int4,
    is_deleted bool NOT NULL,
    deleted_at timestamp,
    deleted_by character varying(100),
    issue_type issuetype NOT NULL
);

CREATE INDEX ix_issues_dataset_id ON public.issues USING btree (dataset_id);
CREATE INDEX ix_issues_project_id ON public.issues USING btree (project_id);
CREATE INDEX ix_issues_assigned_to ON public.issues USING btree (assigned_to);
CREATE INDEX ix_issues_created_at ON public.issues USING btree (created_at);
CREATE INDEX idx_issue_assigned ON public.issues USING btree (assigned_to, status);
CREATE INDEX idx_issue_auto_generated ON public.issues USING btree (is_auto_generated);
CREATE INDEX idx_issue_created ON public.issues USING btree (created_at);
CREATE INDEX idx_issue_dataset_type ON public.issues USING btree (dataset_id, issue_type);
CREATE INDEX idx_issue_number ON public.issues USING btree (issue_number);
CREATE INDEX idx_issue_project_status ON public.issues USING btree (project_id, status);
CREATE INDEX idx_issue_severity_status ON public.issues USING btree (severity, status);
CREATE INDEX ix_issues_batch_id ON public.issues USING btree (batch_id);
CREATE INDEX ix_issues_is_auto_generated ON public.issues USING btree (is_auto_generated);
CREATE UNIQUE INDEX ix_issues_issue_number ON public.issues USING btree (issue_number);
CREATE INDEX ix_issues_issue_type ON public.issues USING btree (issue_type);
CREATE INDEX ix_issues_parent_issue_id ON public.issues USING btree (parent_issue_id);
CREATE INDEX ix_issues_raised_by ON public.issues USING btree (raised_by);
CREATE INDEX ix_issues_rule_id ON public.issues USING btree (rule_id);
CREATE INDEX ix_issues_severity ON public.issues USING btree (severity);
CREATE INDEX ix_issues_source ON public.issues USING btree (source);
CREATE INDEX ix_issues_status ON public.issues USING btree (status);
CREATE INDEX ix_issues_wave_id ON public.issues USING btree (wave_id);


-- Table: notifications
-- Rows: 0

CREATE TABLE notifications (
    id uuid NOT NULL,
    notification_type character varying(50) NOT NULL,
    event_type character varying(50) NOT NULL,
    project_id uuid,
    wave_id uuid,
    load_job_id uuid,
    reconciliation_id uuid,
    sign_off_id uuid,
    recipients jsonb NOT NULL,
    subject character varying(500),
    message text NOT NULL,
    status character varying(20) NOT NULL DEFAULT 'PENDING'::character varying,
    sent_at timestamp,
    error_message text,
    request_payload jsonb,
    response_payload jsonb,
    retry_count int4 NOT NULL DEFAULT 0,
    max_retries int4 NOT NULL DEFAULT 3,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL DEFAULT 'system'::character varying
);

CREATE INDEX idx_notifications_notification_type ON public.notifications USING btree (notification_type);
CREATE INDEX idx_notifications_event_type ON public.notifications USING btree (event_type);
CREATE INDEX idx_notifications_status ON public.notifications USING btree (status);
CREATE INDEX idx_notifications_created_at ON public.notifications USING btree (created_at);
CREATE INDEX idx_notifications_project_id ON public.notifications USING btree (project_id);


-- Table: operating_companies
-- Rows: 0

CREATE TABLE operating_companies (
    project_id uuid NOT NULL,
    parent_opco_id uuid,
    opco_code character varying(50) NOT NULL,
    opco_name character varying(255) NOT NULL,
    short_name character varying(100),
    legal_entity_name character varying(255),
    country character varying(100),
    region character varying(100),
    currency character varying(10),
    level int4 NOT NULL,
    path character varying(500),
    is_active bool NOT NULL,
    business_unit character varying(100),
    ledger_name character varying(100),
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE UNIQUE INDEX uq_opco_code_per_project ON public.operating_companies USING btree (project_id, opco_code);
CREATE INDEX ix_operating_companies_parent_opco_id ON public.operating_companies USING btree (parent_opco_id);
CREATE INDEX ix_operating_companies_updated_at ON public.operating_companies USING btree (updated_at);
CREATE INDEX ix_operating_companies_project_id ON public.operating_companies USING btree (project_id);
CREATE INDEX ix_operating_companies_created_at ON public.operating_companies USING btree (created_at);
CREATE INDEX idx_operating_companies_level ON public.operating_companies USING btree (level);
CREATE INDEX ix_operating_companies_created_by ON public.operating_companies USING btree (created_by);
CREATE INDEX ix_operating_companies_updated_by ON public.operating_companies USING btree (updated_by);
CREATE INDEX idx_operating_companies_active ON public.operating_companies USING btree (is_active);


-- Table: oracle_api_configs
-- Rows: 0

CREATE TABLE oracle_api_configs (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE UNIQUE INDEX uq_oracle_config_entity_env_version ON public.oracle_api_configs USING btree (entity_type, environment, oracle_cloud_version, rest_api_version);
CREATE INDEX idx_oracle_configs_entity ON public.oracle_api_configs USING btree (entity_type);
CREATE INDEX idx_oracle_configs_environment ON public.oracle_api_configs USING btree (environment);
CREATE INDEX idx_oracle_configs_active ON public.oracle_api_configs USING btree (is_active);
CREATE INDEX idx_oracle_configs_cloud_version ON public.oracle_api_configs USING btree (oracle_cloud_version);
CREATE INDEX idx_oracle_configs_api_version ON public.oracle_api_configs USING btree (rest_api_version);


-- Table: oracle_fusion_endpoint_templates
-- Rows: 0

CREATE TABLE oracle_fusion_endpoint_templates (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_fusion_templates_schema ON public.oracle_fusion_endpoint_templates USING btree (schema_id);
CREATE INDEX idx_oracle_fusion_templates_endpoint ON public.oracle_fusion_endpoint_templates USING btree (endpoint_code);


-- Table: oracle_fusion_endpoint_tests
-- Rows: 0

CREATE TABLE oracle_fusion_endpoint_tests (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_fusion_tests_endpoint ON public.oracle_fusion_endpoint_tests USING btree (endpoint_id);
CREATE INDEX idx_oracle_fusion_tests_status ON public.oracle_fusion_endpoint_tests USING btree (test_status);


-- Table: oracle_fusion_endpoints
-- Rows: 0

CREATE TABLE oracle_fusion_endpoints (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE UNIQUE INDEX oracle_fusion_endpoints_endpoint_code_key ON public.oracle_fusion_endpoints USING btree (endpoint_code);
CREATE INDEX idx_oracle_fusion_endpoints_code ON public.oracle_fusion_endpoints USING btree (endpoint_code);
CREATE INDEX idx_oracle_fusion_endpoints_entity ON public.oracle_fusion_endpoints USING btree (entity_type_id);
CREATE INDEX idx_oracle_fusion_endpoints_protocol ON public.oracle_fusion_endpoints USING btree (protocol);
CREATE INDEX idx_oracle_fusion_endpoints_active ON public.oracle_fusion_endpoints USING btree (is_active);


-- Table: oracle_fusion_load_details
-- Rows: 0

CREATE TABLE oracle_fusion_load_details (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_fusion_details_execution ON public.oracle_fusion_load_details USING btree (execution_id);
CREATE INDEX idx_oracle_fusion_details_status ON public.oracle_fusion_load_details USING btree (load_status);


-- Table: oracle_fusion_load_executions
-- Rows: 0

CREATE TABLE oracle_fusion_load_executions (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_fusion_executions_endpoint ON public.oracle_fusion_load_executions USING btree (endpoint_id);
CREATE INDEX idx_oracle_fusion_executions_status ON public.oracle_fusion_load_executions USING btree (status);
CREATE INDEX idx_oracle_fusion_executions_project ON public.oracle_fusion_load_executions USING btree (project_id);


-- Table: oracle_fusion_reference_data
-- Rows: 0

CREATE TABLE oracle_fusion_reference_data (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_fusion_refdata_endpoint ON public.oracle_fusion_reference_data USING btree (endpoint_code);
CREATE INDEX idx_oracle_fusion_refdata_entity ON public.oracle_fusion_reference_data USING btree (entity_type);
CREATE INDEX idx_oracle_fusion_refdata_source ON public.oracle_fusion_reference_data USING btree (source_record_id);


-- Table: oracle_fusion_schemas
-- Rows: 0

CREATE TABLE oracle_fusion_schemas (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_fusion_schemas_endpoint ON public.oracle_fusion_schemas USING btree (endpoint_code);
CREATE INDEX idx_oracle_fusion_schemas_protocol ON public.oracle_fusion_schemas USING btree (protocol);
CREATE INDEX idx_oracle_fusion_schemas_latest ON public.oracle_fusion_schemas USING btree (is_latest);


-- Table: oracle_fusion_validation_issues
-- Rows: 0

CREATE TABLE oracle_fusion_validation_issues (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_fusion_validation_endpoint ON public.oracle_fusion_validation_issues USING btree (endpoint_id);
CREATE INDEX idx_oracle_fusion_validation_status ON public.oracle_fusion_validation_issues USING btree (issue_status);


-- Table: oracle_load_jobs
-- Rows: 0

CREATE TABLE oracle_load_jobs (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_jobs_project ON public.oracle_load_jobs USING btree (project_id);
CREATE INDEX idx_oracle_jobs_wave ON public.oracle_load_jobs USING btree (wave_id);
CREATE INDEX idx_oracle_jobs_dataset ON public.oracle_load_jobs USING btree (dataset_id);
CREATE INDEX idx_oracle_jobs_config ON public.oracle_load_jobs USING btree (oracle_api_config_id);
CREATE INDEX idx_oracle_jobs_status ON public.oracle_load_jobs USING btree (status);
CREATE INDEX idx_oracle_jobs_submitted_at ON public.oracle_load_jobs USING btree (submitted_at);
CREATE INDEX idx_oracle_jobs_oracle_job_id ON public.oracle_load_jobs USING btree (oracle_job_id);


-- Table: oracle_load_results
-- Rows: 0

CREATE TABLE oracle_load_results (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE INDEX idx_oracle_results_job ON public.oracle_load_results USING btree (load_job_id);
CREATE INDEX idx_oracle_results_status ON public.oracle_load_results USING btree (load_status);
CREATE INDEX idx_oracle_results_source_row ON public.oracle_load_results USING btree (source_row_number);
CREATE INDEX idx_oracle_results_oracle_id ON public.oracle_load_results USING btree (oracle_object_id);
CREATE INDEX idx_oracle_results_reconciled ON public.oracle_load_results USING btree (reconciled);


-- Table: oracle_payload_templates
-- Rows: 0

CREATE TABLE oracle_payload_templates (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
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

CREATE UNIQUE INDEX uq_template_entity_version_name ON public.oracle_payload_templates USING btree (entity_type, oracle_cloud_version, rest_api_version, template_name);
CREATE INDEX idx_oracle_templates_entity ON public.oracle_payload_templates USING btree (entity_type);
CREATE INDEX idx_oracle_templates_config ON public.oracle_payload_templates USING btree (oracle_api_config_id);
CREATE INDEX idx_oracle_templates_active ON public.oracle_payload_templates USING btree (is_active);
CREATE INDEX idx_oracle_templates_cloud_version ON public.oracle_payload_templates USING btree (oracle_cloud_version);


-- Table: project_rules
-- Rows: 0

CREATE TABLE project_rules (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    project_id uuid NOT NULL,
    rule_id uuid NOT NULL,
    is_enabled bool,
    override_priority int4,
    override_config json,
    approved_by character varying(255),
    approved_at timestamptz,
    approval_notes text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by character varying(255),
    updated_by character varying(255),
    excluded_datasets jsonb,
    excluded_batches jsonb
);

CREATE INDEX ix_project_rules_is_enabled ON public.project_rules USING btree (is_enabled);
CREATE INDEX ix_project_rules_project_id ON public.project_rules USING btree (project_id);
CREATE INDEX ix_project_rules_rule_id ON public.project_rules USING btree (rule_id);


-- Table: projects
-- Rows: 1

CREATE TABLE projects (
    project_code character varying(50) NOT NULL,
    project_name character varying(255) NOT NULL,
    client_name character varying(255),
    description text,
    target_system character varying(100),
    go_live_date date,
    status projectstatus NOT NULL,
    completion_notes text,
    completed_at timestamptz,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE INDEX ix_projects_created_by ON public.projects USING btree (created_by);
CREATE INDEX ix_projects_created_at ON public.projects USING btree (created_at);
CREATE INDEX idx_projects_status ON public.projects USING btree (status);
CREATE UNIQUE INDEX ix_projects_project_code ON public.projects USING btree (project_code);
CREATE INDEX ix_projects_updated_at ON public.projects USING btree (updated_at);
CREATE INDEX ix_projects_updated_by ON public.projects USING btree (updated_by);
CREATE INDEX idx_projects_client ON public.projects USING btree (client_name);


-- Table: readiness_checks
-- Rows: 0

CREATE TABLE readiness_checks (
    version_id uuid NOT NULL,
    check_code character varying(100) NOT NULL,
    check_name character varying(255) NOT NULL,
    check_type character varying(50) NOT NULL,
    check_parameters json,
    executed_at timestamptz,
    status readinesscheckstatus NOT NULL,
    result_message text,
    result_details json,
    failure_count int4 NOT NULL,
    warning_count int4 NOT NULL,
    evidence_summary json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX uq_check_code_per_version ON public.readiness_checks USING btree (version_id, check_code);
CREATE INDEX idx_readiness_checks_status ON public.readiness_checks USING btree (status);
CREATE INDEX ix_readiness_checks_updated_at ON public.readiness_checks USING btree (updated_at);
CREATE INDEX ix_readiness_checks_created_at ON public.readiness_checks USING btree (created_at);
CREATE INDEX ix_readiness_checks_version_id ON public.readiness_checks USING btree (version_id);


-- Table: reconciliation_discrepancies
-- Rows: 0

CREATE TABLE reconciliation_discrepancies (
    id uuid NOT NULL,
    reconciliation_id uuid NOT NULL,
    source_row_number int4,
    source_record_id character varying(200),
    oracle_object_id character varying(200),
    discrepancy_type character varying(50) NOT NULL,
    field_name character varying(200),
    source_value text,
    oracle_value text,
    severity character varying(20) DEFAULT 'MEDIUM'::character varying,
    status character varying(20) NOT NULL DEFAULT 'OPEN'::character varying,
    resolution_notes text,
    resolved_by character varying(100),
    resolved_at timestamp,
    details jsonb,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL DEFAULT 'system'::character varying
);

CREATE INDEX idx_recon_discrepancies_reconciliation_id ON public.reconciliation_discrepancies USING btree (reconciliation_id);
CREATE INDEX idx_recon_discrepancies_status ON public.reconciliation_discrepancies USING btree (status);
CREATE INDEX idx_recon_discrepancies_type ON public.reconciliation_discrepancies USING btree (discrepancy_type);
CREATE INDEX idx_recon_discrepancies_severity ON public.reconciliation_discrepancies USING btree (severity);


-- Table: reconciliations
-- Rows: 0

CREATE TABLE reconciliations (
    id uuid NOT NULL,
    load_job_id uuid NOT NULL,
    project_id uuid,
    wave_id uuid,
    dataset_id uuid,
    reconciliation_name character varying(200),
    reconciliation_type character varying(20) NOT NULL DEFAULT 'FULL'::character varying,
    status character varying(20) NOT NULL DEFAULT 'PENDING'::character varying,
    source_record_count int4,
    oracle_record_count int4,
    matched_record_count int4,
    discrepancy_count int4,
    match_percentage numeric,
    config jsonb,
    reconciliation_result jsonb,
    started_at timestamp,
    completed_at timestamp,
    duration_seconds int4,
    approved bool NOT NULL DEFAULT false,
    approved_by character varying(100),
    approved_at timestamp,
    approval_comments text,
    rejected bool NOT NULL DEFAULT false,
    rejected_by character varying(100),
    rejected_at timestamp,
    rejection_reason text,
    error_message text,
    error_details jsonb,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL DEFAULT 'system'::character varying,
    updated_at timestamp NOT NULL DEFAULT now(),
    updated_by character varying(100)
);

CREATE INDEX idx_reconciliations_load_job_id ON public.reconciliations USING btree (load_job_id);
CREATE INDEX idx_reconciliations_status ON public.reconciliations USING btree (status);
CREATE INDEX idx_reconciliations_created_at ON public.reconciliations USING btree (created_at);
CREATE INDEX idx_reconciliations_project_id ON public.reconciliations USING btree (project_id);
CREATE INDEX idx_reconciliations_wave_id ON public.reconciliations USING btree (wave_id);


-- Table: report_schedules
-- Rows: 0

CREATE TABLE report_schedules (
    id uuid NOT NULL,
    report_name character varying(200) NOT NULL,
    report_type character varying(50) NOT NULL,
    description text,
    schedule_type character varying(20) NOT NULL,
    schedule_config jsonb NOT NULL,
    parameters jsonb,
    recipients jsonb NOT NULL,
    enabled bool NOT NULL DEFAULT true,
    last_run_at timestamp,
    next_run_at timestamp,
    last_run_status character varying(20),
    last_run_error text,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL,
    updated_at timestamp NOT NULL DEFAULT now(),
    updated_by character varying(100)
);

CREATE INDEX idx_report_schedules_report_type ON public.report_schedules USING btree (report_type);
CREATE INDEX idx_report_schedules_enabled ON public.report_schedules USING btree (enabled);
CREATE INDEX idx_report_schedules_next_run_at ON public.report_schedules USING btree (next_run_at);


-- Table: roles
-- Rows: 16

CREATE TABLE roles (
    id uuid NOT NULL,
    role_code character varying(50) NOT NULL,
    role_name character varying(200) NOT NULL,
    description text,
    permissions jsonb NOT NULL DEFAULT '{}'::jsonb,
    can_sign_off bool NOT NULL DEFAULT false,
    sign_off_scope character varying(100),
    parent_role_id uuid,
    raci_responsibilities jsonb,
    is_active bool NOT NULL DEFAULT true,
    is_system_role bool NOT NULL DEFAULT false,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100),
    updated_at timestamp NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX roles_role_code_key ON public.roles USING btree (role_code);
CREATE INDEX idx_roles_role_code ON public.roles USING btree (role_code);
CREATE INDEX idx_roles_is_active ON public.roles USING btree (is_active);
CREATE INDEX idx_roles_can_sign_off ON public.roles USING btree (can_sign_off);


-- Table: row_anomalies
-- Rows: 0

CREATE TABLE row_anomalies (
    version_id uuid NOT NULL,
    row_id uuid NOT NULL,
    anomaly_type character varying(100) NOT NULL,
    severity character varying(20) NOT NULL,
    affected_columns jsonb,
    description text NOT NULL,
    details jsonb,
    detected_by_check_id uuid,
    detected_at timestamptz NOT NULL,
    status character varying(20) NOT NULL,
    resolution_notes text,
    resolved_by uuid,
    resolved_at timestamptz,
    evidence_snapshot jsonb,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX idx_row_anomalies_version ON public.row_anomalies USING btree (version_id);
CREATE INDEX idx_row_anomalies_version_status ON public.row_anomalies USING btree (version_id, status);
CREATE INDEX ix_row_anomalies_updated_at ON public.row_anomalies USING btree (updated_at);
CREATE INDEX ix_row_anomalies_created_at ON public.row_anomalies USING btree (created_at);
CREATE INDEX idx_row_anomalies_type ON public.row_anomalies USING btree (anomaly_type);
CREATE INDEX idx_row_anomalies_status ON public.row_anomalies USING btree (status);
CREATE INDEX ix_row_anomalies_version_id ON public.row_anomalies USING btree (version_id);
CREATE INDEX ix_row_anomalies_row_id ON public.row_anomalies USING btree (row_id);
CREATE INDEX idx_row_anomalies_row ON public.row_anomalies USING btree (row_id);
CREATE INDEX idx_row_anomalies_severity ON public.row_anomalies USING btree (severity);


-- Table: rule_categories
-- Rows: 5

CREATE TABLE rule_categories (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    category_code character varying(50) NOT NULL,
    category_name character varying(255) NOT NULL,
    module character varying(100),
    description text,
    display_order int4,
    is_active bool,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by character varying(255),
    updated_by character varying(255)
);

CREATE UNIQUE INDEX ix_rule_categories_category_code ON public.rule_categories USING btree (category_code);
CREATE INDEX ix_rule_categories_module ON public.rule_categories USING btree (module);


-- Table: rule_dependencies
-- Rows: 0

CREATE TABLE rule_dependencies (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    rule_id uuid NOT NULL,
    depends_on_rule_id uuid NOT NULL,
    dependency_type character varying(50) NOT NULL,
    description text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_rule_dependencies_depends_on_rule_id ON public.rule_dependencies USING btree (depends_on_rule_id);
CREATE INDEX ix_rule_dependencies_rule_id ON public.rule_dependencies USING btree (rule_id);


-- Table: rule_execution_details
-- Rows: 0

CREATE TABLE rule_execution_details (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    execution_id uuid NOT NULL,
    record_id character varying(255),
    field_name character varying(255),
    value_before text,
    value_after text,
    passed bool,
    validation_message text,
    confidence_score int4,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_rule_execution_details_execution_id ON public.rule_execution_details USING btree (execution_id);
CREATE INDEX ix_rule_execution_details_record_id ON public.rule_execution_details USING btree (record_id);


-- Table: rule_executions
-- Rows: 0

CREATE TABLE rule_executions (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    rule_id uuid NOT NULL,
    dataset_version_id uuid,
    batch_id uuid,
    execution_timestamp timestamptz NOT NULL DEFAULT now(),
    execution_duration_ms int4,
    records_processed int4,
    records_passed int4,
    records_failed int4,
    records_modified int4,
    execution_status character varying(50),
    error_message text,
    error_details json,
    executed_by character varying(255),
    execution_mode character varying(50),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_rule_executions_batch_id ON public.rule_executions USING btree (batch_id);
CREATE INDEX ix_rule_executions_dataset_version_id ON public.rule_executions USING btree (dataset_version_id);
CREATE INDEX ix_rule_executions_execution_status ON public.rule_executions USING btree (execution_status);
CREATE INDEX ix_rule_executions_execution_timestamp ON public.rule_executions USING btree (execution_timestamp);
CREATE INDEX ix_rule_executions_rule_id ON public.rule_executions USING btree (rule_id);


-- Table: rule_scopes
-- Rows: 3

CREATE TABLE rule_scopes (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    scope_code character varying(50) NOT NULL,
    scope_name character varying(255) NOT NULL,
    scope_type character varying(50) NOT NULL,
    country_code character varying(2),
    description text,
    is_active bool,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_rule_scopes_country_code ON public.rule_scopes USING btree (country_code);
CREATE UNIQUE INDEX ix_rule_scopes_scope_code ON public.rule_scopes USING btree (scope_code);
CREATE INDEX ix_rule_scopes_scope_type ON public.rule_scopes USING btree (scope_type);


-- Table: rule_templates
-- Rows: 0

CREATE TABLE rule_templates (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    template_code character varying(100) NOT NULL,
    template_name character varying(255) NOT NULL,
    category character varying(100),
    description text,
    rule_type character varying(50) NOT NULL,
    template_definition json NOT NULL,
    parameters_schema json,
    example_usage text,
    example_parameters json,
    is_active bool,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_rule_templates_category ON public.rule_templates USING btree (category);
CREATE UNIQUE INDEX ix_rule_templates_template_code ON public.rule_templates USING btree (template_code);


-- Table: rules
-- Rows: 10

CREATE TABLE rules (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    rule_code character varying(100) NOT NULL,
    rule_name character varying(255) NOT NULL,
    category_id uuid NOT NULL,
    scope_id uuid NOT NULL,
    description text NOT NULL,
    example_before text,
    example_after text,
    reason text,
    rule_type character varying(50) NOT NULL,
    rule_definition json NOT NULL,
    priority int4,
    execution_order int4,
    is_blocking bool,
    status character varying(50),
    version character varying(50),
    effective_from date,
    effective_to date,
    business_owner character varying(255),
    technical_owner character varying(255),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by character varying(255),
    updated_by character varying(255),
    applicable_erp_systems jsonb,
    applicable_entity_types jsonb,
    tags jsonb
);

CREATE INDEX ix_rules_category_id ON public.rules USING btree (category_id);
CREATE INDEX ix_rules_execution_order ON public.rules USING btree (execution_order);
CREATE INDEX ix_rules_priority ON public.rules USING btree (priority);
CREATE UNIQUE INDEX ix_rules_rule_code ON public.rules USING btree (rule_code);
CREATE INDEX ix_rules_scope_id ON public.rules USING btree (scope_id);
CREATE INDEX ix_rules_status ON public.rules USING btree (status);


-- Table: ruleset_rules
-- Rows: 0

CREATE TABLE ruleset_rules (
    ruleset_id uuid NOT NULL,
    rule_code character varying(100) NOT NULL,
    rule_name character varying(255) NOT NULL,
    priority int4 NOT NULL,
    description text,
    rule_expression text NOT NULL,
    applies_to_column character varying(255),
    applies_to_columns jsonb,
    on_failure character varying(50) NOT NULL,
    is_active bool NOT NULL,
    execution_order int4 NOT NULL,
    meta_data jsonb,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE UNIQUE INDEX uq_rule_code_per_ruleset ON public.ruleset_rules USING btree (ruleset_id, rule_code);
CREATE INDEX idx_rules_active ON public.ruleset_rules USING btree (is_active);
CREATE INDEX ix_ruleset_rules_created_at ON public.ruleset_rules USING btree (created_at);
CREATE INDEX ix_ruleset_rules_created_by ON public.ruleset_rules USING btree (created_by);
CREATE INDEX ix_ruleset_rules_ruleset_id ON public.ruleset_rules USING btree (ruleset_id);
CREATE INDEX ix_ruleset_rules_updated_at ON public.ruleset_rules USING btree (updated_at);
CREATE INDEX ix_ruleset_rules_updated_by ON public.ruleset_rules USING btree (updated_by);


-- Table: rulesets
-- Rows: 0

CREATE TABLE rulesets (
    project_id uuid NOT NULL,
    ruleset_code character varying(100) NOT NULL,
    ruleset_name character varying(255) NOT NULL,
    version int4 NOT NULL,
    description text,
    rule_type character varying(50) NOT NULL,
    applies_to_domain character varying(100),
    is_locked bool NOT NULL,
    locked_at timestamptz,
    locked_by uuid,
    is_active bool NOT NULL,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid,
    meta_data jsonb
);

CREATE UNIQUE INDEX uq_ruleset_version ON public.rulesets USING btree (project_id, ruleset_code, version);
CREATE INDEX idx_rulesets_locked ON public.rulesets USING btree (is_locked);
CREATE INDEX ix_rulesets_updated_at ON public.rulesets USING btree (updated_at);
CREATE INDEX ix_rulesets_updated_by ON public.rulesets USING btree (updated_by);
CREATE INDEX idx_rulesets_type ON public.rulesets USING btree (rule_type);
CREATE INDEX ix_rulesets_project_id ON public.rulesets USING btree (project_id);
CREATE INDEX ix_rulesets_created_at ON public.rulesets USING btree (created_at);
CREATE INDEX ix_rulesets_created_by ON public.rulesets USING btree (created_by);


-- Table: transform_operations
-- Rows: 0

CREATE TABLE transform_operations (
    transform_set_id uuid NOT NULL,
    step_order int4 NOT NULL,
    operation_type transformoperationtype NOT NULL,
    operation_name character varying(255) NOT NULL,
    description text,
    scope_type scopetype NOT NULL,
    scope_filter_expression text,
    scope_row_ids json,
    parameters json NOT NULL,
    is_executed bool NOT NULL,
    execution_order int4,
    rows_affected int4 NOT NULL,
    execution_error text,
    is_valid bool NOT NULL,
    validation_errors json,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE UNIQUE INDEX uq_step_order_per_set ON public.transform_operations USING btree (transform_set_id, step_order);
CREATE INDEX idx_transform_operations_type ON public.transform_operations USING btree (operation_type);
CREATE INDEX ix_transform_operations_transform_set_id ON public.transform_operations USING btree (transform_set_id);
CREATE INDEX ix_transform_operations_created_by ON public.transform_operations USING btree (created_by);
CREATE INDEX ix_transform_operations_updated_by ON public.transform_operations USING btree (updated_by);
CREATE INDEX ix_transform_operations_updated_at ON public.transform_operations USING btree (updated_at);
CREATE INDEX ix_transform_operations_created_at ON public.transform_operations USING btree (created_at);


-- Table: transform_sets
-- Rows: 0

CREATE TABLE transform_sets (
    dataset_id uuid NOT NULL,
    parent_version_id uuid NOT NULL,
    template_id uuid,
    set_name character varying(255) NOT NULL,
    description text,
    status transformstatus NOT NULL,
    job_id character varying(100),
    execution_started_at timestamptz,
    execution_completed_at timestamptz,
    execution_duration_ms int4,
    execution_error text,
    operations_count int4 NOT NULL,
    rows_processed int4 NOT NULL,
    rows_affected int4 NOT NULL,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE INDEX ix_transform_sets_job_id ON public.transform_sets USING btree (job_id);
CREATE INDEX ix_transform_sets_updated_at ON public.transform_sets USING btree (updated_at);
CREATE INDEX ix_transform_sets_updated_by ON public.transform_sets USING btree (updated_by);
CREATE INDEX idx_transform_sets_status ON public.transform_sets USING btree (status);
CREATE INDEX ix_transform_sets_dataset_id ON public.transform_sets USING btree (dataset_id);
CREATE INDEX ix_transform_sets_created_at ON public.transform_sets USING btree (created_at);
CREATE INDEX ix_transform_sets_created_by ON public.transform_sets USING btree (created_by);
CREATE INDEX idx_transform_sets_job ON public.transform_sets USING btree (job_id);
CREATE INDEX ix_transform_sets_parent_version_id ON public.transform_sets USING btree (parent_version_id);
CREATE INDEX ix_transform_sets_template_id ON public.transform_sets USING btree (template_id);


-- Table: transform_templates
-- Rows: 0

CREATE TABLE transform_templates (
    project_id uuid NOT NULL,
    source_transform_set_id uuid,
    decision_id uuid,
    template_code character varying(100) NOT NULL,
    template_name character varying(255) NOT NULL,
    description text,
    domain character varying(100),
    entity_type character varying(100),
    operations_definition json NOT NULL,
    is_active bool NOT NULL,
    usage_count int4 NOT NULL,
    last_used_at timestamptz,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE UNIQUE INDEX uq_template_code_per_project ON public.transform_templates USING btree (project_id, template_code);
CREATE INDEX ix_transform_templates_project_id ON public.transform_templates USING btree (project_id);
CREATE INDEX ix_transform_templates_created_by ON public.transform_templates USING btree (created_by);
CREATE INDEX ix_transform_templates_decision_id ON public.transform_templates USING btree (decision_id);
CREATE INDEX idx_transform_templates_domain ON public.transform_templates USING btree (domain);
CREATE INDEX ix_transform_templates_created_at ON public.transform_templates USING btree (created_at);
CREATE INDEX ix_transform_templates_updated_at ON public.transform_templates USING btree (updated_at);
CREATE INDEX ix_transform_templates_updated_by ON public.transform_templates USING btree (updated_by);


-- Table: user_roles
-- Rows: 16

CREATE TABLE user_roles (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    role_id uuid NOT NULL,
    project_id uuid,
    wave_id uuid,
    valid_from timestamp NOT NULL DEFAULT now(),
    valid_until timestamp,
    assigned_by uuid,
    assigned_at timestamp NOT NULL DEFAULT now(),
    notes text,
    is_primary bool NOT NULL DEFAULT false,
    is_active bool NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE UNIQUE INDEX uq_user_role_project_wave ON public.user_roles USING btree (user_id, role_id, project_id, wave_id);
CREATE INDEX idx_user_roles_user_id ON public.user_roles USING btree (user_id);
CREATE INDEX idx_user_roles_role_id ON public.user_roles USING btree (role_id);
CREATE INDEX idx_user_roles_project_id ON public.user_roles USING btree (project_id);
CREATE INDEX idx_user_roles_wave_id ON public.user_roles USING btree (wave_id);
CREATE INDEX idx_user_roles_valid_from ON public.user_roles USING btree (valid_from);
CREATE INDEX idx_user_roles_valid_until ON public.user_roles USING btree (valid_until);
CREATE INDEX idx_user_roles_is_active ON public.user_roles USING btree (is_active);
CREATE INDEX idx_user_roles_created_at ON public.user_roles USING btree (created_at);
CREATE INDEX idx_user_roles_updated_at ON public.user_roles USING btree (updated_at);
CREATE INDEX idx_user_roles_created_by ON public.user_roles USING btree (created_by);
CREATE INDEX idx_user_roles_updated_by ON public.user_roles USING btree (updated_by);


-- Table: users
-- Rows: 1

CREATE TABLE users (
    id uuid NOT NULL,
    username character varying(100) NOT NULL,
    email character varying(200) NOT NULL,
    password_hash character varying(255) NOT NULL,
    full_name character varying(200) NOT NULL,
    department character varying(100),
    phone character varying(50),
    location character varying(100),
    is_active bool NOT NULL DEFAULT true,
    is_superuser bool NOT NULL DEFAULT false,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100),
    updated_at timestamp NOT NULL DEFAULT now(),
    updated_by character varying(100),
    last_login_at timestamp,
    avatar_url character varying(500),
    timezone character varying(50) DEFAULT 'UTC'::character varying,
    preferences jsonb
);

CREATE UNIQUE INDEX users_username_key ON public.users USING btree (username);
CREATE UNIQUE INDEX users_email_key ON public.users USING btree (email);
CREATE INDEX idx_users_email ON public.users USING btree (email);
CREATE INDEX idx_users_username ON public.users USING btree (username);
CREATE INDEX idx_users_is_active ON public.users USING btree (is_active);
CREATE INDEX idx_users_created_at ON public.users USING btree (created_at);


-- Table: version_column_tags
-- Rows: 0

CREATE TABLE version_column_tags (
    column_id uuid NOT NULL,
    tag_id uuid NOT NULL,
    confidence_score float8,
    is_primary bool NOT NULL,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE UNIQUE INDEX uq_column_tag ON public.version_column_tags USING btree (column_id, tag_id);
CREATE INDEX ix_version_column_tags_column_id ON public.version_column_tags USING btree (column_id);
CREATE INDEX ix_version_column_tags_created_at ON public.version_column_tags USING btree (created_at);
CREATE INDEX ix_version_column_tags_created_by ON public.version_column_tags USING btree (created_by);
CREATE INDEX ix_version_column_tags_tag_id ON public.version_column_tags USING btree (tag_id);
CREATE INDEX ix_version_column_tags_updated_at ON public.version_column_tags USING btree (updated_at);
CREATE INDEX ix_version_column_tags_updated_by ON public.version_column_tags USING btree (updated_by);


-- Table: version_columns
-- Rows: 0

CREATE TABLE version_columns (
    version_id uuid NOT NULL,
    logical_column_key character varying(100) NOT NULL,
    source_column_name character varying(255) NOT NULL,
    display_name character varying(255) NOT NULL,
    ordinal_position int4 NOT NULL,
    data_type datatype NOT NULL,
    format_hint character varying(100),
    is_active bool NOT NULL,
    is_required bool NOT NULL,
    parent_column_id uuid,
    derivation_expression text,
    null_count int8 NOT NULL,
    null_percentage float8,
    distinct_count int8,
    min_length int4,
    max_length int4,
    pattern_summary json,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX uq_column_key_per_version ON public.version_columns USING btree (version_id, logical_column_key);
CREATE INDEX idx_version_columns_active ON public.version_columns USING btree (is_active);
CREATE INDEX ix_version_columns_version_id ON public.version_columns USING btree (version_id);
CREATE INDEX ix_version_columns_updated_at ON public.version_columns USING btree (updated_at);
CREATE INDEX idx_version_columns_position ON public.version_columns USING btree (ordinal_position);
CREATE INDEX ix_version_columns_created_at ON public.version_columns USING btree (created_at);
CREATE INDEX ix_version_columns_parent_column_id ON public.version_columns USING btree (parent_column_id);


-- Table: version_rows
-- Rows: 0

CREATE TABLE version_rows (
    version_id uuid NOT NULL,
    row_number int8 NOT NULL,
    row_data jsonb NOT NULL,
    source_file_row_number int8,
    row_hash character varying(64),
    parent_row_id uuid,
    is_active bool NOT NULL,
    has_anomalies bool NOT NULL,
    has_overrides bool NOT NULL,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX uq_row_number_per_version ON public.version_rows USING btree (version_id, row_number);
CREATE INDEX idx_version_rows_anomalies ON public.version_rows USING btree (has_anomalies);
CREATE INDEX ix_version_rows_updated_at ON public.version_rows USING btree (updated_at);
CREATE INDEX idx_version_rows_hash ON public.version_rows USING btree (row_hash);
CREATE INDEX idx_version_rows_anomalies_active ON public.version_rows USING btree (version_id, has_anomalies) WHERE (has_anomalies = true);
CREATE INDEX ix_version_rows_parent_row_id ON public.version_rows USING btree (parent_row_id);
CREATE INDEX ix_version_rows_created_at ON public.version_rows USING btree (created_at);
CREATE INDEX idx_version_rows_active ON public.version_rows USING btree (is_active);
CREATE INDEX ix_version_rows_version_id ON public.version_rows USING btree (version_id);
CREATE INDEX ix_version_rows_row_hash ON public.version_rows USING btree (row_hash);
CREATE INDEX idx_version_rows_version ON public.version_rows USING btree (version_id);


-- Table: waves
-- Rows: 0

CREATE TABLE waves (
    project_id uuid NOT NULL,
    wave_code character varying(50) NOT NULL,
    wave_name character varying(255) NOT NULL,
    wave_number int4 NOT NULL,
    description text,
    planned_start_date date,
    planned_end_date date,
    actual_start_date date,
    actual_end_date date,
    status wavestatus NOT NULL,
    metadata json,
    id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);

CREATE UNIQUE INDEX uq_wave_code_per_project ON public.waves USING btree (project_id, wave_code);
CREATE INDEX idx_waves_status ON public.waves USING btree (status);
CREATE INDEX ix_waves_updated_at ON public.waves USING btree (updated_at);
CREATE INDEX ix_waves_created_at ON public.waves USING btree (created_at);
CREATE INDEX ix_waves_project_id ON public.waves USING btree (project_id);
CREATE INDEX ix_waves_updated_by ON public.waves USING btree (updated_by);
CREATE INDEX ix_waves_created_by ON public.waves USING btree (created_by);


-- Table: workflow_sign_offs
-- Rows: 0

CREATE TABLE workflow_sign_offs (
    id uuid NOT NULL,
    project_id uuid NOT NULL,
    wave_id uuid,
    dataset_id uuid,
    load_job_id uuid,
    reconciliation_id uuid,
    stage character varying(50) NOT NULL,
    role character varying(50) NOT NULL,
    status character varying(20) NOT NULL DEFAULT 'PENDING'::character varying,
    signed_by character varying(100),
    signed_by_email character varying(200),
    signed_at timestamp,
    comments text,
    rejection_reason text,
    prerequisites_met bool NOT NULL DEFAULT false,
    can_proceed bool NOT NULL DEFAULT false,
    evidence jsonb,
    metrics jsonb,
    valid_from timestamp,
    valid_until timestamp,
    sequence_number int4,
    parent_sign_off_id uuid,
    created_at timestamp NOT NULL DEFAULT now(),
    created_by character varying(100) NOT NULL DEFAULT 'system'::character varying,
    updated_at timestamp NOT NULL DEFAULT now(),
    updated_by character varying(100)
);

CREATE INDEX idx_workflow_sign_offs_project_id ON public.workflow_sign_offs USING btree (project_id);
CREATE INDEX idx_workflow_sign_offs_wave_id ON public.workflow_sign_offs USING btree (wave_id);
CREATE INDEX idx_workflow_sign_offs_stage ON public.workflow_sign_offs USING btree (stage);
CREATE INDEX idx_workflow_sign_offs_role ON public.workflow_sign_offs USING btree (role);
CREATE INDEX idx_workflow_sign_offs_status ON public.workflow_sign_offs USING btree (status);
CREATE INDEX idx_workflow_sign_offs_signed_at ON public.workflow_sign_offs USING btree (signed_at);
CREATE INDEX idx_workflow_sign_offs_created_at ON public.workflow_sign_offs USING btree (created_at);
