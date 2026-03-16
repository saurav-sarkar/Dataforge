-- ============================================================================
-- DataForge AI - Opportunities Rules
-- Module 7: Opportunities (16 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Opportunity rules for Oracle Fusion Sales / CX.
-- Covers: Identity, Sales Stage, Financials, Linkages, Deduplication.
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: NEW RULE CATEGORIES (Opportunities-specific)
-- ============================================================================
-- Existing from prior seeds: DC_ENTITY_NAME, DC_FORMATTING, DC_NUMBERING,
--   DC_DEDUPLICATION, DC_TAX_REGISTRATION, DC_BANK_PAYMENT, DC_SITE_USAGE,
--   DC_EMPLOYMENT, DC_ORGANIZATION, DC_CONTACT

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_SALES_STAGE', 'Sales Stage & Probability', 'DASM',
     'Rules for normalizing legacy sales stages and probability values into a harmonized group-wide model. Handbook refs: OPP-STAGE-xxx.',
     140, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_CURRENCY_AMOUNT', 'Currency & Amount Normalization', 'DASM',
     'Rules for normalizing opportunity amounts to numeric values, standardizing ISO currency codes, and validating key date fields. Handbook refs: OPP-FIN-xxx.',
     150, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_LINKAGE', 'Record Linkage & Cross-References', 'DASM',
     'Rules for linking opportunity records to Item Master, projects, quotes, and orders in legacy systems. Handbook refs: OPP-LINK-xxx.',
     160, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: NEW RULE SCOPE (DC_OPPORTUNITY)
-- ============================================================================
-- Existing from prior seeds: DC_CUSTOMER, DC_SUPPLIER, DC_GLOBAL, DC_EMPLOYEE,
--   DC_CONTACT, SCOPE_US, SCOPE_CA, SCOPE_GB, SCOPE_IN, SCOPE_AU,
--   SCOPE_BILL_TO, SCOPE_SHIP_TO, SCOPE_DROP_SHIP

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_OPPORTUNITY', 'Opportunity Data Cleaning', 'GLOBAL', NULL,
     'Applied to sales opportunity records (CRM / Fusion Sales CX). Implements OPP-xxx handbook rules for identity, stage, financials, linkages, and deduplication.',
     true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- OPPORTUNITIES RULES (Module 7 — 16 rules)
-- ============================================================================
-- Section A: Opportunity Identity (OPP-G-001 to OPP-G-004)        — execution_order 700-703
-- Section B: Sales Stage & Probability (OPP-STAGE-001 to 003)     — execution_order 710-712
-- Section C: Amount, Currency & Dates (OPP-FIN-001 to OPP-FIN-003)— execution_order 720-722
-- Section D: Item, Project & Legacy Linkages (OPP-LINK-001 to 003) — execution_order 730-732
-- Section E: Deduplication (OPP-DUPE-001 to OPP-DUPE-003)         — execution_order 740-742
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Opportunity Identity (OPP-G-001 to OPP-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'OPP-G-001', 'Clean Opportunity Name (Spaces, Punctuation, Pattern)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Trim spaces, remove duplicate punctuation, and normalize opportunity names to a consistent pattern: <Customer> – <Short Description>.',
 '  ACME   -  Retrofit Fan Upgrade opp  ', 'ACME – Retrofit Fan Upgrade',
 'Clear, consistent opportunity names make reporting and deduplication much easier across OpCos.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"remove_extra_spaces": true, "remove_duplicate_punctuation": true, "trim": true, "pattern": "{customer} – {description}", "normalize_dash": true, "strip_trailing_keywords": ["opp", "opportunity"]}, "handbook_references": ["OPP-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 700, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "name", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'OPP-G-002', 'Preserve Legacy Opportunity Numbers with OpCo Indicator',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Ensure each opportunity in Fusion has a unique internal Opportunity Number; legacy opportunity IDs from each OpCo are stored separately with an OpCo indicator prefix.',
 'ATS legacy opp "ATS-OPP-001"; Dorse legacy opp "OPP-001"', 'Legacy refs: ATS:ATS-OPP-001 and DORSE:OPP-001 stored as legacy_opportunity_number; Fusion number generated separately',
 'Prevents ID clashes between OpCos and keeps a clear audit trail back to legacy CRM / Excel systems.',
 'TRANSFORMATION',
 '{"type": "legacy_number_preservation", "config": {"legacy_field": "legacy_opportunity_number", "format": "{opco_code}:{legacy_number}", "preserve_original": true, "generate_fusion_number": true}, "handbook_references": ["OPP-G-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 701, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "legacy_number", "traceability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'OPP-G-003', 'Link Opportunity to Normalized Customer and Primary Contact',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_LINKAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Link each opportunity to a normalized customer record from the Customer Master and, where possible, to a primary contact person. Free-text customer names are replaced with a resolved Customer Master reference.',
 'Customer="ACME CORPORATION" (free text)', 'Customer linked to normalized "ACME Corporation" in Customer Master; Primary Contact="Jane Smith"',
 'Ensures pipeline and revenue are rolled up correctly by customer and contact across all OpCos.',
 'TRANSFORMATION',
 '{"type": "record_linkage", "config": {"source_field": "customer_name_raw", "target_entity": "CUSTOMER", "match_strategy": "normalized_search_name", "store_link_id": true, "link_id_field": "customer_master_id", "contact_link_field": "primary_contact_id", "on_no_match": "FLAG_FOR_REVIEW"}, "handbook_references": ["OPP-G-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 702, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "customer_link", "contact_link", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'OPP-G-004', 'Capture and Standardize Owning OpCo and Sales Organization',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Capture the owning OpCo and Sales Organization / Business Unit for each opportunity in a standardized way, using approved OpCo codes and BU names.',
 'OpCo="Airetech" (free text); Sales BU="ATS US"', 'OpCo="ATS" (approved code); Sales BU="ATS US Sales" (approved BU name)',
 'Makes it clear which entity owns the opportunity and simplifies OpCo-wise forecasting and pipeline rollup.',
 'TRANSFORMATION',
 '{"type": "opco_code_assignment", "config": {"opco_field": "owning_opco_raw", "opco_code_field": "owning_opco_code", "bu_field": "sales_bu_raw", "bu_normalized_field": "sales_bu_name", "opco_lookup": "approved_opco_codes", "bu_lookup": "approved_bu_names", "on_no_match": "FLAG_FOR_REVIEW"}, "handbook_references": ["OPP-G-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 703, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "opco", "sales_org", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Sales Stage & Probability (OPP-STAGE-001 to OPP-STAGE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'OPP-STAGE-001', 'Normalize Legacy Sales Stages to Harmonized Model',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SALES_STAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Map legacy sales stage values from each OpCo to the harmonized group stage model: Qualify, Develop, Propose, Negotiate, Closed Won, Closed Lost.',
 'Stage="Prospecting", "RFQ", "Offer sent"', 'Stage mapped to Qualify / Develop / Propose / Negotiate per harmonized model',
 'Without a common stage model, group-level pipeline views and forecasts are unreliable and incomparable.',
 'TRANSFORMATION',
 '{"type": "lookup_mapping", "config": {"source_field": "legacy_stage", "target_field": "stage_normalized", "store_original": true, "original_field": "legacy_stage_original", "stage_map": {"PROSPECTING": "Qualify", "LEAD": "Qualify", "QUALIFY": "Qualify", "DEVELOP": "Develop", "RFQ": "Develop", "NEEDS_ANALYSIS": "Develop", "OFFER_SENT": "Propose", "PROPOSAL": "Propose", "PROPOSE": "Propose", "NEGOTIATION": "Negotiate", "NEGOTIATE": "Negotiate", "CLOSING": "Negotiate", "CLOSED_WON": "Closed Won", "WON": "Closed Won", "CLOSED_LOST": "Closed Lost", "LOST": "Closed Lost", "NO_DECISION": "Closed Lost"}, "on_no_match": "FLAG_FOR_REVIEW"}, "handbook_references": ["OPP-STAGE-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 20, 710, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "sales_stage", "harmonization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'OPP-STAGE-002', 'Align Stage Probabilities to Harmonized Stage Model',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SALES_STAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Set standard probability percentages for each normalized stage so that similar stages carry consistent probabilities across OpCos.',
 'Local "Offer Sent" with probability=70%', 'Global Stage="Propose"; Probability=50%',
 'Supports consistent forecast calculations and fair comparison of pipeline across all OpCos.',
 'TRANSFORMATION',
 '{"type": "lookup_mapping", "config": {"source_field": "stage_normalized", "target_field": "probability_pct", "store_original": true, "original_field": "legacy_probability_pct", "probability_map": {"Qualify": 10, "Develop": 25, "Propose": 50, "Negotiate": 75, "Closed Won": 100, "Closed Lost": 0}, "allow_manual_override": true, "override_flag_field": "probability_manually_overridden"}, "handbook_references": ["OPP-STAGE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 21, 711, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "probability", "stage_alignment", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'OPP-STAGE-003', 'Ensure Primary Salesperson and Sales Owner Are Present',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SALES_STAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Validate that each opportunity has a clearly identified primary salesperson and, where applicable, a sales team owner. Flag records where ownership is missing or ambiguous.',
 'Primary Salesperson field empty or "TBC"', 'Primary Salesperson="John Doe"; Sales Team includes listed contributors; missing records flagged',
 'Ownership clarity is key for accountability, follow-up, performance measurement, and incentive calculations.',
 'VALIDATION',
 '{"type": "field_presence_validation", "config": {"required_fields": ["primary_salesperson"], "recommended_fields": ["sales_team"], "flag_empty_values": ["", "TBC", "N/A", "UNKNOWN"], "flag_field": "salesperson_validation_status", "flag_value": "MISSING_OR_AMBIGUOUS", "store_reason": true, "never_auto_assign": true}, "handbook_references": ["OPP-STAGE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 22, 712, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "salesperson", "ownership", "validation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Amount, Currency & Dates (OPP-FIN-001 to OPP-FIN-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'OPP-FIN-001', 'Normalize Opportunity Amount to Numeric Value',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CURRENCY_AMOUNT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Strip currency symbols, commas, and text qualifiers from opportunity amount fields and store as a clean numeric value. Where a separate reporting currency amount is required by group strategy, store it in a dedicated field.',
 'Amount="USD 1,000,000" or "1 Cr"', 'Amount=1000000; Currency="USD"; Reporting_Amount populated if required',
 'Clean numeric amounts are essential for reliable forecasting, financial planning, and pipeline rollup.',
 'TRANSFORMATION',
 '{"type": "amount_normalization", "config": {"source_field": "amount_raw", "target_field": "amount_numeric", "strip_chars": [",", "$", "£", "€", "₹", "USD", "GBP", "EUR", "INR"], "unit_map": {"CR": 10000000, "LAC": 100000, "LAKH": 100000, "K": 1000, "M": 1000000, "MN": 1000000}, "reporting_currency_field": "reporting_amount", "store_original": true, "original_field": "amount_raw_original"}, "handbook_references": ["OPP-FIN-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 30, 720, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "amount", "numeric_normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'OPP-FIN-002', 'Standardize Currency Codes to ISO 4217',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CURRENCY_AMOUNT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Normalize free-text currency descriptions to ISO 4217 three-letter codes aligned with the ledger or Business Unit settings.',
 'Currency="US Dollars", "Rs", "Pounds"', 'Currency="USD", "INR", "GBP"',
 'Ensures comparability and correct conversion calculations in multi-currency environments.',
 'TRANSFORMATION',
 '{"type": "lookup_mapping", "config": {"source_field": "currency_raw", "target_field": "currency_iso", "store_original": true, "original_field": "currency_raw_original", "currency_map": {"US DOLLARS": "USD", "DOLLARS": "USD", "USD": "USD", "CANADIAN DOLLARS": "CAD", "CAD": "CAD", "POUNDS": "GBP", "POUND STERLING": "GBP", "GBP": "GBP", "EURO": "EUR", "EUROS": "EUR", "EUR": "EUR", "RUPEES": "INR", "RS": "INR", "INR": "INR", "AUSTRALIAN DOLLARS": "AUD", "AUD": "AUD"}, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "currency_validation_status"}, "handbook_references": ["OPP-FIN-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 31, 721, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "currency", "iso_4217", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'OPP-FIN-003', 'Normalize Key Dates to MM/DD/YYYY and Validate Logical Order',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Normalize key opportunity dates (Created Date, Expected Close Date, Actual Close Date) to MM/DD/YYYY format for Fusion-facing outputs. Validate that close dates are not earlier than the create date.',
 'Close="2025-01-15" or "15-01-2025"', '"01/15/2025"; validated against create date — flagged if close date precedes create date',
 'Date consistency is crucial for pipeline age analysis, forecast timing, and stage progression reporting.',
 'TRANSFORMATION',
 '{"type": "date_normalization", "config": {"target_format": "MM/DD/YYYY", "input_formats": ["YYYY-MM-DD", "DD-MM-YYYY", "DD/MM/YYYY", "MM-DD-YYYY", "YYYYMMDD", "DD MMM YYYY", "MMM DD YYYY"], "apply_to_fields": ["created_date", "expected_close_date", "actual_close_date"], "logical_checks": [{"rule": "expected_close_date >= created_date", "flag_field": "date_logic_flag", "flag_value": "CLOSE_BEFORE_CREATE", "is_blocking": false}], "store_original": true}, "handbook_references": ["OPP-FIN-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 722, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "date", "formatting", "logical_validation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Item, Project & Legacy Linkages (OPP-LINK-001 to OPP-LINK-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'OPP-LINK-001', 'Map Opportunity Lines to Normalized Item Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_LINKAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Where product or item information exists on opportunity lines, attempt to resolve free-text line descriptions to a normalized Item Master or Product Catalog entry. Unresolved lines are retained as free-text with a flag.',
 'Line="Custom fan size 42" (free text)', 'Linked to known item or configured product where feasible; free-text supplement retained',
 'Improves pipeline analysis by product, category, and margin. Enables accurate cost and pricing rollup.',
 'TRANSFORMATION',
 '{"type": "record_linkage", "config": {"source_field": "line_description_raw", "target_entity": "ITEM_MASTER", "match_strategy": "fuzzy_text", "match_threshold": 0.80, "store_link_id": true, "link_id_field": "item_master_id", "on_no_match": "RETAIN_FREE_TEXT", "flag_field": "item_link_status", "flag_value_matched": "LINKED", "flag_value_unmatched": "FREE_TEXT"}, "handbook_references": ["OPP-LINK-001"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 730, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "item_master", "product_linkage", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'OPP-LINK-002', 'Capture Project-Based Opportunity Classification and Program Reference',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_LINKAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'For project-based opportunities, capture the opportunity classification as "Project-based" and record the target project type and any known program or project reference in dedicated fields.',
 'Opportunity has no project classification; program reference in notes only', 'opportunity_type="Project-based"; project_type="Contract"; program_ref="ACME-2025 Upgrades"',
 'Smooth transition from opportunity to project creation and financial planning; reduces manual hand-off effort.',
 'TRANSFORMATION',
 '{"type": "field_extraction", "config": {"classification_field": "opportunity_type", "classification_value": "Project-based", "project_type_field": "target_project_type", "program_ref_field": "program_reference", "extraction_sources": ["notes", "description", "custom_fields"], "keywords": ["project", "contract", "program", "PPM"], "on_no_match": "LEAVE_BLANK"}, "handbook_references": ["OPP-LINK-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 731, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "project_link", "program_reference", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'OPP-LINK-003', 'Preserve Legacy Quote and Order References',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_LINKAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'If the opportunity is already linked to a quote or order in a legacy system, capture that reference in dedicated "Legacy Quote ID" and "Legacy Order ID" fields so it can be reconciled after Fusion go-live.',
 'Legacy Quote="Q-2025-0123" buried in notes or free-text fields', 'legacy_quote_id="Q-2025-0123" stored in dedicated field; available for post-go-live reconciliation',
 'Helps ensure the same deal is not booked twice in Fusion and supports reconciliation of outstanding quotes and orders.',
 'TRANSFORMATION',
 '{"type": "legacy_number_preservation", "config": {"legacy_quote_id_field": "legacy_quote_id", "legacy_order_id_field": "legacy_order_id", "extraction_sources": ["notes", "legacy_reference", "custom_fields"], "preserve_original": true, "store_opco_prefix": true, "format": "{opco_code}:{legacy_ref_number}"}, "handbook_references": ["OPP-LINK-003"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 42, 732, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "legacy_quote", "legacy_order", "reconciliation", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- E: Deduplication (OPP-DUPE-001 to OPP-DUPE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'OPP-DUPE-001', 'Flag Potential Duplicate Opportunities Within and Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Use a combination of normalized opportunity name, resolved customer, expected close date window (±30 days), and amount band to detect and flag potential duplicate opportunities within and across OpCos.',
 'Two opportunities "ACME Fan Retrofit" at similar values, for the same customer, closing in the same quarter', 'Both flagged as potential duplicates with match score; routed for review',
 'Reduces double-counting of pipeline and avoids duplicate work on the same commercial deal.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["opportunity_name_normalized", "customer_master_id", "expected_close_date_window", "amount_band"], "scoring": {"name_weight": 0.35, "customer_weight": 0.30, "date_weight": 0.20, "amount_weight": 0.15}, "date_window_days": 30, "amount_band_pct": 0.20, "threshold": 0.80, "flag_for_review": true, "flag_field": "duplicate_flag", "store_match_score": true, "match_score_field": "duplicate_match_score"}, "handbook_references": ["OPP-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 740, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "deduplication", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'OPP-DUPE-002', 'Flag Cross-OpCo Related Opportunities Bidding on Same Deal',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Identify opportunities where multiple OpCos are pursuing separate scopes for the same group-level deal or customer project. Flag these as related opportunities rather than true duplicates.',
 'ATS and Dorse both pursuing different scopes for ACME plant — recorded as separate unrelated opportunities', 'Both flagged as related under a group-level opportunity; each OpCo retains its own record with a group_opportunity_ref',
 'Improves group-level visibility and coordination of commercial pursuits while allowing OpCos to manage their own components.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"detection_mode": "CROSS_OPCO_RELATED", "match_fields": ["customer_master_id", "expected_close_date_window"], "scoring": {"customer_weight": 0.60, "date_weight": 0.40}, "date_window_days": 90, "threshold": 0.70, "flag_field": "cross_opco_related_flag", "group_ref_field": "group_opportunity_ref", "store_related_opcos": true, "related_opcos_field": "related_opco_codes"}, "handbook_references": ["OPP-DUPE-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 201, 741, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "cross_opco", "related_opportunities", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'OPP-DUPE-003', 'Route Duplicate / Overlap Decisions to Sales Leadership for Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_OPPORTUNITY'),
 'Suspected duplicate or overlapping opportunities flagged by OPP-DUPE-001 or OPP-DUPE-002 are routed to sales leadership or PMO for human review. The system never auto-merges opportunities — the final decision (merge, link, or keep separate) always requires explicit approval.',
 'System flags two opportunities as likely identical; no human review step in current process', 'Flagged pair routed to sales leadership for decision: merge / link as related / keep separate',
 'Ensures human oversight of commercial decisions. Merging opportunities has revenue, quota, and incentive implications that must remain under business control.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"action": "ROUTE_FOR_REVIEW", "never_auto_merge": true, "reviewer_role": "SALES_LEADERSHIP", "fallback_reviewer_role": "PMO", "include_match_score": true, "include_match_reason": true, "review_decision_field": "duplicate_review_decision", "valid_decisions": ["MERGE", "LINK_AS_RELATED", "KEEP_SEPARATE"], "decision_required_before_load": false}, "handbook_references": ["OPP-DUPE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 202, 742, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["OPPORTUNITY"]'::jsonb,
 '["opportunity", "deduplication", "governance", "review", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Opportunity Rules (OPP-*)' as module, COUNT(*) as rule_count FROM rules WHERE rule_code LIKE 'OPP-%';
