-- ============================================================================
-- DataForge AI - Supplier Master Rules
-- Module 3: Supplier Master (19 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Supplier Master rules.
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- Idempotent: ON CONFLICT (rule_code) DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- SUPPLIER MASTER RULES (Module 3 — 19 rules)
-- ============================================================================
-- Section A: Names & Identity (SUPP-G-001 to SUPP-G-005)
-- Section B: Numbers & Codes (SUPP-G-010 to SUPP-G-012)
-- Section C: Tax Registration (SUPP-TAX-001 to SUPP-TAX-003)
-- Section D: Bank Accounts (SUPP-BANK-001 to SUPP-BANK-003)
-- Section E: Contact Details (SUPP-COMM-001 to SUPP-COMM-003)
-- Section F: Deduplication (SUPP-DUPE-001, SUPP-DUPE-002)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Supplier Names & Identity (SUPP-G-001 to SUPP-G-005)
-- -------------------------------------------------------

(gen_random_uuid(), 'SUPP-G-001', 'Clean Supplier Name (Spaces, Punctuation)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Remove extra spaces, leading/trailing spaces, and duplicate punctuation from the supplier name.',
 '  XYZ   Bearings,, GmbH  ', 'XYZ Bearings, GmbH',
 'Without basic cleanup, the same supplier can appear under many slightly different names.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"remove_extra_spaces": true, "remove_duplicate_punctuation": true, "trim": true}, "handbook_references": ["SUPP-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 300, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "name", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-G-002', 'Generate Supplier Search Name',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Store a clean internal version of the supplier name (Supplier Search Name) in a consistent format for matching.',
 'X.Y.Z. Bearings Co (Europe)', 'Search Name: XYZ BEARINGS CO EUROPE',
 'A normalized search name allows us to identify the same supplier across OpCos.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"generate_search_name": true, "strip_periods": true, "remove_parenthetical": false, "expand_abbreviations": true}, "handbook_references": ["SUPP-G-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 11, 301, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "search_name", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-G-003', 'Standardize Supplier Legal Suffixes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Standardize legal suffixes (Ltd, Limited, LLC, Inc, GmbH, S.A., Pvt Ltd, etc.) but do not remove them.',
 'XYZ Bearings Gesellschaft mit beschrankter Haftung', 'XYZ Bearings GmbH',
 'Legal suffixes are important for contracts and legal documents. They must be present but standardized.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"suffix_map": {"INCORPORATED": "Inc", "LIMITED": "Ltd", "COMPANY": "Co", "CORPORATION": "Corp", "GESELLSCHAFT MIT BESCHRANKTER HAFTUNG": "GmbH", "PRIVATE LIMITED": "Pvt Ltd", "PUBLIC LIMITED COMPANY": "PLC", "SOCIETE ANONYME": "SA", "SOCIEDAD ANONIMA": "SA", "AKTIENGESELLSCHAFT": "AG"}, "preserve_suffix": true}, "handbook_references": ["SUPP-G-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 302, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "legal_suffix", "standardization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-G-004', 'Normalize Supplier Name to UPPER CASE for Matching',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Normalize the internal matching version of the name to a consistent case (usually UPPER CASE).',
 'XYZ Bearings GmbH', 'Match: XYZ BEARINGS GMBH',
 'Consistent case inside the engine is critical for reliable fuzzy matching and deduplication.',
 'TRANSFORMATION',
 '{"type": "text_case_conversion", "config": {"target_case": "UPPER", "apply_to_fields": ["supplier_search_name"]}, "handbook_references": ["SUPP-G-004"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 13, 303, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "name", "caps", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-G-005', 'Assign Consolidated Supplier Key',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Ensure that each supplier is linked to a stable internal consolidated key that ties together all legacy IDs.',
 'Multiple legacy IDs across OpCos', 'SUPP_CONSOL_000045 linked to all legacy codes',
 'This prevents the same supplier being accidentally loaded as multiple distinct suppliers in Fusion.',
 'TRANSFORMATION',
 '{"type": "consolidated_key_generation", "config": {"prefix": "SUPP_CONSOL_", "format": "SUPP_CONSOL_{sequence:06d}", "link_legacy_ids": true}, "handbook_references": ["SUPP-G-005"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 14, 304, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "consolidated_key", "deduplication", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Supplier Numbers and Codes (SUPP-G-010 to SUPP-G-012)
-- -------------------------------------------------------

(gen_random_uuid(), 'SUPP-G-010', 'Preserve Legacy Supplier Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Preserve legacy supplier numbers in a dedicated Legacy Supplier Number field with an OpCo indicator.',
 'OpCo=ATS, Vendor#=V0001', 'Fusion: 20000045, Legacy: ATS:V0001',
 'Reusing legacy numbers directly can cause duplicates and conflicts when multiple OpCos are merged.',
 'TRANSFORMATION',
 '{"type": "legacy_number_preservation", "config": {"legacy_field": "legacy_supplier_number", "format": "{opco_code}:{legacy_number}", "preserve_original": true}, "handbook_references": ["SUPP-G-010"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 20, 310, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "legacy_number", "traceability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-G-011', 'Apply Fusion Supplier Numbering Scheme',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Fusion supplier numbers follow a single group-wide numbering pattern.',
 'Various legacy formats', '8-10 digit numeric supplier numbers',
 'Consistent numbering makes it easier to operate and integrate with AP automation, banks, etc.',
 'TRANSFORMATION',
 '{"type": "fusion_numbering", "config": {"format": "numeric", "length": 10, "start_from": 20000000, "auto_generate": true}, "handbook_references": ["SUPP-G-011"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 21, 311, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "fusion_number", "numbering", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-G-012', 'Maintain OpCo-Specific Supplier Code',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Where needed, maintain an OpCo-specific supplier code as a separate attribute.',
 'Various OpCo codes', 'DORSE-SUP-000123 stored in dedicated field',
 'Allows OpCos to keep familiar identifiers for local reporting without compromising the central supplier number.',
 'TRANSFORMATION',
 '{"type": "opco_code_assignment", "config": {"field": "opco_supplier_code", "format": "{opco_prefix}-SUP-{sequence:06d}"}, "handbook_references": ["SUPP-G-012"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 22, 312, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "opco_code", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- C: Supplier Tax Registration (SUPP-TAX-001 to SUPP-TAX-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'SUPP-TAX-001', 'Normalize Supplier Tax Registration Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_TAX_REGISTRATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Store tax registration numbers in a normalized internal format (no spaces, no dashes), and keep the original.',
 'DE 123 456 789', 'DE123456789',
 'A normalized format makes it easier to validate and match, while keeping the original preserves auditability.',
 'TRANSFORMATION',
 '{"type": "tax_id_normalization", "config": {"strip_chars": [" ", "-", "."], "store_original": true, "original_field": "tax_registration_original"}, "handbook_references": ["SUPP-TAX-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 320, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "tax", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-TAX-002', 'Validate Supplier Tax Number Patterns',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_TAX_REGISTRATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Apply basic pattern validation per country (length, structure) and flag registrations that do not match.',
 'EU VAT, Indian GSTIN, US EIN/TIN', 'Pattern validated or flagged',
 'Pattern validation catches clearly incorrect tax IDs early so business can review and correct them.',
 'VALIDATION',
 '{"type": "tax_id_validation", "config": {"patterns": {"EU_VAT": "^[A-Z]{2}\\d{8,12}$", "IN_GSTIN": "^\\d{2}[A-Z]{5}\\d{4}[A-Z]{1}[A-Z\\d]{1}[Z]{1}[A-Z\\d]{1}$", "US_EIN": "^\\d{9}$", "US_TIN": "^\\d{9}$", "AU_ABN": "^\\d{11}$"}, "flag_invalid": true}, "handbook_references": ["SUPP-TAX-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 321, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "tax", "validation", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'SUPP-TAX-003', 'Flag Invalid Supplier Tax Numbers for Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_TAX_REGISTRATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Do not auto-correct or guess tax numbers. Invalid or suspicious numbers must be flagged and sent for review.',
 'GSTIN with 12 chars instead of 15', 'Flagged "Invalid Format"',
 'Tax IDs are legally sensitive. Human review is required before any correction.',
 'VALIDATION',
 '{"type": "tax_id_validation", "config": {"on_invalid": "FLAG_AND_STORE", "flag_field": "tax_validation_status", "flag_value": "INVALID_FORMAT", "never_auto_correct": true}, "handbook_references": ["SUPP-TAX-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 42, 322, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "tax", "flagging", "review", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Supplier Bank Accounts (SUPP-BANK-001 to SUPP-BANK-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'SUPP-BANK-001', 'Separate Bank Account Fields (IBAN, BIC, Routing)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_PAYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Store bank account numbers and routing/IFSC/IBAN codes in separate, clearly labeled fields.',
 'IBAN: DE89 3704 0044 0532 0130 00, BIC: COBADEFFXXX in one field', 'IBAN="DE89370400440532013000", BIC="COBADEFFXXX"',
 'Separating these values makes it possible to validate them and integrate with payment systems.',
 'TRANSFORMATION',
 '{"type": "bank_field_separation", "config": {"extract_iban": true, "extract_bic": true, "extract_routing": true, "extract_ifsc": true, "normalize_iban": true, "strip_spaces": true}, "handbook_references": ["SUPP-BANK-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 60, 330, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "bank", "iban", "separation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-BANK-002', 'Validate Bank Format Patterns (IBAN, IFSC)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_PAYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Normalize country-specific bank formats and perform basic pattern checks.',
 'IBAN length and structure', 'Verified or flagged',
 'Reduces failed payments and simplifies integration with banks and payment gateways.',
 'VALIDATION',
 '{"type": "bank_validation", "config": {"iban_length_by_country": {"DE": 22, "GB": 22, "FR": 27, "ES": 24, "IT": 27, "NL": 18}, "ifsc_pattern": "^[A-Z]{4}0[A-Z0-9]{6}$", "routing_pattern": "^\\d{9}$", "flag_invalid": true}, "handbook_references": ["SUPP-BANK-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 61, 331, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "bank", "validation", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'SUPP-BANK-003', 'Flag Incomplete Bank Details for Re-onboarding',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_PAYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Do not carry bank details from legacy systems where ownership is unclear or the data is incomplete.',
 'Missing IBAN for EU supplier', 'Mark as "Bank Details to be Confirmed"',
 'Ensures that payments are not attempted to unverified or incomplete bank accounts.',
 'VALIDATION',
 '{"type": "bank_validation", "config": {"check_completeness": true, "required_eu": ["iban", "bic"], "required_in": ["ifsc", "account_number"], "required_us": ["routing_number", "account_number"], "on_incomplete": "FLAG_FOR_REONBOARDING", "flag_value": "BANK_DETAILS_TO_BE_CONFIRMED"}, "handbook_references": ["SUPP-BANK-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 62, 332, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "bank", "completeness", "re-onboarding", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- E: Supplier Contact Details (SUPP-COMM-001 to SUPP-COMM-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'SUPP-COMM-001', 'Clean Supplier Email Addresses',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Clean up email addresses, remove extra spaces, and standardize to a consistent format (lowercase domain).',
 ' AP@XYZ-BEARINGS.COM  ', 'AP@xyz-bearings.com',
 'Supports reliable communication and reduces bounce rates.',
 'TRANSFORMATION',
 '{"type": "email_normalization", "config": {"trim": true, "lowercase_domain": true, "validate_format": true}, "handbook_references": ["SUPP-COMM-001"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 50, 340, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "email", "cleanup", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'SUPP-COMM-002', 'Separate AP Email from General Contact Email',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Separate general contact emails (e.g., info@) from AP-specific emails (e.g., invoices@) where possible.',
 'Mixed emails in one field', 'AP Email="ap@xyz.com", General Email="info@xyz.com"',
 'Ensures that invoices and payment communication go to the right mailbox.',
 'TRANSFORMATION',
 '{"type": "email_normalization", "config": {"separate_ap_email": true, "ap_keywords": ["ap@", "invoice", "accounts.payable", "payable", "remittance"], "general_keywords": ["info@", "contact@", "general@"]}, "handbook_references": ["SUPP-COMM-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 51, 341, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "email", "ap_separation", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'SUPP-COMM-003', 'Standardize Supplier Phone Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Normalize phone numbers to a standard format with country code where possible.',
 '(044) 2345 6789', '+914423456789',
 'Reliable phone formats support follow-up and integration with telephony/CRM systems.',
 'TRANSFORMATION',
 '{"type": "phone_standardization", "config": {"output_format": "E.164", "default_country_code": "+1", "validate_length": true}, "handbook_references": ["SUPP-COMM-003"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 52, 342, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "phone", "e164", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- F: Supplier Deduplication (SUPP-DUPE-001, SUPP-DUPE-002)
-- -------------------------------------------------------

(gen_random_uuid(), 'SUPP-DUPE-001', 'Identify Duplicate Suppliers Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Use a combination of normalized supplier name, tax registration, and bank country to identify strong duplicate candidates.',
 'XYZ Bearings GmbH in OpCo1 and X.Y.Z. Bearings in OpCo2 with same VAT', 'Flagged as match',
 'This multi-factor approach avoids relying only on name, which can be misleading.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["supplier_search_name", "tax_registration_normalized", "bank_country"], "scoring": {"name_weight": 0.4, "tax_weight": 0.35, "bank_country_weight": 0.25}, "threshold": 0.85, "flag_for_review": true}, "handbook_references": ["SUPP-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 400, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "deduplication", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SUPP-DUPE-002', 'Flag Supplier Duplicates for Procurement Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Flag duplicates for review by Procurement/AP and data governance teams; do not automatically merge.',
 'Match score 0.93', 'Human reviews and approves/rejects consolidation',
 'Supplier consolidation affects contracts, pricing, and payment history. It must be business-driven.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"action": "FLAG_FOR_REVIEW", "never_auto_merge": true, "assign_to": "procurement_ap_team", "include_match_score": true}, "handbook_references": ["SUPP-DUPE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 201, 401, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["supplier", "deduplication", "review", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Supplier Rules (SUPP-*)' as module, COUNT(*) as rule_count FROM rules WHERE rule_code LIKE 'SUPP-%';
