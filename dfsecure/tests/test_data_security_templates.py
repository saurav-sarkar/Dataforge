"""
DFSecure — Data Security Template Service Tests (7.14)
"""
import json
from pathlib import Path
from unittest.mock import patch

from src.services.data_security_template_service import DataSecurityTemplateService

SAMPLE_TEMPLATES = [
    {
        "name": "AP BU Access",
        "module": "AP",
        "security_context": "BUSINESS_UNIT",
        "oracle_policy": "XX_AP_BU_POLICY",
        "description": "Accounts Payable BU access",
        "applicable_roles": ["AP_MANAGER", "AP_SPECIALIST"],
        "required_parameters": ["business_unit_name"],
    },
    {
        "name": "GL Ledger Access",
        "module": "GL",
        "security_context": "LEDGER",
        "oracle_policy": "XX_GL_LEDGER_POLICY",
        "description": "General Ledger access",
        "applicable_roles": ["GL_ACCOUNTANT"],
        "required_parameters": ["ledger_name"],
    },
]


class TestDataSecurityTemplateService:
    def setup_method(self):
        DataSecurityTemplateService.clear_cache()

    @patch.object(Path, "exists", return_value=True)
    @patch.object(Path, "read_text", return_value=json.dumps(SAMPLE_TEMPLATES))
    def test_list_all(self, mock_read, mock_exists):
        templates = DataSecurityTemplateService.list_templates()
        assert len(templates) == 2

    @patch.object(Path, "exists", return_value=True)
    @patch.object(Path, "read_text", return_value=json.dumps(SAMPLE_TEMPLATES))
    def test_filter_by_module(self, mock_read, mock_exists):
        templates = DataSecurityTemplateService.list_templates(module="AP")
        assert len(templates) == 1
        assert templates[0]["name"] == "AP BU Access"

    @patch.object(Path, "exists", return_value=True)
    @patch.object(Path, "read_text", return_value=json.dumps(SAMPLE_TEMPLATES))
    def test_filter_by_security_context(self, mock_read, mock_exists):
        templates = DataSecurityTemplateService.list_templates(security_context="LEDGER")
        assert len(templates) == 1
        assert templates[0]["module"] == "GL"

    @patch.object(Path, "exists", return_value=True)
    @patch.object(Path, "read_text", return_value=json.dumps(SAMPLE_TEMPLATES))
    def test_get_template_by_name(self, mock_read, mock_exists):
        t = DataSecurityTemplateService.get_template("AP BU Access")
        assert t is not None
        assert t["oracle_policy"] == "XX_AP_BU_POLICY"

    @patch.object(Path, "exists", return_value=True)
    @patch.object(Path, "read_text", return_value=json.dumps(SAMPLE_TEMPLATES))
    def test_get_template_not_found(self, mock_read, mock_exists):
        t = DataSecurityTemplateService.get_template("Nonexistent")
        assert t is None

    @patch.object(Path, "exists", return_value=True)
    @patch.object(Path, "read_text", return_value=json.dumps(SAMPLE_TEMPLATES))
    def test_get_for_role(self, mock_read, mock_exists):
        templates = DataSecurityTemplateService.get_for_role("AP_MANAGER")
        assert len(templates) == 1
        templates2 = DataSecurityTemplateService.get_for_role("UNKNOWN_ROLE")
        assert len(templates2) == 0

    @patch.object(Path, "exists", return_value=True)
    @patch.object(Path, "read_text", return_value=json.dumps(SAMPLE_TEMPLATES))
    def test_get_security_contexts(self, mock_read, mock_exists):
        contexts = DataSecurityTemplateService.get_security_contexts()
        assert "BUSINESS_UNIT" in contexts
        assert "LEDGER" in contexts
        assert len(contexts) == 2

    @patch.object(Path, "exists", return_value=False)
    def test_missing_seed_file(self, mock_exists):
        templates = DataSecurityTemplateService.list_templates()
        assert templates == []

    def test_cache_clearing(self):
        DataSecurityTemplateService._cache = [{"name": "cached"}]
        assert len(DataSecurityTemplateService.list_templates()) == 1
        DataSecurityTemplateService.clear_cache()
        assert DataSecurityTemplateService._cache is None
