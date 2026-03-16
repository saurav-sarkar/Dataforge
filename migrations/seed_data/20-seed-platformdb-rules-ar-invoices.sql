-- ============================================================================
-- DataForge AI - AR Invoices Rules
-- Module 10: AR Invoices (16 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned AR Invoice rules.
-- Source: OracleFusionDataNormalizationHandbook-DataForgeAIv1.docx
-- Depends on: 05-seed (categories DC_ENTITY_NAME, DC_PHONE_EMAIL, DC_DEDUPLICATION, scopes DC_GLOBAL)
--             11-seed (categories DC_NUMBERING, DC_TAX_REGISTRATION, DC_DEDUPLICATION)
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================
--
-- Rule sections:
--   Section A: Invoice Header Identity     (AR-G-001 to AR-G-004)    execution_order 1000..1003
--   Section B: Invoice Lines               (AR-LINE-001 to AR-LINE-003) execution_order 1010..1012
--   Section C: Dates, Currency, Terms      (AR-DATE-001 to AR-DATE-003) execution_order 1020..1022
--   Section D: Customer & Reference Links  (AR-CUST-001 to AR-CUST-003) execution_order 1030..1032
--   Section E: Duplicates & Adjustments   (AR-DUPE-001 to AR-DUPE-003) execution_order 1040..1042
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: NEW RULE CATEGORIES (AR Invoice-specific)
-- ============================================================================
-- Existing from earlier seeds:
--   DC_ENTITY_NAME, DC_ADDRESS, DC_PHONE_EMAIL, DC_GEOCODING, DC_FORMATTING,
--   DC_TAX_REGISTRATION, DC_BANK_PAYMENT, DC_NUMBERING, DC_DEDUPLICATION,
--   DC_SITE_USAGE, DC_EMPLOYMENT, DC_ORGANIZATION, DC_CONTACT

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_INVOICE_HEADER', 'AR Invoice Header', 'DASM',
     'Rules for normalizing AR invoice header fields: invoice number, customer link, OpCo/BU assignment, and description clean-up. Handbook refs: AR-G-xxx.',
     140, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_INVOICE_LINE', 'AR Invoice Lines', 'DASM',
     'Rules for normalizing AR invoice line items: item/service mapping, quantity, UOM, unit price, and line amount validation. Handbook refs: AR-LINE-xxx.',
     150, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_DATE_CURRENCY', 'Dates, Currency & Payment Terms', 'DASM',
     'Rules for normalizing invoice dates (Invoice Date, GL Date, Due Date), ISO currency codes, and payment terms mapping. Handbook refs: AR-DATE-xxx.',
     160, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_REFERENCE_LINKAGE', 'Reference & Linkage', 'DASM',
     'Rules for linking invoices to normalized customer/site records, Sales Orders, Projects, Contracts, and external PO references. Handbook refs: AR-CUST-xxx.',
     170, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: NEW RULE SCOPE (AR Invoice)
-- ============================================================================
-- Existing from earlier seeds:
--   DC_CUSTOMER, DC_SUPPLIER, DC_GLOBAL, DC_EMPLOYEE, DC_CONTACT,
--   SCOPE_US, SCOPE_CA, SCOPE_GB, SCOPE_IN, SCOPE_AU,
--   SCOPE_BILL_TO, SCOPE_SHIP_TO, SCOPE_DROP_SHIP

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_AR_INVOICE', 'AR Invoice Data Cleaning', 'GLOBAL', NULL,
     'Applied to Accounts Receivable invoice data. Implements AR-G-xxx, AR-LINE-xxx, AR-DATE-xxx, AR-CUST-xxx, AR-DUPE-xxx handbook rules.', true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- STEP 3: AR INVOICE RULES (16 rules)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Invoice Header Identity (AR-G-001 to AR-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'AR-G-001', 'Clean Invoice Descriptions and Reference Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_HEADER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Clean up invoice descriptions and reference fields (such as customer PO and SO number) by trimming spaces and removing duplicated punctuation, while preserving key references.',
 '  Inv for SO:  SO-2025-001--Rev1  ', 'Invoice for SO: SO-2025-001 Rev 1',
 'Improves readability and makes searching and reconciliation against orders and POs easier.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"trim": true, "remove_extra_spaces": true, "remove_duplicate_punctuation": true, "preserve_key_references": true, "apply_to_fields": ["invoice_description", "customer_po_reference", "so_reference"]}, "handbook_references": ["AR-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 1000, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "description", "cleanup", "reference_fields", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-G-002', 'Ensure Unique Fusion Invoice Number with Legacy Reference',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_HEADER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Ensure each AR invoice in Fusion has a unique internal Invoice Number; legacy invoice numbers from each OpCo are stored separately with an OpCo indicator.',
 'ATS invoice "ATS-INV-1001", Dorse invoice "INV-1001"', 'Fusion Invoice Number follows a central pattern; legacy IDs stored with OpCo indicator',
 'Prevents invoice number collisions and preserves the trace back to legacy AR systems.',
 'TRANSFORMATION',
 '{"type": "invoice_numbering", "config": {"generate_fusion_number": true, "fusion_number_format": "INV{sequence:07d}", "legacy_field": "legacy_invoice_number", "opco_indicator_field": "legacy_opco_code", "format": "{opco_code}:{legacy_invoice_number}", "preserve_original": true}, "handbook_references": ["AR-G-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1001, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "invoice_number", "uniqueness", "legacy_reference", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-G-003', 'Link Invoice to Normalized Customer and Bill-to Site',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_HEADER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Link each invoice to a normalized Customer and Bill-to Site from Customer Master and Address rules, replacing free-text customer fields with resolved IDs.',
 'Customer="ACME CORPORATION" free text; address different from master', 'Customer ID and Bill-to Site ID referencing normalized customer master records',
 'Ensures statements, reminders, and collections go to the correct, agreed locations.',
 'TRANSFORMATION',
 '{"type": "reference_resolution", "config": {"resolve_customer_id": true, "resolve_bill_to_site_id": true, "source_fields": ["customer_name", "bill_to_address"], "depends_on_rules": ["CUST-G-001", "CUST-G-005", "ADDR-G-001"], "on_no_match": "FLAG_FOR_REVIEW"}, "handbook_references": ["AR-G-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 1002, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "customer_link", "bill_to_site", "master_data", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-G-004', 'Capture OpCo and Business Unit as Normalized Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_HEADER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Capture OpCo and Business Unit explicitly as normalized fields instead of relying on encoded invoice numbers.',
 'Invoice Number="ATS-US-INV-001234" embeds OpCo', 'Invoice Number="INV0001234"; OpCo="ATS"; BU="ATS US Receivables"',
 'Supports consolidated reporting and correct ledger mapping by OpCo and BU.',
 'TRANSFORMATION',
 '{"type": "field_extraction", "config": {"extract_opco_from_invoice_number": true, "opco_field": "opco_code", "bu_field": "business_unit_name", "opco_pattern_map": {"ATS-US": {"opco": "ATS", "bu": "ATS US Receivables"}, "DORSE": {"opco": "DORSE", "bu": "Dorse Receivables"}}, "store_clean_invoice_number": true}, "handbook_references": ["AR-G-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 1003, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "opco", "business_unit", "ledger_mapping", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Invoice Lines (AR-LINE-001 to AR-LINE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'AR-LINE-001', 'Map Invoice Line Items to Item Master or Revenue Categories',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_LINE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Map line items and services on invoices to normalized Item Master or Revenue Categories where possible, while preserving original free-text descriptions in a remark field.',
 'Line Description="Custom fan 42"', 'Item Code linked to Item Master or Revenue Category "Fans"; original text in remark field',
 'Enables product-level revenue analysis and matching against orders or projects.',
 'TRANSFORMATION',
 '{"type": "reference_resolution", "config": {"resolve_item_code": true, "resolve_revenue_category": true, "source_field": "line_description", "item_master_lookup": true, "revenue_category_lookup": true, "preserve_original_description": true, "original_description_field": "line_description_remark", "on_no_match": "STORE_AS_FREE_TEXT"}, "handbook_references": ["AR-LINE-001"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 20, 1010, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "invoice_line", "item_master", "revenue_category", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'AR-LINE-002', 'Normalize Invoice Line Quantities and UOM',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_LINE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Normalize quantities and Unit of Measure on invoice lines using the same standard UOM list as Orders and POs (EA, KG, M, etc.).',
 'Qty="2 Nos"', 'Quantity=2; UOM="EA"',
 'Ensures consistency between ordered, shipped, and invoiced quantities.',
 'TRANSFORMATION',
 '{"type": "uom_normalization", "config": {"parse_quantity_from_text": true, "uom_map": {"NOS": "EA", "NO": "EA", "EACH": "EA", "PC": "EA", "PCS": "EA", "KGS": "KG", "KILOGRAMS": "KG", "MTR": "M", "METRE": "M", "LBS": "LB", "POUNDS": "LB"}, "store_original_uom": true, "original_uom_field": "legacy_uom"}, "handbook_references": ["AR-LINE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 21, 1011, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "invoice_line", "quantity", "uom", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-LINE-003', 'Normalize Unit Prices, Line Amounts, and Currency Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_LINE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Normalize unit prices and line amounts, ensuring line amount equals quantity multiplied by unit price, and standardize currency codes on invoice lines.',
 'Price="USD 5,000", Qty=2, Amount="9,800"', 'Unit Price=5000; Quantity=2; Line Amount=10000; Currency="USD"',
 'Prevents revenue and tax calculation errors, and supports clean three-way reconciliation.',
 'TRANSFORMATION',
 '{"type": "numeric_normalization", "config": {"strip_currency_prefix": true, "remove_thousands_separator": true, "parse_decimal": true, "recalculate_line_amount": true, "line_amount_formula": "quantity * unit_price", "tolerance_pct": 0.01, "flag_if_tolerance_exceeded": true, "normalize_currency_code": true}, "handbook_references": ["AR-LINE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 22, 1012, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "invoice_line", "unit_price", "line_amount", "currency", "reconciliation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Dates, Currency, and Payment Terms (AR-DATE-001 to AR-DATE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'AR-DATE-001', 'Normalize Invoice Dates to MM/DD/YYYY Format',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DATE_CURRENCY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Normalize key dates (Invoice Date, GL Date, Due Date) into MM/DD/YYYY format for Fusion-facing outputs and ensure basic logical consistency (Due Date must be on or after Invoice Date).',
 'Invoice Date="2025-03-10", Due Date="05-02-2025"', 'Invoice Date="03/10/2025"; Due Date="05/02/2025" (and Due Date >= Invoice Date)',
 'Supports aging analysis, cash forecasting, and correct GL posting.',
 'TRANSFORMATION',
 '{"type": "date_normalization", "config": {"output_format": "MM/DD/YYYY", "input_formats": ["YYYY-MM-DD", "DD-MM-YYYY", "DD/MM/YYYY", "MM/DD/YYYY", "YYYYMMDD"], "date_fields": ["invoice_date", "gl_date", "due_date"], "logical_checks": [{"rule": "due_date >= invoice_date", "on_fail": "FLAG_FOR_REVIEW"}]}, "handbook_references": ["AR-DATE-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 30, 1020, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "dates", "date_normalization", "due_date", "gl_date", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-DATE-002', 'Standardize Invoice Currency Codes to ISO Format',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DATE_CURRENCY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Standardize currency codes to ISO codes (USD, CAD, INR, etc.) and validate that the invoice currency is allowed for the customer and ledger.',
 'Currency="US Dollars"', 'Currency="USD"',
 'Ensures accurate currency conversions and reporting at group level.',
 'TRANSFORMATION',
 '{"type": "currency_normalization", "config": {"currency_map": {"US DOLLARS": "USD", "US DOLLAR": "USD", "UNITED STATES DOLLAR": "USD", "CANADIAN DOLLAR": "CAD", "CANADIAN DOLLARS": "CAD", "INDIAN RUPEE": "INR", "INDIAN RUPEES": "INR", "POUND STERLING": "GBP", "BRITISH POUND": "GBP", "AUSTRALIAN DOLLAR": "AUD", "EURO": "EUR"}, "validate_against_ledger": true, "on_invalid": "FLAG_FOR_REVIEW"}, "handbook_references": ["AR-DATE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 31, 1021, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "currency", "iso_code", "ledger_validation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-DATE-003', 'Normalize Payment Terms to Standard Fusion Set',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DATE_CURRENCY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Normalize payment terms by mapping legacy terms into a standard set configured in Fusion (for example, IMMEDIATE, 30 Days, 60 Days).',
 'Terms="Net30", "30D", "30 days from invoice"', 'Terms="30D" (standard Fusion payment term)',
 'Supports consistent due date calculation and credit policy monitoring.',
 'TRANSFORMATION',
 '{"type": "payment_terms_normalization", "config": {"terms_map": {"NET30": "30D", "NET 30": "30D", "30 DAYS": "30D", "30 DAYS FROM INVOICE": "30D", "30D": "30D", "NET60": "60D", "NET 60": "60D", "60 DAYS": "60D", "60D": "60D", "NET90": "90D", "90 DAYS": "90D", "IMMEDIATE": "IMMEDIATE", "DUE ON RECEIPT": "IMMEDIATE", "CIA": "IMMEDIATE", "2/10 NET30": "2/10 NET30"}, "on_no_match": "FLAG_FOR_REVIEW", "preserve_original": true, "original_field": "legacy_payment_terms"}, "handbook_references": ["AR-DATE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 1022, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "payment_terms", "due_date", "credit_policy", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Customer, Address, and Reference Linkages (AR-CUST-001 to AR-CUST-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'AR-CUST-001', 'Link Invoice to Valid Bill-to Customer and Site',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_REFERENCE_LINKAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Ensure that each invoice is linked to a valid Bill-to Customer and Site, using normalized Address and Customer rules.',
 'Bill-to address is free text and slightly different from customer master', 'Bill-to Site ID referencing a normalized customer site with USPS-style address',
 'Reduces disputes and returned mail, and improves collection efficiency.',
 'VALIDATION',
 '{"type": "reference_validation", "config": {"validate_bill_to_customer_id": true, "validate_bill_to_site_id": true, "depends_on_rules": ["CUST-G-001", "CUST-G-003", "ADDR-G-001", "AR-G-003"], "on_invalid": "FLAG_FOR_REVIEW", "blocking": false}, "handbook_references": ["AR-CUST-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 40, 1030, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "bill_to_site", "customer_validation", "collections", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-CUST-002', 'Link Invoices to Sales Orders, Projects, or Contracts',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_REFERENCE_LINKAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Where possible, link AR invoices back to Sales Orders, Projects, or Contracts using normalized IDs instead of free-text references.',
 'Invoice references "SO-2025-001" and project "ACME Upgrade" as free text', 'Invoice linked to SO_ID and Project_ID via normalized identifiers',
 'Supports end-to-end traceability from opportunity through order through project through invoice through revenue.',
 'TRANSFORMATION',
 '{"type": "reference_resolution", "config": {"resolve_sales_order_id": true, "resolve_project_id": true, "resolve_contract_id": true, "source_fields": ["so_reference", "project_reference", "contract_reference"], "lookup_strategy": "EXACT_THEN_FUZZY", "on_no_match": "STORE_ORIGINAL_AND_FLAG"}, "handbook_references": ["AR-CUST-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 1031, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "sales_order", "project", "contract", "traceability", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'AR-CUST-003', 'Clean and Capture Customer PO References',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_REFERENCE_LINKAGE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Capture customer PO numbers and other external references in normalized fields, after cleaning (trim spaces, remove duplicate punctuation, strip leading PO# prefixes).',
 'Ref="PO#  4493M46--Rev1"', 'Customer PO="4493M46 Rev 1"',
 'Helps customers reconcile our invoices with their internal POs and approvals.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"trim": true, "remove_extra_spaces": true, "remove_duplicate_punctuation": true, "strip_prefixes": ["PO#", "PO #", "PO:", "P.O.", "P.O.#", "PURCHASE ORDER:"], "apply_to_fields": ["customer_po_number", "external_reference"], "store_normalized_field": "customer_po_normalized"}, "handbook_references": ["AR-CUST-003"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 42, 1032, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "customer_po", "external_reference", "cleanup", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- E: Duplicate or Conflicting Invoices and Adjustments (AR-DUPE-001 to AR-DUPE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'AR-DUPE-001', 'Flag Potential Duplicate Invoices',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Use normalized invoice number, customer, amount, and date to flag potential duplicate invoices for the same transaction.',
 'Two invoices for ACME, both for 10,000 USD, same date, same PO reference', 'Both invoices flagged as potential duplicates with match score and reason',
 'Prevents double billing and customer disputes.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["customer_id_normalized", "invoice_date_normalized", "invoice_amount", "customer_po_normalized"], "scoring": {"customer_weight": 0.3, "date_weight": 0.2, "amount_weight": 0.3, "po_weight": 0.2}, "threshold": 0.90, "flag_for_review": true, "flag_field": "duplicate_flag", "match_score_field": "duplicate_score"}, "handbook_references": ["AR-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 1040, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "deduplication", "duplicate_detection", "billing", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-DUPE-002', 'Identify and Link Credit Memos and Adjustment Invoices',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Identify credit memos and adjustment invoices that relate to base invoices and mark the relationships clearly.',
 'Credit Memo CM-1001 with no explicit link to its source invoice', 'Credit Memo CM-1001 linked as an adjustment to Invoice INV-1001',
 'Allows users to see the net exposure and full adjustment history per invoice.',
 'TRANSFORMATION',
 '{"type": "reference_resolution", "config": {"detect_credit_memos": true, "credit_memo_indicators": ["CM-", "CREDIT", "CREDIT MEMO", "ADJUSTMENT", "ADJ-"], "link_to_base_invoice": true, "match_strategy": ["invoice_number_suffix", "customer_po_match", "amount_sign_reversal"], "relationship_field": "adjustment_to_invoice_id", "transaction_type_field": "invoice_transaction_type", "transaction_type_values": {"credit_memo": "CREDIT_MEMO", "adjustment": "ADJUSTMENT", "standard": "STANDARD"}}, "handbook_references": ["AR-DUPE-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 201, 1041, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "credit_memo", "adjustment", "invoice_linkage", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AR-DUPE-003', 'Route Suspected Duplicates to AR Team for Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE'),
 'Route suspected duplicates or conflicting invoices to finance and AR teams for review and decision (cancel, credit, or keep separate).',
 'System flags two similar invoices', 'AR team reviews flag and decides whether one is a duplicate or a legitimate separate invoice',
 'Ensures human oversight while reducing the risk of billing errors.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"action": "ROUTE_FOR_REVIEW", "reviewer_role": "AR_TEAM", "never_auto_cancel": true, "review_options": ["CANCEL_DUPLICATE", "RAISE_CREDIT_MEMO", "KEEP_SEPARATE"], "include_match_evidence": true, "sla_days": 5}, "handbook_references": ["AR-DUPE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 202, 1042, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AR_INVOICE"]'::jsonb,
 '["ar_invoice", "deduplication", "review_workflow", "human_oversight", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'AR Invoice Rules (AR-*)' as module, COUNT(*) as rule_count FROM rules WHERE rule_code LIKE 'AR-%';
SELECT 'AR Invoice Categories' as check_type, category_code, category_name FROM rule_categories WHERE category_code IN ('DC_INVOICE_HEADER', 'DC_INVOICE_LINE', 'DC_DATE_CURRENCY', 'DC_REFERENCE_LINKAGE') ORDER BY display_order;
SELECT 'AR Invoice Scope' as check_type, scope_code, scope_name FROM rule_scopes WHERE scope_code = 'DC_AR_INVOICE';
