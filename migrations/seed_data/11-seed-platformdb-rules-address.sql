-- ============================================================================
-- DataForge AI - Address Normalization & Site Usage Rules
-- Module 1: Address Normalization (19 rules) + Site Usage (7 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Address rules plus Bill-To, Ship-To, Drop Ship rules.
-- Complements 05-seed-platformdb-data_cleaning_rules.sql (10 DC_ implementation rules).
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- Depends on: 05-seed (existing categories DC_ADDRESS, DC_FORMATTING, DC_GEOCODING, scopes DC_GLOBAL)
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: ADDITIONAL RULE CATEGORIES (shared across modules)
-- ============================================================================
-- Existing from 05: DC_ENTITY_NAME, DC_ADDRESS, DC_PHONE_EMAIL, DC_GEOCODING, DC_FORMATTING

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_TAX_REGISTRATION', 'Tax & Statutory Registration', 'DASM',
     'Rules for normalizing and validating tax registration numbers (GST, VAT, PAN, EIN, TIN). Handbook refs: CUST-TAX-xxx, SUPP-TAX-xxx.',
     60, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_BANK_PAYMENT', 'Bank & Payment Details', 'DASM',
     'Rules for normalizing bank accounts, IBAN, IFSC, routing numbers, and payment methods. Handbook refs: SUPP-BANK-xxx.',
     70, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_NUMBERING', 'Numbers & Codes', 'DASM',
     'Rules for legacy number preservation, Fusion numbering schemes, and OpCo-specific codes. Handbook refs: CUST-G-010..012, SUPP-G-010..012.',
     80, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_DEDUPLICATION', 'Duplicate Detection & Consolidation', 'DASM',
     'Rules for identifying and flagging potential duplicate records across OpCos. Handbook refs: CUST-DUPE-xxx, SUPP-DUPE-xxx, EMP-DUPE-xxx.',
     90, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_SITE_USAGE', 'Site Usage & Shipping', 'DASM',
     'Rules for Bill-To, Ship-To, Drop Ship address validation and site usage assignment.',
     100, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_EMPLOYMENT', 'Employment & Assignment', 'DASM',
     'Rules for employee assignment validation, worker types, FTE, and manager hierarchy. Handbook refs: EMP-ASG-xxx.',
     110, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_ORGANIZATION', 'Organization & Position Mapping', 'DASM',
     'Rules for mapping legacy departments, jobs, positions to Fusion org structures. Handbook refs: EMP-ORG-xxx.',
     120, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_CONTACT', 'Contact Data Management', 'DASM',
     'Rules for contact person records, role assignments, and primary contact designation. Cross-module: Customer, Supplier, Employee.',
     130, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: ADDITIONAL RULE SCOPES
-- ============================================================================
-- Existing from 05: DC_CUSTOMER, DC_SUPPLIER, DC_GLOBAL

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_EMPLOYEE', 'Employee Data Cleaning', 'GLOBAL', NULL,
     'Applied to employee/HCM master data records. Implements EMP-xxx handbook rules.', true),
    (gen_random_uuid(), 'SCOPE_US', 'United States', 'COUNTRY', 'US',
     'Country-specific rules for US addresses, tax (EIN/SSN), state codes, ZIP formats.', true),
    (gen_random_uuid(), 'SCOPE_CA', 'Canada', 'COUNTRY', 'CA',
     'Country-specific rules for Canadian postal codes and province codes.', true),
    (gen_random_uuid(), 'SCOPE_GB', 'United Kingdom', 'COUNTRY', 'GB',
     'Country-specific rules for UK postcodes and address formatting.', true),
    (gen_random_uuid(), 'SCOPE_IN', 'India', 'COUNTRY', 'IN',
     'Country-specific rules for Indian PIN codes, GSTIN, PAN, and address locality.', true),
    (gen_random_uuid(), 'SCOPE_AU', 'Australia', 'COUNTRY', 'AU',
     'Country-specific rules for Australian postcodes and state codes.', true),
    (gen_random_uuid(), 'SCOPE_BILL_TO', 'Bill-To Address', 'GLOBAL', NULL,
     'Rules specific to billing addresses — completeness, formatting for invoices.', true),
    (gen_random_uuid(), 'SCOPE_SHIP_TO', 'Ship-To Address', 'GLOBAL', NULL,
     'Rules specific to shipping addresses — physical delivery validation, no PO Box.', true),
    (gen_random_uuid(), 'SCOPE_DROP_SHIP', 'Drop Ship', 'GLOBAL', NULL,
     'Rules for drop-ship scenarios — supplier ships directly to customer.', true),
    (gen_random_uuid(), 'DC_CONTACT', 'Contact Data', 'GLOBAL', NULL,
     'Applied to contact person records across Customer, Supplier, Employee modules.', true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- STEP 3A: GLOBAL ADDRESS RULES (ADDR-G-001 through ADDR-G-008)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES
(gen_random_uuid(), 'ADDR-G-001', 'Remove Extra Spaces from Address Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
 'Remove extra spaces at the start, middle, or end of address fields.',
 '  123  Main   St   ', '123 Main St',
 'Extra spaces make it harder to match addresses across systems and can cause false duplicates.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"pattern": "\\s+", "replacement": " ", "trim": true, "apply_to_fields": ["address1", "address2", "city", "state"]}, "handbook_references": ["ADDR-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 5, 1, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "spaces", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-G-002', 'Remove Emojis and Non-Printable Characters',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
 'Remove emojis and strange/non-printable characters from address fields.',
 '123 Main St 😊', '123 Main St',
 'Special characters do not add business value for addresses and can break integrations, reports, or downstream API calls.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"remove_emojis": true, "remove_non_printable": true, "preserve_accented": true, "apply_to_fields": ["address1", "address2", "city"]}, "handbook_references": ["ADDR-G-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 6, 2, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "emoji", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-G-003', 'Separate Street from City/State/ZIP',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
 'Ensure Line1 and Line2 only contain street and building information. Move city, state, and postal code into their own fields.',
 '123 Main St Seattle WA 98108', 'Line1="123 Main St", City="Seattle", State="WA", ZIP="98108"',
 'Oracle Fusion expects city, state/province, and postal code to be stored separately. This improves validation and reporting.',
 'TRANSFORMATION',
 '{"type": "address_multiline_parser", "config": {"extract_city_state_zip": true, "split_on": "\\n", "extract_attention": true, "attention_patterns": ["C/O", "ATTN:", "ATTENTION:", "CARE OF"]}, "handbook_references": ["ADDR-G-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 3, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "parsing", "component_separation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-G-004', 'Standardize Country to ISO 3166-1 Alpha-2',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
 'Standardize country to a 2-letter country code (e.g., US, CA, GB, IN, AU), even if the source system uses full names.',
 'United States of America', 'US',
 'A standard country code makes it possible to apply the correct set of rules and simplifies reporting and integrations.',
 'TRANSFORMATION',
 '{"type": "country_code_standardization", "config": {"country_mappings": {"United States": "US", "USA": "US", "U.S.A.": "US", "Canada": "CA", "United Kingdom": "GB", "UK": "GB", "Great Britain": "GB", "India": "IN", "Australia": "AU", "AUS": "AU", "Germany": "DE", "France": "FR", "Japan": "JP", "China": "CN"}, "validate_country_code": true, "fail_on_invalid": false}, "handbook_references": ["ADDR-G-004"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 15, 4, true, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "country", "iso_3166", "handbook_required", "blocking"]'::jsonb),

(gen_random_uuid(), 'ADDR-G-005', 'Remove Repeated and Trailing Punctuation',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
 'Remove repeated punctuation like "---" or ",,," and trailing commas at the end of address lines.',
 '123 Main St,,,', '123 Main St',
 'Repeated punctuation usually comes from manual entry errors and makes addresses look messy and harder to compare.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"remove_repeated_punctuation": true, "remove_trailing_punctuation": true, "pattern_repeated": "([.,;:\\-!?])\\1+", "pattern_trailing": "[.,;:\\-]+$"}, "handbook_references": ["ADDR-G-005"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 7, 5, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "punctuation", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-G-006', 'Store Address in UPPER CASE',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
 'Store the internal canonical address in UPPER CASE, even if it is displayed in Title Case in some screens.',
 '123 East Marginal Way South', '123 EAST MARGINAL WAY SOUTH',
 'Upper case storage makes it easier to compare addresses and remove duplicates. The UI can still show Title Case when needed.',
 'TRANSFORMATION',
 '{"type": "text_case_conversion", "config": {"target_case": "UPPER", "apply_to_fields": ["address1_clean", "address2_clean", "city_clean", "state_clean", "attention"], "exclude_fields": ["email", "website"]}, "handbook_references": ["ADDR-G-006"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 90, 6, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "caps", "formatting", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-G-007', 'Validate Required Address Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GEOCODING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
 'Do not allow a postal or shipping address to be marked as usable if city, state, or postal code is missing.',
 'City is empty but address marked as valid', 'Address flagged as incomplete/invalid',
 'For mailing and tax purposes, we must have enough information to locate the address.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"required_fields": {"address1": true, "city": true, "country": true}, "required_for_shipping": ["address1", "city", "state", "postal_code", "country"], "required_for_billing": ["address1", "city", "country"], "on_invalid": "FLAG_AND_STORE"}, "handbook_references": ["ADDR-G-007"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 100, 7, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "validation", "completeness", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-G-008', 'Flag Invalid Addresses with Reason',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GEOCODING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GLOBAL'),
 'If an address fails validation (e.g., invalid postal code pattern), store it but mark with status INVALID and record the reason.',
 'PIN is 5 digits instead of 6 for India', 'status=INVALID, reason="Invalid PIN format"',
 'We do not want to lose data, but we must distinguish between fully valid and suspect addresses for review and future correction.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"on_invalid": "FLAG_AND_STORE", "mark_as": "INVALID", "store_reason": true, "preserve_original": true}, "handbook_references": ["ADDR-G-008"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 101, 8, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "validation", "flagging", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


-- ============================================================================
-- STEP 3B: UNITED STATES ADDRESS RULES (ADDR-US-001 to ADDR-US-004)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES
(gen_random_uuid(), 'ADDR-US-001', 'Standardize US Street Suffixes and Directions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_US'),
 'Standardize street suffixes (St, Street) and directions (East, E) into a single chosen format per USPS standards.',
 '6719 East Marginal Way South', '6719 E MARGINAL WAY S',
 'Reduces variations like "Street" vs "St" vs "St." so that the same location is always stored in a consistent way.',
 'TRANSFORMATION',
 '{"type": "address_component_parser", "config": {"suffix_map": {"STREET": "ST", "AVENUE": "AVE", "BOULEVARD": "BLVD", "DRIVE": "DR", "ROAD": "RD", "LANE": "LN", "COURT": "CT", "PLACE": "PL", "CIRCLE": "CIR", "HIGHWAY": "HWY", "PARKWAY": "PKWY"}, "direction_map": {"NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W", "NORTHEAST": "NE", "NORTHWEST": "NW", "SOUTHEAST": "SE", "SOUTHWEST": "SW"}}, "handbook_references": ["ADDR-US-001"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 25, 10, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "us", "usps", "suffix", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'ADDR-US-002', 'Use 2-Letter USPS State Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_US'),
 'Always use 2-letter USPS state codes (e.g., WA, CA, NY) instead of full state names.',
 'Washington', 'WA',
 'Oracle Fusion and many tax and shipping systems expect 2-letter state codes. This also reduces spelling issues.',
 'TRANSFORMATION',
 '{"type": "country_code_standardization", "config": {"state_mappings": {"ALABAMA": "AL", "ALASKA": "AK", "ARIZONA": "AZ", "ARKANSAS": "AR", "CALIFORNIA": "CA", "COLORADO": "CO", "CONNECTICUT": "CT", "DELAWARE": "DE", "FLORIDA": "FL", "GEORGIA": "GA", "HAWAII": "HI", "IDAHO": "ID", "ILLINOIS": "IL", "INDIANA": "IN", "IOWA": "IA", "KANSAS": "KS", "KENTUCKY": "KY", "LOUISIANA": "LA", "MAINE": "ME", "MARYLAND": "MD", "MASSACHUSETTS": "MA", "MICHIGAN": "MI", "MINNESOTA": "MN", "MISSISSIPPI": "MS", "MISSOURI": "MO", "MONTANA": "MT", "NEBRASKA": "NE", "NEVADA": "NV", "NEW HAMPSHIRE": "NH", "NEW JERSEY": "NJ", "NEW MEXICO": "NM", "NEW YORK": "NY", "NORTH CAROLINA": "NC", "NORTH DAKOTA": "ND", "OHIO": "OH", "OKLAHOMA": "OK", "OREGON": "OR", "PENNSYLVANIA": "PA", "RHODE ISLAND": "RI", "SOUTH CAROLINA": "SC", "SOUTH DAKOTA": "SD", "TENNESSEE": "TN", "TEXAS": "TX", "UTAH": "UT", "VERMONT": "VT", "VIRGINIA": "VA", "WASHINGTON": "WA", "WEST VIRGINIA": "WV", "WISCONSIN": "WI", "WYOMING": "WY", "DISTRICT OF COLUMBIA": "DC"}, "validate": true}, "handbook_references": ["ADDR-US-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 26, 11, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "us", "state_code", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-US-003', 'Validate and Format US ZIP Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_US'),
 'Ensure ZIP codes are either 5 digits or 5+4 digits (ZIP+4). Reformat where needed.',
 '98108 1234', '98108-1234',
 'Correct ZIP formatting is important for shipping, tax calculation, and address validation services.',
 'TRANSFORMATION',
 '{"type": "address_validation", "config": {"postal_code_pattern": "^\\d{5}(-\\d{4})?$", "normalize": true, "reformat_zip_plus4": true}, "handbook_references": ["ADDR-US-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 27, 12, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "us", "zip", "validation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-US-004', 'Identify PO Box Addresses',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_US'),
 'Identify PO Box addresses and mark them as such (address type = PO Box).',
 'P.O. Box 123', 'Type flagged as PO Box',
 'Some deliveries cannot be made to PO Boxes. Identifying them avoids shipping issues and compliance problems.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"detect_po_box": true, "po_box_patterns": ["P\\.?O\\.?\\s*BOX", "POST\\s*OFFICE\\s*BOX"], "flag_field": "address_type", "flag_value": "PO_BOX"}, "handbook_references": ["ADDR-US-004"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 28, 13, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "us", "po_box", "detection", "handbook_aligned"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


-- ============================================================================
-- STEP 3C: CANADA ADDRESS RULES (ADDR-CA-001, ADDR-CA-002)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES
(gen_random_uuid(), 'ADDR-CA-001', 'Normalize Canadian Postal Codes (A1A 1A1)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_CA'),
 'Normalize postal codes to the A1A 1A1 format and uppercase them.',
 'k1a0b1', 'K1A 0B1',
 'Correct postal code formatting improves mailing reliability and supports validation APIs.',
 'TRANSFORMATION',
 '{"type": "address_validation", "config": {"postal_code_pattern": "^[A-Z]\\d[A-Z]\\s?\\d[A-Z]\\d$", "normalize": true, "uppercase": true, "insert_space": true}, "handbook_references": ["ADDR-CA-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 30, 20, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "canada", "postal_code", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-CA-002', 'Convert Canadian Province Names to 2-Letter Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_CA'),
 'Convert full province names to their 2-letter codes (e.g., Ontario to ON).',
 'Ontario', 'ON',
 'Using official province codes helps with reporting, integrations, and consistency across data sources.',
 'TRANSFORMATION',
 '{"type": "country_code_standardization", "config": {"province_mappings": {"ONTARIO": "ON", "QUEBEC": "QC", "BRITISH COLUMBIA": "BC", "ALBERTA": "AB", "MANITOBA": "MB", "SASKATCHEWAN": "SK", "NOVA SCOTIA": "NS", "NEW BRUNSWICK": "NB", "NEWFOUNDLAND AND LABRADOR": "NL", "PRINCE EDWARD ISLAND": "PE", "NORTHWEST TERRITORIES": "NT", "YUKON": "YT", "NUNAVUT": "NU"}}, "handbook_references": ["ADDR-CA-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 31, 21, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "canada", "province_code", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


-- ============================================================================
-- STEP 3D: UNITED KINGDOM ADDRESS RULES (ADDR-UK-001)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES
(gen_random_uuid(), 'ADDR-UK-001', 'Normalize UK Postcodes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_GB'),
 'Normalize postcodes to upper case and ensure a single space before the final three characters.',
 'sw1a1aa', 'SW1A 1AA',
 'Correct postcode format is critical for Royal Mail and for accurate mapping/geocoding.',
 'TRANSFORMATION',
 '{"type": "address_validation", "config": {"postal_code_pattern": "^[A-Z]{1,2}\\d[A-Z\\d]?\\s?\\d[A-Z]{2}$", "normalize": true, "uppercase": true, "insert_space_before_last_3": true}, "handbook_references": ["ADDR-UK-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 22, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "uk", "postcode", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


-- ============================================================================
-- STEP 3E: INDIA ADDRESS RULES (ADDR-IN-001, ADDR-IN-002)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES
(gen_random_uuid(), 'ADDR-IN-001', 'Enforce Indian 6-Digit PIN Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_IN'),
 'Enforce PIN codes as exactly 6 digits with no letters.',
 '600 034', '600034',
 'A valid 6-digit PIN is needed for deliveries and tax region determination in India.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"postal_code_pattern": "^\\d{6}$", "normalize": true, "strip_spaces": true, "reject_alpha": true}, "handbook_references": ["ADDR-IN-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 33, 23, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "india", "pin_code", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-IN-002', 'Separate Street from Locality in Indian Addresses',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_IN'),
 'Keep building and primary street in Line1, move locality or area names to Line2 where appropriate.',
 'Flat 5, ABC Apartments, 1st Main Road', 'Line1="Flat 5 ABC Apartments 1st Main Road"',
 'Separating street from locality helps the engine standardize addresses and match them more accurately across systems.',
 'TRANSFORMATION',
 '{"type": "address_multiline_parser", "config": {"locality_to_line2": true, "preserve_building_info": true}, "handbook_references": ["ADDR-IN-002"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 34, 24, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "india", "locality", "handbook_aligned"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


-- ============================================================================
-- STEP 3F: AUSTRALIA ADDRESS RULES (ADDR-AU-001, ADDR-AU-002)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES
(gen_random_uuid(), 'ADDR-AU-001', 'Validate Australian 4-Digit Postcodes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_AU'),
 'Ensure postcodes are always 4 digits.',
 '2000 ', '2000',
 'A valid 4-digit postcode is required for deliveries and government reporting in Australia.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"postal_code_pattern": "^\\d{4}$", "normalize": true, "strip_spaces": true}, "handbook_references": ["ADDR-AU-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 35, 25, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "australia", "postcode", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ADDR-AU-002', 'Convert Australian State Names to Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_AU'),
 'Convert full state names to standard state codes (e.g., New South Wales to NSW).',
 'New South Wales', 'NSW',
 'Using official state codes ensures consistent reporting and alignment with national datasets.',
 'TRANSFORMATION',
 '{"type": "country_code_standardization", "config": {"state_mappings": {"NEW SOUTH WALES": "NSW", "VICTORIA": "VIC", "QUEENSLAND": "QLD", "SOUTH AUSTRALIA": "SA", "WESTERN AUSTRALIA": "WA", "TASMANIA": "TAS", "NORTHERN TERRITORY": "NT", "AUSTRALIAN CAPITAL TERRITORY": "ACT"}}, "handbook_references": ["ADDR-AU-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 36, 26, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["address", "australia", "state_code", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


-- ============================================================================
-- STEP 4: SITE USAGE RULES (Bill-To, Ship-To, Drop Ship — 7 rules)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES
-- Bill-To Rules
(gen_random_uuid(), 'SITE-BILLTO-001', 'Validate Bill-To Address Completeness',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_BILL_TO'),
 'Bill-To addresses must have city and country at minimum. State and postal code required where available.',
 'Bill-To with missing city', 'Flagged as incomplete Bill-To',
 'Incomplete billing addresses cause invoice delivery failures, payment delays, and tax determination errors.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"required_fields": {"address1": true, "city": true, "country": true}, "recommended_fields": ["state", "postal_code"], "address_purpose": "BILL_TO", "on_invalid": "FLAG_AND_STORE"}, "handbook_references": ["ADDR-G-007"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 150, 700, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
 '["site_usage", "bill_to", "validation", "completeness"]'::jsonb),

(gen_random_uuid(), 'SITE-BILLTO-002', 'Format Bill-To Address in UPPER CASE',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_BILL_TO'),
 'Bill-To addresses for customers and suppliers must be displayed in UPPER CASE on invoices and statements.',
 '123 East Marginal Way South', '123 EAST MARGINAL WAY SOUTH',
 'UPPER CASE is a common standard for postal addresses on invoices and matches postal guidelines.',
 'TRANSFORMATION',
 '{"type": "text_case_conversion", "config": {"target_case": "UPPER", "apply_to_fields": ["bill_to_address1", "bill_to_address2", "bill_to_city", "bill_to_state"], "address_purpose": "BILL_TO"}, "handbook_references": ["ADDR-G-006", "Section 2.3"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 151, 701, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
 '["site_usage", "bill_to", "formatting", "caps"]'::jsonb),

-- Ship-To Rules
(gen_random_uuid(), 'SITE-SHIPTO-001', 'Validate Ship-To Address for Physical Delivery',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_SHIP_TO'),
 'Ship-To addresses must have full postal information: street, city, state, postal code, and country.',
 'Ship-To missing state and ZIP', 'Flagged as incomplete for shipping',
 'Incomplete shipping addresses cause delivery failures, returned goods, and customer dissatisfaction.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"required_fields": {"address1": true, "city": true, "state": true, "postal_code": true, "country": true}, "address_purpose": "SHIP_TO", "on_invalid": "FLAG_AND_BLOCK"}, "handbook_references": ["ADDR-G-007"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 155, 710, true, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
 '["site_usage", "ship_to", "validation", "blocking"]'::jsonb),

(gen_random_uuid(), 'SITE-SHIPTO-002', 'Reject PO Box for Physical Shipping',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_SHIP_TO'),
 'Ship-To addresses cannot be PO Boxes for physical product deliveries. Flag PO Box Ship-To for review.',
 'P.O. Box 123 as Ship-To', 'Flagged: PO Box not valid for physical shipping',
 'Physical goods cannot be delivered to PO Boxes. Carriers require street addresses for freight.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"detect_po_box": true, "po_box_patterns": ["P\\.?O\\.?\\s*BOX", "POST\\s*OFFICE\\s*BOX"], "address_purpose": "SHIP_TO", "on_po_box": "FLAG_AND_REJECT", "allow_override": true}, "handbook_references": ["ADDR-US-004"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 156, 711, true, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
 '["site_usage", "ship_to", "po_box", "rejection", "blocking"]'::jsonb),

(gen_random_uuid(), 'SITE-SHIPTO-003', 'Format Ship-To Address in UPPER CASE',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_SHIP_TO'),
 'Ship-To addresses displayed in UPPER CASE on shipping labels and carrier documents.',
 '100 Industrial Park Rd', '100 INDUSTRIAL PARK RD',
 'Reduces misreading and aligns with many carrier label formats.',
 'TRANSFORMATION',
 '{"type": "text_case_conversion", "config": {"target_case": "UPPER", "apply_to_fields": ["ship_to_address1", "ship_to_address2", "ship_to_city", "ship_to_state"], "address_purpose": "SHIP_TO"}, "handbook_references": ["ADDR-G-006", "Section 2.3"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 157, 712, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
 '["site_usage", "ship_to", "formatting", "caps"]'::jsonb),

-- Drop Ship Rules
(gen_random_uuid(), 'SITE-DROP-001', 'Validate Drop Ship Address Completeness',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_DROP_SHIP'),
 'Drop Ship addresses must be validated as complete physical addresses. Supplier ships directly to customer location.',
 'Drop Ship with missing building/unit', 'Flagged for address enrichment',
 'Drop Ship failures are costly — wrong or incomplete addresses cause returns, re-ships, and customer complaints.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"required_fields": {"address1": true, "city": true, "state": true, "postal_code": true, "country": true}, "recommended_fields": ["address2", "contact_name", "contact_phone"], "address_purpose": "DROP_SHIP", "on_invalid": "FLAG_AND_BLOCK"}, "handbook_references": ["ADDR-G-007"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 160, 720, true, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
 '["site_usage", "drop_ship", "validation", "blocking"]'::jsonb),

(gen_random_uuid(), 'SITE-DROP-002', 'Reject PO Box for Drop Ship Delivery',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'SCOPE_DROP_SHIP'),
 'Drop Ship addresses cannot be PO Boxes. Supplier must ship to a physical street address.',
 'P.O. Box as Drop Ship destination', 'Rejected: Physical address required for Drop Ship',
 'Drop Ship requires a physical receiving location. PO Boxes cannot accept freight or large parcels.',
 'VALIDATION',
 '{"type": "address_validation", "config": {"detect_po_box": true, "address_purpose": "DROP_SHIP", "on_po_box": "REJECT"}, "handbook_references": ["ADDR-US-004"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 161, 721, true, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
 '["site_usage", "drop_ship", "po_box", "rejection", "blocking"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Address Rules (ADDR-*)' as module, COUNT(*) as rule_count FROM rules WHERE rule_code LIKE 'ADDR-%'
UNION ALL
SELECT 'Site Usage Rules (SITE-*)', COUNT(*) FROM rules WHERE rule_code LIKE 'SITE-%';
