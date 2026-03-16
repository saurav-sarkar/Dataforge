"""DataForge AI - Workflow and Reporting

Revision ID: 20260102_0005_workflow_reporting_v1
Revises: 20260102_0004_oracle_integration_v1
Create Date: 2026-01-02 00:00:00

Transforms, reconciliation, workflows, users, notifications
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260102_0005_workflow_reporting_v1'
down_revision = '20260102_0004_oracle_integration_v1'
branch_labels = None
depends_on = None


def upgrade():
    """Create workflow and reporting"""
    
    print("=" * 80)
    print("🚀 DataForge AI - Workflow and Reporting")
    print("=" * 80)
    
    
    # ========================================================================
    # Create tables and indexes
    # ========================================================================
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_entity_relationship ON public.entity_relationships USING btree (parent_entity_type_id, child_entity_type_id);
    """)
    
    op.execute("""
CREATE INDEX idx_entity_relationships_type ON public.entity_relationships USING btree (relationship_type);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_relationships_child_entity_type_id ON public.entity_relationships USING btree (child_entity_type_id);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_relationships_created_at ON public.entity_relationships USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_entity_relationships_load_order ON public.entity_relationships USING btree (load_order_priority);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_relationships_parent_entity_type_id ON public.entity_relationships USING btree (parent_entity_type_id);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_relationships_updated_at ON public.entity_relationships USING btree (updated_at);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_template_code_per_project ON public.transform_templates USING btree (project_id, template_code);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_templates_project_id ON public.transform_templates USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_templates_created_by ON public.transform_templates USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_templates_decision_id ON public.transform_templates USING btree (decision_id);
    """)
    
    op.execute("""
CREATE INDEX idx_transform_templates_domain ON public.transform_templates USING btree (domain);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_templates_created_at ON public.transform_templates USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_templates_updated_at ON public.transform_templates USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_templates_updated_by ON public.transform_templates USING btree (updated_by);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_sets_job_id ON public.transform_sets USING btree (job_id);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_sets_updated_at ON public.transform_sets USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_sets_updated_by ON public.transform_sets USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX idx_transform_sets_status ON public.transform_sets USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_sets_dataset_id ON public.transform_sets USING btree (dataset_id);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_sets_created_at ON public.transform_sets USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_sets_created_by ON public.transform_sets USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX idx_transform_sets_job ON public.transform_sets USING btree (job_id);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_sets_parent_version_id ON public.transform_sets USING btree (parent_version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_sets_template_id ON public.transform_sets USING btree (template_id);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_step_order_per_set ON public.transform_operations USING btree (transform_set_id, step_order);
    """)
    
    op.execute("""
CREATE INDEX idx_transform_operations_type ON public.transform_operations USING btree (operation_type);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_operations_transform_set_id ON public.transform_operations USING btree (transform_set_id);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_operations_created_by ON public.transform_operations USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_operations_updated_by ON public.transform_operations USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_operations_updated_at ON public.transform_operations USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_transform_operations_created_at ON public.transform_operations USING btree (created_at);
    """)
    
    op.execute("""
CREATE TABLE reconciliations (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_reconciliations_load_job_id ON public.reconciliations USING btree (load_job_id);
    """)
    
    op.execute("""
CREATE INDEX idx_reconciliations_status ON public.reconciliations USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX idx_reconciliations_created_at ON public.reconciliations USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_reconciliations_project_id ON public.reconciliations USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX idx_reconciliations_wave_id ON public.reconciliations USING btree (wave_id);
    """)
    
    op.execute("""
CREATE TABLE reconciliation_discrepancies (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_recon_discrepancies_reconciliation_id ON public.reconciliation_discrepancies USING btree (reconciliation_id);
    """)
    
    op.execute("""
CREATE INDEX idx_recon_discrepancies_status ON public.reconciliation_discrepancies USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX idx_recon_discrepancies_type ON public.reconciliation_discrepancies USING btree (discrepancy_type);
    """)
    
    op.execute("""
CREATE INDEX idx_recon_discrepancies_severity ON public.reconciliation_discrepancies USING btree (severity);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_check_code_per_version ON public.readiness_checks USING btree (version_id, check_code);
    """)
    
    op.execute("""
CREATE INDEX idx_readiness_checks_status ON public.readiness_checks USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX ix_readiness_checks_updated_at ON public.readiness_checks USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_readiness_checks_created_at ON public.readiness_checks USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_readiness_checks_version_id ON public.readiness_checks USING btree (version_id);
    """)
    
    op.execute("""
CREATE TABLE workflow_sign_offs (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_workflow_sign_offs_project_id ON public.workflow_sign_offs USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX idx_workflow_sign_offs_wave_id ON public.workflow_sign_offs USING btree (wave_id);
    """)
    
    op.execute("""
CREATE INDEX idx_workflow_sign_offs_stage ON public.workflow_sign_offs USING btree (stage);
    """)
    
    op.execute("""
CREATE INDEX idx_workflow_sign_offs_role ON public.workflow_sign_offs USING btree (role);
    """)
    
    op.execute("""
CREATE INDEX idx_workflow_sign_offs_status ON public.workflow_sign_offs USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX idx_workflow_sign_offs_signed_at ON public.workflow_sign_offs USING btree (signed_at);
    """)
    
    op.execute("""
CREATE INDEX idx_workflow_sign_offs_created_at ON public.workflow_sign_offs USING btree (created_at);
    """)
    
    op.execute("""
CREATE TABLE report_schedules (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_report_schedules_report_type ON public.report_schedules USING btree (report_type);
    """)
    
    op.execute("""
CREATE INDEX idx_report_schedules_enabled ON public.report_schedules USING btree (enabled);
    """)
    
    op.execute("""
CREATE INDEX idx_report_schedules_next_run_at ON public.report_schedules USING btree (next_run_at);
    """)
    
    op.execute("""
CREATE TABLE notifications (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_notifications_notification_type ON public.notifications USING btree (notification_type);
    """)
    
    op.execute("""
CREATE INDEX idx_notifications_event_type ON public.notifications USING btree (event_type);
    """)
    
    op.execute("""
CREATE INDEX idx_notifications_status ON public.notifications USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX idx_notifications_created_at ON public.notifications USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_notifications_project_id ON public.notifications USING btree (project_id);
    """)
    
    op.execute("""
CREATE TABLE users (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE UNIQUE INDEX users_username_key ON public.users USING btree (username);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX users_email_key ON public.users USING btree (email);
    """)
    
    op.execute("""
CREATE INDEX idx_users_email ON public.users USING btree (email);
    """)
    
    op.execute("""
CREATE INDEX idx_users_username ON public.users USING btree (username);
    """)
    
    op.execute("""
CREATE INDEX idx_users_is_active ON public.users USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX idx_users_created_at ON public.users USING btree (created_at);
    """)
    
    op.execute("""
CREATE TABLE roles (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE UNIQUE INDEX roles_role_code_key ON public.roles USING btree (role_code);
    """)
    
    op.execute("""
CREATE INDEX idx_roles_role_code ON public.roles USING btree (role_code);
    """)
    
    op.execute("""
CREATE INDEX idx_roles_is_active ON public.roles USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX idx_roles_can_sign_off ON public.roles USING btree (can_sign_off);
    """)
    
    op.execute("""
CREATE TABLE user_roles (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL,
    role_id uuid NOT NULL,
    project_id uuid,
    wave_id uuid,
    valid_from timestamp NOT NULL DEFAULT now(),
    valid_until timestamp,
    assigned_by uuid,
    assigned_at timestamp NOT NULL DEFAULT now(),
    notes text,
    is_primary bool NOT NULL DEFAULT false
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_user_role_project_wave ON public.user_roles USING btree (user_id, role_id, project_id, wave_id);
    """)
    
    op.execute("""
CREATE INDEX idx_user_roles_user_id ON public.user_roles USING btree (user_id);
    """)
    
    op.execute("""
CREATE INDEX idx_user_roles_role_id ON public.user_roles USING btree (role_id);
    """)
    
    op.execute("""
CREATE INDEX idx_user_roles_project_id ON public.user_roles USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX idx_user_roles_wave_id ON public.user_roles USING btree (wave_id);
    """)
    
    op.execute("""
CREATE INDEX idx_user_roles_valid_from ON public.user_roles USING btree (valid_from);
    """)
    
    op.execute("""
CREATE INDEX idx_user_roles_valid_until ON public.user_roles USING btree (valid_until);
    """)
    
    print("✅ Workflow and Reporting created successfully")
    print(f"   Tables: 13")
    print(f"   ENUMs: 0")


def downgrade():
    """Drop workflow and reporting"""
    
    op.execute("DROP TABLE IF EXISTS user_roles CASCADE")
    op.execute("DROP TABLE IF EXISTS roles CASCADE")
    op.execute("DROP TABLE IF EXISTS users CASCADE")
    op.execute("DROP TABLE IF EXISTS notifications CASCADE")
    op.execute("DROP TABLE IF EXISTS report_schedules CASCADE")
    op.execute("DROP TABLE IF EXISTS workflow_sign_offs CASCADE")
    op.execute("DROP TABLE IF EXISTS readiness_checks CASCADE")
    op.execute("DROP TABLE IF EXISTS reconciliation_discrepancies CASCADE")
    op.execute("DROP TABLE IF EXISTS reconciliations CASCADE")
    op.execute("DROP TABLE IF EXISTS transform_operations CASCADE")
    op.execute("DROP TABLE IF EXISTS transform_sets CASCADE")
    op.execute("DROP TABLE IF EXISTS transform_templates CASCADE")
    op.execute("DROP TABLE IF EXISTS entity_relationships CASCADE")
