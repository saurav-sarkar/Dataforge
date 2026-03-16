-- ============================================================================
-- DataForge AI - Inventory Rules
-- Module 13: Inventory (21 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Inventory rules (INV-G-xxx, INV-QTY-xxx, INV-LOC-xxx,
-- INV-LOT-xxx, INV-COST-xxx, INV-RES-xxx, INV-DUPE-xxx).
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- New scope added here: DC_INVENTORY
-- New categories added here: DC_INVENTORY_IDENTITY, DC_INVENTORY_QUANTITY,
--   DC_INVENTORY_LOCATION, DC_INVENTORY_LOT, DC_INVENTORY_COSTING,
--   DC_INVENTORY_RESERVATION, DC_INVENTORY_DEDUPLICATION
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: ADDITIONAL RULE CATEGORIES (Inventory-specific)
-- ============================================================================

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_INVENTORY_IDENTITY', 'Inventory Identity & Org Mapping', 'DASM',
     'Rules for aligning inventory on-hand records to normalized Item Master items and Fusion Inventory Orgs. Handbook refs: INV-G-xxx.',
     140, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_INVENTORY_QUANTITY', 'Inventory Quantities & UOM', 'DASM',
     'Rules for normalizing on-hand quantities into primary UOM, deriving secondary quantities, and flagging anomalous balances. Handbook refs: INV-QTY-xxx.',
     150, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_INVENTORY_LOCATION', 'Subinventories, Locators & Warehouses', 'DASM',
     'Rules for standardizing subinventory names, locator structures, and flagging missing location data. Handbook refs: INV-LOC-xxx.',
     160, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_INVENTORY_LOT', 'Lots, Serials & Batches', 'DASM',
     'Rules for extracting lot/serial numbers from free text, normalizing serial numbers, and converting expiry/manufacture dates. Handbook refs: INV-LOT-xxx.',
     170, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_INVENTORY_COSTING', 'Inventory Costing & Valuation', 'DASM',
     'Rules for aligning inventory cost currency/UOM, reconciling valuation to legacy GL, and flagging zero-cost on-hand records. Handbook refs: INV-COST-xxx.',
     180, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_INVENTORY_RESERVATION', 'Reservations, Allocations & Open Transactions', 'DASM',
     'Rules for handling open reservations, in-transit transactions, and over-reserved stock at cutover. Handbook refs: INV-RES-xxx.',
     190, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_INVENTORY_DEDUPLICATION', 'Inventory Duplicate & Obsolete Stock', 'DASM',
     'Rules for flagging duplicate on-hand records, identifying obsolete/non-moving stock, and aligning inventory status with Item Master. Handbook refs: INV-DUPE-xxx.',
     200, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: ADDITIONAL RULE SCOPE (Inventory-specific)
-- ============================================================================

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_INVENTORY', 'Inventory Data Cleaning', 'GLOBAL', NULL,
     'Applied to inventory on-hand, lot/serial, costing, and reservation records during ERP migration. Implements INV-xxx handbook rules.', true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- INVENTORY RULES (Module 13 — 21 rules)
-- ============================================================================
-- Section A: Identity & Global      (INV-G-001     to INV-G-003)      execution_order 1300–1302
-- Section B: On-hand Quantities/UOM (INV-QTY-001   to INV-QTY-003)    execution_order 1310–1312
-- Section C: Subinventories/Locators(INV-LOC-001   to INV-LOC-003)    execution_order 1320–1322
-- Section D: Lots, Serials, Batches (INV-LOT-001   to INV-LOT-003)    execution_order 1330–1332
-- Section E: Costing & Valuation    (INV-COST-001  to INV-COST-003)   execution_order 1340–1342
-- Section F: Reservations/In-Transit(INV-RES-001   to INV-RES-003)    execution_order 1350–1352
-- Section G: Duplicate & Obsolete   (INV-DUPE-001  to INV-DUPE-003)   execution_order 1360–1362
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Inventory Identity & Global (INV-G-001 to INV-G-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'INV-G-001', 'Align On-hand Records to Normalized Item Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_IDENTITY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Ensure every inventory on-hand record references a normalized Item from the Item Master module, not a free-text or legacy-only item code. Map legacy item codes to the consolidated Item Master code and Item ID before load.',
 'Item Code="COMP-01" in one OpCo, "Compressor-1" in another',
 'Both mapped to common Item Code="COMPRESSOR_1" with a single Item ID',
 'Prevents fragmentation of stock across multiple codes for the same physical item, ensuring accurate on-hand totals in Fusion.',
 'TRANSFORMATION',
 '{"type": "item_master_alignment", "config": {"lookup_source": "item_master_normalized", "match_fields": ["legacy_item_code", "opco_code"], "target_fields": {"item_code": "normalized_item_code", "item_id": "fusion_item_id"}, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "item_alignment_status", "flag_value": "UNMATCHED", "preserve_legacy_code": true, "legacy_field": "legacy_item_code"}, "handbook_references": ["INV-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 1300, true, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "item_master", "alignment", "identity", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-G-002', 'Standardize Inventory Organization Identifiers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_IDENTITY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Standardize inventory organization identifiers so that each physical site or warehouse is mapped to a valid Fusion Inventory Org code and associated Business Unit and legal entity. Legacy warehouse names and codes are preserved as reference data.',
 'Org="Seattle Warehouse", "SEA_WHSE"',
 'Org="INV_ORG_SEATTLE" mapped to correct BU and legal entity',
 'Consistent Inventory Org mapping supports accurate costing, accounting, and replenishment planning across OpCos.',
 'TRANSFORMATION',
 '{"type": "org_standardization", "config": {"lookup_source": "fusion_inventory_org_reference", "match_fields": ["legacy_org_code", "legacy_org_name", "opco_code"], "target_fields": {"inv_org_code": "fusion_inv_org_code", "bu_id": "fusion_bu_id", "legal_entity_id": "fusion_legal_entity_id"}, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "org_alignment_status", "flag_value": "UNMATCHED", "preserve_legacy": true}, "handbook_references": ["INV-G-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 11, 1301, true, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "inv_org", "warehouse", "standardization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-G-003', 'Capture OpCo as Explicit Inventory Field',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_IDENTITY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Capture the OpCo identifier as an explicit field on each inventory record rather than encoding it inside item codes or subinventory names. Extract OpCo prefix from legacy field patterns where needed.',
 'Subinventory="ATS-FG-PLANT3"',
 'Subinventory="FG_PLANT3"; OpCo="ATS"',
 'Enables cross-OpCo stock consolidation and reporting without changing how local teams refer to their stock locations.',
 'TRANSFORMATION',
 '{"type": "opco_extraction", "config": {"extract_from_fields": ["subinventory_name", "item_code", "org_code"], "opco_patterns": ["^([A-Z]{2,4})-(.+)$"], "opco_capture_group": 1, "remainder_capture_group": 2, "opco_field": "opco_code", "clean_source_field": true, "preserve_original": true}, "handbook_references": ["INV-G-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 1302, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "opco", "identity", "extraction", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: On-hand Quantities & UOM (INV-QTY-001 to INV-QTY-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'INV-QTY-001', 'Normalize On-hand Quantities to Primary UOM',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_QUANTITY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Normalize on-hand quantities into the primary Unit of Measure defined in the Item Master (e.g., EA, KG, M), converting from legacy UOMs using agreed conversion factors where the legacy UOM differs from the Fusion primary UOM.',
 '100 NOS, Item primary UOM=EA',
 '100 EA (NOS mapped to EA with 1:1 conversion factor)',
 'Prevents confusion over stock quantities and simplifies MRP, ordering, and costing downstream in Fusion.',
 'TRANSFORMATION',
 '{"type": "uom_normalization", "config": {"lookup_source": "item_master_uom_reference", "source_uom_field": "legacy_uom", "target_uom_field": "primary_uom", "quantity_field": "on_hand_quantity", "conversion_table_source": "uom_conversion_factors", "on_missing_conversion": "FLAG_FOR_REVIEW", "flag_field": "uom_conversion_status", "flag_value": "MISSING_CONVERSION", "preserve_original": true, "original_qty_field": "legacy_quantity", "original_uom_field": "legacy_uom"}, "handbook_references": ["INV-QTY-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 1310, true, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "uom", "quantity", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-QTY-002', 'Derive Primary and Secondary Quantity for Dual-UOM Items',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_QUANTITY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Where legacy systems store pack or weight-based quantities, derive both the stock (primary) quantity and the secondary quantity using agreed conversion factors. Store both on the converted on-hand record.',
 'Qty=10 boxes of 50 units each',
 'Primary Qty=500 EA; Secondary Qty=10 BOX',
 'Allows both warehouse teams (who count boxes) and planning teams (who plan in units) to see quantities in meaningful, correct units.',
 'TRANSFORMATION',
 '{"type": "dual_uom_derivation", "config": {"detect_dual_uom_items": true, "dual_uom_flag_source": "item_master_normalized", "dual_uom_flag_field": "is_dual_uom", "primary_qty_field": "on_hand_primary_qty", "secondary_qty_field": "on_hand_secondary_qty", "primary_uom_field": "primary_uom", "secondary_uom_field": "secondary_uom", "conversion_factor_field": "dual_uom_conversion_factor", "on_missing_factor": "FLAG_FOR_REVIEW", "flag_field": "dual_uom_status", "flag_value": "MISSING_FACTOR"}, "handbook_references": ["INV-QTY-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1311, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "uom", "dual_uom", "quantity", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-QTY-003', 'Flag Negative and Extreme On-hand Quantities',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_QUANTITY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Flag negative on-hand quantities and extreme high balances (configurable thresholds) for business review before load. Records are not auto-corrected; they are marked as requiring investigation in the conversion output.',
 'Item shows -25 EA or 999,999 EA on hand',
 'Marked as "Requires investigation" in conversion exception report',
 'Avoids loading obviously incorrect balances that will cause operational errors, audit findings, and financial misstatements at go-live.',
 'VALIDATION',
 '{"type": "quantity_anomaly_check", "config": {"checks": [{"name": "negative_qty", "condition": "on_hand_primary_qty < 0", "flag_value": "NEGATIVE_QUANTITY", "severity": "ERROR"}, {"name": "extreme_high_qty", "condition": "on_hand_primary_qty > threshold_high", "flag_value": "EXTREME_HIGH_QUANTITY", "severity": "WARNING"}, {"name": "zero_qty_record", "condition": "on_hand_primary_qty = 0", "flag_value": "ZERO_QUANTITY", "severity": "INFO"}], "threshold_high": 999999, "flag_field": "qty_anomaly_status", "action": "FLAG_AND_STORE", "store_reason": true, "never_auto_correct": true}, "handbook_references": ["INV-QTY-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 1312, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "quantity", "validation", "anomaly", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Subinventories, Locators & Warehouses (INV-LOC-001 to INV-LOC-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'INV-LOC-001', 'Normalize Subinventory Names to Standard Convention',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_LOCATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Normalize subinventory names into a standard naming convention (e.g., MAIN, FG, RM, SPARES) per org, while keeping a reference to the legacy subinventory name in a separate field.',
 '"Main Warehouse", "PRIMARY", "MAIN_WHSE"',
 'Subinventory="MAIN"; legacy_subinventory_name="Main Warehouse"',
 'Ensures consistent subinventory reporting and simplifies user training in Fusion. Avoids the same physical location appearing under multiple names.',
 'TRANSFORMATION',
 '{"type": "subinventory_normalization", "config": {"lookup_source": "subinventory_mapping_reference", "match_fields": ["legacy_subinventory_name", "inv_org_code"], "target_field": "subinventory_code", "standard_codes": ["MAIN", "FG", "RM", "SPARES", "WIP", "STAGING", "CONSIGNMENT", "RETURNS", "SCRAPS"], "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "subinventory_status", "flag_value": "UNMAPPED", "preserve_legacy": true, "legacy_field": "legacy_subinventory_name"}, "handbook_references": ["INV-LOC-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 1320, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "subinventory", "location", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-LOC-002', 'Standardize Locator Structure (Site-Building-Aisle-Rack-Bin)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_LOCATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Standardize locator strings into the agreed Site → Building → Aisle → Rack → Bin structure, breaking down free-text or concatenated locator codes where feasible. Preserve the original locator string as legacy reference.',
 '"PL3-B2-A1-R1-BIN05"',
 'Site="PL3", Building="B2", Aisle="A1", Rack="R1", Bin="05"',
 'Improves physical stock management, counting procedures, and directed put-away in Fusion WMS.',
 'TRANSFORMATION',
 '{"type": "locator_structure_parser", "config": {"locator_field": "legacy_locator_string", "separator": "-", "components": ["site", "building", "aisle", "rack", "bin"], "component_positions": {"site": 0, "building": 1, "aisle": 2, "rack": 3, "bin": 4}, "normalize_bin": true, "pad_bin_to_length": 5, "on_partial_match": "FILL_AVAILABLE_COMPONENTS", "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "locator_parse_status", "flag_value": "UNPARSEABLE", "preserve_original": true, "original_field": "legacy_locator_string"}, "handbook_references": ["INV-LOC-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1321, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "locator", "bin", "warehouse", "parsing", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-LOC-003', 'Flag Missing or Invalid Subinventory and Locator',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_LOCATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Flag on-hand records with a missing or invalid subinventory or locator for manual review and correction before load. Do not auto-assign a default location without business approval.',
 'On-hand record with blank subinventory',
 'Marked as "Incomplete location" in exception report; held from load',
 'Prevents stock appearing in Fusion in an unknown location that users cannot transact against, which would cause pick failures and audit issues.',
 'VALIDATION',
 '{"type": "location_completeness_check", "config": {"checks": [{"name": "missing_subinventory", "condition": "subinventory_code IS NULL OR subinventory_code = ''''", "flag_value": "MISSING_SUBINVENTORY", "severity": "ERROR"}, {"name": "invalid_subinventory", "condition": "subinventory_status = ''UNMAPPED''", "flag_value": "INVALID_SUBINVENTORY", "severity": "ERROR"}, {"name": "missing_locator", "condition": "locator_string IS NULL AND locator_controlled = true", "flag_value": "MISSING_LOCATOR", "severity": "WARNING"}], "flag_field": "location_validation_status", "action": "FLAG_AND_STORE", "store_reason": true, "block_load_on_error": true}, "handbook_references": ["INV-LOC-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 1322, true, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "subinventory", "locator", "validation", "handbook_required", "blocking"]'::jsonb),

-- -------------------------------------------------------
-- D: Lots, Serials & Batches (INV-LOT-001 to INV-LOT-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'INV-LOT-001', 'Extract Lot/Batch Numbers from Free-text Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_LOT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Extract lot or batch numbers from free-text description or comment fields where the Lot field is blank, using configurable patterns. Populate the structured Lot field and clean the source text field of the extracted content.',
 'Description="RESIN LOT# ABC123"; Lot field blank',
 'Lot="ABC123"; Description="RESIN"',
 'Supports traceability for quality issues, product recalls, and expiry date management. Lot data in free text cannot be used by Fusion for tracking or compliance.',
 'TRANSFORMATION',
 '{"type": "lot_extraction", "config": {"source_fields": ["item_description", "comments", "notes"], "lot_target_field": "lot_number", "only_when_lot_blank": true, "extraction_patterns": ["LOT#?\\\\s*([A-Z0-9\\\\-]+)", "BATCH#?\\\\s*([A-Z0-9\\\\-]+)", "LOT NO\\\\.?\\\\s*([A-Z0-9\\\\-]+)", "BN[:\\\\s]+([A-Z0-9\\\\-]+)"], "clean_source_after_extract": true, "preserve_original_description": true, "original_field": "legacy_description"}, "handbook_references": ["INV-LOT-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 1330, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "lot", "batch", "extraction", "traceability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-LOT-002', 'Normalize Serial Numbers for Serial-Controlled Items',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_LOT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Normalize serial numbers for serial-controlled items by removing extra whitespace, extraneous label text (e.g., "SN:", "S/N:"), and ensuring uniqueness within the defined scope (org, OpCo, or group as defined by the item control level).',
 'Serial recorded as "SN:  0001-PL3"',
 'Serial="0001-PL3"; label prefix removed',
 'Enables reliable equipment tracking, service history, and warranty management. Duplicate or malformed serials will cause load failures in Fusion.',
 'TRANSFORMATION',
 '{"type": "serial_normalization", "config": {"serial_field": "serial_number", "strip_prefixes": ["SN:", "S/N:", "SN ", "SERIAL:", "SERIAL NO:", "SERIAL NO."], "strip_extra_whitespace": true, "uniqueness_scope": "INV_ORG", "on_duplicate": "FLAG_FOR_REVIEW", "flag_field": "serial_validation_status", "flag_value": "DUPLICATE_SERIAL", "preserve_original": true, "original_field": "legacy_serial_number"}, "handbook_references": ["INV-LOT-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 11, 1331, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "serial", "normalization", "traceability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-LOT-003', 'Convert Lot Expiry and Manufacture Dates to Standard Format',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_LOT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Where expiry dates or manufacturing dates exist in legacy systems, convert them from any recognized input format into the standard Oracle Fusion date format (MM/DD/YYYY) and link them to the lot record.',
 'Expiry="2025-12-31"',
 'Expiry Date="12/31/2025"',
 'Supports FEFO (First Expiry First Out) and FIFO picking strategies and regulatory compliance for lot-controlled products such as chemicals, food, and pharmaceuticals.',
 'TRANSFORMATION',
 '{"type": "date_standardization", "config": {"fields": [{"source": "expiry_date_raw", "target": "expiry_date", "type": "EXPIRY"}, {"source": "manufacture_date_raw", "target": "manufacture_date", "type": "MANUFACTURE"}], "input_formats": ["YYYY-MM-DD", "DD/MM/YYYY", "MM/DD/YYYY", "DD-MON-YYYY", "YYYYMMDD"], "output_format": "MM/DD/YYYY", "on_invalid_date": "FLAG_FOR_REVIEW", "flag_field": "lot_date_status", "flag_value": "INVALID_DATE", "preserve_original": true}, "handbook_references": ["INV-LOT-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 1332, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "lot", "expiry_date", "date_format", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- E: Costing & Valuation (INV-COST-001 to INV-COST-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'INV-COST-001', 'Align Inventory Cost to Functional Currency and Primary UOM',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_COSTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Ensure that inventory cost information (standard cost, average cost, last purchase price) is present in a consistent functional currency and in the item primary UOM, aligned with the costing method configured in Fusion for each Inventory Org.',
 'Cost in EUR for some sites, USD for others, with mixed UOM',
 'Costs converted to functional currency (USD) with UOM matching item primary UOM',
 'Supports accurate inventory valuation and margin reporting. Mixed currencies and UOMs in costing data will produce incorrect opening stock valuations in Fusion.',
 'TRANSFORMATION',
 '{"type": "cost_currency_uom_alignment", "config": {"cost_fields": ["standard_cost", "average_cost", "last_purchase_price"], "source_currency_field": "cost_currency", "target_currency_field": "functional_currency", "currency_lookup_source": "fusion_inv_org_reference", "exchange_rate_source": "cutover_exchange_rates", "exchange_rate_date_field": "cutover_date", "uom_normalization": true, "source_uom_field": "cost_uom", "target_uom_field": "primary_uom", "on_missing_rate": "FLAG_FOR_REVIEW", "flag_field": "cost_currency_status", "flag_value": "MISSING_EXCHANGE_RATE"}, "handbook_references": ["INV-COST-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 1340, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "costing", "currency", "uom", "valuation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-COST-002', 'Reconcile Inventory Valuation to Legacy GL Within Tolerance',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_COSTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Validate that total inventory valuation (on-hand quantity multiplied by cost) at item and org level reasonably agrees with the legacy GL or valuation report, within an agreed tolerance. Log all variances and flag those outside tolerance for approval before load.',
 'Legacy GL shows 1,000,000 USD; converted valuation is 1,020,000 USD',
 'Variance of 2% logged and approved if within tolerance; outside tolerance flagged for review',
 'Prevents major surprises in opening balances at go-live. A large unexplained variance between converted inventory value and legacy GL will require significant rework after cutover.',
 'VALIDATION',
 '{"type": "valuation_reconciliation", "config": {"compute_converted_value": {"qty_field": "on_hand_primary_qty", "cost_field": "standard_cost_functional"}, "legacy_value_source": "legacy_gl_valuation_report", "comparison_level": ["item_code", "inv_org_code"], "tolerance_type": "PERCENTAGE", "tolerance_threshold_pct": 2.0, "absolute_tolerance": 1000, "log_all_variances": true, "flag_outside_tolerance": true, "flag_field": "valuation_reconciliation_status", "flag_value": "OUTSIDE_TOLERANCE", "require_approval_field": "valuation_approved"}, "handbook_references": ["INV-COST-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1341, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "costing", "gl_reconciliation", "valuation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-COST-003', 'Flag Positive On-hand with Zero or Missing Cost',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_COSTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Flag on-hand records where a positive quantity exists but the cost is zero or missing. Log as an exception requiring a costing decision before the record is included in the load.',
 'On-hand 500 EA, cost=0',
 'Logged as exception "Zero cost with positive on-hand" requiring costing decision',
 'Ensures all stock has a value for financial and management reporting. Zero-cost items loaded to Fusion will create unvalued inventory that distorts gross margin and stock reports.',
 'VALIDATION',
 '{"type": "cost_completeness_check", "config": {"checks": [{"name": "zero_cost_positive_qty", "condition": "on_hand_primary_qty > 0 AND (standard_cost IS NULL OR standard_cost = 0)", "flag_value": "ZERO_COST_POSITIVE_QTY", "severity": "ERROR"}, {"name": "missing_cost_positive_qty", "condition": "on_hand_primary_qty > 0 AND standard_cost IS NULL", "flag_value": "MISSING_COST_POSITIVE_QTY", "severity": "ERROR"}], "flag_field": "cost_completeness_status", "action": "FLAG_AND_STORE", "store_reason": true, "never_auto_correct": true}, "handbook_references": ["INV-COST-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 1342, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "costing", "zero_cost", "validation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- F: Reservations, Allocations & Open Transactions (INV-RES-001 to INV-RES-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'INV-RES-001', 'Identify and Classify Open Reservations for Cutover Decision',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_RESERVATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Identify open reservations or allocations in legacy systems (e.g., stock reserved to Sales Orders or Projects) and classify them by OpCo-specific cutover decision: recreate in Fusion, release before cutover, or hold pending approval.',
 '50 EA reserved in legacy for SO-12345',
 'Reservation classified as RECREATE / RELEASE / HOLD based on OpCo cutover policy',
 'Prevents double-commitment of stock and manages customer expectations during cutover. Unmanaged reservations carried over silently can cause over-commitment in Fusion.',
 'VALIDATION',
 '{"type": "reservation_classification", "config": {"reservation_source_fields": ["reserved_qty", "source_type", "source_reference", "opco_code"], "cutover_policy_source": "opco_cutover_policy_reference", "classification_outcomes": ["RECREATE_IN_FUSION", "RELEASE_BEFORE_CUTOVER", "HOLD_PENDING_APPROVAL"], "default_outcome": "HOLD_PENDING_APPROVAL", "flag_field": "reservation_cutover_status", "log_to_exception_report": true, "require_business_sign_off": true, "sign_off_field": "reservation_approved_by"}, "handbook_references": ["INV-RES-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 10, 1350, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "reservation", "cutover", "allocation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-RES-002', 'Detect and Policy-Resolve In-transit and In-process Transactions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_RESERVATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Detect in-transit or in-process inventory transactions (e.g., inter-org shipments not yet received, WIP issues, goods in receiving dock) and resolve each according to a documented cutover policy: complete in legacy, open in Fusion, or escalate.',
 'Goods shipped from Plant A to Plant B but not received at cutover date',
 'Policy-driven decision documented: COMPLETE_IN_LEGACY or OPEN_IN_FUSION',
 'Avoids phantom stock gains or losses between systems at go-live caused by transactions that are open in one system but not yet recorded in the other.',
 'VALIDATION',
 '{"type": "in_transit_detection", "config": {"in_transit_indicators": [{"field": "transaction_status", "values": ["SHIPPED", "IN_TRANSIT", "PENDING_RECEIPT"]}, {"field": "wip_status", "values": ["RELEASED", "IN_PROCESS"]}], "cutover_policy_source": "opco_cutover_policy_reference", "resolution_outcomes": ["COMPLETE_IN_LEGACY", "OPEN_IN_FUSION", "ESCALATE"], "default_outcome": "ESCALATE", "flag_field": "in_transit_resolution_status", "log_to_exception_report": true, "require_documentation": true, "documentation_field": "resolution_notes"}, "handbook_references": ["INV-RES-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1351, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "in_transit", "cutover", "wip", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-RES-003', 'Flag Over-reserved Inventory Records',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_RESERVATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Flag any inventory records where the total open reservations exceed the on-hand quantity for the same item, org, subinventory, and lot combination. Mark as "Over-reserved" in the exception report.',
 'On-hand 100 EA; reservations total 150 EA',
 'Marked as "Over-reserved" — 50 EA excess reservation logged for business resolution',
 'Forces cleanup before go-live to avoid impossible allocations in Fusion. Over-reserved records will cause pick failures and customer service issues from day one.',
 'VALIDATION',
 '{"type": "over_reservation_check", "config": {"on_hand_qty_field": "on_hand_primary_qty", "reserved_qty_field": "total_reserved_qty", "comparison_group": ["item_code", "inv_org_code", "subinventory_code", "lot_number"], "condition": "total_reserved_qty > on_hand_primary_qty", "flag_field": "reservation_balance_status", "flag_value": "OVER_RESERVED", "compute_excess_field": "excess_reserved_qty", "action": "FLAG_AND_STORE", "store_reason": true, "never_auto_correct": true}, "handbook_references": ["INV-RES-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 1352, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "reservation", "over_reserved", "validation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- G: Duplicate, Obsolete & Inactive Inventory (INV-DUPE-001 to INV-DUPE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'INV-DUPE-001', 'Flag Probable Duplicate On-hand Records',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Use normalized item, location, and lot/serial information to flag probable duplicate on-hand records created by system splits, migration errors, or data entry patterns. Flag as merge candidates when the same normalized item and lot appear at the same bin in two or more separate records with similar quantities.',
 'Same item and lot at same bin in two records with quantities 200 EA and 205 EA',
 'Both records marked as "Merge candidates" in exception report',
 'Improves stock count clarity and avoids double-counting of physical inventory. Duplicate on-hand records inflate reported stock levels and distort planning.',
 'VALIDATION',
 '{"type": "duplicate_on_hand_detection", "config": {"grouping_fields": ["normalized_item_code", "inv_org_code", "subinventory_code", "locator_bin", "lot_number"], "duplicate_condition": "COUNT(*) > 1 WITHIN GROUP", "quantity_similarity_threshold_pct": 10.0, "flag_field": "duplicate_onhand_status", "flag_value": "MERGE_CANDIDATE", "scoring": {"exact_location_weight": 0.5, "same_lot_weight": 0.3, "similar_qty_weight": 0.2}, "threshold": 0.8, "action": "FLAG_FOR_REVIEW", "assign_to": "data_steward"}, "handbook_references": ["INV-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 10, 1360, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "deduplication", "duplicate", "merge_candidate", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-DUPE-002', 'Identify Obsolete and Non-moving Stock',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Identify obsolete or non-moving stock based on last transaction date and business-defined thresholds (e.g., no movement for 24 or 36 months). Flag for business decision: write-off, scrap, reclassification, or carry forward with justification.',
 'Item with last movement in 2018 and current on-hand 200 EA',
 'Flagged as "Obsolete" — business decision required: write-off, scrap, or reclass',
 'Helps management deal explicitly with slow-moving or dead stock rather than loading it silently into Fusion where it distorts inventory value and physical count results.',
 'VALIDATION',
 '{"type": "obsolete_stock_detection", "config": {"last_transaction_date_field": "last_transaction_date", "cutover_date_field": "cutover_date", "thresholds": [{"months_no_movement": 36, "flag_value": "OBSOLETE", "severity": "ERROR"}, {"months_no_movement": 24, "flag_value": "SLOW_MOVING", "severity": "WARNING"}], "apply_only_when_positive_qty": true, "flag_field": "stock_activity_status", "action": "FLAG_FOR_REVIEW", "decision_outcomes": ["WRITE_OFF", "SCRAP", "RECLASS", "CARRY_FORWARD_WITH_JUSTIFICATION"], "decision_field": "obsolete_stock_decision", "require_approval": true}, "handbook_references": ["INV-DUPE-002"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 11, 1361, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "obsolete", "slow_moving", "non_moving", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'INV-DUPE-003', 'Align Inventory Status with Item Master Active/Inactive Flag',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVENTORY_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_INVENTORY'),
 'Align inventory status (active/inactive) with the normalized Item Master so that on-hand records only exist for items permitted to be stocked. Flag any on-hand inventory for an item marked inactive in the Item Master for review: either clear the stock or reactivate the item with justification.',
 'On-hand inventory 50 EA for an item that Item Master defines as "inactive"',
 'Flagged for review — either clear stock or reactivate item with justification',
 'Avoids future transactions on items that should no longer be used. Inactive items with on-hand stock will cause errors in receiving, picking, and replenishment flows in Fusion.',
 'VALIDATION',
 '{"type": "item_status_alignment", "config": {"item_status_source": "item_master_normalized", "item_status_field": "item_lifecycle_status", "inactive_values": ["INACTIVE", "OBSOLETE", "DISCONTINUED", "PENDING_DEACTIVATION"], "on_hand_qty_field": "on_hand_primary_qty", "condition": "item_lifecycle_status IN inactive_values AND on_hand_primary_qty > 0", "flag_field": "item_status_alignment_status", "flag_value": "INACTIVE_ITEM_WITH_STOCK", "action": "FLAG_FOR_REVIEW", "resolution_outcomes": ["CLEAR_STOCK", "REACTIVATE_ITEM_WITH_JUSTIFICATION"], "resolution_field": "item_status_resolution", "require_approval": true, "never_auto_clear": true}, "handbook_references": ["INV-DUPE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 1362, false, 'ACTIVE', '1.0', 'Supply Chain', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["INVENTORY"]'::jsonb,
 '["inventory", "item_status", "inactive", "alignment", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION QUERIES
-- ============================================================================

-- Verify new categories
SELECT category_code, category_name, display_order, is_active
FROM rule_categories
WHERE category_code LIKE 'DC_INVENTORY%'
ORDER BY display_order;

-- Verify new scope
SELECT scope_code, scope_name, scope_type, is_active
FROM rule_scopes
WHERE scope_code = 'DC_INVENTORY';

-- Verify all 21 Inventory rules
SELECT
    rule_code,
    rule_name,
    rule_type,
    execution_order,
    is_blocking,
    status,
    tags
FROM rules
WHERE rule_code LIKE 'INV-%'
ORDER BY execution_order;

-- Count rules by category for Inventory module
SELECT
    rc.category_code,
    rc.category_name,
    COUNT(r.id) AS rule_count
FROM rule_categories rc
LEFT JOIN rules r ON r.category_id = rc.id
WHERE rc.category_code LIKE 'DC_INVENTORY%'
GROUP BY rc.category_code, rc.category_name, rc.display_order
ORDER BY rc.display_order;
