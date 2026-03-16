"""
DFMiner — Oracle Fusion Cloud Table Catalog
Curated list of common Fusion Cloud tables organized by module.

Fusion Cloud SaaS restricts DBMS_XMLGEN from accessing data dictionary views
(USER_TABLES, ALL_TABLES, etc.), so we use a curated catalog for schema browsing.
This catalog covers the most commonly used tables across Fusion modules.
Users can still query any accessible table by typing its name in the SQL editor.
"""

# ─── Catalog Entry: (table_name, module, description) ────────────────────────

FUSION_TABLES: list[tuple[str, str, str]] = [
    # ── Procurement (PO) ──────────────────────────────────────────────────────
    ("POZ_SUPPLIERS", "PO", "Suppliers master"),
    ("POZ_SUPPLIER_SITES_ALL_M", "PO", "Supplier sites (merged)"),
    ("POZ_SUPPLIER_CONTACTS", "PO", "Supplier contacts"),
    ("PO_HEADERS_ALL", "PO", "Purchase order headers"),
    ("PO_LINES_ALL", "PO", "Purchase order lines"),
    ("PO_LINE_LOCATIONS_ALL", "PO", "PO line locations / schedules"),
    ("PO_DISTRIBUTIONS_ALL", "PO", "PO distributions"),
    ("POR_REQUISITION_HEADERS_ALL", "PO", "Requisition headers"),
    ("POR_REQUISITION_LINES_ALL", "PO", "Requisition lines"),
    ("PO_APPROVED_SUPPLIER_LIST", "PO", "Approved supplier list"),
    ("PO_ASL_ATTRIBUTES", "PO", "ASL attributes"),
    ("PO_AGENTS", "PO", "Purchasing agents / buyers"),
    ("PON_AUCTION_HEADERS_ALL", "PO", "Negotiation headers"),
    ("PON_AUCTION_ITEM_PRICES_ALL", "PO", "Negotiation line items"),
    ("PON_BID_HEADERS", "PO", "Negotiation bid headers"),

    # ── Payables (AP) ─────────────────────────────────────────────────────────
    ("AP_INVOICES_ALL", "AP", "Invoice headers"),
    ("AP_INVOICE_LINES_ALL", "AP", "Invoice lines"),
    ("AP_INVOICE_DISTRIBUTIONS_ALL", "AP", "Invoice distributions"),
    ("AP_PAYMENT_SCHEDULES_ALL", "AP", "Payment schedules"),
    ("AP_CHECKS_ALL", "AP", "Payment checks"),
    ("AP_INVOICE_PAYMENTS_ALL", "AP", "Invoice payments"),
    ("AP_HOLDS_ALL", "AP", "Invoice holds"),
    ("AP_TERMS_B", "AP", "Payment terms"),

    # ── Receivables (AR) ──────────────────────────────────────────────────────
    ("RA_CUSTOMER_TRX_ALL", "AR", "Customer transaction headers"),
    ("RA_CUSTOMER_TRX_LINES_ALL", "AR", "Customer transaction lines"),
    ("AR_PAYMENT_SCHEDULES_ALL", "AR", "AR payment schedules"),
    ("AR_CASH_RECEIPTS_ALL", "AR", "Cash receipts"),
    ("AR_RECEIVABLE_APPLICATIONS_ALL", "AR", "Receipt applications"),
    ("AR_ADJUSTMENTS_ALL", "AR", "AR adjustments"),

    # ── General Ledger (GL) ───────────────────────────────────────────────────
    ("GL_JE_HEADERS", "GL", "Journal entry headers"),
    ("GL_JE_LINES", "GL", "Journal entry lines"),
    ("GL_JE_BATCHES", "GL", "Journal entry batches"),
    ("GL_BALANCES", "GL", "Account balances"),
    ("GL_CODE_COMBINATIONS", "GL", "Chart of accounts combinations"),
    ("GL_LEDGERS", "GL", "Ledger definitions"),
    ("GL_PERIODS", "GL", "Accounting periods"),
    ("GL_DAILY_RATES", "GL", "Daily exchange rates"),

    # ── Subledger Accounting (XLA) ───────────────────────────────────────────
    ("XLA_AE_HEADERS", "GL", "Subledger accounting headers"),
    ("XLA_AE_LINES", "GL", "Subledger accounting lines"),
    ("XLA_TRANSACTION_ENTITIES", "GL", "Transaction entities"),
    ("XLA_EVENTS", "GL", "Accounting events"),

    # ── Fixed Assets (FA) ─────────────────────────────────────────────────────
    ("FA_ADDITIONS_B", "FA", "Asset additions"),
    ("FA_BOOKS", "FA", "Asset book assignments"),
    ("FA_DEPRN_SUMMARY", "FA", "Depreciation summary"),
    ("FA_DEPRN_DETAIL", "FA", "Depreciation detail"),
    ("FA_LOCATIONS", "FA", "Asset locations"),
    ("FA_CATEGORIES_B", "FA", "Asset categories"),
    ("FA_DISTRIBUTION_HISTORY", "FA", "Asset distribution history"),

    # ── Cash Management (CE) ──────────────────────────────────────────────────
    ("CE_BANK_ACCOUNTS", "CE", "Bank accounts"),
    ("CE_BANK_ACCT_BALANCES", "CE", "Bank account balances"),
    ("CE_STATEMENT_HEADERS", "CE", "Bank statement headers"),
    ("CE_STATEMENT_LINES", "CE", "Bank statement lines"),

    # ── Payments (PAY) ────────────────────────────────────────────────────────
    ("IBY_EXTERNAL_PAYEES_ALL", "PAY", "External payees"),
    ("IBY_PMT_INSTR_USES_ALL", "PAY", "Payment instrument uses"),
    ("IBY_EXT_BANK_ACCOUNTS", "PAY", "External bank accounts"),
    ("IBY_PAY_SERVICE_REQUESTS", "PAY", "Payment process requests"),

    # ── Trading Community / Party (TCA) ───────────────────────────────────────
    ("HZ_PARTIES", "AR", "TCA parties (customers, suppliers, organizations)"),
    ("HZ_PARTY_SITES", "AR", "Party sites / addresses"),
    ("HZ_LOCATIONS", "AR", "Physical locations"),
    ("HZ_CUST_ACCOUNTS", "AR", "Customer accounts"),
    ("HZ_CUST_ACCT_SITES_ALL", "AR", "Customer account sites"),
    ("HZ_CUST_SITE_USES_ALL", "AR", "Customer site uses (bill-to, ship-to)"),
    ("HZ_CONTACT_POINTS", "AR", "Contact points (email, phone, fax)"),
    ("HZ_ORG_CONTACTS", "AR", "Organization contacts"),
    ("HZ_RELATIONSHIPS", "AR", "Party relationships"),
    ("HZ_PARTY_USG_ASSIGNMENTS", "AR", "Party usage assignments"),
    ("HZ_CUST_PROFILE_CLASSES", "AR", "Customer profile classes"),

    # ── Human Capital (HCM) ───────────────────────────────────────────────────
    ("PER_ALL_PEOPLE_F", "HCM", "Person records (date-effective)"),
    ("PER_ALL_ASSIGNMENTS_M", "HCM", "Assignments (merged)"),
    ("PER_PERSON_NAMES_F", "HCM", "Person names (date-effective)"),
    ("PER_ADDRESSES_F", "HCM", "Person addresses (date-effective)"),
    ("PER_JOBS_F", "HCM", "Job definitions"),
    ("PER_GRADES_F", "HCM", "Grade definitions"),
    ("PER_POSITIONS_F", "HCM", "Position definitions"),
    ("PER_PERIODS_OF_SERVICE", "HCM", "Periods of service"),
    ("PER_PERSON_TYPE_USAGES_M", "HCM", "Person type usages"),
    ("HR_ALL_ORGANIZATION_UNITS_F", "HCM", "HR organization units"),
    ("HR_ORGANIZATION_UNITS", "HCM", "Organization units"),
    ("HR_LOCATIONS_ALL_F", "HCM", "HR locations"),
    ("PAY_PAYROLL_ASSIGNMENTS", "HCM", "Payroll assignments"),
    ("PAY_PAY_RELATIONSHIPS_F", "HCM", "Pay relationships"),
    ("PAY_ASSIGNED_PAYROLLS_DN", "HCM", "Assigned payrolls"),

    # ── Benefits (HCM) ───────────────────────────────────────────────────────
    ("BEN_PL_F", "HCM", "Benefit plans"),
    ("BEN_PRTT_ENRT_RSLT_F", "HCM", "Benefit enrollment results"),

    # ── Tax (TAX) ─────────────────────────────────────────────────────────────
    ("ZX_LINES", "TAX", "Tax lines"),
    ("ZX_RATES_B", "TAX", "Tax rates"),
    ("ZX_REGIMES_B", "TAX", "Tax regimes"),
    ("ZX_TAXES_B", "TAX", "Tax definitions"),
    ("ZX_JURISDICTIONS_B", "TAX", "Tax jurisdictions"),

    # ── Inventory (INV) ───────────────────────────────────────────────────────
    ("INV_ORG_PARAMETERS", "INV", "Inventory organization parameters"),
    ("EGP_SYSTEM_ITEMS_B", "PIM", "Item master"),
    ("EGO_ITEM_CATEGORIES", "PIM", "Item categories"),
    ("EGP_ITEM_CATEGORIES_B", "PIM", "Item categories (base)"),

    # ── Order Management (OM) ─────────────────────────────────────────────────
    ("DOO_HEADERS_ALL", "OM", "Sales order headers"),
    ("DOO_LINES_ALL", "OM", "Sales order lines"),
    ("DOO_FULFILL_LINES_ALL", "OM", "Fulfillment lines"),
    ("WSH_NEW_DELIVERIES", "OM", "Shipping deliveries"),
    ("WSH_DELIVERY_DETAILS", "OM", "Shipping delivery details"),

    # ── Projects (PJF) ────────────────────────────────────────────────────────
    ("PJF_PROJECTS_ALL_B", "PO", "Project headers"),
    ("PJF_PROJ_ELEMENTS_B", "PO", "Project tasks / elements"),
    ("PJF_PROJECT_TYPES_B", "PO", "Project types"),
    ("PJF_EXP_TYPES_B", "PO", "Expenditure types"),

    # ── Contracts (OKC) ───────────────────────────────────────────────────────
    ("OKC_K_HEADERS_ALL_B", "OKC", "Contract headers"),
    ("OKC_K_LINES_B", "OKC", "Contract lines"),

    # ── Foundation / Setup (FND) ──────────────────────────────────────────────
    ("FND_LOOKUP_VALUES", "FND", "Lookup values"),
    ("FND_LOOKUP_TYPES_B", "FND", "Lookup types"),
    ("FND_CURRENCIES_B", "FND", "Currencies"),
    ("FND_TERRITORIES_B", "FND", "Countries / territories"),
    ("FND_USER", "FND", "Application users"),
    ("FND_FLEX_VALUE_SETS", "FND", "Value sets"),
    ("FND_FLEX_VALUES", "FND", "Flex field values"),
    ("FND_SETID_SETS_B", "FND", "Set ID definitions"),

    # ── Intercompany (FUN) ────────────────────────────────────────────────────
    ("FUN_TRX_HEADERS", "FUN", "Intercompany transaction headers"),
    ("FUN_TRX_LINES", "FUN", "Intercompany transaction lines"),
    ("FUN_DIST_LINES", "FUN", "Intercompany distribution lines"),

    # ── Receiving (RCV) ───────────────────────────────────────────────────────
    ("RCV_SHIPMENT_HEADERS", "RCV", "Receipt headers"),
    ("RCV_SHIPMENT_LINES", "RCV", "Receipt lines"),
    ("RCV_TRANSACTIONS", "RCV", "Receipt transactions"),

    # ── Costing (COST) ────────────────────────────────────────────────────────
    ("CST_COST_DISTRIBUTIONS", "COST", "Cost distributions"),
]

# Build a lookup dict for O(1) access
_CATALOG_MAP: dict[str, tuple[str, str]] = {
    t[0]: (t[1], t[2]) for t in FUSION_TABLES
}


def get_catalog_tables() -> list[dict]:
    """Return the full curated catalog as a list of dicts."""
    return [
        {
            "table_name": name,
            "table_type": "TABLE",
            "num_rows": None,
            "module": module,
            "description": desc,
        }
        for name, module, desc in FUSION_TABLES
    ]


def search_catalog(query: str) -> list[dict]:
    """Search the catalog by table name pattern."""
    q = query.upper()
    return [
        {
            "table_name": name,
            "table_type": "TABLE",
            "num_rows": None,
            "module": module,
            "description": desc,
        }
        for name, module, desc in FUSION_TABLES
        if q in name
    ]


def get_module(table_name: str) -> str | None:
    """Get the module for a table from the catalog."""
    entry = _CATALOG_MAP.get(table_name.upper())
    return entry[0] if entry else None


# ─── Module Detection by Prefix ──────────────────────────────────────────────
# For tables not in the curated catalog, detect module from naming convention.

_MODULE_PREFIXES: list[tuple[str, str]] = [
    ("AP_", "AP"),
    ("POZ_", "PO"),
    ("PO_", "PO"),
    ("POR_", "PO"),
    ("GL_", "GL"),
    ("XLA_", "GL"),
    ("FA_", "FA"),
    ("HZ_", "AR"),
    ("RA_", "AR"),
    ("AR_", "AR"),
    ("CE_", "CE"),
    ("IBY_", "PAY"),
    ("PER_", "HCM"),
    ("PAY_", "HCM"),
    ("BEN_", "HCM"),
    ("ABS_", "HCM"),
    ("JG_", "TAX"),
    ("ZX_", "TAX"),
    ("INV_", "INV"),
    ("CST_", "COST"),
    ("RCV_", "RCV"),
    ("ASN_", "RCV"),
    ("OKC_", "OKC"),
    ("FUN_", "FUN"),
    ("FND_", "FND"),
    ("HR_", "HCM"),
    ("HWM_", "HCM"),
    ("WF_", "WF"),
    ("EGP_", "PIM"),
    ("EGO_", "PIM"),
    ("MSC_", "SCM"),
    ("WSH_", "OM"),
    ("DOO_", "OM"),
    ("ONT_", "OM"),
    ("QP_", "PRICE"),
    ("ICX_", "PROC"),
    ("ZPB_", "PLAN"),
    ("PJF_", "PO"),
    ("PON_", "PO"),
]


def detect_module(table_name: str) -> str | None:
    """Detect Oracle Fusion module from table name prefix or catalog."""
    # Check catalog first
    module = get_module(table_name)
    if module:
        return module
    # Fall back to prefix matching
    upper = table_name.upper()
    for prefix, mod in _MODULE_PREFIXES:
        if upper.startswith(prefix):
            return mod
    return None
