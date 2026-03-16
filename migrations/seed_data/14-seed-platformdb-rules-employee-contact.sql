-- ============================================================================
-- DataForge AI - Employee Master & Contact Load Rules
-- Module 5: Employees (16 rules) + Cross-Module Contact Rules (12 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Employee Master rules plus Contact-specific load rules
-- for Customer Contacts, Supplier Contacts, and Employee Contacts.
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- Idempotent: ON CONFLICT (rule_code) DO NOTHING on all INSERTs.
-- ============================================================================

BEGIN;

-- ============================================================================
-- EMPLOYEE MASTER RULES (Module 5 — 16 rules)
-- ============================================================================
-- Section A: Person Identity (EMP-G-001 to EMP-G-004)
-- Section B: Employment & Assignment (EMP-ASG-001 to EMP-ASG-004)
-- Section C: Employee Contact & Address (EMP-CONTACT-001 to EMP-CONTACT-003)
-- Section D: Organization & Position Mapping (EMP-ORG-001 to EMP-ORG-003)
-- Section E: Deduplication (EMP-DUPE-001, EMP-DUPE-002)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Person Identity (EMP-G-001 to EMP-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'EMP-G-001', 'Clean Employee Name Fields and Extract Title',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ENTITY_NAME'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Clean up employee name fields (First, Middle, Last) by trimming spaces, fixing double spaces, and moving prefixes (Mr., Ms.) to Title field.',
 'First="  Mr. John  ", Last="  Doe  "', 'Title="Mr.", First="John", Last="Doe"',
 'Clear, properly structured names help with matching across systems and ensure documents look professional.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"extract_title": true, "title_patterns": ["MR", "MRS", "MS", "MISS", "DR", "PROF"], "trim": true, "remove_extra_spaces": true, "separate_fields": ["title", "first_name", "middle_name", "last_name"]}, "handbook_references": ["EMP-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 500, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "name", "title", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-G-002', 'Assign Unique Person Number (Avoid Legacy Collision)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Ensure each employee has a unique internal Person Number. Avoid re-using legacy employee numbers that overlap across OpCos.',
 'ATS Emp#=123, Dorse Emp#=123', 'Distinct Person Numbers, legacy stored separately',
 'Avoids collisions when multiple OpCos have used the same numeric employee IDs in the past.',
 'TRANSFORMATION',
 '{"type": "fusion_numbering", "config": {"format": "numeric", "length": 8, "start_from": 30000000, "scope": "group_wide", "store_legacy": true, "legacy_format": "{opco_code}:{legacy_emp_number}"}, "handbook_references": ["EMP-G-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 501, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "person_number", "numbering", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-G-003', 'Normalize Key Dates to MM/DD/YYYY',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_FORMATTING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Normalize key dates (DOB, Hire Date, Termination Date, Rehire Date) into MM/DD/YYYY format for Fusion outputs.',
 '2024-01-15 or 15-01-2024', '01/15/2024',
 'Consistent date formats reduce mapping errors and avoid confusion in downstream processes.',
 'TRANSFORMATION',
 '{"type": "date_normalization", "config": {"target_format": "MM/DD/YYYY", "input_formats": ["YYYY-MM-DD", "DD-MM-YYYY", "DD/MM/YYYY", "MM-DD-YYYY", "YYYYMMDD"], "apply_to_fields": ["date_of_birth", "hire_date", "termination_date", "rehire_date"]}, "handbook_references": ["EMP-G-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 15, 502, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "date", "formatting", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-G-004', 'Normalize and Validate National ID / Government ID',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_TAX_REGISTRATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Where national ID / government ID is present (SSN, PAN, Aadhaar), store in dedicated field with basic format checks.',
 'National ID="123 45 6789" (US SSN)', 'Stored as "123456789", original retained',
 'National IDs are sensitive and legally important; they must be handled carefully and reviewed for correctness.',
 'TRANSFORMATION',
 '{"type": "tax_id_normalization", "config": {"strip_chars": [" ", "-"], "store_original": true, "patterns": {"US_SSN": "^\\d{9}$", "IN_PAN": "^[A-Z]{5}\\d{4}[A-Z]{1}$", "IN_AADHAAR": "^\\d{12}$"}, "never_auto_correct": true, "flag_invalid": true}, "handbook_references": ["EMP-G-004"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 503, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "national_id", "sensitive", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- B: Employment and Assignment (EMP-ASG-001 to EMP-ASG-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'EMP-ASG-001', 'Validate Primary Assignment Completeness',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_EMPLOYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Ensure each active employee has at least one valid primary assignment with Legal Employer, BU, Department, Job/Position, and Location.',
 'Employee missing Department', 'Flagged: Missing required assignment field',
 'Fusion uses assignments to determine reporting lines, security, costing, and approvals. Missing pieces break processes.',
 'VALIDATION',
 '{"type": "assignment_validation", "config": {"required_fields": ["legal_employer", "business_unit", "department", "job", "location"], "check_primary": true, "flag_incomplete": true}, "handbook_references": ["EMP-ASG-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 100, 510, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "assignment", "validation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-ASG-002', 'Map Legacy Employment Types to Fusion Worker Types',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_EMPLOYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Map legacy employment types (Permanent, Temp, Contract) into standard Fusion Worker Type / Employment Category values.',
 'Legacy Type="Perm" or "Consultant"', 'Worker Type="Employee" or "Contingent Worker"',
 'Consistent worker types enable correct HR, payroll, and security behavior.',
 'TRANSFORMATION',
 '{"type": "value_mapping", "config": {"mapping": {"PERMANENT": "EMPLOYEE", "PERM": "EMPLOYEE", "FULL-TIME": "EMPLOYEE", "PART-TIME": "EMPLOYEE", "TEMP": "CONTINGENT_WORKER", "TEMPORARY": "CONTINGENT_WORKER", "CONTRACT": "CONTINGENT_WORKER", "CONSULTANT": "CONTINGENT_WORKER", "CONTRACTOR": "CONTINGENT_WORKER", "INTERN": "CONTINGENT_WORKER"}, "target_field": "worker_type", "flag_unmapped": true}, "handbook_references": ["EMP-ASG-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 101, 511, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "worker_type", "mapping", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-ASG-003', 'Detect Circular Manager Reporting Loops',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_EMPLOYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Ensure line manager relationships are clean and circular reporting loops are identified and resolved.',
 'A manages B, B manages A', 'Circular loop detected, flagged for review',
 'Circular or incorrect manager chains cause workflow failures and confusing approval paths.',
 'VALIDATION',
 '{"type": "hierarchy_validation", "config": {"check_circular": true, "check_self_reference": true, "max_depth": 20, "flag_orphans": true}, "handbook_references": ["EMP-ASG-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 102, 512, true, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "manager", "hierarchy", "circular", "blocking", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-ASG-004', 'Normalize FTE and Working Hours',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_EMPLOYMENT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Normalize FTE (Full-Time Equivalent) and working hours so they are numeric and consistent with employment type.',
 'Full-time=1.0; Part-time 50%=0.5', 'FTE validated and normalized',
 'FTE values feed into capacity planning, headcount, and cost allocations.',
 'TRANSFORMATION',
 '{"type": "numeric_normalization", "config": {"field": "fte", "min_value": 0.0, "max_value": 1.0, "defaults": {"EMPLOYEE_FULL_TIME": 1.0, "EMPLOYEE_PART_TIME": 0.5, "CONTINGENT_WORKER": 1.0}, "validate_against_worker_type": true}, "handbook_references": ["EMP-ASG-004"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 103, 513, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "fte", "working_hours", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- C: Employee Contact & Address (EMP-CONTACT-001 to EMP-CONTACT-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'EMP-CONTACT-001', 'Standardize Employee Work Email and Mark Primary',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Standardize work email addresses and mark a clear primary email per employee (Fusion login email).',
 'Multiple emails, no clear primary', 'Primary Work Email="john.doe@company.com" flagged',
 'Ensures consistency across HCM, ERP, and connected systems like Outlook or SSO.',
 'TRANSFORMATION',
 '{"type": "email_normalization", "config": {"trim": true, "lowercase_domain": true, "identify_primary": true, "primary_domain_priority": ["company.com"]}, "handbook_references": ["EMP-CONTACT-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 50, 520, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "email", "primary", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-CONTACT-002', 'Standardize Employee Phone Numbers',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_PHONE_EMAIL'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Normalize phone numbers into a standard format with country code, similar to Customer and Supplier rules.',
 '(044) 2345 6789', '+914423456789',
 'Supports reliable communication and integration with telephony / messaging systems.',
 'TRANSFORMATION',
 '{"type": "phone_standardization", "config": {"output_format": "E.164", "default_country_code": "+1", "validate_length": true}, "handbook_references": ["EMP-CONTACT-002"], "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 51, 521, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "phone", "e164", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'EMP-CONTACT-003', 'Normalize Employee Home Address (Apply Address Module)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ADDRESS'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Normalize home address fields using the Address Module rules and mark one primary residential address.',
 'Unstandardized home address', 'Normalized per ADDR rules, primary marked',
 'Correct addresses are essential for tax, payroll (where applicable), and statutory reporting.',
 'TRANSFORMATION',
 '{"type": "address_multiline_parser", "config": {"apply_address_module": true, "mark_primary": true, "address_type": "HOME"}, "handbook_references": ["EMP-CONTACT-003", "ADDR-G-001..008"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 52, 522, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "address", "home", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Organization & Position Mapping (EMP-ORG-001 to EMP-ORG-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'EMP-ORG-001', 'Map Legacy Departments to Fusion Org Structure',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ORGANIZATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Map legacy department / cost center / location values into a common Fusion organization and department structure.',
 'Sales-West in one system, West Region Sales in another', 'Both mapped to single Fusion department code',
 'Provides consistent org structures for reporting, security, and approvals across OpCos.',
 'TRANSFORMATION',
 '{"type": "value_mapping", "config": {"mapping_table": "department_crosswalk", "source_field": "legacy_department", "target_field": "fusion_department_code", "flag_unmapped": true}, "handbook_references": ["EMP-ORG-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 110, 530, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "department", "org_mapping", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-ORG-002', 'Standardize Job and Position Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ORGANIZATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Standardize Job and Position codes and descriptions to a shared catalog where possible.',
 'Sales Engineer, Sales Engg, Sales Engineer (US)', 'Mapped to core Job with localized positions',
 'Supports unified org design and simplifies analytics and workforce planning.',
 'TRANSFORMATION',
 '{"type": "value_mapping", "config": {"mapping_table": "job_position_crosswalk", "source_field": "legacy_job_title", "target_field": "fusion_job_code", "fuzzy_match": true, "threshold": 0.85}, "handbook_references": ["EMP-ORG-002"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 111, 531, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "job", "position", "standardization", "handbook_aligned"]'::jsonb),

(gen_random_uuid(), 'EMP-ORG-003', 'Validate Assignment References Exist in Fusion',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ORGANIZATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Ensure each primary assignment references valid org entities (BU, Dept, Location, Job, Position) in target Fusion.',
 'Legacy department not in Fusion', 'Mapped to closest valid department or flagged',
 'Prevents load failures and orphaned assignments during data conversion.',
 'VALIDATION',
 '{"type": "reference_validation", "config": {"validate_against": ["business_unit", "department", "location", "job", "position"], "on_invalid": "FLAG_FOR_MAPPING", "suggest_closest": true}, "handbook_references": ["EMP-ORG-003"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 112, 532, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "org_validation", "reference_check", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- E: Employee Deduplication (EMP-DUPE-001, EMP-DUPE-002)
-- -------------------------------------------------------

(gen_random_uuid(), 'EMP-DUPE-001', 'Identify Duplicate Employees Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Identify potential duplicate employees using normalized name, date of birth, national ID, and contact details.',
 'John A. Doe in ATS and John Doe in Dorse with same DOB', 'Flagged as potential duplicate',
 'Helps detect where the same person has records in multiple OpCos or systems.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["normalized_name", "date_of_birth", "national_id", "work_email"], "scoring": {"name_weight": 0.3, "dob_weight": 0.25, "national_id_weight": 0.3, "email_weight": 0.15}, "threshold": 0.80, "flag_for_review": true}, "handbook_references": ["EMP-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 600, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "deduplication", "matching", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'EMP-DUPE-002', 'Flag Employee Duplicates for HR Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_EMPLOYEE'),
 'Flag duplicates for HR / data governance review; do not automatically merge employee records.',
 'Two records same person', 'HR confirms merge or decides to keep separate',
 'Employee identity has legal implications (payroll, benefits, compliance); merging must be human-approved.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"action": "FLAG_FOR_REVIEW", "never_auto_merge": true, "assign_to": "hr_data_governance", "include_match_score": true}, "handbook_references": ["EMP-DUPE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 201, 601, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["EMPLOYEE"]'::jsonb,
 '["employee", "deduplication", "review", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


-- ============================================================================
-- CONTACT LOAD RULES (Cross-Module — 12 rules)
-- ============================================================================
-- These rules apply to Contact Person records for Oracle Fusion loads.
-- Oracle Fusion Contact model: Party → Contact Point (Phone/Email/Address)
-- with Contact Role (Sales, AP, AR, Procurement, Shipping, etc.)
--
-- These are NOT in the handbook documents — derived from Oracle Fusion
-- data conversion best practices for contact data loads.
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- Customer Contact Rules (CONT-CUST-001 to CONT-CUST-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'CONT-CUST-001', 'Clean Customer Contact Person Names',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Clean contact person name fields (First, Last) by trimming spaces, extracting titles (Mr./Ms.), and standardizing case.',
 'First=" mr john ", Last=" DOE "', 'Title="Mr.", First="John", Last="Doe"',
 'Contact person names must be clean for communication, document generation, and Fusion Contact Party creation.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"extract_title": true, "title_patterns": ["MR", "MRS", "MS", "MISS", "DR"], "trim": true, "remove_extra_spaces": true, "separate_fields": ["title", "first_name", "last_name"]}, "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 10, 800, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["contact", "customer", "name", "cleanup"]'::jsonb),

(gen_random_uuid(), 'CONT-CUST-002', 'Validate Customer Contact Role Assignment',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Ensure each customer contact has at least one valid role (AR, Sales, Shipping, General). Map legacy roles to Fusion contact roles.',
 'Legacy role="Billing Dept" or empty', 'Role="AR_CONTACT" or flagged if unmapped',
 'Oracle Fusion requires contact role assignment for correct routing of invoices, dunning letters, and communications.',
 'VALIDATION',
 '{"type": "value_mapping", "config": {"mapping": {"BILLING": "AR_CONTACT", "ACCOUNTS RECEIVABLE": "AR_CONTACT", "AR": "AR_CONTACT", "SALES": "SALES_CONTACT", "SHIPPING": "SHIPPING_CONTACT", "GENERAL": "GENERAL_CONTACT", "PROCUREMENT": "PROCUREMENT_CONTACT"}, "target_field": "contact_role", "flag_unmapped": true, "default_role": "GENERAL_CONTACT"}, "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 801, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["contact", "customer", "role", "validation"]'::jsonb),

(gen_random_uuid(), 'CONT-CUST-003', 'Designate Primary Customer Contact per Role',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Ensure exactly one primary contact is designated per customer per role (e.g., one primary AR contact, one primary Sales contact).',
 'Multiple AR contacts, none marked primary', 'First valid AR contact marked as primary',
 'Fusion workflows route communications to the primary contact. Missing primary designation causes delivery failures.',
 'VALIDATION',
 '{"type": "primary_designation", "config": {"group_by": ["customer_id", "contact_role"], "require_primary": true, "auto_designate_if_single": true, "flag_multiple_primaries": true}, "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 802, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["contact", "customer", "primary", "designation"]'::jsonb),

(gen_random_uuid(), 'CONT-CUST-004', 'Validate Customer Contact Has Communication Channel',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CUSTOMER'),
 'Each customer contact must have at least one valid communication channel (email or phone). Flag contacts with no reachable channel.',
 'Contact with no email or phone', 'Flagged: No communication channel',
 'A contact without any communication channel cannot receive invoices, statements, or dunning notices.',
 'VALIDATION',
 '{"type": "completeness_validation", "config": {"require_at_least_one": ["email", "phone"], "on_missing": "FLAG_INCOMPLETE", "severity": "WARNING"}, "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 803, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER"]'::jsonb,
 '["contact", "customer", "communication", "completeness"]'::jsonb),

-- -------------------------------------------------------
-- Supplier Contact Rules (CONT-SUPP-001 to CONT-SUPP-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'CONT-SUPP-001', 'Clean Supplier Contact Person Names',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Clean supplier contact person name fields by trimming spaces, extracting titles, and standardizing format.',
 'First=" MS JANE ", Last=" smith "', 'Title="Ms.", First="Jane", Last="Smith"',
 'Clean contact names are essential for PO communications, payment remittances, and Fusion Contact Party records.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"extract_title": true, "title_patterns": ["MR", "MRS", "MS", "MISS", "DR"], "trim": true, "remove_extra_spaces": true, "separate_fields": ["title", "first_name", "last_name"]}, "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 10, 810, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["contact", "supplier", "name", "cleanup"]'::jsonb),

(gen_random_uuid(), 'CONT-SUPP-002', 'Validate Supplier Contact Role Assignment',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Ensure each supplier contact has a valid role (AP, Procurement, Remittance, General). Map legacy roles to Fusion supplier contact roles.',
 'Legacy role="Vendor Contact" or empty', 'Role="AP_CONTACT" or flagged if unmapped',
 'Oracle Fusion routes POs, payment advices, and RFQs based on supplier contact roles. Incorrect roles cause process failures.',
 'VALIDATION',
 '{"type": "value_mapping", "config": {"mapping": {"ACCOUNTS PAYABLE": "AP_CONTACT", "AP": "AP_CONTACT", "PAYMENT": "REMITTANCE_CONTACT", "REMITTANCE": "REMITTANCE_CONTACT", "PROCUREMENT": "PROCUREMENT_CONTACT", "PURCHASING": "PROCUREMENT_CONTACT", "SALES": "SALES_CONTACT", "GENERAL": "GENERAL_CONTACT", "VENDOR": "GENERAL_CONTACT"}, "target_field": "contact_role", "flag_unmapped": true, "default_role": "GENERAL_CONTACT"}, "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 11, 811, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["contact", "supplier", "role", "validation"]'::jsonb),

(gen_random_uuid(), 'CONT-SUPP-003', 'Designate Primary Supplier Contact per Role',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Ensure exactly one primary contact is designated per supplier per role (e.g., one primary AP contact for payment remittances).',
 'Multiple AP contacts, none marked primary', 'First valid AP contact marked as primary',
 'Fusion sends payment remittances and PO communications to the primary contact per role.',
 'VALIDATION',
 '{"type": "primary_designation", "config": {"group_by": ["supplier_id", "contact_role"], "require_primary": true, "auto_designate_if_single": true, "flag_multiple_primaries": true}, "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 12, 812, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["contact", "supplier", "primary", "designation"]'::jsonb),

(gen_random_uuid(), 'CONT-SUPP-004', 'Validate Supplier Contact Has Communication Channel',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_SUPPLIER'),
 'Each supplier contact must have at least one valid communication channel (email or phone). Flag contacts with no reachable channel.',
 'Contact with no email or phone', 'Flagged: No communication channel',
 'A supplier contact without communication channels cannot receive POs, payment advices, or RFQs.',
 'VALIDATION',
 '{"type": "completeness_validation", "config": {"require_at_least_one": ["email", "phone"], "on_missing": "FLAG_INCOMPLETE", "severity": "WARNING"}, "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 813, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["SUPPLIER"]'::jsonb,
 '["contact", "supplier", "communication", "completeness"]'::jsonb),

-- -------------------------------------------------------
-- Cross-Module Contact Rules (CONT-G-001 to CONT-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'CONT-G-001', 'Validate Contact Email Format',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CONTACT'),
 'Validate all contact email addresses have a valid format (user@domain.tld). Flag malformed emails.',
 'john.doe@', 'Flagged: Invalid email format',
 'Invalid email formats cause communication failures and bounce-backs. Must be validated before Fusion load.',
 'VALIDATION',
 '{"type": "email_normalization", "config": {"validate_format": true, "pattern": "^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$", "on_invalid": "FLAG_AND_STORE", "trim": true, "lowercase_domain": true}, "oracle_fusion_requirement": "MANDATORY"}'::json,
 5, 820, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["contact", "email", "validation", "global"]'::jsonb),

(gen_random_uuid(), 'CONT-G-002', 'Validate Contact Phone Format',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CONTACT'),
 'Validate all contact phone numbers have minimum required digits and standardize to E.164 format.',
 'Phone="123"', 'Flagged: Too few digits for valid phone',
 'Short or malformed phone numbers are unusable for business communication.',
 'VALIDATION',
 '{"type": "phone_standardization", "config": {"validate_length": true, "min_length": 7, "max_length": 15, "strip_comments": true, "on_invalid": "FLAG_AND_STORE"}, "oracle_fusion_requirement": "RECOMMENDED"}'::json,
 6, 821, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["contact", "phone", "validation", "global"]'::jsonb),

(gen_random_uuid(), 'CONT-G-003', 'Detect Duplicate Contact Persons',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CONTACT'),
 'Detect duplicate contact persons within the same customer/supplier using name, email, and phone matching.',
 'John Doe and JOHN DOE with same email on same customer', 'Flagged as duplicate contact',
 'Duplicate contacts create confusion and incorrect communication routing. Must be deduplicated before Fusion load.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["normalized_name", "email", "phone"], "scope": "within_parent_entity", "scoring": {"name_weight": 0.4, "email_weight": 0.4, "phone_weight": 0.2}, "threshold": 0.85, "flag_for_review": true}, "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 822, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER", "EMPLOYEE"]'::jsonb,
 '["contact", "deduplication", "global"]'::jsonb),

(gen_random_uuid(), 'CONT-G-004', 'Validate Contact Address Linked to Parent Entity',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_CONTACT'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_CONTACT'),
 'If a contact has an address, validate it uses a known site/location from the parent customer or supplier record.',
 'Contact address does not match any customer site', 'Flagged: Address not linked to known site',
 'In Oracle Fusion, contact addresses should reference valid party sites. Orphaned addresses cause load failures.',
 'VALIDATION',
 '{"type": "reference_validation", "config": {"validate_against": "parent_entity_sites", "match_on": ["address1", "city", "postal_code"], "on_invalid": "FLAG_FOR_REVIEW"}, "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 201, 823, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["CUSTOMER", "SUPPLIER"]'::jsonb,
 '["contact", "address", "site_validation", "global"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- VERIFICATION
-- ============================================================================
SELECT 'Employee Rules (EMP-*)' as module, COUNT(*) as rule_count FROM rules WHERE rule_code LIKE 'EMP-%'
UNION ALL
SELECT 'Customer Contact Rules (CONT-CUST-*)', COUNT(*) FROM rules WHERE rule_code LIKE 'CONT-CUST-%'
UNION ALL
SELECT 'Supplier Contact Rules (CONT-SUPP-*)', COUNT(*) FROM rules WHERE rule_code LIKE 'CONT-SUPP-%'
UNION ALL
SELECT 'Global Contact Rules (CONT-G-*)', COUNT(*) FROM rules WHERE rule_code LIKE 'CONT-G-%';
