"""DataForge AI - Rules Engine and Governance

Revision ID: 20260102_0003_rules_governance_v1
Revises: 20260102_0002_data_management_v1
Create Date: 2026-01-02 00:00:00

Rules, rulesets, issues, decisions, audit logs
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260102_0003_rules_governance_v1'
down_revision = '20260102_0002_data_management_v1'
branch_labels = None
depends_on = None


def upgrade():
    """Create rules engine and governance"""
    
    print("=" * 80)
    print("🚀 DataForge AI - Rules Engine and Governance")
    print("=" * 80)
    
    
    # ========================================================================
    # Create tables and indexes
    # ========================================================================
    
    op.execute("""
CREATE TABLE rule_categories (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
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
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_rule_categories_category_code ON public.rule_categories USING btree (category_code);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_categories_module ON public.rule_categories USING btree (module);
    """)
    
    op.execute("""
CREATE TABLE rule_scopes (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    scope_code character varying(50) NOT NULL,
    scope_name character varying(255) NOT NULL,
    scope_type character varying(50) NOT NULL,
    country_code character varying(2),
    description text,
    is_active bool,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_scopes_country_code ON public.rule_scopes USING btree (country_code);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_rule_scopes_scope_code ON public.rule_scopes USING btree (scope_code);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_scopes_scope_type ON public.rule_scopes USING btree (scope_type);
    """)
    
    op.execute("""
CREATE TABLE rule_templates (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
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
    """)
    
    op.execute("""
CREATE INDEX ix_rule_templates_category ON public.rule_templates USING btree (category);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_rule_templates_template_code ON public.rule_templates USING btree (template_code);
    """)
    
    op.execute("""
CREATE TABLE rules (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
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
    """)
    
    op.execute("""
CREATE INDEX ix_rules_category_id ON public.rules USING btree (category_id);
    """)
    
    op.execute("""
CREATE INDEX ix_rules_execution_order ON public.rules USING btree (execution_order);
    """)
    
    op.execute("""
CREATE INDEX ix_rules_priority ON public.rules USING btree (priority);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_rules_rule_code ON public.rules USING btree (rule_code);
    """)
    
    op.execute("""
CREATE INDEX ix_rules_scope_id ON public.rules USING btree (scope_id);
    """)
    
    op.execute("""
CREATE INDEX ix_rules_status ON public.rules USING btree (status);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid,
    meta_data jsonb
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_ruleset_version ON public.rulesets USING btree (project_id, ruleset_code, version);
    """)
    
    op.execute("""
CREATE INDEX idx_rulesets_locked ON public.rulesets USING btree (is_locked);
    """)
    
    op.execute("""
CREATE INDEX ix_rulesets_updated_at ON public.rulesets USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_rulesets_updated_by ON public.rulesets USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX idx_rulesets_type ON public.rulesets USING btree (rule_type);
    """)
    
    op.execute("""
CREATE INDEX ix_rulesets_project_id ON public.rulesets USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX ix_rulesets_created_at ON public.rulesets USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_rulesets_created_by ON public.rulesets USING btree (created_by);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_rule_code_per_ruleset ON public.ruleset_rules USING btree (ruleset_id, rule_code);
    """)
    
    op.execute("""
CREATE INDEX idx_rules_active ON public.ruleset_rules USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX ix_ruleset_rules_created_at ON public.ruleset_rules USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_ruleset_rules_created_by ON public.ruleset_rules USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_ruleset_rules_ruleset_id ON public.ruleset_rules USING btree (ruleset_id);
    """)
    
    op.execute("""
CREATE INDEX ix_ruleset_rules_updated_at ON public.ruleset_rules USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_ruleset_rules_updated_by ON public.ruleset_rules USING btree (updated_by);
    """)
    
    op.execute("""
CREATE TABLE rule_dependencies (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_id uuid NOT NULL,
    depends_on_rule_id uuid NOT NULL,
    dependency_type character varying(50) NOT NULL,
    description text,
    created_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_dependencies_depends_on_rule_id ON public.rule_dependencies USING btree (depends_on_rule_id);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_dependencies_rule_id ON public.rule_dependencies USING btree (rule_id);
    """)
    
    op.execute("""
CREATE TABLE rule_executions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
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
    """)
    
    op.execute("""
CREATE INDEX ix_rule_executions_batch_id ON public.rule_executions USING btree (batch_id);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_executions_dataset_version_id ON public.rule_executions USING btree (dataset_version_id);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_executions_execution_status ON public.rule_executions USING btree (execution_status);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_executions_execution_timestamp ON public.rule_executions USING btree (execution_timestamp);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_executions_rule_id ON public.rule_executions USING btree (rule_id);
    """)
    
    op.execute("""
CREATE TABLE rule_execution_details (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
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
    """)
    
    op.execute("""
CREATE INDEX ix_rule_execution_details_execution_id ON public.rule_execution_details USING btree (execution_id);
    """)
    
    op.execute("""
CREATE INDEX ix_rule_execution_details_record_id ON public.rule_execution_details USING btree (record_id);
    """)
    
    op.execute("""
CREATE TABLE project_rules (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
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
    """)
    
    op.execute("""
CREATE INDEX ix_project_rules_is_enabled ON public.project_rules USING btree (is_enabled);
    """)
    
    op.execute("""
CREATE INDEX ix_project_rules_project_id ON public.project_rules USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX ix_project_rules_rule_id ON public.project_rules USING btree (rule_id);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX ix_issues_dataset_id ON public.issues USING btree (dataset_id);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_project_id ON public.issues USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_assigned_to ON public.issues USING btree (assigned_to);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_created_at ON public.issues USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_issue_assigned ON public.issues USING btree (assigned_to, status);
    """)
    
    op.execute("""
CREATE INDEX idx_issue_auto_generated ON public.issues USING btree (is_auto_generated);
    """)
    
    op.execute("""
CREATE INDEX idx_issue_created ON public.issues USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_issue_dataset_type ON public.issues USING btree (dataset_id, issue_type);
    """)
    
    op.execute("""
CREATE INDEX idx_issue_number ON public.issues USING btree (issue_number);
    """)
    
    op.execute("""
CREATE INDEX idx_issue_project_status ON public.issues USING btree (project_id, status);
    """)
    
    op.execute("""
CREATE INDEX idx_issue_severity_status ON public.issues USING btree (severity, status);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_batch_id ON public.issues USING btree (batch_id);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_is_auto_generated ON public.issues USING btree (is_auto_generated);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_issues_issue_number ON public.issues USING btree (issue_number);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_issue_type ON public.issues USING btree (issue_type);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_parent_issue_id ON public.issues USING btree (parent_issue_id);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_raised_by ON public.issues USING btree (raised_by);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_rule_id ON public.issues USING btree (rule_id);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_severity ON public.issues USING btree (severity);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_source ON public.issues USING btree (source);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_status ON public.issues USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX ix_issues_wave_id ON public.issues USING btree (wave_id);
    """)
    
    op.execute("""
CREATE TABLE issue_comments (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_comment_issue_created ON public.issue_comments USING btree (issue_id, created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_comment_type ON public.issue_comments USING btree (comment_type);
    """)
    
    op.execute("""
CREATE INDEX ix_issue_comments_created_at ON public.issue_comments USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_issue_comments_created_by ON public.issue_comments USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_issue_comments_issue_id ON public.issue_comments USING btree (issue_id);
    """)
    
    op.execute("""
CREATE INDEX ix_issue_comments_parent_comment_id ON public.issue_comments USING btree (parent_comment_id);
    """)
    
    op.execute("""
CREATE TABLE issue_history (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_history_field ON public.issue_history USING btree (field_name);
    """)
    
    op.execute("""
CREATE INDEX idx_history_issue_time ON public.issue_history USING btree (issue_id, changed_at);
    """)
    
    op.execute("""
CREATE INDEX idx_history_user ON public.issue_history USING btree (changed_by);
    """)
    
    op.execute("""
CREATE INDEX ix_issue_history_changed_at ON public.issue_history USING btree (changed_at);
    """)
    
    op.execute("""
CREATE INDEX ix_issue_history_changed_by ON public.issue_history USING btree (changed_by);
    """)
    
    op.execute("""
CREATE INDEX ix_issue_history_issue_id ON public.issue_history USING btree (issue_id);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_issue_id ON public.decisions USING btree (issue_id);
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_project_id ON public.decisions USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_created_at ON public.decisions USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_decision_number ON public.decisions USING btree (decision_number);
    """)
    
    op.execute("""
CREATE INDEX idx_decision_project_status ON public.decisions USING btree (project_id, status);
    """)
    
    op.execute("""
CREATE INDEX idx_decision_proposed ON public.decisions USING btree (proposed_by, proposed_at);
    """)
    
    op.execute("""
CREATE INDEX idx_decision_type_impact ON public.decisions USING btree (decision_type, impact);
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_dataset_id ON public.decisions USING btree (dataset_id);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_decisions_decision_number ON public.decisions USING btree (decision_number);
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_decision_type ON public.decisions USING btree (decision_type);
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_impact ON public.decisions USING btree (impact);
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_proposed_by ON public.decisions USING btree (proposed_by);
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_status ON public.decisions USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX ix_decisions_wave_id ON public.decisions USING btree (wave_id);
    """)
    
    op.execute("""
CREATE TABLE decision_comments (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_decision_comment_created ON public.decision_comments USING btree (decision_id, created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_decision_comments_created_at ON public.decision_comments USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_decision_comments_created_by ON public.decision_comments USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_decision_comments_decision_id ON public.decision_comments USING btree (decision_id);
    """)
    
    op.execute("""
CREATE INDEX ix_decision_comments_parent_comment_id ON public.decision_comments USING btree (parent_comment_id);
    """)
    
    op.execute("""
CREATE TABLE decision_history (
    id uuid PRIMARY KEY,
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
    """)
    
    op.execute("""
CREATE INDEX idx_decision_history_time ON public.decision_history USING btree (decision_id, changed_at);
    """)
    
    op.execute("""
CREATE INDEX ix_decision_history_changed_at ON public.decision_history USING btree (changed_at);
    """)
    
    op.execute("""
CREATE INDEX ix_decision_history_changed_by ON public.decision_history USING btree (changed_by);
    """)
    
    op.execute("""
CREATE INDEX ix_decision_history_decision_id ON public.decision_history USING btree (decision_id);
    """)
    
    op.execute("""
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
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    meta_data jsonb
);
    """)
    
    op.execute("""
CREATE INDEX idx_audit_logs_user ON public.audit_logs USING btree (user_id);
    """)
    
    op.execute("""
CREATE INDEX idx_audit_logs_created ON public.audit_logs USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_audit_logs_event_type ON public.audit_logs USING btree (event_type);
    """)
    
    op.execute("""
CREATE INDEX ix_audit_logs_user_id ON public.audit_logs USING btree (user_id);
    """)
    
    op.execute("""
CREATE INDEX ix_audit_logs_created_at ON public.audit_logs USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_audit_logs_type ON public.audit_logs USING btree (event_type);
    """)
    
    op.execute("""
CREATE INDEX ix_audit_logs_entity_id ON public.audit_logs USING btree (entity_id);
    """)
    
    op.execute("""
CREATE INDEX idx_audit_logs_entity ON public.audit_logs USING btree (entity_type, entity_id);
    """)
    
    op.execute("""
CREATE INDEX ix_audit_logs_updated_at ON public.audit_logs USING btree (updated_at);
    """)
    
    print("✅ Rules Engine and Governance created successfully")
    print(f"   Tables: 17")
    print(f"   ENUMs: 0")


def downgrade():
    """Drop rules engine and governance"""
    
    op.execute("DROP TABLE IF EXISTS audit_logs CASCADE")
    op.execute("DROP TABLE IF EXISTS decision_history CASCADE")
    op.execute("DROP TABLE IF EXISTS decision_comments CASCADE")
    op.execute("DROP TABLE IF EXISTS decisions CASCADE")
    op.execute("DROP TABLE IF EXISTS issue_history CASCADE")
    op.execute("DROP TABLE IF EXISTS issue_comments CASCADE")
    op.execute("DROP TABLE IF EXISTS issues CASCADE")
    op.execute("DROP TABLE IF EXISTS project_rules CASCADE")
    op.execute("DROP TABLE IF EXISTS rule_execution_details CASCADE")
    op.execute("DROP TABLE IF EXISTS rule_executions CASCADE")
    op.execute("DROP TABLE IF EXISTS rule_dependencies CASCADE")
    op.execute("DROP TABLE IF EXISTS ruleset_rules CASCADE")
    op.execute("DROP TABLE IF EXISTS rulesets CASCADE")
    op.execute("DROP TABLE IF EXISTS rules CASCADE")
    op.execute("DROP TABLE IF EXISTS rule_templates CASCADE")
    op.execute("DROP TABLE IF EXISTS rule_scopes CASCADE")
    op.execute("DROP TABLE IF EXISTS rule_categories CASCADE")
