"""Create global reference tables in Platform DB.

9 ref_global_* tables for ISO/industry-standard reference data
available across all projects for validation and transformation rules:
- ref_global_country (ISO 3166-1)
- ref_global_currency (ISO 4217)
- ref_global_language (ISO 639-1)
- ref_global_subdivision (ISO 3166-2)
- ref_global_phone_format (ITU-T E.164)
- ref_global_postal_format (UPU S42)
- ref_global_tax_id_format (country-specific)
- ref_global_uom (UNECE Rec 20)
- ref_global_industry_code (UNSPSC/NAICS/HS/SIC)

Revision ID: 20260303_0059_global_reference_tables
Revises: 20260303_0058_add_pipeline_stage_to_rules
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = '20260303_0059_global_reference_tables'
down_revision = '20260303_0058_add_pipeline_stage_to_rules'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── ref_global_country ──────────────────────────────────────────────
    op.create_table(
        'ref_global_country',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('country_code_a2', sa.String(2), nullable=False),
        sa.Column('country_code_a3', sa.String(3), nullable=False),
        sa.Column('numeric_code', sa.String(3), nullable=True),
        sa.Column('country_name', sa.String(200), nullable=False),
        sa.Column('official_name', sa.String(500), nullable=True),
        sa.Column('region', sa.String(100), nullable=True),
        sa.Column('sub_region', sa.String(100), nullable=True),
        sa.Column('intermediate_region', sa.String(100), nullable=True),
        sa.Column('capital', sa.String(200), nullable=True),
        sa.Column('currency_code', sa.String(3), nullable=True),
        sa.Column('dialing_code', sa.String(20), nullable=True),
        sa.Column('tld', sa.String(10), nullable=True),
        sa.Column('oracle_territory_code', sa.String(10), nullable=True),
        sa.Column('address_style', sa.String(20), nullable=True),
        sa.Column('is_eu_member', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('is_un_member', sa.Boolean(), nullable=True, server_default='true'),
        sa.Column('is_independent', sa.Boolean(), nullable=True, server_default='true'),
        sa.Column('developed_status', sa.String(20), nullable=True),
        sa.Column('primary_language_code', sa.String(5), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('country_code_a2', name='uq_ref_global_country_a2'),
    )
    op.create_index('ix_ref_global_country_a2', 'ref_global_country', ['country_code_a2'])
    op.create_index('ix_ref_global_country_region', 'ref_global_country', ['region'])
    op.create_index('ix_ref_global_country_active', 'ref_global_country', ['is_active'])
    op.create_index('ix_ref_global_country_created_at', 'ref_global_country', ['created_at'])
    op.create_index('ix_ref_global_country_updated_at', 'ref_global_country', ['updated_at'])

    # ── ref_global_currency ─────────────────────────────────────────────
    op.create_table(
        'ref_global_currency',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('currency_code', sa.String(3), nullable=False),
        sa.Column('numeric_code', sa.String(3), nullable=True),
        sa.Column('currency_name', sa.String(200), nullable=False),
        sa.Column('minor_unit', sa.Integer(), nullable=True),
        sa.Column('symbol', sa.String(10), nullable=True),
        sa.Column('used_by_countries', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('currency_code', name='uq_ref_global_currency_code'),
    )
    op.create_index('ix_ref_global_currency_code', 'ref_global_currency', ['currency_code'])
    op.create_index('ix_ref_global_currency_active', 'ref_global_currency', ['is_active'])
    op.create_index('ix_ref_global_currency_created_at', 'ref_global_currency', ['created_at'])
    op.create_index('ix_ref_global_currency_updated_at', 'ref_global_currency', ['updated_at'])

    # ── ref_global_language ─────────────────────────────────────────────
    op.create_table(
        'ref_global_language',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('language_code', sa.String(5), nullable=False),
        sa.Column('language_code_3', sa.String(5), nullable=True),
        sa.Column('language_name', sa.String(200), nullable=False),
        sa.Column('native_name', sa.String(200), nullable=True),
        sa.Column('script_direction', sa.String(3), nullable=True),
        sa.Column('used_by_countries', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('language_code', name='uq_ref_global_language_code'),
    )
    op.create_index('ix_ref_global_language_code', 'ref_global_language', ['language_code'])
    op.create_index('ix_ref_global_language_active', 'ref_global_language', ['is_active'])
    op.create_index('ix_ref_global_language_created_at', 'ref_global_language', ['created_at'])
    op.create_index('ix_ref_global_language_updated_at', 'ref_global_language', ['updated_at'])

    # ── ref_global_subdivision ──────────────────────────────────────────
    op.create_table(
        'ref_global_subdivision',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('subdivision_code', sa.String(10), nullable=False),
        sa.Column('country_code_a2', sa.String(2), nullable=False),
        sa.Column('subdivision_name', sa.String(200), nullable=False),
        sa.Column('subdivision_type', sa.String(50), nullable=True),
        sa.Column('oracle_state_code', sa.String(20), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('subdivision_code', name='uq_ref_global_subdivision_code'),
    )
    op.create_index('ix_ref_global_subdivision_code', 'ref_global_subdivision', ['subdivision_code'])
    op.create_index('ix_ref_global_subdivision_country', 'ref_global_subdivision', ['country_code_a2'])
    op.create_index('ix_ref_global_subdivision_active', 'ref_global_subdivision', ['is_active'])
    op.create_index('ix_ref_global_subdivision_created_at', 'ref_global_subdivision', ['created_at'])
    op.create_index('ix_ref_global_subdivision_updated_at', 'ref_global_subdivision', ['updated_at'])

    # ── ref_global_phone_format ─────────────────────────────────────────
    op.create_table(
        'ref_global_phone_format',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('country_code_a2', sa.String(2), nullable=False),
        sa.Column('country_name', sa.String(200), nullable=False),
        sa.Column('dialing_code', sa.String(20), nullable=True),
        sa.Column('phone_format', sa.String(50), nullable=True),
        sa.Column('phone_regex', sa.String(200), nullable=True),
        sa.Column('mobile_format', sa.String(50), nullable=True),
        sa.Column('mobile_regex', sa.String(200), nullable=True),
        sa.Column('landline_format', sa.String(50), nullable=True),
        sa.Column('total_digits', sa.String(10), nullable=True),
        sa.Column('trunk_prefix', sa.String(5), nullable=True),
        sa.Column('example_mobile', sa.String(30), nullable=True),
        sa.Column('example_landline', sa.String(30), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('country_code_a2', name='uq_ref_global_phone_format_a2'),
    )
    op.create_index('ix_ref_global_phone_format_a2', 'ref_global_phone_format', ['country_code_a2'])
    op.create_index('ix_ref_global_phone_format_created_at', 'ref_global_phone_format', ['created_at'])
    op.create_index('ix_ref_global_phone_format_updated_at', 'ref_global_phone_format', ['updated_at'])

    # ── ref_global_postal_format ────────────────────────────────────────
    op.create_table(
        'ref_global_postal_format',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('country_code_a2', sa.String(2), nullable=False),
        sa.Column('country_name', sa.String(200), nullable=False),
        sa.Column('postal_code_name', sa.String(50), nullable=True),
        sa.Column('format', sa.String(100), nullable=True),
        sa.Column('regex', sa.String(200), nullable=True),
        sa.Column('length', sa.String(20), nullable=True),
        sa.Column('example', sa.String(30), nullable=True),
        sa.Column('has_subdivision_prefix', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('oracle_address_field', sa.String(50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('country_code_a2', name='uq_ref_global_postal_format_a2'),
    )
    op.create_index('ix_ref_global_postal_format_a2', 'ref_global_postal_format', ['country_code_a2'])
    op.create_index('ix_ref_global_postal_format_created_at', 'ref_global_postal_format', ['created_at'])
    op.create_index('ix_ref_global_postal_format_updated_at', 'ref_global_postal_format', ['updated_at'])

    # ── ref_global_tax_id_format ────────────────────────────────────────
    op.create_table(
        'ref_global_tax_id_format',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('country_code_a2', sa.String(2), nullable=False),
        sa.Column('country_name', sa.String(200), nullable=False),
        sa.Column('tax_id_type', sa.String(20), nullable=False),
        sa.Column('tax_id_name', sa.String(200), nullable=False),
        sa.Column('issued_to', sa.String(20), nullable=True),
        sa.Column('format', sa.String(100), nullable=True),
        sa.Column('regex', sa.String(200), nullable=True),
        sa.Column('length', sa.String(20), nullable=True),
        sa.Column('has_check_digit', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('example', sa.String(50), nullable=True),
        sa.Column('oracle_field', sa.String(50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('country_code_a2', 'tax_id_type', name='uq_ref_global_tax_id_country_type'),
    )
    op.create_index('ix_ref_global_tax_id_country', 'ref_global_tax_id_format', ['country_code_a2'])
    op.create_index('ix_ref_global_tax_id_type', 'ref_global_tax_id_format', ['tax_id_type'])
    op.create_index('ix_ref_global_tax_id_created_at', 'ref_global_tax_id_format', ['created_at'])
    op.create_index('ix_ref_global_tax_id_updated_at', 'ref_global_tax_id_format', ['updated_at'])

    # ── ref_global_uom ──────────────────────────────────────────────────
    op.create_table(
        'ref_global_uom',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('uom_code', sa.String(10), nullable=False),
        sa.Column('uom_symbol', sa.String(10), nullable=True),
        sa.Column('uom_name', sa.String(200), nullable=False),
        sa.Column('uom_category', sa.String(50), nullable=True),
        sa.Column('is_si_base', sa.Boolean(), nullable=True, server_default='false'),
        sa.Column('conversion_factor', sa.String(50), nullable=True),
        sa.Column('base_uom', sa.String(10), nullable=True),
        sa.Column('oracle_uom_code', sa.String(20), nullable=True),
        sa.Column('iso_standard', sa.String(50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('uom_code', name='uq_ref_global_uom_code'),
    )
    op.create_index('ix_ref_global_uom_code', 'ref_global_uom', ['uom_code'])
    op.create_index('ix_ref_global_uom_category', 'ref_global_uom', ['uom_category'])
    op.create_index('ix_ref_global_uom_active', 'ref_global_uom', ['is_active'])
    op.create_index('ix_ref_global_uom_created_at', 'ref_global_uom', ['created_at'])
    op.create_index('ix_ref_global_uom_updated_at', 'ref_global_uom', ['updated_at'])

    # ── ref_global_industry_code ────────────────────────────────────────
    op.create_table(
        'ref_global_industry_code',
        sa.Column('id', UUID(as_uuid=False), primary_key=True, nullable=False),
        sa.Column('scheme', sa.String(20), nullable=False),
        sa.Column('code', sa.String(50), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('parent_code', sa.String(50), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', UUID(as_uuid=False), nullable=True),
        sa.Column('updated_by', UUID(as_uuid=False), nullable=True),
        sa.UniqueConstraint('scheme', 'code', name='uq_ref_global_industry_scheme_code'),
    )
    op.create_index('ix_ref_global_industry_scheme', 'ref_global_industry_code', ['scheme'])
    op.create_index('ix_ref_global_industry_code', 'ref_global_industry_code', ['code'])
    op.create_index('ix_ref_global_industry_active', 'ref_global_industry_code', ['is_active'])
    op.create_index('ix_ref_global_industry_created_at', 'ref_global_industry_code', ['created_at'])
    op.create_index('ix_ref_global_industry_updated_at', 'ref_global_industry_code', ['updated_at'])


def downgrade() -> None:
    op.drop_table('ref_global_industry_code')
    op.drop_table('ref_global_uom')
    op.drop_table('ref_global_tax_id_format')
    op.drop_table('ref_global_postal_format')
    op.drop_table('ref_global_phone_format')
    op.drop_table('ref_global_subdivision')
    op.drop_table('ref_global_language')
    op.drop_table('ref_global_currency')
    op.drop_table('ref_global_country')
