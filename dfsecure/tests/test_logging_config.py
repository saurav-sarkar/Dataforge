"""
DFSecure — Logging Config Tests (7.14)
"""
import json
import logging

from src.core.logging_config import JSONFormatter


class TestJSONFormatter:
    def test_basic_message(self):
        fmt = JSONFormatter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="hello world", args=(), exc_info=None,
        )
        output = fmt.format(record)
        parsed = json.loads(output)
        assert parsed["level"] == "INFO"
        assert parsed["message"] == "hello world"
        assert parsed["logger"] == "test"
        assert "timestamp" in parsed

    def test_structured_extras(self):
        fmt = JSONFormatter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="request", args=(), exc_info=None,
        )
        record.method = "GET"
        record.path = "/api/test"
        record.status = 200
        record.duration_ms = 42.5
        record.request_id = "abc-123"
        record.client_ip = "127.0.0.1"

        output = fmt.format(record)
        parsed = json.loads(output)
        assert parsed["method"] == "GET"
        assert parsed["path"] == "/api/test"
        assert parsed["status"] == 200
        assert parsed["duration_ms"] == 42.5
        assert parsed["request_id"] == "abc-123"

    def test_exception_included(self):
        fmt = JSONFormatter()
        try:
            raise ValueError("test error")
        except ValueError:
            import sys
            exc_info = sys.exc_info()

        record = logging.LogRecord(
            name="test", level=logging.ERROR, pathname="", lineno=0,
            msg="error occurred", args=(), exc_info=exc_info,
        )
        output = fmt.format(record)
        parsed = json.loads(output)
        assert "exception" in parsed
        assert "ValueError" in parsed["exception"]

    def test_output_is_single_line_json(self):
        fmt = JSONFormatter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="test", args=(), exc_info=None,
        )
        output = fmt.format(record)
        assert "\n" not in output
        json.loads(output)  # valid JSON
