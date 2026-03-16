"""Create Fusion enterprise structure & reference object tables.

Phase 3 of Reference Data Framework — 31 tables holding extracted
Oracle Fusion Cloud configuration, scoped to snapshots via snapshot_id FK.

Tables created in dependency-tier order:
  Tier 1 (18): independent snapshot-level tables (no inter-table FKs)
  Tier 2 (7): FK to Tier 1
  Tier 3 (6): FK to Tier 2

Revision ID: 20260303_0006_fusion_enterprise_structure_tables
Revises: 20260303_0005_fusion_instance_snapshot_tables
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = '20260303_0006_fusion_enterprise_structure_tables'
down_revision = '20260303_0005_fusion_instance_snapshot_tables'
branch_labels = None
depends_on = None

# Shorthand
_snap_fk = lambda: sa.Column(
    'snapshot_id', UUID(as_uuid=True),
    sa.ForeignKey('ref_snapshots.id', ondelete='CASCADE'),
    nullable=False,
)
_pk = lambda: sa.Column(
    'id', UUID(as_uuid=True), primary_key=True,
    server_default=sa.text("gen_random_uuid()"),
)
_ts = lambda: [
    sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
    sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
]


def upgrade() -> None:
    # ========================================================================
    # TIER 1 — Independent snapshot-level tables (18)
    # ========================================================================

    # ── 1. ref_fusion_ledger ───────────────────────────────────────────
    op.create_table(
        'ref_fusion_ledger',
        _pk(), _snap_fk(),
        sa.Column('ledger_name', sa.String(200), nullable=False),
        sa.Column('ledger_short_name', sa.String(50), nullable=True),
        sa.Column('ledger_type', sa.String(30), nullable=True, comment='PRIMARY, SECONDARY, REPORTING'),
        sa.Column('currency_code', sa.String(10), nullable=True),
        sa.Column('coa_name', sa.String(200), nullable=True, comment='Chart of Accounts name (soft ref)'),
        sa.Column('calendar_name', sa.String(100), nullable=True),
        sa.Column('period_type', sa.String(20), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'ledger_name', name='uq_ref_fusion_ledger_snapshot_name'),
    )
    op.create_index('ix_ref_fusion_ledger_snapshot', 'ref_fusion_ledger', ['snapshot_id'])
    op.create_index('ix_ref_fusion_ledger_type', 'ref_fusion_ledger', ['ledger_type'])

    # ── 2. ref_fusion_legal_entity ─────────────────────────────────────
    op.create_table(
        'ref_fusion_legal_entity',
        _pk(), _snap_fk(),
        sa.Column('legal_entity_name', sa.String(300), nullable=False),
        sa.Column('legal_entity_identifier', sa.String(50), nullable=True),
        sa.Column('country_code', sa.String(2), nullable=True),
        sa.Column('registration_number', sa.String(100), nullable=True),
        sa.Column('legal_entity_type', sa.String(30), nullable=True, comment='LEGAL_EMPLOYER, PAYROLL_STATUTORY_UNIT, etc.'),
        sa.Column('start_date', sa.DateTime(), nullable=True),
        sa.Column('end_date', sa.DateTime(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'legal_entity_name', name='uq_ref_fusion_le_snapshot_name'),
    )
    op.create_index('ix_ref_fusion_le_snapshot', 'ref_fusion_legal_entity', ['snapshot_id'])
    op.create_index('ix_ref_fusion_le_country', 'ref_fusion_legal_entity', ['country_code'])

    # ── 3. ref_fusion_code_set ─────────────────────────────────────────
    op.create_table(
        'ref_fusion_code_set',
        _pk(), _snap_fk(),
        sa.Column('code_set_key', sa.String(200), nullable=False),
        sa.Column('kind', sa.String(30), nullable=False, server_default='LOOKUP', comment='LOOKUP, VALUE_SET, PROFILE_OPTION'),
        sa.Column('display_name', sa.String(300), nullable=True),
        sa.Column('module', sa.String(50), nullable=True, comment='e.g. FND, AP, AR, GL, PO, INV, HCM'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'code_set_key', name='uq_ref_fusion_code_set_key'),
    )
    op.create_index('ix_ref_fusion_code_set_snapshot', 'ref_fusion_code_set', ['snapshot_id'])
    op.create_index('ix_ref_fusion_code_set_kind', 'ref_fusion_code_set', ['kind'])
    op.create_index('ix_ref_fusion_code_set_module', 'ref_fusion_code_set', ['module'])

    # ── 4. ref_fusion_hierarchy ────────────────────────────────────────
    op.create_table(
        'ref_fusion_hierarchy',
        _pk(), _snap_fk(),
        sa.Column('hierarchy_key', sa.String(200), nullable=False),
        sa.Column('kind', sa.String(30), nullable=False, server_default='ORG', comment='ORG, COST_CENTER, ACCOUNT, LOCATION, CATEGORY, CUSTOM'),
        sa.Column('hierarchy_name', sa.String(300), nullable=True),
        sa.Column('version_name', sa.String(100), nullable=True, comment='Tree version label'),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'hierarchy_key', name='uq_ref_fusion_hierarchy_key'),
    )
    op.create_index('ix_ref_fusion_hierarchy_snapshot', 'ref_fusion_hierarchy', ['snapshot_id'])
    op.create_index('ix_ref_fusion_hierarchy_kind', 'ref_fusion_hierarchy', ['kind'])

    # ── 5. ref_fusion_coa ──────────────────────────────────────────────
    op.create_table(
        'ref_fusion_coa',
        _pk(), _snap_fk(),
        sa.Column('coa_name', sa.String(200), nullable=False),
        sa.Column('coa_type', sa.String(30), nullable=True, comment='e.g. GL, COST, BUDGET'),
        sa.Column('segment_separator', sa.String(5), nullable=True, server_default='-'),
        sa.Column('num_segments', sa.Integer(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'coa_name', name='uq_ref_fusion_coa_snapshot_name'),
    )
    op.create_index('ix_ref_fusion_coa_snapshot', 'ref_fusion_coa', ['snapshot_id'])

    # ── 6. ref_fusion_location ─────────────────────────────────────────
    op.create_table(
        'ref_fusion_location',
        _pk(), _snap_fk(),
        sa.Column('location_code', sa.String(100), nullable=False),
        sa.Column('location_name', sa.String(300), nullable=True),
        sa.Column('location_type', sa.String(30), nullable=True, comment='OFFICE, WAREHOUSE, PLANT, VIRTUAL'),
        sa.Column('address_line_1', sa.String(500), nullable=True),
        sa.Column('address_line_2', sa.String(500), nullable=True),
        sa.Column('city', sa.String(200), nullable=True),
        sa.Column('state_province', sa.String(100), nullable=True),
        sa.Column('postal_code', sa.String(30), nullable=True),
        sa.Column('country_iso2', sa.String(2), nullable=True),
        sa.Column('region', sa.String(100), nullable=True),
        sa.Column('timezone', sa.String(50), nullable=True),
        sa.Column('latitude', sa.Float(), nullable=True),
        sa.Column('longitude', sa.Float(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'location_code', name='uq_ref_fusion_location_code'),
    )
    op.create_index('ix_ref_fusion_location_snapshot', 'ref_fusion_location', ['snapshot_id'])
    op.create_index('ix_ref_fusion_location_country', 'ref_fusion_location', ['country_iso2'])

    # ── 7. ref_fusion_item_org ─────────────────────────────────────────
    op.create_table(
        'ref_fusion_item_org',
        _pk(), _snap_fk(),
        sa.Column('org_code', sa.String(50), nullable=False),
        sa.Column('org_name', sa.String(300), nullable=True),
        sa.Column('org_type', sa.String(30), nullable=True, comment='MASTER, INVENTORY, MANUFACTURING'),
        sa.Column('is_master_org', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('legal_entity_name', sa.String(300), nullable=True, comment='Soft ref to legal entity'),
        sa.Column('country_code', sa.String(2), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'org_code', name='uq_ref_fusion_item_org_code'),
    )
    op.create_index('ix_ref_fusion_item_org_snapshot', 'ref_fusion_item_org', ['snapshot_id'])
    op.create_index('ix_ref_fusion_item_org_master', 'ref_fusion_item_org', ['is_master_org'])

    # ── 8. ref_fusion_uom ──────────────────────────────────────────────
    op.create_table(
        'ref_fusion_uom',
        _pk(), _snap_fk(),
        sa.Column('uom_code', sa.String(30), nullable=False),
        sa.Column('uom_name', sa.String(200), nullable=True),
        sa.Column('uom_class', sa.String(50), nullable=True, comment='e.g. Weight, Length, Volume, Time, Quantity'),
        sa.Column('base_uom_code', sa.String(30), nullable=True, comment='Base UOM for this class'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'uom_code', name='uq_ref_fusion_uom_code'),
    )
    op.create_index('ix_ref_fusion_uom_snapshot', 'ref_fusion_uom', ['snapshot_id'])
    op.create_index('ix_ref_fusion_uom_class', 'ref_fusion_uom', ['uom_class'])

    # ── 9. ref_fusion_uom_conversion (Gap G1) ──────────────────────────
    op.create_table(
        'ref_fusion_uom_conversion',
        _pk(), _snap_fk(),
        sa.Column('from_uom', sa.String(30), nullable=False),
        sa.Column('to_uom', sa.String(30), nullable=False),
        sa.Column('conversion_factor', sa.Float(), nullable=False),
        sa.Column('uom_class', sa.String(50), nullable=True, comment='NULL = inter-class conversion'),
        sa.Column('conversion_type', sa.String(30), nullable=True, comment='INTRA_CLASS, INTER_CLASS, ITEM_SPECIFIC'),
        sa.Column('item_number', sa.String(100), nullable=True, comment='Only for item-specific conversions'),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'from_uom', 'to_uom', name='uq_ref_fusion_uom_conv'),
    )
    op.create_index('ix_ref_fusion_uom_conv_snapshot', 'ref_fusion_uom_conversion', ['snapshot_id'])
    op.create_index('ix_ref_fusion_uom_conv_class', 'ref_fusion_uom_conversion', ['uom_class'])

    # ── 10. ref_fusion_category_set ────────────────────────────────────
    op.create_table(
        'ref_fusion_category_set',
        _pk(), _snap_fk(),
        sa.Column('category_set_name', sa.String(200), nullable=False),
        sa.Column('control_level', sa.String(30), nullable=True, comment='MASTER, ORG'),
        sa.Column('default_category_code', sa.String(100), nullable=True),
        sa.Column('functional_area', sa.String(50), nullable=True, comment='e.g. PURCHASING, INVENTORY, ORDER_MANAGEMENT'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'category_set_name', name='uq_ref_fusion_cat_set_name'),
    )
    op.create_index('ix_ref_fusion_cat_set_snapshot', 'ref_fusion_category_set', ['snapshot_id'])

    # ── 11. ref_fusion_department ──────────────────────────────────────
    op.create_table(
        'ref_fusion_department',
        _pk(), _snap_fk(),
        sa.Column('dept_code', sa.String(100), nullable=False),
        sa.Column('dept_name', sa.String(300), nullable=True),
        sa.Column('business_unit_name', sa.String(300), nullable=True, comment='Soft ref to business unit'),
        sa.Column('location_code', sa.String(100), nullable=True, comment='Soft ref to location'),
        sa.Column('manager_name', sa.String(200), nullable=True),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'dept_code', name='uq_ref_fusion_dept_code'),
    )
    op.create_index('ix_ref_fusion_dept_snapshot', 'ref_fusion_department', ['snapshot_id'])

    # ── 12. ref_fusion_job ─────────────────────────────────────────────
    op.create_table(
        'ref_fusion_job',
        _pk(), _snap_fk(),
        sa.Column('job_code', sa.String(100), nullable=False),
        sa.Column('job_name', sa.String(300), nullable=True),
        sa.Column('job_family', sa.String(200), nullable=True),
        sa.Column('job_function', sa.String(200), nullable=True),
        sa.Column('regular_temporary', sa.String(20), nullable=True, comment='REGULAR, TEMPORARY'),
        sa.Column('full_part_time', sa.String(20), nullable=True, comment='FULL_TIME, PART_TIME'),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'job_code', name='uq_ref_fusion_job_code'),
    )
    op.create_index('ix_ref_fusion_job_snapshot', 'ref_fusion_job', ['snapshot_id'])
    op.create_index('ix_ref_fusion_job_family', 'ref_fusion_job', ['job_family'])

    # ── 13. ref_fusion_grade ───────────────────────────────────────────
    op.create_table(
        'ref_fusion_grade',
        _pk(), _snap_fk(),
        sa.Column('grade_code', sa.String(100), nullable=False),
        sa.Column('grade_name', sa.String(300), nullable=True),
        sa.Column('grade_type', sa.String(30), nullable=True, comment='e.g. GRADE, GRADE_LADDER'),
        sa.Column('set_name', sa.String(200), nullable=True, comment='Grade set / legislative group'),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'grade_code', name='uq_ref_fusion_grade_code'),
    )
    op.create_index('ix_ref_fusion_grade_snapshot', 'ref_fusion_grade', ['snapshot_id'])
    op.create_index('ix_ref_fusion_grade_type', 'ref_fusion_grade', ['grade_type'])

    # ── 14. ref_fusion_position ────────────────────────────────────────
    op.create_table(
        'ref_fusion_position',
        _pk(), _snap_fk(),
        sa.Column('position_code', sa.String(100), nullable=False),
        sa.Column('position_name', sa.String(300), nullable=True),
        sa.Column('dept_code', sa.String(100), nullable=True, comment='Soft ref to department'),
        sa.Column('job_code', sa.String(100), nullable=True, comment='Soft ref to job'),
        sa.Column('grade_code', sa.String(100), nullable=True, comment='Soft ref to grade'),
        sa.Column('location_code', sa.String(100), nullable=True, comment='Soft ref to location'),
        sa.Column('business_unit_name', sa.String(300), nullable=True, comment='Soft ref to business unit'),
        sa.Column('headcount', sa.Integer(), nullable=True),
        sa.Column('fte', sa.Float(), nullable=True),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'position_code', name='uq_ref_fusion_position_code'),
    )
    op.create_index('ix_ref_fusion_position_snapshot', 'ref_fusion_position', ['snapshot_id'])
    op.create_index('ix_ref_fusion_position_dept', 'ref_fusion_position', ['dept_code'])

    # ── 15. ref_fusion_payment_term ────────────────────────────────────
    op.create_table(
        'ref_fusion_payment_term',
        _pk(), _snap_fk(),
        sa.Column('term_name', sa.String(200), nullable=False),
        sa.Column('term_type', sa.String(30), nullable=True, comment='IMMEDIATE, NET, DISCOUNT, INSTALLMENT'),
        sa.Column('due_days', sa.Integer(), nullable=True),
        sa.Column('discount_percent', sa.Float(), nullable=True),
        sa.Column('discount_days', sa.Integer(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'term_name', name='uq_ref_fusion_payment_term_name'),
    )
    op.create_index('ix_ref_fusion_payment_term_snapshot', 'ref_fusion_payment_term', ['snapshot_id'])

    # ── 16. ref_fusion_tax_code (expanded per Gap G3) ──────────────────
    op.create_table(
        'ref_fusion_tax_code',
        _pk(), _snap_fk(),
        sa.Column('tax_code', sa.String(100), nullable=False),
        sa.Column('tax_regime_code', sa.String(100), nullable=True, comment='Top-level tax regime'),
        sa.Column('tax_name', sa.String(300), nullable=True),
        sa.Column('tax_status_code', sa.String(50), nullable=True, comment='STANDARD, ZERO, EXEMPT, etc.'),
        sa.Column('tax_jurisdiction', sa.String(200), nullable=True, comment='Jurisdiction name or code'),
        sa.Column('tax_rate', sa.Float(), nullable=True),
        sa.Column('tax_type', sa.String(30), nullable=True, comment='VAT, GST, SALES, WITHHOLDING'),
        sa.Column('country_code', sa.String(2), nullable=True),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'tax_code', name='uq_ref_fusion_tax_code'),
    )
    op.create_index('ix_ref_fusion_tax_snapshot', 'ref_fusion_tax_code', ['snapshot_id'])
    op.create_index('ix_ref_fusion_tax_regime', 'ref_fusion_tax_code', ['tax_regime_code'])
    op.create_index('ix_ref_fusion_tax_country', 'ref_fusion_tax_code', ['country_code'])

    # ── 17. ref_fusion_bank ────────────────────────────────────────────
    op.create_table(
        'ref_fusion_bank',
        _pk(), _snap_fk(),
        sa.Column('bank_name', sa.String(300), nullable=False),
        sa.Column('bank_number', sa.String(50), nullable=True),
        sa.Column('bank_code', sa.String(50), nullable=True),
        sa.Column('country_code', sa.String(2), nullable=True),
        sa.Column('institution_type', sa.String(50), nullable=True, comment='BANK, CLEARING_HOUSE, etc.'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'bank_name', name='uq_ref_fusion_bank_name'),
    )
    op.create_index('ix_ref_fusion_bank_snapshot', 'ref_fusion_bank', ['snapshot_id'])
    op.create_index('ix_ref_fusion_bank_country', 'ref_fusion_bank', ['country_code'])

    # ── 18. ref_fusion_flexfield (Gap G2) ──────────────────────────────
    op.create_table(
        'ref_fusion_flexfield',
        _pk(), _snap_fk(),
        sa.Column('flexfield_code', sa.String(200), nullable=False),
        sa.Column('flexfield_name', sa.String(300), nullable=True),
        sa.Column('entity_name', sa.String(200), nullable=True, comment='Fusion entity this DFF/KFF extends'),
        sa.Column('flexfield_type', sa.String(10), nullable=False, server_default='DFF', comment='DFF = Descriptive, KFF = Key Flexfield'),
        sa.Column('module', sa.String(50), nullable=True, comment='e.g. AP, AR, GL, PO, INV, HCM'),
        sa.Column('context_segment_name', sa.String(100), nullable=True, comment='Context / structure-determining segment'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'flexfield_code', name='uq_ref_fusion_flexfield_code'),
    )
    op.create_index('ix_ref_fusion_flexfield_snapshot', 'ref_fusion_flexfield', ['snapshot_id'])
    op.create_index('ix_ref_fusion_flexfield_type', 'ref_fusion_flexfield', ['flexfield_type'])
    op.create_index('ix_ref_fusion_flexfield_module', 'ref_fusion_flexfield', ['module'])

    # ========================================================================
    # TIER 2 — FK to Tier 1 (7)
    # ========================================================================

    # ── 19. ref_fusion_business_unit (→ legal_entity) ──────────────────
    op.create_table(
        'ref_fusion_business_unit',
        _pk(), _snap_fk(),
        sa.Column('bu_name', sa.String(300), nullable=False),
        sa.Column('bu_short_name', sa.String(50), nullable=True),
        sa.Column('bu_type', sa.String(50), nullable=True, comment='e.g. PAYABLES, RECEIVABLES, GENERAL_LEDGER'),
        sa.Column('legal_entity_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_legal_entity.id', ondelete='SET NULL'), nullable=True),
        sa.Column('manager_name', sa.String(200), nullable=True),
        sa.Column('status', sa.String(20), nullable=True, comment='ACTIVE, INACTIVE'),
        sa.Column('start_date', sa.DateTime(), nullable=True),
        sa.Column('end_date', sa.DateTime(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'bu_name', name='uq_ref_fusion_bu_snapshot_name'),
    )
    op.create_index('ix_ref_fusion_bu_snapshot', 'ref_fusion_business_unit', ['snapshot_id'])
    op.create_index('ix_ref_fusion_bu_le', 'ref_fusion_business_unit', ['legal_entity_id'])
    op.create_index('ix_ref_fusion_bu_type', 'ref_fusion_business_unit', ['bu_type'])

    # ── 20. ref_fusion_code_value (→ code_set) ─────────────────────────
    op.create_table(
        'ref_fusion_code_value',
        _pk(), _snap_fk(),
        sa.Column('code_set_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_code_set.id', ondelete='CASCADE'), nullable=False),
        sa.Column('code', sa.String(200), nullable=False),
        sa.Column('meaning', sa.String(500), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('tag', sa.String(100), nullable=True, comment='Lookup tag for sub-grouping'),
        sa.Column('display_sequence', sa.Integer(), nullable=True),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('code_set_id', 'code', name='uq_ref_fusion_code_value_set_code'),
    )
    op.create_index('ix_ref_fusion_code_value_snapshot', 'ref_fusion_code_value', ['snapshot_id'])
    op.create_index('ix_ref_fusion_code_value_set', 'ref_fusion_code_value', ['code_set_id'])
    op.create_index('ix_ref_fusion_code_value_enabled', 'ref_fusion_code_value', ['is_enabled'])

    # ── 21. ref_fusion_hierarchy_node (→ hierarchy) ────────────────────
    op.create_table(
        'ref_fusion_hierarchy_node',
        _pk(), _snap_fk(),
        sa.Column('hierarchy_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_hierarchy.id', ondelete='CASCADE'), nullable=False),
        sa.Column('node_code', sa.String(100), nullable=False),
        sa.Column('node_name', sa.String(300), nullable=True),
        sa.Column('node_type', sa.String(30), nullable=True, comment='e.g. DETAIL, PARENT, ROOT'),
        sa.Column('is_leaf', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('hierarchy_id', 'node_code', name='uq_ref_fusion_hier_node_code'),
    )
    op.create_index('ix_ref_fusion_hier_node_snapshot', 'ref_fusion_hierarchy_node', ['snapshot_id'])
    op.create_index('ix_ref_fusion_hier_node_hier', 'ref_fusion_hierarchy_node', ['hierarchy_id'])

    # ── 22. ref_fusion_coa_segment (→ coa) ─────────────────────────────
    op.create_table(
        'ref_fusion_coa_segment',
        _pk(), _snap_fk(),
        sa.Column('coa_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_coa.id', ondelete='CASCADE'), nullable=False),
        sa.Column('segment_number', sa.Integer(), nullable=False),
        sa.Column('segment_name', sa.String(100), nullable=False),
        sa.Column('segment_label', sa.String(100), nullable=True),
        sa.Column('value_set_key', sa.String(200), nullable=True, comment='Link to code_set_key in ref_fusion_code_set'),
        sa.Column('max_length', sa.Integer(), nullable=True),
        sa.Column('is_qualifier', sa.Boolean(), nullable=False, server_default='false',
                  comment='True if natural account, balancing, cost center, etc. qualifier'),
        sa.Column('qualifier_type', sa.String(30), nullable=True,
                  comment='NATURAL_ACCOUNT, BALANCING, COST_CENTER, INTERCOMPANY, SECONDARY_TRACKING'),
        sa.Column('description', sa.Text(), nullable=True),
        *_ts(),
        sa.UniqueConstraint('coa_id', 'segment_number', name='uq_ref_fusion_coa_seg_number'),
    )
    op.create_index('ix_ref_fusion_coa_seg_snapshot', 'ref_fusion_coa_segment', ['snapshot_id'])
    op.create_index('ix_ref_fusion_coa_seg_coa', 'ref_fusion_coa_segment', ['coa_id'])

    # ── 23. ref_fusion_category (→ category_set) ──────────────────────
    op.create_table(
        'ref_fusion_category',
        _pk(), _snap_fk(),
        sa.Column('category_set_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_category_set.id', ondelete='CASCADE'), nullable=False),
        sa.Column('category_code', sa.String(100), nullable=False),
        sa.Column('category_name', sa.String(300), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('category_set_id', 'category_code', name='uq_ref_fusion_cat_code'),
    )
    op.create_index('ix_ref_fusion_cat_snapshot', 'ref_fusion_category', ['snapshot_id'])
    op.create_index('ix_ref_fusion_cat_set', 'ref_fusion_category', ['category_set_id'])

    # ── 24. ref_fusion_bank_branch (→ bank) ────────────────────────────
    op.create_table(
        'ref_fusion_bank_branch',
        _pk(), _snap_fk(),
        sa.Column('bank_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_bank.id', ondelete='CASCADE'), nullable=False),
        sa.Column('branch_name', sa.String(300), nullable=False),
        sa.Column('branch_number', sa.String(50), nullable=True),
        sa.Column('swift_code', sa.String(11), nullable=True),
        sa.Column('ifsc_code', sa.String(20), nullable=True),
        sa.Column('sort_code', sa.String(20), nullable=True),
        sa.Column('routing_number', sa.String(20), nullable=True),
        sa.Column('address_line_1', sa.String(500), nullable=True),
        sa.Column('city', sa.String(200), nullable=True),
        sa.Column('country_code', sa.String(2), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        *_ts(),
        sa.UniqueConstraint('bank_id', 'branch_name', name='uq_ref_fusion_bank_branch_name'),
    )
    op.create_index('ix_ref_fusion_bank_branch_snapshot', 'ref_fusion_bank_branch', ['snapshot_id'])
    op.create_index('ix_ref_fusion_bank_branch_bank', 'ref_fusion_bank_branch', ['bank_id'])
    op.create_index('ix_ref_fusion_bank_branch_swift', 'ref_fusion_bank_branch', ['swift_code'])

    # ── 25. ref_fusion_flexfield_segment (→ flexfield) ─────────────────
    op.create_table(
        'ref_fusion_flexfield_segment',
        _pk(), _snap_fk(),
        sa.Column('flexfield_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_flexfield.id', ondelete='CASCADE'), nullable=False),
        sa.Column('segment_code', sa.String(100), nullable=False),
        sa.Column('segment_name', sa.String(200), nullable=True),
        sa.Column('segment_number', sa.Integer(), nullable=False),
        sa.Column('column_name', sa.String(100), nullable=True, comment='DB column (e.g. ATTRIBUTE1)'),
        sa.Column('value_set_key', sa.String(200), nullable=True, comment='Link to code_set_key in ref_fusion_code_set'),
        sa.Column('data_type', sa.String(20), nullable=True, comment='VARCHAR2, NUMBER, DATE'),
        sa.Column('max_length', sa.Integer(), nullable=True),
        sa.Column('is_required', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_displayed', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('context_value', sa.String(200), nullable=True, comment='Context code this segment belongs to (NULL = global)'),
        sa.Column('default_value', sa.String(500), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        *_ts(),
        sa.UniqueConstraint('flexfield_id', 'segment_code', name='uq_ref_fusion_ff_seg_code'),
    )
    op.create_index('ix_ref_fusion_ff_seg_snapshot', 'ref_fusion_flexfield_segment', ['snapshot_id'])
    op.create_index('ix_ref_fusion_ff_seg_flexfield', 'ref_fusion_flexfield_segment', ['flexfield_id'])

    # ========================================================================
    # TIER 3 — FK to Tier 2 or multiple Tier 1 tables (6)
    # ========================================================================

    # ── 26. ref_fusion_bu_le_map (→ business_unit + legal_entity) ──────
    op.create_table(
        'ref_fusion_bu_le_map',
        _pk(), _snap_fk(),
        sa.Column('bu_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_business_unit.id', ondelete='CASCADE'), nullable=False),
        sa.Column('legal_entity_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_legal_entity.id', ondelete='CASCADE'), nullable=False),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'bu_id', 'legal_entity_id', name='uq_ref_fusion_bu_le_map'),
    )
    op.create_index('ix_ref_fusion_bu_le_snapshot', 'ref_fusion_bu_le_map', ['snapshot_id'])
    op.create_index('ix_ref_fusion_bu_le_bu', 'ref_fusion_bu_le_map', ['bu_id'])
    op.create_index('ix_ref_fusion_bu_le_le', 'ref_fusion_bu_le_map', ['legal_entity_id'])

    # ── 27. ref_fusion_ledger_le_map (→ ledger + legal_entity) ─────────
    op.create_table(
        'ref_fusion_ledger_le_map',
        _pk(), _snap_fk(),
        sa.Column('ledger_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_ledger.id', ondelete='CASCADE'), nullable=False),
        sa.Column('legal_entity_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_legal_entity.id', ondelete='CASCADE'), nullable=False),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        *_ts(),
        sa.UniqueConstraint('snapshot_id', 'ledger_id', 'legal_entity_id', name='uq_ref_fusion_ledger_le_map'),
    )
    op.create_index('ix_ref_fusion_ledger_le_snapshot', 'ref_fusion_ledger_le_map', ['snapshot_id'])
    op.create_index('ix_ref_fusion_ledger_le_ledger', 'ref_fusion_ledger_le_map', ['ledger_id'])
    op.create_index('ix_ref_fusion_ledger_le_le', 'ref_fusion_ledger_le_map', ['legal_entity_id'])

    # ── 28. ref_fusion_hierarchy_edge (→ hierarchy + hierarchy_node) ───
    op.create_table(
        'ref_fusion_hierarchy_edge',
        _pk(), _snap_fk(),
        sa.Column('hierarchy_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_hierarchy.id', ondelete='CASCADE'), nullable=False),
        sa.Column('parent_node_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_hierarchy_node.id', ondelete='CASCADE'), nullable=False),
        sa.Column('child_node_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_hierarchy_node.id', ondelete='CASCADE'), nullable=False),
        sa.Column('depth', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        *_ts(),
        sa.UniqueConstraint('hierarchy_id', 'parent_node_id', 'child_node_id', name='uq_ref_fusion_hier_edge'),
    )
    op.create_index('ix_ref_fusion_hier_edge_snapshot', 'ref_fusion_hierarchy_edge', ['snapshot_id'])
    op.create_index('ix_ref_fusion_hier_edge_hier', 'ref_fusion_hierarchy_edge', ['hierarchy_id'])
    op.create_index('ix_ref_fusion_hier_edge_parent', 'ref_fusion_hierarchy_edge', ['parent_node_id'])
    op.create_index('ix_ref_fusion_hier_edge_child', 'ref_fusion_hierarchy_edge', ['child_node_id'])

    # ── 29. ref_fusion_segment_value (→ coa_segment) ──────────────────
    op.create_table(
        'ref_fusion_segment_value',
        _pk(), _snap_fk(),
        sa.Column('segment_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_coa_segment.id', ondelete='CASCADE'), nullable=False),
        sa.Column('value', sa.String(100), nullable=False),
        sa.Column('description', sa.String(500), nullable=True),
        sa.Column('account_type', sa.String(30), nullable=True, comment='ASSET, LIABILITY, EXPENSE, REVENUE, EQUITY'),
        sa.Column('effective_start_date', sa.DateTime(), nullable=True),
        sa.Column('effective_end_date', sa.DateTime(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('is_summary', sa.Boolean(), nullable=False, server_default='false',
                  comment='True = parent node, False = detail/posting level'),
        *_ts(),
        sa.UniqueConstraint('segment_id', 'value', name='uq_ref_fusion_seg_value'),
    )
    op.create_index('ix_ref_fusion_seg_val_snapshot', 'ref_fusion_segment_value', ['snapshot_id'])
    op.create_index('ix_ref_fusion_seg_val_segment', 'ref_fusion_segment_value', ['segment_id'])
    op.create_index('ix_ref_fusion_seg_val_enabled', 'ref_fusion_segment_value', ['is_enabled'])

    # ── 30. ref_fusion_code_value_alias (→ code_value) ─────────────────
    op.create_table(
        'ref_fusion_code_value_alias',
        _pk(), _snap_fk(),
        sa.Column('code_value_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_code_value.id', ondelete='CASCADE'), nullable=False),
        sa.Column('alias_text', sa.String(500), nullable=False),
        sa.Column('alias_type', sa.String(30), nullable=False, server_default='SYNONYM',
                  comment='SYNONYM, SOURCE_CODE, ABBREVIATION'),
        sa.Column('source_system', sa.String(100), nullable=True),
        *_ts(),
        sa.UniqueConstraint('code_value_id', 'alias_text', name='uq_ref_fusion_cv_alias_text'),
    )
    op.create_index('ix_ref_fusion_cv_alias_snapshot', 'ref_fusion_code_value_alias', ['snapshot_id'])
    op.create_index('ix_ref_fusion_cv_alias_value', 'ref_fusion_code_value_alias', ['code_value_id'])

    # ── 31. ref_fusion_code_value_attr (→ code_value) ──────────────────
    op.create_table(
        'ref_fusion_code_value_attr',
        _pk(), _snap_fk(),
        sa.Column('code_value_id', UUID(as_uuid=True),
                  sa.ForeignKey('ref_fusion_code_value.id', ondelete='CASCADE'), nullable=False),
        sa.Column('attr_key', sa.String(100), nullable=False),
        sa.Column('attr_value', sa.Text(), nullable=True),
        sa.Column('attr_type', sa.String(30), nullable=True, comment='STRING, NUMBER, DATE, BOOLEAN'),
        *_ts(),
        sa.UniqueConstraint('code_value_id', 'attr_key', name='uq_ref_fusion_cv_attr_key'),
    )
    op.create_index('ix_ref_fusion_cv_attr_snapshot', 'ref_fusion_code_value_attr', ['snapshot_id'])
    op.create_index('ix_ref_fusion_cv_attr_value', 'ref_fusion_code_value_attr', ['code_value_id'])


def downgrade() -> None:
    # Drop in reverse tier order (3 → 2 → 1)

    # Tier 3
    op.drop_table('ref_fusion_code_value_attr')
    op.drop_table('ref_fusion_code_value_alias')
    op.drop_table('ref_fusion_segment_value')
    op.drop_table('ref_fusion_hierarchy_edge')
    op.drop_table('ref_fusion_ledger_le_map')
    op.drop_table('ref_fusion_bu_le_map')

    # Tier 2
    op.drop_table('ref_fusion_flexfield_segment')
    op.drop_table('ref_fusion_bank_branch')
    op.drop_table('ref_fusion_category')
    op.drop_table('ref_fusion_coa_segment')
    op.drop_table('ref_fusion_hierarchy_node')
    op.drop_table('ref_fusion_code_value')
    op.drop_table('ref_fusion_business_unit')

    # Tier 1
    op.drop_table('ref_fusion_flexfield')
    op.drop_table('ref_fusion_bank')
    op.drop_table('ref_fusion_tax_code')
    op.drop_table('ref_fusion_payment_term')
    op.drop_table('ref_fusion_position')
    op.drop_table('ref_fusion_grade')
    op.drop_table('ref_fusion_job')
    op.drop_table('ref_fusion_department')
    op.drop_table('ref_fusion_category_set')
    op.drop_table('ref_fusion_uom_conversion')
    op.drop_table('ref_fusion_uom')
    op.drop_table('ref_fusion_item_org')
    op.drop_table('ref_fusion_location')
    op.drop_table('ref_fusion_coa')
    op.drop_table('ref_fusion_hierarchy')
    op.drop_table('ref_fusion_code_set')
    op.drop_table('ref_fusion_legal_entity')
    op.drop_table('ref_fusion_ledger')
