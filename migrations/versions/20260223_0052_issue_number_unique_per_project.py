"""Change issue_number unique constraint from global to per-project

Revision ID: 20260223_0052_issue_number_per_project
Revises: 20260221_0051_add_smtp_settings
Create Date: 2026-02-23

issue_number should be unique within a project, not globally.
Two different projects can have the same issue number (e.g. AIR-0001).
"""

from alembic import op

revision = '20260223_0052_issue_number_per_project'
down_revision = '20260221_0051_add_smtp_settings'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop the old global unique index on issue_number
    op.drop_index('ix_issues_issue_number', table_name='issues', if_exists=True)

    # Create a non-unique index on issue_number (for lookups)
    op.create_index('ix_issues_issue_number', 'issues', ['issue_number'], unique=False)

    # Create composite unique constraint: issue_number + project_id
    op.create_unique_constraint(
        'uq_issues_number_project', 'issues',
        ['issue_number', 'project_id']
    )


def downgrade() -> None:
    op.drop_constraint('uq_issues_number_project', 'issues', type_='unique')
    op.drop_index('ix_issues_issue_number', table_name='issues')
    op.create_index('ix_issues_issue_number', 'issues', ['issue_number'], unique=True)
