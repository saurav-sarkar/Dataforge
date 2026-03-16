-- ============================================================================
-- DataForge AI - Purchase Order Rules
-- Module 9: Purchase Orders (17 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Purchase Order rules.
-- Depends on: 05-seed (categories DC_ENTITY_NAME, DC_NUMBERING, DC_SITE_USAGE,
--             DC_DEDUPLICATION, DC_FORMATTING; scope DC_GLOBAL),
--             11-seed (DC_NUMBERING, DC_DEDUPLICATION, DC_SITE_USAGE)
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: ADDITIONAL RULE CATEGORIES (Purchase Order specific)
-- ============================================================================

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_PROCUREMENT', 'Procurement & Purchase Orders', 'DASM',
     'Rules for normalizing Purchase Order headers, lines, and distributions. Handbook refs: PO-G-xxx, PO-LINE-xxx, PO-DIST-xxx.',
     140, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_PO_LINES', 'PO Lines (Items, Quantities, Pricing)', 'DASM',
     'Rules for normalizing PO line items, quantities, UOM, unit prices, currencies, and line types. Handbook refs: PO-LINE-xxx.',
     150, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_DISTRIBUTIONS', 'Distributions & Account Coding', 'DASM',
     'Rules for validating and normalizing accounting distributions, COA segments, project/task references, and cost centres. Handbook refs: PO-DIST-xxx.',
     160, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: ADDITIONAL RULE SCOPES
-- ============================================================================

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_PURCHASE_ORDER', 'Purchase Order Data Cleaning', 'GLOBAL', NULL,
     'Applied to Purchase Order master data records. Implements PO-G-xxx, PO-LINE-xxx, PO-DIST-xxx, PO-ADDR-xxx, PO-DUPE-xxx handbook rules.', true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- PURCHASE ORDER RULES (Module 9 — 17 rules)
-- ============================================================================
-- Section A: PO Header Identity     (PO-G-001 to PO-G-004)      execution_order 900–903
-- Section B: PO Lines               (PO-LINE-001 to PO-LINE-004) execution_order 910–913
-- Section C: Distributions          (PO-DIST-001 to PO-DIST-003) execution_order 920–922
-- Section D: Locations & Addresses  (PO-ADDR-001 to PO-ADDR-003) execution_order 930–932
-- Section E: Duplicate / Conflict   (PO-DUPE-001 to PO-DUPE-003) execution_order 940–942
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: PO Header Identity (PO-G-001 to PO-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'PO-G-001', 'Clean PO Descriptions and Buyer Notes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROCUREMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Trim extra spaces and remove duplicated punctuation from PO descriptions and Buyer notes, while preserving key reference numbers such as RFQ or Contract IDs.',
 '  Blanket PO:  2025-ACME--North  ', 'Blanket PO: 2025-ACME North',
 'Keeps PO headers readable and ensures that reference numbers embedded in descriptions are easy to search, reconcile, and audit.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"trim": true, "remove_extra_spaces": true, "remove_duplicate_punctuation": true, "preserve_reference_patterns": ["RFQ-\\\\d+", "CONTRACT-\\\\w+", "\\\\d{4}-[A-Z]+-[A-Z]+"], "apply_to_fields": ["po_description", "buyer_notes"]}, "handbook_references": ["PO-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 900, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "description", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-G-002', 'Preserve Legacy PO Numbers with OpCo Indicator',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Store each legacy PO number in a dedicated Legacy PO Number field with an OpCo prefix, while the Fusion PO Number follows a central group numbering pattern. Prevents collisions when different OpCos used similar numbering schemes.',
 'ATS legacy PO "ATS-PO-4493M46", Dorse legacy PO "4493M46"', 'Legacy: AIRETECH:ATS-PO-4493M46 / DORSE:4493M46; Fusion PO follows central pattern',
 'Different OpCos may have re-used the same PO numbers. Separating legacy from Fusion identity prevents collisions and retains full traceability.',
 'TRANSFORMATION',
 '{"type": "legacy_number_preservation", "config": {"legacy_field": "legacy_po_number", "format": "{opco_code}:{legacy_po_number}", "preserve_original": true, "new_fusion_field": "po_number", "auto_generate_fusion_number": true}, "handbook_references": ["PO-G-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 901, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "po_number", "legacy_number", "opco", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-G-003', 'Link PO to Normalized Supplier and Supplier Site',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROCUREMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Replace free-text supplier names on PO headers with a reference to the normalized Supplier master record and a specific Supplier Site (from Supplier Master rules).',
 'Supplier="ACME INDUSTRIES INC" (free text)', 'Supplier references normalized ACME supplier record; Site="ACME USA"',
 'Accurate supplier linkage ensures correct spend reporting, payment routing, contract compliance, and integration with Accounts Payable.',
 'TRANSFORMATION',
 '{"type": "reference_validation", "config": {"source_field": "supplier_name_raw", "target_entity": "supplier_master", "match_fields": ["supplier_search_name"], "site_required": true, "site_field": "supplier_site_code", "on_no_match": "FLAG_FOR_REVIEW", "fuzzy_threshold": 0.85, "store_matched_id": "supplier_id", "store_matched_site_id": "supplier_site_id"}, "handbook_references": ["PO-G-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 902, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "supplier", "supplier_site", "reference_lookup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-G-004', 'Capture OpCo and Business Unit as Explicit PO Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROCUREMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Extract OpCo and Business Unit ownership from embedded PO Number patterns or description fields and store them as dedicated, explicitly populated fields.',
 'PO Number="ATS-US-PO-4493M46" (encodes OpCo in number)', 'PO Number="PO00056789"; OpCo="ATS"; BU="ATS US Procurement"',
 'Separating business identity from the PO identifier simplifies reporting, approval routing, and maintenance across the multi-OpCo landscape.',
 'TRANSFORMATION',
 '{"type": "field_extraction", "config": {"source_field": "po_number_raw", "patterns": {"opco_code": "^([A-Z]{2,6})-[A-Z]{2}-PO-.*", "bu_lookup": true}, "populate_fields": ["opco_code", "business_unit_name"], "bu_reference_table": "business_units", "fallback_to_manual": true}, "handbook_references": ["PO-G-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 903, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "opco", "business_unit", "field_extraction", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: PO Lines — Items, Quantities, Pricing (PO-LINE-001 to PO-LINE-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'PO-LINE-001', 'Map PO Line Items to Item Master or Purchasing Category',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PO_LINES'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Map legacy item codes and free-text item descriptions on PO lines to normalized Item Master records or standard Purchasing Categories where a direct item match is not available.',
 'Item="Custom Fan 42" (free text)', 'Item Code="FAN42-STD" mapped to item master; or Category="Fans" if non-catalog',
 'Aligning PO lines to the Item Master or standard categories enables spend analysis, demand forecasting, and seamless inventory integration in Fusion.',
 'TRANSFORMATION',
 '{"type": "reference_validation", "config": {"source_field": "item_description_raw", "lookup_sequence": ["item_master", "purchasing_category"], "item_match_fields": ["item_code", "item_description"], "category_match_fields": ["category_name"], "fuzzy_threshold": 0.80, "on_item_match": "populate_item_code", "on_category_match": "populate_category_code", "on_no_match": "FLAG_FOR_REVIEW", "non_catalog_flag_field": "is_non_catalog"}, "handbook_references": ["PO-LINE-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 20, 910, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "po_line", "item_master", "category", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-LINE-002', 'Normalize PO Line Quantities and UOM',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PO_LINES'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Parse and normalize quantities to clean numeric values and standardize Unit of Measure codes against the central UOM list (EA, KG, M, LOT, HR, etc.).',
 'Qty="5 Nos"', 'Quantity=5; UOM="EA"',
 'Inconsistent quantity formats and non-standard UOM codes cause mismatches between ordered, received, and invoiced quantities, breaking three-way match.',
 'TRANSFORMATION',
 '{"type": "quantity_uom_normalization", "config": {"quantity_field": "quantity_raw", "uom_field": "uom_raw", "strip_alpha_from_quantity": true, "uom_map": {"NOS": "EA", "NO": "EA", "EACH": "EA", "PCS": "EA", "PIECE": "EA", "PIECES": "EA", "KGS": "KG", "KILOGRAM": "KG", "KILOGRAMS": "KG", "MTR": "M", "METRE": "M", "METERS": "M", "HOUR": "HR", "HOURS": "HR", "LOT": "LOT", "LUMP SUM": "LOT"}, "valid_uom_list": ["EA", "KG", "M", "LOT", "HR", "LT", "MT", "BOX", "SET"], "on_invalid_uom": "FLAG_FOR_REVIEW"}, "handbook_references": ["PO-LINE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 21, 911, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "po_line", "quantity", "uom", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-LINE-003', 'Normalize Unit Prices, Currency Codes, and Line Amounts',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PO_LINES'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Normalize unit prices to numeric values, validate currency codes against ISO 4217, make any line-level discounts explicit, and verify that line amount equals quantity × unit price × (1 - discount).',
 'Price="USD 1,200" with implicit 5% discount', 'Unit Price=1200.00; Currency="USD"; Discount=0.05; Line Amount=5700.00',
 'Accurate and explicit pricing is required for correct financial commitment reporting, three-way match with receipts and invoices, and payment processing.',
 'TRANSFORMATION',
 '{"type": "price_currency_normalization", "config": {"price_field": "unit_price_raw", "currency_field": "currency_raw", "discount_field": "discount_raw", "line_amount_field": "line_amount", "strip_currency_prefix": true, "strip_commas": true, "validate_currency_iso4217": true, "default_currency": "USD", "make_discount_explicit": true, "discount_type": "percentage", "recalculate_line_amount": true, "tolerance_pct": 0.001, "on_mismatch": "FLAG_AND_USE_CALCULATED"}, "handbook_references": ["PO-LINE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 22, 912, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "po_line", "price", "currency", "line_amount", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-LINE-004', 'Classify PO Line Types to Fusion Standard Set',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PO_LINES'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Map legacy line type values (Material, Service, Consulting, Milestone, Expense) to the standard Fusion line type set (Goods, Services) using a central mapping table.',
 'Line Type="Material", "Service", "Consulting"', 'Standard line types: Goods / Services per central Fusion mapping',
 'Correct line type classification drives receiving behavior, invoicing rules, and accounting entries. Misclassified lines cause operational failures after go-live.',
 'TRANSFORMATION',
 '{"type": "code_mapping", "config": {"source_field": "line_type_raw", "target_field": "line_type_fusion", "mapping": {"MATERIAL": "Goods", "GOODS": "Goods", "PRODUCT": "Goods", "STOCK": "Goods", "SERVICE": "Services", "SERVICES": "Services", "CONSULTING": "Services", "LABOUR": "Services", "LABOR": "Services", "MILESTONE": "Services", "EXPENSE": "Services"}, "case_insensitive": true, "on_no_match": "FLAG_FOR_REVIEW", "store_original": true, "original_field": "line_type_legacy"}, "handbook_references": ["PO-LINE-004"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 23, 913, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "po_line", "line_type", "classification", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Distributions — Accounts, Projects, Cost Centers (PO-DIST-001 to PO-DIST-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'PO-DIST-001', 'Normalize Distribution COA to Target Fusion Chart of Accounts',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DISTRIBUTIONS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Map legacy accounting segment strings to the target Oracle Fusion Chart of Accounts structure, populating Company, Cost Center, Account, Product, and any additional segments explicitly.',
 'Legacy account="100-456-789" with unclear segments', 'Mapped COA="01-100-456-789-000" with explicit Company=01, Cost Center=100, Account=456',
 'Correct COA mapping ensures that purchase commitments are posted accurately in Fusion GL, enabling reliable financial reporting and budgeting.',
 'TRANSFORMATION',
 '{"type": "coa_segment_mapping", "config": {"source_field": "legacy_account_string", "delimiter": "-", "segment_map": {"position_1": "company", "position_2": "cost_center", "position_3": "account", "position_4": "product", "position_5": "intercompany"}, "fusion_coa_validation": true, "reference_table": "fusion_coa_segments", "on_invalid_segment": "FLAG_FOR_REVIEW", "populate_defaults_where_blank": true}, "handbook_references": ["PO-DIST-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 30, 920, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "distribution", "coa", "chart_of_accounts", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-DIST-002', 'Standardize Project and Task References on PO Distributions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DISTRIBUTIONS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'For project-related PO distributions, validate and standardize Project and Task references using the normalized Project Master (Module 6), linking to the correct Fusion PPM project and task IDs.',
 'Distribution linked to Project="ACME Upgrade" and Task="Installation" (free text)', 'Linked to normalized Project ID and Task ID from Project Master',
 'Accurate project and task linkage supports project cost tracking, budget control, and integration with Oracle Fusion Project Portfolio Management.',
 'TRANSFORMATION',
 '{"type": "reference_validation", "config": {"project_field": "project_name_raw", "task_field": "task_name_raw", "reference_entity": "project_master", "match_fields": ["project_name", "project_number"], "task_match_fields": ["task_name", "task_number"], "store_matched_project_id": "fusion_project_id", "store_matched_task_id": "fusion_task_id", "on_no_match": "FLAG_FOR_REVIEW", "is_optional": true}, "handbook_references": ["PO-DIST-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 31, 921, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "distribution", "project", "task", "ppm", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-DIST-003', 'Flag PO Distributions with Missing or Invalid Account Coding',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DISTRIBUTIONS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Identify and flag PO distributions where mandatory account coding elements are missing (blank Account segment, missing Cost Center) or reference invalid values not present in the COA reference table.',
 'PO distribution with a blank Account segment', 'Flagged: MISSING_ACCOUNT_SEGMENT — Distribution held for manual review before load',
 'Distributions with incomplete or invalid coding will fail during Fusion accounting import and cause misclassified expenses. Early detection prevents go-live failures.',
 'VALIDATION',
 '{"type": "mandatory_field_validation", "config": {"mandatory_fields": ["company", "cost_center", "account"], "optional_fields": ["product", "intercompany", "fusion_project_id"], "validate_values_against": "fusion_coa_segments", "flag_field": "distribution_validation_status", "flag_values": {"missing_mandatory": "MISSING_MANDATORY_SEGMENT", "invalid_value": "INVALID_SEGMENT_VALUE", "valid": "VALID"}, "block_load_if_invalid": true}, "handbook_references": ["PO-DIST-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 922, true, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "distribution", "validation", "blocking", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Locations, Addresses, and Ship-To (PO-ADDR-001 to PO-ADDR-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'PO-ADDR-001', 'Normalize Ship-To and Deliver-To Locations',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Replace free-text Ship-To and Deliver-To descriptions with references to valid Fusion locations from the Location master, applying address normalization rules from Module 1.',
 'Ship-to="Jobsite Office Lot 5" (free text)', 'Ship-to Location mapped to standard Fusion location "LOC-SITE-042" with normalized address',
 'Correct ship-to locations are essential for delivery routing, freight and tax calculation, and receiving transactions in Oracle Fusion Procurement.',
 'TRANSFORMATION',
 '{"type": "reference_validation", "config": {"ship_to_field": "ship_to_location_raw", "deliver_to_field": "deliver_to_location_raw", "reference_entity": "location_master", "match_fields": ["location_name", "address1", "city", "postal_code"], "fuzzy_threshold": 0.80, "on_match": "populate_location_id", "on_no_match": "FLAG_FOR_REVIEW", "apply_address_normalization": true, "address_normalization_module": "addr_rules_v1"}, "handbook_references": ["PO-ADDR-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 40, 930, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "ship_to", "deliver_to", "location", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-ADDR-002', 'Validate Bill-To BU and Ship-To Location Consistency with OpCo',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Check that the Bill-To Business Unit and Ship-To Location on each PO are consistent with the owning OpCo and legal entity structure. Flag cross-entity combinations that lack explicit configuration approval.',
 'PO for ATS US using a Ship-to location assigned to another legal entity', 'Flagged: CROSS_ENTITY_LOCATION — requires explicit configuration approval',
 'Cross-entity ship-to locations complicate tax determination, legal entity compliance, and intercompany accounting. They must be deliberately configured, not accidental.',
 'VALIDATION',
 '{"type": "cross_entity_validation", "config": {"opco_field": "opco_code", "bill_to_bu_field": "bill_to_bu", "ship_to_location_field": "ship_to_location_id", "legal_entity_reference": "legal_entity_location_assignments", "allow_cross_entity_if_configured": true, "cross_entity_config_table": "approved_cross_entity_locations", "flag_field": "address_consistency_status", "flag_value": "CROSS_ENTITY_NOT_APPROVED"}, "handbook_references": ["PO-ADDR-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 41, 931, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "bill_to", "ship_to", "legal_entity", "opco", "compliance", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-ADDR-003', 'Flag POs with Missing or Invalid Address Components',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Flag POs where key address components for the ship-to or deliver-to location are missing or invalid for the country (for example, missing ZIP for US addresses, invalid state code).',
 'US Ship-to address without ZIP or with an invalid state abbreviation', 'Flagged: INVALID_ADDRESS_COMPONENT — held for correction before load',
 'Only deliverable, tax-compliant addresses should be loaded into Oracle Fusion. Invalid components cause delivery failures, incorrect tax calculations, and import rejections.',
 'VALIDATION',
 '{"type": "address_component_validation", "config": {"apply_to_fields": ["ship_to_address", "deliver_to_address"], "country_rules": {"US": {"required": ["address1", "city", "state", "postal_code"], "state_pattern": "^[A-Z]{2}$", "postal_pattern": "^\\\\d{5}(-\\\\d{4})?$"}, "GB": {"required": ["address1", "city", "postal_code"], "postal_pattern": "^[A-Z]{1,2}\\\\d[\\\\d A-Z]? \\\\d[A-Z]{2}$"}, "AU": {"required": ["address1", "city", "state", "postal_code"], "postal_pattern": "^\\\\d{4}$"}, "IN": {"required": ["address1", "city", "state", "postal_code"], "postal_pattern": "^\\\\d{6}$"}}, "flag_field": "address_validation_status", "flag_value": "INVALID_ADDRESS_COMPONENT"}, "handbook_references": ["PO-ADDR-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 42, 932, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "address", "validation", "postal_code", "state_code", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- E: Duplicate and Conflicting Purchase Orders (PO-DUPE-001 to PO-DUPE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'PO-DUPE-001', 'Detect Potential Duplicate Purchase Orders',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Use a combination of normalized supplier identity, project or cost center, item set, and PO dates to flag potential duplicate POs raised for the same requirement within a configurable time window.',
 'Two POs for the same supplier, same project, same item list, raised within 7 days of each other', 'Flagged as 0.92 duplicate match score — sent for procurement review',
 'Duplicate POs create double commitments and overspending against budgets. Automated detection with human review prevents duplicates from being loaded into Fusion.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["supplier_id", "opco_code", "project_or_cost_center", "item_set_hash", "po_date"], "scoring": {"supplier_weight": 0.30, "opco_weight": 0.15, "project_cc_weight": 0.25, "item_set_weight": 0.20, "date_weight": 0.10}, "date_window_days": 14, "threshold": 0.85, "item_set_comparison": "jaccard_similarity", "flag_for_review": true, "flag_field": "duplicate_detection_status", "store_match_score": true, "match_score_field": "duplicate_match_score"}, "handbook_references": ["PO-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 940, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "deduplication", "duplicate_detection", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-DUPE-002', 'Identify and Mark PO Supersession and Cancellation Relationships',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Identify POs that supersede or cancel earlier POs using legacy reference fields or notes, and record explicit revision or cancellation relationships between them rather than leaving multiple active POs covering the same scope.',
 'PO B references "cancels PO A" in notes field; both are open in legacy system', 'PO B marked as SUPERSEDES PO A; PO A status set to CANCELLED_BY_REVISION',
 'Without explicit revision relationships, procurement and finance cannot determine which PO is current and valid. Multiple active POs for the same scope inflate commitment balances.',
 'TRANSFORMATION',
 '{"type": "relationship_extraction", "config": {"source_fields": ["po_description", "buyer_notes", "legacy_reference"], "relationship_patterns": {"supersedes": ["supersedes", "replaces", "revision of", "rev of", "cancels po", "cancelled by"], "cancelled_by": ["cancelled", "voided", "closed in lieu of"]}, "target_field": "po_relationship_type", "related_po_field": "related_po_number", "update_status_on_match": true, "old_po_status": "CANCELLED_BY_REVISION", "flag_for_review_if_ambiguous": true}, "handbook_references": ["PO-DUPE-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 201, 941, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "supersession", "cancellation", "revision", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PO-DUPE-003', 'Route Suspected Duplicate or Conflicting POs for Human Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PURCHASE_ORDER'),
 'Route all POs flagged as suspected duplicates or conflicts by PO-DUPE-001 and PO-DUPE-002 to the procurement or finance data steward queue for a human decision to merge, close, or retain as separate scope.',
 'System flags two similar POs with 0.92 match score', 'POs sent to procurement data steward queue; decision: close one or keep as separate scope',
 'Duplicate PO resolution involves commercial, contractual, and operational judgement. Automated detection identifies candidates, but human oversight ensures correct decisions and prevents unintended closures.',
 'VALIDATION',
 '{"type": "workflow_routing", "config": {"trigger_on_flags": ["duplicate_detection_status", "po_relationship_type"], "trigger_values": {"duplicate_detection_status": "SUSPECTED_DUPLICATE", "po_relationship_type": ["SUPERSEDES", "AMBIGUOUS"]}, "route_to": "procurement_data_steward_queue", "required_decision": {"options": ["MERGE", "CLOSE_OLDER", "KEEP_SEPARATE", "MARK_AS_REVISION"], "decision_field": "duplicate_resolution_decision"}, "never_auto_resolve": true, "include_match_score": true, "escalation_days": 5}, "handbook_references": ["PO-DUPE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 202, 942, false, 'ACTIVE', '1.0', 'Procurement Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PURCHASE_ORDER"]'::jsonb,
 '["purchase_order", "deduplication", "workflow", "human_review", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'PO Header Rules (PO-G-*)'        AS module, COUNT(*) AS rule_count FROM rules WHERE rule_code LIKE 'PO-G-%'
UNION ALL
SELECT 'PO Line Rules (PO-LINE-*)',        COUNT(*) FROM rules WHERE rule_code LIKE 'PO-LINE-%'
UNION ALL
SELECT 'PO Distribution Rules (PO-DIST-*)', COUNT(*) FROM rules WHERE rule_code LIKE 'PO-DIST-%'
UNION ALL
SELECT 'PO Address Rules (PO-ADDR-*)',     COUNT(*) FROM rules WHERE rule_code LIKE 'PO-ADDR-%'
UNION ALL
SELECT 'PO Duplicate Rules (PO-DUPE-*)',   COUNT(*) FROM rules WHERE rule_code LIKE 'PO-DUPE-%'
UNION ALL
SELECT 'All PO Rules (PO-*)',              COUNT(*) FROM rules WHERE rule_code LIKE 'PO-%';
