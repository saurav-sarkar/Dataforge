"""Add load_method column to qualification_rules

Scopes qualification rules by (entity_type_id, load_method) so rules
can vary per load method (REST_API, FBDI, HDL, SOAP).

Steps:
1. Add nullable load_method column with server_default 'REST_API'
2. Backfill existing rows
3. Make column non-nullable
4. Drop old unique constraint, create new one including load_method
5. Update D2 mandatory_columns for Oracle REST API fields

Revision ID: 20260211_0040_add_load_method_to_qualification_rules
Revises: 20260210_0039_qualification_tables
Create Date: 2026-02-11
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "20260211_0040_add_load_method_to_qualification_rules"
down_revision = "20260210_0039_qualification_tables"
branch_labels = None
depends_on = None


# Oracle REST API mandatory columns per entity
D2_REST_API_MANDATORY = {
    "SUPPLIER_MASTER": [
        "supplier_name", "supplier_number", "supplier_type",
        "country", "address_name", "procurement_bu"
    ],
    "CUSTOMER_MASTER": [
        "party_name", "party_type", "account_number",
        "source_system_ref", "country", "customer_class",
        "currency", "payment_terms"
    ],
    "EMPLOYEE_MASTER": [
        "person_number", "last_name", "first_name",
        "legislation_code", "legal_employer", "worker_type",
        "business_unit", "start_date", "assignment_number",
        "assignment_status", "date_of_birth", "gender",
        "job", "grade", "location"
    ],
}


def upgrade():
    # 1. Add column nullable first
    op.add_column(
        'qualification_rules',
        sa.Column('load_method', sa.String(50), nullable=True, server_default='REST_API'),
    )

    # 2. Backfill
    op.execute("UPDATE qualification_rules SET load_method = 'REST_API' WHERE load_method IS NULL")

    # 3. Make non-nullable
    op.alter_column('qualification_rules', 'load_method', nullable=False)

    # 4. Drop old constraint, create new one
    op.drop_constraint('uq_qualification_rule_entity_dim_ver', 'qualification_rules', type_='unique')
    op.create_unique_constraint(
        'uq_qualification_rule_entity_dim_lm_ver',
        'qualification_rules',
        ['entity_type_id', 'dimension_code', 'load_method', 'version'],
    )

    # 5. Update D2 mandatory_columns for each entity's REST_API rules
    import json
    for entity_code, cols in D2_REST_API_MANDATORY.items():
        config_json = json.dumps({"mandatory_columns": cols, "min_completeness_pct": 95.0})
        if entity_code == "CUSTOMER_MASTER":
            config_json = json.dumps({"mandatory_columns": cols, "min_completeness_pct": 97.0})
        elif entity_code == "EMPLOYEE_MASTER":
            config_json = json.dumps({"mandatory_columns": cols, "min_completeness_pct": 98.0})

        op.execute(
            sa.text(
                """
                UPDATE qualification_rules qr
                SET config = CAST(:config_json AS jsonb)
                FROM entity_types et
                WHERE qr.entity_type_id = et.id
                  AND et.entity_code = :entity_code
                  AND qr.dimension_code = 'D2'
                  AND qr.load_method = 'REST_API'
                """
            ).bindparams(config_json=config_json, entity_code=entity_code)
        )


def downgrade():
    # Re-create old constraint
    op.drop_constraint('uq_qualification_rule_entity_dim_lm_ver', 'qualification_rules', type_='unique')
    op.create_unique_constraint(
        'uq_qualification_rule_entity_dim_ver',
        'qualification_rules',
        ['entity_type_id', 'dimension_code', 'version'],
    )
    # Drop column
    op.drop_column('qualification_rules', 'load_method')
