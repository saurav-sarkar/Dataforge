"""
DFMiner — REST Query Builder
Parses simple SQL and converts to Oracle Fusion REST API requests.

When BIP SOAP is unavailable (no report deployed), this module provides
a fallback by translating SELECT queries into Fusion REST API calls.

Supports:
  - SELECT columns FROM table WHERE conditions ORDER BY ... FETCH FIRST N ROWS
  - Table-to-REST-resource mapping (e.g. PO_HEADERS_ALL → purchaseOrders)
  - WHERE → ?q= filter conversion
  - Column selection → ?fields= parameter
  - Pagination via offset/limit with auto-fetch-all
"""
import logging
import re
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ParsedSQL:
    """Result of parsing a simple SELECT statement."""
    columns: list[str] = field(default_factory=list)  # ["*"] or ["col1", "col2"]
    table: str = ""  # Table name or REST resource path
    where: str = ""  # Raw WHERE clause
    order_by: str = ""  # Raw ORDER BY clause
    limit: int | None = None  # Row limit
    is_star: bool = False  # SELECT *
    original_sql: str = ""
    parse_error: str | None = None


# ─── Oracle Fusion Table → REST Resource Mapping ────────────────────────────
# Maps common Fusion DB table names to their REST API resource paths.
# Format: "TABLE_NAME": ("api_family", "resource_name")
# api_family: fscmRestApi, hcmRestApi, crmRestApi

TABLE_TO_REST: dict[str, tuple[str, str]] = {
    # ── Procurement ──
    "PO_HEADERS_ALL": ("fscmRestApi", "purchaseOrders"),
    "PO_HEADERS": ("fscmRestApi", "purchaseOrders"),
    "PO_LINES_ALL": ("fscmRestApi", "purchaseOrderLines"),
    "PO_LINES": ("fscmRestApi", "purchaseOrderLines"),
    "POR_REQUISITION_HEADERS_ALL": ("fscmRestApi", "requisitions"),
    "POR_REQUISITION_LINES_ALL": ("fscmRestApi", "requisitionLines"),

    # ── Suppliers ──
    "AP_SUPPLIERS": ("fscmRestApi", "suppliers"),
    "POZ_SUPPLIERS": ("fscmRestApi", "suppliers"),
    "POZ_SUPPLIER_SITES_ALL": ("fscmRestApi", "supplierSites"),
    "AP_SUPPLIER_SITES_ALL": ("fscmRestApi", "supplierSites"),
    "POZ_SUPPLIER_CONTACTS": ("fscmRestApi", "supplierContacts"),

    # ── Payables ──
    "AP_INVOICES_ALL": ("fscmRestApi", "invoices"),
    "AP_INVOICES": ("fscmRestApi", "invoices"),
    "AP_INVOICE_LINES_ALL": ("fscmRestApi", "invoiceLines"),
    "AP_PAYMENTS_ALL": ("fscmRestApi", "payments"),
    "AP_PAYMENT_SCHEDULES_ALL": ("fscmRestApi", "paymentSchedules"),

    # ── Receivables ──
    "RA_CUSTOMER_TRX_ALL": ("fscmRestApi", "receivablesInvoices"),
    "AR_PAYMENT_SCHEDULES_ALL": ("fscmRestApi", "arPaymentSchedules"),
    "AR_CASH_RECEIPTS_ALL": ("fscmRestApi", "standardReceipts"),

    # ── General Ledger ──
    "GL_JE_HEADERS": ("fscmRestApi", "journalEntries"),
    "GL_JE_LINES": ("fscmRestApi", "journalEntryLines"),
    "GL_BALANCES": ("fscmRestApi", "generalLedgerBalances"),
    "GL_CODE_COMBINATIONS": ("fscmRestApi", "glCodeCombinations"),
    "GL_LEDGERS": ("fscmRestApi", "ledgers"),
    "GL_PERIODS": ("fscmRestApi", "accountingPeriods"),

    # ── Fixed Assets ──
    "FA_ADDITIONS_B": ("fscmRestApi", "fixedAssets"),
    "FA_ADDITIONS": ("fscmRestApi", "fixedAssets"),
    "FA_BOOKS": ("fscmRestApi", "assetBooks"),

    # ── Trading Community (Customers/Parties) ──
    "HZ_PARTIES": ("crmRestApi", "tradingCommunityParties"),
    "HZ_PARTY_SITES": ("crmRestApi", "tradingCommunityPartySites"),
    "HZ_CUST_ACCOUNTS": ("fscmRestApi", "customerAccounts"),
    "HZ_CUST_ACCT_SITES_ALL": ("fscmRestApi", "customerAccountSites"),
    "HZ_LOCATIONS": ("fscmRestApi", "locations"),
    "HZ_CONTACT_POINTS": ("fscmRestApi", "contactPoints"),

    # ── Inventory ──
    "EGP_SYSTEM_ITEMS_B": ("fscmRestApi", "inventoryItems"),
    "INV_ORG_PARAMETERS": ("fscmRestApi", "inventoryOrganizations"),
    "INV_ONHAND_QUANTITIES_DETAIL": ("fscmRestApi", "inventoryOnhandBalances"),

    # ── Projects ──
    "PJF_PROJECTS_ALL_B": ("fscmRestApi", "projects"),
    "PJF_PROJECTS": ("fscmRestApi", "projects"),
    "PJF_TASKS_B": ("fscmRestApi", "projectTasks"),

    # ── Order Management ──
    "DOO_HEADERS_ALL": ("fscmRestApi", "salesOrders"),
    "DOO_LINES_ALL": ("fscmRestApi", "salesOrderLines"),

    # ── HCM (Human Capital Management) ──
    "PER_ALL_PEOPLE_F": ("hcmRestApi", "workers"),
    "PER_PERSONS": ("hcmRestApi", "workers"),
    "PER_ALL_ASSIGNMENTS_F": ("hcmRestApi", "assignments"),
    "PER_DEPARTMENTS": ("hcmRestApi", "departments"),
    "PER_JOBS": ("hcmRestApi", "jobs"),
    "PER_POSITIONS": ("hcmRestApi", "positions"),
    "PER_GRADES": ("hcmRestApi", "grades"),
    "PER_LOCATIONS": ("hcmRestApi", "locations"),

    # ── Payroll ──
    "PAY_ELEMENT_TYPES_F": ("hcmRestApi", "elementTypes"),

    # ── Setup / Reference ──
    "FND_LOOKUP_VALUES": ("fscmRestApi", "lookups"),
    "HR_ORGANIZATION_UNITS": ("hcmRestApi", "organizations"),
    "FND_CURRENCIES": ("fscmRestApi", "currencies"),
    "HR_ALL_ORGANIZATION_UNITS": ("hcmRestApi", "organizations"),
    "FND_TERRITORIES_TL": ("fscmRestApi", "territories"),
}

# Also create a reverse lookup for user convenience
REST_TO_TABLE: dict[str, str] = {}
for _tbl, (_fam, _res) in TABLE_TO_REST.items():
    REST_TO_TABLE.setdefault(_res.lower(), _tbl)


def parse_simple_sql(sql: str) -> ParsedSQL:
    """
    Parse a simple SELECT statement into components.

    Handles:
      SELECT * FROM table
      SELECT col1, col2 FROM table WHERE x = 1
      SELECT col1 FROM table WHERE x = 1 ORDER BY col1 FETCH FIRST 100 ROWS ONLY
      SELECT col1 FROM table WHERE x = 1 ORDER BY col1 LIMIT 100

    Does NOT handle: JOINs, subqueries, UNION, GROUP BY, HAVING, CTEs.
    Returns parse_error if the SQL is too complex for REST translation.
    """
    result = ParsedSQL(original_sql=sql)

    # Normalize whitespace
    cleaned = " ".join(sql.strip().split())

    # Must start with SELECT
    if not re.match(r"(?i)^SELECT\b", cleaned):
        result.parse_error = "Only SELECT statements can be translated to REST API"
        return result

    # Check for unsupported SQL features
    unsupported = re.search(
        r"\b(JOIN|UNION|INTERSECT|MINUS|GROUP\s+BY|HAVING|CONNECT\s+BY|START\s+WITH|PIVOT)\b",
        cleaned, re.IGNORECASE,
    )
    if unsupported:
        result.parse_error = (
            f"SQL contains '{unsupported.group()}' which cannot be translated to REST API. "
            "Deploy the DFMiner_SQL BIP report for complex queries."
        )
        return result

    # Check for subqueries
    if cleaned.count("(") > cleaned.count("||"):  # Rough check, ignore concat
        inner = cleaned[cleaned.index("("):] if "(" in cleaned else ""
        if re.search(r"(?i)\bSELECT\b", inner):
            result.parse_error = (
                "SQL contains subqueries which cannot be translated to REST API. "
                "Deploy the DFMiner_SQL BIP report for complex queries."
            )
            return result

    # Extract FETCH FIRST N ROWS / ROWNUM / LIMIT
    limit_match = re.search(
        r"(?i)\bFETCH\s+FIRST\s+(\d+)\s+ROWS?\b", cleaned
    )
    if limit_match:
        result.limit = int(limit_match.group(1))
        cleaned = cleaned[: limit_match.start()].strip()

    limit_match = re.search(r"(?i)\bLIMIT\s+(\d+)", cleaned)
    if limit_match:
        result.limit = int(limit_match.group(1))
        cleaned = cleaned[: limit_match.start()].strip()

    rownum_match = re.search(
        r"(?i)\bROWNUM\s*<=?\s*(\d+)", cleaned
    )
    if rownum_match:
        result.limit = int(rownum_match.group(1))

    # Extract ORDER BY
    order_match = re.search(r"(?i)\bORDER\s+BY\s+(.+?)$", cleaned)
    if order_match:
        result.order_by = order_match.group(1).strip().rstrip(";")
        cleaned = cleaned[: order_match.start()].strip()

    # Extract WHERE
    where_match = re.search(r"(?i)\bWHERE\s+(.+?)$", cleaned)
    if where_match:
        raw_where = where_match.group(1).strip().rstrip(";")
        # Remove ROWNUM conditions from WHERE
        raw_where = re.sub(r"(?i)\bAND\s+ROWNUM\s*<=?\s*\d+", "", raw_where).strip()
        raw_where = re.sub(r"(?i)\bROWNUM\s*<=?\s*\d+\s*AND\b", "", raw_where).strip()
        raw_where = re.sub(r"(?i)\bROWNUM\s*<=?\s*\d+", "", raw_where).strip()
        if raw_where:
            result.where = raw_where
        cleaned = cleaned[: where_match.start()].strip()

    # Extract FROM table
    from_match = re.search(r"(?i)\bFROM\s+(\S+)", cleaned)
    if not from_match:
        result.parse_error = "Could not find FROM clause"
        return result
    result.table = from_match.group(1).strip().rstrip(";").strip('"').strip("'")

    # Extract columns (between SELECT and FROM)
    select_part = cleaned[: from_match.start()].strip()
    select_part = re.sub(r"(?i)^SELECT\s+(DISTINCT\s+)?", "", select_part).strip()

    if select_part == "*":
        result.is_star = True
        result.columns = ["*"]
    else:
        # Split by comma, handle aliases (col AS alias)
        cols = []
        for col_expr in select_part.split(","):
            col_expr = col_expr.strip()
            if not col_expr:
                continue
            # Take just the column name (strip alias)
            alias_match = re.match(r"(.+?)\s+(?:AS\s+)?\w+$", col_expr, re.IGNORECASE)
            if alias_match:
                cols.append(alias_match.group(1).strip())
            else:
                cols.append(col_expr)
        result.columns = cols
        result.is_star = False

    return result


def convert_where_to_q(where_clause: str) -> str:
    """
    Convert a SQL WHERE clause to Oracle REST API ?q= filter syntax.

    Oracle REST supports most SQL-like filter syntax:
      - Comparison: =, !=, <, >, <=, >=
      - LIKE with wildcards: LIKE 'A%'
      - IN: IN ('a','b')
      - BETWEEN: BETWEEN x AND y
      - IS NULL, IS NOT NULL
      - AND, OR (with parentheses)

    The ?q= param accepts WHERE-like syntax directly.
    """
    if not where_clause:
        return ""

    # Oracle REST ?q= accepts SQL WHERE syntax almost verbatim
    # Just clean up any Oracle-specific functions that REST doesn't support
    q = where_clause.strip()

    # Replace Oracle-specific syntax with REST-compatible equivalents
    # NVL, DECODE, etc. won't work in REST filters — leave as-is and let
    # Oracle return an error if unsupported
    return q


def build_rest_url(
    pod_url: str,
    api_base_path: str | None,
    rest_api_version: str | None,
    parsed: ParsedSQL,
) -> tuple[str, dict[str, str]]:
    """
    Build a Fusion REST API URL from parsed SQL.

    Args:
        pod_url:          Base pod URL
        api_base_path:    e.g. "/fscmRestApi/resources"
        rest_api_version: e.g. "11.13.18.05" or "latest"
        parsed:           ParsedSQL result

    Returns:
        (url, params) tuple for requests.get()
    """
    table_upper = parsed.table.upper()
    base = pod_url.rstrip("/")
    version = rest_api_version or "latest"

    # Check if the table is an explicit REST path (starts with /)
    if parsed.table.startswith("/"):
        url = f"{base}{parsed.table}"
    # Check our mapping table
    elif table_upper in TABLE_TO_REST:
        family, resource = TABLE_TO_REST[table_upper]
        url = f"{base}/{family}/resources/{version}/{resource}"
    else:
        # Try using the table name as-is as a REST resource name (camelCase)
        family = "fscmRestApi"
        if api_base_path:
            family_match = re.search(r"(fscmRestApi|hcmRestApi|crmRestApi)", api_base_path)
            if family_match:
                family = family_match.group(1)
        url = f"{base}/{family}/resources/{version}/{parsed.table}"

    # Build query parameters
    params: dict[str, str] = {"onlyData": "true"}

    if not parsed.is_star and parsed.columns:
        params["fields"] = ",".join(parsed.columns)

    if parsed.where:
        params["q"] = convert_where_to_q(parsed.where)

    if parsed.order_by:
        params["orderBy"] = parsed.order_by

    if parsed.limit and parsed.limit <= 500:
        params["limit"] = str(parsed.limit)
    else:
        params["limit"] = "500"  # Max per page for Oracle REST

    return url, params


def get_table_mapping_hint(table_name: str) -> str | None:
    """Return a hint message if we know about similar tables."""
    upper = table_name.upper()

    # Exact match
    if upper in TABLE_TO_REST:
        family, resource = TABLE_TO_REST[upper]
        return f"Mapped to REST: /{family}/resources/latest/{resource}"

    # Fuzzy match - find tables with similar prefix
    prefix = upper.split("_")[0] + "_" if "_" in upper else upper[:3]
    similar = [t for t in TABLE_TO_REST if t.startswith(prefix)]
    if similar:
        examples = ", ".join(similar[:5])
        return f"Table '{table_name}' not found in REST mapping. Similar tables: {examples}"

    return None
