"""
Fix VARCHAR(36) → UUID type mismatch on all DFSecure tables.

The initial migration (0001) created id and *_id columns as sa.String(36),
but the models declare them as UUID(as_uuid=False). SQLAlchemy adds ::UUID
casts in queries which fail against VARCHAR columns:
  "operator does not exist: character varying = uuid"

This migration drops FK constraints, ALTERs all affected columns from
VARCHAR to UUID, then recreates FK constraints.

Revision ID: 20260312_0016_fix_varchar_to_uuid_columns
Revises: 20260312_0015_v2_phase4_break4_itsm_ebs
Create Date: 2026-03-12
"""
from alembic import op

revision = "20260312_0016_fix_varchar_to_uuid_columns"
down_revision = "20260312_0015_v2_phase4_break4_itsm_ebs"
branch_labels = None
depends_on = None

# FK constraints that reference VARCHAR columns being altered
FK_CONSTRAINTS = [
    # (constraint_name, table_name, column_name, foreign_table, foreign_column)
    ("dfsecure_approval_stage_decisions_request_id_fkey", "dfsecure_approval_stage_decisions", "request_id", "dfsecure_approval_requests", "id"),
    ("dfsecure_approval_stage_decisions_stage_id_fkey", "dfsecure_approval_stage_decisions", "stage_id", "dfsecure_approval_stages", "id"),
    ("dfsecure_approval_stages_policy_id_fkey", "dfsecure_approval_stages", "policy_id", "dfsecure_railguard_policies", "id"),
    ("dfsecure_elevated_access_sessions_connection_id_fkey", "dfsecure_elevated_access_sessions", "connection_id", "dfsecure_connections", "id"),
    ("dfsecure_elevated_access_sessions_fusion_user_id_fkey", "dfsecure_elevated_access_sessions", "fusion_user_id", "dfsecure_fusion_users", "id"),
    ("dfsecure_itsm_integrations_connection_id_fkey", "dfsecure_itsm_integrations", "connection_id", "dfsecure_connections", "id"),
]

# (table_name, column_name) pairs that need VARCHAR → UUID conversion
COLUMNS_TO_FIX = [
    # connections
    ("dfsecure_connections", "id"),
    ("dfsecure_connections", "dfminer_connection_id"),
    ("dfsecure_connections", "project_id"),
    # fusion_users
    ("dfsecure_fusion_users", "id"),
    ("dfsecure_fusion_users", "connection_id"),
    # role_catalog
    ("dfsecure_role_catalog", "id"),
    # entity_role_requirements
    ("dfsecure_entity_role_requirements", "id"),
    ("dfsecure_entity_role_requirements", "role_id"),
    # role_assignments
    ("dfsecure_role_assignments", "id"),
    ("dfsecure_role_assignments", "connection_id"),
    ("dfsecure_role_assignments", "fusion_user_id"),
    ("dfsecure_role_assignments", "role_id"),
    # railguard_policies
    ("dfsecure_railguard_policies", "id"),
    ("dfsecure_railguard_policies", "connection_id"),
    # approval_requests
    ("dfsecure_approval_requests", "id"),
    ("dfsecure_approval_requests", "connection_id"),
    ("dfsecure_approval_requests", "policy_id"),
    ("dfsecure_approval_requests", "requester_id"),
    ("dfsecure_approval_requests", "target_fusion_user_id"),
    ("dfsecure_approval_requests", "second_approver_id"),
    ("dfsecure_approval_requests", "itsm_ticket_id"),
    # approval_comments
    ("dfsecure_approval_comments", "id"),
    ("dfsecure_approval_comments", "request_id"),
    ("dfsecure_approval_comments", "user_id"),
    # security_scans
    ("dfsecure_security_scans", "id"),
    ("dfsecure_security_scans", "connection_id"),
    ("dfsecure_security_scans", "project_id"),
    # security_scan_results
    ("dfsecure_security_scan_results", "id"),
    ("dfsecure_security_scan_results", "scan_id"),
    ("dfsecure_security_scan_results", "fusion_user_id"),
    # data_access_assignments
    ("dfsecure_data_access_assignments", "id"),
    ("dfsecure_data_access_assignments", "connection_id"),
    ("dfsecure_data_access_assignments", "fusion_user_id"),
    ("dfsecure_data_access_assignments", "role_id"),
    # ess_jobs
    ("dfsecure_ess_jobs", "id"),
    ("dfsecure_ess_jobs", "connection_id"),
    # audit_log
    ("dfsecure_audit_log", "id"),
    ("dfsecure_audit_log", "connection_id"),
    ("dfsecure_audit_log", "user_id"),
    ("dfsecure_audit_log", "resource_id"),
    # approval_stages (v2 Phase 2)
    ("dfsecure_approval_stages", "id"),
    ("dfsecure_approval_stages", "policy_id"),
    # approval_stage_decisions (v2 Phase 2)
    ("dfsecure_approval_stage_decisions", "id"),
    ("dfsecure_approval_stage_decisions", "request_id"),
    ("dfsecure_approval_stage_decisions", "stage_id"),
    # compliance_tags (v2 Phase 2)
    ("dfsecure_compliance_tags", "id"),
    ("dfsecure_compliance_tags", "control_id"),
    # elevated_access_sessions (v2 Phase 3)
    ("dfsecure_elevated_access_sessions", "id"),
    ("dfsecure_elevated_access_sessions", "connection_id"),
    ("dfsecure_elevated_access_sessions", "fusion_user_id"),
    ("dfsecure_elevated_access_sessions", "approval_request_id"),
    # webhook_configs (v2 Phase 4)
    ("dfsecure_webhook_configs", "id"),
    # itsm_integrations (v2 Phase 4)
    ("dfsecure_itsm_integrations", "id"),
    ("dfsecure_itsm_integrations", "connection_id"),
    # ebs_role_mappings (v2 Phase 4)
    ("dfsecure_ebs_role_mappings", "id"),
]


def upgrade() -> None:
    # Step 1: Drop FK constraints that reference VARCHAR columns
    for constraint_name, table_name, *_ in FK_CONSTRAINTS:
        op.execute(
            f'ALTER TABLE "{table_name}" DROP CONSTRAINT IF EXISTS "{constraint_name}"'
        )

    # Step 2: Alter all VARCHAR columns to UUID
    for table, column in COLUMNS_TO_FIX:
        op.execute(
            f'ALTER TABLE "{table}" '
            f'ALTER COLUMN "{column}" TYPE uuid USING "{column}"::uuid'
        )

    # Step 3: Recreate FK constraints
    for constraint_name, table_name, column_name, foreign_table, foreign_column in FK_CONSTRAINTS:
        op.execute(
            f'ALTER TABLE "{table_name}" '
            f'ADD CONSTRAINT "{constraint_name}" '
            f'FOREIGN KEY ("{column_name}") REFERENCES "{foreign_table}" ("{foreign_column}")'
        )


def downgrade() -> None:
    # Step 1: Drop FK constraints
    for constraint_name, table_name, *_ in FK_CONSTRAINTS:
        op.execute(
            f'ALTER TABLE "{table_name}" DROP CONSTRAINT IF EXISTS "{constraint_name}"'
        )

    # Step 2: Revert UUID columns to VARCHAR
    for table, column in reversed(COLUMNS_TO_FIX):
        op.execute(
            f'ALTER TABLE "{table}" '
            f'ALTER COLUMN "{column}" TYPE varchar(36) USING "{column}"::text'
        )

    # Step 3: Recreate FK constraints
    for constraint_name, table_name, column_name, foreign_table, foreign_column in FK_CONSTRAINTS:
        op.execute(
            f'ALTER TABLE "{table_name}" '
            f'ADD CONSTRAINT "{constraint_name}" '
            f'FOREIGN KEY ("{column_name}") REFERENCES "{foreign_table}" ("{foreign_column}")'
        )
