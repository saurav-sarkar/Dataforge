-- ============================================================================
-- 29 — Transformation Rule Categories + Sample Transformation Rules
-- Module: DASM (pipeline_stage = TRANSFORMATION)
-- Version: 1.0
-- Date: 2026-03-03
-- ============================================================================
-- Seeds transformation-specific rule categories (TRN_*) and sample rules
-- for the TransformationsPage workbench.
-- Depends on: 05-seed (DC_ categories/scopes), 0058 migration (pipeline_stage column)
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: CREATE TRANSFORMATION RULE CATEGORIES
-- ============================================================================

INSERT INTO rule_categories (
    id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by
) VALUES
    (gen_random_uuid(), 'TRN_LOOKUP', 'Reference Table Lookup', 'DASM',
     'Rules for translating source values via reference table lookups. Supports single-value lookups (e.g., state name → state code) and multi-field cross-table joins.',
     300, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'TRN_CALCULATION', 'Field Calculation', 'DASM',
     'Rules for computing target field values from mathematical expressions involving source fields. Supports arithmetic operations, rounding, and null handling.',
     310, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'TRN_CONCAT', 'Field Concatenation', 'DASM',
     'Rules for combining multiple source fields into a single target field. Supports separator-based joining and template-based formatting with field placeholders.',
     320, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;

-- ============================================================================
-- STEP 2: CREATE TRANSFORMATION RULE SCOPE
-- ============================================================================

INSERT INTO rule_scopes (
    id, scope_code, scope_name, scope_type, country_code, description, is_active
) VALUES
    (gen_random_uuid(), 'TRN_GLOBAL', 'Global Transformation Rules', 'GLOBAL', NULL,
     'Applied to all entity types during the transformation pipeline stage. Reference table lookups, calculations, and field concatenations.',
     true),

    (gen_random_uuid(), 'TRN_CUSTOMER', 'Customer Transformation Rules', 'GLOBAL', NULL,
     'Transformation rules specific to customer master data. Lookups, enrichment, and field derivation for customer records.',
     true),

    (gen_random_uuid(), 'TRN_SUPPLIER', 'Supplier Transformation Rules', 'GLOBAL', NULL,
     'Transformation rules specific to supplier master data. Lookups, enrichment, and field derivation for supplier records.',
     true)
ON CONFLICT (scope_code) DO NOTHING;

-- ============================================================================
-- STEP 3: SAMPLE TRANSFORMATION RULES (3 rules)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- RULE 1: TRN-LOOKUP-001 — State Name → State Code (ref_table_lookup)
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    pipeline_stage, priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags
) VALUES (
    gen_random_uuid(),
    'TRN-LOOKUP-001',
    'State Name to State Code Lookup',
    (SELECT id FROM rule_categories WHERE category_code = 'TRN_LOOKUP'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'TRN_GLOBAL'),
    'Converts full US state names to their two-letter USPS state codes using a reference table lookup. Flags unmapped values for review.',
    'Arizona', 'AZ',
    'Oracle Fusion requires standardized two-letter state codes. Full state names from legacy systems must be converted before loading.',
    'TRANSFORMATION',
    '{"type": "ref_table_lookup", "config": {"reference_table_name": "ref_state_codes", "lookup_key_column": "state_name", "return_column": "state_code", "source_field": "state", "target_field": "state_code", "case_insensitive": true, "default_value": null, "flag_unmapped": true}}'::json,
    'TRANSFORMATION', 10, 100, false, 'ACTIVE', '1.0',
    'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
    '["transformation", "lookup", "state_code", "reference_table"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 2: TRN-CONCAT-001 — Full Address Concatenation (field_concatenation)
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    pipeline_stage, priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags
) VALUES (
    gen_random_uuid(),
    'TRN-CONCAT-001',
    'Build Full Address from Components',
    (SELECT id FROM rule_categories WHERE category_code = 'TRN_CONCAT'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'TRN_GLOBAL'),
    'Concatenates address components (city, state code, zip code) into a single full_address field. Skips empty components to avoid trailing separators.',
    'city=Phoenix, state_code=AZ, zip_code=85001', 'Phoenix, AZ 85001',
    'Oracle Fusion address import requires a formatted composite address field derived from individual address components.',
    'TRANSFORMATION',
    '{"type": "field_concatenation", "config": {"template": "{city}, {state_code} {zip_code}", "target_field": "full_address", "skip_empty": true}}'::json,
    'TRANSFORMATION', 20, 200, false, 'ACTIVE', '1.0',
    'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
    '["transformation", "concatenation", "address", "field_derivation"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 3: TRN-CALC-001 — Line Total Calculation (field_calculation)
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    pipeline_stage, priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags
) VALUES (
    gen_random_uuid(),
    'TRN-CALC-001',
    'Calculate Line Total (Quantity x Unit Price)',
    (SELECT id FROM rule_categories WHERE category_code = 'TRN_CALCULATION'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'TRN_GLOBAL'),
    'Computes the line_total field by multiplying quantity and unit_price. Rounds to 2 decimal places. Treats null values as zero.',
    'quantity=10, unit_price=25.50', 'line_total=255.00',
    'Oracle Fusion line-level imports require a pre-calculated line total for validation against header totals.',
    'TRANSFORMATION',
    '{"type": "field_calculation", "config": {"expression": "{quantity} * {unit_price}", "target_field": "line_total", "decimal_places": 2, "null_handling": "zero"}}'::json,
    'TRANSFORMATION', 30, 300, false, 'ACTIVE', '1.0',
    'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER", "SALES_ORDER", "AR_INVOICE", "AP_INVOICE"]'::jsonb,
    '["transformation", "calculation", "line_total", "arithmetic"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

COMMIT;

-- ============================================================================
-- Verification
-- ============================================================================
SELECT 'Transformation categories' AS check_type, COUNT(*) AS total
FROM rule_categories WHERE category_code LIKE 'TRN_%';

SELECT 'Transformation scopes' AS check_type, COUNT(*) AS total
FROM rule_scopes WHERE scope_code LIKE 'TRN_%';

SELECT 'Transformation rules' AS check_type, COUNT(*) AS total
FROM rules WHERE pipeline_stage = 'TRANSFORMATION' AND rule_code LIKE 'TRN-%';
