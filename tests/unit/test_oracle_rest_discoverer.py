"""
Unit tests for OracleRESTDiscoverer.
"""

import pytest
from services.oracle_rest_discoverer import OracleRESTDiscoverer, DiscoveredResource


class TestExtractFields:
    """Test field extraction from /describe responses."""

    def test_list_attributes(self):
        response = {
            "attributes": [
                {"name": "InvoiceId", "type": "integer", "required": True, "maxLength": None},
                {"name": "InvoiceNumber", "type": "string", "required": False, "maxLength": 100},
            ]
        }
        fields = OracleRESTDiscoverer._extract_fields(response)
        assert len(fields) == 2
        assert fields[0]["name"] == "InvoiceId"
        assert fields[0]["required"] is True
        assert fields[1]["max_length"] == 100

    def test_dict_attributes(self):
        response = {
            "attributes": {
                "InvoiceId": {"type": "integer", "required": True},
                "Status": {"type": "string"},
            }
        }
        fields = OracleRESTDiscoverer._extract_fields(response)
        assert len(fields) == 2

    def test_empty_attributes(self):
        fields = OracleRESTDiscoverer._extract_fields({})
        assert fields == []

    def test_no_attributes_key(self):
        fields = OracleRESTDiscoverer._extract_fields({"other": "data"})
        assert fields == []


class TestExtractChildren:
    """Test child resource extraction."""

    def test_list_children(self):
        response = {
            "children": [
                {"name": "lines"},
                {"name": "distributions"},
            ]
        }
        children = OracleRESTDiscoverer._extract_children(response, "invoices")
        assert len(children) == 2
        assert children[0]["name"] == "lines"
        assert children[0]["parent"] == "invoices"

    def test_string_children(self):
        response = {"children": ["lines", "distributions"]}
        children = OracleRESTDiscoverer._extract_children(response, "invoices")
        assert len(children) == 2
        assert children[0]["name"] == "lines"

    def test_dict_children(self):
        response = {"children": {"lines": {}, "distributions": {}}}
        children = OracleRESTDiscoverer._extract_children(response, "invoices")
        assert len(children) == 2

    def test_collection_key_fallback(self):
        response = {"collection": [{"name": "sites"}]}
        children = OracleRESTDiscoverer._extract_children(response, "suppliers")
        assert len(children) == 1
        assert children[0]["name"] == "sites"

    def test_no_children(self):
        children = OracleRESTDiscoverer._extract_children({}, "invoices")
        assert children == []


class TestAuthHeaders:
    """Test authentication header building."""

    def test_basic_auth(self):
        discoverer = OracleRESTDiscoverer(
            pod_base_url="https://example.com",
            auth_type="BASIC",
            username="user",
            password="pass",
        )
        assert "Authorization" in discoverer._auth_headers
        assert discoverer._auth_headers["Authorization"].startswith("Basic ")

    def test_token_auth(self):
        discoverer = OracleRESTDiscoverer(
            pod_base_url="https://example.com",
            auth_type="TOKEN",
            token="my-bearer-token",
        )
        assert discoverer._auth_headers["Authorization"] == "Bearer my-bearer-token"

    def test_no_auth(self):
        discoverer = OracleRESTDiscoverer(
            pod_base_url="https://example.com",
            auth_type="NONE",
        )
        assert "Authorization" not in discoverer._auth_headers

    def test_api_families(self):
        assert "fscmRestApi" in OracleRESTDiscoverer.API_FAMILIES
        assert "hcmRestApi" in OracleRESTDiscoverer.API_FAMILIES
        assert "crmRestApi" in OracleRESTDiscoverer.API_FAMILIES
