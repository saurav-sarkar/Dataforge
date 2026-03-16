-- ============================================================================
-- DataForge AI - Fixed Assets Rules
-- Module 12: Assets (18 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Fixed Assets rules for Oracle Fusion Assets.
-- Depends on: 05-seed (categories DC_ENTITY_NAME, DC_FORMATTING, DC_DEDUPLICATION;
--              scopes DC_GLOBAL), 11-seed (categories DC_NUMBERING, DC_DEDUPLICATION;
--              additional scopes)
--
-- New categories introduced here: DC_ASSET_ATTRIBUTE, DC_ASSET_ACCT,
--   DC_ASSET_LINK, DC_ASSET_LOCATION
-- New scope introduced here: DC_ASSET
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: ASSET-SPECIFIC RULE CATEGORIES
-- ============================================================================
-- Existing usable categories (from 05-seed and 11-seed):
--   DC_ENTITY_NAME    (display_order 10)  — name cleaning
--   DC_NUMBERING      (display_order 80)  — ID / numbering schemes
--   DC_DEDUPLICATION  (display_order 90)  — duplicate detection
-- New categories below (display_order 140+):

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_ASSET_ATTRIBUTE', 'Asset Categorization & Attributes', 'DASM',
     'Rules for mapping asset categories, types, and key technical attributes (model, capacity, manufacturer) to Fusion Assets standards. Handbook refs: ASSET-ATTR-xxx.',
     140, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_ASSET_ACCT', 'Asset Cost, Depreciation & Accounting', 'DASM',
     'Rules for normalizing asset cost, useful life, depreciation methods, and validating cost/accum-depn/NBV balance. Handbook refs: ASSET-ACCT-xxx.',
     150, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_ASSET_LINK', 'Asset Source Linkages (AP / PO / Project)', 'DASM',
     'Rules for linking fixed assets back to originating AP invoices, Purchase Orders, CIP Projects, and inventory transfers. Handbook refs: ASSET-LINK-xxx.',
     160, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_ASSET_LOCATION', 'Asset Location, Custodian & Physical Control', 'DASM',
     'Rules for normalizing asset location using the Location master, standardizing custodian references, and flagging missing physical control data. Handbook refs: ASSET-LOC-xxx.',
     170, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: ASSET RULE SCOPE
-- ============================================================================
-- Existing scopes: DC_CUSTOMER, DC_SUPPLIER, DC_EMPLOYEE, DC_GLOBAL, DC_CONTACT
-- New: DC_ASSET

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_ASSET', 'Fixed Asset Data Cleaning', 'GLOBAL', NULL,
     'Applied to fixed asset master data records for Oracle Fusion Assets. Implements ASSET-xxx handbook rules.', true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- ASSET RULES (Module 12 — 18 rules)
-- ============================================================================
-- Section A: Asset Identity (ASSET-G-001 to ASSET-G-003)          exec 1200–1202
-- Section B: Categorization & Attributes (ASSET-ATTR-001 to 003)  exec 1210–1212
-- Section C: Cost, Depreciation & Accounting (ASSET-ACCT-001–003) exec 1220–1222
-- Section D: Source Linkages (ASSET-LINK-001 to ASSET-LINK-003)   exec 1230–1232
-- Section E: Location & Physical Control (ASSET-LOC-001 to 003)   exec 1240–1242
-- Section F: Duplicates & Obsolete Assets (ASSET-DUPE-001 to 003) exec 1250–1252
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Asset Identity (ASSET-G-001 to ASSET-G-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'ASSET-G-001', 'Clean Asset Description (Spaces, Punctuation, Case)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Trim leading/trailing spaces, collapse repeated spaces, fix duplicate punctuation, and apply title case to asset descriptions. Preserve meaningful local labels such as plant names and line numbers.',
 '  COMPRESSOR -  PLANT-3  #1  ', 'Compressor - Plant 3 #1',
 'Consistent, readable descriptions improve search, grouping, and reporting across OpCos. Free-text noise creates false duplicates.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"trim": true, "remove_extra_spaces": true, "remove_duplicate_punctuation": true, "apply_title_case": true, "preserve_plant_labels": true, "preserve_line_numbers": true}, "handbook_references": ["ASSET-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 1200, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "description", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-G-002', 'Assign Fusion Asset Number and Preserve Legacy Asset Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Assign each asset a unique central Fusion Asset Number following the group numbering pattern. Preserve all OpCo legacy asset numbers in dedicated reference fields tagged with the OpCo indicator.',
 'ATS legacy "ATS-FA-000123"; Dorse legacy "FA123"', 'Fusion Asset Number: FA-000000123; Legacy refs: AIRETECH:ATS-FA-000123 | DORSE:FA123',
 'Avoids ID collisions between OpCos and provides a stable, auditable reference from Fusion back to each legacy register.',
 'TRANSFORMATION',
 '{"type": "legacy_number_preservation", "config": {"fusion_number_format": "FA-{sequence:09d}", "legacy_field": "legacy_asset_number", "legacy_format": "{opco_code}:{legacy_number}", "preserve_original": true, "allow_multiple_legacy": true}, "handbook_references": ["ASSET-G-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1201, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "asset_number", "legacy_number", "traceability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-G-003', 'Standardize Tag Number and Serial Number',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Remove free-text clutter from Tag Number and Serial Number fields. Keep only the physical hardware tag or manufacturer serial number; move parenthetical notes or legacy qualifiers to the asset comments field.',
 'Tag="PLANT3_COMPRESSOR1 (old tag)"', 'Tag="P3-COMP-01"; Comments="old tag"',
 'Tag and serial numbers must be machine-readable and unique to support physical verification, insurance, and maintenance workflows.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"fields": ["tag_number", "serial_number"], "strip_parenthetical_to": "asset_comments", "remove_extra_spaces": true, "remove_special_chars_except": ["-", "/"], "trim": true}, "handbook_references": ["ASSET-G-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 1202, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "tag_number", "serial_number", "cleanup", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Categorization and Attributes (ASSET-ATTR-001 to ASSET-ATTR-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'ASSET-ATTR-001', 'Map Legacy Asset Categories to Fusion Category Hierarchy',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_ATTRIBUTE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Map all local or legacy asset category names into the standard Fusion Assets Category hierarchy (e.g., Vehicles, Plant & Machinery, IT Equipment, Buildings, Leasehold Improvements). Flag unmapped categories for data steward review.',
 'Category="Plant 3 Machinery" or "Compressors"', 'Category="Plant & Machinery > Compressors"',
 'Consistent Fusion categories drive correct depreciation rules, statutory disclosures, and reporting by asset class.',
 'TRANSFORMATION',
 '{"type": "value_mapping", "config": {"mapping": {"PLANT MACHINERY": "Plant & Machinery", "PLANT 3 MACHINERY": "Plant & Machinery", "COMPRESSORS": "Plant & Machinery > Compressors", "VEHICLES": "Vehicles", "IT EQUIPMENT": "IT Equipment", "COMPUTER EQUIPMENT": "IT Equipment", "BUILDINGS": "Buildings", "LEASEHOLD": "Leasehold Improvements", "FURNITURE": "Furniture & Fixtures", "LAND": "Land", "TOOLS": "Tools & Equipment"}, "target_field": "asset_category", "flag_unmapped": true, "case_insensitive_match": true}, "handbook_references": ["ASSET-ATTR-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 20, 1210, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "category", "mapping", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-ATTR-002', 'Normalize Asset Type to Standard Fusion Values',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_ATTRIBUTE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Map legacy asset type values (Owned, Leased, Finance Lease, CIP, Land) into the standard set aligned with Oracle Fusion Assets configuration. Flag unrecognized types for review.',
 'Type="Lease" or "Finance Lease" or "CIP Asset"', 'Type="LEASED" or "CIP"',
 'Correct asset type ensures the right accounting treatment and depreciation behavior. Fusion treats OWNED, LEASED, CIP, and LAND fundamentally differently.',
 'TRANSFORMATION',
 '{"type": "value_mapping", "config": {"mapping": {"OWNED": "OWNED", "OWN": "OWNED", "LEASED": "LEASED", "LEASE": "LEASED", "OPERATING LEASE": "LEASED", "FINANCE LEASE": "LEASED", "CAPITALIZED LEASE": "LEASED", "CIP": "CIP", "CIP ASSET": "CIP", "CONSTRUCTION IN PROGRESS": "CIP", "LAND": "LAND"}, "target_field": "asset_type", "flag_unmapped": true, "case_insensitive_match": true}, "handbook_references": ["ASSET-ATTR-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 21, 1211, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "asset_type", "mapping", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-ATTR-003', 'Standardize Technical Attributes (Manufacturer, Model, Capacity)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_ATTRIBUTE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Normalize key technical attributes including manufacturer name, model, and capacity using consistent case and standard spelling. Collapse extra spaces and fix obvious capitalization errors. Do not alter meaningful local identifiers.',
 'Manufacturer="GE  power  systems"', 'Manufacturer="GE Power Systems"',
 'Standardized manufacturer and model data enables procurement analysis, warranty tracking, and grouping of similar assets across OpCos.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"fields": ["manufacturer", "model", "capacity"], "remove_extra_spaces": true, "apply_title_case": true, "trim": true, "preserve_model_codes": true}, "handbook_references": ["ASSET-ATTR-003"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 22, 1212, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "manufacturer", "model", "technical_attributes", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- C: Cost, Depreciation, and Accounting (ASSET-ACCT-001 to ASSET-ACCT-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'ASSET-ACCT-001', 'Normalize Asset Cost to Functional Currency',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_ACCT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Consolidate multiple legacy cost components (cost, freight, installation) into a single Original Cost field in the legal entity functional currency. Store optional breakdowns in reference fields. Flag records with mixed or missing currency indicators.',
 'Separate columns: cost=USD 9000, freight=USD 500, installation=USD 500 (mixed currencies)', 'Original Cost=10000 USD; Breakdown stored in reference fields',
 'A single, currency-correct Original Cost field is required for NBV calculations and ties correctly to AP/PO/Project sources in Fusion.',
 'TRANSFORMATION',
 '{"type": "cost_normalization", "config": {"consolidate_components": ["cost", "freight", "installation", "import_duty", "customs"], "target_field": "original_cost", "store_breakdown_in": "cost_breakdown_reference", "functional_currency_field": "functional_currency", "flag_mixed_currency": true, "flag_missing_currency": true}, "handbook_references": ["ASSET-ACCT-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 30, 1220, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "cost", "currency", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-ACCT-002', 'Standardize Useful Life and Depreciation Method by Category',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_ACCT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Map local or OpCo-specific useful lives and depreciation methods to the group-approved Fusion Asset Book rules for each asset category and legal entity. Flag deviations from group policy for Finance review.',
 'Useful Life=7 years in OpCo1, 10 years in OpCo2 for same asset type', 'Useful Life=10 years for "Plant & Machinery" per group policy for that legal entity',
 'Consistent useful lives and depreciation methods ensure comparable P&L impact across OpCos and meet statutory and management reporting requirements.',
 'TRANSFORMATION',
 '{"type": "value_mapping", "config": {"apply_by_category": true, "policy_table": "asset_depreciation_policy", "fields_to_standardize": ["useful_life_years", "depreciation_method", "prorate_convention"], "depreciation_method_map": {"STRAIGHT LINE": "STL", "SL": "STL", "DECLINING BALANCE": "DBL", "DB": "DBL", "SUM OF YEARS": "SYD", "UNITS OF PRODUCTION": "UOP"}, "flag_deviations": true, "deviation_threshold_pct": 20}, "handbook_references": ["ASSET-ACCT-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 31, 1221, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "useful_life", "depreciation_method", "policy", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-ACCT-003', 'Validate Cost / Accumulated Depreciation / NBV Balance',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_ACCT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Validate that Original Cost minus Accumulated Depreciation equals NBV within an acceptable tolerance. Flag assets where NBV is negative, where accumulated depreciation exceeds cost, or where the three figures are mathematically inconsistent.',
 'Cost=10000; Accum Depn=11000; NBV=-1000', 'Asset flagged as "Requires Adjustment" — accum depn exceeds cost',
 'Loading mathematically inconsistent assets causes GL reconciliation failures and distorts the fixed asset register in Fusion.',
 'VALIDATION',
 '{"type": "balance_validation", "config": {"formula": "original_cost - accumulated_depreciation = nbv", "tolerance_amount": 1.00, "tolerance_pct": 0.01, "checks": ["nbv_non_negative", "accum_depn_lte_cost", "formula_balance"], "on_fail": "FLAG_AND_STORE", "flag_field": "asset_balance_status", "flag_values": {"negative_nbv": "NEGATIVE_NBV", "over_depreciated": "OVER_DEPRECIATED", "imbalance": "BALANCE_MISMATCH"}, "never_auto_correct": true}, "handbook_references": ["ASSET-ACCT-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 1222, true, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "cost", "nbv", "accumulated_depreciation", "balance_check", "blocking", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Source Linkages (ASSET-LINK-001 to ASSET-LINK-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'ASSET-LINK-001', 'Link Assets to Originating AP Invoices and Purchase Orders',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_LINK'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Where available, link fixed assets to their originating AP invoice numbers and PO numbers using the normalized reference formats from the AP and PO modules. Store references in dedicated cross-reference fields.',
 'Asset built from PO "PO00056789" and AP invoice "APINV0001001" captured in free text', 'asset_po_reference="PO00056789"; asset_ap_reference="APINV0001001"',
 'Maintaining AP/PO linkages supports audit requirements, warranty tracking, and future asset replacements or upgrade decisions.',
 'TRANSFORMATION',
 '{"type": "cross_reference_extraction", "config": {"extract_from_fields": ["description", "notes", "legacy_source"], "patterns": {"po_number": "PO[0-9]{5,12}", "ap_invoice": "AP(INV)?[0-9]{5,12}"}, "store_in": {"po_number": "asset_po_reference", "ap_invoice": "asset_ap_reference"}, "preserve_original": true}, "handbook_references": ["ASSET-LINK-001"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 1230, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "ap_linkage", "po_linkage", "traceability", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'ASSET-LINK-002', 'Link CIP Assets to Source Projects and Record In-Service Transition',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_LINK'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'For assets originally built under Projects (Construction in Progress), link the asset record to the normalized Project ID and Task ID. Ensure the in-service date and status transition from CIP to In-Service are correctly recorded.',
 'CIP asset notes mention "ACME Upgrade" project in free text', 'asset_project_id="PROJ-00123"; asset_task_id="TASK-456"; in_service_date="2024-03-31"; prior_status="CIP"',
 'Preserving the trail from project spend to capitalized asset supports project close-out accounting, CWIP clearance, and financial audits.',
 'TRANSFORMATION',
 '{"type": "cross_reference_extraction", "config": {"extract_from_fields": ["description", "notes", "legacy_source"], "patterns": {"project_id": "PROJ-[0-9]{5,}", "project_free_text": true}, "store_in": {"project_id": "asset_project_id", "task_id": "asset_task_id"}, "validate_in_service_date": true, "require_cip_transition_date": true, "flag_missing_transition": true}, "handbook_references": ["ASSET-LINK-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 1231, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "cip", "project_link", "in_service", "traceability", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'ASSET-LINK-003', 'Record Inventory-to-Asset Transfer References',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_LINK'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'For assets that originated from inventory (e.g., spare parts or stock items capitalized as fixed assets), record the source inventory item reference and issue transaction number in dedicated cross-reference fields where available.',
 'Capitalized transformer sourced from inventory item "INV-5678", issue txn "IT-9012"', 'asset_inventory_item_ref="INV-5678"; asset_inventory_txn_ref="IT-9012"',
 'Linking back to inventory enables future analysis of how stock items became fixed assets, supports reconciliation between inventory and FA subledgers.',
 'TRANSFORMATION',
 '{"type": "cross_reference_extraction", "config": {"extract_from_fields": ["description", "notes", "legacy_source"], "patterns": {"inventory_item": "INV-[0-9]{3,12}", "issue_txn": "IT-[0-9]{3,12}"}, "store_in": {"inventory_item": "asset_inventory_item_ref", "issue_txn": "asset_inventory_txn_ref"}, "preserve_original": true, "optional": true}, "handbook_references": ["ASSET-LINK-003"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 42, 1232, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "inventory_transfer", "traceability", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- E: Location, Custodian, and Physical Control (ASSET-LOC-001 to ASSET-LOC-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'ASSET-LOC-001', 'Normalize Asset Location to Location Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_LOCATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Parse free-text location descriptions and map them to the standard Location master hierarchy (Site, Building, Floor, Room). For external or off-site locations, apply Address rules. Flag assets with unmapped locations.',
 'Location="Plant3-Bldg-B-Floor1-Room#3" (free text)', 'Site="Plant 3"; Building="Building B"; Floor="Floor 1"; Room="Room 3"',
 'A structured location reference is required for physical verification, insurance valuation, and risk assessments. Free text cannot be used in Fusion location fields.',
 'TRANSFORMATION',
 '{"type": "location_normalization", "config": {"parse_free_text": true, "location_hierarchy": ["site", "building", "floor", "room"], "separator_patterns": ["-", "/", ",", " - "], "lookup_table": "location_master", "match_threshold": 0.80, "flag_unmatched": true, "store_original": true, "original_field": "location_legacy"}, "handbook_references": ["ASSET-LOC-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 50, 1240, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "location", "location_master", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-LOC-002', 'Link Asset Custodian to Employee Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_LOCATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Standardize asset custodian and owner names by matching them to the normalized Employee or Position data from the Employee module. Replace free-text custodian names with Employee ID references where a confident match is found.',
 'Custodian="RAMESH K" or "Ramesh Kumar"', 'Custodian linked to Employee ID "E12345" — name resolved from HR',
 'Formal employee linkage clarifies accountability for each asset and ensures custodian data survives system cutovers and name changes.',
 'TRANSFORMATION',
 '{"type": "entity_reference_matching", "config": {"source_field": "custodian_name", "lookup_module": "EMPLOYEE", "match_fields": ["employee_full_name", "employee_preferred_name", "employee_number"], "match_threshold": 0.85, "on_match": "replace_with_employee_id", "employee_id_field": "custodian_employee_id", "store_original": true, "original_field": "custodian_legacy_name", "flag_unmatched": true}, "handbook_references": ["ASSET-LOC-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 51, 1241, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "custodian", "employee_link", "accountability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-LOC-003', 'Flag Assets with Missing Location, Cost Center, or Custodian',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ASSET_LOCATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Identify and flag any asset record where location, cost center, or custodian is missing or invalid. Mark such records as "Incomplete" in conversion outputs to prevent them from being loaded without manual review.',
 'Asset with blank location and no cost center assigned', 'Asset marked as "Incomplete — Missing: location, cost_center" in conversion output',
 'Assets without location, cost center, or custodian become orphan records in Fusion that cannot be found, owned, or audited after go-live.',
 'VALIDATION',
 '{"type": "completeness_validation", "config": {"required_fields": ["asset_location", "cost_center", "custodian_employee_id"], "on_missing": "FLAG_INCOMPLETE", "flag_field": "asset_completeness_status", "flag_value": "INCOMPLETE", "include_missing_field_list": true, "missing_list_field": "missing_fields_summary", "is_blocking": false}, "handbook_references": ["ASSET-LOC-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 52, 1242, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "location", "cost_center", "custodian", "completeness", "flagging", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- F: Duplicate, Obsolete, and Retired Assets (ASSET-DUPE-001 to ASSET-DUPE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'ASSET-DUPE-001', 'Flag Probable Duplicate Assets Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Use a combination of normalized asset description, serial number, location, and original cost to identify probable duplicate asset records loaded from different OpCo systems. Score and flag candidate pairs above threshold.',
 'Two records for "Compressor - Plant 3 #1" with same serial number and similar cost in different OpCo lists', 'Both records flagged as probable duplicates with match score 0.97; sent for review',
 'Duplicate assets overstate the fixed asset register, inflate insurance values, and cause confusion during physical verification and audits.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["asset_description_normalized", "serial_number_normalized", "asset_location", "original_cost"], "scoring": {"description_weight": 0.35, "serial_weight": 0.40, "location_weight": 0.15, "cost_weight": 0.10}, "threshold": 0.85, "flag_for_review": true, "score_field": "duplicate_match_score"}, "handbook_references": ["ASSET-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 1250, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "deduplication", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-DUPE-002', 'Identify Status Conflicts Between OpCo Systems',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Identify assets that are marked as scrapped, retired, or disposed in one OpCo system but still appear as active in another OpCo''s asset list. Escalate conflicting status records for Finance and asset coordinator decision before Fusion load.',
 'Asset retired in ATS but still showing as Active in C&J register', 'Flagged as "Status Conflict" — requires Finance decision before load',
 'Loading long-scrapped assets as active in Fusion distorts the fixed asset register, overstates depreciation charges, and inflates insurance premiums.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"check_type": "STATUS_CONFLICT", "conflict_condition": {"field": "asset_status", "conflict_values": [["RETIRED", "ACTIVE"], ["SCRAPPED", "ACTIVE"], ["DISPOSED", "ACTIVE"]]}, "match_on": ["asset_description_normalized", "serial_number_normalized"], "flag_field": "asset_status_conflict", "flag_value": "STATUS_CONFLICT", "assign_to": "asset_coordinator", "never_auto_resolve": true}, "handbook_references": ["ASSET-DUPE-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 201, 1251, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "status_conflict", "retired", "deduplication", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ASSET-DUPE-003', 'Route Anomalous Assets to Finance for Manual Decision',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ASSET'),
 'Route suspected duplicates, status conflicts, and extreme anomalies (zero cost, massively negative NBV, zero or negative useful life) to Finance and local asset coordinators for final decision. Do not auto-resolve.',
 'Asset flagged: zero cost, negative useful life, conflicting duplicate status', 'Routed to Finance review queue; tagged "Anomaly — Manual Decision Required"',
 'Some legacy data quality problems require human judgement. Automated rules identify and surface them; Finance and coordinators decide on resolution before any Fusion load.',
 'VALIDATION',
 '{"type": "anomaly_detection", "config": {"anomaly_checks": [{"check": "zero_cost", "condition": "original_cost = 0 OR original_cost IS NULL"}, {"check": "negative_useful_life", "condition": "useful_life_years <= 0"}, {"check": "massive_negative_nbv", "condition": "nbv < -1000"}, {"check": "duplicate_conflict", "condition": "duplicate_match_score >= 0.85"}, {"check": "status_conflict", "condition": "asset_status_conflict = STATUS_CONFLICT"}], "on_anomaly": "FLAG_AND_ROUTE", "flag_field": "asset_review_status", "flag_value": "ANOMALY_MANUAL_REVIEW", "route_to": ["finance_team", "asset_coordinator"], "never_auto_correct": true}, "handbook_references": ["ASSET-DUPE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 202, 1252, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ASSET"]'::jsonb,
 '["asset", "anomaly", "zero_cost", "review", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Asset Rules (ASSET-*)' as module, COUNT(*) as rule_count FROM rules WHERE rule_code LIKE 'ASSET-%';
