"""Fix governance enum types to match model values.

The DecisionType, DecisionStatus, and DecisionImpact Postgres enums had
stale/mismatched values from the initial migration. Since all governance
tables are empty, this migration recreates the enums with correct values.

Revision ID: 20260208_0030_fix_governance_enum_values
Revises: 20260208_0029_add_decision_assigned_columns
Create Date: 2026-02-08
"""
from alembic import op

revision = '20260208_0030_fix_governance_enum_values'
down_revision = '20260208_0029_add_decision_assigned_columns'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── DecisionType: completely recreate (old values don't match at all) ──
    op.execute("ALTER TABLE decisions ALTER COLUMN decision_type TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS decisiontype")
    op.execute("""
        CREATE TYPE decisiontype AS ENUM (
            'data_mapping', 'business_rule', 'validation_rule',
            'transformation_logic', 'data_quality', 'enrichment',
            'deduplication', 'exception_handling', 'technical',
            'project_deletion', 'other'
        )
    """)
    op.execute(
        "ALTER TABLE decisions ALTER COLUMN decision_type TYPE decisiontype "
        "USING decision_type::decisiontype"
    )

    # ── DecisionStatus: add missing values ──
    op.execute("ALTER TABLE decisions ALTER COLUMN status TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS decisionstatus")
    op.execute("""
        CREATE TYPE decisionstatus AS ENUM (
            'draft', 'pending_approval', 'approved',
            'rejected', 'implemented', 'superseded'
        )
    """)
    op.execute(
        "ALTER TABLE decisions ALTER COLUMN status TYPE decisionstatus "
        "USING status::decisionstatus"
    )

    # ── DecisionImpact: values match but recreate for consistency ──
    # (Postgres has lowercase, model .value is lowercase — OK)


def downgrade() -> None:
    # Restore original enum types
    op.execute("ALTER TABLE decisions ALTER COLUMN decision_type TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS decisiontype")
    op.execute("""
        CREATE TYPE decisiontype AS ENUM (
            'mapping', 'transformation', 'defaulting', 'exception', 'other'
        )
    """)
    op.execute(
        "ALTER TABLE decisions ALTER COLUMN decision_type TYPE decisiontype "
        "USING decision_type::decisiontype"
    )

    op.execute("ALTER TABLE decisions ALTER COLUMN status TYPE VARCHAR(50)")
    op.execute("DROP TYPE IF EXISTS decisionstatus")
    op.execute("""
        CREATE TYPE decisionstatus AS ENUM (
            'pending', 'approved', 'rejected', 'implemented'
        )
    """)
    op.execute(
        "ALTER TABLE decisions ALTER COLUMN status TYPE decisionstatus "
        "USING status::decisionstatus"
    )
