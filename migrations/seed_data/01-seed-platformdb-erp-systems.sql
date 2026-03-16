-- ============================================================================
-- DataForge AI - DASM Module
-- Seed Data: ERP Systems, Modules, Entity Types, and Relationships
-- ============================================================================
-- IDEMPOTENT VERSION: Safe to run multiple times
-- Uses ON CONFLICT to prevent duplicates
-- Location: migrations/seed_data/01-seed-erp-systems.sql
-- ============================================================================

\echo '🌱 Loading ERP Systems seed data...'

-- ========================================
-- 1. ERP SYSTEMS
-- ========================================

INSERT INTO erp_systems (id, system_code, system_name, vendor, version, description, supports_fbdi, supports_rest_api, supports_soap_api, is_active, is_supported, created_at, updated_at)
VALUES
-- Oracle Fusion Cloud
('b6ce9663-4824-4c68-9db2-305211af69be', 'ORACLE_FUSION', 'Oracle Fusion Cloud', 'Oracle', '24D', 
 'Oracle Fusion Cloud ERP - Comprehensive cloud ERP suite', true, true, true, true, true, NOW(), NOW()),

-- SAP S/4HANA
('1dca5cd0-b8f2-431f-bf8b-7208a6661240', 'SAP_S4HANA', 'SAP S/4HANA', 'SAP', '2023', 
 'SAP S/4HANA - Next-generation ERP', false, true, true, true, true, NOW(), NOW()),

-- Workday
('755ca2c7-0d8f-4472-b0bb-2ecd325630a1', 'WORKDAY', 'Workday', 'Workday Inc', 'R2024', 
 'Workday - Cloud-based HCM and Financial Management', false, true, false, true, true, NOW(), NOW()),

-- NetSuite
('c6f6840a-2a40-4cc4-b344-45cd517410a2', 'NETSUITE', 'Oracle NetSuite', 'Oracle', '2024.1',
 'NetSuite - Cloud ERP for growing businesses', false, true, true, true, true, NOW(), NOW()),

-- Oracle E-Business Suite (DFMiner Multi-Source)
('d7e7951b-3b51-4dd5-c455-56de628521b3', 'ORACLE_EBS', 'Oracle E-Business Suite', 'Oracle', 'R12.2',
 'Oracle E-Business Suite - On-premise ERP', true, false, false, true, true, NOW(), NOW()),

-- SAP ECC (DFMiner Multi-Source)
('e8f8062c-4c62-5ee6-d566-67ef739632c4', 'SAP_ECC', 'SAP ECC', 'SAP', 'ECC 6.0',
 'SAP ECC - On-premise ERP system', false, false, false, true, true, NOW(), NOW()),

-- Salesforce (DFMiner Multi-Source)
('f9a9173d-5d73-6ff7-e677-78f084a743d5', 'SALESFORCE', 'Salesforce', 'Salesforce', 'API v59',
 'Salesforce - Cloud CRM platform', false, true, false, true, true, NOW(), NOW()),

-- Dynamics 365 (DFMiner Multi-Source)
('a0b0284e-6e84-7008-f788-89019b854e60', 'DYNAMICS365', 'Microsoft Dynamics 365', 'Microsoft', '2024',
 'Microsoft Dynamics 365 - Cloud ERP and CRM', false, true, false, true, true, NOW(), NOW()),

-- QuickBooks (DFMiner Multi-Source)
('b1c1395f-7f95-8119-0899-9a12ac965f70', 'QUICKBOOKS', 'QuickBooks Online', 'Intuit', 'v3',
 'QuickBooks Online - Small business accounting', false, true, false, true, true, NOW(), NOW()),

-- GoldMine (DFMiner Multi-Source)
('c2d24a60-80a6-922a-19aa-ab23bda76080', 'GOLDMINE', 'GoldMine', 'Ivanti', '2024',
 'GoldMine - CRM for small to mid-size businesses', false, false, false, true, true, NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

\echo '  ✅ ERP Systems: 10 records'

-- ========================================
-- 2. ERP MODULES (Oracle Fusion)
-- ========================================

INSERT INTO erp_modules (id, erp_system_id, module_code, module_name, functional_area, sub_area, level, is_active, created_at, updated_at)
VALUES
-- Financials
('e1f1a1a1-1111-1111-1111-111111111111', 'b6ce9663-4824-4c68-9db2-305211af69be', 'GL', 'General Ledger', 'Financials', 'Accounting', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111112', 'b6ce9663-4824-4c68-9db2-305211af69be', 'AP', 'Accounts Payable', 'Financials', 'Payables', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111113', 'b6ce9663-4824-4c68-9db2-305211af69be', 'AR', 'Accounts Receivable', 'Financials', 'Receivables', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111114', 'b6ce9663-4824-4c68-9db2-305211af69be', 'CM', 'Cash Management', 'Financials', 'Treasury', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111115', 'b6ce9663-4824-4c68-9db2-305211af69be', 'FA', 'Fixed Assets', 'Financials', 'Assets', 1, true, NOW(), NOW()),

-- Procurement
('e1f1a1a1-1111-1111-1111-111111111121', 'b6ce9663-4824-4c68-9db2-305211af69be', 'PROCUREMENT', 'Procurement', 'Procurement', 'Procurement', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111122', 'b6ce9663-4824-4c68-9db2-305211af69be', 'SOURCING', 'Sourcing', 'Procurement', 'Strategic Sourcing', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111123', 'b6ce9663-4824-4c68-9db2-305211af69be', 'SUPPLIER_PORTAL', 'Supplier Portal', 'Procurement', 'Collaboration', 1, true, NOW(), NOW()),

-- Supply Chain
('e1f1a1a1-1111-1111-1111-111111111131', 'b6ce9663-4824-4c68-9db2-305211af69be', 'INV', 'Inventory Management', 'Supply Chain', 'Inventory', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111132', 'b6ce9663-4824-4c68-9db2-305211af69be', 'OM', 'Order Management', 'Supply Chain', 'Order to Cash', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111133', 'b6ce9663-4824-4c68-9db2-305211af69be', 'WMS', 'Warehouse Management', 'Supply Chain', 'Warehouse', 1, true, NOW(), NOW()),

-- HCM
('e1f1a1a1-1111-1111-1111-111111111141', 'b6ce9663-4824-4c68-9db2-305211af69be', 'CORE_HR', 'Core HR', 'HCM', 'Human Resources', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111142', 'b6ce9663-4824-4c68-9db2-305211af69be', 'PAYROLL', 'Payroll', 'HCM', 'Compensation', 1, true, NOW(), NOW()),
('e1f1a1a1-1111-1111-1111-111111111143', 'b6ce9663-4824-4c68-9db2-305211af69be', 'RECRUITING', 'Recruiting', 'HCM', 'Talent Acquisition', 1, true, NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

\echo '  ✅ ERP Modules (Oracle): 14 records'

-- ========================================
-- 3. ERP MODULES (SAP)
-- ========================================

INSERT INTO erp_modules (id, erp_system_id, module_code, module_name, functional_area, sub_area, level, is_active, created_at, updated_at)
VALUES
('e2f2a2a2-2222-2222-2222-222222222221', '1dca5cd0-b8f2-431f-bf8b-7208a6661240', 'FI', 'Financial Accounting', 'Finance', 'Accounting', 1, true, NOW(), NOW()),
('e2f2a2a2-2222-2222-2222-222222222222', '1dca5cd0-b8f2-431f-bf8b-7208a6661240', 'CO', 'Controlling', 'Finance', 'Management Accounting', 1, true, NOW(), NOW()),
('e2f2a2a2-2222-2222-2222-222222222223', '1dca5cd0-b8f2-431f-bf8b-7208a6661240', 'MM', 'Materials Management', 'Logistics', 'Procurement', 1, true, NOW(), NOW()),
('e2f2a2a2-2222-2222-2222-222222222224', '1dca5cd0-b8f2-431f-bf8b-7208a6661240', 'SD', 'Sales & Distribution', 'Logistics', 'Sales', 1, true, NOW(), NOW()),
('e2f2a2a2-2222-2222-2222-222222222225', '1dca5cd0-b8f2-431f-bf8b-7208a6661240', 'PP', 'Production Planning', 'Logistics', 'Manufacturing', 1, true, NOW(), NOW()),
('e2f2a2a2-2222-2222-2222-222222222226', '1dca5cd0-b8f2-431f-bf8b-7208a6661240', 'WM', 'Warehouse Management', 'Logistics', 'Warehouse', 1, true, NOW(), NOW()),
('e2f2a2a2-2222-2222-2222-222222222227', '1dca5cd0-b8f2-431f-bf8b-7208a6661240', 'HCM', 'Human Capital Management', 'HR', 'Human Resources', 1, true, NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

\echo '  ✅ ERP Modules (SAP): 7 records'

-- ========================================
-- 4. ENTITY TYPES
-- ========================================

-- SUPPLIER HIERARCHY
INSERT INTO entity_types (id, erp_module_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, fbdi_template_name, expected_row_count_range, created_at, updated_at)
VALUES
('9898417c-d4cb-4871-8196-8d24e68312a1', 'e1f1a1a1-1111-1111-1111-111111111121', 'SUPPLIER_MASTER', 'Supplier', 'MASTER', 'PROCUREMENT', 1, true, true, true,
 'POZ_SUPPLIERS', 'SupplierImportTemplate.xlsm', '100-10K', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, fbdi_template_name, created_at, updated_at)
VALUES
('9898417c-d4cb-4871-8196-8d24e68312a2', 'e1f1a1a1-1111-1111-1111-111111111121', '9898417c-d4cb-4871-8196-8d24e68312a1', 'SUPPLIER_SITES', 'Supplier Sites', 'MASTER', 'PROCUREMENT', 2, false, true, true,
 'POZ_SUPPLIER_SITES', 'SupplierSiteImportTemplate.xlsm', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, fbdi_template_name, created_at, updated_at)
VALUES
('9898417c-d4cb-4871-8196-8d24e68312a3', 'e1f1a1a1-1111-1111-1111-111111111121', '9898417c-d4cb-4871-8196-8d24e68312a1', 'SUPPLIER_CONTACTS', 'Supplier Contacts', 'MASTER', 'PROCUREMENT', 2, false, true, true,
 'POZ_SUPPLIER_CONTACTS', 'SupplierContactImportTemplate.xlsm', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, fbdi_template_name, created_at, updated_at)
VALUES
('9898417c-d4cb-4871-8196-8d24e68312a4', 'e1f1a1a1-1111-1111-1111-111111111121', '9898417c-d4cb-4871-8196-8d24e68312a1', 'SUPPLIER_ADDRESSES', 'Supplier Addresses', 'MASTER', 'PROCUREMENT', 2, false, true, true,
 'POZ_SUPPLIER_ADDRESSES', 'SupplierAddressImportTemplate.xlsm', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

-- CUSTOMER HIERARCHY
INSERT INTO entity_types (id, erp_module_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, fbdi_template_name, expected_row_count_range, created_at, updated_at)
VALUES
('8787416b-c3ba-3760-7185-7c13d57201b0', 'e1f1a1a1-1111-1111-1111-111111111113', 'CUSTOMER_MASTER', 'Customer Master Data', 'MASTER', 'RECEIVABLES', 1, true, true, true,
 'HZ_PARTIES', 'CustomerImportTemplate.xlsm', '100-50K', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, created_at, updated_at)
VALUES
('8787416b-c3ba-3760-7185-7c13d57201b1', 'e1f1a1a1-1111-1111-1111-111111111113', '8787416b-c3ba-3760-7185-7c13d57201b0', 'CUSTOMER_SITES', 'Customer Sites', 'MASTER', 'RECEIVABLES', 2, false, true, true,
 'HZ_PARTY_SITES', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, created_at, updated_at)
VALUES
('8787416b-c3ba-3760-7185-7c13d57201b2', 'e1f1a1a1-1111-1111-1111-111111111113', '8787416b-c3ba-3760-7185-7c13d57201b0', 'CUSTOMER_CONTACTS', 'Customer Contacts', 'MASTER', 'RECEIVABLES', 2, false, true, true, NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

-- EMPLOYEE HIERARCHY
INSERT INTO entity_types (id, erp_module_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, fbdi_template_name, expected_row_count_range, created_at, updated_at)
VALUES
('7676315a-b2a9-2650-6074-6b02c46100a9', 'e1f1a1a1-1111-1111-1111-111111111141', 'EMPLOYEE_MASTER', 'Employee Master Data', 'MASTER', 'HCM', 1, true, true, true,
 'PER_ALL_PEOPLE_F', 'WorkerImportTemplate.xlsm', '100-100K', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, created_at, updated_at)
VALUES
('7676315a-b2a9-2650-6074-6b02c46100aa', 'e1f1a1a1-1111-1111-1111-111111111141', '7676315a-b2a9-2650-6074-6b02c46100a9', 'EMPLOYEE_ASSIGNMENTS', 'Employee Assignments', 'MASTER', 'HCM', 2, false, true, true,
 'PER_ALL_ASSIGNMENTS_F', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, created_at, updated_at)
VALUES
('7676315a-b2a9-2650-6074-6b02c46100ab', 'e1f1a1a1-1111-1111-1111-111111111142', '7676315a-b2a9-2650-6074-6b02c46100a9', 'EMPLOYEE_SALARY', 'Employee Salary', 'MASTER', 'HCM', 2, false, true, true, NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

-- OTHER ENTITIES
INSERT INTO entity_types (id, erp_module_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, created_at, updated_at)
VALUES
('6565204949984539506360519085f998', 'e1f1a1a1-1111-1111-1111-111111111111', 'CHART_OF_ACCOUNTS', 'Chart of Accounts', 'SETUP', 'FINANCIALS', 1, true, true, true,
 'GL_CODE_COMBINATIONS', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

INSERT INTO entity_types (id, erp_module_id, entity_code, entity_name, category, domain, level, is_standalone, is_system_defined, is_active, erp_object_name, expected_row_count_range, created_at, updated_at)
VALUES
('5454093838873428405249408974e887', 'e1f1a1a1-1111-1111-1111-111111111131', 'ITEM_MASTER', 'Item Master Data', 'MASTER', 'SUPPLY_CHAIN', 1, true, true, true,
 'EGP_SYSTEM_ITEMS', '1K-100K', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

\echo '  ✅ Entity Types: 13 records'

-- ========================================
-- 5. ENTITY RELATIONSHIPS
-- ========================================

INSERT INTO entity_relationships (id, parent_entity_type_id, child_entity_type_id, relationship_type, cardinality, is_mandatory, load_order_priority, parent_key_column, child_foreign_key_column, created_at, updated_at)
VALUES
-- Supplier Master → Supplier Sites
('a1a1a1a1-1111-1111-1111-111111111111', '9898417c-d4cb-4871-8196-8d24e68312a1', '9898417c-d4cb-4871-8196-8d24e68312a2', 'ONE_TO_MANY', '1:N', true, 10, 'vendor_id', 'vendor_id', NOW(), NOW()),

-- Supplier Master → Supplier Contacts
('a1a1a1a1-1111-1111-1111-111111111112', '9898417c-d4cb-4871-8196-8d24e68312a1', '9898417c-d4cb-4871-8196-8d24e68312a3', 'ONE_TO_MANY', '1:N', false, 20, 'vendor_id', 'vendor_id', NOW(), NOW()),

-- Supplier Master → Supplier Addresses
('a1a1a1a1-1111-1111-1111-111111111113', '9898417c-d4cb-4871-8196-8d24e68312a1', '9898417c-d4cb-4871-8196-8d24e68312a4', 'ONE_TO_MANY', '1:N', false, 15, 'vendor_id', 'vendor_id', NOW(), NOW()),

-- Customer Master → Customer Sites
('a2a2a2a2-2222-2222-2222-222222222221', '8787416b-c3ba-3760-7185-7c13d57201b0', '8787416b-c3ba-3760-7185-7c13d57201b1', 'ONE_TO_MANY', '1:N', true, 10, 'party_id', 'party_id', NOW(), NOW()),

-- Customer Master → Customer Contacts
('a2a2a2a2-2222-2222-2222-222222222222', '8787416b-c3ba-3760-7185-7c13d57201b0', '8787416b-c3ba-3760-7185-7c13d57201b2', 'ONE_TO_MANY', '1:N', false, 20, 'party_id', 'party_id', NOW(), NOW()),

-- Employee Master → Employee Assignments
('a3a3a3a3-3333-3333-3333-333333333331', '7676315a-b2a9-2650-6074-6b02c46100a9', '7676315a-b2a9-2650-6074-6b02c46100aa', 'ONE_TO_MANY', '1:N', true, 10, 'person_id', 'person_id', NOW(), NOW()),

-- Employee Master → Employee Salary
('a3a3a3a3-3333-3333-3333-333333333332', '7676315a-b2a9-2650-6074-6b02c46100a9', '7676315a-b2a9-2650-6074-6b02c46100ab', 'ONE_TO_MANY', '1:N', false, 15, 'person_id', 'person_id', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

\echo '  ✅ Entity Relationships: 7 records'

-- ========================================
-- 6. FIX-UP: Rename for existing databases
-- ========================================
-- For DBs that already loaded old seed values, update to the correct names.
UPDATE erp_modules SET module_code = 'PROCUREMENT', module_name = 'Procurement'
  WHERE id = 'e1f1a1a1-1111-1111-1111-111111111121' AND module_code != 'PROCUREMENT';
UPDATE entity_types SET entity_name = 'Supplier'
  WHERE id = '9898417c-d4cb-4871-8196-8d24e68312a1' AND entity_name != 'Supplier';

\echo '  ✅ Fix-up: Module/Entity renames applied'
\echo '✅ ERP Systems seed data loaded successfully!'
