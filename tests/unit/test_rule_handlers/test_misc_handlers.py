"""
Unit tests for MissingFieldDetectionHandler
"""
import pytest
from services.rule_handlers.misc_handlers import MissingFieldDetectionHandler


class TestMissingFieldDetectionHandler:
    """Tests for MissingFieldDetectionHandler."""

    def setup_method(self):
        self.handler = MissingFieldDetectionHandler()

    def test_all_fields_present(self):
        """When all required fields exist with values, result should pass."""
        record = {
            "address1": "123 Main St",
            "city": "Springfield",
            "state": "IL",
        }
        config = {
            "required_fields": ["address1", "city", "state"],
            "flag_field": "missing_field",
        }

        result = self.handler.execute(record, config)

        assert result.success is True
        assert "FIELD_PRESENT" in (result.value_after or "")

    def test_some_fields_missing(self):
        """When required fields are empty or absent, result should fail."""
        record = {
            "address1": "123 Main St",
            "city": "",
            # phone not present at all
        }
        config = {
            "required_fields": ["address1", "city", "phone"],
            "flag_field": "missing_field",
        }

        result = self.handler.execute(record, config)

        assert result.success is False
        assert "city" in result.message
        assert "phone" in result.message
        assert "address1" not in result.message  # address1 is present
        assert result.metadata.get("missing_fields") == ["city", "phone"]
