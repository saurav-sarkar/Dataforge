-- ============================================================================
-- DataForge AI - Item Master Rules
-- Module 4: Item Master (16 rules)
-- Version: 1.0
-- Date: 2026-02-19
-- ============================================================================
-- Seeds handbook-aligned Item Master rules.
-- Depends on: 05-seed (categories, scopes), 11-seed (additional categories/scopes)
--
-- Idempotent: ON CONFLICT DO NOTHING on all INSERTs.
-- ============================================================================
-- Section A: Global Item Names & Descriptions (ITEM-G-001 to ITEM-G-004)
-- Section B: Item Numbers, Legacy Codes & Cross-References (ITEM-G-010 to ITEM-G-012)
-- Section C: Units of Measure (ITEM-UOM-001 to ITEM-UOM-003)
-- Section D: Item Categories & Product Lines (ITEM-CAT-001, ITEM-CAT-002)
-- Section E: Cross-OpCo Item Mapping (ITEM-XOPCO-001, ITEM-XOPCO-002)
-- Section F: Duplicate Items & Variant Management (ITEM-DUPE-001, ITEM-DUPE-002)
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: ADDITIONAL RULE CATEGORIES (Item Master specific)
-- ============================================================================
-- Existing from 05: DC_ENTITY_NAME, DC_ADDRESS, DC_PHONE_EMAIL, DC_GEOCODING, DC_FORMATTING
-- Existing from 11: DC_TAX_REGISTRATION, DC_BANK_PAYMENT, DC_NUMBERING, DC_DEDUPLICATION,
--                   DC_SITE_USAGE, DC_EMPLOYMENT, DC_ORGANIZATION, DC_CONTACT

INSERT INTO rule_categories (id, category_code, category_name, module, description, display_order, is_active, created_by, updated_by)
VALUES
    (gen_random_uuid(), 'DC_ITEM_DESCRIPTION', 'Item Description Cleaning', 'DASM',
     'Rules for cleaning, normalizing, and structuring item descriptions. Handbook refs: ITEM-G-xxx.',
     140, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_UOM', 'Unit of Measure Standardization', 'DASM',
     'Rules for mapping local UOM variants to standard Fusion UOM codes and validating conversion factors. Handbook refs: ITEM-UOM-xxx.',
     150, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_ITEM_CATEGORY', 'Item Category & Product Line', 'DASM',
     'Rules for mapping legacy item groups and product lines into the shared Fusion category hierarchy. Handbook refs: ITEM-CAT-xxx.',
     160, true, 'SYSTEM', 'SYSTEM'),
    (gen_random_uuid(), 'DC_XOPCO_MAPPING', 'Cross-OpCo Item Mapping', 'DASM',
     'Rules for aligning items shared across multiple OpCos to group-level templates. Handbook refs: ITEM-XOPCO-xxx.',
     170, true, 'SYSTEM', 'SYSTEM')
ON CONFLICT (category_code) DO NOTHING;


-- ============================================================================
-- STEP 2: ADDITIONAL RULE SCOPES (Item Master)
-- ============================================================================
-- Existing from 05: DC_CUSTOMER, DC_SUPPLIER, DC_GLOBAL
-- Existing from 11: DC_EMPLOYEE, SCOPE_US, SCOPE_CA, SCOPE_GB, SCOPE_IN, SCOPE_AU,
--                   SCOPE_BILL_TO, SCOPE_SHIP_TO, SCOPE_DROP_SHIP, DC_CONTACT

INSERT INTO rule_scopes (id, scope_code, scope_name, scope_type, country_code, description, is_active)
VALUES
    (gen_random_uuid(), 'DC_ITEM', 'Item Master Data Cleaning', 'GLOBAL', NULL,
     'Applied to Item Master records across all OpCos. Implements ITEM-xxx handbook rules for Oracle Fusion Item Master migration.', true)
ON CONFLICT (scope_code) DO NOTHING;


-- ============================================================================
-- ITEM MASTER RULES (Module 4 — 16 rules)
-- ============================================================================

INSERT INTO rules (id, rule_code, rule_name, category_id, scope_id, description,
    example_before, example_after, reason, rule_type, rule_definition,
    priority, execution_order, is_blocking, status, version,
    business_owner, technical_owner, created_by, updated_by,
    applicable_erp_systems, applicable_entity_types, tags)
VALUES

-- -------------------------------------------------------
-- A: Global Item Names & Descriptions (ITEM-G-001 to ITEM-G-004)
-- -------------------------------------------------------

(gen_random_uuid(), 'ITEM-G-001', 'Clean Item Description (Spaces, Punctuation)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ITEM_DESCRIPTION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Remove extra spaces, leading/trailing spaces, and excessive punctuation from item descriptions.',
 '  10mm   Hex Bolt---SS 304  ', '10 mm Hex Bolt SS 304',
 'Messy descriptions cause confusion, make searching harder, and increase the chance of duplicate items.',
 'TRANSFORMATION',
 '{"type": "entity_name_preservation", "config": {"trim": true, "remove_extra_spaces": true, "remove_excessive_punctuation": true, "punctuation_collapse_pattern": "[-]{2,}", "replacement": " "}, "handbook_references": ["ITEM-G-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 10, 400, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "description", "cleanup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-G-002', 'Standardize Unit/Dimension Spacing in Descriptions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ITEM_DESCRIPTION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Standardize spacing around units, dimensions, and symbols so there is exactly one space between a number and its unit of measure.',
 '10mm or 10  mm', '10 mm',
 'Consistent spacing improves readability and allows pattern-based matching in the rule engine.',
 'REGEX',
 '{"type": "regex_replacement", "config": {"patterns": [{"find": "([0-9]+)\\s*([a-zA-Z]+)", "replace": "\\1 \\2", "description": "Insert single space between number and unit"}, {"find": "\\s{2,}", "replace": " ", "description": "Collapse multiple spaces to one"}], "apply_to_fields": ["item_description", "long_description"]}, "handbook_references": ["ITEM-G-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 11, 401, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "description", "spacing", "units", "regex", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-G-003', 'Remove Lifecycle Notes from Item Descriptions',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ITEM_DESCRIPTION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Detect and remove lifecycle notes such as "Old", "Do not use", or "Test" from the main item description. Move this information to the item status or notes field instead.',
 '10 mm Hex Bolt (DO NOT USE)', 'Item Description: "10 mm Hex Bolt"; Status/Note carries "Do not use"',
 'Descriptions should describe the item itself. Lifecycle and usage flags must be controlled via separate item attributes.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"lifecycle_patterns": ["DO NOT USE", "DO NOT ORDER", "OLD", "OBSOLETE", "TEST", "SAMPLE", "DEPRECATED", "N/A - OLD", "NOT IN USE"], "extraction_mode": "MOVE_TO_NOTES", "target_notes_field": "item_notes", "set_status_field": "lifecycle_flag", "set_status_value": "REVIEW_REQUIRED", "case_sensitive": false}, "handbook_references": ["ITEM-G-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 12, 402, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "description", "lifecycle", "status", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-G-004', 'Align Description to Structured Pattern (Size-Type-Material-Finish)',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ITEM_DESCRIPTION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Where practical, align item descriptions to a simple standard pattern (for example, [Size] [Type] [Material] [Finish]) for major product families.',
 'Bolt, Hex, 10 mm, SS 304', '10 mm Hex Bolt SS 304',
 'Pattern-based descriptions help users find items quickly and support future automation and analytics.',
 'TRANSFORMATION',
 '{"type": "text_normalization", "config": {"description_template": "{size} {type} {material} {finish}", "pattern_families": ["FASTENERS", "FITTINGS", "CABLES", "ASSEMBLIES"], "apply_when": "pattern_family_matched", "fallback": "KEEP_ORIGINAL", "tag_structured": true, "structured_flag_field": "description_structured"}, "handbook_references": ["ITEM-G-004"], "oracle_fusion_requirement": "RECOMMENDED", "implementation_status": "PENDING_HANDLER"}'::json,
 13, 403, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "description", "pattern", "standardization", "handbook_aligned"]'::jsonb),

-- -------------------------------------------------------
-- B: Item Numbers, Legacy Codes & Cross-References (ITEM-G-010 to ITEM-G-012)
-- -------------------------------------------------------

(gen_random_uuid(), 'ITEM-G-010', 'Preserve Legacy Item Numbers as Cross-References',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Preserve each OpCo legacy item number in a separate "Legacy Item Number" field with an OpCo indicator. Do not reuse legacy numbers as the main Fusion item number if there is any chance of overlap between OpCos.',
 'ATS: "BOLT-10MM"; Dorse: "10MM-HB-SS" (same physical item)', 'Legacy stored as AIRETECH:BOLT-10MM and DORSE:10MM-HB-SS; Fusion item number is separate',
 'Prevents numbering conflicts between OpCos while still allowing users to search and trace by familiar legacy item numbers.',
 'TRANSFORMATION',
 '{"type": "legacy_number_preservation", "config": {"legacy_field": "legacy_item_number", "format": "{opco_code}:{legacy_item_number}", "preserve_original": true, "cross_reference_type": "LEGACY_ITEM_NUMBER"}, "handbook_references": ["ITEM-G-010"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 20, 410, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "legacy_number", "cross_reference", "traceability", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-G-011', 'Apply Group-Wide Fusion Item Numbering Scheme',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Use a single group-wide convention for Fusion item numbers (for example, 8-10 digit numeric codes) so that every item in the catalog has a consistent, non-overlapping internal identifier.',
 'Various legacy formats (BOLT-10MM, 10MM-HB-SS, 0001234)', 'Internal Item Number = "10000010" (numeric, fixed length)',
 'A consistent numbering pattern simplifies integration, training, and future OpCo onboarding.',
 'TRANSFORMATION',
 '{"type": "fusion_numbering", "config": {"format": "numeric", "length": 8, "start_from": 10000000, "auto_generate": true, "scope": "group_wide"}, "handbook_references": ["ITEM-G-011"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 21, 411, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "fusion_number", "numbering", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-G-012', 'Store Customer/Supplier Part Numbers as Cross-References',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_NUMBERING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Store customer part numbers and supplier part numbers as structured cross-references linked to the internal Fusion item number. Do not place them in the core item number field.',
 'Customer PN="CUST-PN-777"; Supplier PN="SUPP-PN-888" placed in item number field', 'Internal Item="10000010"; Cross-ref type=CUSTOMER_PART_NUMBER value="CUST-PN-777"; Cross-ref type=SUPPLIER_PART_NUMBER value="SUPP-PN-888"',
 'Keeps the internal item number clean and avoids confusion between internal, customer, and supplier coding schemes.',
 'TRANSFORMATION',
 '{"type": "cross_reference_assignment", "config": {"cross_reference_types": ["CUSTOMER_PART_NUMBER", "SUPPLIER_PART_NUMBER", "MANUFACTURER_PART_NUMBER"], "target_entity": "item_cross_references", "link_field": "fusion_item_number", "preserve_originals": true}, "handbook_references": ["ITEM-G-012"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 22, 412, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "cross_reference", "customer_pn", "supplier_pn", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- C: Units of Measure (ITEM-UOM-001 to ITEM-UOM-003)
-- -------------------------------------------------------

(gen_random_uuid(), 'ITEM-UOM-001', 'Map Local UOM Variants to Standard Fusion UOM Codes',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_UOM'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Pick a standard Primary UOM from the approved Fusion UOM list (EA, KG, M, L, etc.) and map all local or legacy UOM variants (Nos, Number, PCS, Pcs, Each) to the corresponding standard code.',
 'Primary UOM = "Nos"', 'Primary UOM = "EA"',
 'Fusion''s UOM model expects a controlled list of codes. Too many synonyms cause confusion, ordering errors, and inventory discrepancies.',
 'LOOKUP',
 '{"type": "lookup_replacement", "config": {"lookup_table": "uom_standard_map", "source_field": "primary_uom", "target_field": "primary_uom_standard", "uom_map": {"NOS": "EA", "NUMBER": "EA", "PCS": "EA", "EACH": "EA", "NO": "EA", "UNIT": "EA", "UNITS": "EA", "PC": "EA", "PIECE": "EA", "PIECES": "EA", "KGS": "KG", "KILOGRAM": "KG", "KILOGRAMS": "KG", "GMS": "GM", "GRAM": "GM", "GRAMS": "GM", "MTR": "M", "METER": "M", "METRES": "M", "METERS": "M", "LTR": "L", "LITRE": "L", "LITRES": "L", "LITER": "L", "LITERS": "L"}, "flag_unmapped": true, "unmapped_flag_field": "uom_mapping_status"}, "handbook_references": ["ITEM-UOM-001"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 30, 420, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "uom", "lookup", "standardization", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-UOM-002', 'Validate UOM Conversion Factors',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_UOM'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Define and validate clear conversion factors between all UOMs used for an item (for example, 1 BOX = 10 EA, 1 PALLET = 50 BOX = 500 EA). Flag any item where required conversions are missing or incomplete.',
 '1 BOX defined but no EA conversion factor', '1 BOX = 10 EA; 1 PALLET = 50 BOX = 500 EA (all factors present)',
 'Correct UOM conversions are critical for inventory accuracy, costing, and planning. Missing conversions cause stock level and cost errors.',
 'VALIDATION',
 '{"type": "uom_conversion_validation", "config": {"require_base_uom_conversion": true, "base_uom": "EA", "validate_transitivity": true, "example_chain": "1 BOX = 10 EA; 1 PALLET = 50 BOX = 500 EA", "flag_missing_conversion": true, "missing_flag_field": "uom_conversion_status", "missing_flag_value": "MISSING_CONVERSION"}, "handbook_references": ["ITEM-UOM-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 31, 421, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "uom", "conversion", "validation", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-UOM-003', 'Detect Conflicting UOM Conversion Rates',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_UOM'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Identify and flag any item where the same UOM pair has multiple conflicting conversion rates across OpCos or data sources.',
 'OpCo1: BOX→EA = 10; OpCo2: BOX→EA = 12 for the same item', 'Conflict flagged; business review required before loading',
 'Inconsistent conversion rates quickly create stock and costing discrepancies that are expensive to reverse after go-live.',
 'VALIDATION',
 '{"type": "uom_conversion_validation", "config": {"check_conflicts": true, "group_by": ["item_number", "from_uom", "to_uom"], "conflict_detection": "MULTIPLE_RATES_SAME_PAIR", "flag_conflict": true, "conflict_flag_field": "uom_conflict_status", "conflict_flag_value": "CONFLICTING_RATES", "never_auto_resolve": true}, "handbook_references": ["ITEM-UOM-003"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 32, 422, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "uom", "conflict", "validation", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- D: Item Categories & Product Lines (ITEM-CAT-001, ITEM-CAT-002)
-- -------------------------------------------------------

(gen_random_uuid(), 'ITEM-CAT-001', 'Map Legacy Item Groups to Fusion Category Hierarchy',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ITEM_CATEGORY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Map each legacy item group or product line from every OpCo into a shared Fusion category hierarchy agreed at the group level.',
 'OpCo1 uses "FASTENERS"; OpCo2 uses "BOLTS" for overlapping products', 'Both map into the common Fusion category path "Hardware > Fasteners"',
 'A unified category hierarchy enables consolidated reporting, GL mapping, and spend analysis across all OpCos.',
 'LOOKUP',
 '{"type": "lookup_replacement", "config": {"lookup_table": "item_category_map", "source_field": "legacy_item_group", "target_field": "fusion_category_path", "opco_aware": true, "flag_unmapped": true, "unmapped_flag_field": "category_mapping_status", "unmapped_flag_value": "UNMAPPED"}, "handbook_references": ["ITEM-CAT-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 40, 430, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "category", "product_line", "lookup", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-CAT-002', 'Validate Mandatory Category Assignment for Active Items',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_ITEM_CATEGORY'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Ensure all active, stocked, or revenue-generating items have at least one valid reporting category assigned in the Fusion hierarchy. Flag items with missing or invalid categories.',
 'Standard bolt with no category assigned', 'Bolt mapped under "Hardware > Fasteners" reporting category',
 'Items missing a category will break consolidated reporting and GL analytics at the group level.',
 'VALIDATION',
 '{"type": "completeness_check", "config": {"required_fields": ["fusion_category_path"], "applies_to_statuses": ["ACTIVE", "STOCKED", "REVENUE_GENERATING"], "flag_missing": true, "missing_flag_field": "category_validation_status", "missing_flag_value": "MISSING_CATEGORY", "blocking": false}, "handbook_references": ["ITEM-CAT-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 41, 431, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "category", "validation", "completeness", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- E: Cross-OpCo Item Mapping (ITEM-XOPCO-001, ITEM-XOPCO-002)
-- -------------------------------------------------------

(gen_random_uuid(), 'ITEM-XOPCO-001', 'Align Shared Items to Group-Level Item Template',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_XOPCO_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'For items shared across multiple OpCos, define a common group-level item template covering core description, key attributes, and category. Align all local OpCo items to the template wherever possible.',
 'Standard fan assembly defined differently in ATS and Airetech with divergent attributes', 'Both OpCo items aligned to one group template; local differences in packaging/tax attributes stored as org-level overrides',
 'Supports a unified group catalog while still allowing local differences in packaging or tax-related attributes.',
 'TRANSFORMATION',
 '{"type": "cross_opco_alignment", "config": {"template_source": "group_item_template", "match_on": ["normalized_description", "key_attributes"], "alignment_mode": "ALIGN_TO_TEMPLATE", "preserve_local_overrides": true, "local_override_fields": ["packaging_uom", "tax_category", "local_item_code"], "flag_aligned": true, "aligned_flag_field": "template_alignment_status"}, "handbook_references": ["ITEM-XOPCO-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 50, 440, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "cross_opco", "template", "alignment", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-XOPCO-002', 'Apply Structured Merge vs Variant Decision for Similar Items',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_XOPCO_MAPPING'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Use a structured decision process to determine whether similar items across OpCos should be merged into one Fusion item or kept as separate variants. Never auto-merge without engineering or product owner approval.',
 'Two fan models with slightly different tolerance — one OpCo wants to merge', 'System flags as candidate for review; engineering decides MERGE or KEEP SEPARATE',
 'Avoids over-merging technically different items, which could create quality, warranty, or regulatory compliance issues.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["normalized_description", "material_grade", "tolerance_spec", "primary_uom"], "scoring": {"description_weight": 0.4, "attributes_weight": 0.6}, "threshold": 0.80, "action": "FLAG_FOR_REVIEW", "review_role": "engineering_product_owner", "never_auto_merge": true, "decision_field": "merge_decision", "decision_values": ["MERGE", "KEEP_SEPARATE", "PENDING_REVIEW"]}, "handbook_references": ["ITEM-XOPCO-002"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 51, 441, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "cross_opco", "merge_decision", "variant", "governance", "handbook_required"]'::jsonb),

-- -------------------------------------------------------
-- F: Duplicate Items & Variant Management (ITEM-DUPE-001, ITEM-DUPE-002)
-- -------------------------------------------------------

(gen_random_uuid(), 'ITEM-DUPE-001', 'Identify Potential Duplicate Items Across OpCos',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Identify potential duplicate items by comparing normalized descriptions, key attributes (size, material, rating), and primary UOM across all OpCos in the migration dataset.',
 '"10 mm Hex Bolt SS 304" (OpCo1) and "Bolt Hex 10mm Stainless 304" (OpCo2)', 'Both records flagged as potential duplicates with a high similarity score for engineering review',
 'Reducing unnecessary duplicate items improves catalog quality, simplifies procurement, and reduces inventory carrying costs.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"match_fields": ["normalized_description", "size_attribute", "material_attribute", "primary_uom_standard"], "scoring": {"description_weight": 0.45, "size_weight": 0.25, "material_weight": 0.20, "uom_weight": 0.10}, "threshold": 0.80, "flag_for_review": true, "flag_field": "duplicate_candidate_status", "include_match_score": true, "match_score_field": "duplicate_match_score"}, "handbook_references": ["ITEM-DUPE-001"], "oracle_fusion_requirement": "MANDATORY", "implementation_status": "PENDING_HANDLER"}'::json,
 200, 450, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "deduplication", "matching", "catalog_quality", "handbook_required"]'::jsonb),

(gen_random_uuid(), 'ITEM-DUPE-002', 'Flag Duplicate Item Candidates for Engineering Review',
 (SELECT id FROM rule_categories WHERE category_code = 'DC_DEDUPLICATION'),
 (SELECT id FROM rule_scopes WHERE scope_code = 'DC_ITEM'),
 'Send duplicate item candidates to engineering or product owners for review and explicit decision. Do not auto-merge items without approval.',
 'Two records flagged as 0.90 similarity score', 'Sent to engineering/product owner; decision recorded as MERGE or KEEP SEPARATE',
 'Item consolidation must be controlled by engineering and product experts because it directly affects design, costing, quality, and warranty.',
 'VALIDATION',
 '{"type": "duplicate_detection", "config": {"action": "FLAG_FOR_REVIEW", "never_auto_merge": true, "assign_to": "engineering_product_owner", "include_match_score": true, "decision_field": "duplicate_review_decision", "decision_values": ["MERGE", "KEEP_SEPARATE", "PENDING"], "audit_trail": true}, "handbook_references": ["ITEM-DUPE-002"], "oracle_fusion_requirement": "MANDATORY"}'::json,
 201, 451, false, 'ACTIVE', '1.0', 'Data Governance', 'Data Engineering', 'SYSTEM', 'SYSTEM',
 '["ORACLE_FUSION"]'::jsonb, '["ITEM"]'::jsonb,
 '["item", "deduplication", "review", "engineering", "governance", "handbook_required"]'::jsonb)

ON CONFLICT (rule_code) DO NOTHING;


COMMIT;

-- ============================================================================
-- End of 15-seed-platformdb-rules-item.sql
-- 16 rules seeded: ITEM-G-001..004, ITEM-G-010..012, ITEM-UOM-001..003,
--                  ITEM-CAT-001..002, ITEM-XOPCO-001..002, ITEM-DUPE-001..002
-- 4 new categories: DC_ITEM_DESCRIPTION, DC_UOM, DC_ITEM_CATEGORY, DC_XOPCO_MAPPING
-- 1 new scope:      DC_ITEM
-- ============================================================================
