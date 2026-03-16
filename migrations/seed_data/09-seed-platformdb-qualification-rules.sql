-- ============================================================================
-- DataForge AI - Qualification Rules Seed Data
-- Baseline scoring dimensions per entity type (D1-D7)
-- Version: 1.1 — now includes load_method column (REST_API)
-- Date: 2026-02-11
-- ============================================================================
--
-- Seeds qualification_rules for 3 entity types:
--   SUPPLIER_MASTER  (6 dimensions: D1-D6)
--   CUSTOMER_MASTER  (6 dimensions: D1-D6)
--   EMPLOYEE_MASTER  (7 dimensions: D1-D7, includes Date Effectivity)
--
-- Source: docs/DatasetQualification/ design specifications
-- JSON seed: migrations/seed_data/qualification_rules_seed.json
--
-- IMPORTANT: Run AFTER migration 20260211_0040_add_load_method_to_qualification_rules.py
-- This is idempotent — uses ON CONFLICT DO NOTHING.
-- ============================================================================

BEGIN;

-- ============================================================================
-- SUPPLIER_MASTER  (entity_code = 'SUPPLIER_MASTER')
-- Weights: D1=0.15, D2=0.30, D3=0.10, D4=0.20(stub), D5=0.15, D6=0.10(stub)
-- ============================================================================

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
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10}',
     'Validates file structure: malformed rows, row-shifts, encoding errors, special characters, multiline data, commas in cells'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.30, false,
     '{"mandatory_columns":["supplier_name","supplier_number","supplier_type","country","address_name","procurement_bu"],"min_completeness_pct":95.0}',
     'Checks that mandatory columns are present and populated above threshold (Oracle REST API)'),
    ('REST_API', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"supplier_name":240,"supplier_number":30,"country":60,"procurement_bu":240},"patterns":{"email":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$","phone":"^[+]?[0-9\\s\\-().]{7,20}$"},"valid_values":{}}',
     'Validates data patterns, max lengths, and allowed values per column'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.20, true,
     '{}',
     'Validates cross-entity references (stub: returns 100.0 — future phase)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["supplier_number"],"block_threshold_pct":1.0}',
     'Detects duplicate records based on natural key columns'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub: returns 100.0 — future phase)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'SUPPLIER_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ============================================================================
-- CUSTOMER_MASTER  (entity_code = 'CUSTOMER_MASTER')
-- Weights: D1=0.10, D2=0.25, D3=0.10, D4=0.25(stub), D5=0.20, D6=0.10(stub)
-- ============================================================================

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
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10}',
     'Validates file structure: malformed rows, row-shifts, encoding errors, special characters, multiline data, commas in cells'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.25, false,
     '{"mandatory_columns":["party_name","party_type","account_number","source_system_ref","country","customer_class","currency","payment_terms"],"min_completeness_pct":97.0}',
     'Checks that mandatory columns are present and populated above threshold (Oracle REST API)'),
    ('REST_API', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"party_name":360,"account_number":30,"country":60,"currency":15},"patterns":{"email":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$","phone":"^[+]?[0-9\\s\\-().]{7,20}$"},"valid_values":{"party_type":["ORGANIZATION","PERSON"]}}',
     'Validates data patterns, max lengths, and allowed values per column'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.25, true,
     '{}',
     'Validates cross-entity references (stub: returns 100.0 — future phase)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.20, false,
     '{"natural_key_columns":["source_system_ref"],"composite_keys":[["party_name","country"]],"party_dup_block_pct":0.5,"acct_dup_block_pct":1.0,"block_threshold_pct":1.0}',
     'Detects duplicate records based on natural key columns'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub: returns 100.0 — future phase)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'CUSTOMER_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ============================================================================
-- EMPLOYEE_MASTER  (entity_code = 'EMPLOYEE_MASTER')
-- Weights: D1=0.05, D2=0.20, D3=0.10, D4=0.20(stub), D5=0.15, D6=0.10(stub), D7=0.20
-- Only HCM entity includes D7 Date Effectivity
-- ============================================================================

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
     '{"row_shift_block_pct":5.0,"special_char_threshold_pct":10.0,"multiline_threshold_pct":5.0,"comma_in_cell_threshold_pct":10.0,"malformed_penalty_factor":50,"row_shift_penalty_factor":40,"encoding_error_penalty":10}',
     'Validates file structure: malformed rows, row-shifts, encoding errors, special characters, multiline data, commas in cells'),
    ('REST_API', 'D2', 'Mandatory Field Completeness', 0.20, false,
     '{"mandatory_columns":["person_number","last_name","first_name","legislation_code","legal_employer","worker_type","business_unit","start_date","assignment_number","assignment_status","date_of_birth","gender","job","grade","location"],"min_completeness_pct":98.0}',
     'Checks that mandatory columns are present and populated above threshold (Oracle REST API)'),
    ('REST_API', 'D3', 'Domain Validity', 0.10, false,
     '{"max_lengths":{"person_number":30,"first_name":150,"last_name":150,"assignment_number":30,"business_unit":240,"job":240,"grade":240,"location":240},"patterns":{"email":"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"},"valid_values":{"gender":["M","F","X"],"worker_type":["E","C"]}}',
     'Validates data patterns, max lengths, and allowed values per column'),
    ('REST_API', 'D4', 'Reference Data Validity', 0.20, true,
     '{}',
     'Validates cross-entity references (stub: returns 100.0 — future phase)'),
    ('REST_API', 'D5', 'Uniqueness & Duplicates', 0.15, false,
     '{"natural_key_columns":["person_number"],"block_threshold_pct":0.0}',
     'Detects duplicate records based on natural key columns. Zero tolerance for HCM.'),
    ('REST_API', 'D6', 'Mapping Coverage', 0.10, true,
     '{}',
     'Validates source-to-target mapping completeness (stub: returns 100.0 — future phase)'),
    ('REST_API', 'D7', 'Date Effectivity', 0.20, false,
     '{"date_columns":["start_date","hire_date","effective_start_date","termination_date"],"date_format":"YYYY-MM-DD","future_date_tolerance_days":365,"check_overlapping":true}',
     'Validates date columns for format compliance, null dates, future dates, overlapping effective dates (HCM only)')
) AS v(load_method, dimension_code, dimension_name, weight, is_stub, config, description)
WHERE et.entity_code = 'EMPLOYEE_MASTER'
ON CONFLICT ON CONSTRAINT uq_qualification_rule_entity_dim_lm_ver DO NOTHING;


-- ============================================================================
-- Verification
-- ============================================================================
DO $$
DECLARE
    rule_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO rule_count FROM qualification_rules;
    RAISE NOTICE 'Qualification rules seeded: % total rules', rule_count;
END $$;

COMMIT;
