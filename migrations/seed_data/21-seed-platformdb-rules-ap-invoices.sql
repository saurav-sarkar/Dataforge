-- ============================================================================
-- DataForge AI - AP Invoice Normalization Rules
-- Module 11: AP Invoices (16 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned AP Invoice normalization rules.
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================
-- Section A: Invoice Header Identity   (AP-G-001    to AP-G-004)    — execution_order 1100..1103
-- Section B: Invoice Lines             (AP-LINE-001 to AP-LINE-003) — execution_order 1110..1112
-- Section C: Dates, Currency & Terms   (AP-DATE-001 to AP-DATE-003) — execution_order 1120..1122
-- Section D: Supplier & PO/Receipt     (AP-SUPP-001 to AP-SUPP-003) — execution_order 1130..1132
-- Section E: Duplicates & Credits      (AP-DUPE-001 to AP-DUPE-003) — execution_order 1140..1142
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: NEW RULE CATEGORIES (AP Invoices)
-- ============================================================================
-- Existing categories from 05/11 seeds:
--   DC_ENTITY_NAME, DC_ADDRESS, DC_PHONE_EMAIL, DC_GEOCODING, DC_FORMATTING,
--   DC_TAX_REGISTRATION, DC_BANK_PAYMENT, DC_NUMBERING, DC_DEDUPLICATION,
--   DC_SITE_USAGE, DC_EMPLOYMENT, DC_ORGANIZATION, DC_CONTACT

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_INVOICE_HEADER', 'Invoice Header Identity', 'DASM',
     'Rules for AP invoice header normalization: invoice number uniqueness, supplier linkage, OpCo/BU capture, and description cleanup. Handbook refs: AP-G-xxx.',
     140, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'DC_INVOICE_LINE', 'Invoice Line Items', 'DASM',
     'Rules for AP invoice line normalization: item/service category mapping, UOM standardization, quantity/price/amount consistency. Handbook refs: AP-LINE-xxx.',
     150, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'DC_INVOICE_DATE_CURRENCY', 'Invoice Dates, Currency & Payment Terms', 'DASM',
     'Rules for normalizing invoice dates (Invoice Date, GL Date, Due Date, Discount Date), ISO currency codes, and payment terms. Handbook refs: AP-DATE-xxx.',
     160, true, 'SYSTEM', 'SYSTEM'),

    (gen_random_uuid(), 'DC_INVOICE_REFERENCE', 'Invoice References & Linkages', 'DASM',
     'Rules for linking AP invoices to Supplier/Site, PO, Receipt, and Project/Task using normalized IDs. Handbook refs: AP-SUPP-xxx.',
     170, true, 'SYSTEM', 'SYSTEM')

ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: NEW RULE SCOPE (DC_AP_INVOICE)
-- ============================================================================
-- Existing scopes: DC_CUSTOMER, DC_SUPPLIER, DC_GLOBAL, DC_EMPLOYEE,
--                  SCOPE_US/CA/GB/IN/AU, SCOPE_BILL_TO/SHIP_TO/DROP_SHIP, DC_CONTACT

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_AP_INVOICE', 'AP Invoice Data Cleaning', 'GLOBAL', NULL,
     'Applied to Accounts Payable invoice data records. Implements AP-G-xxx, AP-LINE-xxx, AP-DATE-xxx, AP-SUPP-xxx, AP-DUPE-xxx handbook rules.', true)

ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- STEP 3: AP INVOICE RULES (16 rules)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Invoice Header Identity (AP-G-001 to AP-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'AP-G-001', 'Clean Invoice Descriptions and Reference Fields',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_HEADER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Trim leading/trailing spaces, collapse internal duplicate whitespace, and remove repeated punctuation from invoice description, supplier invoice reference, packing slip, and PO number fields, while keeping key references readable.',
 '  Inv from ACME for PO:  4493M46--Rev1  ', 'Invoice from ACME for PO 4493M46 Rev 1',
 'Improves readability for users and supports downstream matching to POs and receipts. Dirty reference fields cause three-way match failures.',
 'TRANSFORMATION',
 '{"type": "text_cleanup", "config": {"trim": true, "collapse_whitespace": true, "remove_duplicate_punctuation": true, "normalize_separators": true, "apply_to_fields": ["invoice_description", "supplier_invoice_reference", "packing_slip_number", "po_number_reference", "bill_of_lading"]}, "handbook_references": ["AP-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 1100, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "description", "cleanup", "reference_fields", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-G-002', 'Ensure Unique Fusion Invoice Number and Preserve Legacy References',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_HEADER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Assign a unique internal Fusion Invoice Number following the central group numbering pattern (e.g. APINV0001001). Store legacy supplier invoice numbers and OpCo-specific invoice numbers in dedicated legacy reference fields with an OpCo indicator to prevent collisions.',
 'ATS legacy: "ATS-AP-4493M46"; Dorse legacy: "4493M46"',
 'Fusion Invoice Number: "APINV0001001"; Legacy Reference: "ATS:ATS-AP-4493M46"',
 'Legacy invoice numbers from multiple OpCos frequently collide. A central numbering scheme prevents duplicate invoice records in Fusion while the legacy reference preserves audit traceability.',
 'TRANSFORMATION',
 '{"type": "fusion_numbering", "config": {"prefix": "APINV", "format": "APINV{sequence:07d}", "auto_generate": true, "store_legacy": true, "legacy_field": "legacy_invoice_number", "legacy_format": "{opco_code}:{legacy_number}", "preserve_supplier_invoice_ref": true, "supplier_ref_field": "supplier_invoice_reference"}, "handbook_references": ["AP-G-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1101, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "invoice_number", "legacy_reference", "numbering", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-G-003', 'Link Invoice to Normalized Supplier and Supplier Site',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_HEADER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Replace free-text supplier names on AP invoices with the validated Supplier ID and Supplier Site ID from the normalized Supplier Master, instead of free-text supplier fields.',
 'Supplier="ACME INDUSTRIES" (free text, spelling varies by OpCo)',
 'Supplier ID referencing normalized Supplier Master record; Supplier Site ID assigned',
 'Free-text supplier names cause invoices to be posted against wrong supplier records. Linking to the Supplier Master ensures accurate balances, payments, and spend analysis.',
 'TRANSFORMATION',
 '{"type": "supplier_linkage", "config": {"lookup_field": "supplier_name_raw", "lookup_table": "supplier_master_normalized", "match_fields": ["supplier_search_name"], "output_fields": {"supplier_id": "supplier_id", "supplier_site_id": "supplier_site_id"}, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "supplier_link_status", "preserve_original": true, "original_field": "supplier_name_raw"}, "handbook_references": ["AP-G-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 1102, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "supplier_linkage", "supplier_master", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-G-004', 'Capture OpCo and Business Unit Explicitly on Each Invoice',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_HEADER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Extract OpCo and Business Unit from the invoice number, description, or source system metadata and store them in dedicated fields. Remove OpCo encoding from the invoice number itself.',
 'Invoice Number="ATS-US-AP-1001" (OpCo embedded in number)',
 'Invoice Number="APINV0001001"; OpCo="ATS"; Business Unit="ATS US Payables"',
 'Embedding OpCo in the invoice number causes misrouting and makes reporting by OpCo/BU unreliable. Explicit fields support correct ledger assignment and consolidated AP reporting.',
 'TRANSFORMATION',
 '{"type": "opco_bu_extraction", "config": {"extract_from": ["invoice_number_pattern", "source_system_metadata", "description"], "opco_field": "operating_company", "bu_field": "business_unit", "opco_bu_map": {"ATS": "ATS US Payables", "DORSE": "Dorse UK Payables", "AIRETECH": "Airetech IN Payables"}, "remove_from_invoice_number": true, "normalize_invoice_number": true}, "handbook_references": ["AP-G-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 1103, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "opco", "business_unit", "ledger_assignment", "handbook_required"]'::jsonb),


-- -------------------------------------------------------
-- B: Invoice Lines (AP-LINE-001 to AP-LINE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'AP-LINE-001', 'Map Invoice Line Descriptions to Normalized Categories',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_LINE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Map free-text AP invoice line descriptions to normalized Items, Services, or Expense Categories using a lookup table. Preserve the original free-text description in a remark field for audit purposes.',
 'Line Description="Fan repair service - Plant 3"',
 'Service Category="Maintenance Services"; Original Remark="Fan repair service - Plant 3"',
 'Free-text line descriptions prevent spend analysis by category and break PO and project matching. A normalized category enables consistent cost reporting and budget tracking.',
 'TRANSFORMATION',
 '{"type": "line_category_mapping", "config": {"lookup_field": "line_description_raw", "output_field": "line_category_normalized", "category_types": ["ITEM", "SERVICE", "EXPENSE"], "preserve_original": true, "original_field": "line_description_remark", "on_no_match": "UNCATEGORIZED", "confidence_threshold": 0.75, "apply_to": "invoice_lines"}, "handbook_references": ["AP-LINE-001"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 20, 1110, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "invoice_line", "category_mapping", "spend_analysis", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-LINE-002', 'Normalize Quantities and UOM on Invoice Lines',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_LINE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Parse quantity values and map unit-of-measure text to the standard UOM codes used in POs (EA, KG, M, L, HR, etc.), where quantities are meaningful for the line type.',
 'Qty="3 Nos"',
 'Quantity=3; UOM="EA"',
 'Inconsistent UOM codes between PO, receipt, and invoice lines prevent automated three-way match. Standardizing to the same UOM list used in POs ensures accurate quantity comparison.',
 'TRANSFORMATION',
 '{"type": "uom_normalization", "config": {"parse_quantity_text": true, "uom_map": {"NOS": "EA", "NO": "EA", "EACH": "EA", "PIECES": "EA", "PCS": "EA", "KILOGRAMS": "KG", "KGS": "KG", "METERS": "M", "MTR": "M", "LITRES": "L", "LITERS": "L", "HOURS": "HR", "HRS": "HR", "DAYS": "DAY", "BOXES": "BOX"}, "output_quantity_field": "quantity_normalized", "output_uom_field": "uom_normalized", "preserve_original": true, "apply_to": "invoice_lines"}, "handbook_references": ["AP-LINE-002"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 21, 1111, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "invoice_line", "uom", "quantity", "three_way_match", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-LINE-003', 'Normalize Unit Prices, Line Amounts, and Currency Consistency',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_LINE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Strip currency symbols and commas from unit price and line amount fields, convert to numeric, validate that line amount equals quantity × unit price (within tolerance), and flag mismatches. Ensure currency code on the line is consistent with the invoice header currency.',
 'Qty=3, Unit Price="USD 1,200", Line Amount="3,400"',
 'Unit Price=1200.00; Quantity=3; Line Amount=3600.00; Currency="USD"; Amount mismatch flagged',
 'Embedded currency symbols and commas break numeric processing. Line amount mismatches (e.g. manual overrides) lead to over- or under-payment and incorrect tax calculations.',
 'TRANSFORMATION',
 '{"type": "amount_normalization", "config": {"strip_currency_symbols": true, "remove_commas": true, "convert_to_numeric": true, "validate_line_amount": true, "tolerance_pct": 0.01, "on_mismatch": "FLAG_AND_STORE", "mismatch_flag_field": "line_amount_mismatch", "recalculate_field": "line_amount_recalculated", "currency_consistency_check": true, "header_currency_field": "invoice_currency_code", "apply_to": "invoice_lines"}, "handbook_references": ["AP-LINE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 22, 1112, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "invoice_line", "amount", "unit_price", "currency", "three_way_match", "handbook_required"]'::jsonb),


-- -------------------------------------------------------
-- C: Dates, Currency & Payment Terms (AP-DATE-001 to AP-DATE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'AP-DATE-001', 'Normalize Invoice Dates to Standard Format with Logical Checks',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_DATE_CURRENCY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Parse and convert Invoice Date, GL Date, Due Date, and Discount Date from any source format to MM/DD/YYYY for Fusion-facing outputs. Enforce logical ordering: GL Date >= Invoice Date; Due Date >= Invoice Date; Discount Date <= Due Date. Flag violations without altering original values.',
 'Invoice Date="2025-04-01"; Due Date="01-03-2025" (DD-MM-YYYY, before Invoice Date)',
 'Invoice Date="04/01/2025"; Due Date="05/01/2025"; flag: due_before_invoice=true',
 'Mixed date formats across legacy systems cause incorrect aging, missed discounts, and audit failures. Logical checks catch data-entry errors before they reach Fusion and distort AP aging reports.',
 'TRANSFORMATION',
 '{"type": "date_normalization", "config": {"output_format": "MM/DD/YYYY", "input_formats": ["YYYY-MM-DD", "DD-MM-YYYY", "DD/MM/YYYY", "MM/DD/YYYY", "DD-MON-YYYY", "YYYYMMDD"], "date_fields": ["invoice_date", "gl_date", "due_date", "discount_date"], "logical_checks": [{"rule": "gl_date >= invoice_date", "flag_field": "gl_before_invoice"}, {"rule": "due_date >= invoice_date", "flag_field": "due_before_invoice"}, {"rule": "discount_date <= due_date", "flag_field": "discount_after_due"}], "on_invalid_date": "FLAG_AND_STORE", "flag_field": "date_parse_status", "preserve_original": true}, "handbook_references": ["AP-DATE-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 30, 1120, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "dates", "invoice_date", "gl_date", "due_date", "aging", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-DATE-002', 'Standardize Invoice Currency Codes to ISO 4217',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_DATE_CURRENCY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Map legacy currency names and non-standard codes to ISO 4217 three-letter currency codes (USD, CAD, GBP, INR, AUD, EUR, etc.). Validate that the currency is permitted for the relevant OpCo ledger and flag mismatches.',
 'Currency="US Dollars"',
 'Currency="USD"',
 'Non-standard currency codes break multi-currency payment runs and accounting conversions in Fusion. Validation against allowed currencies per ledger prevents incorrect exchange-rate lookups.',
 'TRANSFORMATION',
 '{"type": "currency_code_standardization", "config": {"currency_map": {"US DOLLARS": "USD", "UNITED STATES DOLLARS": "USD", "US$": "USD", "$": "USD", "CANADIAN DOLLARS": "CAD", "CAD$": "CAD", "POUND STERLING": "GBP", "POUNDS": "GBP", "GBP STERLING": "GBP", "INDIAN RUPEES": "INR", "RS": "INR", "RUPEES": "INR", "AUSTRALIAN DOLLARS": "AUD", "AUD$": "AUD", "EUROS": "EUR", "EURO": "EUR"}, "validate_against_opco_ledger": true, "opco_allowed_currencies": {"ATS": ["USD", "CAD"], "DORSE": ["GBP", "EUR", "USD"], "AIRETECH": ["INR", "USD"]}, "on_invalid_currency": "FLAG_AND_STORE", "flag_field": "currency_validation_status"}, "handbook_references": ["AP-DATE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 31, 1121, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "currency", "iso_4217", "multi_currency", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-DATE-003', 'Normalize Payment Terms to Standard Fusion Term Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_DATE_CURRENCY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Map legacy free-text payment term descriptions to the standard payment term codes configured in Oracle Fusion (IMMEDIATE, 15D, 30D, 45D, 60D, etc.) using a lookup table.',
 'Terms="Net 30" or "30 Days" or "30D from Invoice"',
 'Terms="30D" (standard Fusion term code)',
 'Free-text payment terms mean due dates are calculated inconsistently across OpCos. Mapping to standard Fusion terms ensures uniform due-date calculation, correct discount capture, and reliable supplier payment performance metrics.',
 'TRANSFORMATION',
 '{"type": "payment_terms_normalization", "config": {"terms_map": {"IMMEDIATE": "IMMEDIATE", "COD": "IMMEDIATE", "CASH ON DELIVERY": "IMMEDIATE", "NET 10": "10D", "10 DAYS": "10D", "10D": "10D", "NET 15": "15D", "15 DAYS": "15D", "15D": "15D", "NET 30": "30D", "30 DAYS": "30D", "30D FROM INVOICE": "30D", "30D": "30D", "NET 45": "45D", "45 DAYS": "45D", "45D": "45D", "NET 60": "60D", "60 DAYS": "60D", "60D": "60D", "NET 90": "90D", "90 DAYS": "90D", "2/10 NET 30": "2_10_NET30"}, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "payment_terms_status", "preserve_original": true, "original_field": "payment_terms_raw", "case_insensitive": true}, "handbook_references": ["AP-DATE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 1122, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "payment_terms", "due_date", "discount", "handbook_required"]'::jsonb),


-- -------------------------------------------------------
-- D: Supplier, Address & PO/Receipt Linkages (AP-SUPP-001 to AP-SUPP-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'AP-SUPP-001', 'Validate Supplier and Supplier Site Against Normalized Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_REFERENCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Cross-validate the Supplier ID and Supplier Site ID on each AP invoice against the normalized Supplier Master. Confirm the remit-to address on the site matches the USPS-style or country-standard normalized address from Supplier Address rules. Flag unresolved or mismatched references.',
 'Supplier name and remit-to address typed manually with minor spelling variations per OpCo',
 'Supplier ID and Site ID validated against Supplier Master; address confirmed against normalized supplier site record',
 'Misdirected payments and unapplied credits occur when invoices reference wrong supplier sites. Validation against the normalized Supplier Master prevents payment errors and supports accurate supplier statement reconciliation.',
 'VALIDATION',
 '{"type": "cross_reference_validation", "config": {"validate_supplier_id": true, "validate_supplier_site_id": true, "validate_remit_address": true, "address_match_threshold": 0.9, "on_invalid_supplier": "FLAG_FOR_REVIEW", "on_address_mismatch": "FLAG_AND_STORE", "flag_field": "supplier_validation_status", "reference_table": "supplier_master_normalized"}, "handbook_references": ["AP-SUPP-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 1130, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "supplier_validation", "supplier_site", "remit_to", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-SUPP-002', 'Link Invoice Lines to Normalized PO and Receipt References',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_REFERENCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Where applicable, replace free-text PO references and receipt references on AP invoice lines with normalized PO Numbers and Receipt IDs from the PO Master and Receipt tables, enabling automated three-way match.',
 'PO reference="PO56789 rev1", Receipt reference="RCPT Jan 2025"',
 'PO Number="PO00056789"; Receipt ID="RCPT-2025-0001"',
 'Free-text PO and receipt references prevent automated three-way match (PO–Receipt–Invoice). Normalized IDs allow Fusion to validate quantity and amount tolerances and control over- or under-billing.',
 'TRANSFORMATION',
 '{"type": "po_receipt_linkage", "config": {"po_lookup_field": "po_reference_raw", "po_output_field": "po_number_normalized", "receipt_lookup_field": "receipt_reference_raw", "receipt_output_field": "receipt_id_normalized", "po_number_format": "PO{sequence:08d}", "receipt_number_format": "RCPT-{YYYY}-{sequence:04d}", "fuzzy_match": true, "fuzzy_threshold": 0.85, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "po_receipt_link_status", "preserve_original": true}, "handbook_references": ["AP-SUPP-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 1131, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "po_linkage", "receipt_linkage", "three_way_match", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-SUPP-003', 'Link Project-Related Invoice Lines to Project and Task Master',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_INVOICE_REFERENCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'For project-related AP invoice lines, resolve free-text project names and task descriptions to validated Project IDs and Task IDs from the Project Master, and store the linkage in the invoice line distribution.',
 'Project="ACME Upgrade" (free text); Task="Installation" (free text)',
 'Project ID="PROJ-00123"; Task ID="TASK-00456" (validated against Project Master)',
 'Inaccurate project cost distributions distort margin analysis, internal billing, and project completion reporting. Validated project/task linkage ensures costs land in the correct project buckets in Oracle Fusion Projects.',
 'TRANSFORMATION',
 '{"type": "project_task_linkage", "config": {"project_lookup_field": "project_name_raw", "project_output_field": "project_id_normalized", "task_lookup_field": "task_name_raw", "task_output_field": "task_id_normalized", "reference_table": "project_master_normalized", "fuzzy_match": true, "fuzzy_threshold": 0.85, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "project_task_link_status", "preserve_original": true, "apply_to": "invoice_lines_with_project_flag"}, "handbook_references": ["AP-SUPP-003"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 42, 1132, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "project_linkage", "task_linkage", "project_costing", "handbook_required"]'::jsonb),


-- -------------------------------------------------------
-- E: Duplicate and Conflicting AP Invoices (AP-DUPE-001 to AP-DUPE-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'AP-DUPE-001', 'Flag Potential Duplicate AP Invoices',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Use a multi-factor scoring approach combining normalized Supplier ID, Supplier Invoice Number, Invoice Amount, Currency, and Invoice Date proximity to identify and flag potential duplicate AP invoices across OpCos.',
 'Two invoices from ACME with the same supplier invoice number and amount on similar dates (different OpCo systems)',
 'Both flagged as duplicate_score=0.97; routed to AP review queue',
 'Duplicate payments to suppliers are costly to recover and damage supplier relationships. Early detection before loading into Fusion prevents duplicate payment runs and the need for debit memo recovery processes.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["supplier_id_normalized", "supplier_invoice_reference", "invoice_amount", "invoice_currency_code", "invoice_date"], "scoring": {"supplier_weight": 0.30, "invoice_ref_weight": 0.35, "amount_weight": 0.20, "currency_weight": 0.05, "date_weight": 0.10}, "date_proximity_days": 7, "amount_tolerance_pct": 0.01, "threshold": 0.85, "flag_for_review": true, "flag_field": "duplicate_flag", "score_field": "duplicate_score"}, "handbook_references": ["AP-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 1140, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "deduplication", "duplicate_payment", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-DUPE-002', 'Identify Credit Memos and Link to Base Invoices',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Detect credit memos and adjustment invoices (negative amounts, invoice type=CREDIT, or CM- prefix in reference) and link them to their corresponding base AP invoice using supplier invoice reference matching. Mark the credit-to-invoice relationship explicitly.',
 'Credit Memo "CM-4493M46" referencing base invoice "AP-4493M46" (no formal linkage stored)',
 'Credit Memo linked to Base Invoice: credit_to_invoice_id="AP-4493M46"; net_liability_flag=true',
 'Unlinked credit memos are often overlooked, causing overpayment of the original invoice. Explicit credit-to-invoice linkage gives AP and finance teams full visibility of net supplier liability and the complete adjustment history.',
 'TRANSFORMATION',
 '{"type": "credit_memo_linkage", "config": {"detect_credit_by": ["invoice_type_code=CREDIT", "invoice_amount<0", "invoice_reference_prefix=CM-", "invoice_reference_prefix=CREDIT-"], "base_invoice_match_field": "supplier_invoice_reference", "strip_prefix": ["CM-", "CREDIT-"], "output_field": "credit_to_invoice_id", "relationship_field": "invoice_relationship_type", "relationship_value": "CREDIT_MEMO", "net_liability_flag": true, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "credit_link_status"}, "handbook_references": ["AP-DUPE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 201, 1141, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "credit_memo", "adjustment_invoice", "net_liability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'AP-DUPE-003', 'Route Suspected Duplicate Invoices to AP/Finance Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE'),
 'Route all AP invoices flagged by AP-DUPE-001 or AP-DUPE-002 to the AP/Finance review queue with full context (duplicate score, matched invoice details, credit linkage). AP team decides: hold, cancel, pay, or apply credit. System must not auto-resolve duplicates.',
 'System flags two similar ACME invoices; no human decision recorded',
 'Flagged invoices sent to AP review queue; status="PENDING_AP_REVIEW"; resolution recorded on decision',
 'Duplicate and conflicting invoices have commercial and legal implications. Human control ensures the right decision is made per invoice, preventing accidental payment or suppression of legitimate separate charges.',
 'VALIDATION',
 '{"type": "review_routing", "config": {"trigger_flags": ["duplicate_flag=true", "credit_link_status=NO_MATCH"], "route_to": "ap_finance_review_queue", "never_auto_resolve": true, "include_context": ["duplicate_score", "matched_invoice_id", "credit_to_invoice_id", "supplier_id_normalized", "invoice_amount", "invoice_date"], "status_field": "invoice_review_status", "status_value": "PENDING_AP_REVIEW", "resolution_options": ["HOLD", "CANCEL", "PAY", "APPLY_CREDIT", "CONFIRM_LEGITIMATE"], "record_decision": true, "decision_field": "ap_review_decision"}, "handbook_references": ["AP-DUPE-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 202, 1142, false, 'ACTIVE', '1.0', 'AP / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["AP_INVOICE"]'::jsonb,
 '["ap_invoice", "deduplication", "review_routing", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'AP Invoice Rules (AP-*)' AS module, COUNT(*) AS rule_count FROM rules WHERE rule_code LIKE 'AP-%';
SELECT category_code, category_name FROM rule_categories WHERE category_code LIKE 'DC_INVOICE_%' ORDER BY display_order;
SELECT scope_code, scope_name FROM rule_scopes WHERE scope_code = 'DC_AP_INVOICE';
