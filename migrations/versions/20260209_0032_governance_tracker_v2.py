"""Governance Tracker v2 - Task management tables, metadata dimensions, enums

Creates:
- tasks table (full task tracking with sub-tasks, completion %)
- task_comments table (threaded comments on tasks)
- task_history table (audit trail for task changes)
- task_dependencies table (task blocking/dependency relationships)
- governance_item_links table (cross-linking between items)
- governance_labels table (project-scoped labels)
- governance_item_labels table (label assignments)
- sla_configurations table
- governance_saved_filters table (user-saved filter presets)
- New enums: taskstatus, tasktype, governanceitemtype, dependencytype, linktype, labelcategory

Alters:
- issues table: adds operating_company_id, erp_system_id, erp_module_id, entity_type_id, sub_entity_type_id
- decisions table: adds operating_company_id, erp_system_id, erp_module_id, entity_type_id, sub_entity_type_id, due_date

Revision ID: 20260209_0032_governance_tracker_v2
Revises: 20260208_0031_add_project_id_to_oracle_endpoints_and_configs
Create Date: 2026-02-09
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers
revision = '20260209_0032_governance_tracker_v2'
down_revision = '20260208_0031_add_project_id_to_oracle_endpoints_and_configs'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ========================================================================
    # Create new enums via raw SQL (IF NOT EXISTS prevents DuplicateObject)
    # ========================================================================
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'taskstatus') THEN
                CREATE TYPE taskstatus AS ENUM (
                    'todo', 'in_progress', 'on_hold', 'blocked', 'in_review', 'done', 'cancelled'
                );
            END IF;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'tasktype') THEN
                CREATE TYPE tasktype AS ENUM (
                    'data_mapping', 'data_validation', 'data_cleansing', 'configuration',
                    'testing', 'documentation', 'review', 'approval', 'deployment', 'other'
                );
            END IF;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'governanceitemtype') THEN
                CREATE TYPE governanceitemtype AS ENUM ('issue', 'decision', 'task');
            END IF;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'dependencytype') THEN
                CREATE TYPE dependencytype AS ENUM (
                    'finish_to_start', 'start_to_start', 'finish_to_finish'
                );
            END IF;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'linktype') THEN
                CREATE TYPE linktype AS ENUM (
                    'related', 'blocks', 'caused_by', 'implements', 'derived_from', 'duplicate', 'transferred'
                );
            END IF;
        END $$;
    """)

    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'labelcategory') THEN
                CREATE TYPE labelcategory AS ENUM (
                    'priority', 'status', 'area', 'workflow', 'custom'
                );
            END IF;
        END $$;
    """)

    # ========================================================================
    # Fix stale enums from _0000 migration (values don't match current models)
    # Tables are empty on clean build, safe to recreate.
    # Pattern: ALTER col→VARCHAR, DROP TYPE, CREATE TYPE, ALTER col back
    # ========================================================================

    # -- commenttype: old=('clarification','justification','review','approval','rejection')
    #    new=('comment','resolution','status_change','assignment','system')
    op.execute("ALTER TABLE issue_comments ALTER COLUMN comment_type TYPE VARCHAR(50)")
    op.execute("ALTER TABLE decision_comments ALTER COLUMN comment_type TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS commenttype")
    op.execute("""
        CREATE TYPE commenttype AS ENUM (
            'comment', 'resolution', 'status_change', 'assignment', 'system'
        )
    """)
    op.execute("ALTER TABLE issue_comments ALTER COLUMN comment_type TYPE commenttype USING comment_type::commenttype")
    op.execute("ALTER TABLE decision_comments ALTER COLUMN comment_type TYPE commenttype USING comment_type::commenttype")

    # -- issuetype: old=('data_quality','mapping','transformation','technical','business')
    #    new=add validation, business_rule, reconciliation, performance, security, other
    op.execute("ALTER TABLE issues ALTER COLUMN issue_type TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS issuetype")
    op.execute("""
        CREATE TYPE issuetype AS ENUM (
            'data_quality', 'validation', 'transformation', 'business_rule', 'technical',
            'mapping', 'reconciliation', 'performance', 'security', 'other'
        )
    """)
    op.execute("ALTER TABLE issues ALTER COLUMN issue_type TYPE issuetype USING issue_type::issuetype")

    # -- issueseverity: old=('low','medium','high','critical') → add 'info'
    op.execute("ALTER TABLE issues ALTER COLUMN severity TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS issueseverity")
    op.execute("""
        CREATE TYPE issueseverity AS ENUM ('critical', 'high', 'medium', 'low', 'info')
    """)
    op.execute("ALTER TABLE issues ALTER COLUMN severity TYPE issueseverity USING severity::issueseverity")

    # -- issuestatus: old=('open','in_progress','resolved','closed','deferred') → add pending_review, reopened
    op.execute("ALTER TABLE issues ALTER COLUMN status TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS issuestatus")
    op.execute("""
        CREATE TYPE issuestatus AS ENUM (
            'open', 'in_progress', 'pending_review', 'resolved', 'closed', 'deferred', 'reopened'
        )
    """)
    op.execute("ALTER TABLE issues ALTER COLUMN status TYPE issuestatus USING status::issuestatus")

    # -- issuesource: old=('validation','profiling','transformation','load','manual')
    #    new=completely different values
    op.execute("ALTER TABLE issues ALTER COLUMN source TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS issuesource")
    op.execute("""
        CREATE TYPE issuesource AS ENUM (
            'manual', 'auto_validation', 'auto_rule', 'auto_profiling',
            'auto_reconciliation', 'integration', 'monitoring'
        )
    """)
    op.execute("ALTER TABLE issues ALTER COLUMN source TYPE issuesource USING source::issuesource")

    # ========================================================================
    # Reference pre-existing enum types (create_type=False prevents re-creation)
    # Using postgresql.ENUM for reliable behavior in create_table
    # ========================================================================
    from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM

    tasktype_col = PG_ENUM(
        'data_mapping', 'data_validation', 'data_cleansing', 'configuration',
        'testing', 'documentation', 'review', 'approval', 'deployment', 'other',
        name='tasktype', create_type=False
    )
    taskstatus_col = PG_ENUM(
        'todo', 'in_progress', 'on_hold', 'blocked', 'in_review', 'done', 'cancelled',
        name='taskstatus', create_type=False
    )
    govitemtype_col = PG_ENUM(
        'issue', 'decision', 'task',
        name='governanceitemtype', create_type=False
    )
    deptype_col = PG_ENUM(
        'finish_to_start', 'start_to_start', 'finish_to_finish',
        name='dependencytype', create_type=False
    )
    linktype_col = PG_ENUM(
        'related', 'blocks', 'caused_by', 'implements', 'derived_from', 'duplicate', 'transferred',
        name='linktype', create_type=False
    )
    labelcat_col = PG_ENUM(
        'priority', 'status', 'area', 'workflow', 'custom',
        name='labelcategory', create_type=False
    )
    commenttype_col = PG_ENUM(
        'comment', 'resolution', 'status_change', 'assignment', 'system',
        name='commenttype', create_type=False
    )

    # ========================================================================
    # CREATE TABLE: tasks
    # ========================================================================
    op.create_table(
        'tasks',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('task_number', sa.String(50), unique=True, nullable=False),
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('wave_id', UUID(as_uuid=True), sa.ForeignKey('waves.id', ondelete='SET NULL'), nullable=True),
        sa.Column('operating_company_id', UUID(as_uuid=True), sa.ForeignKey('operating_companies.id', ondelete='SET NULL'), nullable=True),
        sa.Column('erp_system_id', UUID(as_uuid=True), sa.ForeignKey('erp_systems.id', ondelete='SET NULL'), nullable=True),
        sa.Column('erp_module_id', UUID(as_uuid=True), sa.ForeignKey('erp_modules.id', ondelete='SET NULL'), nullable=True),
        sa.Column('entity_type_id', UUID(as_uuid=True), sa.ForeignKey('entity_types.id', ondelete='SET NULL'), nullable=True),
        sa.Column('sub_entity_type_id', UUID(as_uuid=True), sa.ForeignKey('entity_types.id', ondelete='SET NULL'), nullable=True),
        sa.Column('parent_task_id', UUID(as_uuid=True), sa.ForeignKey('tasks.id', ondelete='SET NULL'), nullable=True),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('description', sa.Text, nullable=False),
        sa.Column('task_type', tasktype_col, nullable=False),
        sa.Column('status', taskstatus_col, nullable=False, server_default='todo'),
        sa.Column('priority', sa.Integer, nullable=False, server_default='3'),
        sa.Column('source_type', govitemtype_col, nullable=True),
        sa.Column('source_id', UUID(as_uuid=True), nullable=True),
        sa.Column('assigned_to', sa.String(100), nullable=True),
        sa.Column('assigned_at', sa.DateTime, nullable=True),
        sa.Column('due_date', sa.DateTime, nullable=True),
        sa.Column('estimated_hours', sa.Integer, nullable=True),
        sa.Column('actual_hours', sa.Integer, nullable=True),
        sa.Column('completion_pct', sa.Integer, nullable=False, server_default='0'),
        sa.Column('tags', JSONB, nullable=True),
        sa.Column('watchers', JSONB, nullable=True),
        sa.Column('attachments', JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('created_by', sa.String(100), nullable=False),
        sa.Column('updated_by', sa.String(100), nullable=False),
        sa.Column('is_deleted', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('deleted_at', sa.DateTime, nullable=True),
        sa.Column('deleted_by', sa.String(100), nullable=True),
    )

    op.create_index('idx_task_number', 'tasks', ['task_number'])
    op.create_index('idx_task_project_id', 'tasks', ['project_id'])
    op.create_index('idx_task_project_status', 'tasks', ['project_id', 'status'])
    op.create_index('idx_task_wave_id', 'tasks', ['wave_id'])
    op.create_index('idx_task_assigned_status', 'tasks', ['assigned_to', 'status'])
    op.create_index('idx_task_created', 'tasks', ['created_at'])
    op.create_index('idx_task_parent', 'tasks', ['parent_task_id'])
    op.create_index('idx_task_source', 'tasks', ['source_type', 'source_id'])

    # ========================================================================
    # CREATE TABLE: task_comments
    # ========================================================================
    op.create_table(
        'task_comments',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('task_id', UUID(as_uuid=True), sa.ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False),
        sa.Column('parent_comment_id', UUID(as_uuid=True), sa.ForeignKey('task_comments.id', ondelete='CASCADE'), nullable=True),
        sa.Column('comment_type', commenttype_col, nullable=False, server_default='comment'),
        sa.Column('comment_text', sa.Text, nullable=False),
        sa.Column('mentions', JSONB, nullable=True),
        sa.Column('old_status', sa.String(50), nullable=True),
        sa.Column('new_status', sa.String(50), nullable=True),
        sa.Column('attachments', JSONB, nullable=True),
        sa.Column('created_by', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('is_deleted', sa.Boolean, nullable=False, server_default='false'),
    )

    op.create_index('idx_task_comment_task_created', 'task_comments', ['task_id', 'created_at'])
    op.create_index('idx_task_comment_parent', 'task_comments', ['parent_comment_id'])

    # ========================================================================
    # CREATE TABLE: task_history
    # ========================================================================
    op.create_table(
        'task_history',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('task_id', UUID(as_uuid=True), sa.ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False),
        sa.Column('field_name', sa.String(100), nullable=False),
        sa.Column('old_value', sa.Text, nullable=True),
        sa.Column('new_value', sa.Text, nullable=True),
        sa.Column('old_value_json', JSONB, nullable=True),
        sa.Column('new_value_json', JSONB, nullable=True),
        sa.Column('change_type', sa.String(50), nullable=False),
        sa.Column('change_description', sa.Text, nullable=True),
        sa.Column('changed_by', sa.String(100), nullable=False),
        sa.Column('changed_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('meta_data', JSONB, server_default='{}'),
    )

    op.create_index('idx_task_history_task_time', 'task_history', ['task_id', 'changed_at'])
    op.create_index('idx_task_history_field', 'task_history', ['field_name'])
    op.create_index('idx_task_history_user', 'task_history', ['changed_by'])

    # ========================================================================
    # CREATE TABLE: task_dependencies
    # ========================================================================
    op.create_table(
        'task_dependencies',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('task_id', UUID(as_uuid=True), sa.ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False),
        sa.Column('depends_on_task_id', UUID(as_uuid=True), sa.ForeignKey('tasks.id', ondelete='CASCADE'), nullable=False),
        sa.Column('dependency_type', deptype_col, nullable=False, server_default='finish_to_start'),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('created_by', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
    )

    op.create_unique_constraint('uq_task_dependency', 'task_dependencies', ['task_id', 'depends_on_task_id'])
    op.create_index('idx_task_dep_task', 'task_dependencies', ['task_id'])
    op.create_index('idx_task_dep_depends_on', 'task_dependencies', ['depends_on_task_id'])

    # ========================================================================
    # ALTER TABLE: issues — add metadata dimension columns
    # ========================================================================
    op.add_column('issues', sa.Column('operating_company_id', UUID(as_uuid=True), nullable=True))
    op.add_column('issues', sa.Column('erp_system_id', UUID(as_uuid=True), nullable=True))
    op.add_column('issues', sa.Column('erp_module_id', UUID(as_uuid=True), nullable=True))
    op.add_column('issues', sa.Column('entity_type_id', UUID(as_uuid=True), nullable=True))
    op.add_column('issues', sa.Column('sub_entity_type_id', UUID(as_uuid=True), nullable=True))

    op.create_foreign_key('fk_issues_operating_company', 'issues', 'operating_companies', ['operating_company_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_issues_erp_system', 'issues', 'erp_systems', ['erp_system_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_issues_erp_module', 'issues', 'erp_modules', ['erp_module_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_issues_entity_type', 'issues', 'entity_types', ['entity_type_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_issues_sub_entity_type', 'issues', 'entity_types', ['sub_entity_type_id'], ['id'], ondelete='SET NULL')

    op.create_index('idx_issues_opco', 'issues', ['operating_company_id'])
    op.create_index('idx_issues_erp_system', 'issues', ['erp_system_id'])
    op.create_index('idx_issues_entity_type', 'issues', ['entity_type_id'])

    # ========================================================================
    # ALTER TABLE: decisions — add metadata dimension columns + due_date
    # ========================================================================
    op.add_column('decisions', sa.Column('operating_company_id', UUID(as_uuid=True), nullable=True))
    op.add_column('decisions', sa.Column('erp_system_id', UUID(as_uuid=True), nullable=True))
    op.add_column('decisions', sa.Column('erp_module_id', UUID(as_uuid=True), nullable=True))
    op.add_column('decisions', sa.Column('entity_type_id', UUID(as_uuid=True), nullable=True))
    op.add_column('decisions', sa.Column('sub_entity_type_id', UUID(as_uuid=True), nullable=True))
    op.add_column('decisions', sa.Column('due_date', sa.DateTime, nullable=True))

    op.create_foreign_key('fk_decisions_operating_company', 'decisions', 'operating_companies', ['operating_company_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_decisions_erp_system', 'decisions', 'erp_systems', ['erp_system_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_decisions_erp_module', 'decisions', 'erp_modules', ['erp_module_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_decisions_entity_type', 'decisions', 'entity_types', ['entity_type_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_decisions_sub_entity_type', 'decisions', 'entity_types', ['sub_entity_type_id'], ['id'], ondelete='SET NULL')

    op.create_index('idx_decisions_opco', 'decisions', ['operating_company_id'])
    op.create_index('idx_decisions_erp_system', 'decisions', ['erp_system_id'])
    op.create_index('idx_decisions_entity_type', 'decisions', ['entity_type_id'])

    # Add task metadata dimension indexes
    op.create_index('idx_tasks_opco', 'tasks', ['operating_company_id'])
    op.create_index('idx_tasks_erp_system', 'tasks', ['erp_system_id'])
    op.create_index('idx_tasks_entity_type', 'tasks', ['entity_type_id'])

    # ========================================================================
    # CREATE TABLE: governance_item_links
    # ========================================================================
    op.create_table(
        'governance_item_links',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('source_type', govitemtype_col, nullable=False),
        sa.Column('source_id', UUID(as_uuid=True), nullable=False),
        sa.Column('target_type', govitemtype_col, nullable=False),
        sa.Column('target_id', UUID(as_uuid=True), nullable=False),
        sa.Column('link_type', linktype_col, nullable=False, server_default='related'),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('created_by', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
    )

    op.create_unique_constraint(
        'uq_governance_item_link',
        'governance_item_links',
        ['source_type', 'source_id', 'target_type', 'target_id', 'link_type']
    )
    op.create_index('idx_gov_link_source', 'governance_item_links', ['source_type', 'source_id'])
    op.create_index('idx_gov_link_target', 'governance_item_links', ['target_type', 'target_id'])
    op.create_index('idx_gov_link_type', 'governance_item_links', ['link_type'])

    # ========================================================================
    # CREATE TABLE: governance_labels
    # ========================================================================
    op.create_table(
        'governance_labels',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('color_hex', sa.String(7), nullable=False, server_default='#6B7280'),
        sa.Column('category', labelcat_col, nullable=False, server_default='custom'),
        sa.Column('icon', sa.String(50), nullable=True),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('sort_order', sa.Integer, nullable=False, server_default='0'),
        sa.Column('created_by', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
    )

    op.create_unique_constraint('uq_governance_label_name', 'governance_labels', ['project_id', 'name'])
    op.create_index('idx_gov_label_project', 'governance_labels', ['project_id'])
    op.create_index('idx_gov_label_category', 'governance_labels', ['category'])

    # ========================================================================
    # CREATE TABLE: governance_item_labels
    # ========================================================================
    op.create_table(
        'governance_item_labels',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('item_type', govitemtype_col, nullable=False),
        sa.Column('item_id', UUID(as_uuid=True), nullable=False),
        sa.Column('label_id', UUID(as_uuid=True), sa.ForeignKey('governance_labels.id', ondelete='CASCADE'), nullable=False),
        sa.Column('assigned_by', sa.String(100), nullable=False),
        sa.Column('assigned_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
    )

    op.create_unique_constraint('uq_governance_item_label', 'governance_item_labels', ['item_type', 'item_id', 'label_id'])
    op.create_index('idx_gov_item_label_item', 'governance_item_labels', ['item_type', 'item_id'])
    op.create_index('idx_gov_item_label_label', 'governance_item_labels', ['label_id'])

    # ========================================================================
    # CREATE TABLE: sla_configurations
    # ========================================================================
    op.create_table(
        'sla_configurations',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('item_type', govitemtype_col, nullable=False),
        sa.Column('severity', sa.String(50), nullable=True),
        sa.Column('priority', sa.Integer, nullable=True),
        sa.Column('response_time_hours', sa.Integer, nullable=False, server_default='24'),
        sa.Column('resolution_time_hours', sa.Integer, nullable=False, server_default='72'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('created_by', sa.String(100), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
    )

    op.create_index('idx_sla_project_type', 'sla_configurations', ['project_id', 'item_type'])

    # ========================================================================
    # CREATE TABLE: governance_saved_filters (SESSION 9)
    # ========================================================================
    op.create_table(
        'governance_saved_filters',
        sa.Column('id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('project_id', UUID(as_uuid=True), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.String(100), nullable=False),
        sa.Column('filter_name', sa.String(200), nullable=False),
        sa.Column('item_type', govitemtype_col, nullable=False),
        sa.Column('filter_config', JSONB, nullable=False, server_default='{}'),
        sa.Column('is_default', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime, nullable=False, server_default=sa.text('now()')),
    )

    op.create_unique_constraint(
        'uq_governance_saved_filter',
        'governance_saved_filters',
        ['project_id', 'user_id', 'filter_name', 'item_type']
    )
    op.create_index('idx_gov_saved_filter_user', 'governance_saved_filters', ['project_id', 'user_id', 'item_type'])


def downgrade() -> None:
    # ========================================================================
    # Reverse ALTER TABLE: decisions
    # ========================================================================
    op.drop_index('idx_decisions_entity_type', table_name='decisions')
    op.drop_index('idx_decisions_erp_system', table_name='decisions')
    op.drop_index('idx_decisions_opco', table_name='decisions')
    op.drop_constraint('fk_decisions_sub_entity_type', 'decisions', type_='foreignkey')
    op.drop_constraint('fk_decisions_entity_type', 'decisions', type_='foreignkey')
    op.drop_constraint('fk_decisions_erp_module', 'decisions', type_='foreignkey')
    op.drop_constraint('fk_decisions_erp_system', 'decisions', type_='foreignkey')
    op.drop_constraint('fk_decisions_operating_company', 'decisions', type_='foreignkey')
    op.drop_column('decisions', 'due_date')
    op.drop_column('decisions', 'sub_entity_type_id')
    op.drop_column('decisions', 'entity_type_id')
    op.drop_column('decisions', 'erp_module_id')
    op.drop_column('decisions', 'erp_system_id')
    op.drop_column('decisions', 'operating_company_id')

    # ========================================================================
    # Reverse ALTER TABLE: issues
    # ========================================================================
    op.drop_index('idx_issues_entity_type', table_name='issues')
    op.drop_index('idx_issues_erp_system', table_name='issues')
    op.drop_index('idx_issues_opco', table_name='issues')
    op.drop_constraint('fk_issues_sub_entity_type', 'issues', type_='foreignkey')
    op.drop_constraint('fk_issues_entity_type', 'issues', type_='foreignkey')
    op.drop_constraint('fk_issues_erp_module', 'issues', type_='foreignkey')
    op.drop_constraint('fk_issues_erp_system', 'issues', type_='foreignkey')
    op.drop_constraint('fk_issues_operating_company', 'issues', type_='foreignkey')
    op.drop_column('issues', 'sub_entity_type_id')
    op.drop_column('issues', 'entity_type_id')
    op.drop_column('issues', 'erp_module_id')
    op.drop_column('issues', 'erp_system_id')
    op.drop_column('issues', 'operating_company_id')

    # ========================================================================
    # Drop tables in reverse order (dependencies first)
    # ========================================================================
    op.drop_table('governance_saved_filters')
    op.drop_table('sla_configurations')
    op.drop_table('governance_item_labels')
    op.drop_table('governance_labels')
    op.drop_table('governance_item_links')
    op.drop_table('task_dependencies')
    op.drop_table('task_history')
    op.drop_table('task_comments')
    op.drop_table('tasks')

    # Drop enums
    op.execute("DROP TYPE IF EXISTS labelcategory")
    op.execute("DROP TYPE IF EXISTS linktype")
    op.execute("DROP TYPE IF EXISTS dependencytype")
    op.execute("DROP TYPE IF EXISTS governanceitemtype")
    op.execute("DROP TYPE IF EXISTS tasktype")
    op.execute("DROP TYPE IF EXISTS taskstatus")
