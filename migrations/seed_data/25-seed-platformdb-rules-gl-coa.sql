-- ============================================================================
-- DataForge AI - GL / Chart of Accounts (COA) Rules
-- Module 15: GL / COA (73 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned GL/COA rules covering:
--   Segment formatting, length, natural account standardization,
--   Account type assignment, CVR validation, GL balance normalization,
--   COA mapping & lineage, reporting hierarchy, audit & compliance,
--   Ledger setup validation.
--
-- New categories introduced here (ON CONFLICT DO NOTHING):
--   DC_COA_SEGMENT      — COA Segment Formatting & Validation
--   DC_COA_ACCOUNT_TYPE  — Natural Account Type Assignment
--   DC_CVR              — Cross-Validation Rules
--   DC_GL_BALANCE       — GL Balance Normalization
--   DC_COA_MAPPING      — COA Mapping & Lineage
--   DC_GL_REPORTING     — Financial Reporting Structure
--   DC_GL_AUDIT         — GL Audit & Compliance
--   DC_GL_LEDGER        — Ledger Setup Validation
--
-- New scope introduced here (ON CONFLICT DO NOTHING):
--   DC_GL_COA           — GL / Chart of Accounts Data Cleaning
--
-- Idempotent: ON CONFLICT (rule_code) DO NOTHING on all rule INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: NEW RULE CATEGORIES (GL/COA specific)
-- ============================================================================

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_COA_SEGMENT', 'COA Segment Formatting & Validation', 'DASM',
     'Rules for cleaning, formatting, and validating COA segment values — whitespace removal, uppercase conversion, symbol stripping, dash normalization, length enforcement, and value set validation. Implements GL-COA-001 through GL-COA-012 handbook rules.',
     100, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_COA_ACCOUNT_TYPE', 'Natural Account Type Assignment', 'DASM',
     'Rules for assigning correct account types (Asset, Liability, Equity, Revenue, Expense), eliminating ambiguous accounts (Misc, Other, Unknown), and ensuring cross-OpCo consistency. Implements GL-COA-101 through GL-COA-111 handbook rules.',
     101, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_CVR', 'Cross-Validation Rules', 'DASM',
     'Rules for validating segment combinations against Oracle Fusion Cross-Validation Rules (CVRs), detecting conflicts across OpCos, and merging CVR definitions into a harmonized rule set. Implements GL-COA-201 through GL-COA-212 handbook rules.',
     102, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_GL_BALANCE', 'GL Balance Normalization', 'DASM',
     'Rules for verifying opening balances against subledger totals, converting currencies, standardizing period names to Fusion calendar, and eliminating suspense/offset accounts. Implements GL-BAL-001 through GL-BAL-022 handbook rules.',
     103, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_COA_MAPPING', 'COA Mapping & Lineage', 'DASM',
     'Rules for mapping legacy COA values to Fusion COA, maintaining mapping lineage, enforcing 1-to-1 mapping, and normalizing account descriptions. Implements GL-MAP-001 through GL-MAP-022 handbook rules.',
     104, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_GL_REPORTING', 'Financial Reporting Structure', 'DASM',
     'Rules for assigning natural accounts to reporting hierarchies (P&L, BS), validating parent-child relationships, and aligning OpCo hierarchies to corporate structure. Implements GL-RPT-001 through GL-RPT-012 handbook rules.',
     105, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_GL_AUDIT', 'GL Audit & Compliance', 'DASM',
     'Rules for maintaining audit trails on COA changes, detecting anomalies in debit/credit patterns, enforcing compliance with corporate finance policy, and tracking data lineage. Implements GL-AUD-001 through GL-AUD-822 handbook rules.',
     106, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_GL_LEDGER', 'Ledger Setup Validation', 'DASM',
     'Rules for validating ledger currency alignment, calendar/period mapping, and accounting method consistency across OpCos. Implements GL-LDG-701 through GL-LDG-721 handbook rules.',
     107, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: NEW RULE SCOPE (GL / COA)
-- ============================================================================

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_GL_COA', 'GL / Chart of Accounts Data Cleaning', 'GLOBAL', NULL,
     'Applied to GL and COA conversion data. Covers segment formatting, account type assignment, CVR validation, balance normalization, COA mapping, reporting hierarchy, audit trail, and ledger setup. Implements GL-COA, GL-BAL, GL-MAP, GL-RPT, GL-AUD, GL-LDG handbook rules.',
     true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- GL / COA RULES (Module 15 — 73 rules)
-- ============================================================================
-- Section A: Segment Formatting        (GL-COA-001 to GL-COA-004)   exec 1500-1503
-- Section B: Segment Length & Structure (GL-COA-010 to GL-COA-012)   exec 1510-1512
-- Section C: Natural Account Std       (GL-COA-020 to GL-COA-022)   exec 1520-1522
-- Section D: Account Type Assignment   (GL-COA-101 to GL-COA-103)   exec 1530-1532
-- Section E: Ambiguous Accounts        (GL-COA-110 to GL-COA-111)   exec 1540-1541
-- Section F: CVR Segment Combination   (GL-COA-201 to GL-COA-203)   exec 1550-1552
-- Section G: CVR Conflicts             (GL-COA-210 to GL-COA-212)   exec 1560-1562
-- Section H: Opening Balance           (GL-BAL-001 to GL-BAL-003)   exec 1570-1572
-- Section I: Currency & Ledger         (GL-BAL-010 to GL-BAL-012)   exec 1580-1582
-- Section J: Suspense & Offset         (GL-BAL-020 to GL-BAL-022)   exec 1590-1592
-- Section K: Standard COA Mapping      (GL-MAP-001 to GL-MAP-004)   exec 1600-1603
-- Section L: Mapping Lineage           (GL-MAP-010 to GL-MAP-012)   exec 1610-1612
-- Section M: Description Normalization (GL-MAP-020 to GL-MAP-022)   exec 1620-1622
-- Section N: Reporting Hierarchy       (GL-RPT-001 to GL-RPT-003)   exec 1630-1632
-- Section O: Parent-Child Hierarchy    (GL-RPT-010 to GL-RPT-012)   exec 1640-1642
-- Section P: Audit Trail (16.9)        (GL-AUD-001 to GL-AUD-003)   exec 1650-1652
-- Section Q: Anomaly Detection         (GL-AUD-010 to GL-AUD-012)   exec 1660-1662
-- Section R: Compliance (16.9)         (GL-AUD-020 to GL-AUD-022)   exec 1670-1672
-- Section S: Ledger Currency           (GL-LDG-701 to GL-LDG-703)   exec 1680-1682
-- Section T: Ledger Calendar           (GL-LDG-710 to GL-LDG-712)   exec 1690-1692
-- Section U: Ledger Method             (GL-LDG-720 to GL-LDG-721)   exec 1700-1701
-- Section V: Audit Trail (16.11)       (GL-AUD-801 to GL-AUD-804)   exec 1710-1713
-- Section W: Lineage Tracking          (GL-AUD-810 to GL-AUD-812)   exec 1720-1722
-- Section X: Compliance (16.11)        (GL-AUD-820 to GL-AUD-822)   exec 1730-1732
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Segment Formatting Rules (GL-COA-001 to GL-COA-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-COA-001', 'Remove Extra Spaces and Clean Formatting Across All COA Segments',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_SEGMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Remove extra spaces at the start, middle, or end of all COA segment values and clean up general formatting so that segments are consistently spaced and trimmed.',
 '" 100 - 200 " (leading/trailing spaces, inconsistent internal spacing)',
 '"100-200" (trimmed, single internal space around separators)',
 'Prevents upload errors and ensures consistency across all COA segments in Oracle Fusion.',
 'TRANSFORMATION',
 '{"type": "segment_whitespace_cleanup", "config": {"apply_to": "all_coa_segments", "trim": true, "collapse_whitespace": true, "normalize_separator_spacing": true, "separators": ["-", "_"]}, "handbook_references": ["GL-COA-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 10, 1500, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "segment_formatting", "whitespace", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-002', 'Convert All Segment Values to UPPERCASE',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_SEGMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Convert all COA segment values to uppercase to ensure consistent representation and reporting in Oracle Fusion.',
 '"expense_cc" (lowercase)',
 '"EXPENSE_CC" (uppercase)',
 'Oracle Fusion treats uppercase as best practice for segment values, ensuring consistent reporting and lookups.',
 'TRANSFORMATION',
 '{"type": "segment_uppercase", "config": {"apply_to": "all_coa_segments", "convert": "UPPER"}, "handbook_references": ["GL-COA-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 1501, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "segment_formatting", "uppercase", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-003', 'Remove Invalid Symbols from COA Segments',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_SEGMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Remove invalid symbols from COA segment values, preserving only alphanumeric characters and allowed separators (dash and underscore).',
 '"100*200#" (contains asterisk and hash)',
 '"100200" (invalid symbols removed)',
 'Ensures segment values meet Oracle Fusion standards and prevents FBDI import rejections.',
 'TRANSFORMATION',
 '{"type": "segment_symbol_cleanup", "config": {"apply_to": "all_coa_segments", "allowed_chars": "[A-Za-z0-9\\-_]", "remove_pattern": "[^A-Za-z0-9\\-_]", "preserve_separators": ["-", "_"]}, "handbook_references": ["GL-COA-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 1502, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "segment_formatting", "symbol_removal", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-004', 'Standardize Dash Formatting in COA Segments',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_SEGMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Collapse multiple consecutive dashes into a single dash to ensure predictable and clean segment patterns.',
 '"101---450" (multiple dashes)',
 '"101-450" (single dash)',
 'Makes segment patterns predictable and clean for consistent data loading and reporting.',
 'TRANSFORMATION',
 '{"type": "segment_dash_normalization", "config": {"apply_to": "all_coa_segments", "collapse_multiple_dashes": true, "pattern": "-{2,}", "replacement": "-"}, "handbook_references": ["GL-COA-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 1503, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "segment_formatting", "dash_normalization", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Segment Length & Structure Rules (GL-COA-010 to GL-COA-012)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-COA-010', 'Enforce Segment Length to Match Fusion Value Set',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_SEGMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Enforce all segment values to match the required length defined in the Fusion Value Set, padding with leading zeros or trimming as needed.',
 '"10" (too short for 3-character segment)',
 '"010" (padded to required length)',
 'Oracle Fusion rejects segment values that do not match the defined Value Set length.',
 'TRANSFORMATION',
 '{"type": "segment_length_enforcement", "config": {"validate_against_value_set": true, "pad_character": "0", "pad_side": "left", "trim_if_longer": true, "flag_if_trimmed": true}, "handbook_references": ["GL-COA-010"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 20, 1510, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "segment_length", "value_set", "padding", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-011', 'Validate Segment Values Against Value Set',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_SEGMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure all COA segment values exist in the corresponding Fusion Value Set. Flag values not found in the approved list for review.',
 'Cost Center "999" not in approved Value Set list',
 'Cost Center "999" flagged as INVALID_VALUE for finance review',
 'Prevents accounting failures caused by posting to non-existent segment values in Fusion.',
 'VALIDATION',
 '{"type": "value_set_validation", "config": {"validate_against": "fusion_value_set", "flag_invalid": true, "flag_field": "value_set_status", "flag_value": "INVALID_VALUE", "block_load_if_invalid": true}, "handbook_references": ["GL-COA-011"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 21, 1511, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "value_set", "validation", "blocking", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-012', 'Block Non-Numeric Values in Numeric-Only Segments',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_SEGMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Block non-numeric characters in segments that are defined as numeric-only in the Fusion Value Set configuration.',
 '"CC100A" (contains alpha character in numeric segment)',
 'Flagged as INVALID — blocked from load',
 'Avoids FBDI import failures caused by non-numeric characters in numeric segment fields.',
 'VALIDATION',
 '{"type": "numeric_segment_validation", "config": {"check_segment_type": "numeric", "pattern": "^[0-9]+$", "flag_invalid": true, "block_load": true}, "handbook_references": ["GL-COA-012"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 22, 1512, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "numeric_validation", "segment_type", "blocking", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Natural Account Standardization (GL-COA-020 to GL-COA-022)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-COA-020', 'Assign Standard Account Type to Natural Accounts',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_ACCOUNT_TYPE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Assign each natural account a standard account type classification: Asset, Liability, Equity, Revenue, or Expense, based on the Fusion COA design.',
 '"500100" with no account type classification',
 '"500100" classified as Revenue',
 'Ensures correct financial reporting with proper Balance Sheet and P&L categorization.',
 'TRANSFORMATION',
 '{"type": "account_type_assignment", "config": {"account_types": ["ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE"], "assignment_source": "fusion_coa_design", "flag_unassigned": true, "require_assignment": true}, "handbook_references": ["GL-COA-020"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 30, 1520, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "account_type", "classification", "natural_account", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-021', 'Correct Inconsistent Account Naming Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_ACCOUNT_TYPE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Correct inconsistent natural account naming across OpCos by standardizing to the approved Fusion naming convention (uppercase).',
 '"raw materials expense" (lowercase, inconsistent across OpCos)',
 '"RAW MATERIALS EXPENSE" (standardized uppercase)',
 'Provides clarity across departments and ensures consistent account names for reporting and consolidation.',
 'TRANSFORMATION',
 '{"type": "account_name_standardization", "config": {"convert": "UPPER", "trim": true, "collapse_whitespace": true, "validate_against_approved_list": true}, "handbook_references": ["GL-COA-021"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 31, 1521, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "account_naming", "standardization", "uppercase", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-022', 'Remove Ambiguous Accounts Unless Approved',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_ACCOUNT_TYPE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Flag and remove accounts labeled "Other", "Misc", "Undefined", or similar vague names unless explicitly approved by Finance for retention.',
 '"999999 - Misc" (ambiguous catch-all account)',
 'Reclassified to proper Fusion natural account or flagged for Finance review',
 'Prevents creation of poor accounting practices and eliminates vague bucket accounts in the Fusion COA.',
 'VALIDATION',
 '{"type": "ambiguous_account_detection", "config": {"flag_patterns": ["misc", "other", "undefined", "unknown", "suspense", "temp", "various"], "case_insensitive": true, "action": "FLAG_FOR_REVIEW", "require_approval_to_keep": true}, "handbook_references": ["GL-COA-022"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 32, 1522, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ambiguous_accounts", "reclassification", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Account Type Assignment Rules (GL-COA-101 to GL-COA-103)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-COA-101', 'Assign Each Natural Account to Correct Account Type',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_ACCOUNT_TYPE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Assign each natural account to the correct account type (Asset, Liability, Equity, Revenue, Expense) as defined in the Fusion COA design, ensuring proper Balance Sheet and P&L reporting.',
 '"500100 - Sales Revenue" with no formal account type assignment',
 '"500100 - Sales Revenue" → Account Type = Revenue',
 'Required for proper Balance Sheet and P&L reporting in Oracle Fusion.',
 'TRANSFORMATION',
 '{"type": "formal_account_type_assignment", "config": {"account_types": ["ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE"], "source": "fusion_coa_master", "validate_against_range": true, "asset_range": ["100000", "199999"], "liability_range": ["200000", "299999"], "equity_range": ["300000", "399999"], "revenue_range": ["400000", "599999"], "expense_range": ["600000", "999999"]}, "handbook_references": ["GL-COA-101"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 1530, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "account_type", "assignment", "balance_sheet", "pnl", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-102', 'Block Invalid Account Type Classifications',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_ACCOUNT_TYPE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Block and flag accounts where the account type does not match the expected classification (e.g., an expense account marked as a liability).',
 '"610000 - Salaries" marked as Liability (incorrect)',
 '"610000 - Salaries" corrected to Expense; discrepancy flagged',
 'Prevents reporting errors from misclassified accounts flowing into Fusion financial statements.',
 'VALIDATION',
 '{"type": "account_type_validation", "config": {"cross_check": true, "flag_mismatches": true, "auto_correct_from_range": true, "require_review_if_corrected": true}, "handbook_references": ["GL-COA-102"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 1531, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "account_type", "validation", "misclassification", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-103', 'Ensure Consistent Account Type Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_ACCOUNT_TYPE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure the same natural account number is classified with the same account type across all OpCos, flagging and correcting any cross-OpCo inconsistencies.',
 'ATS: "500100" = Revenue; C&J: "500100" = Expense (inconsistent)',
 'Both OpCos: "500100" = Revenue (standardized to corporate definition)',
 'Ensures standardized reporting across all businesses and prevents consolidation errors.',
 'VALIDATION',
 '{"type": "cross_opco_account_type_consistency", "config": {"compare_across_opcos": true, "resolve_to": "corporate_master", "flag_inconsistencies": true, "require_finance_approval": true}, "handbook_references": ["GL-COA-103"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 42, 1532, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "account_type", "cross_opco", "consistency", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- E: Elimination of Ambiguous Accounts (GL-COA-110 to GL-COA-111)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-COA-110', 'Flag Accounts Labeled Other, Misc, Undefined, Unknown',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_ACCOUNT_TYPE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Identify and flag accounts with vague or ambiguous labels such as "Other", "Misc", "Undefined", or "Unknown" for Finance review and reclassification.',
 '"999000 - Misc Expense" (vague catch-all account)',
 'Flagged for Finance review; must be reclassified or documented as approved exception',
 'Creates transparency and removes vague buckets that obscure true financial reporting.',
 'VALIDATION',
 '{"type": "ambiguous_account_flagging", "config": {"patterns": ["Other", "Misc", "Undefined", "Unknown", "Suspense", "Temp", "General", "Various"], "case_insensitive": true, "flag_field": "ambiguous_flag", "flag_value": "REQUIRES_RECLASSIFICATION", "block_load": false}, "handbook_references": ["GL-COA-110"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 50, 1540, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ambiguous_accounts", "flagging", "reclassification", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-111', 'Replace Temporary Accounts with Fusion Natural Accounts',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_ACCOUNT_TYPE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Replace temporary or placeholder accounts from legacy systems with properly defined Fusion natural accounts based on the approved COA mapping.',
 '"TEMP-ACC-500" (legacy temporary account)',
 'Mapped to proper Fusion natural account per approved COA mapping',
 'Prevents posting into junk or temporary accounts in the Fusion production environment.',
 'TRANSFORMATION',
 '{"type": "temp_account_replacement", "config": {"temp_patterns": ["TEMP", "TMP", "PLACEHOLDER", "LEGACY", "OLD-", "MIGR-"], "case_insensitive": true, "require_mapping": true, "flag_if_unmapped": true, "block_unmapped": true}, "handbook_references": ["GL-COA-111"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 51, 1541, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "temp_accounts", "replacement", "mapping", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- F: CVR Segment Combination Rules (GL-COA-201 to GL-COA-203)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-COA-201', 'Block COA Combinations That Violate Cross-Validation Rules',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CVR'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate all COA segment combinations against the Fusion Cross-Validation Rules (CVR) and block combinations that are not permitted.',
 'Company "ATS" combined with Cost Center "999" (blocked by CVR)',
 'Combination rejected; flagged as CVR_VIOLATION for correction',
 'Prevents bad accounting entries that would be rejected by Fusion during journal import.',
 'VALIDATION',
 '{"type": "cvr_validation", "config": {"validate_against": "fusion_cvr_rules", "block_invalid_combinations": true, "flag_field": "cvr_status", "flag_value": "CVR_VIOLATION", "include_rule_reference": true}, "handbook_references": ["GL-COA-201"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 60, 1550, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "cvr", "cross_validation", "segment_combination", "blocking", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-202', 'Allow Rare But Valid Combinations with Pre-Approval',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CVR'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'For segment combinations that are technically valid but rarely used, require explicit pre-approval documentation before allowing them through the CVR check.',
 'Audit Cost Center combined with Corporate Company segment (unusual but valid)',
 'Combination allowed with documented pre-approval reference',
 'Reduces false rejections while maintaining proper controls over unusual segment combinations.',
 'VALIDATION',
 '{"type": "cvr_exception_approval", "config": {"exception_handling": true, "require_approval_document": true, "approval_fields": ["approved_by", "approval_date", "approval_reference"], "auto_approve_common": true}, "handbook_references": ["GL-COA-202"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 61, 1551, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "cvr", "exception_handling", "approval", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-203', 'Standardize CVR Rules Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CVR'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure Cross-Validation Rules are applied consistently across all OpCos, resolving cases where a combination is allowed in one OpCo but blocked in another.',
 'Cost Center "120" allowed in ATS but blocked in EB (inconsistent CVR)',
 'Harmonized CVR applied: CC "120" consistently allowed or blocked across all OpCos',
 'Ensures consistent group-level accounting controls and prevents OpCo-specific exceptions from causing consolidation issues.',
 'VALIDATION',
 '{"type": "cvr_cross_opco_standardization", "config": {"compare_cvr_across_opcos": true, "resolve_to": "group_standard", "flag_inconsistencies": true, "require_finance_decision": true}, "handbook_references": ["GL-COA-203"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 62, 1552, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "cvr", "cross_opco", "standardization", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- G: Duplicate or Conflicting CVR Rules (GL-COA-210 to GL-COA-212)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-COA-210', 'Detect Conflicting CVR Definitions Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CVR'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Detect and report cases where CVR definitions from different OpCos conflict with each other — where the same segment combination is explicitly allowed by one CVR and blocked by another.',
 'OpCo A CVR allows Company-CC "ATS-120"; OpCo B CVR blocks "ATS-120"',
 'Conflict detected and reported for Finance resolution',
 'Ensures COA consistency and avoids duplicate exceptions that would cause journal import failures.',
 'VALIDATION',
 '{"type": "cvr_conflict_detection", "config": {"compare_mode": "cross_opco", "detect_allow_vs_block": true, "report_conflicts": true, "flag_field": "cvr_conflict_flag"}, "handbook_references": ["GL-COA-210"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 63, 1560, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "cvr", "conflict_detection", "cross_opco", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-211', 'Resolve Cost Center vs Natural Account Permission Overlaps',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CVR'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Resolve overlapping CVR rules where cost center permissions conflict with natural account permissions, ensuring no wrong accounts are used with wrong segments.',
 'CVR allows CC "100" for Expense accounts; another CVR allows CC "100" for all account types (overlap)',
 'Overlap resolved: CC "100" restricted to Expense and Revenue only per harmonized rule',
 'Prevents wrong accounts being used with wrong segments, ensuring financial data integrity.',
 'VALIDATION',
 '{"type": "cvr_overlap_resolution", "config": {"detect_overlaps": true, "overlap_dimensions": ["cost_center", "natural_account"], "resolution_strategy": "most_restrictive", "require_approval": true}, "handbook_references": ["GL-COA-211"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 64, 1561, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "cvr", "overlap_resolution", "cost_center", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-COA-212', 'Merge CVRs into Harmonized Fusion-Friendly Rule Set',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CVR'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Merge all OpCo-specific CVR definitions into a single harmonized rule set that is compatible with Oracle Fusion and covers all valid segment combinations for the unified COA.',
 'Eight separate OpCo CVR files with different formats and overlapping rules',
 'Single harmonized CVR definition file ready for Fusion import',
 'Required to avoid Go-Live import errors and ensures all segment combinations are properly controlled.',
 'TRANSFORMATION',
 '{"type": "cvr_harmonization", "config": {"merge_strategy": "union_with_conflict_resolution", "output_format": "fusion_cvr_template", "validate_merged_set": true, "document_exceptions": true}, "handbook_references": ["GL-COA-212"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 65, 1562, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "cvr", "harmonization", "merge", "fusion_import", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- H: Opening Balance Verification (GL-BAL-001 to GL-BAL-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-BAL-001', 'Compare GL Balances with Subledger Totals',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Compare GL balances with subledger totals (AR, AP, Inventory, Fixed Assets) to identify and document any discrepancies before migration.',
 'GL Inventory balance does not match Item Valuation subledger total',
 'Discrepancy identified: GL = 1,200,000; Subledger = 1,195,000; Difference = 5,000 documented',
 'Prevents mismatched balances at go-live that would require post-migration adjustments.',
 'VALIDATION',
 '{"type": "gl_subledger_reconciliation", "config": {"subledgers": ["AR", "AP", "INVENTORY", "FIXED_ASSETS", "PAYROLL"], "compare_fields": ["gl_balance", "subledger_total"], "tolerance_amount": 100, "flag_field": "recon_status", "document_differences": true}, "handbook_references": ["GL-BAL-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 70, 1570, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "gl_balance", "subledger", "reconciliation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-BAL-002', 'Flag Discrepancies Exceeding Materiality Thresholds',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Flag GL-to-subledger discrepancies that exceed defined materiality thresholds for Finance investigation and resolution.',
 'Difference of $500 between GL and subledger (exceeds $200 threshold)',
 'Flagged as MATERIAL_DISCREPANCY requiring Finance resolution before migration',
 'Ensures financial correctness and prevents material misstatements in the opening Fusion balances.',
 'VALIDATION',
 '{"type": "materiality_threshold_check", "config": {"default_threshold": 200, "threshold_currency": "local", "flag_field": "materiality_flag", "flag_value": "MATERIAL_DISCREPANCY", "require_resolution": true}, "handbook_references": ["GL-BAL-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 71, 1571, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "gl_balance", "materiality", "threshold", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-BAL-003', 'Reconcile Suspense Accounts Before Upload',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure all suspense account balances are broken down into their correct constituent accounts before uploading to Fusion.',
 'Suspense account balance = 250,000 with no breakdown',
 'Suspense cleared: 150,000 to Travel Expense, 100,000 to Office Supplies; suspense balance = 0',
 'Avoids unexplained balances in Fusion and ensures all financial positions are properly classified.',
 'VALIDATION',
 '{"type": "suspense_reconciliation", "config": {"suspense_account_patterns": ["99999", "SUSPENSE", "SUSP"], "require_zero_balance": true, "require_reclassification": true, "flag_if_nonzero": true, "block_load_if_nonzero": true}, "handbook_references": ["GL-BAL-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 72, 1572, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "suspense", "reconciliation", "reclassification", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- I: Currency & Ledger Normalization (GL-BAL-010 to GL-BAL-012)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-BAL-010', 'Convert Balances to Fusion Ledger Functional Currency',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Convert all GL balances to the functional currency of the target Fusion ledger using approved FX rates.',
 'Balance in USD but target Fusion ledger uses CAD',
 'Balance converted from USD to CAD using approved corporate FX rate',
 'Ensures ledger consistency and prevents incorrect trial balances from currency mismatches.',
 'TRANSFORMATION',
 '{"type": "currency_conversion", "config": {"source_currency_field": "original_currency", "target_currency_source": "fusion_ledger", "fx_rate_source": "corporate_fx_table", "conversion_date_field": "balance_date", "store_original_amount": true, "original_amount_field": "original_currency_amount"}, "handbook_references": ["GL-BAL-010"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 73, 1580, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "currency_conversion", "fx_rate", "ledger", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-BAL-011', 'Standardize Period Names to Fusion Calendar',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Convert legacy period names and date formats to the standard Fusion accounting calendar format (e.g., "JAN-25").',
 '"2025-01" (legacy format)',
 '"JAN-25" (Fusion calendar format)',
 'Prevents Fusion period mapping errors and ensures GL data loads into the correct accounting period.',
 'TRANSFORMATION',
 '{"type": "period_name_standardization", "config": {"input_formats": ["YYYY-MM", "YYYY-P##", "MMM-YYYY", "MM/YYYY"], "output_format": "MMM-YY", "validate_against_fusion_calendar": true, "flag_invalid_periods": true}, "handbook_references": ["GL-BAL-011"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 74, 1581, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "period_name", "calendar", "standardization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-BAL-012', 'Validate Opening Period Is Open in Fusion',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate that the target accounting period for opening balance upload is open in Fusion and can accept journal entries.',
 'Attempting to post opening balance to a closed period',
 'Period validated as OPEN; or flagged as CLOSED_PERIOD requiring period admin action',
 'Eliminates FBDI load failures caused by posting to closed accounting periods.',
 'VALIDATION',
 '{"type": "period_status_validation", "config": {"validate_period_status": true, "required_status": "OPEN", "flag_field": "period_status_flag", "flag_value": "CLOSED_PERIOD", "block_load_if_closed": true}, "handbook_references": ["GL-BAL-012"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 75, 1582, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "period_validation", "open_period", "fbdi", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- J: Suspense & Offset Normalization (GL-BAL-020 to GL-BAL-022)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-BAL-020', 'Identify and Eliminate Suspense Accounts',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Identify all suspense accounts in legacy data and ensure their balances are reclassified to proper Fusion natural accounts before migration.',
 'Suspense account "99999" with active balance',
 'Balance reclassified to proper Fusion accounts; suspense eliminated',
 'Eliminates audit exceptions and ensures clean opening positions in Fusion.',
 'VALIDATION',
 '{"type": "suspense_elimination", "config": {"suspense_patterns": ["99999", "SUSP", "SUSPENSE"], "require_reclassification": true, "target_zero_balance": true, "document_reclassifications": true}, "handbook_references": ["GL-BAL-020"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 76, 1590, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "suspense", "elimination", "reclassification", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-BAL-021', 'Replace Offset Accounts with Fusion Natural Accounts',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Replace legacy "offset" or "contra" temporary accounts with properly defined Fusion natural accounts.',
 '"Offset-Temp" account used as a balancing entry in legacy',
 'Replaced with proper Fusion natural account per COA mapping',
 'Ensures transparency in financial reporting and eliminates legacy workaround accounts.',
 'TRANSFORMATION',
 '{"type": "offset_account_replacement", "config": {"offset_patterns": ["OFFSET", "CONTRA", "TEMP-BAL", "CLEARING"], "case_insensitive": true, "require_mapping": true, "flag_unmapped": true}, "handbook_references": ["GL-BAL-021"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 77, 1591, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "offset_accounts", "replacement", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-BAL-022', 'Ensure Debits and Credits Reconcile at Segment Level',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_BALANCE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate that total debits equal total credits at the segment level for each cost center, ensuring a balanced trial balance upload.',
 'Cost Center "100" has DR total that does not equal CR total',
 'Imbalance flagged; must be corrected before Fusion upload',
 'Required for correct trial balance upload — Fusion rejects unbalanced journal entries.',
 'VALIDATION',
 '{"type": "segment_balance_validation", "config": {"balance_dimensions": ["cost_center", "company", "natural_account"], "require_dr_eq_cr": true, "tolerance": 0.01, "flag_field": "balance_status", "flag_value": "UNBALANCED", "block_if_unbalanced": true}, "handbook_references": ["GL-BAL-022"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 78, 1592, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "trial_balance", "debit_credit", "reconciliation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- K: Standard COA Mapping Rules (GL-MAP-001 to GL-MAP-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-MAP-001', 'Map Every Legacy COA Value to a Valid Fusion COA Value',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure every legacy COA value from every OpCo is mapped to a valid Fusion COA value. Flag unmapped values as errors.',
 '"ATS_EXP5001" (legacy OpCo-specific account code)',
 '"510100 - Raw Materials Expense" (mapped to Fusion COA)',
 'Ensures no unassigned or unknown accounts exist in the Fusion COA after migration.',
 'TRANSFORMATION',
 '{"type": "legacy_to_fusion_mapping", "config": {"require_complete_mapping": true, "mapping_source": "coa_mapping_table", "flag_unmapped": true, "flag_field": "mapping_status", "flag_value": "UNMAPPED", "block_if_unmapped": true}, "handbook_references": ["GL-MAP-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 80, 1600, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "coa_mapping", "legacy_to_fusion", "blocking", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-MAP-002', 'Prefer One-to-One Mapping Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Enforce 1-to-1 mapping as the preferred pattern — each OpCo legacy account should map to exactly one Fusion account. Flag many-to-one mappings for review.',
 'All OpCos map their "Sales Revenue" accounts to the same single Fusion account',
 'Confirmed: 1-to-1 mapping maintained across OpCos',
 'Provides uniform reporting and simplifies consolidation and financial analysis.',
 'VALIDATION',
 '{"type": "mapping_cardinality_check", "config": {"preferred": "one_to_one", "flag_many_to_one": true, "flag_field": "mapping_cardinality", "require_documentation_for_exceptions": true}, "handbook_references": ["GL-MAP-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 81, 1601, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "coa_mapping", "one_to_one", "cardinality", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-MAP-003', 'Allow One-to-Many Mapping Only with Documentation',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Allow 1-to-many mapping (multiple legacy accounts merging into one Fusion account) only when documented with a clear business justification.',
 '3 legacy "Office Expense" accounts from different OpCos → 1 Fusion "Office Expense"',
 'Mapping approved with documented justification; lineage preserved',
 'Avoids excessive fragmentation while maintaining transparency about consolidated accounts.',
 'VALIDATION',
 '{"type": "one_to_many_mapping_control", "config": {"allow_one_to_many": true, "require_justification": true, "justification_field": "mapping_justification", "flag_if_undocumented": true}, "handbook_references": ["GL-MAP-003"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 82, 1602, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "coa_mapping", "one_to_many", "documentation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-MAP-004', 'Block Many-to-Many Mapping',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Block many-to-many mappings where multiple legacy accounts map to multiple Fusion accounts, as this creates untraceable relationships.',
 'Multiple legacy accounts mapping to multiple Fusion accounts (many-to-many)',
 'Mapping rejected; must be restructured as 1-to-1 or documented 1-to-many',
 'Many-to-many mappings cause inconsistent reporting and make audit trails impossible.',
 'VALIDATION',
 '{"type": "many_to_many_block", "config": {"detect_many_to_many": true, "block": true, "flag_field": "mapping_error", "flag_value": "MANY_TO_MANY_BLOCKED"}, "handbook_references": ["GL-MAP-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 83, 1603, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "coa_mapping", "many_to_many", "blocking", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- L: Mapping Lineage & Traceability (GL-MAP-010 to GL-MAP-012)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-MAP-010', 'Maintain Mapping History Log',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Maintain a complete mapping history log showing legacy value, Fusion value, mapping date, mapped by, and any changes to the mapping over time.',
 'Legacy "ATS_5001" mapped to Fusion "510100" with no history trail',
 'Full mapping log: legacy = "ATS_5001"; fusion = "510100"; mapped_by = "Finance Team"; date = "2025-12-01"; version = 1',
 'Supports audit and regulatory compliance by providing full traceability of all COA mapping decisions.',
 'VALIDATION',
 '{"type": "mapping_history_log", "config": {"log_fields": ["legacy_value", "fusion_value", "mapped_by", "mapping_date", "version", "change_reason"], "track_changes": true, "immutable_log": true}, "handbook_references": ["GL-MAP-010"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 84, 1610, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "mapping_lineage", "history_log", "audit_trail", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-MAP-011', 'Show Detailed Diff Reports Before Finalizing Mapping',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Generate and present detailed diff reports to OpCo Finance teams showing all proposed mapping changes before finalizing, allowing review and sign-off.',
 'Mapping changes applied without OpCo visibility or approval',
 'Diff report generated and distributed to each OpCo Finance team for review and sign-off',
 'Ensures OpCo Finance teams approve all COA mappings, reducing post-migration disputes.',
 'VALIDATION',
 '{"type": "mapping_diff_report", "config": {"generate_diff": true, "diff_format": "html_report", "require_opco_signoff": true, "signoff_fields": ["approved_by", "approval_date", "opco_code"]}, "handbook_references": ["GL-MAP-011"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 85, 1611, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "mapping_lineage", "diff_report", "opco_approval", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-MAP-012', 'Document Exceptions Where Mapping Cannot Be Automated',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Document all cases where legacy-to-Fusion mapping cannot be automated and requires manual intervention or Finance judgment.',
 'Complex legacy account with no clear Fusion equivalent — no documentation',
 'Exception documented: legacy = "ATS_SPECIAL_9999"; reason = "No Fusion equivalent"; action = "Manual mapping by Finance"; target_date = "2025-12-15"',
 'Ensures transparency about manual mapping decisions and prevents silent data loss.',
 'VALIDATION',
 '{"type": "mapping_exception_documentation", "config": {"require_exception_fields": ["legacy_value", "exception_reason", "manual_action", "responsible_team", "target_resolution_date"], "flag_undocumented": true}, "handbook_references": ["GL-MAP-012"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 86, 1612, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "mapping_lineage", "exceptions", "documentation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- M: Description Field Normalization (GL-MAP-020 to GL-MAP-022)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-MAP-020', 'Standardize Account Descriptions to Title Case',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Convert all natural account descriptions to Title Case for consistent presentation across reports and modules.',
 '"raw materials expense" (all lowercase)',
 '"Raw Materials Expense" (Title Case)',
 'Provides consistency across modules and makes financial reports more professional and readable.',
 'TRANSFORMATION',
 '{"type": "description_title_case", "config": {"apply_to": "account_description", "case": "TITLE", "preserve_acronyms": ["GL", "AP", "AR", "FA", "WIP", "COGS", "FX"]}, "handbook_references": ["GL-MAP-020"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 87, 1620, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "description", "title_case", "standardization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-MAP-021', 'Remove OpCo-Specific Abbreviations from Descriptions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Remove OpCo-specific abbreviations and prefixes from account descriptions, replacing them with full standard names.',
 '"RM EXP - ATS" (OpCo-specific abbreviation)',
 '"Raw Materials Expense" (full standard name)',
 'Makes the COA global and universal rather than OpCo-specific, supporting group-level reporting.',
 'TRANSFORMATION',
 '{"type": "opco_abbreviation_removal", "config": {"opco_patterns": ["ATS", "C&J", "EB", "GRH", "TBS"], "remove_opco_prefix": true, "expand_abbreviations": true, "abbreviation_map": {"RM": "Raw Materials", "EXP": "Expense", "REV": "Revenue", "DEPR": "Depreciation", "ACCR": "Accrual"}}, "handbook_references": ["GL-MAP-021"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 88, 1621, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "description", "abbreviation_removal", "opco_specific", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-MAP-022', 'Enforce Max-Length and Remove Trailing Spaces from Descriptions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_COA_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Enforce maximum description length and remove trailing spaces to prevent Fusion import errors.',
 '"Office Supplies / Admin " (trailing space)',
 '"Office Supplies / Admin" (trimmed, within max length)',
 'Prevents Fusion import errors caused by oversized or poorly formatted description fields.',
 'TRANSFORMATION',
 '{"type": "description_length_enforcement", "config": {"max_length": 240, "trim": true, "truncate_if_longer": true, "flag_if_truncated": true}, "handbook_references": ["GL-MAP-022"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 89, 1622, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "description", "max_length", "trimming", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- N: Reporting Hierarchy Assignment (GL-RPT-001 to GL-RPT-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-RPT-001', 'Assign Every Natural Account to a Reporting Hierarchy',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_REPORTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Assign every natural account to the appropriate reporting hierarchy — either P&L (Income Statement) or Balance Sheet — as required for Fusion Financial Reporting.',
 '"510100 - Raw Materials" with no reporting hierarchy assignment',
 '"510100 - Raw Materials" assigned to P&L hierarchy',
 'Required for generating financial statements in Oracle Fusion Financial Reporting Studio.',
 'TRANSFORMATION',
 '{"type": "reporting_hierarchy_assignment", "config": {"hierarchies": ["PNL", "BALANCE_SHEET"], "assignment_source": "account_type", "asset_liability_equity": "BALANCE_SHEET", "revenue_expense": "PNL", "flag_unassigned": true, "require_assignment": true}, "handbook_references": ["GL-RPT-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 90, 1630, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "reporting_hierarchy", "pnl", "balance_sheet", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-RPT-002', 'Block Accounts Without Reporting Category',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_REPORTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Block any natural account that does not have an assigned reporting category from being loaded into Fusion.',
 'Account with no reporting category assignment',
 'Account flagged as MISSING_REPORTING_CATEGORY; blocked from load',
 'Prevents missing lines in financial reports and ensures complete reporting coverage.',
 'VALIDATION',
 '{"type": "reporting_category_check", "config": {"require_category": true, "flag_field": "reporting_status", "flag_value": "MISSING_REPORTING_CATEGORY", "block_load": true}, "handbook_references": ["GL-RPT-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 91, 1631, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "reporting_category", "blocking", "completeness", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-RPT-003', 'Align All OpCo Hierarchies to Corporate Reporting Structure',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_REPORTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure all OpCo reporting hierarchies align to the corporate reporting structure for consistent consolidated financial statements.',
 'ATS "Expense Group A" differs from EB "Expense Group A" in hierarchy placement',
 'Both aligned to corporate standard hierarchy definition',
 'Ensures harmonized consolidated statements across all OpCos.',
 'VALIDATION',
 '{"type": "hierarchy_alignment", "config": {"reference": "corporate_hierarchy", "compare_across_opcos": true, "flag_misalignments": true, "require_resolution": true}, "handbook_references": ["GL-RPT-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 92, 1632, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "hierarchy_alignment", "corporate_structure", "consolidation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- O: Parent-Child Hierarchy Rules (GL-RPT-010 to GL-RPT-012)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-RPT-010', 'Each Parent Node Must Have at Least One Valid Child',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_REPORTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate that every parent node in the reporting hierarchy has at least one valid child account assigned.',
 '"Expense - Travel" parent node with no child accounts',
 '"Expense - Travel" → Child: "Travel - Domestic", "Travel - International"',
 'Prevents hierarchy gaps that would cause incomplete financial reports.',
 'VALIDATION',
 '{"type": "parent_child_completeness", "config": {"require_min_children": 1, "flag_empty_parents": true, "flag_field": "hierarchy_status", "flag_value": "EMPTY_PARENT_NODE"}, "handbook_references": ["GL-RPT-010"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 93, 1640, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "parent_child", "hierarchy", "completeness", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-RPT-011', 'No Natural Account Without Parent Rollup',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_REPORTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure no natural account exists as an orphan without a parent rollup assignment in the reporting hierarchy.',
 '"620500 - Utilities" with no parent rollup assignment',
 '"620500 - Utilities" assigned under parent "Opex Utilities"',
 'Ensures complete reporting hierarchy sets for accurate financial consolidation.',
 'VALIDATION',
 '{"type": "orphan_account_detection", "config": {"detect_orphans": true, "flag_field": "hierarchy_status", "flag_value": "ORPHAN_ACCOUNT", "require_parent_assignment": true}, "handbook_references": ["GL-RPT-011"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 94, 1641, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "orphan_accounts", "parent_rollup", "hierarchy", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-RPT-012', 'Normalize Hierarchy Names and Sequence Numbering',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_REPORTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Normalize hierarchy node names and sequence numbering to ensure structured, predictable reporting output.',
 'Inconsistent numbering: "2000 - Liabilities" before "1000 - Current Assets"',
 '"1000 - Current Assets" before "2000 - Liabilities" (correct sequence)',
 'Supports structured financial reports with logical ordering of account groups.',
 'TRANSFORMATION',
 '{"type": "hierarchy_sequence_normalization", "config": {"normalize_names": true, "enforce_sequence_order": true, "name_format": "TITLE_CASE", "sequence_field": "display_order"}, "handbook_references": ["GL-RPT-012"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 95, 1642, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "hierarchy_sequence", "naming", "ordering", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- P: Audit Trail Rules - Section 16.9.1 (GL-AUD-001 to GL-AUD-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-AUD-001', 'Record Who, When, and What for Every COA Mapping Change',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure every COA mapping change records who made it, when it was made, and exactly what was changed — supporting SOX compliance.',
 'COA mapping changed with no audit record',
 'Change logged: user = "finance_admin"; timestamp = "2025-12-01T10:30:00Z"; field = "fusion_account"; old = "510100"; new = "510200"',
 'Supports SOX compliance and provides full auditability of all COA changes.',
 'VALIDATION',
 '{"type": "audit_trail_enforcement", "config": {"audit_fields": ["changed_by", "changed_at", "field_changed", "old_value", "new_value"], "require_all_fields": true, "immutable_log": true}, "handbook_references": ["GL-AUD-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 100, 1650, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "audit_trail", "sox_compliance", "change_tracking", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-002', 'All Rejects Must Include Meaningful Reason',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure all rejected COA records include a meaningful, human-readable reason explaining why they were rejected.',
 'Record rejected with no explanation',
 'Record rejected: reason = "Natural account 999999 not in Fusion Value Set; requires Finance reclassification"',
 'Prevents silent failures and enables efficient resolution of data quality issues.',
 'VALIDATION',
 '{"type": "reject_reason_enforcement", "config": {"require_reason": true, "min_reason_length": 20, "flag_if_missing": true}, "handbook_references": ["GL-AUD-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 101, 1651, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "audit_trail", "reject_reason", "data_quality", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-003', 'Store Original Source Values for Reproducibility',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Store the original source values before any transformation so that all changes can be traced back and reproduced if needed.',
 'Original legacy value overwritten with no backup',
 'Original value preserved: original_account = "ATS_5001"; transformed_account = "510100"',
 'Full auditability — allows any transformation to be verified or reversed.',
 'VALIDATION',
 '{"type": "source_value_preservation", "config": {"preserve_original": true, "original_field_suffix": "_original", "store_transformation_log": true}, "handbook_references": ["GL-AUD-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 102, 1652, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "audit_trail", "source_preservation", "reproducibility", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- Q: Anomaly Detection Rules (GL-AUD-010 to GL-AUD-012)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-AUD-010', 'Detect Unusual Debit/Credit Patterns',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Detect accounts showing unusual debit/credit patterns that may indicate accounting errors or misuse — such as an asset account with a constant credit balance.',
 'Asset account showing constant credit balance (unusual)',
 'Flagged as UNUSUAL_BALANCE_PATTERN for Finance investigation',
 'Highlights accounting issues before they propagate into the Fusion production environment.',
 'VALIDATION',
 '{"type": "balance_pattern_anomaly", "config": {"rules": [{"account_type": "ASSET", "expected_normal": "DEBIT", "flag_if": "persistent_credit"}, {"account_type": "LIABILITY", "expected_normal": "CREDIT", "flag_if": "persistent_debit"}, {"account_type": "REVENUE", "expected_normal": "CREDIT", "flag_if": "persistent_debit"}], "flag_field": "anomaly_flag", "flag_value": "UNUSUAL_BALANCE_PATTERN"}, "handbook_references": ["GL-AUD-010"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 103, 1660, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "anomaly_detection", "debit_credit", "balance_pattern", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-011', 'Flag Low-Volume Accounts That Are Overused',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Flag accounts designed for low-volume or specific purposes but showing unusually high transaction counts, indicating potential misuse.',
 '"Misc Expense" account with thousands of transactions (overused catch-all)',
 'Flagged as OVERUSED_ACCOUNT for Finance review',
 'Prevents misuse of catch-all accounts and encourages proper account classification.',
 'VALIDATION',
 '{"type": "overused_account_detection", "config": {"threshold_method": "percentile", "threshold_percentile": 95, "flag_patterns": ["Misc", "Other", "General"], "flag_field": "usage_flag", "flag_value": "OVERUSED_ACCOUNT"}, "handbook_references": ["GL-AUD-011"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 104, 1661, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "anomaly_detection", "overused_accounts", "misuse", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-012', 'Detect Cross-Segment Inconsistencies',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Detect inconsistencies where segment combinations do not make business sense — such as a revenue account used with a non-revenue cost center.',
 'Cost Center A (Admin) combined with Revenue Account B (Sales Revenue)',
 'Flagged as CROSS_SEGMENT_INCONSISTENCY for review',
 'Prevents incorrect postings where segment combinations violate business logic.',
 'VALIDATION',
 '{"type": "cross_segment_consistency", "config": {"rules": [{"condition": "admin_cc_with_revenue", "flag": true}, {"condition": "production_cc_with_admin_expense", "flag": true}], "flag_field": "segment_consistency_flag", "flag_value": "CROSS_SEGMENT_INCONSISTENCY"}, "handbook_references": ["GL-AUD-012"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 105, 1662, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "anomaly_detection", "cross_segment", "inconsistency", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- R: Compliance Rules - Section 16.9.3 (GL-AUD-020 to GL-AUD-022)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-AUD-020', 'Validate Accounts Against Corporate Policy',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate all COA accounts against corporate finance policy to ensure governance compliance.',
 'Account not checked against corporate policy',
 'Account validated against corporate policy; compliant or flagged for remediation',
 'Enforces financial governance and ensures all accounts meet corporate standards.',
 'VALIDATION',
 '{"type": "corporate_policy_validation", "config": {"validate_against": "corporate_finance_policy", "flag_non_compliant": true, "flag_field": "policy_status", "flag_value": "NON_COMPLIANT"}, "handbook_references": ["GL-AUD-020"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 106, 1670, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "compliance", "corporate_policy", "governance", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-021', 'Ensure Reconciliations Completed Before Go-Live',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Verify that all required GL reconciliations have been completed and signed off before the go-live migration cutover.',
 'Reconciliation status unknown at go-live',
 'All reconciliation checkpoints completed and signed off',
 'Prevents conversion issues and ensures financial data integrity at go-live.',
 'VALIDATION',
 '{"type": "reconciliation_completeness_check", "config": {"required_reconciliations": ["GL_TO_AR", "GL_TO_AP", "GL_TO_INVENTORY", "GL_TO_FA", "GL_TO_BANK"], "require_signoff": true, "signoff_fields": ["completed_by", "completion_date", "status"]}, "handbook_references": ["GL-AUD-021"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 107, 1671, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "compliance", "reconciliation", "go_live", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-022', 'Review OpCo COA Elements for Consolidation Impact',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure all OpCo-specific COA elements have been reviewed for their impact on group-level financial consolidation.',
 'OpCo-specific accounts not reviewed for consolidation impact',
 'Each OpCo COA element reviewed and documented for consolidation compatibility',
 'Ensures global consistency and prevents consolidation surprises after migration.',
 'VALIDATION',
 '{"type": "consolidation_impact_review", "config": {"require_review": true, "review_fields": ["opco_code", "element_type", "consolidation_impact", "reviewed_by", "review_date"], "flag_unreviewed": true}, "handbook_references": ["GL-AUD-022"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 108, 1672, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "compliance", "consolidation", "opco_review", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- S: Ledger Currency Rules (GL-LDG-701 to GL-LDG-703)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-LDG-701', 'All GL Balances Must Be in Ledger Functional Currency',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_LEDGER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate that all GL balances are denominated in the correct functional currency of the target Fusion ledger.',
 'CAD ledger receiving balance in USD (currency mismatch)',
 'Balance validated as CAD; or flagged as CURRENCY_MISMATCH requiring conversion',
 'Prevents incorrect trial balances caused by loading balances in the wrong currency.',
 'VALIDATION',
 '{"type": "ledger_currency_validation", "config": {"validate_against": "fusion_ledger_currency", "flag_field": "currency_status", "flag_value": "CURRENCY_MISMATCH", "block_if_mismatch": true}, "handbook_references": ["GL-LDG-701"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 110, 1680, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ledger", "currency", "validation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-LDG-702', 'Convert Multi-Currency Balances Using Approved FX Rates',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_LEDGER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'For OpCos with multi-currency transactions, convert all balances to the Fusion ledger functional currency using approved corporate FX rates.',
 'USD balance in a CAD ledger (needs conversion)',
 'USD converted to CAD using approved corporate FX rate; original USD amount preserved',
 'Ensures financial consistency across entities and correct ledger balances.',
 'TRANSFORMATION',
 '{"type": "multi_currency_conversion", "config": {"fx_rate_source": "corporate_fx_table", "require_approved_rate": true, "store_original": true, "original_fields": ["original_amount", "original_currency", "fx_rate_used"]}, "handbook_references": ["GL-LDG-702"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 111, 1681, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ledger", "multi_currency", "fx_conversion", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-LDG-703', 'Document and Validate FX Rate Source Consistency',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_LEDGER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure the FX rate source used for all currency conversions is documented and consistently applied across all OpCos and periods.',
 'Different FX rate sources used by different OpCos with no documentation',
 'All OpCos using corporate FX table; rate source documented per conversion',
 'Avoids audit issues from inconsistent or undocumented FX rate usage.',
 'VALIDATION',
 '{"type": "fx_rate_source_validation", "config": {"require_documentation": true, "require_consistency": true, "document_fields": ["fx_source", "rate_date", "rate_type"], "flag_inconsistent": true}, "handbook_references": ["GL-LDG-703"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 112, 1682, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ledger", "fx_rate", "documentation", "consistency", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- T: Ledger Calendar & Period Rules (GL-LDG-710 to GL-LDG-712)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-LDG-710', 'Align Opening Balances to Fusion Accounting Calendar',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_LEDGER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Ensure all opening balances align to the Fusion accounting calendar format and target the correct opening period.',
 '"2025-P01" (legacy period format)',
 '"JAN-25" (Fusion accounting calendar format)',
 'Prevents posting to invalid periods and ensures FBDI load success.',
 'TRANSFORMATION',
 '{"type": "calendar_alignment", "config": {"input_formats": ["YYYY-PMM", "YYYY-MM", "MMM-YYYY"], "output_format": "MMM-YY", "validate_against_fusion_calendar": true, "flag_invalid": true}, "handbook_references": ["GL-LDG-710"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 113, 1690, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ledger", "calendar", "period_alignment", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-LDG-711', 'Validate All Migration Periods Are Open',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_LEDGER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate that all accounting periods targeted for migration data load are in OPEN status in Oracle Fusion.',
 'Migration data targeted to a closed period',
 'Period validated as OPEN; or flagged as CLOSED requiring GL admin action',
 'Ensures successful FBDI load by preventing posts to closed periods.',
 'VALIDATION',
 '{"type": "period_open_validation", "config": {"required_status": "OPEN", "flag_field": "period_status", "flag_value": "PERIOD_CLOSED", "block_if_closed": true}, "handbook_references": ["GL-LDG-711"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 114, 1691, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ledger", "period_status", "open_period", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-LDG-712', 'Align Legacy Fiscal Calendars to Fusion Corporate Calendar',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_LEDGER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Convert legacy fiscal calendars (e.g., 4-4-5 calendar) to the standard Fusion 12-month corporate calendar format.',
 'Legacy 4-4-5 fiscal calendar not matching Fusion 12-month calendar',
 'Periods realigned to standard Fusion 12-month calendar with documented mapping',
 'Ensures clean future reporting and eliminates period mismatches between legacy and Fusion.',
 'TRANSFORMATION',
 '{"type": "fiscal_calendar_conversion", "config": {"legacy_calendar_types": ["4-4-5", "4-5-4", "13-PERIOD", "NON_STANDARD"], "target_calendar": "FUSION_12_MONTH", "document_mapping": true, "flag_unmappable": true}, "handbook_references": ["GL-LDG-712"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 115, 1692, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ledger", "fiscal_calendar", "conversion", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- U: Ledger Method Rules (GL-LDG-720 to GL-LDG-721)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-LDG-720', 'Ensure Accounting Method Consistency Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_LEDGER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate that the accounting method (Accrual or Cash basis) is consistent across all OpCos as required for group-level reporting.',
 'Some OpCos on Accrual, others on Cash basis (inconsistent)',
 'All OpCos aligned to Accrual basis per corporate standard; exceptions documented',
 'Required for group reporting consistency and correct consolidation.',
 'VALIDATION',
 '{"type": "accounting_method_validation", "config": {"allowed_methods": ["ACCRUAL", "CASH"], "corporate_standard": "ACCRUAL", "flag_deviations": true, "require_documentation_for_exceptions": true}, "handbook_references": ["GL-LDG-720"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 116, 1700, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ledger", "accounting_method", "consistency", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-LDG-721', 'Validate Ledger Properties Match Fusion Standards',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_LEDGER'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate that all ledger properties (currency, calendar, COA structure, accounting method) match the Fusion corporate standards.',
 'Ledger properties not validated against Fusion standards',
 'All properties validated: currency=CAD; calendar=12-month; COA=unified; method=Accrual',
 'Avoids posting inconsistencies and ensures Fusion ledger setup is correct.',
 'VALIDATION',
 '{"type": "ledger_property_validation", "config": {"properties": ["functional_currency", "accounting_calendar", "coa_structure", "accounting_method"], "validate_against": "fusion_corporate_standards", "flag_mismatches": true}, "handbook_references": ["GL-LDG-721"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 117, 1701, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "ledger", "property_validation", "fusion_standards", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- V: Audit Trail Requirements - Section 16.11.1 (GL-AUD-801 to GL-AUD-804)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-AUD-801', 'Record User, Timestamp, Original and New Value for Each COA Change',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Each COA change must record the user who made it, the timestamp, the original value, and the new value — required by auditors for SOX compliance.',
 'COA value changed with no audit record',
 'Audit log: user = "coa_admin"; timestamp = "2025-12-01T14:00:00Z"; original = "510100"; new = "510200"; field = "natural_account"',
 'Required by auditors (SOX) and ensures full traceability of all COA modifications.',
 'VALIDATION',
 '{"type": "detailed_change_audit", "config": {"log_fields": ["user_id", "timestamp", "field_name", "original_value", "new_value", "change_reason"], "immutable": true, "log_table": "gl_coa_audit_trail"}, "handbook_references": ["GL-AUD-801"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 120, 1710, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "audit_trail", "sox", "change_logging", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-802', 'All Rejected Rows Must Include Reason and Required Correction',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Every rejected COA row must include a clear rejection reason and the required correction action to resolve it.',
 'Row rejected with generic "validation failed" message',
 'Row rejected: reason = "Account 999999 not in Value Set"; correction = "Remap to valid Fusion account via COA mapping"',
 'Prevents silent failures and provides actionable guidance for data remediation.',
 'VALIDATION',
 '{"type": "rejection_documentation", "config": {"require_reason": true, "require_correction": true, "min_reason_length": 20, "fields": ["rejection_reason", "required_correction", "rejected_at", "rejected_by"]}, "handbook_references": ["GL-AUD-802"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 121, 1711, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "audit_trail", "rejection", "correction", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-803', 'Store Original Source Row for Every Transformation',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Preserve the complete original source row for every transformation applied, enabling full reproducibility and audit verification.',
 'Transformed data with no link to original source',
 'Original row preserved with source_row_id, all original field values stored in audit table',
 'Ensures recreatable transformations and supports regulatory compliance.',
 'VALIDATION',
 '{"type": "source_row_preservation", "config": {"preserve_complete_row": true, "storage": "audit_source_table", "link_field": "source_row_id", "include_file_metadata": true}, "handbook_references": ["GL-AUD-803"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 122, 1712, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "audit_trail", "source_preservation", "reproducibility", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-804', 'Maintain OpCo-Level Audit Logs',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Maintain separate audit logs at the OpCo level so each business unit can review and verify their own COA transformation history.',
 'Single combined audit log with no OpCo segregation',
 'Separate OpCo-level audit logs: ATS audit, C&J audit, EB audit, etc.',
 'Supports decentralized review and allows each OpCo Finance team to independently verify their data.',
 'VALIDATION',
 '{"type": "opco_level_audit", "config": {"partition_by": "opco_code", "separate_logs": true, "include_opco_summary": true}, "handbook_references": ["GL-AUD-804"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 123, 1713, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "audit_trail", "opco_level", "decentralized_review", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- W: Lineage Tracking Rules (GL-AUD-810 to GL-AUD-812)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-AUD-810', 'Assign Unique Lineage ID to Each Transformed Record',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Assign a unique Lineage ID to every transformed record, enabling end-to-end tracing from source to target.',
 'Transformed record with no lineage identifier',
 'Record assigned lineage_id = "GL-LIN-2025-00001"; traceable from source file to Fusion target',
 'Enables tracing back to source for any record in the Fusion GL.',
 'TRANSFORMATION',
 '{"type": "lineage_id_assignment", "config": {"id_format": "GL-LIN-{YYYY}-{SEQ:5}", "unique": true, "store_field": "lineage_id", "include_in_audit": true}, "handbook_references": ["GL-AUD-810"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 124, 1720, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "lineage", "traceability", "unique_id", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-811', 'Preserve OpCo, File Name, Batch, and Job ID',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Preserve the OpCo code, source file name, file batch reference, and processing job ID for every transformed record.',
 'Transformed record with no source context metadata',
 'Record metadata: opco = "ATS"; file = "GL_Export_Dec2025.xlsx"; batch = "BATCH-2025-12"; job_id = "JOB-GL-001"',
 'Required for full traceability and enables efficient troubleshooting of any data issue.',
 'VALIDATION',
 '{"type": "source_metadata_preservation", "config": {"required_fields": ["opco_code", "source_file_name", "batch_reference", "job_id"], "store_with_record": true, "flag_if_missing": true}, "handbook_references": ["GL-AUD-811"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 125, 1721, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "lineage", "metadata", "source_tracking", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-812', 'Track Mapping Logic Used for Each Record',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Track which mapping logic was applied to each record — Auto (rule-based), Manual (human override), or Exception (approved deviation).',
 'Record mapped with no indication of how the mapping was determined',
 'Record tagged: mapping_method = "AUTO"; rule_applied = "GL-MAP-001"; confidence = 1.0',
 'Helps with reconciliation and provides transparency about automated vs manual decisions.',
 'VALIDATION',
 '{"type": "mapping_logic_tracking", "config": {"mapping_methods": ["AUTO", "MANUAL", "EXCEPTION"], "store_fields": ["mapping_method", "rule_applied", "confidence_score", "override_reason"], "require_method_tag": true}, "handbook_references": ["GL-AUD-812"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 126, 1722, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "lineage", "mapping_logic", "auto_manual", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- X: Compliance Rules - Section 16.11.3 (GL-AUD-820 to GL-AUD-822)
-- -------------------------------------------------------

(gen_random_uuid(), 'GL-AUD-820', 'Validate COA Against Corporate Finance Policy',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Validate the entire COA structure against corporate finance policy to ensure control adherence before go-live.',
 'COA not validated against corporate finance policy',
 'Full COA validated: compliant with corporate policy on account structure, naming, and hierarchy',
 'Ensures control adherence and prevents policy violations in the production Fusion environment.',
 'VALIDATION',
 '{"type": "corporate_finance_policy_check", "config": {"validate_areas": ["account_structure", "naming_conventions", "hierarchy_rules", "access_controls"], "require_signoff": true, "flag_violations": true}, "handbook_references": ["GL-AUD-820"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 127, 1730, false, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "compliance", "corporate_policy", "final_validation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-821', 'Ensure Conversion Reconciliations Completed Before Go-Live',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Verify that all conversion reconciliations (legacy-to-Fusion balance comparison, mapping completeness, CVR compliance) are completed before go-live cutover.',
 'Go-live attempted without completed reconciliations',
 'All conversion checkpoints passed: balance reconciliation DONE; mapping 100%; CVR compliant',
 'Prevents post-Go-Live variances and ensures clean financial transition.',
 'VALIDATION',
 '{"type": "conversion_reconciliation_gate", "config": {"gates": ["balance_reconciliation", "mapping_completeness", "cvr_compliance", "hierarchy_validation"], "require_all_pass": true, "signoff_required": true, "block_go_live_if_incomplete": true}, "handbook_references": ["GL-AUD-821"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 128, 1731, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "compliance", "conversion_reconciliation", "go_live_gate", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'GL-AUD-822', 'Confirm OpCo Financial Teams Approve COA Mappings',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_GL_AUDIT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_GL_COA'),
 'Confirm that each OpCo Financial team has formally approved their COA mappings before they are loaded into Fusion production.',
 'COA mappings loaded without OpCo Finance approval',
 'All OpCo approvals received: ATS approved 2025-12-10; C&J approved 2025-12-12; EB approved 2025-12-11',
 'Ensures stakeholder ownership and prevents disputes about mapping decisions after go-live.',
 'VALIDATION',
 '{"type": "opco_approval_gate", "config": {"require_approval_per_opco": true, "approval_fields": ["opco_code", "approved_by", "approval_date", "approval_reference"], "block_load_if_unapproved": true}, "handbook_references": ["GL-AUD-822"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 129, 1732, true, 'ACTIVE', '1.0', 'Finance / Controllership', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["GL_COA"]'::jsonb,
 '["gl_coa", "compliance", "opco_approval", "stakeholder_signoff", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'GL/COA Rules (GL-*)' AS module, COUNT(*) AS rule_count FROM rules WHERE rule_code LIKE 'GL-%';
SELECT 'New categories' AS check_type, category_code, category_name FROM rule_categories WHERE category_code IN ('DC_COA_SEGMENT', 'DC_COA_ACCOUNT_TYPE', 'DC_CVR', 'DC_GL_BALANCE', 'DC_COA_MAPPING', 'DC_GL_REPORTING', 'DC_GL_AUDIT', 'DC_GL_LEDGER') ORDER BY display_order;
SELECT 'New scope' AS check_type, scope_code, scope_name FROM rule_scopes WHERE scope_code = 'DC_GL_COA';
