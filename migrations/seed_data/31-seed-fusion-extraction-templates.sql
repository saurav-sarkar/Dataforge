-- =============================================================================
-- Seed Data: Fusion Extraction Templates (Phase 6)
--
-- 31 BIP SQL templates for extracting Oracle Fusion Cloud configuration data
-- via DFMiner's BIP pipeline into the ref_fusion_* tables (Phase 3).
--
-- Each template defines:
--   - BIP SQL to execute against Fusion (via DBMS_XMLGEN.GETXML(:p_sql))
--   - Column mapping from BIP result columns to ref_fusion_* table columns
--   - Target table and model for data landing
--   - Natural keys for dedup/upsert
--
-- Run: psql -d dataforge_platform -f 31-seed-fusion-extraction-templates.sql
-- =============================================================================

-- Idempotent: skip if templates already exist
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM fusion_extraction_templates LIMIT 1) THEN
        RAISE NOTICE 'fusion_extraction_templates already seeded — skipping';
        RETURN;
    END IF;

-- =============================================================================
-- 4.1  Enterprise Structure (5)
-- =============================================================================

INSERT INTO fusion_extraction_templates (
    id, object_name, object_category, display_name, description,
    bip_sql_template, source_tables, column_mapping, natural_keys,
    target_table, target_model, conflict_columns,
    display_order, is_active, bip_service, estimated_rows
) VALUES

-- 1. LEDGER
(
    gen_random_uuid(), 'LEDGER', 'ENTERPRISE_STRUCTURE', 'General Ledgers',
    'Extracts all GL ledger definitions including currency, COA, and calendar assignments.',
    'SELECT GL.NAME AS LEDGER_NAME, GL.SHORT_NAME AS LEDGER_SHORT_NAME, GL.LEDGER_CATEGORY_CODE AS LEDGER_TYPE, GL.CURRENCY_CODE, GL.CHART_OF_ACCOUNTS_ID, GL.PERIOD_SET_NAME AS CALENDAR_NAME, GL.ACCOUNTED_PERIOD_TYPE AS PERIOD_TYPE, GL.DESCRIPTION FROM GL_LEDGERS GL WHERE GL.LEDGER_CATEGORY_CODE IN (''PRIMARY'', ''SECONDARY'', ''REPORTING'')',
    '["GL_LEDGERS"]',
    '{"LEDGER_NAME": "ledger_name", "LEDGER_SHORT_NAME": "ledger_short_name", "LEDGER_TYPE": "ledger_type", "CURRENCY_CODE": "currency_code", "CALENDAR_NAME": "calendar_name", "PERIOD_TYPE": "period_type", "DESCRIPTION": "description"}',
    '["ledger_name"]',
    'ref_fusion_ledger', 'RefFusionLedger', '["snapshot_id", "ledger_name"]',
    1, true, 'FSCM', 'LOW'
),

-- 2. LEGAL_ENTITY
(
    gen_random_uuid(), 'LEGAL_ENTITY', 'ENTERPRISE_STRUCTURE', 'Legal Entities',
    'Extracts legal entity profiles with registration details from XLE tables.',
    'SELECT XEP.NAME AS LEGAL_ENTITY_NAME, XEP.LEGAL_ENTITY_IDENTIFIER, XEP.TERRITORY_CODE AS COUNTRY_CODE, XR.REGISTRATION_NUMBER, XEP.LEGAL_ENTITY_TYPE_LOOKUP_CODE AS LEGAL_ENTITY_TYPE, XEP.EFFECTIVE_FROM AS START_DATE, XEP.EFFECTIVE_TO AS END_DATE, XEP.TRANSACTING_ENTITY_FLAG AS DESCRIPTION FROM XLE_ENTITY_PROFILES XEP LEFT JOIN XLE_REGISTRATIONS XR ON XR.SOURCE_ID = XEP.LEGAL_ENTITY_ID AND XR.SOURCE_TABLE = ''XLE_ENTITY_PROFILES''',
    '["XLE_ENTITY_PROFILES", "XLE_REGISTRATIONS"]',
    '{"LEGAL_ENTITY_NAME": "legal_entity_name", "LEGAL_ENTITY_IDENTIFIER": "legal_entity_identifier", "COUNTRY_CODE": "country_code", "REGISTRATION_NUMBER": "registration_number", "LEGAL_ENTITY_TYPE": "legal_entity_type", "START_DATE": "start_date", "END_DATE": "end_date", "DESCRIPTION": "description"}',
    '["legal_entity_name"]',
    'ref_fusion_legal_entity', 'RefFusionLegalEntity', '["snapshot_id", "legal_entity_name"]',
    2, true, 'FSCM', 'LOW'
),

-- 3. BUSINESS_UNIT
(
    gen_random_uuid(), 'BUSINESS_UNIT', 'ENTERPRISE_STRUCTURE', 'Business Units',
    'Extracts all business unit definitions with type and status.',
    'SELECT BU.BU_NAME, BU.SHORT_NAME AS BU_SHORT_NAME, BU_TYPE.CLASSIFICATION_CODE AS BU_TYPE, BU.MANAGER_NAME, BU.STATUS, BU.DATE_FROM AS START_DATE, BU.DATE_TO AS END_DATE, BU.DESCRIPTION FROM FUN_ALL_BUSINESS_UNITS_V BU LEFT JOIN HR_ORG_UNIT_CLASSIFICATIONS_F BU_TYPE ON BU_TYPE.ORGANIZATION_ID = BU.BU_ID AND BU_TYPE.EFFECTIVE_START_DATE <= SYSDATE AND BU_TYPE.EFFECTIVE_END_DATE >= SYSDATE',
    '["FUN_ALL_BUSINESS_UNITS_V", "HR_ORG_UNIT_CLASSIFICATIONS_F"]',
    '{"BU_NAME": "bu_name", "BU_SHORT_NAME": "bu_short_name", "BU_TYPE": "bu_type", "MANAGER_NAME": "manager_name", "STATUS": "status", "START_DATE": "start_date", "END_DATE": "end_date", "DESCRIPTION": "description"}',
    '["bu_name"]',
    'ref_fusion_business_unit', 'RefFusionBusinessUnit', '["snapshot_id", "bu_name"]',
    3, true, 'FSCM', 'LOW'
),

-- 4. BU_LE_MAP
(
    gen_random_uuid(), 'BU_LE_MAP', 'ENTERPRISE_STRUCTURE', 'BU-Legal Entity Mapping',
    'Extracts the effective-dated mapping between Business Units and Legal Entities.',
    'SELECT BU.BU_NAME, XEP.NAME AS LEGAL_ENTITY_NAME, BU.DATE_FROM AS EFFECTIVE_START_DATE, BU.DATE_TO AS EFFECTIVE_END_DATE FROM FUN_ALL_BUSINESS_UNITS_V BU JOIN XLE_ENTITY_PROFILES XEP ON XEP.LEGAL_ENTITY_ID = BU.LEGAL_ENTITY_ID',
    '["FUN_ALL_BUSINESS_UNITS_V", "XLE_ENTITY_PROFILES"]',
    '{"BU_NAME": "_lookup_bu_id", "LEGAL_ENTITY_NAME": "_lookup_legal_entity_id", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date"}',
    '["_lookup_bu_id", "_lookup_legal_entity_id"]',
    'ref_fusion_bu_le_map', 'RefFusionBuLeMap', '["snapshot_id", "bu_id", "legal_entity_id"]',
    4, true, 'FSCM', 'LOW'
),

-- 5. LEDGER_LE_MAP
(
    gen_random_uuid(), 'LEDGER_LE_MAP', 'ENTERPRISE_STRUCTURE', 'Ledger-Legal Entity Mapping',
    'Extracts the mapping between Ledgers and Legal Entities from GL_LEDGER_LE_BSV_SPECIFIC_V.',
    'SELECT GL.NAME AS LEDGER_NAME, XEP.NAME AS LEGAL_ENTITY_NAME, GLBS.EFFECTIVE_START_DATE, GLBS.EFFECTIVE_END_DATE FROM GL_LEDGER_LE_BSV_SPECIFIC_V GLBS JOIN GL_LEDGERS GL ON GL.LEDGER_ID = GLBS.LEDGER_ID JOIN XLE_ENTITY_PROFILES XEP ON XEP.LEGAL_ENTITY_ID = GLBS.LEGAL_ENTITY_ID',
    '["GL_LEDGER_LE_BSV_SPECIFIC_V", "GL_LEDGERS", "XLE_ENTITY_PROFILES"]',
    '{"LEDGER_NAME": "_lookup_ledger_id", "LEGAL_ENTITY_NAME": "_lookup_legal_entity_id", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date"}',
    '["_lookup_ledger_id", "_lookup_legal_entity_id"]',
    'ref_fusion_ledger_le_map', 'RefFusionLedgerLeMap', '["snapshot_id", "ledger_id", "legal_entity_id"]',
    5, true, 'FSCM', 'LOW'
),

-- =============================================================================
-- 4.2  Code Sets & Values (4)
-- =============================================================================

-- 6. CODE_SET
(
    gen_random_uuid(), 'CODE_SET', 'CODE_SETS_VALUES', 'Lookup Types & Value Sets',
    'Extracts FND lookup types used across Fusion modules.',
    'SELECT FLT.LOOKUP_TYPE AS CODE_SET_KEY, ''LOOKUP'' AS KIND, FLT.MEANING AS DISPLAY_NAME, FLT.MODULE_ID AS MODULE, FLT.DESCRIPTION FROM FND_LOOKUP_TYPES_VL FLT WHERE FLT.CUSTOMIZATION_LEVEL IN (''U'', ''E'')',
    '["FND_LOOKUP_TYPES_VL"]',
    '{"CODE_SET_KEY": "code_set_key", "KIND": "kind", "DISPLAY_NAME": "display_name", "MODULE": "module", "DESCRIPTION": "description"}',
    '["code_set_key"]',
    'ref_fusion_code_set', 'RefFusionCodeSet', '["snapshot_id", "code_set_key"]',
    6, true, 'FSCM', 'MEDIUM'
),

-- 7. CODE_VALUE
(
    gen_random_uuid(), 'CODE_VALUE', 'CODE_SETS_VALUES', 'Lookup Values',
    'Extracts individual lookup values from FND_LOOKUP_VALUES_VL.',
    'SELECT FLV.LOOKUP_TYPE AS CODE_SET_KEY, FLV.LOOKUP_CODE AS CODE, FLV.MEANING, FLV.DESCRIPTION, FLV.TAG, FLV.DISPLAY_SEQUENCE, FLV.START_DATE_ACTIVE AS EFFECTIVE_START_DATE, FLV.END_DATE_ACTIVE AS EFFECTIVE_END_DATE, FLV.ENABLED_FLAG AS IS_ENABLED FROM FND_LOOKUP_VALUES_VL FLV',
    '["FND_LOOKUP_VALUES_VL"]',
    '{"CODE_SET_KEY": "_lookup_code_set_id", "CODE": "code", "MEANING": "meaning", "DESCRIPTION": "description", "TAG": "tag", "DISPLAY_SEQUENCE": "display_sequence", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date", "IS_ENABLED": "is_enabled"}',
    '["_lookup_code_set_id", "code"]',
    'ref_fusion_code_value', 'RefFusionCodeValue', '["code_set_id", "code"]',
    7, true, 'FSCM', 'HIGH'
),

-- 8. CODE_VALUE_ALIAS
(
    gen_random_uuid(), 'CODE_VALUE_ALIAS', 'CODE_SETS_VALUES', 'Code Value Aliases',
    'Derived alias records for code values — maps source system codes to Fusion lookup codes.',
    'SELECT FLV.LOOKUP_TYPE AS CODE_SET_KEY, FLV.LOOKUP_CODE AS CODE, FLV.TAG AS ALIAS_TEXT, ''SOURCE_CODE'' AS ALIAS_TYPE FROM FND_LOOKUP_VALUES_VL FLV WHERE FLV.TAG IS NOT NULL',
    '["FND_LOOKUP_VALUES_VL"]',
    '{"CODE_SET_KEY": "_lookup_code_value_id_via_set_and_code", "ALIAS_TEXT": "alias_text", "ALIAS_TYPE": "alias_type"}',
    '["_lookup_code_value_id", "alias_text"]',
    'ref_fusion_code_value_alias', 'RefFusionCodeValueAlias', '["code_value_id", "alias_text"]',
    8, true, 'FSCM', 'MEDIUM'
),

-- 9. CODE_VALUE_ATTR
(
    gen_random_uuid(), 'CODE_VALUE_ATTR', 'CODE_SETS_VALUES', 'Code Value Attributes',
    'Extracts extension attributes on lookup values (ATTRIBUTE1-15 from FND_LOOKUP_VALUES_VL).',
    'SELECT FLV.LOOKUP_TYPE AS CODE_SET_KEY, FLV.LOOKUP_CODE AS CODE, ''ATTRIBUTE1'' AS ATTR_KEY, FLV.ATTRIBUTE1 AS ATTR_VALUE, ''STRING'' AS ATTR_TYPE FROM FND_LOOKUP_VALUES_VL FLV WHERE FLV.ATTRIBUTE1 IS NOT NULL',
    '["FND_LOOKUP_VALUES_VL"]',
    '{"CODE_SET_KEY": "_lookup_code_value_id_via_set_and_code", "ATTR_KEY": "attr_key", "ATTR_VALUE": "attr_value", "ATTR_TYPE": "attr_type"}',
    '["_lookup_code_value_id", "attr_key"]',
    'ref_fusion_code_value_attr', 'RefFusionCodeValueAttr', '["code_value_id", "attr_key"]',
    9, true, 'FSCM', 'MEDIUM'
),

-- =============================================================================
-- 4.3  Hierarchies (3)
-- =============================================================================

-- 10. HIERARCHY
(
    gen_random_uuid(), 'HIERARCHY', 'HIERARCHIES', 'Hierarchy Definitions',
    'Extracts hierarchy/tree version definitions from FND_TREE_VERSION_VL.',
    'SELECT TV.TREE_STRUCTURE_CODE || ''.'' || TV.TREE_CODE || ''.'' || TV.TREE_VERSION_ID AS HIERARCHY_KEY, TS.TREE_STRUCTURE_CODE AS KIND, TV.TREE_CODE AS HIERARCHY_NAME, TV.VERSION_NAME, TV.EFFECTIVE_START_DATE, TV.EFFECTIVE_END_DATE, TV.DESCRIPTION, TV.STATUS AS IS_ENABLED FROM FND_TREE_VERSION_VL TV JOIN FND_TREE_STRUCTURE_VL TS ON TS.TREE_STRUCTURE_CODE = TV.TREE_STRUCTURE_CODE',
    '["FND_TREE_VERSION_VL", "FND_TREE_STRUCTURE_VL"]',
    '{"HIERARCHY_KEY": "hierarchy_key", "KIND": "kind", "HIERARCHY_NAME": "hierarchy_name", "VERSION_NAME": "version_name", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date", "DESCRIPTION": "description", "IS_ENABLED": "is_enabled"}',
    '["hierarchy_key"]',
    'ref_fusion_hierarchy', 'RefFusionHierarchy', '["snapshot_id", "hierarchy_key"]',
    10, true, 'FSCM', 'MEDIUM'
),

-- 11. HIERARCHY_NODE
(
    gen_random_uuid(), 'HIERARCHY_NODE', 'HIERARCHIES', 'Hierarchy Nodes',
    'Extracts tree nodes from FND_TREE_NODE for all active tree versions.',
    'SELECT TV.TREE_STRUCTURE_CODE || ''.'' || TV.TREE_CODE || ''.'' || TV.TREE_VERSION_ID AS HIERARCHY_KEY, TN.PK1_START_VALUE AS NODE_CODE, TN.PK1_START_VALUE AS NODE_NAME, CASE WHEN TN.PARENT_TREE_NODE_ID IS NULL THEN ''ROOT'' ELSE ''DETAIL'' END AS NODE_TYPE, CASE WHEN TN.TREE_NODE_ID IN (SELECT PARENT_TREE_NODE_ID FROM FND_TREE_NODE WHERE TREE_VERSION_ID = TN.TREE_VERSION_ID) THEN ''false'' ELSE ''true'' END AS IS_LEAF FROM FND_TREE_NODE TN JOIN FND_TREE_VERSION_VL TV ON TV.TREE_VERSION_ID = TN.TREE_VERSION_ID',
    '["FND_TREE_NODE", "FND_TREE_VERSION_VL"]',
    '{"HIERARCHY_KEY": "_lookup_hierarchy_id", "NODE_CODE": "node_code", "NODE_NAME": "node_name", "NODE_TYPE": "node_type", "IS_LEAF": "is_leaf"}',
    '["_lookup_hierarchy_id", "node_code"]',
    'ref_fusion_hierarchy_node', 'RefFusionHierarchyNode', '["hierarchy_id", "node_code"]',
    11, true, 'FSCM', 'HIGH'
),

-- 12. HIERARCHY_EDGE
(
    gen_random_uuid(), 'HIERARCHY_EDGE', 'HIERARCHIES', 'Hierarchy Edges (Parent-Child)',
    'Extracts parent-child relationships from FND_TREE_NODE.',
    'SELECT TV.TREE_STRUCTURE_CODE || ''.'' || TV.TREE_CODE || ''.'' || TV.TREE_VERSION_ID AS HIERARCHY_KEY, PARENT_TN.PK1_START_VALUE AS PARENT_NODE_CODE, TN.PK1_START_VALUE AS CHILD_NODE_CODE, TN.DEPTH, TN.DISPLAY_ORDER AS SORT_ORDER FROM FND_TREE_NODE TN JOIN FND_TREE_NODE PARENT_TN ON PARENT_TN.TREE_NODE_ID = TN.PARENT_TREE_NODE_ID AND PARENT_TN.TREE_VERSION_ID = TN.TREE_VERSION_ID JOIN FND_TREE_VERSION_VL TV ON TV.TREE_VERSION_ID = TN.TREE_VERSION_ID WHERE TN.PARENT_TREE_NODE_ID IS NOT NULL',
    '["FND_TREE_NODE", "FND_TREE_VERSION_VL"]',
    '{"HIERARCHY_KEY": "_lookup_hierarchy_id", "PARENT_NODE_CODE": "_lookup_parent_node_id", "CHILD_NODE_CODE": "_lookup_child_node_id", "DEPTH": "depth", "SORT_ORDER": "sort_order"}',
    '["_lookup_hierarchy_id", "_lookup_parent_node_id", "_lookup_child_node_id"]',
    'ref_fusion_hierarchy_edge', 'RefFusionHierarchyEdge', '["hierarchy_id", "parent_node_id", "child_node_id"]',
    12, true, 'FSCM', 'HIGH'
),

-- =============================================================================
-- 4.4  Chart of Accounts (3)
-- =============================================================================

-- 13. COA
(
    gen_random_uuid(), 'COA', 'CHART_OF_ACCOUNTS', 'Chart of Accounts',
    'Extracts Chart of Accounts definitions with segment separator and count.',
    'SELECT FSG.ID_FLEX_STRUCTURE_NAME AS COA_NAME, ''GL'' AS COA_TYPE, FSG.CONCATENATED_SEGMENT_DELIMITER AS SEGMENT_SEPARATOR, (SELECT COUNT(*) FROM FND_ID_FLEX_SEGMENTS_VL SEG WHERE SEG.ID_FLEX_NUM = FSG.ID_FLEX_NUM AND SEG.APPLICATION_ID = FSG.APPLICATION_ID AND SEG.ID_FLEX_CODE = FSG.ID_FLEX_CODE) AS NUM_SEGMENTS, FSG.DESCRIPTION FROM FND_ID_FLEX_STRUCTURES_VL FSG WHERE FSG.ID_FLEX_CODE = ''GL#''',
    '["FND_ID_FLEX_STRUCTURES_VL", "FND_ID_FLEX_SEGMENTS_VL"]',
    '{"COA_NAME": "coa_name", "COA_TYPE": "coa_type", "SEGMENT_SEPARATOR": "segment_separator", "NUM_SEGMENTS": "num_segments", "DESCRIPTION": "description"}',
    '["coa_name"]',
    'ref_fusion_coa', 'RefFusionCoa', '["snapshot_id", "coa_name"]',
    13, true, 'FSCM', 'LOW'
),

-- 14. COA_SEGMENT
(
    gen_random_uuid(), 'COA_SEGMENT', 'CHART_OF_ACCOUNTS', 'COA Segments',
    'Extracts individual segments within each Chart of Accounts.',
    'SELECT FSG.ID_FLEX_STRUCTURE_NAME AS COA_NAME, SEG.SEGMENT_NUM AS SEGMENT_NUMBER, SEG.SEGMENT_NAME, SEG.FORM_LEFT_PROMPT AS SEGMENT_LABEL, SEG.FLEX_VALUE_SET_ID AS VALUE_SET_KEY, SEG.DISPLAY_SIZE AS MAX_LENGTH, CASE WHEN QU.SEGMENT_ATTRIBUTE_TYPE IS NOT NULL THEN ''true'' ELSE ''false'' END AS IS_QUALIFIER, QU.SEGMENT_ATTRIBUTE_TYPE AS QUALIFIER_TYPE, SEG.DESCRIPTION FROM FND_ID_FLEX_SEGMENTS_VL SEG JOIN FND_ID_FLEX_STRUCTURES_VL FSG ON FSG.ID_FLEX_NUM = SEG.ID_FLEX_NUM AND FSG.APPLICATION_ID = SEG.APPLICATION_ID LEFT JOIN GL_SEGMENT_QUALIFIERS QU ON QU.SEGMENT_ATTRIBUTE_TYPE IN (''GL_ACCOUNT'', ''GL_BALANCING'', ''FA_COST_CTR'', ''GL_INTERCOMPANY'') AND QU.APPLICATION_COLUMN_NAME = SEG.APPLICATION_COLUMN_NAME WHERE SEG.ID_FLEX_CODE = ''GL#''',
    '["FND_ID_FLEX_SEGMENTS_VL", "FND_ID_FLEX_STRUCTURES_VL", "GL_SEGMENT_QUALIFIERS"]',
    '{"COA_NAME": "_lookup_coa_id", "SEGMENT_NUMBER": "segment_number", "SEGMENT_NAME": "segment_name", "SEGMENT_LABEL": "segment_label", "VALUE_SET_KEY": "value_set_key", "MAX_LENGTH": "max_length", "IS_QUALIFIER": "is_qualifier", "QUALIFIER_TYPE": "qualifier_type", "DESCRIPTION": "description"}',
    '["_lookup_coa_id", "segment_number"]',
    'ref_fusion_coa_segment', 'RefFusionCoaSegment', '["coa_id", "segment_number"]',
    14, true, 'FSCM', 'LOW'
),

-- 15. SEGMENT_VALUE
(
    gen_random_uuid(), 'SEGMENT_VALUE', 'CHART_OF_ACCOUNTS', 'Segment Values',
    'Extracts individual values for each COA segment from FND_FLEX_VALUES_VL.',
    'SELECT SEG.SEGMENT_NAME, FV.VALUE AS VALUE, FV.DESCRIPTION, FV.COMPILED_VALUE_ATTRIBUTES AS ACCOUNT_TYPE, FV.START_DATE_ACTIVE AS EFFECTIVE_START_DATE, FV.END_DATE_ACTIVE AS EFFECTIVE_END_DATE, FV.ENABLED_FLAG AS IS_ENABLED, FV.SUMMARY_FLAG AS IS_SUMMARY FROM FND_FLEX_VALUES_VL FV JOIN FND_ID_FLEX_SEGMENTS_VL SEG ON SEG.FLEX_VALUE_SET_ID = FV.FLEX_VALUE_SET_ID WHERE SEG.ID_FLEX_CODE = ''GL#''',
    '["FND_FLEX_VALUES_VL", "FND_ID_FLEX_SEGMENTS_VL"]',
    '{"SEGMENT_NAME": "_lookup_segment_id", "VALUE": "value", "DESCRIPTION": "description", "ACCOUNT_TYPE": "account_type", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date", "IS_ENABLED": "is_enabled", "IS_SUMMARY": "is_summary"}',
    '["_lookup_segment_id", "value"]',
    'ref_fusion_segment_value', 'RefFusionSegmentValue', '["segment_id", "value"]',
    15, true, 'FSCM', 'HIGH'
),

-- =============================================================================
-- 4.5  Geography (1)
-- =============================================================================

-- 16. LOCATION
(
    gen_random_uuid(), 'LOCATION', 'GEOGRAPHY', 'Locations',
    'Extracts HR and inventory locations with full address details.',
    'SELECT PL.LOCATION_CODE, PL.LOCATION_NAME, PL.INTERNAL_LOCATION_CODE AS LOCATION_TYPE, PL.ADDRESS_LINE_1, PL.ADDRESS_LINE_2, PL.TOWN_OR_CITY AS CITY, PL.REGION_1 AS STATE_PROVINCE, PL.POSTAL_CODE, PL.COUNTRY AS COUNTRY_ISO2, PL.REGION_2 AS REGION, PL.TIMEZONE_CODE AS TIMEZONE FROM PER_LOCATIONS PL WHERE PL.ACTIVE_STATUS = ''A''',
    '["PER_LOCATIONS"]',
    '{"LOCATION_CODE": "location_code", "LOCATION_NAME": "location_name", "LOCATION_TYPE": "location_type", "ADDRESS_LINE_1": "address_line_1", "ADDRESS_LINE_2": "address_line_2", "CITY": "city", "STATE_PROVINCE": "state_province", "POSTAL_CODE": "postal_code", "COUNTRY_ISO2": "country_iso2", "REGION": "region", "TIMEZONE": "timezone"}',
    '["location_code"]',
    'ref_fusion_location', 'RefFusionLocation', '["snapshot_id", "location_code"]',
    16, true, 'HCM', 'MEDIUM'
),

-- =============================================================================
-- 4.6  Items & Inventory (5)
-- =============================================================================

-- 17. ITEM_ORG
(
    gen_random_uuid(), 'ITEM_ORG', 'ITEMS_INVENTORY', 'Inventory Organizations',
    'Extracts inventory organization definitions.',
    'SELECT IOP.ORGANIZATION_CODE AS ORG_CODE, IOP.ORGANIZATION_NAME AS ORG_NAME, CASE WHEN IOP.MASTER_ORGANIZATION_ID = IOP.ORGANIZATION_ID THEN ''MASTER'' ELSE ''INVENTORY'' END AS ORG_TYPE, CASE WHEN IOP.MASTER_ORGANIZATION_ID = IOP.ORGANIZATION_ID THEN ''true'' ELSE ''false'' END AS IS_MASTER_ORG, HLA.COUNTRY AS COUNTRY_CODE FROM INV_ORG_PARAMETERS IOP LEFT JOIN HR_LOCATIONS_ALL HLA ON HLA.LOCATION_ID = IOP.LOCATION_ID',
    '["INV_ORG_PARAMETERS", "HR_LOCATIONS_ALL"]',
    '{"ORG_CODE": "org_code", "ORG_NAME": "org_name", "ORG_TYPE": "org_type", "IS_MASTER_ORG": "is_master_org", "COUNTRY_CODE": "country_code"}',
    '["org_code"]',
    'ref_fusion_item_org', 'RefFusionItemOrg', '["snapshot_id", "org_code"]',
    17, true, 'FSCM', 'LOW'
),

-- 18. UOM
(
    gen_random_uuid(), 'UOM', 'ITEMS_INVENTORY', 'Units of Measure',
    'Extracts Fusion units of measure definitions.',
    'SELECT UOM.UOM_CODE, UOM.UNIT_OF_MEASURE AS UOM_NAME, UOM.UOM_CLASS, UOM.BASE_UOM_FLAG AS BASE_UOM_CODE, UOM.DESCRIPTION FROM INV_UNITS_OF_MEASURE_VL UOM WHERE UOM.DISABLE_DATE IS NULL',
    '["INV_UNITS_OF_MEASURE_VL"]',
    '{"UOM_CODE": "uom_code", "UOM_NAME": "uom_name", "UOM_CLASS": "uom_class", "BASE_UOM_CODE": "base_uom_code", "DESCRIPTION": "description"}',
    '["uom_code"]',
    'ref_fusion_uom', 'RefFusionUom', '["snapshot_id", "uom_code"]',
    18, true, 'FSCM', 'LOW'
),

-- 19. UOM_CONVERSION
(
    gen_random_uuid(), 'UOM_CONVERSION', 'ITEMS_INVENTORY', 'UOM Conversions',
    'Extracts UOM conversion factors between units.',
    'SELECT UC.FROM_UOM_CODE AS FROM_UOM, UC.TO_UOM_CODE AS TO_UOM, UC.CONVERSION_RATE AS CONVERSION_FACTOR, UC.FROM_UOM_CLASS AS UOM_CLASS, ''INTRA_CLASS'' AS CONVERSION_TYPE FROM INV_UOM_CONVERSIONS UC WHERE UC.DISABLE_DATE IS NULL',
    '["INV_UOM_CONVERSIONS"]',
    '{"FROM_UOM": "from_uom", "TO_UOM": "to_uom", "CONVERSION_FACTOR": "conversion_factor", "UOM_CLASS": "uom_class", "CONVERSION_TYPE": "conversion_type"}',
    '["from_uom", "to_uom"]',
    'ref_fusion_uom_conversion', 'RefFusionUomConversion', '["snapshot_id", "from_uom", "to_uom"]',
    19, true, 'FSCM', 'MEDIUM'
),

-- 20. CATEGORY_SET
(
    gen_random_uuid(), 'CATEGORY_SET', 'ITEMS_INVENTORY', 'Item Category Sets',
    'Extracts item category set definitions from EGO_CATALOG_GROUPS_V.',
    'SELECT ECG.CATALOG_GROUP_NAME AS CATEGORY_SET_NAME, ECG.ITEM_CREATION_ALLOWED_FLAG AS CONTROL_LEVEL, ECG.DEFAULT_CATEGORY_CODE, ECG.FUNCTIONAL_AREA_ID AS FUNCTIONAL_AREA, ECG.DESCRIPTION FROM EGO_CATALOG_GROUPS_V ECG WHERE ECG.ENABLED_FLAG = ''Y''',
    '["EGO_CATALOG_GROUPS_V"]',
    '{"CATEGORY_SET_NAME": "category_set_name", "CONTROL_LEVEL": "control_level", "DEFAULT_CATEGORY_CODE": "default_category_code", "FUNCTIONAL_AREA": "functional_area", "DESCRIPTION": "description"}',
    '["category_set_name"]',
    'ref_fusion_category_set', 'RefFusionCategorySet', '["snapshot_id", "category_set_name"]',
    20, true, 'FSCM', 'LOW'
),

-- 21. CATEGORY
(
    gen_random_uuid(), 'CATEGORY', 'ITEMS_INVENTORY', 'Item Categories',
    'Extracts individual categories within category sets.',
    'SELECT ECG.CATALOG_GROUP_NAME AS CATEGORY_SET_NAME, EC.CATEGORY_CODE, EC.CATEGORY_NAME, EC.DESCRIPTION FROM EGO_CATEGORIES_V EC JOIN EGO_CATALOG_GROUPS_V ECG ON ECG.CATALOG_GROUP_ID = EC.CATALOG_GROUP_ID WHERE EC.ENABLED_FLAG = ''Y''',
    '["EGO_CATEGORIES_V", "EGO_CATALOG_GROUPS_V"]',
    '{"CATEGORY_SET_NAME": "_lookup_category_set_id", "CATEGORY_CODE": "category_code", "CATEGORY_NAME": "category_name", "DESCRIPTION": "description"}',
    '["_lookup_category_set_id", "category_code"]',
    'ref_fusion_category', 'RefFusionCategory', '["category_set_id", "category_code"]',
    21, true, 'FSCM', 'MEDIUM'
),

-- =============================================================================
-- 4.7  HCM (4)
-- =============================================================================

-- 22. DEPARTMENT
(
    gen_random_uuid(), 'DEPARTMENT', 'HCM', 'Departments',
    'Extracts HCM department/organization units.',
    'SELECT HAOU.SHORT_CODE AS DEPT_CODE, HAOU.NAME AS DEPT_NAME, HAOU.INTERNAL_EXTERNAL_FLAG AS BUSINESS_UNIT_NAME, PL.LOCATION_CODE, HAOU.EFFECTIVE_START_DATE, HAOU.EFFECTIVE_END_DATE FROM HR_ALL_ORGANIZATION_UNITS_F HAOU LEFT JOIN PER_LOCATIONS PL ON PL.LOCATION_ID = HAOU.LOCATION_ID WHERE HAOU.EFFECTIVE_START_DATE <= SYSDATE AND HAOU.EFFECTIVE_END_DATE >= SYSDATE',
    '["HR_ALL_ORGANIZATION_UNITS_F", "PER_LOCATIONS"]',
    '{"DEPT_CODE": "dept_code", "DEPT_NAME": "dept_name", "BUSINESS_UNIT_NAME": "business_unit_name", "LOCATION_CODE": "location_code", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date"}',
    '["dept_code"]',
    'ref_fusion_department', 'RefFusionDepartment', '["snapshot_id", "dept_code"]',
    22, true, 'HCM', 'MEDIUM'
),

-- 23. JOB
(
    gen_random_uuid(), 'JOB', 'HCM', 'Jobs',
    'Extracts HCM job definitions.',
    'SELECT PJ.JOB_CODE, PJ.NAME AS JOB_NAME, PJ.JOB_FAMILY_ID AS JOB_FAMILY, PJ.JOB_FUNCTION_CODE AS JOB_FUNCTION, PJ.REGULAR_TEMPORARY AS REGULAR_TEMPORARY, PJ.FULL_PART_TIME AS FULL_PART_TIME, PJ.EFFECTIVE_START_DATE, PJ.EFFECTIVE_END_DATE FROM PER_JOBS_F PJ WHERE PJ.EFFECTIVE_START_DATE <= SYSDATE AND PJ.EFFECTIVE_END_DATE >= SYSDATE',
    '["PER_JOBS_F"]',
    '{"JOB_CODE": "job_code", "JOB_NAME": "job_name", "JOB_FAMILY": "job_family", "JOB_FUNCTION": "job_function", "REGULAR_TEMPORARY": "regular_temporary", "FULL_PART_TIME": "full_part_time", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date"}',
    '["job_code"]',
    'ref_fusion_job', 'RefFusionJob', '["snapshot_id", "job_code"]',
    23, true, 'HCM', 'MEDIUM'
),

-- 24. GRADE
(
    gen_random_uuid(), 'GRADE', 'HCM', 'Grades',
    'Extracts HCM grade definitions.',
    'SELECT PG.GRADE_CODE, PG.NAME AS GRADE_NAME, PG.GRADE_TYPE AS GRADE_TYPE, PG.SET_ID AS SET_NAME, PG.EFFECTIVE_START_DATE, PG.EFFECTIVE_END_DATE FROM PER_GRADES_F PG WHERE PG.EFFECTIVE_START_DATE <= SYSDATE AND PG.EFFECTIVE_END_DATE >= SYSDATE',
    '["PER_GRADES_F"]',
    '{"GRADE_CODE": "grade_code", "GRADE_NAME": "grade_name", "GRADE_TYPE": "grade_type", "SET_NAME": "set_name", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date"}',
    '["grade_code"]',
    'ref_fusion_grade', 'RefFusionGrade', '["snapshot_id", "grade_code"]',
    24, true, 'HCM', 'LOW'
),

-- 25. POSITION
(
    gen_random_uuid(), 'POSITION', 'HCM', 'Positions',
    'Extracts HCM position definitions with department, job, and grade assignments.',
    'SELECT HP.POSITION_CODE, HP.NAME AS POSITION_NAME, HAOU.SHORT_CODE AS DEPT_CODE, PJ.JOB_CODE, PG.GRADE_CODE, PL.LOCATION_CODE, BU.BU_NAME AS BUSINESS_UNIT_NAME, HP.HEADCOUNT, HP.FTE, HP.EFFECTIVE_START_DATE, HP.EFFECTIVE_END_DATE FROM HR_ALL_POSITIONS_F HP LEFT JOIN HR_ALL_ORGANIZATION_UNITS_F HAOU ON HAOU.ORGANIZATION_ID = HP.ORGANIZATION_ID AND HAOU.EFFECTIVE_START_DATE <= SYSDATE AND HAOU.EFFECTIVE_END_DATE >= SYSDATE LEFT JOIN PER_JOBS_F PJ ON PJ.JOB_ID = HP.JOB_ID AND PJ.EFFECTIVE_START_DATE <= SYSDATE AND PJ.EFFECTIVE_END_DATE >= SYSDATE LEFT JOIN PER_GRADES_F PG ON PG.GRADE_ID = HP.ENTRY_GRADE_ID AND PG.EFFECTIVE_START_DATE <= SYSDATE AND PG.EFFECTIVE_END_DATE >= SYSDATE LEFT JOIN PER_LOCATIONS PL ON PL.LOCATION_ID = HP.LOCATION_ID LEFT JOIN FUN_ALL_BUSINESS_UNITS_V BU ON BU.BU_ID = HP.BUSINESS_UNIT_ID WHERE HP.EFFECTIVE_START_DATE <= SYSDATE AND HP.EFFECTIVE_END_DATE >= SYSDATE',
    '["HR_ALL_POSITIONS_F", "HR_ALL_ORGANIZATION_UNITS_F", "PER_JOBS_F", "PER_GRADES_F", "PER_LOCATIONS", "FUN_ALL_BUSINESS_UNITS_V"]',
    '{"POSITION_CODE": "position_code", "POSITION_NAME": "position_name", "DEPT_CODE": "dept_code", "JOB_CODE": "job_code", "GRADE_CODE": "grade_code", "LOCATION_CODE": "location_code", "BUSINESS_UNIT_NAME": "business_unit_name", "HEADCOUNT": "headcount", "FTE": "fte", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date"}',
    '["position_code"]',
    'ref_fusion_position', 'RefFusionPosition', '["snapshot_id", "position_code"]',
    25, true, 'HCM', 'MEDIUM'
),

-- =============================================================================
-- 4.8  Financial (4)
-- =============================================================================

-- 26. PAYMENT_TERM
(
    gen_random_uuid(), 'PAYMENT_TERM', 'FINANCIAL', 'Payment Terms',
    'Extracts AP payment term definitions.',
    'SELECT ATB.NAME AS TERM_NAME, CASE WHEN ATB.DUE_DAYS = 0 THEN ''IMMEDIATE'' WHEN ATB.DISCOUNT_PERCENT_1 IS NOT NULL THEN ''DISCOUNT'' ELSE ''NET'' END AS TERM_TYPE, ATB.DUE_DAYS, ATB.DISCOUNT_PERCENT_1 AS DISCOUNT_PERCENT, ATB.DISCOUNT_DAYS_1 AS DISCOUNT_DAYS, ATL.DESCRIPTION FROM AP_TERMS_B ATB JOIN AP_TERMS_TL ATL ON ATL.TERM_ID = ATB.TERM_ID AND ATL.LANGUAGE = USERENV(''LANG'') WHERE ATB.ENABLED_FLAG = ''Y''',
    '["AP_TERMS_B", "AP_TERMS_TL"]',
    '{"TERM_NAME": "term_name", "TERM_TYPE": "term_type", "DUE_DAYS": "due_days", "DISCOUNT_PERCENT": "discount_percent", "DISCOUNT_DAYS": "discount_days", "DESCRIPTION": "description"}',
    '["term_name"]',
    'ref_fusion_payment_term', 'RefFusionPaymentTerm', '["snapshot_id", "term_name"]',
    26, true, 'FSCM', 'LOW'
),

-- 27. TAX_CODE
(
    gen_random_uuid(), 'TAX_CODE', 'FINANCIAL', 'Tax Codes',
    'Extracts tax rate/code definitions from ZX_RATES_B.',
    'SELECT ZR.TAX_RATE_CODE AS TAX_CODE, ZR.TAX_REGIME_CODE, ZR.TAX AS TAX_NAME, ZR.TAX_STATUS_CODE, ZR.TAX_JURISDICTION_CODE AS TAX_JURISDICTION, ZR.PERCENTAGE_RATE AS TAX_RATE, ZR.TAX_TYPE_CODE AS TAX_TYPE, ZR.CONTENT_OWNER_ID AS COUNTRY_CODE, ZR.EFFECTIVE_FROM AS EFFECTIVE_START_DATE, ZR.EFFECTIVE_TO AS EFFECTIVE_END_DATE, ZR.DESCRIPTION FROM ZX_RATES_B ZR WHERE ZR.ACTIVE_FLAG = ''Y''',
    '["ZX_RATES_B"]',
    '{"TAX_CODE": "tax_code", "TAX_REGIME_CODE": "tax_regime_code", "TAX_NAME": "tax_name", "TAX_STATUS_CODE": "tax_status_code", "TAX_JURISDICTION": "tax_jurisdiction", "TAX_RATE": "tax_rate", "TAX_TYPE": "tax_type", "COUNTRY_CODE": "country_code", "EFFECTIVE_START_DATE": "effective_start_date", "EFFECTIVE_END_DATE": "effective_end_date", "DESCRIPTION": "description"}',
    '["tax_code"]',
    'ref_fusion_tax_code', 'RefFusionTaxCode', '["snapshot_id", "tax_code"]',
    27, true, 'FSCM', 'MEDIUM'
),

-- 28. BANK
(
    gen_random_uuid(), 'BANK', 'FINANCIAL', 'Banks',
    'Extracts bank definitions from CE_BANKS_V.',
    'SELECT CB.BANK_NAME, CB.BANK_NUMBER, CB.BANK_CODE, CB.COUNTRY AS COUNTRY_CODE, CB.INSTITUTION_TYPE, CB.DESCRIPTION FROM CE_BANKS_V CB WHERE CB.END_DATE IS NULL OR CB.END_DATE >= SYSDATE',
    '["CE_BANKS_V"]',
    '{"BANK_NAME": "bank_name", "BANK_NUMBER": "bank_number", "BANK_CODE": "bank_code", "COUNTRY_CODE": "country_code", "INSTITUTION_TYPE": "institution_type", "DESCRIPTION": "description"}',
    '["bank_name"]',
    'ref_fusion_bank', 'RefFusionBank', '["snapshot_id", "bank_name"]',
    28, true, 'FSCM', 'LOW'
),

-- 29. BANK_BRANCH
(
    gen_random_uuid(), 'BANK_BRANCH', 'FINANCIAL', 'Bank Branches',
    'Extracts bank branch definitions with SWIFT/IFSC/sort codes.',
    'SELECT CB.BANK_NAME, CBB.BRANCH_NAME, CBB.BRANCH_NUMBER, CBB.EFT_SWIFT_CODE AS SWIFT_CODE, CBB.EFT_USER_NUMBER AS IFSC_CODE, CBB.BANK_BRANCH_NAME_ALT AS SORT_CODE, CBB.RFC_IDENTIFIER AS ROUTING_NUMBER, CBB.ADDRESS_LINE_1, CBB.CITY, CBB.COUNTRY AS COUNTRY_CODE FROM CE_BANK_BRANCHES_V CBB JOIN CE_BANKS_V CB ON CB.BANK_PARTY_ID = CBB.BANK_PARTY_ID WHERE CBB.END_DATE IS NULL OR CBB.END_DATE >= SYSDATE',
    '["CE_BANK_BRANCHES_V", "CE_BANKS_V"]',
    '{"BANK_NAME": "_lookup_bank_id", "BRANCH_NAME": "branch_name", "BRANCH_NUMBER": "branch_number", "SWIFT_CODE": "swift_code", "IFSC_CODE": "ifsc_code", "SORT_CODE": "sort_code", "ROUTING_NUMBER": "routing_number", "ADDRESS_LINE_1": "address_line_1", "CITY": "city", "COUNTRY_CODE": "country_code"}',
    '["_lookup_bank_id", "branch_name"]',
    'ref_fusion_bank_branch', 'RefFusionBankBranch', '["bank_id", "branch_name"]',
    29, true, 'FSCM', 'LOW'
),

-- =============================================================================
-- 4.9  Flexfields (2)
-- =============================================================================

-- 30. FLEXFIELD
(
    gen_random_uuid(), 'FLEXFIELD', 'FLEXFIELDS', 'Flexfield Definitions',
    'Extracts DFF and KFF definitions from FND flexfield views.',
    'SELECT FDF.DESCRIPTIVE_FLEXFIELD_CODE AS FLEXFIELD_CODE, FDF.DESCRIPTIVE_FLEXFIELD_NAME AS FLEXFIELD_NAME, FDF.APPLICATION_TABLE_NAME AS ENTITY_NAME, ''DFF'' AS FLEXFIELD_TYPE, FDF.MODULE_ID AS MODULE, FDF.CONTEXT_COLUMN_NAME AS CONTEXT_SEGMENT_NAME, FDF.DESCRIPTION FROM FND_DF_FLEXFIELDS_VL FDF WHERE FDF.ENABLED_FLAG = ''Y''',
    '["FND_DF_FLEXFIELDS_VL"]',
    '{"FLEXFIELD_CODE": "flexfield_code", "FLEXFIELD_NAME": "flexfield_name", "ENTITY_NAME": "entity_name", "FLEXFIELD_TYPE": "flexfield_type", "MODULE": "module", "CONTEXT_SEGMENT_NAME": "context_segment_name", "DESCRIPTION": "description"}',
    '["flexfield_code"]',
    'ref_fusion_flexfield', 'RefFusionFlexfield', '["snapshot_id", "flexfield_code"]',
    30, true, 'FSCM', 'MEDIUM'
),

-- 31. FLEXFIELD_SEGMENT
(
    gen_random_uuid(), 'FLEXFIELD_SEGMENT', 'FLEXFIELDS', 'Flexfield Segments',
    'Extracts individual segments within DFF/KFF definitions.',
    'SELECT FDS.DESCRIPTIVE_FLEXFIELD_CODE AS FLEXFIELD_CODE, FDS.END_USER_COLUMN_NAME AS SEGMENT_CODE, FDS.SEGMENT_NAME, FDS.SEGMENT_SEQUENCE AS SEGMENT_NUMBER, FDS.APPLICATION_COLUMN_NAME AS COLUMN_NAME, FDS.FLEX_VALUE_SET_ID AS VALUE_SET_KEY, FDS.DATA_TYPE, FDS.MAXIMUM_SIZE AS MAX_LENGTH, CASE WHEN FDS.REQUIRED_FLAG = ''Y'' THEN ''true'' ELSE ''false'' END AS IS_REQUIRED, CASE WHEN FDS.DISPLAY_FLAG = ''Y'' THEN ''true'' ELSE ''false'' END AS IS_DISPLAYED, FDS.DESCRIPTIVE_FLEX_CONTEXT_CODE AS CONTEXT_VALUE, FDS.DEFAULT_VALUE, FDS.DESCRIPTION FROM FND_DF_SEGMENTS_VL FDS WHERE FDS.ENABLED_FLAG = ''Y''',
    '["FND_DF_SEGMENTS_VL"]',
    '{"FLEXFIELD_CODE": "_lookup_flexfield_id", "SEGMENT_CODE": "segment_code", "SEGMENT_NAME": "segment_name", "SEGMENT_NUMBER": "segment_number", "COLUMN_NAME": "column_name", "VALUE_SET_KEY": "value_set_key", "DATA_TYPE": "data_type", "MAX_LENGTH": "max_length", "IS_REQUIRED": "is_required", "IS_DISPLAYED": "is_displayed", "CONTEXT_VALUE": "context_value", "DEFAULT_VALUE": "default_value", "DESCRIPTION": "description"}',
    '["_lookup_flexfield_id", "segment_code"]',
    'ref_fusion_flexfield_segment', 'RefFusionFlexfieldSegment', '["flexfield_id", "segment_code"]',
    31, true, 'FSCM', 'HIGH'
);

RAISE NOTICE 'Inserted 31 fusion extraction templates';

END $$;
