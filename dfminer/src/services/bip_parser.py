"""
DFMiner — BIP Response Parser
Parses BI Publisher CSV/XML responses into structured data.
"""
import csv
import io
import logging
import base64
import re
from typing import Any
from xml.etree import ElementTree

logger = logging.getLogger(__name__)

# ─── XML Sanitization ───────────────────────────────────────────────────────
# DBMS_XMLGEN can produce XML with unescaped special characters from real data
# (e.g. "AT&T", "Johnson & Johnson", addresses with &, control characters).

# Characters invalid in XML 1.0 (everything except \x09, \x0A, \x0D)
_INVALID_XML_CHARS = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")

# Unescaped & not part of a valid XML entity reference
_UNESCAPED_AMP = re.compile(r"&(?!amp;|lt;|gt;|apos;|quot;|#\d+;|#x[0-9a-fA-F]+;)")


def _sanitize_xml(text: str) -> str:
    """Sanitize XML text that may contain invalid characters from Oracle data.

    Fixes:
    1. Removes control characters invalid in XML 1.0
    2. Escapes bare & characters not part of entity references
    """
    text = _INVALID_XML_CHARS.sub("", text)
    text = _UNESCAPED_AMP.sub("&amp;", text)
    return text


class BIPParseError(Exception):
    """Raised when BIP response cannot be parsed."""
    pass


def parse_csv_response(csv_text: str) -> tuple[list[str], list[list[Any]]]:
    """
    Parse CSV text from BIP report output.

    Returns:
        (column_names, rows) tuple
    """
    if not csv_text or not csv_text.strip():
        return [], []

    reader = csv.reader(io.StringIO(csv_text))
    rows_raw = list(reader)

    if not rows_raw:
        return [], []

    column_names = rows_raw[0]
    data_rows = rows_raw[1:]

    return column_names, data_rows


def parse_xml_data_response(xml_text: str) -> tuple[list[str], list[list[Any]]]:
    """
    Parse BIP XML data model output into (columns, rows).

    BIP XML output looks like:
    <DATA_DS>
      <G_1>
        <COL1>value1</COL1>
        <COL2>value2</COL2>
      </G_1>
      ...
    </DATA_DS>

    Each repeating child element is a row; its children are columns.

    Special case: DBMS_XMLGEN wrapper — if the result is a single column
    named XML_DATA, the value contains DBMS_XMLGEN XML output
    (<ROWSET><ROW>...</ROW></ROWSET>) which is parsed transparently.
    """
    if not xml_text or not xml_text.strip():
        return [], []

    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as e:
        raise BIPParseError(f"Failed to parse BIP XML data: {e}")

    # ── DBMS_XMLGEN wrapper detection (check FIRST) ──────────────────────
    # Data model uses: SELECT DBMS_XMLGEN.GETXML(:p_sql) AS XML_DATA FROM DUAL
    # BIP nests XML_DATA inside a G_1 group element at varying depths:
    #   <DATA_DS><G_1><XML_DATA>...</XML_DATA></G_1></DATA_DS>
    # Search the entire tree for the XML_DATA element regardless of nesting.
    for elem in root.iter():
        tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
        if tag == "XML_DATA":
            inner_xml = elem.text
            if inner_xml and inner_xml.strip():
                return parse_dbms_xmlgen_xml(inner_xml.strip())
            # NULL = query returned 0 rows
            return [], []

    # ── Standard BIP XML parsing ─────────────────────────────────────────
    # Find repeating row elements — they are the first level of repeated children
    # under the root (DATA_DS). The group element name varies (G_1, ROW, etc.)
    row_elements: list[ElementTree.Element] = []
    group_tag: str | None = None

    for child in root:
        local_tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if group_tag is None:
            group_tag = local_tag
        if local_tag == group_tag:
            row_elements.append(child)

    if not row_elements:
        return [], []

    # Extract column names from the first row element
    columns: list[str] = []
    for field in row_elements[0]:
        col_name = field.tag.split("}")[-1] if "}" in field.tag else field.tag
        columns.append(col_name)

    if not columns:
        return [], []

    # Extract data rows
    rows: list[list[Any]] = []
    for row_elem in row_elements:
        row: list[Any] = []
        for col in columns:
            value = None
            for field in row_elem:
                field_tag = field.tag.split("}")[-1] if "}" in field.tag else field.tag
                if field_tag == col:
                    value = field.text
                    break
            row.append(value)
        rows.append(row)

    logger.info("Parsed BIP XML: %d columns, %d rows", len(columns), len(rows))
    return columns, rows


def parse_dbms_xmlgen_xml(xmlgen_text: str) -> tuple[list[str], list[list[Any]]]:
    """
    Parse DBMS_XMLGEN.GETXML() output.

    Format:
        <?xml version="1.0"?>
        <ROWSET>
          <ROW><COL1>val</COL1><COL2>val</COL2></ROW>
          ...
        </ROWSET>

    NULL columns are omitted from the XML, so we scan all rows to collect
    the full set of column names.
    """
    if not xmlgen_text or not xmlgen_text.strip():
        return [], []

    # Strip XML declaration — DBMS_XMLGEN includes <?xml version="1.0"?>
    # which fails if preceded by whitespace/newlines from BIP extraction
    cleaned = xmlgen_text.strip()
    if cleaned.startswith("<?xml"):
        end = cleaned.find("?>")
        if end != -1:
            cleaned = cleaned[end + 2:].lstrip()

    # Sanitize — real data often contains bare & (AT&T, etc.) and control chars
    cleaned = _sanitize_xml(cleaned)

    try:
        root = ElementTree.fromstring(cleaned)
    except ElementTree.ParseError as e:
        raise BIPParseError(f"Failed to parse DBMS_XMLGEN XML: {e}")

    row_elements = list(root)
    if not row_elements:
        return [], []

    # Collect ALL column names across ALL rows (NULL columns are omitted per-row)
    col_order: dict[str, int] = {}
    for row_elem in row_elements:
        for field in row_elem:
            tag = field.tag.split("}")[-1] if "}" in field.tag else field.tag
            if tag not in col_order:
                col_order[tag] = len(col_order)

    columns = sorted(col_order.keys(), key=lambda c: col_order[c])
    if not columns:
        return [], []

    # Extract data rows
    rows: list[list[Any]] = []
    for row_elem in row_elements:
        elem_map: dict[str, str | None] = {}
        for field in row_elem:
            tag = field.tag.split("}")[-1] if "}" in field.tag else field.tag
            elem_map[tag] = field.text
        rows.append([elem_map.get(col) for col in columns])

    logger.info("Parsed DBMS_XMLGEN: %d columns, %d rows", len(columns), len(rows))
    return columns, rows


def decode_base64_report(encoded_data: str) -> str:
    """Decode base64-encoded BIP report data."""
    try:
        decoded = base64.b64decode(encoded_data)
        return decoded.decode("utf-8")
    except Exception as e:
        raise BIPParseError(f"Failed to decode base64 report data: {e}")


def parse_bip_report_response(response_data: dict) -> tuple[list[str], list[list[Any]]]:
    """
    Parse the full BIP report execution response.

    BIP returns report data as base64-encoded CSV in the response body.
    The exact field depends on the API version:
    - REST v1: response_data["reportBytes"] (base64)
    - SOAP: <reportBytes> element

    Returns:
        (column_names, rows) tuple
    """
    report_bytes = response_data.get("reportBytes")
    if not report_bytes:
        # Check for error
        error = response_data.get("errorMessage") or response_data.get("error")
        if error:
            raise BIPParseError(f"BIP report error: {error}")
        return [], []

    csv_text = decode_base64_report(report_bytes)
    return parse_csv_response(csv_text)


def parse_bip_error(response_data: dict) -> str:
    """Extract error message from BIP error response."""
    if isinstance(response_data, dict):
        return (
            response_data.get("errorMessage")
            or response_data.get("error")
            or response_data.get("message")
            or str(response_data)
        )
    return str(response_data)
