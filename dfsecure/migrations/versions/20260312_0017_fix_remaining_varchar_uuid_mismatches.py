"""
Fix remaining VARCHAR ↔ UUID mismatches after migration 0016.

0016 missed several columns that need VARCHAR → UUID conversion, and
incorrectly converted some String columns to UUID.

This migration:
1. Reverts columns that should stay VARCHAR (model uses String, not UUID):
   - compliance_tags.control_id → VARCHAR(100)
   - approval_requests.itsm_ticket_id → VARCHAR(100)
   - elevated_access_sessions.connection_id → VARCHAR(36) (model: String(36))
   - elevated_access_sessions.fusion_user_id → VARCHAR(36) (model: String(36))
   - elevated_access_sessions.approval_request_id → VARCHAR(36) (model: String(36))

2. Converts missed columns from VARCHAR → UUID (model uses UUID(as_uuid=False)):
   - connections.created_by, updated_by
   - role_assignments.assigned_by
   - data_access_assignments.assigned_by
   - security_scans.created_by
   - ess_jobs.submitted_by
   - approval_requests.approved_by, rejected_by
   - approval_stage_decisions.decided_by

3. Converts ARRAY(VARCHAR) → ARRAY(UUID):
   - railguard_policies.approver_user_ids
   - approval_requests.approver_user_ids
   - approval_stages.approver_user_ids

Revision ID: 20260312_0017_fix_remaining_varchar_uuid_mismatches
Revises: 20260312_0016_fix_varchar_to_uuid_columns
Create Date: 2026-03-12
"""
from alembic import op

revision = "20260312_0017_fix_remaining_varchar_uuid_mismatches"
down_revision = "20260312_0016_fix_varchar_to_uuid_columns"
branch_labels = None
depends_on = None

# FK constraints on elevated_access_sessions that 0016 recreated with UUID types
# These must be dropped before we revert the columns back to VARCHAR
ELEVATED_FK_CONSTRAINTS = [
    ("dfsecure_elevated_access_sessions_connection_id_fkey", "dfsecure_elevated_access_sessions", "connection_id", "dfsecure_connections", "id"),
    ("dfsecure_elevated_access_sessions_fusion_user_id_fkey", "dfsecure_elevated_access_sessions", "fusion_user_id", "dfsecure_fusion_users", "id"),
]

# Columns incorrectly converted to UUID by 0016 — revert to VARCHAR
REVERT_TO_VARCHAR = [
    ("dfsecure_compliance_tags", "control_id", "varchar(100)"),
    ("dfsecure_approval_requests", "itsm_ticket_id", "varchar(100)"),
    ("dfsecure_elevated_access_sessions", "connection_id", "varchar(36)"),
    ("dfsecure_elevated_access_sessions", "fusion_user_id", "varchar(36)"),
    ("dfsecure_elevated_access_sessions", "approval_request_id", "varchar(36)"),
]

# Columns missed by 0016 that need VARCHAR → UUID
CONVERT_TO_UUID = [
    ("dfsecure_connections", "created_by"),
    ("dfsecure_connections", "updated_by"),
    ("dfsecure_role_assignments", "assigned_by"),
    ("dfsecure_data_access_assignments", "assigned_by"),
    ("dfsecure_security_scans", "created_by"),
    ("dfsecure_ess_jobs", "submitted_by"),
    ("dfsecure_approval_requests", "approved_by"),
    ("dfsecure_approval_requests", "rejected_by"),
    ("dfsecure_approval_stage_decisions", "decided_by"),
]

# ARRAY(VARCHAR(36)) → ARRAY(UUID)
ARRAY_TO_UUID = [
    ("dfsecure_railguard_policies", "approver_user_ids"),
    ("dfsecure_approval_requests", "approver_user_ids"),
    ("dfsecure_approval_stages", "approver_user_ids"),
]


def upgrade() -> None:
    # Step 1: Drop FK constraints on elevated_access_sessions
    # (they reference dfsecure_connections.id and dfsecure_fusion_users.id which are UUID,
    # but the elevated_access model uses String(36) — FKs can't span types)
    for constraint_name, table_name, *_ in ELEVATED_FK_CONSTRAINTS:
        op.execute(
            f'ALTER TABLE "{table_name}" DROP CONSTRAINT IF EXISTS "{constraint_name}"'
        )

    # Step 2: Revert incorrectly converted columns back to VARCHAR
    for table, column, varchar_type in REVERT_TO_VARCHAR:
        op.execute(
            f'ALTER TABLE "{table}" '
            f'ALTER COLUMN "{column}" TYPE {varchar_type} USING "{column}"::text'
        )

    # Step 3: Convert missed columns from VARCHAR → UUID
    for table, column in CONVERT_TO_UUID:
        op.execute(
            f'ALTER TABLE "{table}" '
            f'ALTER COLUMN "{column}" TYPE uuid USING "{column}"::uuid'
        )

    # Step 4: Convert ARRAY(VARCHAR) → ARRAY(UUID)
    for table, column in ARRAY_TO_UUID:
        op.execute(
            f'ALTER TABLE "{table}" '
            f'ALTER COLUMN "{column}" TYPE uuid[] USING "{column}"::uuid[]'
        )


def downgrade() -> None:
    # Revert ARRAY(UUID) → ARRAY(VARCHAR)
    for table, column in reversed(ARRAY_TO_UUID):
        op.execute(
            f'ALTER TABLE "{table}" '
            f'ALTER COLUMN "{column}" TYPE varchar(36)[] USING "{column}"::text[]'
        )

    # Revert UUID → VARCHAR
    for table, column in reversed(CONVERT_TO_UUID):
        op.execute(
            f'ALTER TABLE "{table}" '
            f'ALTER COLUMN "{column}" TYPE varchar(36) USING "{column}"::text'
        )

    # Revert VARCHAR back to UUID (undo the revert)
    for table, column, _ in reversed(REVERT_TO_VARCHAR):
        op.execute(
            f'ALTER TABLE "{table}" '
            f'ALTER COLUMN "{column}" TYPE uuid USING "{column}"::uuid'
        )

    # Recreate FK constraints on elevated_access_sessions
    for constraint_name, table_name, column_name, foreign_table, foreign_column in ELEVATED_FK_CONSTRAINTS:
        op.execute(
            f'ALTER TABLE "{table_name}" '
            f'ADD CONSTRAINT "{constraint_name}" '
            f'FOREIGN KEY ("{column_name}") REFERENCES "{foreign_table}" ("{foreign_column}")'
        )
