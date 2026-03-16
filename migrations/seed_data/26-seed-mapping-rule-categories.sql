-- ============================================================================
-- 26 — Mapping Rule Categories (module = MAPPING)
-- 10 categories for AI-assisted + manual mapping orchestration
-- ============================================================================

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'MAP_DIRECT', 'Direct Field Mapping', 'MAPPING',
     'One-to-one field mappings where source field maps directly to target field. Includes exact name match, type-compatible match, and alias/synonym match.',
     200, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_TRANSFORM', 'Field Transformation', 'MAPPING',
     'Rules for transforming field values during mapping: date format conversion, case conversion (UPPER/LOWER/TITLE), trim/pad, number formatting, and precision adjustments.',
     210, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_CONCAT', 'Field Concatenation', 'MAPPING',
     'Rules for combining multiple source fields into a single target field with configurable separators and ordering. Common: address lines, full names, composite keys.',
     220, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_SPLIT', 'Field Splitting', 'MAPPING',
     'Rules for splitting a single source field into multiple target fields using delimiters, fixed-width extraction (SUBSTR), or pattern matching.',
     230, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_LOOKUP', 'Reference Lookup', 'MAPPING',
     'Rules for translating source values to target values via reference table lookups. Supports simple key-value, multi-key composite, and cascading fallback lookups.',
     240, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_CONDITIONAL', 'Conditional Mapping', 'MAPPING',
     'Rules for CASE/WHEN logic: map different source values or fields to target based on conditions. Includes NULL handling (COALESCE/NVL) and default fallback.',
     250, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_DEFAULT', 'Default Value Assignment', 'MAPPING',
     'Rules for assigning constant values, system-generated values (SYSDATE, sequences, UUIDs), or computed defaults when source is NULL or absent.',
     260, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_DERIVED', 'Derived / Computed Field', 'MAPPING',
     'Rules for calculating target field values from expressions involving multiple source fields: arithmetic, string operations, cross-field calculations.',
     270, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_ENRICHMENT', 'Data Enrichment', 'MAPPING',
     'Rules for augmenting source data with external reference data during mapping: cross-reference lookups, geographic enrichment, code-to-description expansion.',
     280, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'MAP_VALIDATION', 'Mapping Validation', 'MAPPING',
     'Pre-load validation rules applied to mapped field values: required-field check, data type validation, length enforcement, allowed-values check, referential integrity.',
     290, true, 'SYSTEM', 'SYSTEM')

ON CONFLICT (category_code) DO NOTHING;

-- ============================================================================
-- Verification
-- ============================================================================
SELECT 'Mapping categories' AS check_type, COUNT(*) AS total
FROM rule_categories WHERE module = 'MAPPING';
