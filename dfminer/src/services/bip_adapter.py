"""
DFMiner — Oracle Fusion Adapter
Handles authentication and SQL execution against Oracle Fusion Cloud.

Supports two execution modes (automatic fallback):
1. BIP SOAP mode  — Uses BI Publisher SOAP service for SQL passthrough
                     (requires DFMiner_SQL report deployed on the pod)
2. REST API mode  — Parses SQL and converts to Fusion REST API calls
                     (automatic fallback when BIP report not deployed)

The adapter auto-detects connectivity via a Basic Auth test request
against the Fusion REST API.
"""
import base64
import logging
import re
import threading
import time
from typing import Any
from xml.etree import ElementTree

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.services.bip_parser import (
    parse_bip_report_response,
    parse_csv_response,
    parse_xml_data_response,
    BIPParseError,
    _sanitize_xml,
)
from src.services.bip_session import session_manager
from src.services.proxy_handler import ProxyConfig, apply_proxy_to_session
from src.services.rest_query_builder import (
    parse_simple_sql,
    build_rest_url,
    get_table_mapping_hint,
    TABLE_TO_REST,
)
from src.core.config import settings

logger = logging.getLogger(__name__)

# Oracle Fusion API paths
REST_API_BASE = "/fscmRestApi/resources"
BIP_SOAP_URL = "/xmlpserver/services/ExternalReportWSSService"

DEFAULT_TIMEOUT = 300  # seconds


class BIPAdapterError(Exception):
    """Base error for adapter failures."""

    def __init__(self, message: str, status_code: int | None = None):
        self.status_code = status_code
        super().__init__(message)


class BIPAuthError(BIPAdapterError):
    """Authentication failed."""
    pass


class BIPQueryError(BIPAdapterError):
    """Query execution failed."""
    pass


# ─── HTTP Session Pool ──────────────────────────────────────────────────────
# Reuses TCP connections across requests to the same Oracle pod, avoiding
# repeated TLS handshakes and connection setup overhead.

_session_pool: dict[str, requests.Session] = {}  # key → session
_session_lock = threading.Lock()


def _get_pooled_session(proxy: ProxyConfig | None = None) -> requests.Session:
    """Get or create a pooled HTTP session. Sessions are keyed by proxy config."""
    pool_key = str(proxy) if proxy else "__default__"

    with _session_lock:
        session = _session_pool.get(pool_key)
        if session is not None:
            return session

    # Create outside lock (no contention on slow Session() init)
    session = _create_session(proxy=proxy)

    with _session_lock:
        # Double-check: another thread may have created it
        existing = _session_pool.get(pool_key)
        if existing is not None:
            session.close()
            return existing
        _session_pool[pool_key] = session
        return session


def _create_session(proxy: ProxyConfig | None = None) -> requests.Session:
    """Create an HTTP session with retry logic, connection pooling, and optional proxy."""
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[429, 502, 503, 504],
        allowed_methods=["GET", "POST"],
    )
    adapter = HTTPAdapter(
        max_retries=retry,
        pool_connections=settings.HTTP_POOL_CONNECTIONS,
        pool_maxsize=settings.HTTP_POOL_MAXSIZE,
    )
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": f"DFMiner/{settings.APP_VERSION}"})
    if proxy:
        apply_proxy_to_session(session, proxy)
    return session


def _basic_auth_header(username: str, password: str) -> str:
    """Build a Basic auth header value."""
    creds = base64.b64encode(f"{username}:{password}".encode()).decode()
    return f"Basic {creds}"


# ─── Authentication ──────────────────────────────────────────────────────────


def authenticate(
    pod_url: str,
    username: str,
    password: str,
    proxy: ProxyConfig | None = None,
) -> str:
    """
    Verify credentials by hitting the Fusion REST API.

    Returns a Basic-auth token string on success (base64-encoded credentials).

    Raises:
        BIPAuthError on failure
    """
    base = pod_url.rstrip("/")
    session = _get_pooled_session(proxy=proxy)
    auth_token = _basic_auth_header(username, password)

    # Verify connectivity via fscmRestApi root
    test_url = f"{base}{REST_API_BASE}/latest"
    try:
        resp = session.get(
            test_url,
            headers={
                "Authorization": auth_token,
                "Accept": "application/json",
            },
            timeout=30,
        )
    except requests.RequestException as e:
        raise BIPAuthError(f"Connection to BIP failed: {e}")

    if resp.status_code == 401:
        raise BIPAuthError("Invalid credentials", status_code=401)

    if resp.status_code not in (200, 301, 302):
        raise BIPAuthError(
            f"Fusion auth test returned HTTP {resp.status_code}: {resp.text[:500]}",
            status_code=resp.status_code,
        )

    logger.info("Fusion auth success for %s@%s", username, base)
    return auth_token


# ─── REST API Query Execution ────────────────────────────────────────────────


def execute_rest_query(
    pod_url: str,
    auth_token: str,
    rest_url: str,
    params: dict[str, str] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
    proxy: ProxyConfig | None = None,
) -> tuple[list[str], list[list[Any]], int]:
    """
    Execute a query against the Oracle Fusion REST API.

    Args:
        pod_url:     Base pod URL
        auth_token:  Basic auth token
        rest_url:    Full or relative REST endpoint URL
        params:      Query parameters (limit, offset, q, etc.)
        timeout:     Request timeout in seconds

    Returns:
        (column_names, rows, duration_ms)
    """
    session = _get_pooled_session(proxy=proxy)
    # Make relative URLs absolute
    if rest_url.startswith("/"):
        url = f"{pod_url.rstrip('/')}{rest_url}"
    else:
        url = rest_url

    start = time.time()
    try:
        resp = session.get(
            url,
            headers={
                "Authorization": auth_token,
                "Accept": "application/json",
            },
            params=params,
            timeout=timeout,
        )
    except requests.Timeout:
        raise BIPQueryError(f"Query timed out after {timeout}s")
    except requests.RequestException as e:
        raise BIPQueryError(f"REST API request failed: {e}")

    duration_ms = int((time.time() - start) * 1000)

    if resp.status_code == 401:
        raise BIPAuthError("Session expired — re-authenticate", status_code=401)

    if resp.status_code != 200:
        raise BIPQueryError(
            f"REST API returned HTTP {resp.status_code}: {resp.text[:500]}",
            status_code=resp.status_code,
        )

    try:
        data = resp.json()
    except ValueError:
        raise BIPQueryError("REST API returned non-JSON response")

    # Parse Fusion REST response → flat columns + rows
    columns, rows = _parse_rest_response(data)

    logger.info(
        "REST query success: %d columns, %d rows in %dms",
        len(columns), len(rows), duration_ms,
    )
    return columns, rows, duration_ms


def _parse_rest_response(data: dict) -> tuple[list[str], list[list[Any]]]:
    """Convert Fusion REST API JSON response to (columns, rows)."""
    items = data.get("items", [])
    if not items:
        return [], []

    columns = list(items[0].keys())
    # Remove nested link objects from columns
    columns = [c for c in columns if c != "links"]
    rows = [[item.get(col) for col in columns] for item in items]
    return columns, rows


# ─── BIP SOAP SQL Passthrough ────────────────────────────────────────────────

_SOAP_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"
               xmlns:pub="http://xmlns.oracle.com/oxp/service/PublicReportService">
  <soap:Body>
    <pub:runReport>
      <pub:reportRequest>
        <pub:reportAbsolutePath>{report_path}</pub:reportAbsolutePath>
        <pub:flattenXML>true</pub:flattenXML>
        <pub:attributeFormat>xml</pub:attributeFormat>
        <pub:byPassCache>true</pub:byPassCache>
        <pub:parameterNameValues>
          <pub:item>
            <pub:name>p_sql</pub:name>
            <pub:values>
              <pub:item>{sql}</pub:item>
            </pub:values>
          </pub:item>
        </pub:parameterNameValues>
      </pub:reportRequest>
    </pub:runReport>
  </soap:Body>
</soap:Envelope>"""


def _clean_sql(sql: str) -> str:
    """Clean user SQL: strip whitespace and trailing semicolons."""
    cleaned = sql.strip()
    while cleaned.endswith(";"):
        cleaned = cleaned[:-1].rstrip()
    return cleaned


def _wrap_sql_with_limit(sql: str, max_rows: int) -> str:
    """Wrap SQL with ROWNUM limit for Oracle (unless already limited)."""
    sql = _clean_sql(sql)
    sql_upper = sql.upper().strip()
    # Skip wrapping for WITH FUNCTION (complex CTE syntax — outer SELECT
    # may not be wrappable in a subquery)
    if re.match(r"\s*WITH\s+FUNCTION\b", sql_upper, re.IGNORECASE):
        return sql
    if "ROWNUM" in sql_upper or "FETCH FIRST" in sql_upper or "FETCH NEXT" in sql_upper:
        return sql
    return f"SELECT * FROM ({sql}) WHERE ROWNUM <= {max_rows}"


def execute_bip_sql(
    pod_url: str,
    auth_token: str,
    sql: str,
    report_path: str = "/Custom/DFMiner/DFMiner_SQL.xdo",
    max_rows: int = 100000,
    timeout: int = DEFAULT_TIMEOUT,
    proxy: ProxyConfig | None = None,
) -> tuple[list[str], list[list[Any]], int]:
    """
    Execute SQL via BIP SOAP using DBMS_XMLGEN passthrough.

    The BIP data model uses: SELECT DBMS_XMLGEN.GETXML(:p_sql) AS XML_DATA FROM DUAL
    This avoids lexical parameter issues — uses standard bind parameters.
    The user's SQL is wrapped with ROWNUM limit and sent as the :p_sql value.
    The DBMS_XMLGEN XML output is parsed transparently by bip_parser.

    Args:
        pod_url:      Oracle Fusion pod URL
        auth_token:   Basic auth token
        sql:          SQL query (SELECT only)
        report_path:  BIP report absolute path
        max_rows:     Maximum rows to return
        timeout:      Request timeout in seconds

    Returns:
        (column_names, rows, duration_ms)
    """
    url = f"{pod_url.rstrip('/')}{BIP_SOAP_URL}"
    session = _get_pooled_session(proxy=proxy)

    # Wrap with ROWNUM limit to prevent DBMS_XMLGEN from generating
    # unbounded XML output, then escape XML special chars for SOAP body.
    # Only escape &, <, > — single/double quotes are valid in XML text content
    # and escaping them to &apos;/&quot; can break BIP parameter handling.
    wrapped_sql = _wrap_sql_with_limit(sql, max_rows)
    logger.info("SQL to BIP: %s", wrapped_sql[:500])
    safe_sql = (
        wrapped_sql.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )

    body = _SOAP_TEMPLATE.format(
        report_path=report_path,
        sql=safe_sql,
    )

    start = time.time()
    try:
        resp = session.post(
            url,
            data=body.encode("utf-8"),
            headers={
                "Authorization": auth_token,
                "Content-Type": "application/soap+xml; charset=utf-8",
            },
            timeout=timeout,
        )
    except requests.Timeout:
        raise BIPQueryError(f"Query timed out after {timeout}s")
    except requests.RequestException as e:
        raise BIPQueryError(f"BIP SOAP request failed: {e}")

    duration_ms = int((time.time() - start) * 1000)

    logger.info(
        "BIP SOAP HTTP %d (%d bytes, %.1fs)",
        resp.status_code, len(resp.text), (time.time() - start),
    )

    if resp.status_code == 401:
        raise BIPAuthError("Session expired — re-authenticate", status_code=401)

    if resp.status_code >= 500:
        logger.error("BIP SOAP server error: %s", resp.text[:1000])

    # Parse SOAP response
    try:
        columns, rows = _parse_soap_response(resp.text)
    except BIPParseError as e:
        raise BIPQueryError(str(e))

    logger.info(
        "BIP SOAP query success: %d columns, %d rows in %dms",
        len(columns), len(rows), duration_ms,
    )
    return columns, rows, duration_ms


def _parse_soap_response(xml_text: str) -> tuple[list[str], list[list[Any]]]:
    """Parse BIP SOAP runReport response, extract reportBytes, decode CSV."""
    logger.debug(
        "SOAP response (first 1000 chars): %s", xml_text[:1000]
    )

    # Oracle BIP can return HTML error pages instead of SOAP XML
    stripped = xml_text.strip()
    if stripped.startswith("<!DOCTYPE") or stripped.startswith("<html"):
        raise BIPParseError(
            f"BIP returned HTML instead of SOAP: {stripped[:300]}"
        )

    # Sanitize — Oracle BIP SOAP responses can contain invalid chars
    sanitized = _sanitize_xml(stripped)

    try:
        root = ElementTree.fromstring(sanitized)
    except ElementTree.ParseError as e:
        # Log the area around the error for debugging
        logger.error(
            "SOAP XML parse error at %s. Response snippet: %s",
            e, sanitized[:2000],
        )
        raise BIPParseError(f"Invalid SOAP XML: {e}")

    # Check for SOAP Fault
    for fault in root.iter():
        if fault.tag.endswith("Fault") or fault.tag.endswith("Text"):
            fault_text = fault.text or ""
            if fault_text:
                # Detect BIP data size limit exceeded — provide actionable message
                if "XDODataSizeLimitException" in fault_text or "DataSizeLimit" in fault_text:
                    raise BIPParseError(
                        "Query result exceeds Oracle BIP's 500 MB online report limit. "
                        "Reduce the row count using the Max Rows selector "
                        "or add a WHERE clause to narrow the result set."
                    )
                raise BIPParseError(f"BIP SOAP fault: {fault_text}")

    # Find reportBytes element
    report_bytes = None
    for elem in root.iter():
        if elem.tag.endswith("reportBytes") and elem.text:
            report_bytes = elem.text.strip()
            break

    if not report_bytes:
        return [], []

    # Decode base64 → text → parse as XML (primary) or CSV (fallback)
    try:
        decoded_text = base64.b64decode(report_bytes).decode("utf-8")
    except Exception as e:
        raise BIPParseError(f"Failed to decode reportBytes: {e}")

    # Try XML first (our default format), then CSV fallback
    stripped = decoded_text.strip()
    if stripped.startswith("<?xml") or stripped.startswith("<"):
        return parse_xml_data_response(stripped)
    else:
        return parse_csv_response(stripped)


# ─── REST API SQL Execution (Fallback) ───────────────────────────────────────


def execute_rest_sql(
    pod_url: str,
    auth_token: str,
    sql: str,
    api_base_path: str | None = None,
    rest_api_version: str | None = None,
    max_rows: int = 100000,
    timeout: int = DEFAULT_TIMEOUT,
    proxy: ProxyConfig | None = None,
) -> tuple[list[str], list[list[Any]], int]:
    """
    Execute a SQL query by converting it to Oracle Fusion REST API calls.

    Parses the SQL, maps table names to REST resources, fetches all pages.
    Only supports simple SELECT queries (no JOINs, subqueries, etc.).

    Args:
        pod_url:          Oracle Fusion pod URL
        auth_token:       Basic auth token
        sql:              SQL query
        api_base_path:    API base path from connection config
        rest_api_version: API version from connection config
        max_rows:         Maximum rows to fetch
        timeout:          Request timeout in seconds

    Returns:
        (column_names, rows, duration_ms)
    """
    # Parse SQL into components
    parsed = parse_simple_sql(sql)
    if parsed.parse_error:
        raise BIPQueryError(
            f"Cannot execute via REST API: {parsed.parse_error}"
        )

    # Build REST URL
    url, params = build_rest_url(pod_url, api_base_path, rest_api_version, parsed)

    session = _get_pooled_session(proxy=proxy)
    all_rows: list[list[Any]] = []
    columns: list[str] = []
    offset = 0
    page_limit = int(params.get("limit", "500"))
    start = time.time()

    logger.info("REST fallback: %s → %s", parsed.table, url)

    while True:
        params["offset"] = str(offset)

        try:
            resp = session.get(
                url,
                headers={
                    "Authorization": auth_token,
                    "Accept": "application/json",
                },
                params=params,
                timeout=timeout,
            )
        except requests.Timeout:
            raise BIPQueryError(f"REST query timed out after {timeout}s")
        except requests.RequestException as e:
            raise BIPQueryError(f"REST API request failed: {e}")

        if resp.status_code == 401:
            raise BIPAuthError("Session expired — re-authenticate", status_code=401)

        if resp.status_code == 404:
            hint = get_table_mapping_hint(parsed.table)
            msg = f"REST resource not found for '{parsed.table}'."
            if hint:
                msg += f" {hint}"
            msg += (
                " Use a known Fusion table name (e.g. AP_SUPPLIERS, HZ_PARTIES, PO_HEADERS_ALL)"
                " or deploy the DFMiner_SQL BIP report for arbitrary SQL."
            )
            raise BIPQueryError(msg)

        if resp.status_code != 200:
            raise BIPQueryError(
                f"REST API returned HTTP {resp.status_code}: {resp.text[:500]}",
                status_code=resp.status_code,
            )

        try:
            data = resp.json()
        except ValueError:
            raise BIPQueryError("REST API returned non-JSON response")

        # Parse items
        items = data.get("items", [])
        if not items:
            if not all_rows:
                # First page empty — no data
                break
            else:
                # Subsequent page empty — done
                break

        # Extract columns from first page
        if not columns:
            columns = [k for k in items[0].keys() if k != "links"]

        # Extract rows
        for item in items:
            row = [item.get(col) for col in columns]
            all_rows.append(row)

        # Check if we've hit the limit
        if len(all_rows) >= max_rows:
            all_rows = all_rows[:max_rows]
            break

        # Check hasMore for pagination
        has_more = data.get("hasMore", False)
        if not has_more:
            break

        offset += page_limit

    duration_ms = int((time.time() - start) * 1000)

    logger.info(
        "REST query success: %d columns, %d rows in %dms (table=%s)",
        len(columns), len(all_rows), duration_ms, parsed.table,
    )
    return columns, all_rows, duration_ms


# ─── Unified execute_sql (used by query_service) ─────────────────────────────

# Track whether BIP is available per pod (avoid repeated failures)
_bip_unavailable_pods: set[str] = set()


def execute_sql(
    pod_url: str,
    session_token: str,
    sql: str,
    max_rows: int = 100000,
    timeout: int = DEFAULT_TIMEOUT,
    api_base_path: str | None = None,
    rest_api_version: str | None = None,
    report_path: str = "/Custom/DFMiner/DFMiner_SQL.xdo",
    proxy: ProxyConfig | None = None,
) -> tuple[list[str], list[list[Any]], int]:
    """
    Execute SQL via the best available method with automatic fallback.

    Strategy:
    1. If BIP was previously unavailable on this pod, skip straight to REST
    2. Try BIP SOAP first (supports arbitrary SQL)
    3. If BIP report not found, fallback to REST API translation
    4. Remember BIP status to avoid repeated failures

    This is the main entry point called by QueryService.
    """
    pod_key = pod_url.rstrip("/").lower()

    # If we already know BIP is unavailable, go directly to REST
    if pod_key in _bip_unavailable_pods:
        logger.debug("BIP known unavailable for %s, using REST fallback", pod_key)
        return execute_rest_sql(
            pod_url=pod_url,
            auth_token=session_token,
            sql=sql,
            api_base_path=api_base_path,
            rest_api_version=rest_api_version,
            max_rows=max_rows,
            timeout=timeout,
            proxy=proxy,
        )

    # Try BIP SOAP first
    try:
        return execute_bip_sql(
            pod_url=pod_url,
            auth_token=session_token,
            sql=sql,
            report_path=report_path,
            max_rows=max_rows,
            timeout=timeout,
            proxy=proxy,
        )
    except BIPQueryError as e:
        error_msg = str(e).lower()
        bip_not_found = (
            "not found" in error_msg
            or "no report" in error_msg
            or "404" in error_msg
        )

        if not bip_not_found:
            # BIP exists but query itself failed — don't fallback
            raise

        # BIP report not deployed — remember and fallback to REST
        logger.info(
            "BIP report not found on %s — switching to REST API fallback", pod_key
        )
        _bip_unavailable_pods.add(pod_key)

        try:
            return execute_rest_sql(
                pod_url=pod_url,
                auth_token=session_token,
                sql=sql,
                api_base_path=api_base_path,
                rest_api_version=rest_api_version,
                max_rows=max_rows,
                timeout=timeout,
                proxy=proxy,
            )
        except BIPQueryError:
            raise
        except Exception as e:
            raise BIPQueryError(f"REST API fallback failed: {e}")


def get_session_or_authenticate(
    connection_id: str,
    pod_url: str,
    username: str,
    password: str,
    proxy: ProxyConfig | None = None,
) -> str:
    """
    Get a cached auth token or authenticate and cache a new one.
    Returns a Basic auth header string (or Bearer token for OAuth).
    """
    token = session_manager.get(connection_id)
    if token:
        return token

    token = authenticate(pod_url, username, password, proxy=proxy)
    session_manager.put(connection_id, token, pod_url, username)
    return token
