"""DFMiner -- Seed pack data for all supported source systems

Revision ID: 20260228_0012_seed_pack_data
Revises: 20260228_0011_source_connector_tables
Create Date: 2026-02-28
"""
from alembic import op
from sqlalchemy import text

revision = "20260228_0012_seed_pack_data"
down_revision = "20260228_0011_source_connector_tables"
branch_labels = None
depends_on = None

# ── Seed Data ─────────────────────────────────────────────────────────────
# Each tuple: (connector_type, source_object, object_type, module, entity_code,
#              display_name, category, domain, priority, default_query)

_SAP_ECC = [
    ("SAP_ECC", "LFA1", "TABLE", "FI", "SUPPLIER_MASTER", "SAP Vendor Master", "MASTER", "PROCUREMENT", 10,
     "SELECT * FROM LFA1"),
    ("SAP_ECC", "LFB1", "TABLE", "FI", "SUPPLIER_SITES", "SAP Vendor Company Code", "MASTER", "PROCUREMENT", 20,
     "SELECT * FROM LFB1"),
    ("SAP_ECC", "KNA1", "TABLE", "FI", "CUSTOMER_MASTER", "SAP Customer Master", "MASTER", "RECEIVABLES", 10,
     "SELECT * FROM KNA1"),
    ("SAP_ECC", "KNB1", "TABLE", "FI", "CUSTOMER_SITES", "SAP Customer Company Code", "MASTER", "RECEIVABLES", 20,
     "SELECT * FROM KNB1"),
    ("SAP_ECC", "MARA", "TABLE", "MM", "ITEM_MASTER", "SAP Material Master", "MASTER", "INVENTORY", 10,
     "SELECT * FROM MARA"),
    ("SAP_ECC", "PA0001", "TABLE", "HR", "EMPLOYEE_MASTER", "SAP HR Master", "MASTER", "HCM", 10,
     "SELECT * FROM PA0001"),
    ("SAP_ECC", "SKA1", "TABLE", "FI", "CHART_OF_ACCOUNTS", "SAP GL Accounts", "SETUP", "FINANCIALS", 10,
     "SELECT * FROM SKA1"),
    ("SAP_ECC", "T001", "TABLE", "FI", "COMPANY_CODES", "SAP Company Codes", "SETUP", "FINANCIALS", 30,
     "SELECT * FROM T001"),
    ("SAP_ECC", "BSEG", "TABLE", "FI", "FI_LINE_ITEMS", "SAP FI Line Items", "TRANSACTION", "FINANCIALS", 50,
     "SELECT * FROM BSEG"),
    ("SAP_ECC", "EKKO", "TABLE", "MM", "PURCHASE_ORDERS", "SAP Purchase Orders", "TRANSACTION", "PROCUREMENT", 40,
     "SELECT * FROM EKKO"),
]

_ORACLE_FUSION = [
    ("ORACLE_FUSION", "POZ_SUPPLIERS", "VIEW", "PROCUREMENT", "SUPPLIER_MASTER",
     "Fusion Suppliers", "MASTER", "PROCUREMENT", 10,
     "SELECT * FROM POZ_SUPPLIERS"),
    ("ORACLE_FUSION", "POZ_SUPPLIER_SITES_ALL_M", "VIEW", "PROCUREMENT", "SUPPLIER_SITES",
     "Fusion Supplier Sites", "MASTER", "PROCUREMENT", 20,
     "SELECT * FROM POZ_SUPPLIER_SITES_ALL_M"),
    ("ORACLE_FUSION", "HZ_PARTIES", "VIEW", "AR", "CUSTOMER_MASTER",
     "Fusion Customers (TCA)", "MASTER", "RECEIVABLES", 10,
     "SELECT * FROM HZ_PARTIES WHERE PARTY_TYPE = 'ORGANIZATION'"),
    ("ORACLE_FUSION", "PER_ALL_PEOPLE_F", "VIEW", "HCM", "EMPLOYEE_MASTER",
     "Fusion Employees", "MASTER", "HCM", 10,
     "SELECT * FROM PER_ALL_PEOPLE_F WHERE TRUNC(SYSDATE) BETWEEN EFFECTIVE_START_DATE AND EFFECTIVE_END_DATE"),
    ("ORACLE_FUSION", "EGP_SYSTEM_ITEMS", "VIEW", "INV", "ITEM_MASTER",
     "Fusion Items", "MASTER", "INVENTORY", 10,
     "SELECT * FROM EGP_SYSTEM_ITEMS"),
    ("ORACLE_FUSION", "GL_CODE_COMBINATIONS", "VIEW", "GL", "CHART_OF_ACCOUNTS",
     "Fusion Chart of Accounts", "SETUP", "FINANCIALS", 10,
     "SELECT * FROM GL_CODE_COMBINATIONS"),
    ("ORACLE_FUSION", "FUN_ALL_BUSINESS_UNITS_V", "VIEW", "GL", "BUSINESS_UNITS",
     "Fusion Business Units", "SETUP", "FINANCIALS", 20,
     "SELECT * FROM FUN_ALL_BUSINESS_UNITS_V"),
    ("ORACLE_FUSION", "AP_INVOICES_ALL", "VIEW", "AP", "AP_INVOICES",
     "Fusion AP Invoices", "TRANSACTION", "PROCUREMENT", 40,
     "SELECT * FROM AP_INVOICES_ALL"),
]

_ORACLE_EBS = [
    ("ORACLE_EBS", "AP_SUPPLIERS", "TABLE", "AP", "SUPPLIER_MASTER",
     "EBS Suppliers", "MASTER", "PROCUREMENT", 10,
     "SELECT * FROM APPS.AP_SUPPLIERS"),
    ("ORACLE_EBS", "AP_SUPPLIER_SITES_ALL", "TABLE", "AP", "SUPPLIER_SITES",
     "EBS Supplier Sites", "MASTER", "PROCUREMENT", 20,
     "SELECT * FROM APPS.AP_SUPPLIER_SITES_ALL"),
    ("ORACLE_EBS", "HZ_PARTIES", "TABLE", "AR", "CUSTOMER_MASTER",
     "EBS Customers (TCA)", "MASTER", "RECEIVABLES", 10,
     "SELECT * FROM APPS.HZ_PARTIES WHERE PARTY_TYPE = 'ORGANIZATION'"),
    ("ORACLE_EBS", "MTL_SYSTEM_ITEMS_B", "TABLE", "INV", "ITEM_MASTER",
     "EBS Items", "MASTER", "INVENTORY", 10,
     "SELECT * FROM APPS.MTL_SYSTEM_ITEMS_B"),
    ("ORACLE_EBS", "PER_ALL_PEOPLE_F", "TABLE", "HR", "EMPLOYEE_MASTER",
     "EBS Employees", "MASTER", "HCM", 10,
     "SELECT * FROM APPS.PER_ALL_PEOPLE_F WHERE TRUNC(SYSDATE) BETWEEN EFFECTIVE_START_DATE AND EFFECTIVE_END_DATE"),
    ("ORACLE_EBS", "GL_CODE_COMBINATIONS", "TABLE", "GL", "CHART_OF_ACCOUNTS",
     "EBS Chart of Accounts", "SETUP", "FINANCIALS", 10,
     "SELECT * FROM APPS.GL_CODE_COMBINATIONS"),
]

_SALESFORCE = [
    ("SALESFORCE", "Account", "SOQL_OBJECT", "CRM", "CUSTOMER_MASTER",
     "Salesforce Accounts", "MASTER", "RECEIVABLES", 10,
     "SELECT Id, Name, Type, Industry, Phone, BillingCity, BillingCountry FROM Account"),
    ("SALESFORCE", "Contact", "SOQL_OBJECT", "CRM", "CUSTOMER_CONTACTS",
     "Salesforce Contacts", "MASTER", "RECEIVABLES", 20,
     "SELECT Id, FirstName, LastName, Email, Phone, AccountId FROM Contact"),
    ("SALESFORCE", "Opportunity", "SOQL_OBJECT", "SALES", "OPPORTUNITY",
     "Salesforce Opportunities", "TRANSACTION", "SALES", 30,
     "SELECT Id, Name, Amount, StageName, CloseDate, AccountId FROM Opportunity"),
    ("SALESFORCE", "Lead", "SOQL_OBJECT", "SALES", "LEAD",
     "Salesforce Leads", "MASTER", "SALES", 40,
     "SELECT Id, FirstName, LastName, Company, Email, Status FROM Lead"),
]

_DYNAMICS365 = [
    ("DYNAMICS365", "Vendors", "ODATA", "AP", "SUPPLIER_MASTER",
     "D365 Vendors", "MASTER", "PROCUREMENT", 10, None),
    ("DYNAMICS365", "Customers", "ODATA", "AR", "CUSTOMER_MASTER",
     "D365 Customers", "MASTER", "RECEIVABLES", 10, None),
    ("DYNAMICS365", "Products", "ODATA", "INV", "ITEM_MASTER",
     "D365 Products", "MASTER", "INVENTORY", 10, None),
    ("DYNAMICS365", "Workers", "ODATA", "HR", "EMPLOYEE_MASTER",
     "D365 Workers", "MASTER", "HCM", 10, None),
]

ALL_SEED_DATA = _SAP_ECC + _ORACLE_FUSION + _ORACLE_EBS + _SALESFORCE + _DYNAMICS365

_INSERT_SQL = text("""
    INSERT INTO dfminer_seed_pack_mappings (
        id, connector_type, source_object_name, source_object_type,
        source_module, entity_code, display_name, category, domain,
        priority, default_query, is_system, created_at, updated_at
    ) VALUES (
        gen_random_uuid(), :connector_type, :source_object_name, :source_object_type,
        :source_module, :entity_code, :display_name, :category, :domain,
        :priority, :default_query, true, NOW(), NOW()
    )
""")


def upgrade() -> None:
    conn = op.get_bind()
    for row in ALL_SEED_DATA:
        conn.execute(_INSERT_SQL, {
            "connector_type": row[0],
            "source_object_name": row[1],
            "source_object_type": row[2],
            "source_module": row[3],
            "entity_code": row[4],
            "display_name": row[5],
            "category": row[6],
            "domain": row[7],
            "priority": row[8],
            "default_query": row[9],
        })


def downgrade() -> None:
    op.execute("DELETE FROM dfminer_seed_pack_mappings WHERE is_system = true")
