-- ============================================================================
-- DataForge AI - Field Thesaurus: Handler-Expected Aliases
-- Adds _original/_clean variants used by rule handlers to existing groups,
-- plus new groups (Address Line 2, State/Province, Business Unit, etc.)
-- Date: 2026-02-20
-- ============================================================================
--
-- Rule handlers reference field names like address1_original, email_clean,
-- phone_original — but source tables use raw names (address1, email, phone).
-- This seed bridges that gap by adding handler-expected aliases to the
-- column alias thesaurus.
--
-- IMPORTANT: Run AFTER seed 10 (which creates base alias groups).
-- Idempotent — uses ON CONFLICT DO NOTHING.
-- ============================================================================

BEGIN;

-- ============================================================================
-- ADD HANDLER ALIASES TO EXISTING GROUPS
-- ============================================================================

-- Address Line 1 (group 0003) — add _original/_clean + addr1
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0003-000000000001', 'ca000000-0000-0000-0001-000000000003', 'address1_original'),
    ('ce100000-0000-0000-0003-000000000002', 'ca000000-0000-0000-0001-000000000003', 'address1_clean'),
    ('ce100000-0000-0000-0003-000000000003', 'ca000000-0000-0000-0001-000000000003', 'addr1')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- City (group 0004) — add _original/_clean
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0004-000000000001', 'ca000000-0000-0000-0001-000000000004', 'city_original'),
    ('ce100000-0000-0000-0004-000000000002', 'ca000000-0000-0000-0001-000000000004', 'city_clean')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Country (group 0005) — add _original/_clean
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0005-000000000001', 'ca000000-0000-0000-0001-000000000005', 'country_original'),
    ('ce100000-0000-0000-0005-000000000002', 'ca000000-0000-0000-0001-000000000005', 'country_clean')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Postal Code (group 0006) — add _clean variants
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0006-000000000001', 'ca000000-0000-0000-0001-000000000006', 'postal_code_clean'),
    ('ce100000-0000-0000-0006-000000000002', 'ca000000-0000-0000-0001-000000000006', 'zip_clean')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Supplier Name (group 0001) — add entity_name variants, company_name, party
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0001-000000000001', 'ca000000-0000-0000-0001-000000000001', 'entity_name_original'),
    ('ce100000-0000-0000-0001-000000000002', 'ca000000-0000-0000-0001-000000000001', 'entity_name_clean'),
    ('ce100000-0000-0000-0001-000000000003', 'ca000000-0000-0000-0001-000000000001', 'company_name'),
    ('ce100000-0000-0000-0001-000000000004', 'ca000000-0000-0000-0001-000000000001', 'name'),
    ('ce100000-0000-0000-0001-000000000005', 'ca000000-0000-0000-0001-000000000001', 'party_name'),
    ('ce100000-0000-0000-0001-000000000006', 'ca000000-0000-0000-0001-000000000001', 'party')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Supplier Number (group 0002) — add legacy_number variants
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0002-000000000001', 'ca000000-0000-0000-0001-000000000002', 'legacy_number'),
    ('ce100000-0000-0000-0002-000000000002', 'ca000000-0000-0000-0001-000000000002', 'legacy_supplier_number')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Email Address (group 0011) — add _original/_clean
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0011-000000000001', 'ca000000-0000-0000-0001-000000000011', 'email_original'),
    ('ce100000-0000-0000-0011-000000000002', 'ca000000-0000-0000-0001-000000000011', 'email_clean')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Phone Number (group 0012) — add _original/_clean
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0012-000000000001', 'ca000000-0000-0000-0001-000000000012', 'phone_original'),
    ('ce100000-0000-0000-0012-000000000002', 'ca000000-0000-0000-0001-000000000012', 'phone_clean')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Tax Registration Number (group 0013) — add _original, ein, abn
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0013-000000000001', 'ca000000-0000-0000-0001-000000000013', 'tax_registration_original'),
    ('ce100000-0000-0000-0013-000000000002', 'ca000000-0000-0000-0001-000000000013', 'ein'),
    ('ce100000-0000-0000-0013-000000000003', 'ca000000-0000-0000-0001-000000000013', 'abn')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- NEW GROUPS: Address Line 2, State/Province, Business Unit, Contact, Attention
-- ============================================================================

-- Address Line 2
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000020',
    'Address Line 2',
    'Column name variants for secondary address line'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0020-000000000001', 'ca000000-0000-0000-0001-000000000020', 'address2'),
    ('ce100000-0000-0000-0020-000000000002', 'ca000000-0000-0000-0001-000000000020', 'address2_original'),
    ('ce100000-0000-0000-0020-000000000003', 'ca000000-0000-0000-0001-000000000020', 'address2_clean'),
    ('ce100000-0000-0000-0020-000000000004', 'ca000000-0000-0000-0001-000000000020', 'address_line_2'),
    ('ce100000-0000-0000-0020-000000000005', 'ca000000-0000-0000-0001-000000000020', 'address_line2'),
    ('ce100000-0000-0000-0020-000000000006', 'ca000000-0000-0000-0001-000000000020', 'addr2'),
    ('ce100000-0000-0000-0020-000000000007', 'ca000000-0000-0000-0001-000000000020', 'suite'),
    ('ce100000-0000-0000-0020-000000000008', 'ca000000-0000-0000-0001-000000000020', 'unit'),
    ('ce100000-0000-0000-0020-000000000009', 'ca000000-0000-0000-0001-000000000020', 'addr_line_2')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- State / Province
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000021',
    'State / Province',
    'Column name variants for state, province, or region fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0021-000000000001', 'ca000000-0000-0000-0001-000000000021', 'state'),
    ('ce100000-0000-0000-0021-000000000002', 'ca000000-0000-0000-0001-000000000021', 'state_original'),
    ('ce100000-0000-0000-0021-000000000003', 'ca000000-0000-0000-0001-000000000021', 'state_clean'),
    ('ce100000-0000-0000-0021-000000000004', 'ca000000-0000-0000-0001-000000000021', 'province'),
    ('ce100000-0000-0000-0021-000000000005', 'ca000000-0000-0000-0001-000000000021', 'region'),
    ('ce100000-0000-0000-0021-000000000006', 'ca000000-0000-0000-0001-000000000021', 'state_province'),
    ('ce100000-0000-0000-0021-000000000007', 'ca000000-0000-0000-0001-000000000021', 'state_code')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Business Unit
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000022',
    'Business Unit',
    'Column name variants for business unit / operating company code fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0022-000000000001', 'ca000000-0000-0000-0001-000000000022', 'bu'),
    ('ce100000-0000-0000-0022-000000000002', 'ca000000-0000-0000-0001-000000000022', 'business_unit'),
    ('ce100000-0000-0000-0022-000000000003', 'ca000000-0000-0000-0001-000000000022', 'opco_code'),
    ('ce100000-0000-0000-0022-000000000004', 'ca000000-0000-0000-0001-000000000022', 'operating_company_code'),
    ('ce100000-0000-0000-0022-000000000005', 'ca000000-0000-0000-0001-000000000022', 'opco'),
    ('ce100000-0000-0000-0022-000000000006', 'ca000000-0000-0000-0001-000000000022', 'org_code')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Contact Name
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000023',
    'Contact Name',
    'Column name variants for contact person / name fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0023-000000000001', 'ca000000-0000-0000-0001-000000000023', 'contact_name'),
    ('ce100000-0000-0000-0023-000000000002', 'ca000000-0000-0000-0001-000000000023', 'contact_person'),
    ('ce100000-0000-0000-0023-000000000003', 'ca000000-0000-0000-0001-000000000023', 'first_name'),
    ('ce100000-0000-0000-0023-000000000004', 'ca000000-0000-0000-0001-000000000023', 'last_name')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Attention
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000024',
    'Attention',
    'Column name variants for attention/care-of address fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce100000-0000-0000-0024-000000000001', 'ca000000-0000-0000-0001-000000000024', 'attention'),
    ('ce100000-0000-0000-0024-000000000002', 'ca000000-0000-0000-0001-000000000024', 'attn'),
    ('ce100000-0000-0000-0024-000000000003', 'ca000000-0000-0000-0001-000000000024', 'care_of'),
    ('ce100000-0000-0000-0024-000000000004', 'ca000000-0000-0000-0001-000000000024', 'c_o')
ON CONFLICT (group_id, col_name) DO NOTHING;

COMMIT;
