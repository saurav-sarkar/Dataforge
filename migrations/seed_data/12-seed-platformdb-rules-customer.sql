-- ============================================================================
-- DataForge AI - Customer Master Rules
-- Module 2: Customer Master (16 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Customer Master rules.
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- Idempotent: ON CONFLICT (rule_code) DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- CUSTOMER MASTER RULES (Module 2 — 16 rules)
-- ============================================================================
-- Section A: Names & Identity (CUST-G-001 to CUST-G-005)
-- Section B: Numbers & Codes (CUST-G-010 to CUST-G-012)
-- Section C: Tax Registration (CUST-TAX-001 to CUST-TAX-003)
-- Section D: Contact Details (CUST-COMM-001 to CUST-COMM-003)
-- Section E: Deduplication (CUST-DUPE-001, CUST-DUPE-002)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Customer Names & Identity (CUST-G-001 to CUST-G-005)
-- -------------------------------------------------------

(gen_random_uuid(), 'CUST-G-001', 'Clean Customer Name (Spaces, Punctuation)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Remove extra spaces, leading/trailing spaces, and duplicate punctuation from the customer name.',
 '  ABC   Manufacturing,, Inc.  ', 'ABC Manufacturing, Inc.',
 'Extra spaces and strange punctuation cause the same customer to appear different across systems.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"remove_extra_spaces": true, "remove_duplicate_punctuation": true, "trim": true}, "handbook_references": ["CUST-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 100, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "name", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CUST-G-002', 'Generate Customer Search Name',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Store a clean version of the customer name for searching and matching (Search Name), while preserving the original legacy name.',
 'ABC Mfg Co (North Division)', 'Search Name: ABC MANUFACTURING CO NORTH DIVISION',
 'A separate Search Name lets us standardize for matching while keeping the original text for reference.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"generate_search_name": true, "remove_parenthetical": false, "expand_abbreviations": true, "abbreviation_map": {"MFG": "MANUFACTURING", "CORP": "CORPORATION", "INTL": "INTERNATIONAL", "SVCS": "SERVICES", "MGMT": "MANAGEMENT"}}, "handbook_references": ["CUST-G-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 11, 101, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "search_name", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CUST-G-003', 'Standardize Customer Legal Suffixes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Standardize common legal suffixes (Inc, Ltd, LLC, Pvt Ltd, GmbH, etc.) in a consistent way, but do not remove them.',
 'ABC Manufacturing incorporated', 'ABC Manufacturing Inc',
 'Legal suffixes matter, but there should be one standard way of writing them to avoid duplicates.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"suffix_map": {"INCORPORATED": "Inc", "INCORPORATION": "Inc", "LIMITED": "Ltd", "COMPANY": "Co", "CORPORATION": "Corp", "GESELLSCHAFT MIT BESCHRANKTER HAFTUNG": "GmbH", "PRIVATE LIMITED": "Pvt Ltd", "PUBLIC LIMITED COMPANY": "PLC", "SOCIETE ANONYME": "SA", "SOCIEDAD ANONIMA": "SA"}, "preserve_suffix": true, "case_sensitive": false}, "handbook_references": ["CUST-G-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 102, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "legal_suffix", "standardization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CUST-G-004', 'Normalize Customer Name to UPPER CASE for Matching',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Normalize case for the internal matching version of the customer name (usually UPPER CASE).',
 'ABC Manufacturing Inc', 'Match: ABC MANUFACTURING INC',
 'Using one consistent case internally makes it easier to match records from different OpCos and systems.',
 'TRANSFORMATION',
 '{"type": "text_case_conversion", "config": {"target_case": "UPPER", "apply_to_fields": ["customer_search_name"]}, "handbook_references": ["CUST-G-004"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 13, 103, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "name", "caps", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CUST-G-005', 'Assign Consolidated Customer Key',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Ensure each customer has at least one stable internal key that links all legacy records (Consolidated Customer ID).',
 'Multiple legacy IDs across OpCos', 'CUST_CONSOL_000123 linked to legacy IDs',
 'Without a consolidated key, the same customer loaded from multiple OpCos can become multiple parties in Fusion.',
 'TRANSFORMATION',
 '{"type": "consolidated_key_generation", "config": {"prefix": "CUST_CONSOL_", "format": "CUST_CONSOL_{sequence:06d}", "link_legacy_ids": true}, "handbook_references": ["CUST-G-005"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 14, 104, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "consolidated_key", "deduplication", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Customer Numbers and Codes (CUST-G-010 to CUST-G-012)
-- -------------------------------------------------------

(gen_random_uuid(), 'CUST-G-010', 'Preserve Legacy Customer Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Preserve legacy customer numbers in a dedicated Legacy Customer Number field with an OpCo indicator.',
 'OpCo=Airetech, Cust#=C1234', 'Fusion: 10000123, Legacy: AIRETECH:C1234',
 'Direct reuse of legacy numbers can cause conflicts between OpCos and restrict numbering rules in Fusion.',
 'TRANSFORMATION',
 '{"type": "legacy_number_preservation", "config": {"legacy_field": "legacy_customer_number", "format": "{opco_code}:{legacy_number}", "preserve_original": true}, "handbook_references": ["CUST-G-010"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 20, 110, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "legacy_number", "traceability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CUST-G-011', 'Apply Fusion Customer Numbering Scheme',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Fusion customer numbers follow a single numbering scheme agreed at the group level.',
 'Various legacy formats', '8-digit numeric codes starting from 10000000',
 'A single numbering pattern avoids confusion and makes it easier to onboard new OpCos.',
 'TRANSFORMATION',
 '{"type": "fusion_numbering", "config": {"format": "numeric", "length": 8, "start_from": 10000000, "auto_generate": true}, "handbook_references": ["CUST-G-011"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 21, 111, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "fusion_number", "numbering", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CUST-G-012', 'Maintain OpCo-Specific Customer Code',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Where required, maintain an OpCo-specific code or short name in a separate attribute.',
 'Various OpCo codes', 'ATS-CUST-00123 stored in dedicated field',
 'Allows OpCos to retain familiar identifiers without polluting the core Fusion customer number.',
 'TRANSFORMATION',
 '{"type": "opco_code_assignment", "config": {"field": "opco_customer_code", "format": "{opco_prefix}-CUST-{sequence:05d}"}, "handbook_references": ["CUST-G-012"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 22, 112, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "opco_code", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- C: Customer Tax Registration (CUST-TAX-001 to CUST-TAX-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'CUST-TAX-001', 'Normalize Customer Tax Registration Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_TAX_REGISTRATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Store tax registration numbers without spaces or dashes in the internal format, but allow formatted display.',
 '12-3456789 (US EIN)', '123456789',
 'Standardizing the internal storage makes it easier to validate and match tax numbers from different sources.',
 'TRANSFORMATION',
 '{"type": "tax_id_normalization", "config": {"strip_chars": [" ", "-", "."], "store_original": true, "original_field": "tax_registration_original"}, "handbook_references": ["CUST-TAX-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 120, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "tax", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CUST-TAX-002', 'Validate Customer Tax Number Patterns',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_TAX_REGISTRATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Where possible, validate tax numbers against known patterns (length, allowed characters) per country.',
 'Indian GSTIN must be 15 chars', 'Pattern validated or flagged',
 'Basic pattern checks catch obvious errors early (for example, truncated or malformed numbers).',
 'VALIDATION',
 '{"type": "tax_id_validation", "config": {"patterns": {"US_EIN": "^\\d{9}$", "US_SSN": "^\\d{9}$", "IN_GSTIN": "^\\d{2}[A-Z]{5}\\d{4}[A-Z]{1}[A-Z\\d]{1}[Z]{1}[A-Z\\d]{1}$", "IN_PAN": "^[A-Z]{5}\\d{4}[A-Z]{1}$", "GB_VAT": "^GB\\d{9}$|^GB\\d{12}$", "AU_ABN": "^\\d{11}$"}, "flag_invalid": true, "preserve_original": true}, "handbook_references": ["CUST-TAX-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 121, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "tax", "validation", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'CUST-TAX-003', 'Flag Invalid Tax Numbers for Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_TAX_REGISTRATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Do not silently change tax numbers; if a tax number looks invalid, flag it for review and keep the original value.',
 'GSTIN fails pattern check', 'Mark as Invalid Format, keep original',
 'Tax identifiers are sensitive. Business needs to review and fix them; we should not guess corrections.',
 'VALIDATION',
 '{"type": "tax_id_validation", "config": {"on_invalid": "FLAG_AND_STORE", "flag_field": "tax_validation_status", "flag_value": "INVALID_FORMAT", "store_reason": true, "never_auto_correct": true}, "handbook_references": ["CUST-TAX-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 42, 122, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "tax", "flagging", "review", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Customer Contact Details (CUST-COMM-001 to CUST-COMM-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'CUST-COMM-001', 'Clean Customer Email Addresses',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Trim extra spaces from email addresses and convert the domain part to lower case.',
 ' AR@EXAMPLE.COM  ', 'AR@example.com',
 'Email systems treat the domain as case-insensitive; a standardized form reduces duplicates and errors.',
 'TRANSFORMATION',
 '{"type": "email_normalization", "config": {"trim": true, "lowercase_domain": true, "validate_format": true}, "handbook_references": ["CUST-COMM-001"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 50, 130, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "email", "cleanup", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'CUST-COMM-002', 'Standardize Customer Phone Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Where country information is known, store phone numbers in an internationally recognizable format with country code.',
 '(206) 555-1234', '+12065551234',
 'A consistent phone format is important for integration with telephony systems and duplicate detection.',
 'TRANSFORMATION',
 '{"type": "phone_standardization", "config": {"output_format": "E.164", "default_country_code": "+1", "validate_length": true}, "handbook_references": ["CUST-COMM-002"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 51, 131, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "phone", "e164", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'CUST-COMM-003', 'Strip Non-Phone Content from Phone Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Remove obvious non-phone content from phone fields (e.g., "ask for John"). Move such text to a notes field.',
 '+12065551234 (ask for John)', 'Phone="+12065551234"; Note="ask for John"',
 'Keeps phone fields machine-usable while preserving helpful comments in a proper place.',
 'TRANSFORMATION',
 '{"type": "phone_standardization", "config": {"strip_comments": true, "move_comments_to": "phone_notes", "comment_patterns": ["ask for", "ext", "extension", "attn"]}, "handbook_references": ["CUST-COMM-003"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 52, 132, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "phone", "comment_stripping", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- E: Customer Deduplication (CUST-DUPE-001, CUST-DUPE-002)
-- -------------------------------------------------------

(gen_random_uuid(), 'CUST-DUPE-001', 'Identify Duplicate Customers Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Use a combination of normalized customer name, tax registration, and standardized address to identify strong candidate duplicates.',
 'ABC Manufacturing Inc in OpCo1 and ABC Mfg. Inc. in OpCo2', 'Flagged as 0.95 match score',
 'A multi-factor approach reduces false matches and helps us identify true group-wide customers.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["customer_search_name", "tax_registration_normalized", "address_normalized"], "scoring": {"name_weight": 0.4, "tax_weight": 0.35, "address_weight": 0.25}, "threshold": 0.85, "flag_for_review": true}, "handbook_references": ["CUST-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 200, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "deduplication", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CUST-DUPE-002', 'Flag Customer Duplicates for Business Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Flag duplicates for business review; do not automatically merge customers without explicit approval.',
 'Two records flagged as 0.95 match', 'Sent to data steward for decision',
 'Customer consolidation has commercial, legal, and operational implications. Business must remain in control.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"action": "FLAG_FOR_REVIEW", "never_auto_merge": true, "assign_to": "data_steward", "include_match_score": true}, "handbook_references": ["CUST-DUPE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 201, 201, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["customer", "deduplication", "review", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Customer Rules (CUST-*)' as module, COUNT(*) as rule_count FROM rules WHERE rule_code LIKE 'CUST-%';
