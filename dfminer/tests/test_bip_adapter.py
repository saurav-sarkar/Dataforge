"""
Tests for DFMiner BIP Adapter — tests auth, query execution, and parsing.
Uses mocked HTTP responses (no real BIP connection needed).
"""
import base64
import pytest
from unittest.mock import patch, MagicMock

from src.services.bip_adapter import (
    authenticate,
    execute_bip_sql,
    execute_rest_query,
    get_session_or_authenticate,
    BIPAuthError,
    BIPQueryError,
)
from src.services.bip_parser import (
    parse_csv_response,
    decode_base64_report,
    parse_bip_report_response,
    BIPParseError,
)
from src.services.bip_session import BIPSessionManager


# ── Parser Tests ─────────────────────────────────────────────────────────────

class TestBIPParser:
    def test_parse_csv_simple(self):
        csv_text = "col1,col2\nval1,val2\nval3,val4"
        columns, rows = parse_csv_response(csv_text)
        assert columns == ["col1", "col2"]
        assert rows == [["val1", "val2"], ["val3", "val4"]]

    def test_parse_csv_empty(self):
        columns, rows = parse_csv_response("")
        assert columns == []
        assert rows == []

    def test_parse_csv_header_only(self):
        columns, rows = parse_csv_response("col1,col2")
        assert columns == ["col1", "col2"]
        assert rows == []

    def test_parse_csv_quoted_fields(self):
        csv_text = 'name,address\n"Smith, John","123 Main St"'
        columns, rows = parse_csv_response(csv_text)
        assert columns == ["name", "address"]
        assert rows == [["Smith, John", "123 Main St"]]

    def test_decode_base64(self):
        original = "col1,col2\nval1,val2"
        encoded = base64.b64encode(original.encode()).decode()
        result = decode_base64_report(encoded)
        assert result == original

    def test_decode_base64_invalid(self):
        with pytest.raises(BIPParseError):
            decode_base64_report("not-valid-base64!!!")

    def test_parse_report_response_success(self):
        csv_text = "id,name\n1,Alice\n2,Bob"
        encoded = base64.b64encode(csv_text.encode()).decode()
        columns, rows = parse_bip_report_response({"reportBytes": encoded})
        assert columns == ["id", "name"]
        assert len(rows) == 2

    def test_parse_report_response_empty(self):
        columns, rows = parse_bip_report_response({})
        assert columns == []
        assert rows == []

    def test_parse_report_response_error(self):
        with pytest.raises(BIPParseError, match="BIP report error"):
            parse_bip_report_response({"errorMessage": "Something failed"})


# ── Session Manager Tests ────────────────────────────────────────────────────

class TestBIPSessionManager:
    def test_put_and_get(self):
        mgr = BIPSessionManager()
        mgr.put("conn1", "token123", "https://pod.com", "user")
        assert mgr.get("conn1") == "token123"

    def test_get_missing(self):
        mgr = BIPSessionManager()
        assert mgr.get("nonexistent") is None

    def test_invalidate(self):
        mgr = BIPSessionManager()
        mgr.put("conn1", "token123", "https://pod.com", "user")
        mgr.invalidate("conn1")
        assert mgr.get("conn1") is None

    def test_clear(self):
        mgr = BIPSessionManager()
        mgr.put("conn1", "token1", "https://pod.com", "user")
        mgr.put("conn2", "token2", "https://pod.com", "user")
        mgr.clear()
        assert mgr.get("conn1") is None
        assert mgr.get("conn2") is None

    @patch("src.services.bip_session.time")
    def test_expired_session(self, mock_time):
        mgr = BIPSessionManager()
        mock_time.time.return_value = 1000.0
        mgr.put("conn1", "token123", "https://pod.com", "user")
        # Advance time beyond 25 minutes (1500s)
        mock_time.time.return_value = 2501.0
        assert mgr.get("conn1") is None


# ── Authenticate Tests (now uses GET + Basic Auth) ───────────────────────────

class TestAuthenticate:
    @patch("src.services.bip_adapter._get_pooled_session")
    def test_auth_success(self, mock_get_session):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_session.get.return_value = mock_resp
        mock_get_session.return_value = mock_session

        token = authenticate("https://pod.oraclecloud.com", "user", "pass")
        # Returns a Basic auth header string
        assert token.startswith("Basic ")
        mock_session.get.assert_called_once()

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_auth_401(self, mock_get_session):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_session.get.return_value = mock_resp
        mock_get_session.return_value = mock_session

        with pytest.raises(BIPAuthError, match="Invalid credentials"):
            authenticate("https://pod.oraclecloud.com", "user", "wrong")

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_auth_connection_error(self, mock_get_session):
        import requests as req_lib
        mock_session = MagicMock()
        mock_session.get.side_effect = req_lib.ConnectionError("Connection refused")
        mock_get_session.return_value = mock_session

        with pytest.raises(BIPAuthError, match="Connection to BIP failed"):
            authenticate("https://bad-host.com", "user", "pass")

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_auth_500(self, mock_get_session):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 500
        mock_resp.text = "Internal Server Error"
        mock_session.get.return_value = mock_resp
        mock_get_session.return_value = mock_session

        with pytest.raises(BIPAuthError, match="Fusion auth test returned HTTP 500"):
            authenticate("https://pod.oraclecloud.com", "user", "pass")


# ── Execute SQL via BIP SOAP Tests ──────────────────────────────────────────

class TestExecuteBipSQL:
    @patch("src.services.bip_adapter._get_pooled_session")
    def test_execute_soap_success(self, mock_get_session):
        csv_text = "EMPLOYEE_ID,NAME\n100,Alice\n101,Bob"
        encoded = base64.b64encode(csv_text.encode()).decode()

        # Build a valid SOAP response
        soap_response = f"""<?xml version="1.0" encoding="UTF-8"?>
        <soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope">
          <soap:Body>
            <runReportResponse xmlns="http://xmlns.oracle.com/oxp/service/PublicReportService">
              <runReportReturn>
                <reportBytes>{encoded}</reportBytes>
              </runReportReturn>
            </runReportResponse>
          </soap:Body>
        </soap:Envelope>"""

        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = soap_response
        mock_session.post.return_value = mock_resp
        mock_get_session.return_value = mock_session

        columns, rows, duration = execute_bip_sql(
            "https://pod.com", "Basic dXNlcjpwYXNz",
            "SELECT EMPLOYEE_ID, NAME FROM PER_ALL_PEOPLE_F"
        )
        assert columns == ["EMPLOYEE_ID", "NAME"]
        assert len(rows) == 2
        assert duration >= 0

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_execute_soap_timeout(self, mock_get_session):
        import requests as req_lib
        mock_session = MagicMock()
        mock_session.post.side_effect = req_lib.Timeout("timed out")
        mock_get_session.return_value = mock_session

        with pytest.raises(BIPQueryError, match="timed out"):
            execute_bip_sql("https://pod.com", "Basic x", "SELECT 1 FROM DUAL", timeout=1)

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_execute_soap_401(self, mock_get_session):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_resp.text = "Unauthorized"
        mock_session.post.return_value = mock_resp
        mock_get_session.return_value = mock_session

        with pytest.raises(BIPAuthError, match="Session expired"):
            execute_bip_sql("https://pod.com", "Basic x", "SELECT 1 FROM DUAL")

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_execute_soap_fault(self, mock_get_session):
        soap_fault = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope">'
            '<soap:Body><soap:Fault>'
            '<soap:Code><soap:Value>soap:Receiver</soap:Value></soap:Code>'
            '<soap:Reason><soap:Text>Report not found</soap:Text></soap:Reason>'
            '</soap:Fault></soap:Body></soap:Envelope>')

        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = soap_fault
        mock_session.post.return_value = mock_resp
        mock_get_session.return_value = mock_session

        with pytest.raises(BIPQueryError, match="not found"):
            execute_bip_sql("https://pod.com", "Basic x", "SELECT 1 FROM DUAL")


# ── Execute REST Query Tests ────────────────────────────────────────────────

class TestExecuteRestQuery:
    @patch("src.services.bip_adapter._get_pooled_session")
    def test_rest_query_success(self, mock_get_session):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "items": [
                {"SupplierId": 1, "Supplier": "Acme Corp", "links": []},
                {"SupplierId": 2, "Supplier": "Globex", "links": []},
            ]
        }
        mock_session.get.return_value = mock_resp
        mock_get_session.return_value = mock_session

        columns, rows, duration = execute_rest_query(
            "https://pod.com", "Basic x",
            "/fscmRestApi/resources/11.13.18.05/suppliers",
            params={"limit": "2"},
        )
        assert columns == ["SupplierId", "Supplier"]
        assert len(rows) == 2
        assert rows[0] == [1, "Acme Corp"]

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_rest_query_empty(self, mock_get_session):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"items": []}
        mock_session.get.return_value = mock_resp
        mock_get_session.return_value = mock_session

        columns, rows, duration = execute_rest_query(
            "https://pod.com", "Basic x", "/fscmRestApi/resources/latest/invoices"
        )
        assert columns == []
        assert rows == []

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_rest_query_timeout(self, mock_get_session):
        import requests as req_lib
        mock_session = MagicMock()
        mock_session.get.side_effect = req_lib.Timeout("timed out")
        mock_get_session.return_value = mock_session

        with pytest.raises(BIPQueryError, match="timed out"):
            execute_rest_query("https://pod.com", "Basic x", "/test", timeout=1)

    @patch("src.services.bip_adapter._get_pooled_session")
    def test_rest_query_401(self, mock_get_session):
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_session.get.return_value = mock_resp
        mock_get_session.return_value = mock_session

        with pytest.raises(BIPAuthError, match="Session expired"):
            execute_rest_query("https://pod.com", "Basic x", "/test")
