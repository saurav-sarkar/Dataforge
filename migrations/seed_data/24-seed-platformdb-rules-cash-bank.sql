-- ============================================================================
-- DataForge AI - Cash & Bank Rules
-- Module 14: Cash / Bank (15 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Cash & Bank rules.
-- Depends on: 05-seed (DC_ENTITY_NAME, DC_BANK_PAYMENT, DC_FORMATTING, DC_PHONE_EMAIL,
--              DC_GEOCODING, DC_NUMBERING, DC_DEDUPLICATION, DC_ADDRESS, DC_CONTACT,
--              DC_TAX_REGISTRATION, DC_SITE_USAGE, DC_EMPLOYMENT, DC_ORGANIZATION),
--             11-seed (DC_TAX_REGISTRATION etc.)
--
-- New categories introduced here (ON CONFLICT DO NOTHING):
--   DC_OPENING_BALANCE  — Opening balance derivation and reconciliation rules
--   DC_CASH_TXN         — Payment/receipt reference normalization rules
--   DC_BANK_STATEMENT   — Bank statement line cleaning and tagging rules
--   DC_CASH_CONTROL     — Fraud control, voiding, and audit trail rules
--
-- New scope introduced here (ON CONFLICT DO NOTHING):
--   DC_CASH_BANK        — Cash & Bank data conversion rules
--
-- Idempotent: ON CONFLICT (rule_code) DO NOTHING on all rule INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: NEW RULE CATEGORIES (Cash & Bank specific)
-- ============================================================================

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_OPENING_BALANCE', 'Opening Balance Reconciliation', 'DASM',
     'Rules for deriving and reconciling opening cash and bank balances at cutover. Covers GL vs bank statement agreement, unreconciled item classification, and petty cash verification. Implements CASH-OBAL-xxx handbook rules.',
     60, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_CASH_TXN', 'Payment & Receipt Reference Normalization', 'DASM',
     'Rules for standardizing cheque numbers, UTR/transaction IDs, payment methods, and value dates for cash and bank transactions. Implements CASH-TXN-xxx handbook rules.',
     70, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_BANK_STATEMENT', 'Bank Statement Line Cleaning & Mapping', 'DASM',
     'Rules for cleaning bank statement line descriptions, normalizing debit/credit indicators, and tagging lines to AR receipts or AP payments for auto-reconciliation. Implements CASH-BS-xxx handbook rules.',
     80, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_CASH_CONTROL', 'Cash Fraud Control & Audit Trail', 'DASM',
     'Rules for marking voided/cancelled instruments, flagging high-risk transactions, and maintaining full audit trails of normalization decisions for cash and bank data. Implements CASH-CONTROL-xxx handbook rules.',
     90, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: NEW RULE SCOPE (Cash & Bank)
-- ============================================================================

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_CASH_BANK', 'Cash & Bank Data Cleaning', 'GLOBAL', NULL,
     'Applied to cash and bank conversion data. Covers bank account master, opening balances, payment/receipt references, bank statement lines, and fraud control. Implements CASH-BANK-xxx, CASH-OBAL-xxx, CASH-TXN-xxx, CASH-BS-xxx, CASH-CONTROL-xxx handbook rules.',
     true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- CASH & BANK RULES (Module 14 — 15 rules)
-- ============================================================================
-- Section A: Bank Account Master Data     (CASH-BANK-001 to CASH-BANK-003)  exec 1400-1402
-- Section B: Opening Balances             (CASH-OBAL-001 to CASH-OBAL-003)  exec 1410-1412
-- Section C: Payment & Receipt References (CASH-TXN-001  to CASH-TXN-003)   exec 1420-1422
-- Section D: Bank Statement Lines         (CASH-BS-001   to CASH-BS-003)    exec 1430-1432
-- Section E: Fraud Control & Audit Trail  (CASH-CONTROL-001 to CASH-CONTROL-003) exec 1440-1442
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Bank Account Master Data (CASH-BANK-001 to CASH-BANK-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'CASH-BANK-001', 'Standardize Bank Account Identifiers Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_PAYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Standardize bank account identifiers — bank name, branch, account number, and currency — so that the same physical bank account is represented by exactly one master record across all OpCos.',
 '"HDFC Bank Ltd – AC# 12345" in one file; "HDFC12345" in another',
 'Bank Name = "HDFC Bank Ltd"; Branch = "Chennai Main"; Account Number = "12345"; Currency = "INR"; one shared master record',
 'Prevents duplicate bank accounts and eliminates confusion about which account is used for which payments or receipts.',
 'TRANSFORMATION',
 '{"type": "bank_account_standardization", "config": {"normalize_bank_name": true, "normalize_branch": true, "strip_account_prefix": true, "canonical_fields": ["bank_name", "branch_name", "account_number", "currency_code"], "dedup_scope": "group_wide", "store_legacy_identifiers": true}, "handbook_references": ["CASH-BANK-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 10, 1400, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "bank_account", "standardization", "deduplication", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-BANK-002', 'Normalize Bank Account Names to Standard Convention',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_PAYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Normalize bank account names and descriptions to a standard naming convention while preserving legacy names as reference or alias notes.',
 '"ATS Main HDFC-12345" or "HDFC Main ATS" (inconsistent across OpCos)',
 'Account Name = "ATS HDFC Main A/C 12345"; legacy names stored in alias/notes fields',
 'Consistent account names give users recognizable dropdown options and simplify reconciliation and reporting tasks.',
 'TRANSFORMATION',
 '{"type": "bank_account_name_normalization", "config": {"format_template": "{opco_code} {bank_short_name} {account_purpose} A/C {account_number}", "preserve_legacy_name": true, "legacy_name_field": "bank_account_alias", "trim": true, "remove_duplicate_punctuation": true}, "handbook_references": ["CASH-BANK-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1401, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "bank_account", "naming_convention", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-BANK-003', 'Map Bank Account to Legal Entity, Ledger, and Usage',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_PAYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Map each bank account to the correct legal entity, ledger, and usage type (AP, AR, Payroll, General) as per the Oracle Fusion design agreed for the group.',
 'Account "12345" with no legal entity or usage assignment',
 'Legal Entity = "ATS India Pvt Ltd"; Ledger = "ATS India INR"; Usage = "AP & AR"',
 'Ensures legal compliance, correct GL postings, and clean segregation of cash flows between OpCos and ledgers.',
 'TRANSFORMATION',
 '{"type": "bank_account_mapping", "config": {"required_fields": ["legal_entity_id", "ledger_id", "account_usage"], "allowed_usages": ["AP", "AR", "PAYROLL", "GENERAL", "AP_AR"], "validate_ledger_currency_match": true, "flag_missing_mapping": true}, "handbook_references": ["CASH-BANK-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 1402, true, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "bank_account", "legal_entity", "ledger", "account_usage", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Opening Balances for Cash and Bank (CASH-OBAL-001 to CASH-OBAL-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'CASH-OBAL-001', 'Derive Reconciled Opening Balance at Cutover',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_OPENING_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'For each bank and cash account, derive a single opening balance as of the cutover date that agrees with both the legacy GL and the latest reconciled bank statement, within a defined tolerance. Document all in-transit differences.',
 'GL balance = 1,000,000; Last reconciled bank statement = 995,000; difference = 5,000 (undocumented)',
 'Opening balance set to 1,000,000; difference of 5,000 documented as "in-transit items" in the recon file',
 'Provides a clean, evidence-backed starting position in Fusion and prevents unexplained differences between the GL and bank from day one.',
 'VALIDATION',
 '{"type": "opening_balance_reconciliation", "config": {"gl_source_field": "legacy_gl_balance", "bank_stmt_field": "last_reconciled_stmt_balance", "tolerance_amount": 10000, "tolerance_currency": "local", "on_difference": "DOCUMENT_AS_IN_TRANSIT", "require_recon_file": true, "flag_if_unreconciled": true}, "handbook_references": ["CASH-OBAL-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 20, 1410, true, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "opening_balance", "reconciliation", "cutover", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-OBAL-002', 'Classify and Treat Unreconciled Items at Cutover',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_OPENING_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Classify unreconciled items (cheques issued but not presented, deposits in transit, unposted bank charges, etc.) and define the agreed treatment at cutover: adjusted in legacy, carried into Fusion, or documented as a known difference.',
 'Cheques issued but not presented = 50,000 with no classification or treatment plan',
 'Cheques not presented = 50,000 classified as "Outstanding Cheques"; treatment agreed: re-enter as AP payments in Fusion and documented in cutover log',
 'Treasury and Finance have complete visibility of all in-flight items and their disposition, eliminating post-go-live surprises.',
 'VALIDATION',
 '{"type": "unreconciled_item_classification", "config": {"item_types": ["OUTSTANDING_CHEQUES", "DEPOSITS_IN_TRANSIT", "UNPOSTED_BANK_CHARGES", "TIMING_DIFFERENCES", "ERRORS"], "required_treatment_field": "cutover_treatment", "allowed_treatments": ["LEGACY_ADJUSTMENT", "CARRY_TO_FUSION", "DOCUMENTED_KNOWN_DIFFERENCE"], "require_finance_approval": true, "flag_unclassified": true}, "handbook_references": ["CASH-OBAL-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 21, 1411, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "opening_balance", "unreconciled_items", "cutover", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-OBAL-003', 'Verify Petty Cash Balances Against Physical Count Certificates',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_OPENING_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Ensure that petty cash balances loaded as opening positions in Fusion are supported by physically verified count certificates signed by the responsible branch head or location custodian.',
 'Petty cash book shows 10,000 with no physical verification or count certificate',
 'Branch head signs physical count certificate confirming 10,000; certificate reference stored against the opening balance record',
 'Reduces the risk of paper-only petty cash entries where no physical money exists, and gives auditors a clear evidence trail for all opening cash positions.',
 'VALIDATION',
 '{"type": "petty_cash_verification", "config": {"require_count_certificate": true, "certificate_fields": ["certificate_reference", "certified_by", "certification_date", "location_code"], "flag_if_certificate_missing": true, "allow_tolerance": 0, "block_load_if_unverified": false}, "handbook_references": ["CASH-OBAL-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 22, 1412, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "petty_cash", "physical_verification", "audit_trail", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Payment and Receipt Reference Normalization (CASH-TXN-001 to CASH-TXN-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'CASH-TXN-001', 'Standardize Cheque Numbers and UTR/Transaction IDs',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CASH_TXN'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Standardize cheque numbers, UTR/transaction IDs, and payment reference fields by removing leading/trailing spaces and splitting embedded description text into separate fields.',
 '"Chq# 000123 / HDFC" stored as a single mixed reference field',
 'Cheque Number = "000123"; Bank = "HDFC" stored in a separate bank reference field',
 'Clean, separated reference fields make matching bank statement lines to payments and receipts simpler and more reliable for automated reconciliation.',
 'TRANSFORMATION',
 '{"type": "payment_reference_normalization", "config": {"reference_fields": ["cheque_number", "utr_number", "transaction_id", "payment_reference"], "trim": true, "strip_prefix_patterns": ["Chq#", "CHQ", "UTR", "NEFT/", "RTGS/"], "split_composite_refs": true, "composite_delimiter_patterns": ["/", " - ", " | "], "preserve_original": true, "original_field_suffix": "_raw"}, "handbook_references": ["CASH-TXN-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 30, 1420, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "payment_reference", "cheque_number", "utr", "normalization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-TXN-002', 'Normalize Payment Methods to Standard List',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CASH_TXN'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Normalize all payment method values across legacy systems into a single standard list aligned with Oracle Fusion payment methods and payment formats.',
 '"Cheque", "Chq", "CHK" used inconsistently across OpCos',
 'Payment Method = "CHEQUE" (standardized to Fusion payment method code)',
 'Consistent payment method coding is essential for reporting, correct mapping to Fusion payment templates, and enforcing payment controls.',
 'TRANSFORMATION',
 '{"type": "payment_method_normalization", "config": {"method_map": {"CHEQUE": ["CHEQUE", "CHQ", "CHK", "CHECK", "Cheque"], "NEFT": ["NEFT", "NEFT/", "NEFT TRANSFER"], "RTGS": ["RTGS", "RTGS/", "RTGS TRANSFER"], "WIRE": ["WIRE", "WIRE TRANSFER", "TT", "TELEGRAPHIC TRANSFER"], "CARD": ["CARD", "CREDIT CARD", "DEBIT CARD", "CC", "DC"], "CASH": ["CASH", "CSH", "C"], "ACH": ["ACH", "EFT", "ELECTRONIC FUNDS TRANSFER"], "DD": ["DD", "DEMAND DRAFT", "DEMAND-DRAFT"]}, "default_if_unknown": "REVIEW_REQUIRED", "flag_unmapped": true}, "handbook_references": ["CASH-TXN-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 31, 1421, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "payment_method", "normalization", "fusion_alignment", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-TXN-003', 'Convert and Validate Transaction and Value Dates',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CASH_TXN'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Convert transaction date and value date to MM/DD/YYYY format and flag cases where the value date is significantly later than the transaction date (indicating delayed credits or unusual banking delays) for Treasury review.',
 'Txn Date = "2025-01-01"; Value Date = "2025-01-20" (19-day gap, no flag)',
 'Txn Date = "01/01/2025"; Value Date = "01/20/2025"; gap of 19 days flagged as "DELAYED_VALUE_DATE" for Treasury review',
 'Helps Treasury understand true cash availability, identifies unusual float or banking issues, and ensures correct cash positioning in Fusion.',
 'TRANSFORMATION',
 '{"type": "date_normalization_and_validation", "config": {"date_fields": ["transaction_date", "value_date"], "output_format": "MM/DD/YYYY", "input_formats": ["YYYY-MM-DD", "DD/MM/YYYY", "DD-MM-YYYY", "YYYYMMDD", "DD-MMM-YYYY"], "value_date_lag_threshold_days": 7, "flag_field": "value_date_flag", "flag_value": "DELAYED_VALUE_DATE", "notify": "treasury_review"}, "handbook_references": ["CASH-TXN-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 32, 1422, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "date_normalization", "value_date", "treasury", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Bank Statement Lines and Mapping to AR/AP/GL (CASH-BS-001 to CASH-BS-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'CASH-BS-001', 'Clean Bank Statement Line Descriptions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_STATEMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Clean up bank statement line descriptions by trimming leading/trailing spaces, removing repeated punctuation and double slashes, standardizing internal spacing — while preserving key identifiers such as cheque numbers, UTRs, and customer/supplier codes.',
 '" NEFT CR UTR 12345-12345-001 // CUSTOMER ABC " (with extra spaces and double slashes)',
 '"NEFT CR UTR 12345-12345-001 CUSTOMER ABC" (trimmed, single spaces, separators removed)',
 'Clean descriptions improve readability and make both automated and manual matching during reconciliation more reliable.',
 'TRANSFORMATION',
 '{"type": "bank_statement_description_cleaning", "config": {"trim": true, "remove_duplicate_punctuation": true, "collapse_whitespace": true, "remove_double_slashes": true, "preserve_patterns": ["UTR \\\\d{12,22}", "\\\\b[A-Z]{2}\\\\d{6,}\\\\b", "\\\\d{6,}-\\\\d{4,}-\\\\d{3,}"], "max_description_length": 240}, "handbook_references": ["CASH-BS-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 1430, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "bank_statement", "description_cleaning", "reconciliation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-BS-002', 'Standardize Debit/Credit Indicators and Amount Signs',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_STATEMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Standardize debit/credit indicators and amount sign conventions across all bank statement lines so that every line clearly and consistently shows whether it increases or decreases the bank account balance.',
 'Mix of DR/CR text flags, +/- prefix signs, and positive-only amounts with implicit direction',
 'All lines carry a normalized DC_FLAG = "DR" or "CR" plus a signed amount: debits negative, credits positive',
 'Inconsistent amount signs cause errors when analyzing cash movements, building reconciliation reports, or importing into Fusion Cash Management.',
 'TRANSFORMATION',
 '{"type": "debit_credit_normalization", "config": {"dc_indicator_field": "dc_flag", "amount_field": "line_amount", "normalized_dc_field": "dc_flag_normalized", "normalized_amount_field": "line_amount_signed", "dr_patterns": ["DR", "D", "DEBIT", "DB", "-"], "cr_patterns": ["CR", "C", "CREDIT", "CB", "+"], "sign_convention": {"CR": "positive", "DR": "negative"}, "flag_ambiguous": true}, "handbook_references": ["CASH-BS-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 1431, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "bank_statement", "debit_credit", "amount_sign", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-BS-003', 'Tag Statement Lines to AR Receipts or AP Payments',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_BANK_STATEMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Mark bank statement lines that clearly correspond to AR receipts or AP payments by matching normalized references (invoice numbers, receipt numbers, cheque numbers, UTR IDs, customer/supplier codes) and assigning a match type and confidence level.',
 'Bank line description: "SO-12345 Cust ABC" — unlinked, no match tag',
 'Line tagged as match_type = "AR_RECEIPT"; matched_reference = "SO-12345"; confidence = "HIGH"; matched_party = "Cust ABC"',
 'Pre-tagging statement lines enables partial or full auto-reconciliation in Fusion Cash Management, reducing manual effort significantly.',
 'VALIDATION',
 '{"type": "bank_statement_line_tagging", "config": {"reference_patterns": {"invoice_number": "\\\\b(INV|SO|PO|BILL)-?\\\\d{4,}\\\\b", "cheque_number": "\\\\bCHQ?\\\\s*\\\\d{4,}\\\\b", "utr": "\\\\bUTR\\\\s*[A-Z0-9]{12,22}\\\\b", "receipt_number": "\\\\bRCT-?\\\\d{4,}\\\\b"}, "match_types": ["AR_RECEIPT", "AP_PAYMENT", "BANK_CHARGE", "INTEREST", "UNKNOWN"], "confidence_levels": {"HIGH": 0.85, "MEDIUM": 0.65, "LOW": 0.40}, "flag_field": "auto_match_status", "store_confidence": true}, "handbook_references": ["CASH-BS-003"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 42, 1432, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "bank_statement", "auto_reconciliation", "ar_receipt", "ap_payment", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- E: Fraud Control and Audit Trail (CASH-CONTROL-001 to CASH-CONTROL-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'CASH-CONTROL-001', 'Mark Voided and Cancelled Instruments — Exclude from Active Load',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CASH_CONTROL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Ensure that voided, stopped, or cancelled cheques and payments from legacy systems are clearly marked with their void status and are excluded from the active payment load into Fusion, while being retained in history for audit purposes.',
 'Cheque 000123 is voided in legacy but has no void flag; included in the active extract',
 'Cheque 000123 is marked status = "VOIDED"; excluded from active Fusion payment load; retained as historical record with void reason and date',
 'Prevents accidental recreation of voided instruments in Fusion, eliminating the risk of duplicate or unauthorized payments after go-live.',
 'TRANSFORMATION',
 '{"type": "void_instrument_handling", "config": {"void_status_field": "payment_status", "void_indicators": ["VOID", "VOIDED", "STOPPED", "CANCELLED", "REVERSED", "STALE"], "exclude_from_load": true, "retain_as_history": true, "history_load_table": "cash_bank_void_history", "require_void_reason": true, "flag_missing_void_reason": true}, "handbook_references": ["CASH-CONTROL-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 50, 1440, true, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "void_instruments", "fraud_control", "exclusion", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'CASH-CONTROL-002', 'Flag High-Risk and Unusual Cash Transactions for Manual Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CASH_CONTROL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Identify and flag unusual cash transactions — very large values exceeding a threshold, suspicious round-figure amounts, back-dated entries, or transactions with minimal description — for separate Finance/Treasury manual review before loading or approving reconciliations.',
 'Cash withdrawal of 5,000,000 with description "misc" — no flag, no review',
 'Transaction flagged as risk_level = "HIGH_RISK"; reason = "Large Amount + Minimal Description"; routed to Finance/Treasury review queue',
 'Supports fraud risk management and strengthens controls during the sensitive cutover period when data is moving between systems.',
 'VALIDATION',
 '{"type": "high_risk_transaction_detection", "config": {"rules": [{"name": "large_amount", "condition": "abs(amount) > threshold", "threshold_field": "high_value_threshold", "default_threshold": 1000000, "risk_level": "HIGH_RISK"}, {"name": "round_figure", "condition": "amount % 100000 == 0 AND abs(amount) > 500000", "risk_level": "MEDIUM_RISK"}, {"name": "backdated_entry", "condition": "transaction_date < (cutover_date - back_date_tolerance_days)", "back_date_tolerance_days": 90, "risk_level": "MEDIUM_RISK"}, {"name": "minimal_description", "condition": "len(description) < 10 AND abs(amount) > 100000", "risk_level": "HIGH_RISK"}], "flag_field": "risk_flag", "risk_level_field": "risk_level", "review_queue": "treasury_review", "require_approval_before_load": false}, "handbook_references": ["CASH-CONTROL-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 51, 1441, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "fraud_control", "high_risk", "manual_review", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'CASH-CONTROL-003', 'Maintain Audit Trail for All Cash and Bank Normalization Decisions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CASH_CONTROL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK'),
 'Maintain a complete audit trail for all normalization decisions, adjustments, and manual overrides applied to cash and bank data, including who approved each adjustment, the timestamp, the reason, and a reference to any supporting document.',
 'Opening balance adjusted by 10,000 on HDFC account — no record of who approved or why',
 'Adjustment logged: amount = 10,000; account = "HDFC Main A/C 12345"; reason = "In-transit item per recon file REF-2025-001"; approved_by = "CFO"; approved_at = "2025-12-31T17:00:00Z"; supporting_doc = "RECON-HDFC-DEC2025.xlsx"',
 'Gives auditors and management confidence that every cash and bank data change is fully traceable, justified, and approved — critical for go-live sign-off and regulatory compliance.',
 'VALIDATION',
 '{"type": "audit_trail_enforcement", "config": {"audit_fields": ["adjustment_reason", "approved_by", "approved_at", "supporting_document_reference"], "require_all_fields": true, "flag_if_missing": true, "log_table": "cash_bank_audit_trail", "include_fields": ["record_id", "account_id", "field_changed", "old_value", "new_value", "changed_by", "changed_at", "approval_status", "supporting_doc"]}, "handbook_references": ["CASH-CONTROL-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 52, 1442, false, 'ACTIVE', '1.0', 'Treasury / Finance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CASH_BANK"]'::jsonb,
 '["cash_bank", "audit_trail", "governance", "compliance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Cash & Bank Rules (CASH-*)' AS module, COUNT(*) AS rule_count FROM rules WHERE rule_code LIKE 'CASH-%';
SELECT 'New categories' AS check_type, category_code, category_name FROM rule_categories WHERE category_code IN ('DC_OPENING_BALANCE', 'DC_CASH_TXN', 'DC_BANK_STATEMENT', 'DC_CASH_CONTROL') ORDER BY display_order;
SELECT 'New scope' AS check_type, scope_code, scope_name FROM rule_scopes WHERE scope_code = 'DC_CASH_BANK';
