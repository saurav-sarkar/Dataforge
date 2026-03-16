-- ============================================================================
-- DataForge AI - Qualification Rules: Sub-Entities + FBDI Load Method
-- D1-D7 rules for all sub-entities of SUPPLIER, CUSTOMER, EMPLOYEE
-- Plus FBDI variants for root entities (existing seed only covers REST_API)
-- Date: 2026-02-20
-- ============================================================================
--
-- Seeds qualification_rules for:
--   - FBDI variants of 3 root entities (SUPPLIER_MASTER, CUSTOMER_MASTER, EMPLOYEE_MASTER)
--   - REST_API + FBDI for 7 sub-entities:
--       SUPPLIER_SITES, SUPPLIER_CONTACTS, SUPPLIER_ADDRESSES
--       CUSTOMER_SITES, CUSTOMER_CONTACTS
--       EMPLOYEE_ASSIGNMENTS, EMPLOYEE_SALARY
--
-- IMPORTANT: Run AFTER seed 09 (which creates root entity REST_API rules).
-- Idempotent — uses ON CONFLICT DO NOTHING.
-- ============================================================================

BEGIN;

-- ============================================================================
-- FBDI VARIANTS FOR ROOT ENTITIES
-- (existing seed 09 only covers REST_API load method)
-- ============================================================================

-- ── SUPPLIER_MASTER — FBDI ──────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["Supplier","SupplierNumber","SupplierType","Country","AddressName","ProcurementBU"],"min_completeness_pct":95.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI template mandatory columns are populated above threshold'),
    ('FBDI', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"Supplier":240,"SupplierNumber":30,"Country":60,"ProcurementBU":240},"patterns":{"email":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$","phone":"^[+]?[0-9\\s\\-().]{7,20}$"},"valid_values":{}}',
     'Validates data patterns, max lengths, and allowed values (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.20, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["SupplierNumber"],"block_threshold_pct":1.0,"confidence_penalty":0.25}',
     'Detects duplicate records based on natural key columns (FBDI)'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'SUPPLIER_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── CUSTOMER_MASTER — FBDI ──────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.10, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.25, false,
     '{"mandatory_columns":["PartyOrigSystemReference","PartyName","PartyType","AccountNumber","Country","CustomerClass","CurrencyCode","PaymentTerms"],"min_completeness_pct":97.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI template mandatory columns are populated above threshold'),
    ('FBDI', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"PartyName":360,"AccountNumber":30,"Country":60,"CurrencyCode":15},"patterns":{"email":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$","phone":"^[+]?[0-9\\s\\-().]{7,20}$"},"valid_values":{"PartyType":["ORGANIZATION","PERSON"]}}',
     'Validates data patterns, max lengths, and allowed values (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.25, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.20, false,
     '{"natural_key_columns":["PartyOrigSystemReference"],"composite_keys":[["PartyName","Country"]],"block_threshold_pct":1.0,"confidence_penalty":0.25}',
     'Detects duplicate records based on natural key columns (FBDI)'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'CUSTOMER_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── EMPLOYEE_MASTER — FBDI ──────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.05, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.20, false,
     '{"mandatory_columns":["PersonNumber","LastName","FirstName","LegislationCode","LegalEmployer","WorkerType","BusinessUnit","StartDate","AssignmentNumber","AssignmentStatus"],"min_completeness_pct":98.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI template mandatory columns are populated above threshold'),
    ('FBDI', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"PersonNumber":30,"FirstName":150,"LastName":150,"AssignmentNumber":30,"BusinessUnit":240},"patterns":{"email":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"},"valid_values":{"WorkerType":["E","C"]}}',
     'Validates data patterns, max lengths, and allowed values (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.20, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["PersonNumber"],"block_threshold_pct":0.0,"confidence_penalty":0.25}',
     'Detects duplicate records based on natural key columns (FBDI). Zero tolerance for HCM.'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)'),
    ('FBDI', 'D7', 'Date Effectivity', 0.20, false,
     '{"date_columns":["StartDate","HireDate","EffectiveStartDate","TerminationDate"],"date_format":"YYYY-MM-DD","future_date_tolerance_days":365,"check_overlapping":true,"confidence_penalty":0.15}',
     'Validates date columns for format compliance, null dates, future dates (HCM FBDI)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'EMPLOYEE_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ============================================================================
-- SUB-ENTITY RULES: SUPPLIER DOMAIN
-- ============================================================================

-- ── SUPPLIER_SITES — REST_API ───────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure for supplier sites data'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["site_name","address_name","country","procurement_bu","pay_group","payment_terms"],"min_completeness_pct":95.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks mandatory supplier site columns are populated'),
    ('REST_API', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"site_name":240,"address_name":240,"country":60,"procurement_bu":240},"patterns":{},"valid_values":{}}',
     'Validates data patterns and max lengths for supplier sites'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.20, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["site_name","address_name"],"block_threshold_pct":1.0,"confidence_penalty":0.25}',
     'Detects duplicate supplier site records'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'SUPPLIER_SITES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── SUPPLIER_SITES — FBDI ───────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["SiteName","AddressName","Country","ProcurementBU","PayGroup","PaymentTerms"],"min_completeness_pct":95.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI mandatory supplier site columns are populated'),
    ('FBDI', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"SiteName":240,"AddressName":240,"Country":60,"ProcurementBU":240},"patterns":{},"valid_values":{}}',
     'Validates data patterns and max lengths (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.20, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["SiteName","AddressName"],"block_threshold_pct":1.0,"confidence_penalty":0.25}',
     'Detects duplicate supplier site records (FBDI)'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'SUPPLIER_SITES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── SUPPLIER_CONTACTS — REST_API ────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure for supplier contacts'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["first_name","last_name","email","phone"],"min_completeness_pct":90.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks mandatory supplier contact columns are populated'),
    ('REST_API', 'D3', 'Domain Validity', 0.15, false,
     '{"max_lengths":{"first_name":150,"last_name":150,"email":320},"patterns":{"email":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$","phone":"^[+]?[0-9\\s\\-().]{7,20}$"},"valid_values":{}}',
     'Validates email/phone patterns and max lengths for contacts'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["email"],"block_threshold_pct":2.0,"confidence_penalty":0.25}',
     'Detects duplicate supplier contacts by email'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'SUPPLIER_CONTACTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── SUPPLIER_CONTACTS — FBDI ────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["FirstName","LastName","Email","PhoneNumber"],"min_completeness_pct":90.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI mandatory contact columns are populated'),
    ('FBDI', 'D3', 'Domain Validity', 0.15, false,
     '{"max_lengths":{"FirstName":150,"LastName":150,"Email":320},"patterns":{"Email":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$","PhoneNumber":"^[+]?[0-9\\s\\-().]{7,20}$"},"valid_values":{}}',
     'Validates email/phone patterns and max lengths (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["Email"],"block_threshold_pct":2.0,"confidence_penalty":0.25}',
     'Detects duplicate supplier contacts by email (FBDI)'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'SUPPLIER_CONTACTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── SUPPLIER_ADDRESSES — REST_API ───────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure for supplier addresses'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["address_name","address_line_1","city","country","postal_code"],"min_completeness_pct":95.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks mandatory address columns are populated'),
    ('REST_API', 'D3', 'Domain Validity', 0.15, false,
     '{"max_lengths":{"address_name":240,"address_line_1":240,"city":60,"country":60,"postal_code":60},"patterns":{},"valid_values":{}}',
     'Validates max lengths for address fields'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["address_name"],"block_threshold_pct":2.0,"confidence_penalty":0.25}',
     'Detects duplicate supplier addresses'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'SUPPLIER_ADDRESSES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── SUPPLIER_ADDRESSES — FBDI ───────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["AddressName","AddressLine1","City","Country","PostalCode"],"min_completeness_pct":95.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI mandatory address columns are populated'),
    ('FBDI', 'D3', 'Domain Validity', 0.15, false,
     '{"max_lengths":{"AddressName":240,"AddressLine1":240,"City":60,"Country":60,"PostalCode":60},"patterns":{},"valid_values":{}}',
     'Validates max lengths for address fields (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["AddressName"],"block_threshold_pct":2.0,"confidence_penalty":0.25}',
     'Detects duplicate supplier addresses (FBDI)'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'SUPPLIER_ADDRESSES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ============================================================================
-- SUB-ENTITY RULES: CUSTOMER DOMAIN
-- ============================================================================

-- ── CUSTOMER_SITES — REST_API ───────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API', 'D1', 'Structural Integrity', 0.10, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure for customer sites'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["site_name","address1","city","country","postal_code","operating_unit"],"min_completeness_pct":95.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks mandatory customer site columns are populated'),
    ('REST_API', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"site_name":240,"address1":240,"city":60,"country":60,"postal_code":60,"operating_unit":240},"patterns":{},"valid_values":{}}',
     'Validates data patterns and max lengths for customer sites'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.20, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.20, false,
     '{"natural_key_columns":["site_name","operating_unit"],"block_threshold_pct":1.0,"confidence_penalty":0.25}',
     'Detects duplicate customer site records'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'CUSTOMER_SITES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── CUSTOMER_SITES — FBDI ───────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.10, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["SiteName","Address1","City","Country","PostalCode","OperatingUnit"],"min_completeness_pct":95.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI mandatory customer site columns are populated'),
    ('FBDI', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"SiteName":240,"Address1":240,"City":60,"Country":60,"PostalCode":60,"OperatingUnit":240},"patterns":{},"valid_values":{}}',
     'Validates data patterns and max lengths (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.20, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.20, false,
     '{"natural_key_columns":["SiteName","OperatingUnit"],"block_threshold_pct":1.0,"confidence_penalty":0.25}',
     'Detects duplicate customer site records (FBDI)'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'CUSTOMER_SITES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── CUSTOMER_CONTACTS — REST_API ────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure for customer contacts'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["first_name","last_name","email_address","phone_number"],"min_completeness_pct":90.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks mandatory customer contact columns are populated'),
    ('REST_API', 'D3', 'Domain Validity', 0.15, false,
     '{"max_lengths":{"first_name":150,"last_name":150,"email_address":320},"patterns":{"email_address":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$","phone_number":"^[+]?[0-9\\s\\-().]{7,20}$"},"valid_values":{}}',
     'Validates email/phone patterns and max lengths for contacts'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["email_address"],"block_threshold_pct":2.0,"confidence_penalty":0.25}',
     'Detects duplicate customer contacts by email'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'CUSTOMER_CONTACTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── CUSTOMER_CONTACTS — FBDI ────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.15, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["FirstName","LastName","EmailAddress","PhoneNumber"],"min_completeness_pct":90.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI mandatory contact columns are populated'),
    ('FBDI', 'D3', 'Domain Validity', 0.15, false,
     '{"max_lengths":{"FirstName":150,"LastName":150,"EmailAddress":320},"patterns":{"EmailAddress":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$","PhoneNumber":"^[+]?[0-9\\s\\-().]{7,20}$"},"valid_values":{}}',
     'Validates email/phone patterns and max lengths (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["EmailAddress"],"block_threshold_pct":2.0,"confidence_penalty":0.25}',
     'Detects duplicate customer contacts by email (FBDI)'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'CUSTOMER_CONTACTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ============================================================================
-- SUB-ENTITY RULES: EMPLOYEE/HCM DOMAIN
-- (includes D7 Date Effectivity)
-- ============================================================================

-- ── EMPLOYEE_ASSIGNMENTS — REST_API ─────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API', 'D1', 'Structural Integrity', 0.05, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure for employee assignments'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.25, false,
     '{"mandatory_columns":["assignment_number","assignment_status","business_unit","job","grade","location","effective_start_date"],"min_completeness_pct":98.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks mandatory assignment columns are populated'),
    ('REST_API', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"assignment_number":30,"business_unit":240,"job":240,"grade":240,"location":240},"patterns":{},"valid_values":{"assignment_status":["ACTIVE","SUSPENDED","INACTIVE"]}}',
     'Validates data patterns and allowed values for assignments'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["assignment_number"],"block_threshold_pct":0.0,"confidence_penalty":0.25}',
     'Detects duplicate assignment records. Zero tolerance for HCM.'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)'),
    ('REST_API', 'D7', 'Date Effectivity', 0.20, false,
     '{"date_columns":["effective_start_date","effective_end_date"],"date_format":"YYYY-MM-DD","future_date_tolerance_days":365,"check_overlapping":true,"confidence_penalty":0.15}',
     'Validates date columns for format compliance, overlapping effective dates (HCM)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'EMPLOYEE_ASSIGNMENTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── EMPLOYEE_ASSIGNMENTS — FBDI ─────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.05, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.25, false,
     '{"mandatory_columns":["AssignmentNumber","AssignmentStatus","BusinessUnit","Job","Grade","Location","EffectiveStartDate"],"min_completeness_pct":98.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI mandatory assignment columns are populated'),
    ('FBDI', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"AssignmentNumber":30,"BusinessUnit":240,"Job":240,"Grade":240,"Location":240},"patterns":{},"valid_values":{"AssignmentStatus":["ACTIVE","SUSPENDED","INACTIVE"]}}',
     'Validates data patterns and allowed values (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["AssignmentNumber"],"block_threshold_pct":0.0,"confidence_penalty":0.25}',
     'Detects duplicate assignment records (FBDI). Zero tolerance for HCM.'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)'),
    ('FBDI', 'D7', 'Date Effectivity', 0.20, false,
     '{"date_columns":["EffectiveStartDate","EffectiveEndDate"],"date_format":"YYYY-MM-DD","future_date_tolerance_days":365,"check_overlapping":true,"confidence_penalty":0.15}',
     'Validates date columns for format compliance, overlapping effective dates (HCM FBDI)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'EMPLOYEE_ASSIGNMENTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── EMPLOYEE_SALARY — REST_API ──────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API', 'D1', 'Structural Integrity', 0.05, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure for employee salary data'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.25, false,
     '{"mandatory_columns":["salary_basis","salary_amount","annual_salary","currency_code","effective_start_date"],"min_completeness_pct":98.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks mandatory salary columns are populated'),
    ('REST_API', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"salary_basis":80,"currency_code":15},"patterns":{"salary_amount":"^[0-9]+\\.?[0-9]*$","annual_salary":"^[0-9]+\\.?[0-9]*$"},"valid_values":{}}',
     'Validates numeric patterns and max lengths for salary data'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["salary_basis","effective_start_date"],"block_threshold_pct":0.5,"confidence_penalty":0.25}',
     'Detects duplicate salary records'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)'),
    ('REST_API', 'D7', 'Date Effectivity', 0.20, false,
     '{"date_columns":["effective_start_date","effective_end_date"],"date_format":"YYYY-MM-DD","future_date_tolerance_days":365,"check_overlapping":true,"confidence_penalty":0.15}',
     'Validates date columns for salary effective dating (HCM)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'EMPLOYEE_SALARY'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── EMPLOYEE_SALARY — FBDI ──────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT
    gen_random_uuid(),
    et.id,
    v.load_method,
    v.dimension_code,
    v.dimension_name,
    v.weight,
    true,
    v.is_stub,
    v.config::jsonb,
    v.description,
    1,
    NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('FBDI', 'D1', 'Structural Integrity', 0.05, false,
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10,"confidence_penalty":0.30}',
     'Validates file structure (FBDI template)'),
    ('FBDI', 'D2', 'Mandatory Field Completeness', 0.25, false,
     '{"mandatory_columns":["SalaryBasis","SalaryAmount","AnnualSalary","CurrencyCode","EffectiveStartDate"],"min_completeness_pct":98.0,"unmapped_fallback_score":75.0,"confidence_penalty":0.15}',
     'Checks FBDI mandatory salary columns are populated'),
    ('FBDI', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"SalaryBasis":80,"CurrencyCode":15},"patterns":{"SalaryAmount":"^[0-9]+\\.?[0-9]*$","AnnualSalary":"^[0-9]+\\.?[0-9]*$"},"valid_values":{}}',
     'Validates numeric patterns and max lengths (FBDI columns)'),
    ('FBDI', 'D4', 'Reference Data Validity', 0.15, true,
     '{}',
     'Validates cross-entity references (stub)'),
    ('FBDI', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["SalaryBasis","EffectiveStartDate"],"block_threshold_pct":0.5,"confidence_penalty":0.25}',
     'Detects duplicate salary records (FBDI)'),
    ('FBDI', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub)'),
    ('FBDI', 'D7', 'Date Effectivity', 0.20, false,
     '{"date_columns":["EffectiveStartDate","EffectiveEndDate"],"date_format":"YYYY-MM-DD","future_date_tolerance_days":365,"check_overlapping":true,"confidence_penalty":0.15}',
     'Validates date columns for salary effective dating (HCM FBDI)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'EMPLOYEE_SALARY'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ============================================================================
-- ADD confidence_penalty TO EXISTING ROOT ENTITY REST_API RULES
-- (seed 09 created them without this config key)
-- ============================================================================

-- Add confidence_penalty to existing rules that don't have it
UPDATE qualification_rules
SET config = config || '{"confidence_penalty": 0.30}'::jsonb
WHERE dimension_code = 'D1'
  AND load_method = 'REST_API'
  AND NOT config ? 'confidence_penalty';

UPDATE qualification_rules
SET config = config || '{"confidence_penalty": 0.15}'::jsonb
WHERE dimension_code = 'D2'
  AND load_method = 'REST_API'
  AND NOT config ? 'confidence_penalty';

UPDATE qualification_rules
SET config = config || '{"confidence_penalty": 0.25}'::jsonb
WHERE dimension_code = 'D5'
  AND load_method = 'REST_API'
  AND NOT config ? 'confidence_penalty';

UPDATE qualification_rules
SET config = config || '{"confidence_penalty": 0.15}'::jsonb
WHERE dimension_code = 'D7'
  AND load_method = 'REST_API'
  AND NOT config ? 'confidence_penalty';

-- Add unmapped_fallback_score to existing D2 rules
UPDATE qualification_rules
SET config = config || '{"unmapped_fallback_score": 75.0}'::jsonb
WHERE dimension_code = 'D2'
  AND NOT config ? 'unmapped_fallback_score';


-- ============================================================================
-- D8: BUSINESS RULE COMPLIANCE — ALL ENTITIES, BOTH LOAD METHODS
-- Configurable business rules evaluated against profile-level statistics.
-- Rule types: cross_column_not_null, expected_cardinality, not_all_same,
--             value_present, numeric_format
-- ============================================================================

-- Helper: insert D8 for a given entity_code and load_method
-- Using a DO block for cleaner multi-entity insertion

-- ── SUPPLIER_MASTER — D8 ────────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"supplier_name_number","type":"cross_column_not_null","primary_col":"supplier_name","dependent_col":"supplier_number","max_gap_pct":5.0,"description":"If supplier_name populated, supplier_number must be too"},{"rule_id":"type_variety","type":"not_all_same","column":"supplier_type","description":"Supplier type should have data variety"},{"rule_id":"country_cardinality","type":"expected_cardinality","column":"country","min_distinct":1,"max_distinct":250,"description":"Country should have reasonable distinct count"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks Oracle Fusion supplier business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"supplier_name_number","type":"cross_column_not_null","primary_col":"Supplier","dependent_col":"SupplierNumber","max_gap_pct":5.0,"description":"If Supplier populated, SupplierNumber must be too"},{"rule_id":"type_variety","type":"not_all_same","column":"SupplierType","description":"Supplier type should have data variety"},{"rule_id":"country_cardinality","type":"expected_cardinality","column":"Country","min_distinct":1,"max_distinct":250,"description":"Country should have reasonable distinct count"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks Oracle Fusion supplier business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'SUPPLIER_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── SUPPLIER_SITES — D8 ─────────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"site_address","type":"cross_column_not_null","primary_col":"site_name","dependent_col":"address_name","max_gap_pct":5.0,"description":"Site must have an address"},{"rule_id":"country_bu","type":"cross_column_not_null","primary_col":"country","dependent_col":"procurement_bu","max_gap_pct":10.0,"description":"Country populated implies procurement BU"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks supplier site business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"site_address","type":"cross_column_not_null","primary_col":"SiteName","dependent_col":"AddressName","max_gap_pct":5.0,"description":"Site must have an address"},{"rule_id":"country_bu","type":"cross_column_not_null","primary_col":"Country","dependent_col":"ProcurementBU","max_gap_pct":10.0,"description":"Country populated implies procurement BU"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks supplier site business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'SUPPLIER_SITES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── SUPPLIER_CONTACTS — D8 ──────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"name_with_email","type":"cross_column_not_null","primary_col":"email","dependent_col":"last_name","max_gap_pct":10.0,"description":"If email populated, last_name should be too"}],"block_on_fail_count":1,"confidence_penalty":0.20}',
     'Pre-checks supplier contact business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"name_with_email","type":"cross_column_not_null","primary_col":"Email","dependent_col":"LastName","max_gap_pct":10.0,"description":"If email populated, last_name should be too"}],"block_on_fail_count":1,"confidence_penalty":0.20}',
     'Pre-checks supplier contact business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'SUPPLIER_CONTACTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── SUPPLIER_ADDRESSES — D8 ─────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"address_city_country","type":"cross_column_not_null","primary_col":"address_line_1","dependent_col":"city","max_gap_pct":5.0,"description":"Address must have city"},{"rule_id":"country_postal","type":"cross_column_not_null","primary_col":"country","dependent_col":"postal_code","max_gap_pct":15.0,"description":"Country implies postal code"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks supplier address business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"address_city_country","type":"cross_column_not_null","primary_col":"AddressLine1","dependent_col":"City","max_gap_pct":5.0,"description":"Address must have city"},{"rule_id":"country_postal","type":"cross_column_not_null","primary_col":"Country","dependent_col":"PostalCode","max_gap_pct":15.0,"description":"Country implies postal code"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks supplier address business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'SUPPLIER_ADDRESSES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── CUSTOMER_MASTER — D8 ────────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"party_account","type":"cross_column_not_null","primary_col":"party_name","dependent_col":"account_number","max_gap_pct":5.0,"description":"Party must have account number"},{"rule_id":"party_type_values","type":"expected_cardinality","column":"party_type","min_distinct":1,"max_distinct":2,"description":"Party type: ORGANIZATION or PERSON"},{"rule_id":"currency_variety","type":"expected_cardinality","column":"currency","min_distinct":1,"max_distinct":50,"description":"Currency should have reasonable distinct count"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks Oracle Fusion customer business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"party_account","type":"cross_column_not_null","primary_col":"PartyName","dependent_col":"AccountNumber","max_gap_pct":5.0,"description":"Party must have account number"},{"rule_id":"party_type_values","type":"expected_cardinality","column":"PartyType","min_distinct":1,"max_distinct":2,"description":"Party type: ORGANIZATION or PERSON"},{"rule_id":"currency_variety","type":"expected_cardinality","column":"CurrencyCode","min_distinct":1,"max_distinct":50,"description":"Currency should have reasonable distinct count"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks Oracle Fusion customer business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'CUSTOMER_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── CUSTOMER_SITES — D8 ─────────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"site_address_country","type":"cross_column_not_null","primary_col":"site_name","dependent_col":"country","max_gap_pct":5.0,"description":"Site must have country"},{"rule_id":"address_city","type":"cross_column_not_null","primary_col":"address1","dependent_col":"city","max_gap_pct":5.0,"description":"Address must have city"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks customer site business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"site_address_country","type":"cross_column_not_null","primary_col":"SiteName","dependent_col":"Country","max_gap_pct":5.0,"description":"Site must have country"},{"rule_id":"address_city","type":"cross_column_not_null","primary_col":"Address1","dependent_col":"City","max_gap_pct":5.0,"description":"Address must have city"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks customer site business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'CUSTOMER_SITES'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── CUSTOMER_CONTACTS — D8 ──────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"name_with_email","type":"cross_column_not_null","primary_col":"email_address","dependent_col":"last_name","max_gap_pct":10.0,"description":"If email populated, name should be too"}],"block_on_fail_count":1,"confidence_penalty":0.20}',
     'Pre-checks customer contact business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"name_with_email","type":"cross_column_not_null","primary_col":"EmailAddress","dependent_col":"LastName","max_gap_pct":10.0,"description":"If email populated, name should be too"}],"block_on_fail_count":1,"confidence_penalty":0.20}',
     'Pre-checks customer contact business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'CUSTOMER_CONTACTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── EMPLOYEE_MASTER — D8 ────────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"person_name","type":"cross_column_not_null","primary_col":"person_number","dependent_col":"last_name","max_gap_pct":2.0,"description":"Person must have last name"},{"rule_id":"worker_type_variety","type":"expected_cardinality","column":"worker_type","min_distinct":1,"max_distinct":5,"description":"Worker type should have 1-5 distinct values"},{"rule_id":"gender_variety","type":"expected_cardinality","column":"gender","min_distinct":1,"max_distinct":5,"description":"Gender should have expected variety"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks Oracle Fusion employee business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"person_name","type":"cross_column_not_null","primary_col":"PersonNumber","dependent_col":"LastName","max_gap_pct":2.0,"description":"Person must have last name"},{"rule_id":"worker_type_variety","type":"expected_cardinality","column":"WorkerType","min_distinct":1,"max_distinct":5,"description":"Worker type should have 1-5 distinct values"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks Oracle Fusion employee business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'EMPLOYEE_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── EMPLOYEE_ASSIGNMENTS — D8 ───────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"assignment_status","type":"cross_column_not_null","primary_col":"assignment_number","dependent_col":"assignment_status","max_gap_pct":2.0,"description":"Assignment must have status"},{"rule_id":"status_variety","type":"expected_cardinality","column":"assignment_status","min_distinct":1,"max_distinct":5,"description":"Status should have expected values"},{"rule_id":"active_status_present","type":"value_present","column":"assignment_status","required_value":"ACTIVE","description":"At least one ACTIVE status expected"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks employee assignment business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"assignment_status","type":"cross_column_not_null","primary_col":"AssignmentNumber","dependent_col":"AssignmentStatus","max_gap_pct":2.0,"description":"Assignment must have status"},{"rule_id":"status_variety","type":"expected_cardinality","column":"AssignmentStatus","min_distinct":1,"max_distinct":5,"description":"Status should have expected values"},{"rule_id":"active_status_present","type":"value_present","column":"AssignmentStatus","required_value":"ACTIVE","description":"At least one ACTIVE status expected"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks employee assignment business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'EMPLOYEE_ASSIGNMENTS'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ── EMPLOYEE_SALARY — D8 ────────────────────────────────────────────────────

INSERT INTO qualification_rules
    (id, entity_type_id, load_method, dimension_code, dimension_name,
     weight, is_active, is_stub, config, description, version,
     created_at, updated_at)
SELECT gen_random_uuid(), et.id, v.load_method, 'D8', 'Business Rule Compliance',
       0.10, true, false, v.config::jsonb, v.description, 1, NOW(), NOW()
FROM entity_types et
CROSS JOIN (VALUES
    ('REST_API',
     '{"business_rules":[{"rule_id":"salary_numeric","type":"numeric_format","column":"salary_amount","description":"Salary amount must be numeric"},{"rule_id":"annual_numeric","type":"numeric_format","column":"annual_salary","description":"Annual salary must be numeric"},{"rule_id":"salary_currency","type":"cross_column_not_null","primary_col":"salary_amount","dependent_col":"currency_code","max_gap_pct":2.0,"description":"Salary must have currency"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks employee salary business rules (REST API)'),
    ('FBDI',
     '{"business_rules":[{"rule_id":"salary_numeric","type":"numeric_format","column":"SalaryAmount","description":"Salary amount must be numeric"},{"rule_id":"annual_numeric","type":"numeric_format","column":"AnnualSalary","description":"Annual salary must be numeric"},{"rule_id":"salary_currency","type":"cross_column_not_null","primary_col":"SalaryAmount","dependent_col":"CurrencyCode","max_gap_pct":2.0,"description":"Salary must have currency"}],"block_on_fail_count":2,"confidence_penalty":0.20}',
     'Pre-checks employee salary business rules (FBDI)')
) AS v(load_method, config, description)
WHERE et.entity_code = 'EMPLOYEE_SALARY'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ============================================================================
-- Verification
-- ============================================================================
DO $$
DECLARE
    rule_count INTEGER;
    entity_count INTEGER;
    fbdi_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO rule_count FROM qualification_rules;
    SELECT COUNT(DISTINCT entity_type_id) INTO entity_count FROM qualification_rules;
    SELECT COUNT(*) INTO fbdi_count FROM qualification_rules WHERE load_method = 'FBDI';
    RAISE NOTICE 'Qualification rules: % total, % entities covered, % FBDI rules',
        rule_count, entity_count, fbdi_count;
END $$;

COMMIT;
