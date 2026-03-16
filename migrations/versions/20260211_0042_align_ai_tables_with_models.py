"""Align AI provider/use-case/usage tables with model definitions.

The original migration (0016) created these tables with a more complex schema
than the current models expect.  The models (in table_registry_models.py) were
simplified, but the DB was never updated to match.  This migration:

  - ai_provider_configs  : adds api_version, default_model, available_models,
                           requests_per_minute, tokens_per_minute;
                           migrates data from old columns; drops unused columns.
  - ai_use_case_configs  : adds user_prompt_template, temperature, max_tokens,
                           is_active, created_by; renames/migrates old columns;
                           drops unused columns.
  - ai_usage_logs        : adds mapping_id, success, response_time_ms,
                           requested_by; migrates data; drops unused columns;
                           replaces indexes.

Revision ID: 20260211_0042_align_ai_tables_with_models
Revises: 20260211_0041_column_aliases_and_decision_override
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = '20260211_0042_align_ai_tables_with_models'
down_revision = '20260211_0041_column_aliases_and_decision_override'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # =====================================================================
    # 1.  ai_provider_configs  — align with AIProviderConfig model
    # =====================================================================

    # 1a.  Add columns the model expects (temporarily nullable)
    op.add_column('ai_provider_configs',
                  sa.Column('api_version', sa.String(50), nullable=True))
    op.add_column('ai_provider_configs',
                  sa.Column('default_model', sa.String(100), nullable=True))
    op.add_column('ai_provider_configs',
                  sa.Column('available_models', postgresql.JSONB(),
                            nullable=True))
    op.add_column('ai_provider_configs',
                  sa.Column('requests_per_minute', sa.Integer(), nullable=True))
    op.add_column('ai_provider_configs',
                  sa.Column('tokens_per_minute', sa.Integer(), nullable=True))

    # 1b.  Migrate data from old columns → new columns
    op.execute("""
        UPDATE ai_provider_configs SET
            default_model      = model_name,
            available_models   = '[]'::jsonb,
            requests_per_minute = COALESCE(rate_limit_rpm, 60),
            tokens_per_minute   = COALESCE(rate_limit_tpm, 90000)
    """)

    # 1c.  Apply NOT NULL / server_default constraints
    op.alter_column('ai_provider_configs', 'default_model',
                    nullable=False, server_default='')
    op.alter_column('ai_provider_configs', 'available_models',
                    nullable=False,
                    server_default=sa.text("'[]'::jsonb"))
    op.alter_column('ai_provider_configs', 'requests_per_minute',
                    nullable=False, server_default='60')
    op.alter_column('ai_provider_configs', 'tokens_per_minute',
                    nullable=False, server_default='90000')

    # 1d.  Drop old columns that are not in the model
    for col in (
        'provider_type', 'description', 'api_key_env_var',
        'auth_type', 'auth_header_name', 'auth_header_prefix',
        'model_name', 'model_version',
        'max_tokens', 'temperature', 'top_p',
        'rate_limit_rpm', 'rate_limit_tpm',
        'timeout_seconds', 'max_retries',
        'last_tested_at', 'last_test_status', 'last_test_error',
    ):
        op.drop_column('ai_provider_configs', col)

    # =====================================================================
    # 2.  ai_use_case_configs  — align with AIUseCaseConfig model
    # =====================================================================

    # 2a.  Add columns the model expects (temporarily nullable)
    op.add_column('ai_use_case_configs',
                  sa.Column('user_prompt_template', sa.Text(), nullable=True))
    op.add_column('ai_use_case_configs',
                  sa.Column('temperature', sa.Numeric(3, 2), nullable=True))
    op.add_column('ai_use_case_configs',
                  sa.Column('max_tokens', sa.Integer(), nullable=True))
    op.add_column('ai_use_case_configs',
                  sa.Column('is_active', sa.Boolean(), nullable=True))
    # Note: created_by already exists in the original migration

    # 2b.  Migrate data
    op.execute("""
        UPDATE ai_use_case_configs SET
            user_prompt_template = COALESCE(prompt_template, ''),
            temperature          = COALESCE(temperature_override, 0.3),
            max_tokens           = COALESCE(max_tokens_override, 2000),
            is_active            = COALESCE(is_enabled, true)
    """)

    # 2c.  Ensure system_prompt is NOT NULL (model requires it)
    op.execute(
        "UPDATE ai_use_case_configs SET system_prompt = '' "
        "WHERE system_prompt IS NULL"
    )
    op.alter_column('ai_use_case_configs', 'system_prompt', nullable=False)

    # 2d.  Apply NOT NULL / defaults on new columns
    op.alter_column('ai_use_case_configs', 'user_prompt_template',
                    nullable=False, server_default='')
    op.alter_column('ai_use_case_configs', 'temperature',
                    nullable=False, server_default='0.3')
    op.alter_column('ai_use_case_configs', 'max_tokens',
                    nullable=False, server_default='2000')
    op.alter_column('ai_use_case_configs', 'is_active',
                    nullable=False, server_default='true')

    # 2e.  Widen use_case_code from String(50) → String(100) to match model
    op.alter_column('ai_use_case_configs', 'use_case_code',
                    type_=sa.String(100), existing_type=sa.String(50))

    # 2f.  Drop indexes on columns we are about to remove
    op.drop_index('idx_ai_use_case_enabled', table_name='ai_use_case_configs')
    op.drop_index('idx_ai_use_case_category', table_name='ai_use_case_configs')

    # 2g.  Drop old columns
    for col in (
        'category', 'prompt_template', 'response_format', 'response_schema',
        'temperature_override', 'max_tokens_override', 'is_enabled',
        'requires_approval', 'daily_limit', 'monthly_limit',
    ):
        op.drop_column('ai_use_case_configs', col)

    # =====================================================================
    # 3.  ai_usage_logs  — align with AIUsageLog model
    # =====================================================================

    # 3a.  Add columns the model expects
    op.add_column('ai_usage_logs',
                  sa.Column('mapping_id', postgresql.UUID(as_uuid=True),
                            nullable=True))
    op.add_column('ai_usage_logs',
                  sa.Column('success', sa.Boolean(), nullable=True))
    op.add_column('ai_usage_logs',
                  sa.Column('response_time_ms', sa.Integer(), nullable=True))
    op.add_column('ai_usage_logs',
                  sa.Column('requested_by', sa.String(100), nullable=True))
    op.add_column('ai_usage_logs',
                  sa.Column('created_at', sa.DateTime(), nullable=True,
                            server_default=sa.text('NOW()')))

    # 3b.  Migrate data (also backfill created_at from request_timestamp)
    op.execute("""
        UPDATE ai_usage_logs SET
            success          = (status = 'success'),
            response_time_ms = duration_ms,
            requested_by     = user_name,
            model_used       = COALESCE(model_used, 'unknown'),
            input_tokens     = COALESCE(input_tokens, 0),
            output_tokens    = COALESCE(output_tokens, 0),
            total_tokens     = COALESCE(total_tokens, 0),
            created_at       = COALESCE(created_at, request_timestamp)
    """)

    # 3c.  Apply NOT NULL constraints matching model
    op.alter_column('ai_usage_logs', 'created_at',
                    nullable=False, server_default=sa.text('NOW()'),
                    existing_type=sa.DateTime())
    op.alter_column('ai_usage_logs', 'success',
                    nullable=False, server_default='true')
    op.alter_column('ai_usage_logs', 'model_used', nullable=False,
                    existing_type=sa.String(100))
    op.alter_column('ai_usage_logs', 'input_tokens', nullable=False,
                    existing_type=sa.Integer())
    op.alter_column('ai_usage_logs', 'output_tokens', nullable=False,
                    existing_type=sa.Integer())
    op.alter_column('ai_usage_logs', 'total_tokens', nullable=False,
                    existing_type=sa.Integer())

    # 3d.  FK for mapping_id
    op.create_foreign_key(
        'fk_ai_usage_mapping', 'ai_usage_logs', 'source_to_load_mappings',
        ['mapping_id'], ['id'],
    )

    # 3e.  Replace old indexes with model-defined composite indexes
    op.drop_index('idx_ai_usage_use_case', table_name='ai_usage_logs')
    op.drop_index('idx_ai_usage_status', table_name='ai_usage_logs')
    op.drop_index('idx_ai_usage_provider', table_name='ai_usage_logs')
    op.drop_index('idx_ai_usage_timestamp', table_name='ai_usage_logs')
    op.drop_index('idx_ai_usage_project', table_name='ai_usage_logs')

    op.create_index('ix_ai_usage_provider_date', 'ai_usage_logs',
                    ['provider_id', 'request_timestamp'])
    op.create_index('ix_ai_usage_project', 'ai_usage_logs',
                    ['project_id', 'request_timestamp'])

    # 3f.  Drop old columns
    for col in (
        'use_case_code', 'user_id', 'user_name', 'request_source',
        'response_timestamp', 'duration_ms', 'status', 'error_code',
        'request_hash', 'response_hash',
    ):
        op.drop_column('ai_usage_logs', col)


def downgrade() -> None:
    # This migration involves complex column renames and data migration.
    # Reversing it reliably is non-trivial; if needed, restore from backup
    # or re-run the original migration (0016) from scratch.
    raise NotImplementedError(
        "Downgrade for 0042 is not supported. "
        "Restore from a database backup if rollback is needed."
    )
