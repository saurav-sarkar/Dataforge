"""
Comprehensive Oracle Fusion Endpoint Seed — All 16 Entity Docs
================================================================
Seeds:
  1. Missing entity_types for entities not yet in the DB
  2. oracle_fusion_endpoints for ALL POST/GET/PATCH/DELETE endpoints
  3. oracle_fusion_schemas with writable_fields, sample payloads
  4. response_capture_config on POST endpoints for auto-creating reference tables

Run: cat migrations/seed_data/seed_oracle_endpoints_full.py | docker exec -i df-dasm-api python -

Idempotent: skips existing endpoint_codes.
"""
import json
import os
import uuid
from datetime import datetime

import sqlalchemy as sa

# ─── DB connections ──────────────────────────────────────────────────────
platform_url = os.environ.get("PLATFORM_DATABASE_URL", "")
clientdata_url = os.environ.get("CLIENT_DATA_DATABASE_URL", "")
p_engine = sa.create_engine(platform_url.replace("+asyncpg", "").replace("postgresql+psycopg", "postgresql"))
c_engine = sa.create_engine(clientdata_url.replace("+asyncpg", "").replace("postgresql+psycopg", "postgresql"))

# ─── Constants ───────────────────────────────────────────────────────────
ORACLE_FUSION_ERP_ID = "b6ce9663-4824-4c68-9db2-305211af69be"

# Module IDs (from DB)
MOD = {
    "FIN": "6a269a84-97f1-4358-a0b9-18a4155e0e84",
    "AR":  "e1f1a1a1-1111-1111-1111-111111111113",
    "AP":  "e1f1a1a1-1111-1111-1111-111111111112",
    "GL":  "e1f1a1a1-1111-1111-1111-111111111111",
    "FA":  "e1f1a1a1-1111-1111-1111-111111111115",
    "HCM": "1db36627-bc62-4dec-a366-21173f474298",
    "SCM": "42f59849-55c5-442c-8abf-8834bbcfbf09",
    "PPM": "51f63afb-b2ca-4f5c-a332-ea112c588543",
    "PROC": "eca98da3-927d-45fe-8685-463d34de4e12",
    "OM":  "e1f1a1a1-1111-1111-1111-111111111132",
    "INV": "e1f1a1a1-1111-1111-1111-111111111131",
    "CM":  "e1f1a1a1-1111-1111-1111-111111111114",
}

# ─── Helper: deterministic UUID from string ──────────────────────────────
def det_uuid(seed_str):
    """Deterministic UUID5 from string for idempotent seeding."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"dataforge.{seed_str}"))


# ═══════════════════════════════════════════════════════════════════════════
# 1. ENTITY TYPES — fill gaps for entities from docs not yet in DB
# ═══════════════════════════════════════════════════════════════════════════
NEW_ENTITY_TYPES = [
    # AR Invoices
    {"id": det_uuid("AR_INVOICE"), "entity_code": "AR_INVOICE", "entity_name": "AR Invoice",
     "erp_module_id": MOD["AR"], "level": 1, "parent_id": None},
    {"id": det_uuid("AR_INVOICE_LINE"), "entity_code": "AR_INVOICE_LINE", "entity_name": "AR Invoice Line",
     "erp_module_id": MOD["AR"], "level": 2, "parent_id": det_uuid("AR_INVOICE")},
    {"id": det_uuid("AR_RECEIPT"), "entity_code": "AR_RECEIPT", "entity_name": "AR Receipt",
     "erp_module_id": MOD["AR"], "level": 1, "parent_id": None},
    {"id": det_uuid("AR_CREDIT_MEMO"), "entity_code": "AR_CREDIT_MEMO", "entity_name": "AR Credit Memo",
     "erp_module_id": MOD["AR"], "level": 1, "parent_id": None},
    {"id": det_uuid("AR_ADJUSTMENT"), "entity_code": "AR_ADJUSTMENT", "entity_name": "AR Adjustment",
     "erp_module_id": MOD["AR"], "level": 1, "parent_id": None},
    # Sales Orders
    {"id": det_uuid("SALES_ORDER"), "entity_code": "SALES_ORDER", "entity_name": "Sales Order",
     "erp_module_id": MOD["OM"], "level": 1, "parent_id": None},
    {"id": det_uuid("SALES_ORDER_LINE"), "entity_code": "SALES_ORDER_LINE", "entity_name": "Sales Order Line",
     "erp_module_id": MOD["OM"], "level": 2, "parent_id": det_uuid("SALES_ORDER")},
    # Opportunities
    {"id": det_uuid("OPPORTUNITY"), "entity_code": "OPPORTUNITY", "entity_name": "Opportunity",
     "erp_module_id": MOD["FIN"], "level": 1, "parent_id": None},
    {"id": det_uuid("OPPORTUNITY_REVENUE"), "entity_code": "OPPORTUNITY_REVENUE", "entity_name": "Opportunity Revenue Line",
     "erp_module_id": MOD["FIN"], "level": 2, "parent_id": det_uuid("OPPORTUNITY")},
    {"id": det_uuid("OPPORTUNITY_NOTE"), "entity_code": "OPPORTUNITY_NOTE", "entity_name": "Opportunity Note",
     "erp_module_id": MOD["FIN"], "level": 2, "parent_id": det_uuid("OPPORTUNITY")},
    # Assets (Maintenance)
    {"id": det_uuid("MAINTENANCE_ASSET"), "entity_code": "MAINTENANCE_ASSET", "entity_name": "Maintenance Asset",
     "erp_module_id": MOD["FA"], "level": 1, "parent_id": None},
    {"id": det_uuid("MAINTENANCE_WORK_ORDER"), "entity_code": "MAINTENANCE_WORK_ORDER", "entity_name": "Maintenance Work Order",
     "erp_module_id": MOD["FA"], "level": 1, "parent_id": None},
    {"id": det_uuid("INSTALLED_BASE_ASSET"), "entity_code": "INSTALLED_BASE_ASSET", "entity_name": "Installed Base Asset",
     "erp_module_id": MOD["FA"], "level": 1, "parent_id": None},
    {"id": det_uuid("MAINTENANCE_PROGRAM"), "entity_code": "MAINTENANCE_PROGRAM", "entity_name": "Maintenance Program",
     "erp_module_id": MOD["FA"], "level": 1, "parent_id": None},
    {"id": det_uuid("METER_READING"), "entity_code": "METER_READING", "entity_name": "Meter Reading",
     "erp_module_id": MOD["FA"], "level": 2, "parent_id": det_uuid("MAINTENANCE_ASSET")},
    {"id": det_uuid("ASSET_GROUP"), "entity_code": "ASSET_GROUP", "entity_name": "Asset Group",
     "erp_module_id": MOD["FA"], "level": 1, "parent_id": None},
    {"id": det_uuid("ERP_INTEGRATION"), "entity_code": "ERP_INTEGRATION", "entity_name": "ERP Integration (FBDI)",
     "erp_module_id": MOD["FA"], "level": 1, "parent_id": None},
    # GL / Chart of Accounts
    {"id": det_uuid("GL_ACCOUNT"), "entity_code": "GL_ACCOUNT", "entity_name": "GL Account",
     "erp_module_id": MOD["GL"], "level": 1, "parent_id": None},
    {"id": det_uuid("GL_JOURNAL"), "entity_code": "GL_JOURNAL", "entity_name": "GL Journal",
     "erp_module_id": MOD["GL"], "level": 1, "parent_id": None},
    {"id": det_uuid("GL_PERIOD"), "entity_code": "GL_PERIOD", "entity_name": "GL Period",
     "erp_module_id": MOD["GL"], "level": 1, "parent_id": None},
    {"id": det_uuid("GL_BALANCE"), "entity_code": "GL_BALANCE", "entity_name": "GL Balance",
     "erp_module_id": MOD["GL"], "level": 1, "parent_id": None},
    # Inventory
    {"id": det_uuid("INVENTORY_ONHAND"), "entity_code": "INVENTORY_ONHAND", "entity_name": "Inventory On-Hand Balance",
     "erp_module_id": MOD["INV"], "level": 1, "parent_id": None},
    {"id": det_uuid("INVENTORY_TRANSACTION"), "entity_code": "INVENTORY_TRANSACTION", "entity_name": "Inventory Transaction",
     "erp_module_id": MOD["INV"], "level": 1, "parent_id": None},
    {"id": det_uuid("INVENTORY_LOT"), "entity_code": "INVENTORY_LOT", "entity_name": "Inventory Lot",
     "erp_module_id": MOD["INV"], "level": 2, "parent_id": det_uuid("INVENTORY_ONHAND")},
    # Incentive Compensation
    {"id": det_uuid("INCENTIVE_COMP_PLAN"), "entity_code": "INCENTIVE_COMP_PLAN", "entity_name": "Incentive Compensation Plan",
     "erp_module_id": MOD["HCM"], "level": 1, "parent_id": None},
    {"id": det_uuid("INCENTIVE_COMP_PARTICIPANT"), "entity_code": "INCENTIVE_COMP_PARTICIPANT", "entity_name": "Incentive Comp Participant",
     "erp_module_id": MOD["HCM"], "level": 1, "parent_id": None},
    # Quotes / Pricing
    {"id": det_uuid("SALES_QUOTE"), "entity_code": "SALES_QUOTE", "entity_name": "Sales Quote",
     "erp_module_id": MOD["OM"], "level": 1, "parent_id": None},
    {"id": det_uuid("SALES_QUOTE_LINE"), "entity_code": "SALES_QUOTE_LINE", "entity_name": "Sales Quote Line",
     "erp_module_id": MOD["OM"], "level": 2, "parent_id": det_uuid("SALES_QUOTE")},
    # Customer child entities (CUSTOMER_SITES/CONTACTS already exist in DB — use new codes for REST-specific entities)
    {"id": det_uuid("CUSTOMER_ACCOUNT"), "entity_code": "CUSTOMER_ACCOUNT", "entity_name": "Customer Account",
     "erp_module_id": MOD["FIN"], "level": 2, "parent_id": None},
    # Supplier child entities (SUPPLIER_SITES/CONTACTS/ADDRESSES already exist in DB)
    {"id": det_uuid("SUPPLIER_BANK_ACCOUNT"), "entity_code": "SUPPLIER_BANK_ACCOUNT", "entity_name": "Supplier Bank Account",
     "erp_module_id": MOD["AP"], "level": 2, "parent_id": None},
    # Employee sub-entities
    {"id": det_uuid("PERSON_PHONE"), "entity_code": "PERSON_PHONE", "entity_name": "Person Phone",
     "erp_module_id": MOD["HCM"], "level": 2, "parent_id": None},
    {"id": det_uuid("PERSON_EMAIL"), "entity_code": "PERSON_EMAIL", "entity_name": "Person Email",
     "erp_module_id": MOD["HCM"], "level": 2, "parent_id": None},
    {"id": det_uuid("PERSON_NAME"), "entity_code": "PERSON_NAME", "entity_name": "Person Name",
     "erp_module_id": MOD["HCM"], "level": 2, "parent_id": None},
    # Item Master child
    {"id": det_uuid("ITEM_CATEGORY"), "entity_code": "ITEM_CATEGORY", "entity_name": "Item Category",
     "erp_module_id": MOD["SCM"], "level": 2, "parent_id": None},
    {"id": det_uuid("ITEM_REVISION"), "entity_code": "ITEM_REVISION", "entity_name": "Item Revision",
     "erp_module_id": MOD["SCM"], "level": 2, "parent_id": None},
    # Project child (parent PPM_PROJECT already in DB: 64ec7e6c-6479-48fa-802d-e19f6d5e5c7b)
    {"id": det_uuid("PROJECT_TEAM_MEMBER"), "entity_code": "PROJECT_TEAM_MEMBER", "entity_name": "Project Team Member",
     "erp_module_id": MOD["PPM"], "level": 2, "parent_id": "64ec7e6c-6479-48fa-802d-e19f6d5e5c7b"},
    {"id": det_uuid("PROJECT_EXPENDITURE"), "entity_code": "PROJECT_EXPENDITURE", "entity_name": "Project Expenditure Item",
     "erp_module_id": MOD["PPM"], "level": 2, "parent_id": "64ec7e6c-6479-48fa-802d-e19f6d5e5c7b"},
    # HCM Reference Data (read-only but needed for GET enrichment)
    {"id": det_uuid("HCM_DEPARTMENT"), "entity_code": "HCM_DEPARTMENT", "entity_name": "Department",
     "erp_module_id": MOD["HCM"], "level": 1, "parent_id": None},
    {"id": det_uuid("HCM_JOB"), "entity_code": "HCM_JOB", "entity_name": "Job",
     "erp_module_id": MOD["HCM"], "level": 1, "parent_id": None},
    {"id": det_uuid("HCM_LOCATION"), "entity_code": "HCM_LOCATION", "entity_name": "Location",
     "erp_module_id": MOD["HCM"], "level": 1, "parent_id": None},
    {"id": det_uuid("HCM_GRADE"), "entity_code": "HCM_GRADE", "entity_name": "Grade",
     "erp_module_id": MOD["HCM"], "level": 1, "parent_id": None},
    {"id": det_uuid("HCM_POSITION"), "entity_code": "HCM_POSITION", "entity_name": "Position",
     "erp_module_id": MOD["HCM"], "level": 1, "parent_id": None},
]


# ═══════════════════════════════════════════════════════════════════════════
# 2. ORACLE FUSION ENDPOINTS — every POST endpoint from all 16 docs
#    Plus corresponding GET/PATCH/DELETE for the same resources
# ═══════════════════════════════════════════════════════════════════════════

def _post_ep(code, name, url, entity_code, module, seq, parent_code=None, parent_id_field=None):
    """Helper to build a POST endpoint dict."""
    ep = {
        "endpoint_code": code,
        "endpoint_name": name,
        "protocol": "REST",
        "rest_method": "POST",
        "rest_endpoint_url": url,
        "entity_type_id": det_uuid(entity_code),
        "erp_module_id": MOD.get(module),
        "erp_system_id": ORACLE_FUSION_ERP_ID,
        "load_sequence": seq,
        "clientdata_table_name": f"load_{code.lower()}_v1",
        "field_mappings": {},
        "is_active": True,
    }
    if parent_code:
        ep["rest_parent_endpoint_id"] = None  # Will be resolved
        ep["rest_parent_id_field"] = parent_id_field
    return ep

def _crud_eps(base_code, base_name, base_url, entity_code, module, seq,
              id_field=None, parent_code=None, parent_id_field=None):
    """Generate POST/GET/GET_ALL/PATCH/DELETE for one resource."""
    id_placeholder = f"{{{id_field}}}" if id_field else "{Id}"
    eps = [
        _post_ep(f"{base_code}_REST_CREATE", f"{base_name} - Create",
                 base_url, entity_code, module, seq, parent_code, parent_id_field),
        {
            "endpoint_code": f"{base_code}_REST_GET",
            "endpoint_name": f"{base_name} - Get",
            "protocol": "REST", "rest_method": "GET",
            "rest_endpoint_url": f"{base_url}/{id_placeholder}",
            "entity_type_id": det_uuid(entity_code),
            "erp_module_id": MOD.get(module),
            "erp_system_id": ORACLE_FUSION_ERP_ID,
            "load_sequence": seq,
            "clientdata_table_name": f"load_{base_code.lower()}_v1",
            "field_mappings": {},
            "is_active": True,
        },
        {
            "endpoint_code": f"{base_code}_REST_GET_ALL",
            "endpoint_name": f"{base_name} - Get all",
            "protocol": "REST", "rest_method": "GET",
            "rest_endpoint_url": base_url,
            "entity_type_id": det_uuid(entity_code),
            "erp_module_id": MOD.get(module),
            "erp_system_id": ORACLE_FUSION_ERP_ID,
            "load_sequence": seq,
            "clientdata_table_name": f"load_{base_code.lower()}_v1",
            "field_mappings": {},
            "is_active": True,
        },
        {
            "endpoint_code": f"{base_code}_REST_UPDATE",
            "endpoint_name": f"{base_name} - Update",
            "protocol": "REST", "rest_method": "PATCH",
            "rest_endpoint_url": f"{base_url}/{id_placeholder}",
            "entity_type_id": det_uuid(entity_code),
            "erp_module_id": MOD.get(module),
            "erp_system_id": ORACLE_FUSION_ERP_ID,
            "load_sequence": seq,
            "clientdata_table_name": f"load_{base_code.lower()}_v1",
            "field_mappings": {},
            "is_active": True,
        },
        {
            "endpoint_code": f"{base_code}_REST_DELETE",
            "endpoint_name": f"{base_name} - Delete",
            "protocol": "REST", "rest_method": "DELETE",
            "rest_endpoint_url": f"{base_url}/{id_placeholder}",
            "entity_type_id": det_uuid(entity_code),
            "erp_module_id": MOD.get(module),
            "erp_system_id": ORACLE_FUSION_ERP_ID,
            "load_sequence": seq,
            "clientdata_table_name": f"load_{base_code.lower()}_v1",
            "field_mappings": {},
            "is_active": True,
        },
    ]
    return eps

FSCM = "{pod_base_url}/fscmRestApi/resources/{rest_version}"
HCM  = "{pod_base_url}/hcmRestApi/resources/{rest_version}"
CRM  = "{pod_base_url}/crmRestApi/resources/{rest_version}"

ALL_ENDPOINTS = []

# ── AR Invoices (receivablesInvoices) ────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("FIN_AR_INV", "AR Invoice", f"{FSCM}/receivablesInvoices",
                           "AR_INVOICE", "AR", 20, "CustomerTrxId")
ALL_ENDPOINTS += _crud_eps("FIN_AR_INV_LINE", "AR Invoice Line",
                           f"{FSCM}/receivablesInvoices/{{CustomerTrxId}}/child/receivablesInvoiceLines",
                           "AR_INVOICE_LINE", "AR", 21, "CustomerTrxLineId")
ALL_ENDPOINTS += _crud_eps("FIN_AR_RECEIPT", "AR Standard Receipt", f"{FSCM}/standardReceipts",
                           "AR_RECEIPT", "AR", 22, "ReceiptId")
ALL_ENDPOINTS += _crud_eps("FIN_AR_CREDIT_MEMO", "AR Credit Memo", f"{FSCM}/receivablesInvoices",
                           "AR_CREDIT_MEMO", "AR", 23, "CustomerTrxId")
ALL_ENDPOINTS += _crud_eps("FIN_AR_ADJUSTMENT", "AR Adjustment",
                           f"{FSCM}/receivablesInvoices/{{CustomerTrxId}}/child/receivablesInvoiceAdjustments",
                           "AR_ADJUSTMENT", "AR", 24, "AdjustmentId")

# ── Sales Orders ─────────────────────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("OM_SO", "Sales Order", f"{FSCM}/salesOrders",
                           "SALES_ORDER", "OM", 30, "HeaderId")
ALL_ENDPOINTS += _crud_eps("OM_SO_LINE", "Sales Order Line",
                           f"{FSCM}/salesOrders/{{HeaderId}}/child/lines",
                           "SALES_ORDER_LINE", "OM", 31, "LineId")

# ── Opportunities ────────────────────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("CRM_OPP", "Opportunity", f"{CRM}/opportunities",
                           "OPPORTUNITY", "FIN", 40, "OptyId")
ALL_ENDPOINTS += _crud_eps("CRM_OPP_REVENUE", "Opportunity Revenue Line",
                           f"{CRM}/opportunities/{{OptyId}}/child/Revenue",
                           "OPPORTUNITY_REVENUE", "FIN", 41, "RevnId")
ALL_ENDPOINTS += _crud_eps("CRM_OPP_NOTE", "Opportunity Note",
                           f"{CRM}/opportunities/{{OptyId}}/child/Note",
                           "OPPORTUNITY_NOTE", "FIN", 42, "NoteId")

# ── Assets (Maintenance / Installed Base) ────────────────────────────────
ALL_ENDPOINTS += _crud_eps("MNT_ASSET", "Maintenance Asset", f"{FSCM}/maintenanceAssets",
                           "MAINTENANCE_ASSET", "FA", 50, "AssetId")
ALL_ENDPOINTS += _crud_eps("MNT_WORK_ORDER", "Maintenance Work Order", f"{FSCM}/maintenanceWorkOrders",
                           "MAINTENANCE_WORK_ORDER", "FA", 51, "WorkOrderId")
ALL_ENDPOINTS += _crud_eps("MNT_PROGRAM", "Maintenance Program", f"{FSCM}/maintenancePrograms",
                           "MAINTENANCE_PROGRAM", "FA", 52, "ProgramId")
ALL_ENDPOINTS += _crud_eps("MNT_METER", "Meter Reading", f"{FSCM}/meterReadings",
                           "METER_READING", "FA", 53, "MeterReadingId")
ALL_ENDPOINTS += _crud_eps("CSE_INSTALLED", "Installed Base Asset", f"{FSCM}/installedBaseAssets",
                           "INSTALLED_BASE_ASSET", "FA", 54, "InstalledBaseAssetId")
ALL_ENDPOINTS += _crud_eps("CSE_ASSET_GROUP", "Asset Group", f"{FSCM}/assetGroups",
                           "ASSET_GROUP", "FA", 55, "AssetGroupId")
ALL_ENDPOINTS += [_post_ep("ERP_INTEGRATION_REST_CREATE", "ERP Integration (FBDI Upload)",
                           f"{FSCM}/erpintegrations", "ERP_INTEGRATION", "FA", 56)]

# ── GL / Chart of Accounts ──────────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("GL_ACCOUNT", "GL Account", f"{FSCM}/glAccounts",
                           "GL_ACCOUNT", "GL", 60, "AccountId")
ALL_ENDPOINTS += _crud_eps("GL_JOURNAL", "GL Journal", f"{FSCM}/generalLedgerJournals",
                           "GL_JOURNAL", "GL", 61, "JournalId")
ALL_ENDPOINTS += _crud_eps("GL_PERIOD", "GL Period", f"{FSCM}/glPeriodStatuses",
                           "GL_PERIOD", "GL", 62, "PeriodId")
ALL_ENDPOINTS += _crud_eps("GL_BALANCE", "GL Balance", f"{FSCM}/accountBalances",
                           "GL_BALANCE", "GL", 63, "BalanceId")

# ── Inventory ────────────────────────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("INV_ONHAND", "Inventory On-Hand", f"{FSCM}/inventoryOnhandBalances",
                           "INVENTORY_ONHAND", "INV", 70, "OnhandQuantityId")
ALL_ENDPOINTS += _crud_eps("INV_TXN", "Inventory Transaction", f"{FSCM}/inventoryTransactions",
                           "INVENTORY_TRANSACTION", "INV", 71, "TransactionId")
ALL_ENDPOINTS += _crud_eps("INV_LOT", "Inventory Lot",
                           f"{FSCM}/inventoryOnhandBalances/{{OnhandQuantityId}}/child/lots",
                           "INVENTORY_LOT", "INV", 72, "LotId")

# ── Incentive Compensation ───────────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("HCM_IC_PLAN", "Incentive Comp Plan", f"{HCM}/incentiveCompensationPlans",
                           "INCENTIVE_COMP_PLAN", "HCM", 80, "PlanId")
ALL_ENDPOINTS += _crud_eps("HCM_IC_PARTICIPANT", "Incentive Comp Participant",
                           f"{HCM}/incentiveCompensationParticipants",
                           "INCENTIVE_COMP_PARTICIPANT", "HCM", 81, "ParticipantId")

# ── Quotes / Pricing ────────────────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("OM_QUOTE", "Sales Quote", f"{FSCM}/salesQuotes",
                           "SALES_QUOTE", "OM", 90, "QuoteHeaderId")
ALL_ENDPOINTS += _crud_eps("OM_QUOTE_LINE", "Sales Quote Line",
                           f"{FSCM}/salesQuotes/{{QuoteHeaderId}}/child/lines",
                           "SALES_QUOTE_LINE", "OM", 91, "QuoteLineId")

# ── Customer child resources (use existing entity IDs from DB) ───────────
# CUSTOMER_SITES already exists: 8787416b-c3ba-3760-7185-7c13d57201b1
# CUSTOMER_CONTACTS already exists: 8787416b-c3ba-3760-7185-7c13d57201b2
EXISTING_ENTITY_IDS = {
    "CUSTOMER_SITES":    "8787416b-c3ba-3760-7185-7c13d57201b1",
    "CUSTOMER_CONTACTS": "8787416b-c3ba-3760-7185-7c13d57201b2",
    "SUPPLIER_SITES":    "9898417c-d4cb-4871-8196-8d24e68312a2",
    "SUPPLIER_CONTACTS": "9898417c-d4cb-4871-8196-8d24e68312a3",
    "SUPPLIER_ADDRESSES":"9898417c-d4cb-4871-8196-8d24e68312a4",
    "FIN_CUSTOMER":      "cbbddda3-7cb0-448f-9d6a-0a844bb5cc3e",
    "FIN_SUPPLIER":      "b3ba808c-857b-4f76-8a4f-759f244d7e91",
    "FIN_SUPPLIER_SITE": "f24bb15a-5d72-4f34-9fa7-06e3ab1a52f9",
    "HCM_WORKER":        "c5461230-14d4-4c37-af8d-7c4d47444e97",
    "HCM_ASSIGNMENT":    "58fb3503-aad9-4e0b-8bad-d5376fd68eb0",
    "PPM_PROJECT":       "64ec7e6c-6479-48fa-802d-e19f6d5e5c7b",
    "PPM_TASK":          "48cb3164-0e03-4a6e-9dea-7a21ce7f2140",
    "SCM_ITEM":          "0ded45ae-b2ff-4791-8f3e-53a2c642f133",
    "FIN_INVOICE":       "29c85d4d-8add-45df-9938-9e94ae138e53",
    "FIN_INVOICE_LINE":  "201f80ec-55c3-471d-9779-10a80fc0d6cc",
    "PROC_PO":           "bf4483f7-d01b-4aef-b052-3fe550a4b10a",
    "PROC_PO_LINE":      "ea3dad2f-f449-4775-a931-62e0deff7982",
    "PROC_REQ":          "e85c9e08-e105-41f4-811c-71d960975205",
    "PROC_REQ_LINE":     "47f3554c-70be-4201-afdd-201f8db09148",
}

def _cust_child_ep(base_code, name, url, existing_entity_key, module, seq, id_field):
    """CRUD endpoints using an existing entity_type_id from DB."""
    eid = EXISTING_ENTITY_IDS[existing_entity_key]
    eps = _crud_eps(base_code, name, url, "PLACEHOLDER", module, seq, id_field)
    for ep in eps:
        ep["entity_type_id"] = eid  # Override with existing DB ID
    return eps

ALL_ENDPOINTS += _cust_child_ep("FIN_CUST_SITE", "Customer Site",
                           f"{FSCM}/customers/{{CustomerId}}/child/sites",
                           "CUSTOMER_SITES", "FIN", 12, "SiteId")
ALL_ENDPOINTS += _cust_child_ep("FIN_CUST_CONTACT", "Customer Contact",
                           f"{FSCM}/customers/{{CustomerId}}/child/contacts",
                           "CUSTOMER_CONTACTS", "FIN", 13, "ContactId")
ALL_ENDPOINTS += _crud_eps("FIN_CUST_ACCOUNT", "Customer Account",
                           f"{FSCM}/customers/{{CustomerId}}/child/accounts",
                           "CUSTOMER_ACCOUNT", "FIN", 14, "AccountId")

# ── Supplier child resources (use existing entity IDs) ───────────────────
ALL_ENDPOINTS += _cust_child_ep("FIN_SUPP_CONTACT", "Supplier Contact",
                           f"{FSCM}/suppliers/{{SupplierId}}/child/contacts",
                           "SUPPLIER_CONTACTS", "AP", 16, "ContactId")
ALL_ENDPOINTS += _cust_child_ep("FIN_SUPP_ADDRESS", "Supplier Address",
                           f"{FSCM}/suppliers/{{SupplierId}}/child/addresses",
                           "SUPPLIER_ADDRESSES", "AP", 17, "AddressId")
ALL_ENDPOINTS += _crud_eps("FIN_SUPP_BANK", "Supplier Bank Account",
                           f"{FSCM}/suppliers/{{SupplierId}}/child/bankAccounts",
                           "SUPPLIER_BANK_ACCOUNT", "AP", 18, "BankAccountId")

# ── Employee sub-entities ────────────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("HCM_PERSON_PHONE", "Person Phone", f"{HCM}/personPhones",
                           "PERSON_PHONE", "HCM", 5, "PhoneId")
ALL_ENDPOINTS += _crud_eps("HCM_PERSON_EMAIL", "Person Email", f"{HCM}/personEmails",
                           "PERSON_EMAIL", "HCM", 6, "EmailId")
ALL_ENDPOINTS += _crud_eps("HCM_PERSON_NAME", "Person Name", f"{HCM}/personNames",
                           "PERSON_NAME", "HCM", 7, "PersonNameId")

# ── HCM Reference Data (GET-only) ───────────────────────────────────────
for ref_code, ref_name, ref_url, ref_entity in [
    ("HCM_DEPARTMENT", "Department", f"{HCM}/departments", "HCM_DEPARTMENT"),
    ("HCM_JOB", "Job", f"{HCM}/jobs", "HCM_JOB"),
    ("HCM_LOCATION", "Location", f"{HCM}/locations", "HCM_LOCATION"),
    ("HCM_GRADE", "Grade", f"{HCM}/grades", "HCM_GRADE"),
    ("HCM_POSITION", "Position", f"{HCM}/positions", "HCM_POSITION"),
]:
    ALL_ENDPOINTS.append({
        "endpoint_code": f"{ref_code}_REST_GET_ALL",
        "endpoint_name": f"{ref_name} - Get all",
        "protocol": "REST", "rest_method": "GET",
        "rest_endpoint_url": ref_url,
        "entity_type_id": det_uuid(ref_entity),
        "erp_module_id": MOD["HCM"],
        "erp_system_id": ORACLE_FUSION_ERP_ID,
        "load_sequence": 0,
        "clientdata_table_name": f"ref_{ref_code.lower()}",
        "field_mappings": {},
        "is_active": True,
    })
    ALL_ENDPOINTS.append({
        "endpoint_code": f"{ref_code}_REST_GET",
        "endpoint_name": f"{ref_name} - Get",
        "protocol": "REST", "rest_method": "GET",
        "rest_endpoint_url": f"{ref_url}/{{Id}}",
        "entity_type_id": det_uuid(ref_entity),
        "erp_module_id": MOD["HCM"],
        "erp_system_id": ORACLE_FUSION_ERP_ID,
        "load_sequence": 0,
        "clientdata_table_name": f"ref_{ref_code.lower()}",
        "field_mappings": {},
        "is_active": True,
    })

# ── Item Master child resources ──────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("SCM_ITEM_CAT", "Item Category",
                           f"{FSCM}/items/{{ItemId}}/child/categories",
                           "ITEM_CATEGORY", "SCM", 33, "CategoryId")
ALL_ENDPOINTS += _crud_eps("SCM_ITEM_REV", "Item Revision",
                           f"{FSCM}/items/{{ItemId}}/child/revisions",
                           "ITEM_REVISION", "SCM", 34, "RevisionId")

# ── Project child resources ──────────────────────────────────────────────
ALL_ENDPOINTS += _crud_eps("PPM_TEAM", "Project Team Member",
                           f"{FSCM}/projects/{{ProjectId}}/child/teamMembers",
                           "PROJECT_TEAM_MEMBER", "PPM", 36, "TeamMemberId")
ALL_ENDPOINTS += _crud_eps("PPM_EXPENDITURE", "Project Expenditure Item",
                           f"{FSCM}/projectExpenditureItems",
                           "PROJECT_EXPENDITURE", "PPM", 37, "ExpenditureItemId")


# ═══════════════════════════════════════════════════════════════════════════
# 3. ORACLE FUSION SCHEMAS — writable_fields + sample payloads
#    One schema per base endpoint code for POST endpoints
# ═══════════════════════════════════════════════════════════════════════════

def _field(name, ftype="string", required=False, max_len=None, desc=None):
    d = {"name": name, "type": ftype, "required": required}
    if max_len:
        d["maxLength"] = max_len
    if desc:
        d["description"] = desc
    return d

SCHEMAS = {
    # ── AR Invoice ────────────────────────────────────────────────────
    "FIN_AR_INV": {
        "writable_fields": [
            _field("TransactionNumber", "string", True, 30, "User-assigned invoice number"),
            _field("TransactionDate", "date", True, desc="Invoice date"),
            _field("BusinessUnit", "string", True, 240),
            _field("TransactionTypeName", "string", True, 150),
            _field("BatchSourceName", "string", True, 150),
            _field("BillToCustomerName", "string", True, 360),
            _field("BillToCustomerNumber", "string", False, 30),
            _field("BillToSiteUseCode", "string", False, 30),
            _field("AccountingDate", "date", False),
            _field("InvoiceCurrencyCode", "string", True, 15),
            _field("PaymentTermsName", "string", False, 50),
            _field("Description", "string", False, 240),
            _field("PurchaseOrder", "string", False, 50),
            _field("PrintOption", "string", False, 30),
            _field("invoiceLines", "array", False, desc="Nested invoice lines"),
        ],
        "response_fields": [
            _field("CustomerTrxId", "integer", True, desc="Oracle internal ID"),
            _field("TransactionNumber", "string", True),
            _field("TransactionDate", "date"),
            _field("TransactionClass", "string"),
            _field("TransactionTypeName", "string"),
            _field("BusinessUnit", "string"),
            _field("BillToCustomerName", "string"),
            _field("BillToCustomerNumber", "string"),
            _field("InvoiceCurrencyCode", "string"),
            _field("EnteredAmount", "number"),
            _field("BalanceDue", "number"),
            _field("InvoiceStatus", "string"),
            _field("AccountingStatus", "string"),
            _field("PaymentTermsName", "string"),
            _field("DueDate", "date"),
            _field("CreationDate", "datetime"),
            _field("CreatedBy", "string"),
        ],
    },
    # ── AR Receipt ────────────────────────────────────────────────────
    "FIN_AR_RECEIPT": {
        "writable_fields": [
            _field("ReceiptNumber", "string", True, 30),
            _field("ReceiptDate", "date", True),
            _field("BusinessUnit", "string", True, 240),
            _field("ReceiptMethodName", "string", True, 100),
            _field("CurrencyCode", "string", True, 15),
            _field("Amount", "number", True),
            _field("CustomerName", "string", True, 360),
            _field("CustomerNumber", "string", False, 30),
            _field("Comments", "string", False, 240),
        ],
        "response_fields": [
            _field("ReceiptId", "integer", True),
            _field("ReceiptNumber", "string"),
            _field("ReceiptDate", "date"),
            _field("Amount", "number"),
            _field("Status", "string"),
            _field("CurrencyCode", "string"),
        ],
    },
    # ── Sales Order ──────────────────────────────────────────────────
    "OM_SO": {
        "writable_fields": [
            _field("OrderNumber", "string", False, 30),
            _field("OrderTypeCode", "string", True, 30),
            _field("BusinessUnitName", "string", True, 240),
            _field("BuyingPartyName", "string", True, 360),
            _field("BuyingPartyNumber", "string", False, 30),
            _field("RequestedShipDate", "date", False),
            _field("TransactionalCurrencyCode", "string", True, 15),
            _field("FreezePriceFlag", "boolean", False),
            _field("SubmittedFlag", "boolean", False),
            _field("lines", "array", False, desc="Order lines"),
        ],
        "response_fields": [
            _field("HeaderId", "integer", True),
            _field("OrderNumber", "string"),
            _field("OrderTypeCode", "string"),
            _field("StatusCode", "string"),
            _field("BuyingPartyName", "string"),
            _field("TransactionalCurrencyCode", "string"),
            _field("TotalAmount", "number"),
            _field("CreationDate", "datetime"),
        ],
    },
    # ── Opportunity ──────────────────────────────────────────────────
    "CRM_OPP": {
        "writable_fields": [
            _field("Name", "string", True, 400),
            _field("TargetPartyName", "string", True, 360),
            _field("TargetPartyId", "integer", False),
            _field("StatusCode", "string", False, 30),
            _field("SalesStage", "string", False, 100),
            _field("WinProbability", "number", False),
            _field("Revenue", "number", False),
            _field("CurrencyCode", "string", False, 15),
            _field("CloseDate", "date", False),
            _field("Description", "string", False, 2000),
            _field("SalesChannelCode", "string", False, 30),
            _field("OwnerResourcePartyId", "integer", False),
        ],
        "response_fields": [
            _field("OptyId", "integer", True),
            _field("OptyNumber", "string"),
            _field("Name", "string"),
            _field("StatusCode", "string"),
            _field("SalesStage", "string"),
            _field("WinProbability", "number"),
            _field("Revenue", "number"),
            _field("CurrencyCode", "string"),
            _field("TargetPartyName", "string"),
            _field("CloseDate", "date"),
            _field("CreationDate", "datetime"),
        ],
    },
    # ── Maintenance Asset ────────────────────────────────────────────
    "MNT_ASSET": {
        "writable_fields": [
            _field("AssetNumber", "string", True, 80),
            _field("AssetDescription", "string", True, 240),
            _field("AssetType", "string", True, 30),
            _field("AssetCriticality", "string", False, 30),
            _field("SerialNumber", "string", False, 80),
            _field("ManufacturerName", "string", False, 240),
            _field("ModelNumber", "string", False, 80),
            _field("OwningDepartment", "string", False, 240),
            _field("MaintainableFlag", "boolean", False),
            _field("ItemNumber", "string", False, 80),
            _field("Organization", "string", True, 240),
        ],
        "response_fields": [
            _field("AssetId", "integer", True),
            _field("AssetNumber", "string"),
            _field("AssetDescription", "string"),
            _field("AssetType", "string"),
            _field("Status", "string"),
            _field("Organization", "string"),
        ],
    },
    # ── Installed Base Asset ─────────────────────────────────────────
    "CSE_INSTALLED": {
        "writable_fields": [
            _field("InstanceNumber", "string", True, 80),
            _field("InstanceDescription", "string", True, 240),
            _field("ItemNumber", "string", True, 300),
            _field("SerialNumber", "string", False, 80),
            _field("Quantity", "number", True),
            _field("UOM", "string", True, 25),
            _field("OwnerPartyName", "string", True, 360),
            _field("OwnerAccountNumber", "string", False, 30),
            _field("InstallDate", "date", False),
            _field("LocationType", "string", False, 30),
        ],
        "response_fields": [
            _field("InstalledBaseAssetId", "integer", True),
            _field("InstanceNumber", "string"),
            _field("InstanceDescription", "string"),
            _field("Status", "string"),
            _field("ItemNumber", "string"),
        ],
    },
    # ── ERP Integration (FBDI) ───────────────────────────────────────
    "ERP_INTEGRATION": {
        "writable_fields": [
            _field("OperationName", "string", True, 100, "importBulkData or submitESSJobRequest"),
            _field("DocumentContent", "string", False, desc="Base64 encoded file content"),
            _field("DocumentAccount", "string", False, 200),
            _field("ContentType", "string", False, 100),
            _field("FileName", "string", False, 200),
            _field("JobName", "string", False, 200, "ESS job name for submitESSJobRequest"),
            _field("ParameterList", "string", False, 4000),
        ],
        "response_fields": [
            _field("DocumentId", "integer", True),
            _field("OperationName", "string"),
            _field("FileName", "string"),
            _field("ProcessId", "integer"),
            _field("ESSJobId", "integer"),
        ],
    },
    # ── GL Account ───────────────────────────────────────────────────
    "GL_ACCOUNT": {
        "writable_fields": [
            _field("AccountCombination", "string", True, 240),
            _field("ChartOfAccountsName", "string", True, 240),
            _field("LedgerName", "string", True, 240),
            _field("Segment1", "string", True, 25),
            _field("Segment2", "string", False, 25),
            _field("Segment3", "string", False, 25),
            _field("Segment4", "string", False, 25),
            _field("Segment5", "string", False, 25),
            _field("AccountType", "string", False, 30),
            _field("EnabledFlag", "string", False, 1),
        ],
        "response_fields": [
            _field("CodeCombinationId", "integer", True),
            _field("AccountCombination", "string"),
            _field("ChartOfAccountsName", "string"),
            _field("AccountType", "string"),
        ],
    },
    # ── GL Journal ───────────────────────────────────────────────────
    "GL_JOURNAL": {
        "writable_fields": [
            _field("JournalBatchName", "string", True, 100),
            _field("JournalName", "string", True, 100),
            _field("LedgerName", "string", True, 240),
            _field("AccountingPeriodName", "string", True, 15),
            _field("Description", "string", False, 240),
            _field("JournalCategoryName", "string", True, 25),
            _field("CurrencyCode", "string", True, 15),
            _field("journalLines", "array", False),
        ],
        "response_fields": [
            _field("JournalHeaderId", "integer", True),
            _field("JournalBatchName", "string"),
            _field("JournalName", "string"),
            _field("Status", "string"),
            _field("TotalDebitAmount", "number"),
            _field("TotalCreditAmount", "number"),
        ],
    },
    # ── Inventory On-Hand ────────────────────────────────────────────
    "INV_ONHAND": {
        "writable_fields": [
            _field("OrganizationCode", "string", True, 18),
            _field("ItemNumber", "string", True, 300),
            _field("SubinventoryCode", "string", True, 10),
            _field("LocatorName", "string", False, 250),
            _field("LotNumber", "string", False, 80),
            _field("Quantity", "number", True),
            _field("UOMCode", "string", True, 3),
            _field("SecondaryQuantity", "number", False),
            _field("SecondaryUOMCode", "string", False, 3),
        ],
        "response_fields": [
            _field("OnhandQuantityId", "integer", True),
            _field("OrganizationCode", "string"),
            _field("ItemNumber", "string"),
            _field("SubinventoryCode", "string"),
            _field("Quantity", "number"),
            _field("UOMCode", "string"),
        ],
    },
    # ── Incentive Comp Plan ──────────────────────────────────────────
    "HCM_IC_PLAN": {
        "writable_fields": [
            _field("PlanName", "string", True, 240),
            _field("PlanDescription", "string", False, 2000),
            _field("PlanType", "string", True, 30),
            _field("StartDate", "date", True),
            _field("EndDate", "date", False),
            _field("CurrencyCode", "string", True, 15),
            _field("Status", "string", False, 30),
        ],
        "response_fields": [
            _field("PlanId", "integer", True),
            _field("PlanName", "string"),
            _field("PlanType", "string"),
            _field("Status", "string"),
        ],
    },
    # ── Sales Quote ──────────────────────────────────────────────────
    "OM_QUOTE": {
        "writable_fields": [
            _field("QuoteNumber", "string", False, 30),
            _field("QuoteDescription", "string", False, 240),
            _field("CustomerName", "string", True, 360),
            _field("CustomerAccountNumber", "string", False, 30),
            _field("CurrencyCode", "string", True, 15),
            _field("ExpirationDate", "date", False),
            _field("PriceListName", "string", False, 240),
            _field("lines", "array", False),
        ],
        "response_fields": [
            _field("QuoteHeaderId", "integer", True),
            _field("QuoteNumber", "string"),
            _field("StatusCode", "string"),
            _field("CustomerName", "string"),
            _field("TotalAmount", "number"),
        ],
    },
}


# ═══════════════════════════════════════════════════════════════════════════
# 4. RESPONSE CAPTURE CONFIG — auto-set on every POST endpoint
# ═══════════════════════════════════════════════════════════════════════════

def build_response_capture_config(schema_key, endpoint_code):
    """Build response_capture_config from schema's response_fields."""
    schema = SCHEMAS.get(schema_key, {})
    resp_fields = schema.get("response_fields", [])
    if not resp_fields:
        return None

    capture_fields = []
    key_field = None
    for f in resp_fields:
        col = {
            "response_path": f["name"],
            "column_name": f["name"],
            "data_type": f.get("type", "string"),
        }
        if f.get("required") and f.get("type") in ("integer", "number"):
            col["is_key"] = True
            if not key_field:
                key_field = f["name"]
        capture_fields.append(col)

    return {
        "reference_table_name": f"ref_{endpoint_code.lower()}_responses",
        "capture_from_post": capture_fields,
        "key_column": key_field,
        "enrich_via_get": {
            "enabled": True,
            "endpoint_method": "GET",
            "additional_fields": [],
        },
    }


# ═══════════════════════════════════════════════════════════════════════════
# EXECUTE SEED
# ═══════════════════════════════════════════════════════════════════════════

def run():
    # ── 1. Seed entity types ─────────────────────────────────────────
    with p_engine.begin() as conn:
        existing_codes = {r[0] for r in conn.execute(
            sa.text("SELECT entity_code FROM entity_types")
        ).fetchall()}

        et_created = 0
        # Sort: parents (level 1) first, then children (level 2)
        sorted_ets = sorted(NEW_ENTITY_TYPES, key=lambda x: x.get("level", 1))
        for et in sorted_ets:
            if et["entity_code"] in existing_codes:
                continue
            level = et.get("level", 1)
            parent_id = et.get("parent_id")
            conn.execute(sa.text(
                "INSERT INTO entity_types "
                "(id, entity_code, entity_name, erp_module_id, level, "
                " parent_entity_type_id, is_standalone, is_active, is_system_defined) "
                "VALUES (:id, :entity_code, :entity_name, :erp_module_id, :level, "
                " :parent_entity_type_id, :is_standalone, true, false)"
            ), {
                "id": et["id"],
                "entity_code": et["entity_code"],
                "entity_name": et["entity_name"],
                "erp_module_id": et["erp_module_id"],
                "level": level,
                "parent_entity_type_id": parent_id,
                "is_standalone": level == 1,
            })
            et_created += 1
        print(f"Entity types: {et_created} created, {len(existing_codes)} already existed")

    # ── 2. Seed endpoints ────────────────────────────────────────────
    with p_engine.begin() as conn:
        existing_eps = {r[0] for r in conn.execute(
            sa.text("SELECT endpoint_code FROM oracle_fusion_endpoints")
        ).fetchall()}

        ep_created = 0
        for ep in ALL_ENDPOINTS:
            if ep["endpoint_code"] in existing_eps:
                continue

            # Resolve entity_type_id: check if it's a det_uuid or existing DB id
            entity_id = ep.get("entity_type_id")
            # Verify entity exists
            et_check = conn.execute(
                sa.text("SELECT id FROM entity_types WHERE id = :id"),
                {"id": entity_id}
            ).fetchone()
            if not et_check:
                entity_id = None  # Skip if entity doesn't exist

            # Build response_capture_config for POST endpoints
            rcc = None
            if ep.get("rest_method") == "POST":
                # Find matching schema key from endpoint code
                for sk in SCHEMAS:
                    if ep["endpoint_code"].startswith(sk):
                        rcc = build_response_capture_config(sk, ep["endpoint_code"])
                        break

            conn.execute(sa.text("""
                INSERT INTO oracle_fusion_endpoints (
                    endpoint_code, endpoint_name, protocol, rest_method,
                    rest_endpoint_url, entity_type_id, erp_module_id, erp_system_id,
                    load_sequence, clientdata_table_name, field_mappings,
                    response_capture_config, is_active
                ) VALUES (
                    :endpoint_code, :endpoint_name, :protocol, :rest_method,
                    :rest_endpoint_url, :entity_type_id, :erp_module_id, :erp_system_id,
                    :load_sequence, :clientdata_table_name, :field_mappings,
                    :response_capture_config, :is_active
                )
            """), {
                "endpoint_code": ep["endpoint_code"],
                "endpoint_name": ep["endpoint_name"],
                "protocol": ep["protocol"],
                "rest_method": ep["rest_method"],
                "rest_endpoint_url": ep.get("rest_endpoint_url"),
                "entity_type_id": entity_id,
                "erp_module_id": ep.get("erp_module_id"),
                "erp_system_id": ep.get("erp_system_id"),
                "load_sequence": ep.get("load_sequence"),
                "clientdata_table_name": ep["clientdata_table_name"],
                "field_mappings": json.dumps(ep.get("field_mappings", {})),
                "response_capture_config": json.dumps(rcc) if rcc else None,
                "is_active": ep.get("is_active", True),
            })
            ep_created += 1

        print(f"Endpoints: {ep_created} created, {len(existing_eps)} already existed")

    # ── 3. Seed schemas ──────────────────────────────────────────────
    with p_engine.begin() as conn:
        existing_schemas = {r[0] for r in conn.execute(
            sa.text("SELECT endpoint_code FROM oracle_fusion_schemas WHERE is_latest = true")
        ).fetchall()}

        schema_created = 0
        for schema_key, schema_data in SCHEMAS.items():
            # Find the POST endpoint for this schema
            post_code = f"{schema_key}_REST_CREATE"
            post_ep = None
            for ep in ALL_ENDPOINTS:
                if ep["endpoint_code"] == post_code:
                    post_ep = ep
                    break
            if not post_ep:
                continue

            if schema_key in existing_schemas:
                # Update existing schema with writable_fields if not set
                conn.execute(sa.text("""
                    UPDATE oracle_fusion_schemas
                    SET writable_fields = :writable_fields,
                        read_only_fields = :read_only_fields,
                        extraction_success = true,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE endpoint_code = :endpoint_code AND is_latest = true
                      AND (writable_fields IS NULL OR writable_fields = 'null'::jsonb)
                """), {
                    "endpoint_code": schema_key,
                    "writable_fields": json.dumps(schema_data["writable_fields"]),
                    "read_only_fields": json.dumps(schema_data.get("response_fields", [])),
                })
                continue

            conn.execute(sa.text("""
                INSERT INTO oracle_fusion_schemas (
                    endpoint_code, endpoint_url, protocol,
                    extraction_method, raw_schema, fields,
                    required_fields, optional_fields,
                    writable_fields, updatable_fields, read_only_fields,
                    sample_request_payload, sample_response_payload,
                    extraction_success, is_latest, schema_version, created_by
                ) VALUES (
                    :endpoint_code, :endpoint_url, :protocol,
                    :extraction_method, :raw_schema, :fields,
                    :required_fields, :optional_fields,
                    :writable_fields, :updatable_fields, :read_only_fields,
                    :sample_request_payload, :sample_response_payload,
                    true, true, 'v1', 'seed_script'
                )
            """), {
                "endpoint_code": schema_key,
                "endpoint_url": post_ep.get("rest_endpoint_url", ""),
                "protocol": "REST",
                "extraction_method": "doc_seed",
                "raw_schema": json.dumps({"source": "docs/Endpoints", "seeded": True}),
                "fields": json.dumps(schema_data["writable_fields"] + schema_data.get("response_fields", [])),
                "required_fields": json.dumps([f for f in schema_data["writable_fields"] if f.get("required")]),
                "optional_fields": json.dumps([f for f in schema_data["writable_fields"] if not f.get("required")]),
                "writable_fields": json.dumps(schema_data["writable_fields"]),
                "updatable_fields": json.dumps(schema_data["writable_fields"]),
                "read_only_fields": json.dumps(schema_data.get("response_fields", [])),
                "sample_request_payload": json.dumps({f["name"]: f"<{f['type']}>" for f in schema_data["writable_fields"]}),
                "sample_response_payload": json.dumps({f["name"]: f"<{f['type']}>" for f in schema_data.get("response_fields", [])}),
            })
            schema_created += 1

        print(f"Schemas: {schema_created} created, {len(existing_schemas)} already existed")

    # ── 4. Update existing POST endpoints with response_capture_config ──
    with p_engine.begin() as conn:
        rcc_updated = 0
        # Get all POST endpoints without response_capture_config
        rows = conn.execute(sa.text("""
            SELECT id, endpoint_code FROM oracle_fusion_endpoints
            WHERE rest_method = 'POST' AND response_capture_config IS NULL
        """)).fetchall()
        for row in rows:
            ep_id, ep_code = row
            # Find matching schema
            for sk in SCHEMAS:
                if ep_code.startswith(sk) or ep_code.replace("_REST_CREATE", "") == sk:
                    rcc = build_response_capture_config(sk, ep_code)
                    if rcc:
                        conn.execute(sa.text("""
                            UPDATE oracle_fusion_endpoints
                            SET response_capture_config = :rcc, updated_at = CURRENT_TIMESTAMP
                            WHERE id = :id
                        """), {"id": str(ep_id), "rcc": json.dumps(rcc)})
                        rcc_updated += 1
                    break

        print(f"Response capture configs: {rcc_updated} updated on POST endpoints")

    # ── Summary ──────────────────────────────────────────────────────
    with p_engine.connect() as conn:
        total_eps = conn.execute(sa.text("SELECT COUNT(*) FROM oracle_fusion_endpoints")).scalar()
        post_eps = conn.execute(sa.text("SELECT COUNT(*) FROM oracle_fusion_endpoints WHERE rest_method = 'POST'")).scalar()
        total_schemas = conn.execute(sa.text("SELECT COUNT(*) FROM oracle_fusion_schemas WHERE is_latest = true")).scalar()
        total_ets = conn.execute(sa.text("SELECT COUNT(*) FROM entity_types")).scalar()
        rcc_count = conn.execute(sa.text("SELECT COUNT(*) FROM oracle_fusion_endpoints WHERE response_capture_config IS NOT NULL")).scalar()

    print(f"\n=== FINAL STATE ===")
    print(f"Entity types:         {total_ets}")
    print(f"Total endpoints:      {total_eps}")
    print(f"  POST endpoints:     {post_eps}")
    print(f"  With resp capture:  {rcc_count}")
    print(f"Schemas (latest):     {total_schemas}")
    print(f"\nAll endpoints ready for schema extraction and load table generation.")


if __name__ == "__main__":
    run()
