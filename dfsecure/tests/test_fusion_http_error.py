"""
DFSecure — FusionHTTPError & Oracle Error Mapping Tests (7.14)
"""
from src.services.fusion_http_client import FusionHTTPError, ORACLE_ERROR_MAP


class TestFusionHTTPError:
    def test_basic_error(self):
        err = FusionHTTPError(400, "Bad Request", url="/test")
        assert err.status_code == 400
        assert err.detail == "Bad Request"
        assert err.url == "/test"
        assert "HTTP 400" in str(err)

    def test_user_message_from_map(self):
        err = FusionHTTPError(401, "Unauthorized")
        assert "Authentication failed" in err.user_message

    def test_user_message_override(self):
        err = FusionHTTPError(500, "crash", user_message="Custom message")
        assert err.user_message == "Custom message"

    def test_unknown_status_code(self):
        err = FusionHTTPError(418, "I'm a teapot")
        assert "418" in err.user_message


class TestOracleErrorMap:
    def test_all_codes_have_messages(self):
        expected_codes = [400, 401, 403, 404, 405, 409, 413, 429, 500, 502, 503, 504]
        for code in expected_codes:
            assert code in ORACLE_ERROR_MAP
            assert len(ORACLE_ERROR_MAP[code]) > 10

    def test_429_mentions_rate(self):
        assert "rate" in ORACLE_ERROR_MAP[429].lower() or "Rate" in ORACLE_ERROR_MAP[429]

    def test_503_mentions_unavailable(self):
        assert "unavailable" in ORACLE_ERROR_MAP[503].lower()
