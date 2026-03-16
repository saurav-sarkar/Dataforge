-- ============================================================================
-- DataForge AI - Sales Orders Rules
-- Module 8: Sales Orders (17 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Sales Orders rules from Module 8 (MOD-08).
-- Source: OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx
-- Handbook ref prefix: SO
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================
-- Sections:
-- A: Order Header Identity      (SO-G-001 to SO-G-004)       execution_order 800-803
-- B: Order Lines                (SO-LINE-001 to SO-LINE-004)  execution_order 810-813
-- C: Dates, Statuses, Fulfilment(SO-STAT-001 to SO-STAT-003)  execution_order 820-822
-- D: Addresses & Party Sites    (SO-ADDR-001 to SO-ADDR-003)  execution_order 830-832
-- E: Duplicate / Conflicting SO (SO-DUPE-001 to SO-DUPE-003)  execution_order 840-842
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: NEW RULE CATEGORY
-- ============================================================================
-- Existing categories reused: DC_ENTITY_NAME, DC_NUMBERING, DC_FORMATTING,
--   DC_SITE_USAGE, DC_DEDUPLICATION
-- New category: DC_ORDER_LINES (item, quantity, UOM, pricing rules at line level)

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_ORDER_LINES', 'Order Lines (Items, Qty, Price)', 'DASM',
     'Rules for normalizing order line data: item code mapping, quantity normalization, UOM standardization, and unit price/discount validation. Handbook refs: SO-LINE-xxx.',
     140, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: NEW RULE SCOPE
-- ============================================================================
-- Existing scopes reused: DC_GLOBAL, SCOPE_SHIP_TO, SCOPE_BILL_TO
-- New scope: DC_SALES_ORDER

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_SALES_ORDER', 'Sales Order Data Cleaning', 'GLOBAL', NULL,
     'Applied to sales order header and line data. Implements SO-G-xxx, SO-LINE-xxx, SO-STAT-xxx, SO-ADDR-xxx, SO-DUPE-xxx handbook rules.', true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- STEP 3: SALES ORDERS RULES (17 rules)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Order Header Identity (SO-G-001 to SO-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'SO-G-001', 'Clean Order Descriptions and Customer PO References',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Clean up sales order descriptions and customer PO references by trimming leading/trailing spaces, collapsing internal whitespace, and removing duplicated punctuation, while preserving customer PO identifiers.',
 '  Customer PO:  1234-PO--Rev1  ', 'Customer PO: 1234-PO Rev 1',
 'Clean descriptions and PO references make it easier to reconcile orders and avoid confusion in downstream AR and fulfilment processes.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"trim": true, "collapse_whitespace": true, "remove_duplicate_punctuation": true, "preserve_po_identifiers": true, "apply_to_fields": ["order_description", "customer_po_reference", "order_header_description"]}, "handbook_references": ["SO-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 800, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "description", "po_reference", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-G-002', 'Assign Unique Fusion Order Number and Preserve Legacy Reference',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Ensure each sales order in Oracle Fusion has a unique internal Order Number following the group-level numbering pattern. Legacy order numbers from each OpCo are stored in a dedicated legacy reference field with an OpCo indicator for full traceability.',
 'ATS order "ATS-SO-1001", Dorse order "SO-1001"', 'Fusion Order Number follows central pattern; legacy stored as OPCO:LEGACY_NUM',
 'Prevents order number clashes when multiple OpCos use overlapping numbering ranges, and ensures every order can be traced back to its source system.',
 'TRANSFORMATION',
 '{"type": "fusion_numbering", "config": {"format": "alphanumeric", "prefix": "SO", "length": 8, "scope": "group_wide", "auto_generate": true, "store_legacy": true, "legacy_field": "legacy_order_number", "legacy_format": "{opco_code}:{legacy_order_number}"}, "handbook_references": ["SO-G-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 801, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "order_number", "legacy_reference", "numbering", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-G-003', 'Link Sales Order to Normalized Customer Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Link each sales order to a normalized customer from the Customer Master (Module 2) and, where relevant, to a specific customer site or project/opportunity reference. Free-text Sold-to values are resolved to validated customer records.',
 'Sold-to="ACME CORP" free text', 'Sold-to references normalized ACME customer with Bill-to and Ship-to sites tied to address master',
 'Ensures customer-level reporting, AR, and collections are consistent and that all order-to-cash downstream steps operate on clean, verified party references.',
 'TRANSFORMATION',
 '{"type": "cross_reference_resolution", "config": {"source_field": "sold_to_free_text", "target_entity": "CUSTOMER", "match_fields": ["customer_search_name", "customer_number"], "resolve_bill_to": true, "resolve_ship_to": true, "resolve_project_reference": true, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "customer_resolution_status"}, "handbook_references": ["SO-G-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 802, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "customer_link", "sold_to", "party_resolution", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-G-004', 'Capture OpCo and Business Unit in Normalized Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Capture OpCo and Business Unit ownership explicitly in normalized, dedicated fields rather than embedding them in free-text order numbers or descriptions. Any region/OpCo encoding in legacy order numbers is extracted and stored separately.',
 'Order Number="ATS-US-2025-0001" encodes region in the number', 'Order Number="SO00012345"; OpCo="ATS"; BU="ATS US OM"',
 'Separating identity from ownership makes downstream reporting, filtering, and maintenance much easier and eliminates reliance on string-parsing logic in Fusion.',
 'TRANSFORMATION',
 '{"type": "field_extraction", "config": {"extract_from": ["order_number", "order_description"], "opco_patterns": ["{OPCO}-", "^[A-Z]{2,6}-"], "bu_lookup_table": "business_units", "target_fields": {"opco_code": "opco", "business_unit": "business_unit_name"}, "preserve_original_number": true}, "handbook_references": ["SO-G-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 803, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "opco", "business_unit", "identity", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Order Lines (SO-LINE-001 to SO-LINE-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'SO-LINE-001', 'Map Legacy Item Codes to Normalized Item Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ORDER_LINES'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Map legacy item codes and free-text item descriptions on order lines to normalized Item Master records where possible. The original free-text item description is always preserved in an audit/remark field for traceability.',
 'Item="Fan-42-Inch-Cust" free text', 'Item Code="FAN42-STD", Description="Standard 42\" fan"; original text stored in line_remark',
 'Aligns order lines with standard items so that costing, inventory management, and margin analysis work correctly in Oracle Fusion.',
 'TRANSFORMATION',
 '{"type": "item_code_mapping", "config": {"source_fields": ["legacy_item_code", "item_description"], "target_field": "item_number", "lookup_table": "item_master", "match_strategy": "exact_then_fuzzy", "fuzzy_threshold": 0.85, "preserve_original": true, "original_field": "line_remark", "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "item_resolution_status"}, "handbook_references": ["SO-LINE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 10, 810, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "order_line", "item_code", "item_master", "mapping", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-LINE-002', 'Normalize Order Line Quantities to Numeric Values',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ORDER_LINES'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Normalize quantities on order lines to clean numeric values, stripping embedded UOM text or free-text qualifiers. Validate that the resulting quantity is consistent with the assigned Unit of Measure.',
 'Qty="10 Nos"', 'Quantity=10; UOM="EA"',
 'Prevents quantity conversion issues and mismatches between ordered and shipped quantities in fulfilment and AR downstream processes.',
 'TRANSFORMATION',
 '{"type": "numeric_normalization", "config": {"source_field": "ordered_quantity_raw", "target_field": "ordered_quantity", "strip_uom_text": true, "uom_extraction_field": "uom_raw", "validate_positive": true, "allow_negative_for_rma": true, "decimal_precision": 4}, "handbook_references": ["SO-LINE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 11, 811, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "order_line", "quantity", "numeric", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-LINE-003', 'Standardize Unit of Measure Codes Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ORDER_LINES'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Standardize Unit of Measure codes across all OpCos, mapping local and legacy terms (Nos, Pieces, Each, pc, pcs) into the central UOM set used in Oracle Fusion (EA, KG, M, LOT, HR, etc.).',
 'UOM="Nos", "Pieces", "EA" (mixed across OpCos)', 'UOM="EA" for all single-unit lines across all OpCos',
 'Ensures inventory and fulfilment systems interpret order quantities consistently, preventing pick and ship errors caused by UOM mismatches.',
 'TRANSFORMATION',
 '{"type": "uom_standardization", "config": {"uom_mapping": {"NOS": "EA", "PIECES": "EA", "PCS": "EA", "EACH": "EA", "UNIT": "EA", "UNITS": "EA", "NO": "EA", "KGS": "KG", "KILOGRAMS": "KG", "MTR": "M", "METRE": "M", "METERS": "M", "HOURS": "HR", "HRS": "HR", "LOTS": "LOT"}, "case_insensitive": true, "preserve_original": true, "original_field": "uom_legacy", "on_no_match": "FLAG_FOR_REVIEW"}, "handbook_references": ["SO-LINE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 812, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "order_line", "uom", "standardization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-LINE-004', 'Normalize Unit Prices, Discounts, and Validate Line Amounts',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ORDER_LINES'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Normalize unit prices and discount fields, ensuring the total line amount equals quantity x unit price adjusted for discounts. Standardize currency codes to ISO 4217. Flag lines where the computed amount does not match the recorded line total.',
 'Price="USD 1,000", Discount="10%"', 'Unit Price=1000.00; Discount=0.10; Currency="USD"; Line Amount=9000.00 (Qty=10)',
 'Correct financial calculations at line level are essential for accurate billing, margin reporting, and revenue recognition in Oracle Fusion AR and Revenue Management.',
 'TRANSFORMATION',
 '{"type": "financial_normalization", "config": {"price_field": "unit_price_raw", "discount_field": "discount_raw", "currency_field": "currency_code_raw", "quantity_field": "ordered_quantity", "line_amount_field": "line_amount_raw", "strip_currency_prefix": true, "remove_thousands_separators": true, "decimal_precision": 2, "discount_format": "percentage_to_decimal", "currency_iso4217": true, "validate_line_amount": true, "line_amount_tolerance": 0.01, "flag_on_mismatch": true}, "handbook_references": ["SO-LINE-004"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 13, 813, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "order_line", "pricing", "discount", "currency", "financial", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Dates, Statuses, and Fulfilment (SO-STAT-001 to SO-STAT-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'SO-STAT-001', 'Normalize Sales Order Dates and Validate Logical Ordering',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Normalize all key sales order dates (Order Date, Requested Date, Promise Date, Shipment Date, Invoice Date) into MM/DD/YYYY format for Fusion-facing outputs. Validate basic logical ordering: Shipment Date must not precede Order Date; Promise Date must not precede Order Date.',
 'Order Date="2025-01-10", Ship Date="09-01-2025" (ambiguous)', 'Order Date="01/10/2025", Ship Date="01/09/2025"; flagged as inconsistent if ship precedes order',
 'Date consistency is critical for order-to-cash metrics, SLA reporting, and avoiding mismatched fulfilment and invoice timelines.',
 'TRANSFORMATION',
 '{"type": "date_normalization", "config": {"target_format": "MM/DD/YYYY", "input_formats": ["YYYY-MM-DD", "DD-MM-YYYY", "DD/MM/YYYY", "MM-DD-YYYY", "YYYYMMDD", "MM/DD/YY"], "apply_to_fields": ["order_date", "requested_date", "promise_date", "shipment_date", "invoice_date"], "logical_order_checks": [{"earlier": "order_date", "later": "shipment_date", "flag_field": "date_consistency_flag"}, {"earlier": "order_date", "later": "promise_date", "flag_field": "date_consistency_flag"}, {"earlier": "order_date", "later": "invoice_date", "flag_field": "date_consistency_flag"}]}, "handbook_references": ["SO-STAT-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 20, 820, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "dates", "formatting", "logical_validation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-STAT-002', 'Map Legacy Order Statuses to Fusion Status Model',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Map legacy and OpCo-specific order statuses to the standard Oracle Fusion Order Management status model (Entered, Booked, Awaiting Shipping, Shipped, Closed, Cancelled). Unrecognized statuses are flagged for review.',
 'Status="New", "Confirmed", "Dispatched" (legacy system values)', 'Status mapped to Entered / Booked / Shipped as per central Oracle Fusion status model',
 'Enables consistent status-based reporting and workflow orchestration across all OpCos in a unified Oracle Fusion Order Management environment.',
 'TRANSFORMATION',
 '{"type": "status_mapping", "config": {"source_field": "order_status_raw", "target_field": "order_status_fusion", "status_map": {"NEW": "ENTERED", "OPEN": "ENTERED", "CONFIRMED": "BOOKED", "APPROVED": "BOOKED", "PROCESSING": "BOOKED", "AWAITING_SHIP": "AWAITING_SHIPPING", "READY_TO_SHIP": "AWAITING_SHIPPING", "DISPATCHED": "SHIPPED", "SHIPPED": "SHIPPED", "DELIVERED": "SHIPPED", "COMPLETE": "CLOSED", "COMPLETED": "CLOSED", "FINISHED": "CLOSED", "CLOSED": "CLOSED", "CANCELLED": "CANCELLED", "VOIDED": "CANCELLED"}, "case_insensitive": true, "preserve_original": true, "original_field": "order_status_legacy", "on_no_match": "FLAG_FOR_REVIEW"}, "handbook_references": ["SO-STAT-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 21, 821, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "status", "mapping", "fusion_model", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-STAT-003', 'Flag Partially Shipped or Partially Invoiced Orders',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Identify order lines where the shipped quantity is less than the ordered quantity, or where an invoice has not been generated for shipped goods, and set appropriate flags for operations and finance follow-up.',
 'Line: Ordered Qty=10, Shipped Qty=6, Status not clearly marked', 'Flag: partial_shipment=TRUE, open_backlog_qty=4; Invoice missing on shipped portion flagged as invoice_pending=TRUE',
 'Helps operations and finance teams manage open backlog accurately and prevents revenue leakage from lines that have shipped but not been invoiced.',
 'VALIDATION',
 '{"type": "fulfilment_completeness_check", "config": {"ordered_qty_field": "ordered_quantity", "shipped_qty_field": "shipped_quantity", "invoice_number_field": "invoice_number", "partial_ship_flag_field": "partial_shipment_flag", "open_backlog_qty_field": "open_backlog_quantity", "invoice_pending_flag_field": "invoice_pending_flag", "rules": [{"condition": "shipped_quantity < ordered_quantity AND shipped_quantity > 0", "set_flag": "partial_shipment_flag", "set_value": true, "compute_backlog": true}, {"condition": "shipped_quantity > 0 AND invoice_number IS NULL", "set_flag": "invoice_pending_flag", "set_value": true}]}, "handbook_references": ["SO-STAT-003"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 22, 822, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "partial_shipment", "backlog", "invoice_pending", "fulfilment", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- D: Addresses & Party Sites (SO-ADDR-001 to SO-ADDR-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'SO-ADDR-001', 'Normalize Bill-To and Ship-To Addresses Using Address Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Normalize Bill-to and Ship-to addresses on sales orders using the Address normalization rules (Module 1) and link them to validated customer party sites where possible. Free-text address lines are resolved to structured, normalized site references.',
 'Ship-to address is a free-text line inconsistent with customer master', 'Ship-to references a normalized ACME site with USPS-style structured address from the address master',
 'Reduces misdeliveries, supports accurate tax determination, and ensures freight and logistics calculations are based on valid, structured addresses.',
 'TRANSFORMATION',
 '{"type": "address_site_resolution", "config": {"address_fields": {"bill_to": ["bill_to_address1", "bill_to_address2", "bill_to_city", "bill_to_state", "bill_to_zip", "bill_to_country"], "ship_to": ["ship_to_address1", "ship_to_address2", "ship_to_city", "ship_to_state", "ship_to_zip", "ship_to_country"]}, "normalize_using": "address_master", "link_to_party_site": true, "party_site_field": "ship_to_party_site_id", "apply_addr_module_rules": ["ADDR-G-001", "ADDR-G-002", "ADDR-G-003", "ADDR-G-004", "ADDR-G-006"], "on_no_match": "FLAG_FOR_REVIEW"}, "handbook_references": ["SO-ADDR-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 30, 830, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "bill_to", "ship_to", "address_normalization", "party_site", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-ADDR-002', 'Validate Bill-To and Ship-To Consistency With Sold-To Customer',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Ensure that the Bill-to and Ship-to customer and site references on a sales order are consistent with the Sold-to customer, except in controlled exceptions such as third-party billing, intercompany, or drop-ship scenarios.',
 'Sold-to="ACME Corp", Bill-to="Unrelated Corp" with no exception flag', 'Flagged for review: Bill-to party does not match Sold-to; or exception type="THIRD_PARTY_BILLING" is recorded',
 'Improves AR accuracy and reduces customer disputes on billing and shipping. Catches data entry errors where Bill-to or Ship-to were populated with wrong customers.',
 'VALIDATION',
 '{"type": "party_consistency_check", "config": {"sold_to_field": "sold_to_customer_id", "bill_to_field": "bill_to_customer_id", "ship_to_field": "ship_to_customer_id", "exception_type_field": "billing_exception_type", "allowed_exceptions": ["THIRD_PARTY_BILLING", "INTERCOMPANY", "DROP_SHIP", "CONSIGNMENT"], "flag_field": "party_consistency_flag", "flag_on_mismatch": true, "require_exception_type_if_mismatch": true}, "handbook_references": ["SO-ADDR-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 31, 831, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "bill_to", "ship_to", "sold_to", "party_consistency", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-ADDR-003', 'Flag Orders With Missing or Invalid Address Components',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_SITE_USAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Flag sales orders where key address components are missing or invalid on Bill-to or Ship-to addresses, such as a missing ZIP code for a US shipping address or an unrecognized state code. Flagged orders are routed for manual review and are not eligible for load until resolved.',
 'US Ship-to address with no ZIP or an unrecognized state code', 'Order flagged: address_validation_status="INVALID", reason="Missing ZIP code for US Ship-to address"',
 'Ensures only deliverable, tax-valid addresses are loaded into Oracle Fusion. Invalid addresses cause shipment failures, tax errors, and customer disputes.',
 'VALIDATION',
 '{"type": "address_completeness_validation", "config": {"validate_bill_to": true, "validate_ship_to": true, "required_for_ship_to": {"US": ["address1", "city", "state", "postal_code", "country"], "CA": ["address1", "city", "state", "postal_code", "country"], "GB": ["address1", "city", "postal_code", "country"], "default": ["address1", "city", "country"]}, "postal_code_patterns": {"US": "^\\d{5}(-\\d{4})?$", "CA": "^[A-Z]\\d[A-Z]\\s?\\d[A-Z]\\d$", "GB": "^[A-Z]{1,2}\\d[A-Z\\d]?\\s?\\d[A-Z]{2}$"}, "state_code_validation": true, "flag_field": "address_validation_status", "flag_value_invalid": "INVALID", "store_reason": true, "block_load_if_invalid": false}, "handbook_references": ["SO-ADDR-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 832, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "address", "validation", "missing_fields", "zip", "state", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- E: Duplicate or Conflicting Sales Orders (SO-DUPE-001 to SO-DUPE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'SO-DUPE-001', 'Flag Potential Duplicate Sales Orders',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Use a combination of normalized order number, customer reference, customer PO reference, item list fingerprint, and order dates to flag potential duplicate sales orders for the same demand. Duplicates within a configurable date window and matching key fields are candidates for review.',
 'Two orders for ACME with the same PO number and similar items created within a few days', 'Both orders flagged as duplicate_candidate=TRUE with match_score and match_reason recorded',
 'Avoids double booking and double shipping the same customer demand, which leads to inventory discrepancies, duplicate invoicing, and customer dissatisfaction.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["customer_id_normalized", "customer_po_reference_normalized", "item_list_fingerprint", "opco_code"], "date_window_days": 7, "date_field": "order_date", "scoring": {"customer_weight": 0.3, "po_reference_weight": 0.4, "item_fingerprint_weight": 0.2, "date_proximity_weight": 0.1}, "threshold": 0.80, "flag_field": "duplicate_candidate_flag", "score_field": "duplicate_match_score", "reason_field": "duplicate_match_reason", "flag_for_review": true}, "handbook_references": ["SO-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 840, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "duplicate_detection", "po_reference", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'SO-DUPE-002', 'Identify Conflicting or Superseding Orders and Link Relationships',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Identify orders that cancel or supersede an earlier order and record the relationship between them. A revision or cancellation reference is stored in both the original and the replacement order for full audit traceability.',
 'Order B created shortly after Order A for same customer/item, with no explicit relationship recorded', 'Order B marked as order_relationship_type="REVISION", related_order_id=Order A; Order A marked as superseded_by=Order B',
 'Helps operations and finance teams understand which order is currently valid and which has been replaced, preventing fulfilment on cancelled or superseded demand.',
 'VALIDATION',
 '{"type": "order_relationship_detection", "config": {"relationship_indicators": ["revision", "supersedes", "replaces", "cancels", "amendment"], "indicator_fields": ["order_description", "order_remarks", "order_type_legacy"], "match_on": ["customer_id", "customer_po_reference", "item_list_fingerprint"], "relationship_type_field": "order_relationship_type", "related_order_id_field": "related_order_id", "relationship_types": ["REVISION", "CANCELLATION", "SUPERSESSION"], "flag_for_review": true}, "handbook_references": ["SO-DUPE-002"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 201, 841, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "conflicting_orders", "supersession", "revision", "relationship", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'SO-DUPE-003', 'Route Suspected Duplicates to Order Management for Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SALES_ORDER'),
 'Route suspected duplicate or conflicting orders to the sales operations or order management review queue. The system provides automated detection and a match summary, but all decisions to merge, cancel, or keep orders separate must be made by a human reviewer.',
 'System highlights a potential duplicate; no decision yet made', 'Order flagged and placed in order_management_review_queue; reviewer decides: cancel one, merge, or proceed with both',
 'Keeps human control over commercial decisions while using automated detection to reduce risk. Customer commitments, legal obligations, and inventory impacts mean that duplicate resolution must not be fully automated.',
 'VALIDATION',
 '{"type": "review_queue_routing", "config": {"trigger_on_flag": "duplicate_candidate_flag", "trigger_value": true, "queue_name": "order_management_review", "assign_to": "sales_operations", "include_in_notification": ["order_id", "order_number", "customer_id", "duplicate_match_score", "duplicate_match_reason", "related_order_id"], "resolution_actions": ["CANCEL_ORIGINAL", "CANCEL_DUPLICATE", "MERGE_ORDERS", "KEEP_BOTH_SEPARATE"], "resolution_field": "duplicate_resolution_action", "never_auto_resolve": true}, "handbook_references": ["SO-DUPE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 202, 842, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SALES_ORDER"]'::jsonb,
 '["sales_order", "duplicate_review", "human_in_loop", "order_management", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Sales Order Rules (SO-*)' AS module, COUNT(*) AS rule_count FROM rules WHERE rule_code LIKE 'SO-%';
SELECT rule_code, rule_name, execution_order FROM rules WHERE rule_code LIKE 'SO-%' ORDER BY execution_order;
