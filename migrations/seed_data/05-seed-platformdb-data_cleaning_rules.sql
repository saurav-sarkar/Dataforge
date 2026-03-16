-- ============================================================================
-- DataForge AI - Data Cleaning Rules Seed Data
-- Oracle Fusion Handbook Aligned
-- Version: 1.0
-- Date: 2026-01-12
-- ============================================================================

-- IMPORTANT: Run this AFTER your existing migrations
-- This populates the rules engine with data cleaning rules

BEGIN;

-- ============================================================================
-- STEP 1: CREATE RULE CATEGORIES
-- ============================================================================

INSERT INTO rule_categories (
    id, 
    category_code, 
    category_name, 
    module, 
    description, 
    display_order, 
    is_active,
    created_by,
    updated_by
) VALUES
    (
        gen_random_uuid(),
        'DC_ENTITY_NAME',
        'Entity Name Cleaning',
        'DASM',
        'Rules for cleaning and standardizing entity names. Covers customer and supplier name normalization per Oracle Fusion handbook (CUST-G-xxx, SUPP-G-xxx).',
        10,
        true,
        'SYSTEM',
        'SYSTEM'
    ),
    (
        gen_random_uuid(),
        'DC_ADDRESS',
        'Address Cleaning',
        'DASM',
        'Rules for parsing and standardizing addresses. Includes multi-line parsing, component extraction, and format standardization per Oracle Fusion handbook (ADDR-G-xxx, ADDR-US-xxx).',
        20,
        true,
        'SYSTEM',
        'SYSTEM'
    ),
    (
        gen_random_uuid(),
        'DC_PHONE_EMAIL',
        'Phone & Email Cleaning',
        'DASM',
        'Rules for standardizing phone numbers and email addresses. Implements E.164 format and email normalization per handbook (CUST-COMM-xxx, SUPP-COMM-xxx).',
        30,
        true,
        'SYSTEM',
        'SYSTEM'
    ),
    (
        gen_random_uuid(),
        'DC_GEOCODING',
        'Geocoding & Validation',
        'DASM',
        'Rules for address geocoding via OSM and address validation. Implements ADDR-G-007/008 validation requirements.',
        40,
        true,
        'SYSTEM',
        'SYSTEM'
    ),
    (
        gen_random_uuid(),
        'DC_FORMATTING',
        'Data Formatting',
        'DASM',
        'Rules for CAPS, spaces, punctuation, and special characters. Implements ADDR-G-001/002/005/006 formatting standards.',
        50,
        true,
        'SYSTEM',
        'SYSTEM'
    )
ON CONFLICT (category_code) DO NOTHING;

-- ============================================================================
-- STEP 2: CREATE RULE SCOPES
-- ============================================================================

INSERT INTO rule_scopes (
    id,
    scope_code,
    scope_name,
    scope_type,
    country_code,
    description,
    is_active
) VALUES
    (
        gen_random_uuid(),
        'DC_CUSTOMER',
        'Customer Data Cleaning',
        'GLOBAL',
        NULL,
        'Applied to customer master data records. Implements CUST-G-xxx handbook rules.',
        true
    ),
    (
        gen_random_uuid(),
        'DC_SUPPLIER',
        'Supplier Data Cleaning',
        'GLOBAL',
        NULL,
        'Applied to supplier master data records. Implements SUPP-G-xxx handbook rules.',
        true
    ),
    (
        gen_random_uuid(),
        'DC_GLOBAL',
        'Global Data Cleaning',
        'GLOBAL',
        NULL,
        'Applied to all entity types across customers, suppliers, and other master data. Universal rules from handbook.',
        true
    )
ON CONFLICT (scope_code) DO NOTHING;

-- ============================================================================
-- STEP 3: CREATE RULES (10 RULES)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- RULE 1: DC_ENTITY_001 - Preserve Institutional Entity Names
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_ENTITY_001',
    'Preserve Institutional Entity Names',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Keep complete names for universities, churches, hospitals, and government entities. These institutional names must be preserved in full for legal accuracy and compliance. Partially aligns with CUST-G-001 (cleanup) but adds institutional preservation logic.',
    'University of Baltimore',
    'UNIVERSITY OF BALTIMORE',
    'Institutional names must be preserved completely for legal accuracy, compliance, and proper identification. This prevents incorrect stripping of critical name components.',
    'TRANSFORMATION',
    '{
        "type": "entity_name_preservation",
        "config": {
            "institutional_keywords": [
                "UNIVERSITY", "COLLEGE", "SCHOOL", "ACADEMY", "INSTITUTE",
                "CHURCH", "CATHEDRAL", "CHAPEL", "TEMPLE", "MOSQUE", "SYNAGOGUE",
                "HOSPITAL", "CLINIC", "MEDICAL CENTER", "HEALTHCARE",
                "COUNTY", "CITY", "DEPARTMENT", "AGENCY", "AUTHORITY",
                "GOVERNMENT", "MINISTRY", "BUREAU"
            ],
            "action": "preserve_complete",
            "apply_caps": true,
            "normalize_apostrophes": true,
            "remove_extra_spaces": true
        },
        "handbook_references": ["CUST-G-001 (partial)", "SUPP-G-001 (partial)"],
        "oracle_fusion_requirement": "RECOMMENDED",
        "compliance_notes": "Preserves legal entity names for contracts and compliance"
    }'::json,
    10,
    1,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER"]'::jsonb,
    '["entity_name", "institutional", "preservation", "custom_rule"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 2: DC_ENTITY_002 - Remove Dash-Separated Cities
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_ENTITY_002',
    'Remove Dash-Separated Cities from Entity Names',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Remove city names that appear after separators (dash, comma, slash, pipe) in entity names. Dash-separated cities indicate location, not the legal entity name. Custom rule developed from data analysis.',
    'Holiday Inn - Atlanta',
    'HOLIDAY INN',
    'Dash-separated cities indicate physical location rather than legal entity name. Removing them prevents duplicate entries and improves entity matching across locations.',
    'TRANSFORMATION',
    '{
        "type": "entity_name_city_removal",
        "config": {
            "separators": ["-", "–", "—", ",", "/", "|"],
            "remove_after_separator": true,
            "city_detection": "from_address_field",
            "validate_city": true,
            "preserve_if_brand": true
        },
        "handbook_references": ["Custom rule - not in handbook"],
        "oracle_fusion_requirement": "RECOMMENDED",
        "compliance_notes": "Improves entity deduplication and matching"
    }'::json,
    20,
    2,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER"]'::jsonb,
    '["entity_name", "city_removal", "deduplication", "custom_rule"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 3: DC_ENTITY_003 - Normalize AND to Ampersand
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_ENTITY_003',
    'Normalize AND to Ampersand',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Convert word "AND" (in any case) to ampersand (&) for consistency. This is part of legal suffix standardization as recommended in Oracle Fusion handbook for entity name normalization.',
    'Smith and Sons LLC',
    'SMITH & SONS LLC',
    'Standardizes business entity connectors and legal name formats. Aligns with Oracle Fusion naming conventions per CUST-G-003 and SUPP-G-003 legal suffix standardization.',
    'TRANSFORMATION',
    '{
        "type": "text_normalization",
        "config": {
            "pattern": "\\\\bAND\\\\b|\\\\band\\\\b|\\\\bAnd\\\\b",
            "replacement": "&",
            "case_insensitive": true,
            "word_boundary": true,
            "preserve_context": true
        },
        "handbook_references": ["CUST-G-003", "SUPP-G-003"],
        "oracle_fusion_requirement": "RECOMMENDED",
        "compliance_notes": "Standardizes legal entity name formats"
    }'::json,
    50,
    5,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER"]'::jsonb,
    '["entity_name", "standardization", "handbook_aligned"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 4: DC_ADDR_001 - Parse Multi-line Addresses
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_ADDR_001',
    'Parse Multi-line Addresses',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Split multi-line addresses and extract attention lines (C/o, Attn:, Care Of) into separate field. Implements ADDR-G-003 requirement to separate street from city/state/ZIP.',
    'C/o Dorse & Company\n5000 1st Ave S',
    'attention: "C/O DORSE & COMPANY", address1: "5000 1ST AVE S"',
    'Oracle Fusion expects address components to be properly separated. This prevents attention lines from contaminating street addresses and improves address validation per ADDR-G-003.',
    'TRANSFORMATION',
    '{
        "type": "address_multiline_parser",
        "config": {
            "split_on": "\\n",
            "extract_attention": true,
            "attention_patterns": ["C/O", "ATTN:", "ATTENTION:", "CARE OF", "ATTN"],
            "move_to_field": "attention",
            "preserve_original": true
        },
        "handbook_references": ["ADDR-G-003"],
        "oracle_fusion_requirement": "MANDATORY",
        "compliance_notes": "Required for proper address component separation"
    }'::json,
    10,
    1,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
    '["address", "multiline", "parsing", "handbook_required"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 5: DC_ADDR_002 - Extract Suite/Unit to Address2
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_ADDR_002',
    'Extract Suite/Unit to Address2',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Extract suite, unit, apartment, and floor information from address line 1 and move to address line 2. Implements ADDR-US-001 address component standardization.',
    '2901 3rd Ave Suite# 500',
    'address1: "2901 3RD AVE", address2: "SUITE 500"',
    'Oracle Fusion separates street address from suite/unit information. This improves address validation and aligns with USPS standards per ADDR-US-001.',
    'TRANSFORMATION',
    '{
        "type": "address_component_parser",
        "config": {
            "extract_patterns": [
                "Suite\\\\s*#?\\\\s*(\\\\d+)",
                "Ste\\\\.?\\\\s*(\\\\w+)",
                "Unit\\\\s*(\\\\d+)",
                "Apt\\\\.?\\\\s*(\\\\w+)",
                "Floor\\\\s*(\\\\d+)",
                "Fl\\\\.?\\\\s*(\\\\d+)",
                "#\\\\s*(\\\\d+)"
            ],
            "move_to_field": "address2",
            "normalize_format": true,
            "capitalize": true
        },
        "handbook_references": ["ADDR-US-001"],
        "oracle_fusion_requirement": "RECOMMENDED",
        "compliance_notes": "Aligns with USPS address standards"
    }'::json,
    20,
    2,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
    '["address", "suite", "unit", "parsing", "handbook_aligned"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 6: DC_ADDR_003 - Country Code Standardization (NEW - HANDBOOK CRITICAL)
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_ADDR_003',
    'Standardize Country Codes (ISO 3166-1 alpha-2)',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Convert country names and variations to ISO 3166-1 alpha-2 codes (US, CA, GB, IN, AU). CRITICAL for Oracle Fusion address validation. Implements handbook ADDR-G-004.',
    'United States of America',
    'US',
    'Oracle Fusion REQUIRES ISO 3166-1 alpha-2 country codes for address validation, tax determination, and shipping rules. This is a BLOCKING requirement per ADDR-G-004.',
    'TRANSFORMATION',
    '{
        "type": "country_code_standardization",
        "config": {
            "country_mappings": {
                "United States": "US",
                "United States of America": "US",
                "USA": "US",
                "U.S.A.": "US",
                "U.S.": "US",
                "America": "US",
                "Canada": "CA",
                "United Kingdom": "GB",
                "Great Britain": "GB",
                "UK": "GB",
                "England": "GB",
                "Scotland": "GB",
                "Wales": "GB",
                "India": "IN",
                "Australia": "AU",
                "AUS": "AU"
            },
            "default_country": "US",
            "validate_country_code": true,
            "fail_on_invalid": false,
            "mark_invalid_as": "INVALID_COUNTRY"
        },
        "handbook_references": ["ADDR-G-004"],
        "oracle_fusion_requirement": "MANDATORY",
        "compliance_notes": "BLOCKING requirement for Oracle Fusion address validation and tax calculation"
    }'::json,
    15,
    2,
    true,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
    '["address", "country", "iso_3166", "handbook_required", "blocking"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 7: DC_ADDR_004 - Address Validation & Flagging (NEW - HANDBOOK CRITICAL)
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_ADDR_004',
    'Address Validation & Invalid Flagging',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_GEOCODING'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Validate addresses for required fields (city, state, postal code) and flag invalid or incomplete addresses. Implements ADDR-G-007 and ADDR-G-008 validation requirements.',
    'address with missing city',
    'status: "INVALID", reason: "Missing required field: city"',
    'For shipping and tax purposes, addresses must have minimum required fields. Invalid addresses are stored but flagged for review per ADDR-G-007/008.',
    'VALIDATION',
    '{
        "type": "address_validation",
        "config": {
            "required_fields": {
                "address1": true,
                "city": true,
                "state": false,
                "postal_code": false,
                "country": true
            },
            "required_for_shipping": ["address1", "city", "state", "postal_code", "country"],
            "required_for_billing": ["address1", "city", "country"],
            "validation_rules": {
                "postal_code_pattern": {
                    "US": "^\\\\d{5}(-\\\\d{4})?$",
                    "CA": "^[A-Z]\\\\d[A-Z]\\\\s?\\\\d[A-Z]\\\\d$",
                    "GB": "^[A-Z]{1,2}\\\\d[A-Z\\\\d]?\\\\s?\\\\d[A-Z]{2}$",
                    "IN": "^\\\\d{6}$",
                    "AU": "^\\\\d{4}$"
                },
                "state_code_length": 2
            },
            "on_invalid": "FLAG_AND_STORE",
            "mark_as": "INVALID",
            "store_reason": true
        },
        "handbook_references": ["ADDR-G-007", "ADDR-G-008"],
        "oracle_fusion_requirement": "MANDATORY",
        "compliance_notes": "Required to prevent invalid addresses from being used for shipping and tax calculation"
    }'::json,
    100,
    10,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
    '["address", "validation", "handbook_required", "quality"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 8: DC_GEO_001 - OSM Geocoding & Validation
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_GEO_001',
    'OSM Geocoding & Validation',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_GEOCODING'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Geocode addresses using OpenStreetMap Nominatim API, add latitude/longitude, validate city/state/ZIP, detect PO Boxes. Supports ADDR-US-004 PO Box detection.',
    'address without geocoding',
    'latitude: 47.5602, longitude: -122.3826, osm_place_id: "12345"',
    'Geocoding validates addresses, enables duplicate detection by proximity, and identifies PO Boxes per ADDR-US-004. Critical for address quality scoring.',
    'ENRICHMENT',
    '{
        "type": "osm_geocoding",
        "config": {
            "service": "nominatim",
            "endpoint": "https://nominatim.openstreetmap.org/search",
            "rate_limit_per_sec": 1.0,
            "timeout_seconds": 10,
            "retry_attempts": 3,
            "confidence_threshold": 0.8,
            "add_fields": ["latitude", "longitude", "osm_place_id", "osm_type"],
            "validate_city_state_zip": true,
            "detect_po_box": true,
            "skip_po_boxes": false,
            "fallback_to_usps": false
        },
        "handbook_references": ["ADDR-US-004 (PO Box detection)"],
        "oracle_fusion_requirement": "RECOMMENDED",
        "compliance_notes": "Supports address validation and duplicate detection"
    }'::json,
    100,
    10,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
    '["address", "geocoding", "osm", "validation", "handbook_aligned"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 9: DC_PHONE_001 - Phone E.164 Format
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_PHONE_001',
    'Standardize Phone Numbers to E.164',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Standardize phone numbers to E.164 international format with country code. Implements CUST-COMM-002 and SUPP-COMM-003 phone standardization.',
    '(206) 932-2382',
    '+1-206-932-2382',
    'E.164 format ensures phone numbers are internationally compatible and supports telephony integrations per CUST-COMM-002 and SUPP-COMM-003.',
    'TRANSFORMATION',
    '{
        "type": "phone_standardization",
        "config": {
            "default_country_code": "+1",
            "output_format": "E.164",
            "remove_extensions": false,
            "validate_length": true,
            "min_length": 10,
            "max_length": 15,
            "strip_comments": true,
            "country_specific": {
                "US": {"length": 10, "prefix": "+1"},
                "CA": {"length": 10, "prefix": "+1"},
                "GB": {"length": 10, "prefix": "+44"},
                "IN": {"length": 10, "prefix": "+91"},
                "AU": {"length": 9, "prefix": "+61"}
            }
        },
        "handbook_references": ["CUST-COMM-002", "SUPP-COMM-003"],
        "oracle_fusion_requirement": "RECOMMENDED",
        "compliance_notes": "Standardizes phone format for telephony integration"
    }'::json,
    30,
    3,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
    '["phone", "e164", "standardization", "handbook_aligned"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

-- ----------------------------------------------------------------------------
-- RULE 10: DC_FMT_001 - CAPS Formatting
-- ----------------------------------------------------------------------------
INSERT INTO rules (
    id,
    rule_code,
    rule_name,
    category_id,
    scope_id,
    description,
    example_before,
    example_after,
    reason,
    rule_type,
    rule_definition,
    priority,
    execution_order,
    is_blocking,
    status,
    version,
    business_owner,
    technical_owner,
    created_by,
    updated_by,
    applicable_erp_systems,
    applicable_entity_types,
    tags
) VALUES (
    gen_random_uuid(),
    'DC_FMT_001',
    'Convert Text to UPPER CASE',
    (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
    (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
    'Convert all text to UPPER CASE for standardization. Implements ADDR-G-006, CUST-G-004, and SUPP-G-004 case normalization requirements.',
    'Seattle Coffee LLC',
    'SEATTLE COFFEE LLC',
    'Upper case storage is required by Oracle Fusion handbook for address and entity name matching. Implements ADDR-G-006, CUST-G-004, SUPP-G-004.',
    'TRANSFORMATION',
    '{
        "type": "text_case_conversion",
        "config": {
            "target_case": "UPPER",
            "apply_to_fields": [
                "entity_name_clean",
                "attention",
                "address1_clean",
                "address2_clean",
                "city_clean",
                "state_clean"
            ],
            "exclude_fields": ["email", "website"],
            "remove_extra_spaces": true,
            "normalize_apostrophes": true,
            "remove_special_chars": false,
            "configurable": true
        },
        "handbook_references": ["ADDR-G-006", "CUST-G-004", "SUPP-G-004"],
        "oracle_fusion_requirement": "MANDATORY",
        "compliance_notes": "Required for consistent matching and deduplication"
    }'::json,
    90,
    9,
    false,
    'ACTIVE',
    '1.0',
    'Data Governance',
    'Data Engineering',
    'SYSTEM',
    'SYSTEM',
    '["ORACLE_FUSION"]'::jsonb,
    '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
    '["formatting", "caps", "standardization", "handbook_required"]'::jsonb
)
ON CONFLICT (rule_code) DO NOTHING;

COMMIT;

-- ============================================================================
-- VERIFICATION QUERIES
-- ============================================================================

-- Verify categories
SELECT category_code, category_name, is_active 
FROM rule_categories 
WHERE module = 'DASM'
ORDER BY display_order;

-- Verify scopes
SELECT scope_code, scope_name, is_active 
FROM rule_scopes 
WHERE scope_code LIKE 'DC_%'
ORDER BY scope_code;

-- Verify rules
SELECT 
    rule_code,
    rule_name,
    rule_type,
    execution_order,
    is_blocking,
    status,
    tags
FROM rules
WHERE rule_code LIKE 'DC_%'
ORDER BY execution_order;

-- Count rules by category
SELECT 
    rc.category_code,
    rc.category_name,
    COUNT(r.id) as rule_count
FROM rule_categories rc
LEFT JOIN rules r ON r.category_id = rc.id
WHERE rc.module = 'DASM'
GROUP BY rc.category_code, rc.category_name, rc.display_order
ORDER BY rc.display_order;
