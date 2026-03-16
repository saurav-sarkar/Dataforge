-- ============================================================================
-- DataForge AI - Column Alias Thesaurus Seed Data
-- Common column name equivalence groups for ERP migration datasets
-- Date: 2026-02-11
-- ============================================================================
--
-- Seeds column_alias_groups and column_alias_entries with common
-- column name variants found in Supplier, Customer, and Employee
-- migration datasets.
--
-- These aliases are used by D2 (Mandatory Field Completeness) scoring
-- to resolve incoming column names to their canonical equivalents.
--
-- IMPORTANT: Run AFTER migration 20260211_0041_column_aliases_and_decision_override.py
-- This is idempotent — uses ON CONFLICT DO NOTHING.
-- ============================================================================

BEGIN;

-- ============================================================================
-- SUPPLIER NAME VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000001',
    'Supplier Name',
    'Common column name variants for supplier/vendor name fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0001-000000000001', 'ca000000-0000-0000-0001-000000000001', 'supplier_name'),
    ('ce000000-0000-0000-0001-000000000002', 'ca000000-0000-0000-0001-000000000001', 'vendor_name'),
    ('ce000000-0000-0000-0001-000000000003', 'ca000000-0000-0000-0001-000000000001', 'supp_name'),
    ('ce000000-0000-0000-0001-000000000004', 'ca000000-0000-0000-0001-000000000001', 'vendorname'),
    ('ce000000-0000-0000-0001-000000000005', 'ca000000-0000-0000-0001-000000000001', 'supplier'),
    ('ce000000-0000-0000-0001-000000000006', 'ca000000-0000-0000-0001-000000000001', 'vendor')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- SUPPLIER NUMBER VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000002',
    'Supplier Number',
    'Common column name variants for supplier/vendor number/ID fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0002-000000000001', 'ca000000-0000-0000-0001-000000000002', 'supplier_number'),
    ('ce000000-0000-0000-0002-000000000002', 'ca000000-0000-0000-0001-000000000002', 'vendor_number'),
    ('ce000000-0000-0000-0002-000000000003', 'ca000000-0000-0000-0001-000000000002', 'supplier_id'),
    ('ce000000-0000-0000-0002-000000000004', 'ca000000-0000-0000-0001-000000000002', 'vendor_id'),
    ('ce000000-0000-0000-0002-000000000005', 'ca000000-0000-0000-0001-000000000002', 'supp_num'),
    ('ce000000-0000-0000-0002-000000000006', 'ca000000-0000-0000-0001-000000000002', 'vendor_code'),
    ('ce000000-0000-0000-0002-000000000007', 'ca000000-0000-0000-0001-000000000002', 'supplier_code')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- ADDRESS LINE 1 VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000003',
    'Address Line 1',
    'Common column name variants for primary address line'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0003-000000000001', 'ca000000-0000-0000-0001-000000000003', 'address_line_1'),
    ('ce000000-0000-0000-0003-000000000002', 'ca000000-0000-0000-0001-000000000003', 'address_line1'),
    ('ce000000-0000-0000-0003-000000000003', 'ca000000-0000-0000-0001-000000000003', 'address1'),
    ('ce000000-0000-0000-0003-000000000004', 'ca000000-0000-0000-0001-000000000003', 'addr_line_1'),
    ('ce000000-0000-0000-0003-000000000005', 'ca000000-0000-0000-0001-000000000003', 'street_address'),
    ('ce000000-0000-0000-0003-000000000006', 'ca000000-0000-0000-0001-000000000003', 'address')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- CITY VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000004',
    'City',
    'Common column name variants for city/town fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0004-000000000001', 'ca000000-0000-0000-0001-000000000004', 'city'),
    ('ce000000-0000-0000-0004-000000000002', 'ca000000-0000-0000-0001-000000000004', 'town'),
    ('ce000000-0000-0000-0004-000000000003', 'ca000000-0000-0000-0001-000000000004', 'city_name'),
    ('ce000000-0000-0000-0004-000000000004', 'ca000000-0000-0000-0001-000000000004', 'town_or_city'),
    ('ce000000-0000-0000-0004-000000000005', 'ca000000-0000-0000-0001-000000000004', 'municipality')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- COUNTRY VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000005',
    'Country',
    'Common column name variants for country fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0005-000000000001', 'ca000000-0000-0000-0001-000000000005', 'country'),
    ('ce000000-0000-0000-0005-000000000002', 'ca000000-0000-0000-0001-000000000005', 'country_code'),
    ('ce000000-0000-0000-0005-000000000003', 'ca000000-0000-0000-0001-000000000005', 'country_name'),
    ('ce000000-0000-0000-0005-000000000004', 'ca000000-0000-0000-0001-000000000005', 'nation'),
    ('ce000000-0000-0000-0005-000000000005', 'ca000000-0000-0000-0001-000000000005', 'cntry')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- POSTAL CODE VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000006',
    'Postal Code',
    'Common column name variants for postal/zip code fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0006-000000000001', 'ca000000-0000-0000-0001-000000000006', 'postal_code'),
    ('ce000000-0000-0000-0006-000000000002', 'ca000000-0000-0000-0001-000000000006', 'zip_code'),
    ('ce000000-0000-0000-0006-000000000003', 'ca000000-0000-0000-0001-000000000006', 'zip'),
    ('ce000000-0000-0000-0006-000000000004', 'ca000000-0000-0000-0001-000000000006', 'postcode'),
    ('ce000000-0000-0000-0006-000000000005', 'ca000000-0000-0000-0001-000000000006', 'post_code')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- CUSTOMER NAME VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000007',
    'Customer Name',
    'Common column name variants for customer/account name fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0007-000000000001', 'ca000000-0000-0000-0001-000000000007', 'customer_name'),
    ('ce000000-0000-0000-0007-000000000002', 'ca000000-0000-0000-0001-000000000007', 'cust_name'),
    ('ce000000-0000-0000-0007-000000000003', 'ca000000-0000-0000-0001-000000000007', 'account_name'),
    ('ce000000-0000-0000-0007-000000000004', 'ca000000-0000-0000-0001-000000000007', 'customer'),
    ('ce000000-0000-0000-0007-000000000005', 'ca000000-0000-0000-0001-000000000007', 'party_name')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- CUSTOMER NUMBER VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000008',
    'Customer Number',
    'Common column name variants for customer/account number fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0008-000000000001', 'ca000000-0000-0000-0001-000000000008', 'customer_number'),
    ('ce000000-0000-0000-0008-000000000002', 'ca000000-0000-0000-0001-000000000008', 'cust_number'),
    ('ce000000-0000-0000-0008-000000000003', 'ca000000-0000-0000-0001-000000000008', 'customer_id'),
    ('ce000000-0000-0000-0008-000000000004', 'ca000000-0000-0000-0001-000000000008', 'account_number'),
    ('ce000000-0000-0000-0008-000000000005', 'ca000000-0000-0000-0001-000000000008', 'account_id'),
    ('ce000000-0000-0000-0008-000000000006', 'ca000000-0000-0000-0001-000000000008', 'cust_id')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- EMPLOYEE NAME VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000009',
    'Employee Name',
    'Common column name variants for employee/person name fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0009-000000000001', 'ca000000-0000-0000-0001-000000000009', 'employee_name'),
    ('ce000000-0000-0000-0009-000000000002', 'ca000000-0000-0000-0001-000000000009', 'emp_name'),
    ('ce000000-0000-0000-0009-000000000003', 'ca000000-0000-0000-0001-000000000009', 'person_name'),
    ('ce000000-0000-0000-0009-000000000004', 'ca000000-0000-0000-0001-000000000009', 'full_name'),
    ('ce000000-0000-0000-0009-000000000005', 'ca000000-0000-0000-0001-000000000009', 'worker_name')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- EMPLOYEE NUMBER VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000010',
    'Employee Number',
    'Common column name variants for employee/person number fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0010-000000000001', 'ca000000-0000-0000-0001-000000000010', 'employee_number'),
    ('ce000000-0000-0000-0010-000000000002', 'ca000000-0000-0000-0001-000000000010', 'emp_number'),
    ('ce000000-0000-0000-0010-000000000003', 'ca000000-0000-0000-0001-000000000010', 'employee_id'),
    ('ce000000-0000-0000-0010-000000000004', 'ca000000-0000-0000-0001-000000000010', 'emp_id'),
    ('ce000000-0000-0000-0010-000000000005', 'ca000000-0000-0000-0001-000000000010', 'person_number'),
    ('ce000000-0000-0000-0010-000000000006', 'ca000000-0000-0000-0001-000000000010', 'worker_id'),
    ('ce000000-0000-0000-0010-000000000007', 'ca000000-0000-0000-0001-000000000010', 'staff_id')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- EMAIL VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000011',
    'Email Address',
    'Common column name variants for email address fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0011-000000000001', 'ca000000-0000-0000-0001-000000000011', 'email_address'),
    ('ce000000-0000-0000-0011-000000000002', 'ca000000-0000-0000-0001-000000000011', 'email'),
    ('ce000000-0000-0000-0011-000000000003', 'ca000000-0000-0000-0001-000000000011', 'e_mail'),
    ('ce000000-0000-0000-0011-000000000004', 'ca000000-0000-0000-0001-000000000011', 'email_addr'),
    ('ce000000-0000-0000-0011-000000000005', 'ca000000-0000-0000-0001-000000000011', 'primary_email')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- PHONE NUMBER VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000012',
    'Phone Number',
    'Common column name variants for telephone/phone fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0012-000000000001', 'ca000000-0000-0000-0001-000000000012', 'phone_number'),
    ('ce000000-0000-0000-0012-000000000002', 'ca000000-0000-0000-0001-000000000012', 'phone'),
    ('ce000000-0000-0000-0012-000000000003', 'ca000000-0000-0000-0001-000000000012', 'telephone'),
    ('ce000000-0000-0000-0012-000000000004', 'ca000000-0000-0000-0001-000000000012', 'tel'),
    ('ce000000-0000-0000-0012-000000000005', 'ca000000-0000-0000-0001-000000000012', 'contact_number'),
    ('ce000000-0000-0000-0012-000000000006', 'ca000000-0000-0000-0001-000000000012', 'phone_num')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- TAX REGISTRATION NUMBER VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000013',
    'Tax Registration Number',
    'Common column name variants for tax/VAT registration number fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0013-000000000001', 'ca000000-0000-0000-0001-000000000013', 'tax_registration_number'),
    ('ce000000-0000-0000-0013-000000000002', 'ca000000-0000-0000-0001-000000000013', 'tax_reg_number'),
    ('ce000000-0000-0000-0013-000000000003', 'ca000000-0000-0000-0001-000000000013', 'vat_number'),
    ('ce000000-0000-0000-0013-000000000004', 'ca000000-0000-0000-0001-000000000013', 'vat_reg_number'),
    ('ce000000-0000-0000-0013-000000000005', 'ca000000-0000-0000-0001-000000000013', 'tax_id'),
    ('ce000000-0000-0000-0013-000000000006', 'ca000000-0000-0000-0001-000000000013', 'tin')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- PAYMENT TERMS VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000014',
    'Payment Terms',
    'Common column name variants for payment terms fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0014-000000000001', 'ca000000-0000-0000-0001-000000000014', 'payment_terms'),
    ('ce000000-0000-0000-0014-000000000002', 'ca000000-0000-0000-0001-000000000014', 'pay_terms'),
    ('ce000000-0000-0000-0014-000000000003', 'ca000000-0000-0000-0001-000000000014', 'payment_term_name'),
    ('ce000000-0000-0000-0014-000000000004', 'ca000000-0000-0000-0001-000000000014', 'terms'),
    ('ce000000-0000-0000-0014-000000000005', 'ca000000-0000-0000-0001-000000000014', 'payment_condition')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- CURRENCY VARIANTS
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000015',
    'Currency Code',
    'Common column name variants for currency code fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0015-000000000001', 'ca000000-0000-0000-0001-000000000015', 'currency_code'),
    ('ce000000-0000-0000-0015-000000000002', 'ca000000-0000-0000-0001-000000000015', 'currency'),
    ('ce000000-0000-0000-0015-000000000003', 'ca000000-0000-0000-0001-000000000015', 'ccy'),
    ('ce000000-0000-0000-0015-000000000004', 'ca000000-0000-0000-0001-000000000015', 'invoice_currency'),
    ('ce000000-0000-0000-0015-000000000005', 'ca000000-0000-0000-0001-000000000015', 'payment_currency')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- HIRE DATE VARIANTS (HCM)
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000016',
    'Hire Date',
    'Common column name variants for hire/start date fields (HCM)'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0016-000000000001', 'ca000000-0000-0000-0001-000000000016', 'hire_date'),
    ('ce000000-0000-0000-0016-000000000002', 'ca000000-0000-0000-0001-000000000016', 'date_of_hire'),
    ('ce000000-0000-0000-0016-000000000003', 'ca000000-0000-0000-0001-000000000016', 'start_date'),
    ('ce000000-0000-0000-0016-000000000004', 'ca000000-0000-0000-0001-000000000016', 'employment_start_date'),
    ('ce000000-0000-0000-0016-000000000005', 'ca000000-0000-0000-0001-000000000016', 'joining_date')
ON CONFLICT (group_id, col_name) DO NOTHING;

-- ============================================================================
-- EFFECTIVE DATE VARIANTS (HCM)
-- ============================================================================
INSERT INTO column_alias_groups (id, group_name, description)
VALUES (
    'ca000000-0000-0000-0001-000000000017',
    'Effective Date',
    'Common column name variants for effective/valid-from date fields'
) ON CONFLICT (group_name) DO NOTHING;

INSERT INTO column_alias_entries (id, group_id, col_name) VALUES
    ('ce000000-0000-0000-0017-000000000001', 'ca000000-0000-0000-0001-000000000017', 'effective_date'),
    ('ce000000-0000-0000-0017-000000000002', 'ca000000-0000-0000-0001-000000000017', 'effective_start_date'),
    ('ce000000-0000-0000-0017-000000000003', 'ca000000-0000-0000-0001-000000000017', 'valid_from'),
    ('ce000000-0000-0000-0017-000000000004', 'ca000000-0000-0000-0001-000000000017', 'date_from'),
    ('ce000000-0000-0000-0017-000000000005', 'ca000000-0000-0000-0001-000000000017', 'start_date_active')
ON CONFLICT (group_id, col_name) DO NOTHING;

COMMIT;
