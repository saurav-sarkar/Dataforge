-- ============================================================================
-- 27 — Mapping Rule Templates (22 templates)
-- Reusable patterns for AI-assisted and manual field mapping transformations.
-- Each template has: definition (the rule logic), parameters_schema (user fills),
-- and example_parameters (sample usage).
-- ============================================================================

INSERT INTO rule_templates (id, template_code, template_name, category, description, rule_type, template_definition, parameters_schema, example_usage, example_parameters, is_active)
VALUES

-- ═══════════════════════════════════════════════════════════════════════════
-- DIRECT MAPPING (3)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-DIRECT-001', 'Exact Name Match', 'MAP_DIRECT',
 'Maps source field to target when names match exactly (case-insensitive). Highest confidence mapping.',
 'FUNCTION',
 '{"type": "direct", "match_strategy": "exact_name", "case_sensitive": false, "trim_underscores": true}'::json,
 '{"properties": {"source_field": {"type": "string"}, "target_field": {"type": "string"}}}'::json,
 'SUPPLIER_NAME → SupplierName: exact match after case/underscore normalization',
 '{"source_field": "SUPPLIER_NAME", "target_field": "SupplierName"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-DIRECT-002', 'Type-Compatible Direct Map', 'MAP_DIRECT',
 'Maps source to target when names match and data types are compatible (e.g., VARCHAR→STRING, NUMBER→INTEGER).',
 'FUNCTION',
 '{"type": "direct", "match_strategy": "type_compatible", "type_compatibility": {"VARCHAR2": ["STRING", "TEXT"], "NUMBER": ["INTEGER", "DECIMAL", "FLOAT"], "DATE": ["TIMESTAMP", "DATETIME"]}}'::json,
 '{"properties": {"source_field": {"type": "string"}, "target_field": {"type": "string"}, "source_type": {"type": "string"}, "target_type": {"type": "string"}}}'::json,
 'AMOUNT (NUMBER) → Amount (DECIMAL): type-compatible direct mapping',
 '{"source_field": "AMOUNT", "target_field": "Amount", "source_type": "NUMBER", "target_type": "DECIMAL"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-DIRECT-003', 'Alias / Synonym Match', 'MAP_DIRECT',
 'Maps source to target using known synonyms and abbreviations. Uses built-in thesaurus dictionary.',
 'FUNCTION',
 '{"type": "direct", "match_strategy": "synonym", "thesaurus": "built_in", "min_confidence": 0.75}'::json,
 '{"properties": {"source_field": {"type": "string"}, "target_field": {"type": "string"}, "synonym_pair": {"type": "string"}}}'::json,
 'VENDOR_NAME → SupplierName: synonym match (Vendor = Supplier)',
 '{"source_field": "VENDOR_NAME", "target_field": "SupplierName", "synonym_pair": "vendor=supplier"}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- TRANSFORMATION (4)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-XFORM-001', 'Date Format Conversion', 'MAP_TRANSFORM',
 'Converts date values between formats. Handles DD-MON-YYYY, YYYY-MM-DD, MM/DD/YYYY, and Oracle DATE/TIMESTAMP types.',
 'TRANSFORMATION',
 '{"type": "transform", "transform": "date_format", "source_format": "{source_format}", "target_format": "{target_format}", "null_handling": "preserve"}'::json,
 '{"properties": {"source_format": {"type": "string", "enum": ["DD-MON-YYYY", "YYYY-MM-DD", "MM/DD/YYYY", "DD/MM/YYYY", "YYYYMMDD"]}, "target_format": {"type": "string", "enum": ["YYYY-MM-DD", "DD-MON-YYYY", "YYYY-MM-DDTHH:MI:SS"]}}}'::json,
 'HIRE_DATE (DD/MM/YYYY) → HireDate (YYYY-MM-DD)',
 '{"source_format": "DD/MM/YYYY", "target_format": "YYYY-MM-DD"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-XFORM-002', 'Case Conversion', 'MAP_TRANSFORM',
 'Converts text case: UPPER, LOWER, TITLE (first letter of each word), or INITCAP (Oracle-style).',
 'TRANSFORMATION',
 '{"type": "transform", "transform": "case_convert", "case": "{target_case}", "trim_first": true}'::json,
 '{"properties": {"target_case": {"type": "string", "enum": ["UPPER", "LOWER", "TITLE", "INITCAP"]}}}'::json,
 'supplier name → Supplier Name (TITLE case)',
 '{"target_case": "TITLE"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-XFORM-003', 'Trim and Pad', 'MAP_TRANSFORM',
 'Trims whitespace (LTRIM/RTRIM/TRIM) and/or pads to fixed length (LPAD/RPAD). Common for code fields.',
 'TRANSFORMATION',
 '{"type": "transform", "transform": "trim_pad", "trim": "{trim_type}", "pad": {"enabled": false, "direction": "LEFT", "length": 0, "char": "0"}}'::json,
 '{"properties": {"trim_type": {"type": "string", "enum": ["TRIM", "LTRIM", "RTRIM", "NONE"]}, "pad_enabled": {"type": "boolean"}, "pad_direction": {"type": "string", "enum": ["LEFT", "RIGHT"]}, "pad_length": {"type": "integer"}, "pad_char": {"type": "string", "maxLength": 1}}}'::json,
 'Account code "  1234  " → "001234" (trim + left-pad to 6)',
 '{"trim_type": "TRIM", "pad_enabled": true, "pad_direction": "LEFT", "pad_length": 6, "pad_char": "0"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-XFORM-004', 'Number Format', 'MAP_TRANSFORM',
 'Formats numeric values: precision, scale, currency symbol removal, thousands separator handling.',
 'TRANSFORMATION',
 '{"type": "transform", "transform": "number_format", "precision": "{precision}", "scale": "{scale}", "strip_currency": true, "strip_thousands_sep": true}'::json,
 '{"properties": {"precision": {"type": "integer", "minimum": 1, "maximum": 38}, "scale": {"type": "integer", "minimum": 0, "maximum": 18}, "strip_currency": {"type": "boolean"}, "strip_thousands_sep": {"type": "boolean"}}}'::json,
 '"$1,234.50" → 1234.50 (strip currency, strip thousands, precision 10 scale 2)',
 '{"precision": 10, "scale": 2, "strip_currency": true, "strip_thousands_sep": true}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- CONCATENATION (2)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-CONCAT-001', 'Multi-Field Concatenation', 'MAP_CONCAT',
 'Combines multiple source fields into one target field with configurable separator. Handles NULL fields gracefully.',
 'TRANSFORMATION',
 '{"type": "concat", "fields": [], "separator": "{separator}", "null_handling": "skip", "trim_result": true}'::json,
 '{"properties": {"fields": {"type": "array", "items": {"type": "string"}, "minItems": 2}, "separator": {"type": "string", "default": " "}, "null_handling": {"type": "string", "enum": ["skip", "empty", "default"]}}}'::json,
 'FIRST_NAME + " " + LAST_NAME → FullName',
 '{"fields": ["FIRST_NAME", "LAST_NAME"], "separator": " ", "null_handling": "skip"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-CONCAT-002', 'Address Line Builder', 'MAP_CONCAT',
 'Specialized concatenation for building Oracle Fusion address lines from multiple source address fields.',
 'TRANSFORMATION',
 '{"type": "concat", "subtype": "address", "line_fields": {"line1": [], "line2": [], "line3": [], "line4": []}, "separator": " ", "trim_empty_lines": true}'::json,
 '{"properties": {"line1_fields": {"type": "array", "items": {"type": "string"}}, "line2_fields": {"type": "array", "items": {"type": "string"}}, "line3_fields": {"type": "array", "items": {"type": "string"}}, "separator": {"type": "string", "default": " "}}}'::json,
 'ADDR1 + ADDR2 → AddressLine1, CITY + STATE + ZIP → AddressLine2',
 '{"line1_fields": ["ADDR1", "ADDR2"], "line2_fields": ["CITY", "STATE", "ZIP"], "separator": " "}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- SPLIT (2)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-SPLIT-001', 'Delimited Field Split', 'MAP_SPLIT',
 'Splits a source field by delimiter into multiple target fields. Configurable: delimiter, max parts, trim.',
 'TRANSFORMATION',
 '{"type": "split", "delimiter": "{delimiter}", "target_fields": [], "max_parts": 0, "trim_parts": true}'::json,
 '{"properties": {"delimiter": {"type": "string", "default": ","}, "target_fields": {"type": "array", "items": {"type": "string"}, "minItems": 2}, "max_parts": {"type": "integer", "default": 0, "description": "0 = unlimited"}}}'::json,
 'FULL_NAME "Smith, John" → LastName="Smith", FirstName="John"',
 '{"delimiter": ", ", "target_fields": ["LastName", "FirstName"], "max_parts": 2}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-SPLIT-002', 'Fixed-Width Extraction (SUBSTR)', 'MAP_SPLIT',
 'Extracts substring from fixed positions. Used for composite code fields where positions have meaning.',
 'TRANSFORMATION',
 '{"type": "split", "subtype": "substr", "extractions": [{"start": 0, "length": 0, "target_field": ""}]}'::json,
 '{"properties": {"extractions": {"type": "array", "items": {"type": "object", "properties": {"start": {"type": "integer"}, "length": {"type": "integer"}, "target_field": {"type": "string"}}}}}}'::json,
 'GL_CODE "1000-200-30" → Company="1000" (pos 0-4), Department="200" (pos 5-8)',
 '{"extractions": [{"start": 0, "length": 4, "target_field": "CompanySegment"}, {"start": 5, "length": 3, "target_field": "DepartmentSegment"}]}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- LOOKUP (3)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-LOOKUP-001', 'Simple Reference Lookup', 'MAP_LOOKUP',
 'Translates source value to target value using a reference table with single key-value pair lookup.',
 'LOOKUP',
 '{"type": "lookup", "reference_table": "{ref_table}", "source_key": "{source_key}", "target_value": "{target_value}", "on_miss": "FLAG"}'::json,
 '{"properties": {"ref_table": {"type": "string"}, "source_key": {"type": "string"}, "target_value": {"type": "string"}, "on_miss": {"type": "string", "enum": ["FLAG", "NULL", "DEFAULT", "ERROR"]}}}'::json,
 'COUNTRY_CODE "US" → CountryName "United States" via REF_COUNTRIES',
 '{"ref_table": "REF_COUNTRIES", "source_key": "country_code", "target_value": "country_name", "on_miss": "FLAG"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-LOOKUP-002', 'Multi-Key Composite Lookup', 'MAP_LOOKUP',
 'Lookup using composite key (multiple source fields joined). Required for multi-dimensional reference data.',
 'LOOKUP',
 '{"type": "lookup", "subtype": "composite", "reference_table": "{ref_table}", "source_keys": [], "target_value": "{target_value}", "on_miss": "FLAG"}'::json,
 '{"properties": {"ref_table": {"type": "string"}, "source_keys": {"type": "array", "items": {"type": "object", "properties": {"source_field": {"type": "string"}, "ref_field": {"type": "string"}}}}, "target_value": {"type": "string"}, "on_miss": {"type": "string", "enum": ["FLAG", "NULL", "DEFAULT", "ERROR"]}}}'::json,
 'COUNTRY + REGION → TerritoryId via REF_TERRITORIES (composite key)',
 '{"ref_table": "REF_TERRITORIES", "source_keys": [{"source_field": "COUNTRY", "ref_field": "country_code"}, {"source_field": "REGION", "ref_field": "region_code"}], "target_value": "territory_id", "on_miss": "FLAG"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-LOOKUP-003', 'Cascading Lookup with Fallback', 'MAP_LOOKUP',
 'Tries multiple reference tables in order. First match wins. Used when reference data is split across tables.',
 'LOOKUP',
 '{"type": "lookup", "subtype": "cascade", "lookups": [{"reference_table": "", "source_key": "", "target_value": ""}], "on_all_miss": "FLAG"}'::json,
 '{"properties": {"lookups": {"type": "array", "items": {"type": "object", "properties": {"reference_table": {"type": "string"}, "source_key": {"type": "string"}, "target_value": {"type": "string"}}}}, "on_all_miss": {"type": "string", "enum": ["FLAG", "NULL", "DEFAULT", "ERROR"]}}}'::json,
 'ITEM_CODE → try REF_ITEMS_PRIMARY, then REF_ITEMS_SECONDARY, then FLAG',
 '{"lookups": [{"reference_table": "REF_ITEMS_PRIMARY", "source_key": "item_code", "target_value": "fusion_item_id"}, {"reference_table": "REF_ITEMS_SECONDARY", "source_key": "item_code", "target_value": "fusion_item_id"}], "on_all_miss": "FLAG"}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- CONDITIONAL (2)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-COND-001', 'CASE/WHEN Value Mapping', 'MAP_CONDITIONAL',
 'Maps source values to target values using CASE/WHEN logic. Configurable conditions and fallback default.',
 'FUNCTION',
 '{"type": "conditional", "cases": [{"when": "", "then": ""}], "default": null}'::json,
 '{"properties": {"cases": {"type": "array", "items": {"type": "object", "properties": {"when": {"type": "string"}, "then": {"type": "string"}}}}, "default": {"type": "string", "nullable": true}}}'::json,
 'STATUS "A"→"Active", "I"→"Inactive", else→"Unknown"',
 '{"cases": [{"when": "A", "then": "Active"}, {"when": "I", "then": "Inactive"}], "default": "Unknown"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-COND-002', 'NULL Handling (COALESCE)', 'MAP_CONDITIONAL',
 'Handles NULL source values with fallback chain. Tries each field/value in order until non-NULL found.',
 'FUNCTION',
 '{"type": "conditional", "subtype": "coalesce", "fallback_fields": [], "final_default": null}'::json,
 '{"properties": {"fallback_fields": {"type": "array", "items": {"type": "string"}, "minItems": 1}, "final_default": {"type": "string", "nullable": true}}}'::json,
 'COALESCE(MOBILE_PHONE, WORK_PHONE, HOME_PHONE, "N/A") → PhoneNumber',
 '{"fallback_fields": ["MOBILE_PHONE", "WORK_PHONE", "HOME_PHONE"], "final_default": "N/A"}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- DEFAULT VALUE (2)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-DEFAULT-001', 'Static Constant Value', 'MAP_DEFAULT',
 'Sets target field to a fixed constant value. Used for fields that always have the same value in the target.',
 'FUNCTION',
 '{"type": "default", "subtype": "constant", "value": "{constant_value}"}'::json,
 '{"properties": {"constant_value": {"type": "string"}}}'::json,
 'SourceSystem = "LEGACY_ERP" (constant for all records)',
 '{"constant_value": "LEGACY_ERP"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-DEFAULT-002', 'System-Generated Value', 'MAP_DEFAULT',
 'Generates value at mapping time: SYSDATE (current date), UUID (unique ID), SEQUENCE (auto-increment), ROW_NUMBER.',
 'FUNCTION',
 '{"type": "default", "subtype": "system", "generator": "{generator_type}", "format": null}'::json,
 '{"properties": {"generator_type": {"type": "string", "enum": ["SYSDATE", "UUID", "SEQUENCE", "ROW_NUMBER"]}, "format": {"type": "string", "nullable": true, "description": "Optional format pattern for SYSDATE"}}}'::json,
 'CreationDate = SYSDATE (auto-populated at mapping time)',
 '{"generator_type": "SYSDATE", "format": "YYYY-MM-DD"}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- DERIVED / COMPUTED (2)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-DERIVED-001', 'Arithmetic Expression', 'MAP_DERIVED',
 'Computes target value from arithmetic expression involving source fields: +, -, *, /, ROUND, ABS.',
 'FUNCTION',
 '{"type": "derived", "subtype": "arithmetic", "expression": "{expression}", "result_type": "NUMBER"}'::json,
 '{"properties": {"expression": {"type": "string", "description": "Arithmetic expression using field names"}, "result_type": {"type": "string", "enum": ["NUMBER", "INTEGER"]}}}'::json,
 'TotalAmount = QUANTITY * UNIT_PRICE * (1 - DISCOUNT_PCT / 100)',
 '{"expression": "QUANTITY * UNIT_PRICE * (1 - DISCOUNT_PCT / 100)", "result_type": "NUMBER"}'::json,
 true),

(gen_random_uuid(), 'MAP-TPL-DERIVED-002', 'Cross-Field Calculation', 'MAP_DERIVED',
 'Derives target from multiple source fields using business logic: age from DOB, fiscal year from date, etc.',
 'FUNCTION',
 '{"type": "derived", "subtype": "cross_field", "calculation": "{calculation_type}", "input_fields": [], "parameters": {}}'::json,
 '{"properties": {"calculation_type": {"type": "string", "enum": ["AGE_FROM_DOB", "FISCAL_YEAR", "DAYS_BETWEEN", "PERCENTAGE", "CUSTOM"]}, "input_fields": {"type": "array", "items": {"type": "string"}}, "parameters": {"type": "object"}}}'::json,
 'Age = years between DATE_OF_BIRTH and SYSDATE',
 '{"calculation_type": "AGE_FROM_DOB", "input_fields": ["DATE_OF_BIRTH"], "parameters": {"as_of": "SYSDATE"}}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- ENRICHMENT (1)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-ENRICH-001', 'Cross-Reference Augmentation', 'MAP_ENRICHMENT',
 'Enriches source record with additional data from reference tables. Pulls multiple fields from one lookup.',
 'LOOKUP',
 '{"type": "enrichment", "reference_table": "{ref_table}", "join_key": {"source": "", "ref": ""}, "pull_fields": [], "prefix": ""}'::json,
 '{"properties": {"ref_table": {"type": "string"}, "join_key": {"type": "object", "properties": {"source": {"type": "string"}, "ref": {"type": "string"}}}, "pull_fields": {"type": "array", "items": {"type": "string"}}, "prefix": {"type": "string", "description": "Optional prefix for pulled field names"}}}'::json,
 'Enrich employee record with department name and manager from REF_DEPARTMENTS',
 '{"ref_table": "REF_DEPARTMENTS", "join_key": {"source": "DEPT_CODE", "ref": "department_code"}, "pull_fields": ["department_name", "manager_name"], "prefix": ""}'::json,
 true),

-- ═══════════════════════════════════════════════════════════════════════════
-- VALIDATION (1)
-- ═══════════════════════════════════════════════════════════════════════════

(gen_random_uuid(), 'MAP-TPL-VALID-001', 'Pre-Load Field Validation', 'MAP_VALIDATION',
 'Validates mapped field value before load: required check, type check, length check, allowed values, regex pattern.',
 'VALIDATION',
 '{"type": "validation", "checks": [{"check": "required"}, {"check": "max_length", "value": 0}, {"check": "allowed_values", "values": []}, {"check": "regex", "pattern": ""}]}'::json,
 '{"properties": {"checks": {"type": "array", "items": {"type": "object", "properties": {"check": {"type": "string", "enum": ["required", "max_length", "min_length", "allowed_values", "regex", "data_type", "range"]}, "value": {"description": "Check-specific value"}}}}}}'::json,
 'SupplierNumber: required, max_length=30, pattern [A-Z0-9-]+',
 '{"checks": [{"check": "required"}, {"check": "max_length", "value": 30}, {"check": "regex", "pattern": "^[A-Z0-9-]+$"}]}'::json,
 true)

ON CONFLICT (template_code) DO NOTHING;

-- ============================================================================
-- Verification
-- ============================================================================
SELECT 'Mapping templates' AS check_type, COUNT(*) AS total
FROM rule_templates WHERE category LIKE 'MAP_%';
