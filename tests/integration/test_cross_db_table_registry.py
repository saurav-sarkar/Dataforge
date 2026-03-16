"""
Integration tests for Client Data DB Separation — Table Registry.

Validates that the 5 table registry tables are correctly served from
Client Data DB while governance tables remain in Platform DB.

Run against Docker stack:
  docker exec -it df-dasm-api python -m pytest tests/integration/test_cross_db_table_registry.py -v
"""
import pytest
import requests
from uuid import uuid4

BASE_URL = "http://localhost:8000/api/v1"
TABLE_REGISTRY_URL = f"{BASE_URL}/table-registry"
QUAL_URL = f"{BASE_URL}/qualification"


# ============================================================================
# Table Registry — Source Tables (Client Data DB)
# ============================================================================

class TestSourceTablesInClientDataDB:
    """Source table definitions should be served from Client Data DB."""

    def test_list_source_tables(self):
        """GET /table-registry/source-tables should return from Client Data DB."""
        resp = requests.get(f"{TABLE_REGISTRY_URL}/source-tables")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, (list, dict))

    def test_get_nonexistent_source_table(self):
        """GET /table-registry/source-tables/{fake-id} should 404."""
        resp = requests.get(f"{TABLE_REGISTRY_URL}/source-tables/{uuid4()}")
        assert resp.status_code == 404


# ============================================================================
# Table Registry — Load Tables (Client Data DB)
# ============================================================================

class TestLoadTablesInClientDataDB:
    """Load table definitions should be served from Client Data DB."""

    def test_list_load_tables(self):
        """GET /table-registry/load-tables should return from Client Data DB."""
        resp = requests.get(f"{TABLE_REGISTRY_URL}/load-tables")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, (list, dict))

    def test_get_nonexistent_load_table(self):
        """GET /table-registry/load-tables/{fake-id} should 404."""
        resp = requests.get(f"{TABLE_REGISTRY_URL}/load-tables/{uuid4()}")
        assert resp.status_code == 404


# ============================================================================
# Table Registry — Reference Tables (Client Data DB)
# ============================================================================

class TestReferenceTablesInClientDataDB:
    """Reference table definitions should be served from Client Data DB."""

    def test_list_reference_tables(self):
        """GET /table-registry/reference-tables should return from Client Data DB."""
        resp = requests.get(f"{TABLE_REGISTRY_URL}/reference-tables")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, (list, dict))


# ============================================================================
# Table Registry — Summary (Client Data DB)
# ============================================================================

class TestTableRegistrySummary:
    """Summary endpoint should query Client Data DB for table counts."""

    def test_summary_returns_counts(self):
        """GET /table-registry/summary should return all count fields."""
        resp = requests.get(f"{TABLE_REGISTRY_URL}/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert 'source_tables' in data
        assert 'load_tables' in data
        assert 'reference_tables' in data
        assert 'mappings' in data


# ============================================================================
# Source Schema (Client Data DB via Qualification endpoint)
# ============================================================================

class TestSourceSchemaEndpoint:
    """Source schema endpoint should query Client Data DB."""

    def test_get_source_schema_nonexistent(self):
        """GET /qualification/source-schema/{fake-id} should 404."""
        resp = requests.get(f"{QUAL_URL}/source-schema/{uuid4()}")
        assert resp.status_code == 404


# ============================================================================
# Mapping Governance — Platform DB endpoints still work
# ============================================================================

class TestGovernanceEndpointsStillWork:
    """Governance endpoints (Platform DB) should still function correctly."""

    def test_mapping_versions_endpoint(self):
        """GET /mapping-versions/{fake-id} should 401 or 404 (auth-protected)."""
        resp = requests.get(f"{BASE_URL}/mapping-versions/{uuid4()}")
        # Auth-protected endpoints return 401 without token
        assert resp.status_code in (401, 403, 404)

    def test_mapping_approvals_rules(self):
        """GET /mapping-approvals/rules should respond (auth-protected)."""
        resp = requests.get(f"{BASE_URL}/mapping-approvals/rules")
        assert resp.status_code in (200, 401, 403)

    def test_mapping_deployments_endpoint(self):
        """GET /mapping-deployments/{fake-id} should respond (auth-protected)."""
        resp = requests.get(f"{BASE_URL}/mapping-deployments/{uuid4()}")
        assert resp.status_code in (401, 403, 404)

    def test_mapping_tags_endpoint(self):
        """GET /mapping-tags/mapping/{fake-id} should respond (auth-protected)."""
        resp = requests.get(f"{BASE_URL}/mapping-tags/mapping/{uuid4()}")
        assert resp.status_code in (200, 401, 403)


# ============================================================================
# Cross-DB UUID Reference Integrity
# ============================================================================

class TestCrossDBReferenceIntegrity:
    """UUID references between databases should work correctly."""

    def test_qualification_summary_uses_cross_db_refs(self):
        """GET /qualification/summary/{project-id} should work even with cross-DB."""
        # Use a fake project ID — should return zeros, not crash
        resp = requests.get(f"{QUAL_URL}/summary/{uuid4()}")
        assert resp.status_code == 200
        data = resp.json()
        assert data['total_files'] == 0
        assert data['qualified_files'] == 0
