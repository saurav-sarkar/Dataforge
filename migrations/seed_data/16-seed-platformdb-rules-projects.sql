-- ============================================================================
-- DataForge AI - Project Master Rules
-- Module 6: Projects (14 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Project Master rules for Oracle Fusion PPM.
-- Covers: project identity, structure (type/tasks/WBS), dates/currency,
--         cross-OpCo alignment, and duplicate/overlapping project detection.
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: ADDITIONAL RULE CATEGORIES (Project-specific)
-- ============================================================================
-- Existing from 05-seed: DC_ENTITY_NAME, DC_FORMATTING, DC_NUMBERING
-- Existing from 11-seed: DC_DEDUPLICATION
-- NEW: DC_PROJECT_STRUCTURE (WBS / task rules), DC_PROJECT_FINANCIAL (date/currency/control)

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_PROJECT_STRUCTURE', 'Project Structure & WBS', 'DASM',
     'Rules for normalizing project type, task hierarchy, and WBS numbering. Handbook refs: PROJ-STRUCT-xxx.',
     140, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_PROJECT_FINANCIAL', 'Project Financial Controls', 'DASM',
     'Rules for normalizing project dates, currency codes, and validating financial control completeness. Handbook refs: PROJ-FIN-xxx.',
     150, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_PROJECT_ALIGNMENT', 'Cross-OpCo Project Alignment', 'DASM',
     'Rules for linking cross-OpCo projects through group program IDs and preserving local tracking codes. Handbook refs: PROJ-XOPCO-xxx.',
     160, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: ADDITIONAL RULE SCOPES (Project-specific)
-- ============================================================================
-- Existing from 05-seed: DC_CUSTOMER, DC_SUPPLIER, DC_GLOBAL
-- Existing from 11-seed: DC_EMPLOYEE, DC_CONTACT
-- NEW: DC_PROJECT

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_PROJECT', 'Project Master Data Cleaning', 'GLOBAL', NULL,
     'Applied to project master data records in Oracle Fusion PPM. Implements PROJ-xxx handbook rules.', true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- PROJECT MASTER RULES (Module 6 — 14 rules)
-- ============================================================================
-- Section A: Project Identity (PROJ-G-001 to PROJ-G-004)
-- Section B: Project Structure — Type, Tasks, WBS (PROJ-STRUCT-001 to PROJ-STRUCT-003)
-- Section C: Dates, Currency & Financial Controls (PROJ-FIN-001 to PROJ-FIN-003)
-- Section D: Cross-OpCo Project Alignment (PROJ-XOPCO-001, PROJ-XOPCO-002)
-- Section E: Duplicate & Overlapping Projects (PROJ-DUPE-001, PROJ-DUPE-002)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Project Identity (PROJ-G-001 to PROJ-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'PROJ-G-001', 'Clean Project Name (Spaces, Punctuation, Structure)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Clean up project names by trimming spaces, collapsing internal runs of spaces, removing duplicate punctuation, and standardizing patterns such as customer name followed by a short project description.',
 '  ACME   Corp -  Plant Upgrade-Phase1  ', 'ACME Corp – Plant Upgrade Phase 1',
 'Clean project names make reports readable and reduce confusion when multiple OpCos work with the same customer.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"trim": true, "remove_extra_spaces": true, "remove_duplicate_punctuation": true, "normalize_dashes": true, "dash_replacement": "–", "capitalize_words": false}, "handbook_references": ["PROJ-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 600, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "name", "cleanup", "punctuation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-G-002', 'Preserve Legacy Project Numbers with OpCo Indicator',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Treat all incoming legacy project numbers as reference fields, not as the Fusion Project Number. Store each legacy number with an OpCo prefix in a dedicated legacy reference field so conflicting codes across systems are kept separate.',
 'ATS legacy "ATS-PRJ-1001", Dorse legacy "PRJ-1001"', 'Legacy refs: AIRETECH:ATS-PRJ-1001 and DORSE:PRJ-1001',
 'Prevents clashes when multiple legacy systems have used identical project code patterns. The Fusion Project Number is always assigned fresh.',
 'TRANSFORMATION',
 '{"type": "legacy_number_preservation", "config": {"legacy_field": "legacy_project_number", "format": "{opco_code}:{legacy_number}", "preserve_original": true, "do_not_use_as_fusion_number": true}, "handbook_references": ["PROJ-G-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 601, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "legacy_number", "traceability", "opco_indicator", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-G-003', 'Link Project to Normalized Customer Record',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Replace free-text customer names on external projects with a reference to the normalized customer entity from the Customer Master. Flag projects where the customer name cannot be matched to an existing customer record.',
 'Project Customer="ACME CORP" (free-text, differs by OpCo)', 'Project Customer linked to normalized ACME customer record (Consolidated Customer ID)',
 'Ensures project revenue and costs roll up correctly by customer across all OpCos and avoids duplicate customer variants.',
 'VALIDATION',
 '{"type": "reference_linkage", "config": {"source_field": "project_customer_name", "target_entity": "CUSTOMER", "match_field": "customer_search_name", "match_strategy": "normalized_name", "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "customer_link_status", "flag_value": "UNMATCHED"}, "handbook_references": ["PROJ-G-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 602, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "customer_link", "cross_entity", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-G-004', 'Record and Standardize Owning OpCo and Business Unit',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Record the owning OpCo code and Fusion Business Unit for each project using standardized values from the reference list. Flag projects where either attribute is missing or does not match the allowed BU list.',
 'Owning BU="ATS Projects (US)" (freeform)', 'Owning OpCo="ATS"; Owning BU="ATS US Projects" (from BU reference)',
 'Clear project ownership drives correct costing, approval routing, and BU-level reporting in Oracle Fusion PPM.',
 'TRANSFORMATION',
 '{"type": "reference_code_standardization", "config": {"opco_field": "owning_opco_code", "bu_field": "owning_business_unit", "validate_against_reference": true, "reference_entity": "BUSINESS_UNIT", "on_invalid": "FLAG_FOR_REVIEW", "flag_field": "bu_validation_status"}, "handbook_references": ["PROJ-G-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 603, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "opco", "business_unit", "ownership", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Project Structure — Type, Tasks, WBS (PROJ-STRUCT-001 to PROJ-STRUCT-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'PROJ-STRUCT-001', 'Normalize Project Type to Fusion Standard Set',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROJECT_STRUCTURE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Map all legacy project type values to the controlled Fusion project type set: Capital, Contract, Indirect, Internal. Flag any value that cannot be mapped to an approved type.',
 'Legacy types: "Capex", "Capital", "Project-Cap"', 'Normalized Project Type="Capital"',
 'Project type drives accounting behaviour (capitalization rules, revenue recognition, costing) and must be controlled to avoid mispostings.',
 'TRANSFORMATION',
 '{"type": "code_mapping", "config": {"source_field": "project_type_raw", "target_field": "project_type", "mapping": {"CAPEX": "Capital", "CAPITAL": "Capital", "PROJECT-CAP": "Capital", "CAP": "Capital", "CONTRACT": "Contract", "TIME_MATERIAL": "Contract", "T&M": "Contract", "INDIRECT": "Indirect", "OVERHEAD": "Indirect", "INTERNAL": "Internal", "IT": "Internal", "R&D": "Internal"}, "case_insensitive": true, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "project_type_status"}, "handbook_references": ["PROJ-STRUCT-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 20, 610, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "project_type", "code_mapping", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-STRUCT-002', 'Ensure Minimum WBS Structure — Top-Level Task Required',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROJECT_STRUCTURE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Verify that each project has at least one top-level task representing the overall project. Where child tasks exist, confirm they are structured under a parent. Flag projects with no tasks at all for enrichment.',
 'Project with no task rows in source', 'Task 1.0 "Overall Project" with subtasks 1.1 "Design", 1.2 "Construction"',
 'A minimal WBS is required for cost tracking and progress reporting in Fusion PPM. A project without any tasks cannot receive transactions.',
 'VALIDATION',
 '{"type": "structural_completeness", "config": {"require_min_tasks": 1, "require_top_level_task": true, "top_level_pattern": "^1(\\.0)?$", "on_missing": "FLAG_FOR_REVIEW", "flag_field": "wbs_completeness_status", "flag_value": "NO_TASKS"}, "handbook_references": ["PROJ-STRUCT-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 21, 611, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "wbs", "tasks", "structure", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-STRUCT-003', 'Clean and Standardize Task Names and Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROJECT_STRUCTURE'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Clean task names by removing duplicate punctuation, collapsing spaces, and standardizing task numbering to a dot-separated numeric pattern (1.0, 1.1, 2.0, …). Rename free-form dashes or double-dashes to single separators.',
 '"1-  Design--Phase"', '"1.0 Design Phase"',
 'Consistent task naming and numbering makes project reports, timesheet entry, and progress tracking more user-friendly and machine-parseable.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"trim": true, "remove_extra_spaces": true, "remove_duplicate_punctuation": true, "normalize_task_numbers": true, "task_number_pattern": "^\\d+(\\.\\d+)*$", "separator_replacement": "."}, "handbook_references": ["PROJ-STRUCT-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 22, 612, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "task", "wbs", "name", "numbering", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Dates, Currency & Financial Controls (PROJ-FIN-001 to PROJ-FIN-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'PROJ-FIN-001', 'Normalize Project Dates to MM/DD/YYYY and Validate Sequence',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Parse project start, finish, and close dates from any recognized input format and output MM/DD/YYYY for Fusion-facing fields. Validate logical ordering: Start <= Finish <= Close. Flag records where dates are out of sequence.',
 'Start="2024-03-01", Finish="01-08-2024"', 'Start="03/01/2024", Finish="08/01/2024" (Finish >= Start confirmed)',
 'Project dates are central for planning, billing, and reporting. Inconsistent formats and illogical ordering lead to scheduling errors and Fusion load failures.',
 'TRANSFORMATION',
 '{"type": "date_normalization", "config": {"target_format": "MM/DD/YYYY", "input_formats": ["YYYY-MM-DD", "DD-MM-YYYY", "DD/MM/YYYY", "MM-DD-YYYY", "YYYYMMDD", "DD MMM YYYY"], "apply_to_fields": ["project_start_date", "project_finish_date", "project_close_date"], "validate_sequence": true, "sequence_rules": [{"earlier": "project_start_date", "later": "project_finish_date"}, {"earlier": "project_finish_date", "later": "project_close_date"}], "on_sequence_violation": "FLAG_FOR_REVIEW", "flag_field": "date_sequence_status"}, "handbook_references": ["PROJ-FIN-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 30, 620, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "date", "formatting", "sequence_validation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-FIN-002', 'Standardize Project Currency to ISO Currency Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Map legacy or human-readable currency descriptions for project functional and billing currencies to ISO 4217 three-letter codes. Flag any value that cannot be resolved to a recognized code.',
 'Currency="US Dollars" or "Rs"', 'Currency="USD" or "INR"',
 'Consistent ISO currency codes are essential for multi-currency project reporting, intercompany billing, and Fusion financial conversions.',
 'TRANSFORMATION',
 '{"type": "code_mapping", "config": {"source_fields": ["project_functional_currency", "project_billing_currency"], "mapping": {"US DOLLARS": "USD", "USD": "USD", "DOLLARS": "USD", "CANADIAN DOLLARS": "CAD", "CAD": "CAD", "RUPEES": "INR", "RS": "INR", "INR": "INR", "POUNDS": "GBP", "GBP": "GBP", "STERLING": "GBP", "EUROS": "EUR", "EUR": "EUR", "AUSTRALIAN DOLLARS": "AUD", "AUD": "AUD"}, "case_insensitive": true, "validate_iso4217": true, "on_no_match": "FLAG_FOR_REVIEW", "flag_field": "currency_validation_status"}, "handbook_references": ["PROJ-FIN-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 31, 621, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "currency", "iso4217", "formatting", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-FIN-003', 'Flag Projects with Missing or Inconsistent Financial Control Attributes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROJECT_FINANCIAL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Check that key financial control attributes are present and consistent for each project: project type must be set, owning organization must be populated, and functional currency must be a valid ISO code. For revenue or contract projects, customer and billing currency must also be present. Flag any project failing one or more checks for business review.',
 'Revenue project with no customer or currency set', 'Flagged: missing customer_id and billing_currency',
 'Incomplete financial control attributes prevent projects from being used for billing or cost collection in Fusion and must be resolved before load.',
 'VALIDATION',
 '{"type": "completeness_check", "config": {"rules": [{"fields": ["project_type"], "condition": "always", "on_missing": "FLAG"}, {"fields": ["owning_opco_code", "owning_business_unit"], "condition": "always", "on_missing": "FLAG"}, {"fields": ["project_functional_currency"], "condition": "always", "on_missing": "FLAG"}, {"fields": ["project_customer_id", "project_billing_currency"], "condition": "project_type IN [''Contract'']", "on_missing": "FLAG"}], "flag_field": "financial_control_status", "flag_value_prefix": "MISSING_", "accumulate_flags": true}, "handbook_references": ["PROJ-FIN-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 622, true, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "financial_controls", "completeness", "blocking", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Cross-OpCo Project Alignment (PROJ-XOPCO-001, PROJ-XOPCO-002)
-- -------------------------------------------------------

(gen_random_uuid(), 'PROJ-XOPCO-001', 'Link Cross-OpCo Projects via Group Program ID',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROJECT_ALIGNMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Identify projects that represent the same customer engagement spanning multiple OpCos. Link them through a common group program key stored in a dedicated attribute, while each local project remains a separate Fusion project for costing and execution purposes.',
 'ATS project "ACME Plant Upgrade" and Dorse project "ACME Upgrade Phase 1" are unlinked', 'Both linked to group program "ACME Global Upgrade" via group_program_id attribute',
 'Linking cross-OpCo projects improves visibility of group-wide initiatives and consolidated pipeline reporting without forcing a single project structure.',
 'TRANSFORMATION',
 '{"type": "cross_entity_linkage", "config": {"link_attribute": "group_program_id", "match_signals": ["normalized_customer_id", "project_name_similarity"], "name_similarity_threshold": 0.75, "suggest_only": true, "action": "POPULATE_GROUP_PROGRAM_ID", "require_human_confirmation": true}, "handbook_references": ["PROJ-XOPCO-001"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 630, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "cross_opco", "group_program", "alignment", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-XOPCO-002', 'Preserve OpCo Local Tracking Codes in Cross-Reference Attribute',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PROJECT_ALIGNMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Where multiple OpCos track the same program under separate internal codes, keep each as its own Fusion project and record the cross-OpCo relationship in a dedicated cross-reference attribute rather than forcing a single merged project.',
 'ATS uses "ATS-PRG-100"; Dorse uses "DRS-PRG-007" for the same program', 'Both projects retain local codes; cross_reference_id="GROUP-PRG-2024-001" stored in each',
 'Separate local projects support correct local costing and approvals while the cross-reference enables consolidated group-level reporting without artificial data merging.',
 'TRANSFORMATION',
 '{"type": "cross_reference_recording", "config": {"cross_reference_field": "cross_opco_reference_id", "local_code_field": "opco_local_tracking_code", "preserve_local_code": true, "cross_reference_format": "GROUP-PRG-{year}-{sequence:03d}"}, "handbook_references": ["PROJ-XOPCO-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 41, 631, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "cross_opco", "local_code", "cross_reference", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- E: Duplicate & Overlapping Projects (PROJ-DUPE-001, PROJ-DUPE-002)
-- -------------------------------------------------------

(gen_random_uuid(), 'PROJ-DUPE-001', 'Identify Duplicate or Overlapping Projects Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Use a combination of normalized project name, linked customer ID, start date proximity (within 14 days), and owning OpCo to flag potential duplicate or overlapping projects for review.',
 'Two projects named "ACME Fan Upgrade" starting within 2 weeks of each other for the same customer', 'Flagged as potential duplicate — match score 0.88',
 'Duplicate projects cause double-counting of revenue and costs, split what should be a single engagement, and degrade pipeline and profitability reporting.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["project_name_normalized", "project_customer_id", "project_start_date", "owning_opco_code"], "scoring": {"name_weight": 0.40, "customer_weight": 0.35, "date_weight": 0.15, "opco_weight": 0.10}, "date_proximity_days": 14, "threshold": 0.80, "flag_for_review": true, "flag_field": "duplicate_candidate_status"}, "handbook_references": ["PROJ-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 640, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "deduplication", "overlapping", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'PROJ-DUPE-002', 'Route Potential Project Duplicates for PMO / Business Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_PROJECT'),
 'Route all potential duplicate or overlapping projects identified by PROJ-DUPE-001 to PMO and finance owners for an explicit decision: merge into one project, close one and reference the other, or retain both with a documented explanation. Do not automatically merge projects.',
 'Two projects flagged as 0.88 match score', 'Sent to PMO for merge/keep decision; decision and rationale recorded',
 'Project consolidation decisions impact revenue recognition, costing, and forecasting and must remain under business control. Automatic merging is not permitted.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"action": "FLAG_FOR_REVIEW", "never_auto_merge": true, "assign_to": "pmo_owner", "include_match_score": true, "decision_outcomes": ["MERGE", "CLOSE_SECONDARY", "RETAIN_BOTH"], "require_rationale_if": "RETAIN_BOTH"}, "handbook_references": ["PROJ-DUPE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 201, 641, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["PROJECT"]'::jsonb,
 '["project", "deduplication", "pmo_review", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Project Rules (PROJ-*)' as module, COUNT(*) as rule_count FROM rules WHERE rule_code LIKE 'PROJ-%';
