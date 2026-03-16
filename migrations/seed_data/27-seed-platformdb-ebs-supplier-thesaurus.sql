-- ============================================================================
-- DataForge AI - EBS Supplier Field Thesaurus: Legacy Column Name Aliases
-- Improves auto-mapping coverage for EBS Vendor Listing source files
-- Date: 2026-03-08
-- ============================================================================
--
-- EBS vendor exports use column names like "Address 1", "ZIP Code",
-- "Country/Region Code", "Phone No." which, after normalization, become
-- address_1, zip_code, country_region_code, phone_no — these don't match
-- Oracle Fusion target fields (AddressLine1, PostalCode, Country, PhoneNumber)
-- without explicit thesaurus coverage.
--
-- This seed bridges that gap for EBS → Fusion supplier migrations.
--
-- IMPORTANT: Run AFTER seeds 10 and 26 (which create base alias groups).
-- Idempotent — uses ON CONFLICT DO NOTHING.
-- ============================================================================

BEGIN;

-- ============================================================================
-- ENHANCE EXISTING GROUPS WITH EBS-SPECIFIC VARIANTS
-- ============================================================================

-- Supplier Name (group 0001) — EBS uses "Supplier Name (VENDOR_NAME)" header
-- After normalization: supplier_name__vendor_name_ or supplier_name_vendor_name
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0001-000000000001', 'ca000000-0000-0000-0001-000000000001', 'supplier_name__vendor_name_'),
    ('ce270000-0000-0000-0001-000000000002', 'ca000000-0000-0000-0001-000000000001', 'supplier_name_vendor_name'),
    ('ce270000-0000-0000-0001-000000000003', 'ca000000-0000-0000-0001-000000000001', 'vendor_name_alt'),
    ('ce270000-0000-0000-0001-000000000004', 'ca000000-0000-0000-0001-000000000001', 'supplier_name_alt')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Address Line 1 (group 0003) — EBS uses "Address 1" → address_1
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0003-000000000001', 'ca000000-0000-0000-0001-000000000003', 'address_1'),
    ('ce270000-0000-0000-0003-000000000002', 'ca000000-0000-0000-0001-000000000003', 'addr_1'),
    ('ce270000-0000-0000-0003-000000000003', 'ca000000-0000-0000-0001-000000000003', 'addressline1')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Address Line 2 (group 0020) — EBS uses "Address 2" → address_2
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0020-000000000001', 'ca000000-0000-0000-0001-000000000020', 'address_2'),
    ('ce270000-0000-0000-0020-000000000002', 'ca000000-0000-0000-0001-000000000020', 'addr_2'),
    ('ce270000-0000-0000-0020-000000000003', 'ca000000-0000-0000-0001-000000000020', 'addressline2')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Country (group 0005) — EBS uses "Country/Region Code" → country_region_code
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0005-000000000001', 'ca000000-0000-0000-0001-000000000005', 'country_region_code'),
    ('ce270000-0000-0000-0005-000000000002', 'ca000000-0000-0000-0001-000000000005', 'country_region'),
    ('ce270000-0000-0000-0005-000000000003', 'ca000000-0000-0000-0001-000000000005', 'region_code'),
    ('ce270000-0000-0000-0005-000000000004', 'ca000000-0000-0000-0001-000000000005', 'country_cd')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Phone Number (group 0012) — EBS uses "Phone No." → phone_no
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0012-000000000001', 'ca000000-0000-0000-0001-000000000012', 'phone_no'),
    ('ce270000-0000-0000-0012-000000000002', 'ca000000-0000-0000-0001-000000000012', 'phone_no_'),
    ('ce270000-0000-0000-0012-000000000003', 'ca000000-0000-0000-0001-000000000012', 'phonenumber'),
    ('ce270000-0000-0000-0012-000000000004', 'ca000000-0000-0000-0001-000000000012', 'fax_number'),
    ('ce270000-0000-0000-0012-000000000005', 'ca000000-0000-0000-0001-000000000012', 'fax')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Postal Code (group 0006) — EBS uses "ZIP Code" → zip_code (already covered)
-- Also add zipcode (no separator), postal
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0006-000000000001', 'ca000000-0000-0000-0001-000000000006', 'zipcode'),
    ('ce270000-0000-0000-0006-000000000002', 'ca000000-0000-0000-0001-000000000006', 'postal'),
    ('ce270000-0000-0000-0006-000000000003', 'ca000000-0000-0000-0001-000000000006', 'zip_postal_code')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- Contact Name (group 0023) — EBS uses "Contact" → contact
INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0023-000000000001', 'ca000000-0000-0000-0001-000000000023', 'contact'),
    ('ce270000-0000-0000-0023-000000000002', 'ca000000-0000-0000-0001-000000000023', 'contact_first_name'),
    ('ce270000-0000-0000-0023-000000000003', 'ca000000-0000-0000-0001-000000000023', 'contact_last_name'),
    ('ce270000-0000-0000-0023-000000000004', 'ca000000-0000-0000-0001-000000000023', 'primary_contact')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- NEW GROUP: Address Line 3 (EBS has 3 address lines, Fusion supports 4)
-- ============================================================================

INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000025',
    'Address Line 3',
    'Column name variants for tertiary address line (EBS/legacy systems)'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0025-000000000001', 'ca000000-0000-0000-0001-000000000025', 'address3'),
    ('ce270000-0000-0000-0025-000000000002', 'ca000000-0000-0000-0001-000000000025', 'address_3'),
    ('ce270000-0000-0000-0025-000000000003', 'ca000000-0000-0000-0001-000000000025', 'address_line_3'),
    ('ce270000-0000-0000-0025-000000000004', 'ca000000-0000-0000-0001-000000000025', 'address_line3'),
    ('ce270000-0000-0000-0025-000000000005', 'ca000000-0000-0000-0001-000000000025', 'addr3'),
    ('ce270000-0000-0000-0025-000000000006', 'ca000000-0000-0000-0001-000000000025', 'addr_line_3'),
    ('ce270000-0000-0000-0025-000000000007', 'ca000000-0000-0000-0001-000000000025', 'addressline3')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- NEW GROUP: Address Line 4 (Oracle Fusion supports 4 address lines)
-- ============================================================================

INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000026',
    'Address Line 4',
    'Column name variants for quaternary address line (Fusion target)'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0026-000000000001', 'ca000000-0000-0000-0001-000000000026', 'address4'),
    ('ce270000-0000-0000-0026-000000000002', 'ca000000-0000-0000-0001-000000000026', 'address_4'),
    ('ce270000-0000-0000-0026-000000000003', 'ca000000-0000-0000-0001-000000000026', 'address_line_4'),
    ('ce270000-0000-0000-0026-000000000004', 'ca000000-0000-0000-0001-000000000026', 'address_line4'),
    ('ce270000-0000-0000-0026-000000000005', 'ca000000-0000-0000-0001-000000000026', 'addr4'),
    ('ce270000-0000-0000-0026-000000000006', 'ca000000-0000-0000-0001-000000000026', 'addr_line_4')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- NEW GROUP: Address Name (Oracle Fusion-specific — sites reference by name)
-- ============================================================================

INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000027',
    'Address Name',
    'Column name variants for supplier address name / site reference label'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0027-000000000001', 'ca000000-0000-0000-0001-000000000027', 'address_name'),
    ('ce270000-0000-0000-0027-000000000002', 'ca000000-0000-0000-0001-000000000027', 'addressname'),
    ('ce270000-0000-0000-0027-000000000003', 'ca000000-0000-0000-0001-000000000027', 'addr_name'),
    ('ce270000-0000-0000-0027-000000000004', 'ca000000-0000-0000-0001-000000000027', 'site_name'),
    ('ce270000-0000-0000-0027-000000000005', 'ca000000-0000-0000-0001-000000000027', 'location_name'),
    ('ce270000-0000-0000-0027-000000000006', 'ca000000-0000-0000-0001-000000000027', 'location_code')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- NEW GROUP: Procurement BU (Oracle Fusion — sites require ProcurementBU)
-- ============================================================================

INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000028',
    'Procurement BU',
    'Column name variants for procurement business unit (Fusion site-level)'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0028-000000000001', 'ca000000-0000-0000-0001-000000000028', 'procurement_bu'),
    ('ce270000-0000-0000-0028-000000000002', 'ca000000-0000-0000-0001-000000000028', 'procurementbu'),
    ('ce270000-0000-0000-0028-000000000003', 'ca000000-0000-0000-0001-000000000028', 'buying_company'),
    ('ce270000-0000-0000-0028-000000000004', 'ca000000-0000-0000-0001-000000000028', 'purchasing_org'),
    ('ce270000-0000-0000-0028-000000000005', 'ca000000-0000-0000-0001-000000000028', 'org_name'),
    ('ce270000-0000-0000-0028-000000000006', 'ca000000-0000-0000-0001-000000000028', 'operating_unit')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- NEW GROUP: Supplier Site (Oracle Fusion — site name on supplier site)
-- ============================================================================

INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000029',
    'Supplier Site',
    'Column name variants for supplier site name'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0029-000000000001', 'ca000000-0000-0000-0001-000000000029', 'supplier_site'),
    ('ce270000-0000-0000-0029-000000000002', 'ca000000-0000-0000-0001-000000000029', 'suppliersite'),
    ('ce270000-0000-0000-0029-000000000003', 'ca000000-0000-0000-0001-000000000029', 'vendor_site'),
    ('ce270000-0000-0000-0029-000000000004', 'ca000000-0000-0000-0001-000000000029', 'vendor_site_code'),
    ('ce270000-0000-0000-0029-000000000005', 'ca000000-0000-0000-0001-000000000029', 'site_code'),
    ('ce270000-0000-0000-0029-000000000006', 'ca000000-0000-0000-0001-000000000029', 'site')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- NEW GROUP: Tax Organization Type (Oracle Fusion supplier header)
-- ============================================================================

INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000030',
    'Tax Organization Type',
    'Column name variants for tax org type (Corporation, Individual, etc.)'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce270000-0000-0000-0030-000000000001', 'ca000000-0000-0000-0001-000000000030', 'tax_organization_type'),
    ('ce270000-0000-0000-0030-000000000002', 'ca000000-0000-0000-0001-000000000030', 'taxorganizationtype'),
    ('ce270000-0000-0000-0030-000000000003', 'ca000000-0000-0000-0001-000000000030', 'org_type'),
    ('ce270000-0000-0000-0030-000000000004', 'ca000000-0000-0000-0001-000000000030', 'organization_type'),
    ('ce270000-0000-0000-0030-000000000005', 'ca000000-0000-0000-0001-000000000030', 'vendor_type'),
    ('ce270000-0000-0000-0030-000000000006', 'ca000000-0000-0000-0001-000000000030', 'supplier_type'),
    ('ce270000-0000-0000-0030-000000000007', 'ca000000-0000-0000-0001-000000000030', 'vendor_type_lookup_code')
ON CONFLICT (group_id, col_name) DO NOTHING;

COMMIT;
