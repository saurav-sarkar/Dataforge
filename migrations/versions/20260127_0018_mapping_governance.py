"""
Phase 3 Enhanced: Mapping Governance - Versioning, Approvals, Tags, Environments

This migration adds:
1. deployment_environments - Track deployment environments (DEV, SIT, UAT, PROD, etc.)
2. mapping_versions - Version history for source_to_load_mappings
3. mapping_approvals - Approval workflow with role-based sign-offs
4. mapping_approval_rules - Configure which roles approve which entity types
5. mapping_tags - Flexible tagging system (system + custom tags)
6. mapping_environment_deployments - Track which versions are deployed where
7. mapping_changelogs - Detailed change tracking between versions

Also adds project attribute columns to source_to_load_mappings:
- entity_type_id, erp_module_id, operating_company_id

Revision ID: 20260127_0018_mapping_governance
Revises: 20260126_0017_source_tables  (table_registry_ddl_validation)
Create Date: 2026-01-27
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers
revision = '20260127_0018_mapping_governance'
down_revision = '20260126_0017_source_tables'
branch_labels = None
depends_on = None


def upgrade():
    # =========================================================================
    # 1. DEPLOYMENT ENVIRONMENTS TABLE
    # =========================================================================
    op.create_table(
        'deployment_environments',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id'), nullable=False),
        
        # Environment identification
        sa.Column('environment_code', sa.String(50), nullable=False),  # DEV1, SIT, UAT, PREPROD, PROD
        sa.Column('environment_name', sa.String(200), nullable=False),
        sa.Column('environment_type', sa.String(50), nullable=False),  # development, testing, staging, production
        sa.Column('description', sa.Text, nullable=True),
        
        # Environment details
        sa.Column('oracle_pod_url', sa.String(500), nullable=True),
        sa.Column('oracle_instance_name', sa.String(200), nullable=True),
        sa.Column('connection_config', JSONB, nullable=True),  # encrypted connection details
        
        # Ordering and status
        sa.Column('sequence_order', sa.Integer, nullable=False, server_default='0'),
        sa.Column('is_production', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('requires_approval', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        
        # Audit
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        
        # Constraints
        sa.UniqueConstraint('project_id', 'environment_code', name='uq_deployment_env_project_code'),
    )
    
    op.create_index('ix_deployment_env_project', 'deployment_environments', ['project_id'])
    op.create_index('ix_deployment_env_type', 'deployment_environments', ['environment_type'])
    
    # =========================================================================
    # 2. ADD PROJECT ATTRIBUTES TO SOURCE_TO_LOAD_MAPPINGS
    # =========================================================================
    op.add_column('source_to_load_mappings', 
        sa.Column('entity_type_id', UUID(as_uuid=True), sa.ForeignKey('entity_types.id'), nullable=True))
    op.add_column('source_to_load_mappings',
        sa.Column('erp_module_id', UUID(as_uuid=True), sa.ForeignKey('erp_modules.id'), nullable=True))
    op.add_column('source_to_load_mappings',
        sa.Column('operating_company_id', UUID(as_uuid=True), sa.ForeignKey('operating_companies.id'), nullable=True))
    
    # Current version tracking
    op.add_column('source_to_load_mappings',
        sa.Column('current_version_id', UUID(as_uuid=True), nullable=True))
    op.add_column('source_to_load_mappings',
        sa.Column('current_version_number', sa.Integer, nullable=False, server_default='1'))
    
    # Approval workflow configuration
    op.add_column('source_to_load_mappings',
        sa.Column('approval_workflow_id', UUID(as_uuid=True), nullable=True))
    op.add_column('source_to_load_mappings',
        sa.Column('requires_approval', sa.Boolean, nullable=False, server_default='true'))
    
    # Indexes for new columns
    op.create_index('ix_mapping_entity_type', 'source_to_load_mappings', ['entity_type_id'])
    op.create_index('ix_mapping_erp_module', 'source_to_load_mappings', ['erp_module_id'])
    op.create_index('ix_mapping_opco', 'source_to_load_mappings', ['operating_company_id'])
    
    # =========================================================================
    # 3. MAPPING VERSIONS TABLE
    # =========================================================================
    op.create_table(
        'mapping_versions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('mapping_id', UUID(as_uuid=True), sa.ForeignKey('source_to_load_mappings.id', ondelete='CASCADE'), nullable=False),
        
        # Version identification
        sa.Column('version_number', sa.Integer, nullable=False),
        sa.Column('version_label', sa.String(100), nullable=True),  # "v1.0", "v1.1-hotfix", "v2.0-UAT"
        sa.Column('version_description', sa.Text, nullable=True),
        
        # Snapshot of mapping at this version
        sa.Column('field_mappings_snapshot', JSONB, nullable=False),  # Complete field mappings frozen
        sa.Column('transform_rules_snapshot', JSONB, nullable=True),
        sa.Column('validation_rules_snapshot', JSONB, nullable=True),
        sa.Column('mapping_config_snapshot', JSONB, nullable=True),  # Other config at time of baseline
        
        # Baseline status
        sa.Column('baseline_status', sa.String(50), nullable=False, server_default='draft'),
        # Values: draft, pending_approval, approved, baselined, superseded, rejected
        
        # Baseline details
        sa.Column('baselined_at', sa.DateTime, nullable=True),
        sa.Column('baselined_by', sa.String(100), nullable=True),
        sa.Column('baseline_reason', sa.Text, nullable=True),
        sa.Column('is_forced_baseline', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('forced_baseline_approver', sa.String(100), nullable=True),
        
        # Change tracking
        sa.Column('changes_from_previous', JSONB, nullable=True),  # Diff from previous version
        sa.Column('change_summary', sa.Text, nullable=True),
        sa.Column('breaking_changes', sa.Boolean, nullable=False, server_default='false'),
        
        # Statistics at baseline time
        sa.Column('mapped_field_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('total_field_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('mapping_percentage', sa.Integer, nullable=False, server_default='0'),
        
        # Status tracking
        sa.Column('is_latest', sa.Boolean, nullable=False, server_default='true'),
        
        # Audit
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        
        # Constraints
        sa.UniqueConstraint('mapping_id', 'version_number', name='uq_mapping_version_number'),
    )
    
    op.create_index('ix_mapping_version_mapping', 'mapping_versions', ['mapping_id'])
    op.create_index('ix_mapping_version_status', 'mapping_versions', ['baseline_status'])
    op.create_index('ix_mapping_version_latest', 'mapping_versions', ['mapping_id', 'is_latest'])
    
    # Add FK from source_to_load_mappings to current_version
    op.create_foreign_key(
        'fk_mapping_current_version',
        'source_to_load_mappings', 'mapping_versions',
        ['current_version_id'], ['id'],
        ondelete='SET NULL'
    )
    
    # =========================================================================
    # 4. MAPPING APPROVAL RULES TABLE
    # =========================================================================
    op.create_table(
        'mapping_approval_rules',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id'), nullable=True),  # NULL = global rule
        
        # Rule identification
        sa.Column('rule_name', sa.String(200), nullable=False),
        sa.Column('rule_code', sa.String(100), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        
        # Scope - what this rule applies to
        sa.Column('entity_type_id', UUID(as_uuid=True), sa.ForeignKey('entity_types.id'), nullable=True),
        sa.Column('erp_module_id', UUID(as_uuid=True), sa.ForeignKey('erp_modules.id'), nullable=True),
        sa.Column('operating_company_id', UUID(as_uuid=True), sa.ForeignKey('operating_companies.id'), nullable=True),
        sa.Column('applies_to_all', sa.Boolean, nullable=False, server_default='false'),  # Catch-all rule
        
        # Required approvals (ordered)
        sa.Column('approval_sequence', JSONB, nullable=False),
        # Structure: [
        #   {"step": 1, "role_code": "TECH_LEAD", "approval_type": "technical", "required": true},
        #   {"step": 2, "role_code": "FUNC_OWNER", "approval_type": "functional", "required": true},
        #   {"step": 3, "role_code": "DC_LEAD", "approval_type": "final", "required": false}
        # ]
        
        # Rule settings
        sa.Column('min_approvals_required', sa.Integer, nullable=False, server_default='1'),
        sa.Column('allow_self_approval', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('require_sequential', sa.Boolean, nullable=False, server_default='true'),  # Must follow step order
        sa.Column('auto_approve_on_all', sa.Boolean, nullable=False, server_default='true'),  # Auto-complete when all approve
        
        # Timeout settings
        sa.Column('approval_timeout_hours', sa.Integer, nullable=True),
        sa.Column('escalation_role_code', sa.String(50), nullable=True),
        
        # Priority (higher = checked first)
        sa.Column('priority', sa.Integer, nullable=False, server_default='0'),
        
        # Status
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        
        # Audit
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        
        # Constraints
        sa.UniqueConstraint('project_id', 'rule_code', name='uq_approval_rule_project_code'),
    )
    
    op.create_index('ix_approval_rule_project', 'mapping_approval_rules', ['project_id'])
    op.create_index('ix_approval_rule_entity', 'mapping_approval_rules', ['entity_type_id'])
    op.create_index('ix_approval_rule_module', 'mapping_approval_rules', ['erp_module_id'])
    op.create_index('ix_approval_rule_priority', 'mapping_approval_rules', ['priority', 'is_active'])
    
    # =========================================================================
    # 5. MAPPING APPROVALS TABLE
    # =========================================================================
    op.create_table(
        'mapping_approvals',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('mapping_id', UUID(as_uuid=True), sa.ForeignKey('source_to_load_mappings.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version_id', UUID(as_uuid=True), sa.ForeignKey('mapping_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('rule_id', UUID(as_uuid=True), sa.ForeignKey('mapping_approval_rules.id'), nullable=True),
        
        # Approval step
        sa.Column('step_number', sa.Integer, nullable=False),
        sa.Column('approval_type', sa.String(50), nullable=False),  # technical, functional, governance, final
        
        # Required role
        sa.Column('required_role_code', sa.String(50), nullable=False),
        sa.Column('required_role_id', UUID(as_uuid=True), sa.ForeignKey('roles.id'), nullable=True),
        
        # Approver
        sa.Column('approver_user_id', UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('approver_username', sa.String(100), nullable=True),
        sa.Column('approver_role_code', sa.String(50), nullable=True),  # Actual role used
        
        # Status
        sa.Column('approval_status', sa.String(50), nullable=False, server_default='pending'),
        # Values: pending, approved, rejected, skipped, expired
        
        # Decision details
        sa.Column('decision_at', sa.DateTime, nullable=True),
        sa.Column('decision_notes', sa.Text, nullable=True),
        sa.Column('rejection_reason', sa.Text, nullable=True),
        
        # Delegation
        sa.Column('delegated_from_user_id', UUID(as_uuid=True), nullable=True),
        sa.Column('is_delegated', sa.Boolean, nullable=False, server_default='false'),
        
        # Timeout
        sa.Column('due_at', sa.DateTime, nullable=True),
        sa.Column('reminder_sent_at', sa.DateTime, nullable=True),
        sa.Column('escalated_at', sa.DateTime, nullable=True),
        
        # Audit
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        
        # Constraints
        sa.UniqueConstraint('version_id', 'step_number', name='uq_approval_version_step'),
    )
    
    op.create_index('ix_approval_mapping', 'mapping_approvals', ['mapping_id'])
    op.create_index('ix_approval_version', 'mapping_approvals', ['version_id'])
    op.create_index('ix_approval_status', 'mapping_approvals', ['approval_status'])
    op.create_index('ix_approval_approver', 'mapping_approvals', ['approver_user_id'])
    op.create_index('ix_approval_pending', 'mapping_approvals', ['approval_status', 'required_role_code'])
    
    # =========================================================================
    # 6. MAPPING TAGS TABLE
    # =========================================================================
    op.create_table(
        'mapping_tags',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('mapping_id', UUID(as_uuid=True), sa.ForeignKey('source_to_load_mappings.id', ondelete='CASCADE'), nullable=False),
        
        # Tag identification
        sa.Column('tag_key', sa.String(100), nullable=False),
        sa.Column('tag_value', sa.String(500), nullable=True),
        sa.Column('tag_type', sa.String(50), nullable=False, server_default='custom'),
        # Values: system (entity_type, erp_module, opco), custom, metadata
        
        # For system tags, reference the actual entity
        sa.Column('reference_id', UUID(as_uuid=True), nullable=True),
        sa.Column('reference_type', sa.String(50), nullable=True),  # entity_type, erp_module, operating_company
        
        # Audit
        sa.Column('created_by', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        
        # Constraints
        sa.UniqueConstraint('mapping_id', 'tag_key', 'tag_value', name='uq_mapping_tag'),
    )
    
    op.create_index('ix_mapping_tag_mapping', 'mapping_tags', ['mapping_id'])
    op.create_index('ix_mapping_tag_key', 'mapping_tags', ['tag_key'])
    op.create_index('ix_mapping_tag_type', 'mapping_tags', ['tag_type'])
    op.create_index('ix_mapping_tag_key_value', 'mapping_tags', ['tag_key', 'tag_value'])
    
    # =========================================================================
    # 7. MAPPING ENVIRONMENT DEPLOYMENTS TABLE
    # =========================================================================
    op.create_table(
        'mapping_environment_deployments',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('mapping_id', UUID(as_uuid=True), sa.ForeignKey('source_to_load_mappings.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version_id', UUID(as_uuid=True), sa.ForeignKey('mapping_versions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('environment_id', UUID(as_uuid=True), sa.ForeignKey('deployment_environments.id'), nullable=False),
        
        # Deployment status
        sa.Column('deployment_status', sa.String(50), nullable=False, server_default='pending'),
        # Values: pending, deploying, active, inactive, failed, rolled_back
        
        # Deployment details
        sa.Column('deployed_at', sa.DateTime, nullable=True),
        sa.Column('deployed_by', sa.String(100), nullable=True),
        sa.Column('deployment_notes', sa.Text, nullable=True),
        
        # Activation
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('activated_at', sa.DateTime, nullable=True),
        sa.Column('deactivated_at', sa.DateTime, nullable=True),
        
        # Rollback tracking
        sa.Column('previous_version_id', UUID(as_uuid=True), nullable=True),
        sa.Column('rollback_reason', sa.Text, nullable=True),
        
        # Audit
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        
        # Constraints - only one active version per mapping per environment
    
        sa.Index('uq_active_deployment_per_env', 
            'mapping_id', 'environment_id',
            unique=True,
            postgresql_where=sa.text("is_active = true")
        ),
    )
    op.create_index('ix_env_deploy_mapping', 'mapping_environment_deployments', ['mapping_id'])
    op.create_index('ix_env_deploy_version', 'mapping_environment_deployments', ['version_id'])
    op.create_index('ix_env_deploy_env', 'mapping_environment_deployments', ['environment_id'])
    op.create_index('ix_env_deploy_active', 'mapping_environment_deployments', ['mapping_id', 'environment_id', 'is_active'])
    
    # =========================================================================
    # 8. MAPPING CHANGELOGS TABLE
    # =========================================================================
    op.create_table(
        'mapping_changelogs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('mapping_id', UUID(as_uuid=True), sa.ForeignKey('source_to_load_mappings.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version_id', UUID(as_uuid=True), sa.ForeignKey('mapping_versions.id', ondelete='CASCADE'), nullable=True),
        
        # Change identification
        sa.Column('change_type', sa.String(50), nullable=False),
        # Values: field_added, field_removed, field_modified, transform_changed, 
        #         config_changed, status_changed, approval_action, deployment, rollback
        
        # Change details
        sa.Column('change_category', sa.String(50), nullable=True),  # field_mapping, validation, workflow, deployment
        sa.Column('field_name', sa.String(200), nullable=True),  # If field-specific change
        
        # Before/After
        sa.Column('previous_value', JSONB, nullable=True),
        sa.Column('new_value', JSONB, nullable=True),
        sa.Column('change_description', sa.Text, nullable=True),
        
        # Context
        sa.Column('from_version_number', sa.Integer, nullable=True),
        sa.Column('to_version_number', sa.Integer, nullable=True),
        
        # Impact assessment
        sa.Column('is_breaking_change', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('impact_level', sa.String(20), nullable=True),  # low, medium, high, critical
        
        # Audit
        sa.Column('changed_by', sa.String(100), nullable=True),
        sa.Column('changed_at', sa.DateTime, nullable=False, server_default=sa.text('NOW()')),
        sa.Column('change_reason', sa.Text, nullable=True),
    )
    
    op.create_index('ix_changelog_mapping', 'mapping_changelogs', ['mapping_id'])
    op.create_index('ix_changelog_version', 'mapping_changelogs', ['version_id'])
    op.create_index('ix_changelog_type', 'mapping_changelogs', ['change_type'])
    op.create_index('ix_changelog_time', 'mapping_changelogs', ['changed_at'])
    
    # =========================================================================
    # 9. SEED DEFAULT APPROVAL RULES
    # =========================================================================
    op.execute("""
        INSERT INTO mapping_approval_rules (
            id, project_id, rule_name, rule_code, description,
            applies_to_all, approval_sequence, min_approvals_required,
            allow_self_approval, require_sequential, priority, is_active,
            created_by, created_at, updated_at
        ) VALUES 
        -- Default rule for all mappings (lowest priority, catch-all)
        (
            gen_random_uuid(),
            NULL,  -- Global rule
            'Default Mapping Approval',
            'DEFAULT_MAPPING_APPROVAL',
            'Default approval workflow for all mappings requiring technical and functional sign-off',
            true,
            '[
                {"step": 1, "role_code": "TECH_LEAD", "approval_type": "technical", "required": true, "description": "Technical validation"},
                {"step": 2, "role_code": "FUNC_OWNER", "approval_type": "functional", "required": true, "description": "Functional validation"},
                {"step": 3, "role_code": "DC_LEAD", "approval_type": "final", "required": false, "description": "Final sign-off (optional)"}
            ]'::jsonb,
            2,
            false,
            true,
            0,  -- Lowest priority
            true,
            'system',
            NOW(),
            NOW()
        ),
        -- Finance-specific rule (higher priority)
        (
            gen_random_uuid(),
            NULL,
            'Finance Mapping Approval',
            'FINANCE_MAPPING_APPROVAL',
            'Enhanced approval for finance-related mappings (GL, AP, AR, FA)',
            false,
            '[
                {"step": 1, "role_code": "TECH_LEAD", "approval_type": "technical", "required": true, "description": "Technical validation"},
                {"step": 2, "role_code": "FUNC_OWNER", "approval_type": "functional", "required": true, "description": "Functional validation"},
                {"step": 3, "role_code": "FIN_OWNER", "approval_type": "financial", "required": true, "description": "Finance sign-off"},
                {"step": 4, "role_code": "DC_LEAD", "approval_type": "final", "required": true, "description": "Final sign-off"}
            ]'::jsonb,
            3,
            false,
            true,
            10,  -- Higher priority
            true,
            'system',
            NOW(),
            NOW()
        )
        ON CONFLICT DO NOTHING;
    """)


def downgrade():
    # Drop tables in reverse order
    op.drop_table('mapping_changelogs')
    op.drop_table('mapping_environment_deployments')
    op.drop_table('mapping_tags')
    op.drop_table('mapping_approvals')
    op.drop_table('mapping_approval_rules')
    
    # Remove FK before dropping mapping_versions
    op.drop_constraint('fk_mapping_current_version', 'source_to_load_mappings', type_='foreignkey')
    
    op.drop_table('mapping_versions')
    op.drop_table('deployment_environments')
    
    # Remove added columns from source_to_load_mappings
    op.drop_index('ix_mapping_opco', 'source_to_load_mappings')
    op.drop_index('ix_mapping_erp_module', 'source_to_load_mappings')
    op.drop_index('ix_mapping_entity_type', 'source_to_load_mappings')
    
    op.drop_column('source_to_load_mappings', 'requires_approval')
    op.drop_column('source_to_load_mappings', 'approval_workflow_id')
    op.drop_column('source_to_load_mappings', 'current_version_number')
    op.drop_column('source_to_load_mappings', 'current_version_id')
    op.drop_column('source_to_load_mappings', 'operating_company_id')
    op.drop_column('source_to_load_mappings', 'erp_module_id')
    op.drop_column('source_to_load_mappings', 'entity_type_id')
