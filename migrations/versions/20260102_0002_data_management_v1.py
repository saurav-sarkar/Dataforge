"""DataForge AI - Data Management and Versioning

Revision ID: 20260102_0002_data_management_v1
Revises: 20260102_0001_core_platform_v1
Create Date: 2026-01-02 00:00:00

Batches, datasets, files, versions, profiles, anomalies
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260102_0002_data_management_v1'
down_revision = '20260102_0001_core_platform_v1'
branch_labels = None
depends_on = None


def upgrade():
    """Create data management and versioning"""
    
    print("=" * 80)
    print("🚀 DataForge AI - Data Management and Versioning")
    print("=" * 80)
    
    
    # ========================================================================
    # Create tables and indexes
    # ========================================================================
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE INDEX ix_batches_operating_company_id ON public.batches USING btree (operating_company_id);
    """)
    
    op.execute("""
CREATE INDEX ix_batches_wave_id ON public.batches USING btree (wave_id);
    """)
    
    op.execute("""
CREATE INDEX idx_batches_dates ON public.batches USING btree (extract_date, received_date);
    """)
    
    op.execute("""
CREATE INDEX idx_batches_status ON public.batches USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX ix_batches_updated_by ON public.batches USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX idx_batches_opco ON public.batches USING btree (operating_company_id);
    """)
    
    op.execute("""
CREATE INDEX ix_batches_created_at ON public.batches USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_batches_created_by ON public.batches USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_batches_updated_at ON public.batches USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_batches_project_id ON public.batches USING btree (project_id);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_dataset_code_per_project ON public.datasets USING btree (project_id, dataset_code);
    """)
    
    op.execute("""
CREATE INDEX idx_datasets_domain ON public.datasets USING btree (domain);
    """)
    
    op.execute("""
CREATE INDEX idx_datasets_erp_module ON public.datasets USING btree (erp_module_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_erp_module_id ON public.datasets USING btree (erp_module_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_entity_type_id ON public.datasets USING btree (entity_type_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_updated_by ON public.datasets USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX idx_datasets_parent ON public.datasets USING btree (parent_dataset_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_operating_company_id ON public.datasets USING btree (operating_company_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_erp_system_id ON public.datasets USING btree (erp_system_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_created_by ON public.datasets USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_updated_at ON public.datasets USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX idx_datasets_opco ON public.datasets USING btree (operating_company_id);
    """)
    
    op.execute("""
CREATE INDEX idx_datasets_erp_system ON public.datasets USING btree (erp_system_id);
    """)
    
    op.execute("""
CREATE INDEX idx_datasets_entity_type ON public.datasets USING btree (entity_type_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_project_id ON public.datasets USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_ready_version_id ON public.datasets USING btree (ready_version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_parent_dataset_id ON public.datasets USING btree (parent_dataset_id);
    """)
    
    op.execute("""
CREATE INDEX ix_datasets_created_at ON public.datasets USING btree (created_at);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_version_number_per_dataset ON public.dataset_versions USING btree (dataset_id, version_number);
    """)
    
    op.execute("""
CREATE INDEX idx_dataset_versions_status ON public.dataset_versions USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX idx_dataset_versions_parent ON public.dataset_versions USING btree (parent_version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_dataset_id ON public.dataset_versions USING btree (dataset_id);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_transform_set_id ON public.dataset_versions USING btree (transform_set_id);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_updated_at ON public.dataset_versions USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_created_by ON public.dataset_versions USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_parent_version_id ON public.dataset_versions USING btree (parent_version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_created_at ON public.dataset_versions USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_batch_id ON public.dataset_versions USING btree (batch_id);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_file_id ON public.dataset_versions USING btree (file_id);
    """)
    
    op.execute("""
CREATE INDEX ix_dataset_versions_updated_by ON public.dataset_versions USING btree (updated_by);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_files_sha256_hash ON public.files USING btree (sha256_hash);
    """)
    
    op.execute("""
CREATE INDEX ix_files_created_at ON public.files USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_files_status ON public.files USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX ix_files_batch_id ON public.files USING btree (batch_id);
    """)
    
    op.execute("""
CREATE INDEX ix_files_header_signature_hash ON public.files USING btree (header_signature_hash);
    """)
    
    op.execute("""
CREATE INDEX idx_files_hash ON public.files USING btree (sha256_hash);
    """)
    
    op.execute("""
CREATE INDEX ix_files_updated_at ON public.files USING btree (updated_at);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_column_key_per_version ON public.version_columns USING btree (version_id, logical_column_key);
    """)
    
    op.execute("""
CREATE INDEX idx_version_columns_active ON public.version_columns USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX ix_version_columns_version_id ON public.version_columns USING btree (version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_version_columns_updated_at ON public.version_columns USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX idx_version_columns_position ON public.version_columns USING btree (ordinal_position);
    """)
    
    op.execute("""
CREATE INDEX ix_version_columns_created_at ON public.version_columns USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_version_columns_parent_column_id ON public.version_columns USING btree (parent_column_id);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_row_number_per_version ON public.version_rows USING btree (version_id, row_number);
    """)
    
    op.execute("""
CREATE INDEX idx_version_rows_anomalies ON public.version_rows USING btree (has_anomalies);
    """)
    
    op.execute("""
CREATE INDEX ix_version_rows_updated_at ON public.version_rows USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX idx_version_rows_hash ON public.version_rows USING btree (row_hash);
    """)
    
    op.execute("""
CREATE INDEX idx_version_rows_anomalies_active ON public.version_rows USING btree (version_id, has_anomalies) WHERE (has_anomalies = true);
    """)
    
    op.execute("""
CREATE INDEX ix_version_rows_parent_row_id ON public.version_rows USING btree (parent_row_id);
    """)
    
    op.execute("""
CREATE INDEX ix_version_rows_created_at ON public.version_rows USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_version_rows_active ON public.version_rows USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX ix_version_rows_version_id ON public.version_rows USING btree (version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_version_rows_row_hash ON public.version_rows USING btree (row_hash);
    """)
    
    op.execute("""
CREATE INDEX idx_version_rows_version ON public.version_rows USING btree (version_id);
    """)
    
    op.execute("""
CREATE TABLE version_column_tags (
    column_id uuid NOT NULL,
    tag_id uuid NOT NULL,
    confidence_score float8,
    is_primary bool NOT NULL,
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_column_tag ON public.version_column_tags USING btree (column_id, tag_id);
    """)
    
    op.execute("""
CREATE INDEX ix_version_column_tags_column_id ON public.version_column_tags USING btree (column_id);
    """)
    
    op.execute("""
CREATE INDEX ix_version_column_tags_created_at ON public.version_column_tags USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_version_column_tags_created_by ON public.version_column_tags USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_version_column_tags_tag_id ON public.version_column_tags USING btree (tag_id);
    """)
    
    op.execute("""
CREATE INDEX ix_version_column_tags_updated_at ON public.version_column_tags USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_version_column_tags_updated_by ON public.version_column_tags USING btree (updated_by);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX ix_cell_overrides_issue_id ON public.cell_overrides USING btree (issue_id);
    """)
    
    op.execute("""
CREATE INDEX idx_cell_overrides_version ON public.cell_overrides USING btree (version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_cell_overrides_version_id ON public.cell_overrides USING btree (version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_cell_overrides_row_id ON public.cell_overrides USING btree (row_id);
    """)
    
    op.execute("""
CREATE INDEX idx_cell_overrides_row ON public.cell_overrides USING btree (row_id);
    """)
    
    op.execute("""
CREATE INDEX ix_cell_overrides_created_at ON public.cell_overrides USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_cell_overrides_updated_at ON public.cell_overrides USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX idx_cell_overrides_active ON public.cell_overrides USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX ix_cell_overrides_superseded_by_override_id ON public.cell_overrides USING btree (superseded_by_override_id);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_profile_per_column ON public.column_profiles USING btree (version_id, column_id);
    """)
    
    op.execute("""
CREATE INDEX ix_column_profiles_column_id ON public.column_profiles USING btree (column_id);
    """)
    
    op.execute("""
CREATE INDEX idx_column_profiles_version ON public.column_profiles USING btree (version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_column_profiles_created_at ON public.column_profiles USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_column_profiles_version_id ON public.column_profiles USING btree (version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_column_profiles_updated_at ON public.column_profiles USING btree (updated_at);
    """)
    
    op.execute("""
CREATE TABLE column_tags (
    tag_code character varying(100) NOT NULL,
    tag_group character varying(50),
    display_name character varying(255) NOT NULL,
    description text,
    expected_data_type datatype,
    validation_pattern character varying(500),
    is_system_tag bool NOT NULL,
    metadata json,
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX ix_column_tags_updated_at ON public.column_tags USING btree (updated_at);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_column_tags_tag_code ON public.column_tags USING btree (tag_code);
    """)
    
    op.execute("""
CREATE INDEX ix_column_tags_created_at ON public.column_tags USING btree (created_at);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX idx_row_anomalies_version ON public.row_anomalies USING btree (version_id);
    """)
    
    op.execute("""
CREATE INDEX idx_row_anomalies_version_status ON public.row_anomalies USING btree (version_id, status);
    """)
    
    op.execute("""
CREATE INDEX ix_row_anomalies_updated_at ON public.row_anomalies USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_row_anomalies_created_at ON public.row_anomalies USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_row_anomalies_type ON public.row_anomalies USING btree (anomaly_type);
    """)
    
    op.execute("""
CREATE INDEX idx_row_anomalies_status ON public.row_anomalies USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX ix_row_anomalies_version_id ON public.row_anomalies USING btree (version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_row_anomalies_row_id ON public.row_anomalies USING btree (row_id);
    """)
    
    op.execute("""
CREATE INDEX idx_row_anomalies_row ON public.row_anomalies USING btree (row_id);
    """)
    
    op.execute("""
CREATE INDEX idx_row_anomalies_severity ON public.row_anomalies USING btree (severity);
    """)
    
    print("✅ Data Management and Versioning created successfully")
    print(f"   Tables: 11")
    print(f"   ENUMs: 0")


def downgrade():
    """Drop data management and versioning"""
    
    op.execute("DROP TABLE IF EXISTS row_anomalies CASCADE")
    op.execute("DROP TABLE IF EXISTS column_tags CASCADE")
    op.execute("DROP TABLE IF EXISTS column_profiles CASCADE")
    op.execute("DROP TABLE IF EXISTS cell_overrides CASCADE")
    op.execute("DROP TABLE IF EXISTS version_column_tags CASCADE")
    op.execute("DROP TABLE IF EXISTS version_rows CASCADE")
    op.execute("DROP TABLE IF EXISTS version_columns CASCADE")
    op.execute("DROP TABLE IF EXISTS files CASCADE")
    op.execute("DROP TABLE IF EXISTS dataset_versions CASCADE")
    op.execute("DROP TABLE IF EXISTS datasets CASCADE")
    op.execute("DROP TABLE IF EXISTS batches CASCADE")
