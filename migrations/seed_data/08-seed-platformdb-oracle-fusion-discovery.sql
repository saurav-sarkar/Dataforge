-- ============================================================================
-- DataForge AI - DASM Module
-- Seed Data: Oracle Fusion Discovery Reference Data
-- ============================================================================
-- IDEMPOTENT VERSION: Safe to run multiple times
-- Uses ON CONFLICT DO NOTHING to prevent duplicates
-- Uses FK lookups by code (not hardcoded UUIDs) so it works with any
-- existing erp_systems / erp_modules data.
--
-- PREREQUISITE: erp_systems must already contain ORACLE_FUSION
--   (seeded by 01-seed-platformdb-erp-systems.sql)
--
-- Seeds:
--   erp_modules:                    7 rows (FUSION → ERP → FIN/PROC/PPM + SCM + HCM)
--   entity_types:                  14 rows (invoices, suppliers, customers, POs, etc.)
--   oracle_fusion_endpoints:       68 rows (REST CRUD + SOAP WSDL)
--   oracle_fusion_schemas:          5 rows (describe placeholders)
--   oracle_fusion_endpoint_templates: 5 rows (mapping placeholders)
--
-- Location: migrations/seed_data/08-seed-platformdb-oracle-fusion-discovery.sql
-- ============================================================================

\echo '--- Loading Oracle Fusion Discovery seed data...'

-- ========================================
-- PREREQUISITE CHECK
-- ========================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM erp_systems WHERE system_code = 'ORACLE_FUSION') THEN
        RAISE EXCEPTION 'ORACLE_FUSION ERP system not found. Run 01-seed-platformdb-erp-systems.sql first.';
    END IF;
END $$;

-- ========================================
-- 1. ERP MODULES (7 rows - hierarchical)
-- ========================================
-- Insert in order: root first, then children, then grandchildren

-- Level 1: FUSION (root)
INSERT INTO erp_modules (id, erp_system_id, parent_module_id, module_code, module_name,
    functional_area, sub_area, level, description, is_active, metadata, created_at, updated_at)
SELECT gen_random_uuid(), es.id, NULL,
    'FUSION', 'Fusion Cloud', 'Suite', NULL, 1,
    'Top-level Oracle Fusion Cloud suite',
    true, '{}'::jsonb, now(), now()
FROM erp_systems es WHERE es.system_code = 'ORACLE_FUSION'
ON CONFLICT (erp_system_id, module_code) DO NOTHING;

-- Level 2: ERP, SCM, HCM (parent = FUSION)
INSERT INTO erp_modules (id, erp_system_id, parent_module_id, module_code, module_name,
    functional_area, sub_area, level, description, is_active, metadata, created_at, updated_at)
SELECT gen_random_uuid(), es.id, fusion.id,
    v.module_code, v.module_name, v.functional_area, v.sub_area, 2,
    v.description,
    true, '{}'::jsonb, now(), now()
FROM (VALUES
    ('ERP', 'Enterprise Resource Planning', 'ERP', NULL::text, 'Oracle Fusion ERP product family'),
    ('SCM', 'Supply Chain & Manufacturing', 'SCM', NULL, 'Inventory, Order Management, Manufacturing, Planning, Product Hub'),
    ('HCM', 'Human Capital Management', 'HCM', NULL, 'Core HR, Talent, Payroll, Absence, Learning')
) AS v(module_code, module_name, functional_area, sub_area, description)
CROSS JOIN erp_systems es
JOIN erp_modules fusion ON fusion.erp_system_id = es.id AND fusion.module_code = 'FUSION'
WHERE es.system_code = 'ORACLE_FUSION'
ON CONFLICT (erp_system_id, module_code) DO NOTHING;

-- Level 3: FIN, PROC, PPM (parent = ERP)
INSERT INTO erp_modules (id, erp_system_id, parent_module_id, module_code, module_name,
    functional_area, sub_area, level, description, is_active, metadata, created_at, updated_at)
SELECT gen_random_uuid(), es.id, erp.id,
    v.module_code, v.module_name, 'ERP', v.sub_area, 3,
    v.description,
    true, '{}'::jsonb, now(), now()
FROM (VALUES
    ('FIN', 'Financials', 'Financials', 'General Ledger, AP, AR, FA, Cash Management, Tax'),
    ('PROC', 'Procurement', 'Procurement', 'Purchasing, Sourcing, Supplier, Self Service Procurement'),
    ('PPM', 'Project Management', 'Projects', 'Project Financial Management, Project Execution, Grants/Contracts')
) AS v(module_code, module_name, sub_area, description)
CROSS JOIN erp_systems es
JOIN erp_modules erp ON erp.erp_system_id = es.id AND erp.module_code = 'ERP'
WHERE es.system_code = 'ORACLE_FUSION'
ON CONFLICT (erp_system_id, module_code) DO NOTHING;

\echo '  + ERP Modules: 7 records (FUSION hierarchy)'

-- ========================================
-- 2. ENTITY TYPES (14 rows)
-- ========================================
-- Root entities first (level 1), then sub-entities (level 2)

-- Root entity types (level 1)
INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name,
    category, domain, level, is_standalone, description, erp_object_name,
    api_endpoint, typical_columns, required_columns,
    is_active, is_system_defined, metadata, created_at, updated_at)
SELECT gen_random_uuid(), m.id, NULL,
    v.entity_code, v.entity_name, v.category, v.domain, 1, true,
    v.description, v.erp_object_name,
    v.api_endpoint, '[]'::jsonb, '[]'::jsonb,
    true, true, '{}'::jsonb, now(), now()
FROM (VALUES
    ('FIN', 'FIN_INVOICE',  'Payables Invoice', 'AP', 'Financials', 'AP Invoices (Payables)', 'Invoice',
     '/fscmRestApi/resources/<version>/invoices'),
    ('FIN', 'FIN_CUSTOMER', 'Customer', 'AR', 'Financials', 'Customers master', 'Customer',
     '/fscmRestApi/resources/<version>/customers'),
    ('PROC', 'FIN_SUPPLIER', 'Supplier', 'Supplier', 'Procurement', 'Suppliers master', 'Supplier',
     '/fscmRestApi/resources/<version>/suppliers'),
    ('PROC', 'PROC_PO',     'Purchase Order', 'Purchasing', 'Procurement', 'Purchase Orders', 'PurchaseOrder',
     '/fscmRestApi/resources/<version>/purchaseOrders'),
    ('PROC', 'PROC_REQ',    'Purchase Requisition', 'Purchasing', 'Procurement', 'Purchase Requisitions', 'PurchaseRequisition',
     '/fscmRestApi/resources/<version>/purchaseRequisitions'),
    ('PPM', 'PPM_PROJECT',  'Project', 'Projects', 'PPM', 'Projects', 'Project',
     '/fscmRestApi/resources/<version>/projects'),
    ('HCM', 'HCM_WORKER',  'Worker', 'CoreHR', 'HCM', 'Workers', 'Worker',
     '/hcmRestApi/resources/<version>/workers')
) AS v(module_code, entity_code, entity_name, category, domain, description, erp_object_name, api_endpoint)
JOIN erp_modules m ON m.module_code = v.module_code
    AND m.erp_system_id = (SELECT id FROM erp_systems WHERE system_code = 'ORACLE_FUSION')
ON CONFLICT (entity_code) DO NOTHING;

-- Sub-entity types (level 2)
INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name,
    category, domain, level, is_standalone, description, erp_object_name,
    api_endpoint, typical_columns, required_columns,
    is_active, is_system_defined, metadata, created_at, updated_at)
SELECT gen_random_uuid(), m.id, parent.id,
    v.entity_code, v.entity_name, v.category, v.domain, 2, false,
    v.description, v.erp_object_name,
    v.api_endpoint, '[]'::jsonb, '[]'::jsonb,
    true, true, '{}'::jsonb, now(), now()
FROM (VALUES
    ('FIN',  'FIN_INVOICE',  'FIN_INVOICE_LINE',  'Payables Invoice Line', 'AP', 'Financials', 'Invoice Lines', 'InvoiceLine',
     '/fscmRestApi/resources/<version>/invoices/{InvoiceId}/child/lines'),
    ('PROC', 'FIN_SUPPLIER', 'FIN_SUPPLIER_SITE', 'Supplier Site', 'Supplier', 'Procurement', 'Supplier sites/addresses', 'SupplierSite',
     '/fscmRestApi/resources/<version>/suppliers/{SupplierId}/child/sites'),
    ('PROC', 'PROC_PO',     'PROC_PO_LINE',      'Purchase Order Line', 'Purchasing', 'Procurement', 'PO Lines', 'PurchaseOrderLine',
     '/fscmRestApi/resources/<version>/purchaseOrders/{PurchaseOrderId}/child/lines'),
    ('PROC', 'PROC_REQ',    'PROC_REQ_LINE',     'Requisition Line', 'Purchasing', 'Procurement', 'Requisition lines', 'RequisitionLine',
     '/fscmRestApi/resources/<version>/purchaseRequisitions/{RequisitionId}/child/lines'),
    ('PPM',  'PPM_PROJECT',  'PPM_TASK',          'Project Task', 'Projects', 'PPM', 'Project tasks', 'ProjectTask',
     '/fscmRestApi/resources/<version>/projects/{ProjectId}/child/tasks'),
    ('HCM',  'HCM_WORKER',  'HCM_ASSIGNMENT',    'Assignment', 'CoreHR', 'HCM', 'Assignments', 'Assignment',
     '/hcmRestApi/resources/<version>/workers/{PersonId}/child/workRelationships/{WorkRelId}/child/assignments')
) AS v(module_code, parent_code, entity_code, entity_name, category, domain, description, erp_object_name, api_endpoint)
JOIN erp_modules m ON m.module_code = v.module_code
    AND m.erp_system_id = (SELECT id FROM erp_systems WHERE system_code = 'ORACLE_FUSION')
JOIN entity_types parent ON parent.entity_code = v.parent_code
ON CONFLICT (entity_code) DO NOTHING;

-- Add one more root entity: SCM placeholder (no seed endpoints yet)
INSERT INTO entity_types (id, erp_module_id, parent_entity_type_id, entity_code, entity_name,
    category, domain, level, is_standalone, description, erp_object_name,
    api_endpoint, typical_columns, required_columns,
    is_active, is_system_defined, metadata, created_at, updated_at)
SELECT gen_random_uuid(), m.id, NULL,
    'SCM_ITEM', 'Item', 'Inventory', 'SCM', 1, true,
    'Items master', 'Item',
    '/fscmRestApi/resources/<version>/items', '[]'::jsonb, '[]'::jsonb,
    true, true, '{}'::jsonb, now(), now()
FROM erp_modules m
WHERE m.module_code = 'SCM'
    AND m.erp_system_id = (SELECT id FROM erp_systems WHERE system_code = 'ORACLE_FUSION')
ON CONFLICT (entity_code) DO NOTHING;

\echo '  + Entity Types: 14 records'

-- ========================================
-- 3. ORACLE FUSION ENDPOINTS (68 rows)
-- ========================================
-- Uses INSERT ... SELECT with VALUES + JOINs for FK lookups

INSERT INTO oracle_fusion_endpoints (
    endpoint_code, endpoint_name, description,
    erp_system_id, erp_module_id, entity_type_id, entity_sub_type_id,
    protocol, rest_endpoint_url, rest_method,
    rest_parent_endpoint_id, rest_parent_id_field,
    soap_service_url, soap_operation, soap_namespace,
    request_payload_template, request_headers, response_id_field, response_mapping,
    clientdata_table_name, clientdata_schema_name,
    field_mapping_version, field_mappings, reference_data_joins,
    batch_size, max_parallel_threads, retry_count, retry_delay_seconds, timeout_seconds,
    depends_on_endpoint_id, dependency_type, dependency_field_mapping, load_sequence,
    pre_load_validation_rules, post_load_validation_rules,
    is_active, is_test_mode, created_by, created_at, updated_at)
SELECT
    v.endpoint_code, v.endpoint_name, v.description,
    es.id, m.id, et.id, NULL,
    v.protocol, v.rest_endpoint_url, v.rest_method,
    NULL, NULL,
    v.soap_service_url, NULL, NULL,
    '{}'::jsonb, '{}'::jsonb, NULL, '{}'::jsonb,
    '', 'public',
    'v1', '{}'::jsonb, '{}'::jsonb,
    100, 4, 3, 5, 120,
    NULL, NULL, '{}'::jsonb, 1,
    '{}'::jsonb, '{}'::jsonb,
    true, false, 'system', now(), now()
FROM (VALUES
    -- FIN_INVOICE (5 REST CRUD)
    ('FIN', 'FIN_INVOICE', 'FIN_INVOICE_REST_GET_ALL', 'Payables Invoice - Get all',      'GET collection for Payables Invoice',       'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices', 'GET', NULL::text),
    ('FIN', 'FIN_INVOICE', 'FIN_INVOICE_REST_CREATE',  'Payables Invoice - Create',       'POST create for Payables Invoice',          'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices', 'POST', NULL),
    ('FIN', 'FIN_INVOICE', 'FIN_INVOICE_REST_GET',     'Payables Invoice - Get',          'GET item for Payables Invoice',             'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}', 'GET', NULL),
    ('FIN', 'FIN_INVOICE', 'FIN_INVOICE_REST_UPDATE',  'Payables Invoice - Update',       'PATCH update for Payables Invoice',         'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}', 'PATCH', NULL),
    ('FIN', 'FIN_INVOICE', 'FIN_INVOICE_REST_DELETE',  'Payables Invoice - Delete',       'DELETE for Payables Invoice',               'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}', 'DELETE', NULL),
    -- FIN_INVOICE_LINE (5 REST CRUD)
    ('FIN', 'FIN_INVOICE_LINE', 'FIN_INVOICE_LINE_REST_GET_ALL', 'Invoice Line - Get all', 'GET collection for Invoice Line',           'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}/child/lines', 'GET', NULL),
    ('FIN', 'FIN_INVOICE_LINE', 'FIN_INVOICE_LINE_REST_CREATE',  'Invoice Line - Create',  'POST create for Invoice Line',              'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}/child/lines', 'POST', NULL),
    ('FIN', 'FIN_INVOICE_LINE', 'FIN_INVOICE_LINE_REST_GET',     'Invoice Line - Get',     'GET item for Invoice Line',                 'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}/child/lines/{LineId}', 'GET', NULL),
    ('FIN', 'FIN_INVOICE_LINE', 'FIN_INVOICE_LINE_REST_UPDATE',  'Invoice Line - Update',  'PATCH update for Invoice Line',             'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}/child/lines/{LineId}', 'PATCH', NULL),
    ('FIN', 'FIN_INVOICE_LINE', 'FIN_INVOICE_LINE_REST_DELETE',  'Invoice Line - Delete',  'DELETE for Invoice Line',                   'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/{InvoiceId}/child/lines/{LineId}', 'DELETE', NULL),
    -- FIN_SUPPLIER: REMOVED — superseded by frontend templates (SUPPLIERS_POST_V1, etc.)
    -- FIN_SUPPLIER_SITE: REMOVED — superseded by frontend templates (SUPPLIER_SITES_POST_V1, etc.)
    -- Supplier CRUD endpoints are now created via oracle-endpoint-templates.ts with resolved URLs.
    -- FIN_CUSTOMER (5 REST CRUD)
    ('FIN', 'FIN_CUSTOMER', 'FIN_CUSTOMER_REST_GET_ALL', 'Customer - Get all',              'GET collection for Customer',               'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/customers', 'GET', NULL),
    ('FIN', 'FIN_CUSTOMER', 'FIN_CUSTOMER_REST_CREATE',  'Customer - Create',               'POST create for Customer',                  'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/customers', 'POST', NULL),
    ('FIN', 'FIN_CUSTOMER', 'FIN_CUSTOMER_REST_GET',     'Customer - Get',                  'GET item for Customer',                     'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/customers/{CustomerId}', 'GET', NULL),
    ('FIN', 'FIN_CUSTOMER', 'FIN_CUSTOMER_REST_UPDATE',  'Customer - Update',               'PATCH update for Customer',                 'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/customers/{CustomerId}', 'PATCH', NULL),
    ('FIN', 'FIN_CUSTOMER', 'FIN_CUSTOMER_REST_DELETE',  'Customer - Delete',               'DELETE for Customer',                       'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/customers/{CustomerId}', 'DELETE', NULL),
    -- PROC_PO (5 REST CRUD)
    ('PROC', 'PROC_PO', 'PROC_PO_REST_GET_ALL', 'Purchase Order - Get all',                'GET collection for Purchase Order',          'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders', 'GET', NULL),
    ('PROC', 'PROC_PO', 'PROC_PO_REST_CREATE',  'Purchase Order - Create',                 'POST create for Purchase Order',             'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders', 'POST', NULL),
    ('PROC', 'PROC_PO', 'PROC_PO_REST_GET',     'Purchase Order - Get',                    'GET item for Purchase Order',                'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/{PurchaseOrderId}', 'GET', NULL),
    ('PROC', 'PROC_PO', 'PROC_PO_REST_UPDATE',  'Purchase Order - Update',                 'PATCH update for Purchase Order',            'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/{PurchaseOrderId}', 'PATCH', NULL),
    ('PROC', 'PROC_PO', 'PROC_PO_REST_DELETE',  'Purchase Order - Delete',                 'DELETE for Purchase Order',                  'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/{PurchaseOrderId}', 'DELETE', NULL),
    -- PROC_PO_LINE (5 REST CRUD)
    ('PROC', 'PROC_PO_LINE', 'PROC_PO_LINE_REST_GET_ALL', 'PO Line - Get all',             'GET collection for PO Line',                'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/{PurchaseOrderId}/child/lines', 'GET', NULL),
    ('PROC', 'PROC_PO_LINE', 'PROC_PO_LINE_REST_CREATE',  'PO Line - Create',              'POST create for PO Line',                   'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/{PurchaseOrderId}/child/lines', 'POST', NULL),
    ('PROC', 'PROC_PO_LINE', 'PROC_PO_LINE_REST_GET',     'PO Line - Get',                 'GET item for PO Line',                      'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/{PurchaseOrderId}/child/lines/{LineId}', 'GET', NULL),
    ('PROC', 'PROC_PO_LINE', 'PROC_PO_LINE_REST_UPDATE',  'PO Line - Update',              'PATCH update for PO Line',                  'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/{PurchaseOrderId}/child/lines/{LineId}', 'PATCH', NULL),
    ('PROC', 'PROC_PO_LINE', 'PROC_PO_LINE_REST_DELETE',  'PO Line - Delete',              'DELETE for PO Line',                        'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/{PurchaseOrderId}/child/lines/{LineId}', 'DELETE', NULL),
    -- PROC_REQ (5 REST CRUD)
    ('PROC', 'PROC_REQ', 'PROC_REQ_REST_GET_ALL', 'Requisition - Get all',                 'GET collection for Requisition',             'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions', 'GET', NULL),
    ('PROC', 'PROC_REQ', 'PROC_REQ_REST_CREATE',  'Requisition - Create',                  'POST create for Requisition',                'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions', 'POST', NULL),
    ('PROC', 'PROC_REQ', 'PROC_REQ_REST_GET',     'Requisition - Get',                     'GET item for Requisition',                   'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions/{RequisitionId}', 'GET', NULL),
    ('PROC', 'PROC_REQ', 'PROC_REQ_REST_UPDATE',  'Requisition - Update',                  'PATCH update for Requisition',               'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions/{RequisitionId}', 'PATCH', NULL),
    ('PROC', 'PROC_REQ', 'PROC_REQ_REST_DELETE',  'Requisition - Delete',                  'DELETE for Requisition',                     'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions/{RequisitionId}', 'DELETE', NULL),
    -- PROC_REQ_LINE (5 REST CRUD)
    ('PROC', 'PROC_REQ_LINE', 'PROC_REQ_LINE_REST_GET_ALL', 'Requisition Line - Get all',  'GET collection for Requisition Line',        'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions/{RequisitionId}/child/lines', 'GET', NULL),
    ('PROC', 'PROC_REQ_LINE', 'PROC_REQ_LINE_REST_CREATE',  'Requisition Line - Create',   'POST create for Requisition Line',           'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions/{RequisitionId}/child/lines', 'POST', NULL),
    ('PROC', 'PROC_REQ_LINE', 'PROC_REQ_LINE_REST_GET',     'Requisition Line - Get',      'GET item for Requisition Line',              'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions/{RequisitionId}/child/lines/{LineId}', 'GET', NULL),
    ('PROC', 'PROC_REQ_LINE', 'PROC_REQ_LINE_REST_UPDATE',  'Requisition Line - Update',   'PATCH update for Requisition Line',          'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions/{RequisitionId}/child/lines/{LineId}', 'PATCH', NULL),
    ('PROC', 'PROC_REQ_LINE', 'PROC_REQ_LINE_REST_DELETE',  'Requisition Line - Delete',   'DELETE for Requisition Line',                'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseRequisitions/{RequisitionId}/child/lines/{LineId}', 'DELETE', NULL),
    -- PPM_PROJECT (5 REST CRUD)
    ('PPM', 'PPM_PROJECT', 'PPM_PROJECT_REST_GET_ALL', 'Project - Get all',                 'GET collection for Project',                 'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects', 'GET', NULL),
    ('PPM', 'PPM_PROJECT', 'PPM_PROJECT_REST_CREATE',  'Project - Create',                  'POST create for Project',                    'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects', 'POST', NULL),
    ('PPM', 'PPM_PROJECT', 'PPM_PROJECT_REST_GET',     'Project - Get',                     'GET item for Project',                       'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/{ProjectId}', 'GET', NULL),
    ('PPM', 'PPM_PROJECT', 'PPM_PROJECT_REST_UPDATE',  'Project - Update',                  'PATCH update for Project',                   'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/{ProjectId}', 'PATCH', NULL),
    ('PPM', 'PPM_PROJECT', 'PPM_PROJECT_REST_DELETE',  'Project - Delete',                  'DELETE for Project',                         'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/{ProjectId}', 'DELETE', NULL),
    -- PPM_TASK (5 REST CRUD)
    ('PPM', 'PPM_TASK', 'PPM_TASK_REST_GET_ALL', 'Project Task - Get all',                  'GET collection for Project Task',            'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/{ProjectId}/child/tasks', 'GET', NULL),
    ('PPM', 'PPM_TASK', 'PPM_TASK_REST_CREATE',  'Project Task - Create',                   'POST create for Project Task',               'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/{ProjectId}/child/tasks', 'POST', NULL),
    ('PPM', 'PPM_TASK', 'PPM_TASK_REST_GET',     'Project Task - Get',                      'GET item for Project Task',                  'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/{ProjectId}/child/tasks/{TaskId}', 'GET', NULL),
    ('PPM', 'PPM_TASK', 'PPM_TASK_REST_UPDATE',  'Project Task - Update',                   'PATCH update for Project Task',              'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/{ProjectId}/child/tasks/{TaskId}', 'PATCH', NULL),
    ('PPM', 'PPM_TASK', 'PPM_TASK_REST_DELETE',  'Project Task - Delete',                   'DELETE for Project Task',                    'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/{ProjectId}/child/tasks/{TaskId}', 'DELETE', NULL),
    -- HCM_WORKER (5 REST CRUD)
    ('HCM', 'HCM_WORKER', 'HCM_WORKER_REST_GET_ALL', 'Worker - Get all',                   'GET collection for Worker',                  'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers', 'GET', NULL),
    ('HCM', 'HCM_WORKER', 'HCM_WORKER_REST_CREATE',  'Worker - Create',                    'POST create for Worker',                     'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers', 'POST', NULL),
    ('HCM', 'HCM_WORKER', 'HCM_WORKER_REST_GET',     'Worker - Get',                       'GET item for Worker',                        'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/{PersonId}', 'GET', NULL),
    ('HCM', 'HCM_WORKER', 'HCM_WORKER_REST_UPDATE',  'Worker - Update',                    'PATCH update for Worker',                    'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/{PersonId}', 'PATCH', NULL),
    ('HCM', 'HCM_WORKER', 'HCM_WORKER_REST_DELETE',  'Worker - Delete',                    'DELETE for Worker',                          'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/{PersonId}', 'DELETE', NULL),
    -- HCM_ASSIGNMENT (5 REST CRUD)
    ('HCM', 'HCM_ASSIGNMENT', 'HCM_ASSIGNMENT_REST_GET_ALL', 'Assignment - Get all',        'GET collection for Assignment',              'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/{PersonId}/child/workRelationships/{WorkRelId}/child/assignments', 'GET', NULL),
    ('HCM', 'HCM_ASSIGNMENT', 'HCM_ASSIGNMENT_REST_CREATE',  'Assignment - Create',         'POST create for Assignment',                 'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/{PersonId}/child/workRelationships/{WorkRelId}/child/assignments', 'POST', NULL),
    ('HCM', 'HCM_ASSIGNMENT', 'HCM_ASSIGNMENT_REST_GET',     'Assignment - Get',            'GET item for Assignment',                    'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/{PersonId}/child/workRelationships/{WorkRelId}/child/assignments/{AssignmentId}', 'GET', NULL),
    ('HCM', 'HCM_ASSIGNMENT', 'HCM_ASSIGNMENT_REST_UPDATE',  'Assignment - Update',         'PATCH update for Assignment',                'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/{PersonId}/child/workRelationships/{WorkRelId}/child/assignments/{AssignmentId}', 'PATCH', NULL),
    ('HCM', 'HCM_ASSIGNMENT', 'HCM_ASSIGNMENT_REST_DELETE',  'Assignment - Delete',         'DELETE for Assignment',                      'REST', '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/{PersonId}/child/workRelationships/{WorkRelId}/child/assignments/{AssignmentId}', 'DELETE', NULL),
    -- SCM_ITEM (5 REST CRUD)
    ('SCM', 'SCM_ITEM', 'SCM_ITEM_REST_GET_ALL', 'Item - Get all',                          'GET collection for Item',                    'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/items', 'GET', NULL),
    ('SCM', 'SCM_ITEM', 'SCM_ITEM_REST_CREATE',  'Item - Create',                           'POST create for Item',                       'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/items', 'POST', NULL),
    ('SCM', 'SCM_ITEM', 'SCM_ITEM_REST_GET',     'Item - Get',                              'GET item for Item',                          'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/items/{ItemId}', 'GET', NULL),
    ('SCM', 'SCM_ITEM', 'SCM_ITEM_REST_UPDATE',  'Item - Update',                           'PATCH update for Item',                      'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/items/{ItemId}', 'PATCH', NULL),
    ('SCM', 'SCM_ITEM', 'SCM_ITEM_REST_DELETE',  'Item - Delete',                           'DELETE for Item',                            'REST', '{pod_base_url}/fscmRestApi/resources/{rest_version}/items/{ItemId}', 'DELETE', NULL),
    -- SOAP WSDL Endpoints (3 rows)
    ('ERP', NULL, 'FUSION_SOAP_SERVICE_CATALOG_WSDL', 'Service Catalog Service - WSDL',     'Use this WSDL to discover available SOAP services in your pod.', 'SOAP', NULL, NULL, '{pod_base_url}/fscmService/ServiceCatalogService?WSDL'),
    ('SCM', NULL, 'SCM_SOAP_ORDER_FULFILLMENT_WSDL',  'Order Fulfillment Response - WSDL',  'SCM SOAP service WSDL URL pattern.',         'SOAP', NULL, NULL, '{pod_base_url}/fscmService/OrderFulfillmentResponseService?WSDL'),
    ('HCM', NULL, 'HCM_SOAP_WORKER_WSDL',             'Worker Service - WSDL',              'HCM SOAP worker service WSDL URL pattern.',  'SOAP', NULL, NULL, '{pod_base_url}/hcmService/WorkerService?WSDL')
) AS v(module_code, entity_code, endpoint_code, endpoint_name, description, protocol, rest_endpoint_url, rest_method, soap_service_url)
JOIN erp_modules m ON m.module_code = v.module_code
    AND m.erp_system_id = (SELECT id FROM erp_systems WHERE system_code = 'ORACLE_FUSION')
JOIN erp_systems es ON es.system_code = 'ORACLE_FUSION'
LEFT JOIN entity_types et ON et.entity_code = v.entity_code
ON CONFLICT (endpoint_code) DO NOTHING;

\echo '  + Oracle Fusion Endpoints: 68 records (65 REST + 3 SOAP)'

-- ========================================
-- 4. ORACLE FUSION SCHEMAS (5 rows)
-- ========================================

INSERT INTO oracle_fusion_schemas (endpoint_code, endpoint_url, protocol,
    oracle_environment, oracle_pod_url, extraction_method,
    raw_schema, fields, required_fields, optional_fields, nested_structures,
    sample_request_payload, sample_response_payload,
    extraction_timestamp, extraction_success, extraction_error,
    schema_version, is_latest, created_by, created_at, updated_at)
SELECT
    v.endpoint_code, v.endpoint_url, 'REST',
    'TBD', '{pod_base_url}', 'DESCRIBE',
    '{}'::jsonb, '[]'::jsonb, '[]'::jsonb, '[]'::jsonb, '[]'::jsonb,
    '{}'::jsonb, '{}'::jsonb,
    now(), false, 'Not yet extracted - run describe call in your pod',
    'v1', true, 'system', now(), now()
FROM (VALUES
    ('FIN_INVOICE',  '{pod_base_url}/fscmRestApi/resources/{rest_version}/invoices/describe'),
    ('FIN_SUPPLIER', '{pod_base_url}/fscmRestApi/resources/{rest_version}/suppliers/describe'),
    ('PROC_PO',      '{pod_base_url}/fscmRestApi/resources/{rest_version}/purchaseOrders/describe'),
    ('PPM_PROJECT',  '{pod_base_url}/fscmRestApi/resources/{rest_version}/projects/describe'),
    ('HCM_WORKER',   '{pod_base_url}/hcmRestApi/resources/{rest_version}/workers/describe')
) AS v(endpoint_code, endpoint_url)
WHERE NOT EXISTS (
    SELECT 1 FROM oracle_fusion_schemas s WHERE s.endpoint_code = v.endpoint_code AND s.is_latest = true
);

\echo '  + Oracle Fusion Schemas: 5 records'

-- ========================================
-- 5. ORACLE FUSION ENDPOINT TEMPLATES (5 rows)
-- ========================================

INSERT INTO oracle_fusion_endpoint_templates (schema_id, endpoint_code,
    suggested_field_mappings, suggested_response_mapping,
    required_source_fields, optional_source_fields,
    template_request_payload, validation_rules,
    implementation_notes, common_issues,
    is_recommended, confidence_score, generated_at, generated_by)
SELECT
    s.id, v.endpoint_code,
    '{}'::jsonb, '{}'::jsonb, '[]'::jsonb, '[]'::jsonb, '{}'::jsonb, '[]'::jsonb,
    'Populate mappings after extracting /describe schema from your pod.', NULL,
    true, NULL, now(), 'system'
FROM (VALUES
    ('FIN_INVOICE'),
    ('FIN_SUPPLIER'),
    ('PROC_PO'),
    ('PPM_PROJECT'),
    ('HCM_WORKER')
) AS v(endpoint_code)
JOIN oracle_fusion_schemas s ON s.endpoint_code = v.endpoint_code AND s.is_latest = true
WHERE NOT EXISTS (
    SELECT 1 FROM oracle_fusion_endpoint_templates t WHERE t.endpoint_code = v.endpoint_code
);

\echo '  + Oracle Fusion Endpoint Templates: 5 records'

-- ========================================
-- VERIFICATION
-- ========================================

DO $$
DECLARE
    v_erp_id UUID;
    ep_count INTEGER;
    et_count INTEGER;
    mod_count INTEGER;
BEGIN
    SELECT id INTO v_erp_id FROM erp_systems WHERE system_code = 'ORACLE_FUSION';

    SELECT COUNT(*) INTO ep_count FROM oracle_fusion_endpoints
    WHERE erp_system_id = v_erp_id;

    SELECT COUNT(*) INTO et_count FROM entity_types
    WHERE erp_module_id IN (
        SELECT id FROM erp_modules WHERE erp_system_id = v_erp_id
    );

    SELECT COUNT(*) INTO mod_count FROM erp_modules
    WHERE erp_system_id = v_erp_id;

    RAISE NOTICE '  Verification: % endpoints, % entity types, % modules for ORACLE_FUSION',
        ep_count, et_count, mod_count;
END $$;

\echo '--- Oracle Fusion Discovery seed data loaded successfully!'
\echo ''
