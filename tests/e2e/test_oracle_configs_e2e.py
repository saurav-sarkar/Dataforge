"""
Oracle API Configs — End-to-End Tests

Tests the complete Oracle API configuration lifecycle against a running Docker stack:
  1. Create API credential (BASIC / OAUTH / TOKEN)
  2. List / filter / search / get by ID
  3. Update configuration
  4. Test connection (expected to fail against fake URL — validates API plumbing)
  5. Delete configuration
  6. Edge cases (404, 422, invalid entity types)

Requires:
  docker compose up -d
"""
from uuid import uuid4

import pytest
import requests


# ============================================================================
# Helpers
# ============================================================================

def _configs_url(api_base):
    return f"{api_base}/oracle-configs"


def _make_config_body(project_id=None, auth_type="BASIC", entity_type="SUPPLIER", **overrides):
    """Build a valid OracleAPIConfigCreate payload."""
    config_name = f"E2E Config {uuid4().hex[:8]}"

    body = {
        "config_name": config_name,
        "oracle_cloud_version": "24A",
        "rest_api_version": "11.13.18.05",
        "instance_url": "https://e2e-test.fa.us2.oraclecloud.com",
        "environment": "DEV",
        "auth_type": auth_type,
        "entity_type": entity_type,
        "http_method": "POST",
        "max_retries": 3,
        "retry_delay_seconds": 5,
        "timeout_seconds": 60,
    }

    if project_id:
        body["project_id"] = project_id

    if auth_type == "BASIC":
        body.update({
            "username": "e2e_user",
            "password": "e2e_pass",
        })
    elif auth_type == "OAUTH":
        body.update({
            "client_id": "e2e_client_id",
            "client_secret": "e2e_client_secret",
            "auth_url": "https://e2e-test.fa.us2.oraclecloud.com/oauth/token",
            "scope": "read write",
        })
    elif auth_type == "TOKEN":
        body.update({
            "username": "e2e_token_user",
        })

    body.update(overrides)
    return body


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def created_config(api_base, auth_headers, oracle_test_scaffold):
    """Create a BASIC auth config and return its response data."""
    body = _make_config_body(
        project_id=oracle_test_scaffold["project"]["id"],
        auth_type="BASIC",
    )
    resp = requests.post(
        _configs_url(api_base),
        json=body,
        headers=auth_headers,
    )
    resp.raise_for_status()
    return resp.json()


# ============================================================================
# Tests — CRUD Workflow
# ============================================================================

class TestOracleConfigCRUD:
    """Full CRUD lifecycle for Oracle API configs."""

    # ------------------------------------------------------------------
    # CREATE
    # ------------------------------------------------------------------

    def test_create_basic_config(self, api_base, auth_headers, oracle_test_scaffold):
        """POST /oracle-configs creates a BASIC auth config."""
        body = _make_config_body(
            project_id=oracle_test_scaffold["project"]["id"],
            auth_type="BASIC",
        )
        resp = requests.post(
            _configs_url(api_base),
            json=body,
            headers=auth_headers,
        )
        assert resp.status_code == 201, f"Expected 201: {resp.text}"
        data = resp.json()

        assert data["id"], "Config must have an ID"
        assert data["config_name"] == body["config_name"]
        assert data["auth_type"] == "BASIC"
        assert data["environment"] == "DEV"
        assert data["entity_type"] == "SUPPLIER"
        assert data["is_active"] is True

    def test_create_oauth_config(self, api_base, auth_headers, oracle_test_scaffold):
        """POST /oracle-configs creates an OAUTH config."""
        body = _make_config_body(
            project_id=oracle_test_scaffold["project"]["id"],
            auth_type="OAUTH",
        )
        resp = requests.post(
            _configs_url(api_base),
            json=body,
            headers=auth_headers,
        )
        assert resp.status_code == 201, f"Expected 201: {resp.text}"
        data = resp.json()
        assert data["auth_type"] == "OAUTH"

    def test_create_token_config(self, api_base, auth_headers, oracle_test_scaffold):
        """POST /oracle-configs creates a TOKEN config."""
        body = _make_config_body(
            project_id=oracle_test_scaffold["project"]["id"],
            auth_type="TOKEN",
        )
        resp = requests.post(
            _configs_url(api_base),
            json=body,
            headers=auth_headers,
        )
        assert resp.status_code == 201, f"Expected 201: {resp.text}"
        assert resp.json()["auth_type"] == "TOKEN"

    def test_create_config_missing_required_fields(self, api_base, auth_headers):
        """POST with missing required fields returns 422."""
        resp = requests.post(
            _configs_url(api_base),
            json={"config_name": "Incomplete"},
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_create_config_invalid_entity_type(self, api_base, auth_headers):
        """POST with invalid entity_type returns 422."""
        body = _make_config_body(entity_type="INVALID_ENTITY")
        resp = requests.post(
            _configs_url(api_base),
            json=body,
            headers=auth_headers,
        )
        assert resp.status_code == 422

    # ------------------------------------------------------------------
    # READ — Get by ID
    # ------------------------------------------------------------------

    def test_get_config_by_id(self, api_base, auth_headers, created_config):
        """GET /oracle-configs/{id} returns the config."""
        cfg_id = created_config["id"]
        resp = requests.get(
            f"{_configs_url(api_base)}/{cfg_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == cfg_id
        assert data["config_name"] == created_config["config_name"]

    def test_get_config_not_found(self, api_base, auth_headers):
        """GET /oracle-configs/{fake_id} returns 404."""
        fake_id = str(uuid4())
        resp = requests.get(
            f"{_configs_url(api_base)}/{fake_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 404

    # ------------------------------------------------------------------
    # LIST + FILTERS
    # ------------------------------------------------------------------

    def test_list_configs(self, api_base, auth_headers, created_config):
        """GET /oracle-configs returns paginated list including the created config."""
        resp = requests.get(
            _configs_url(api_base),
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        assert "configs" in data
        assert "total" in data
        assert data["total"] >= 1
        ids = [c["id"] for c in data["configs"]]
        assert created_config["id"] in ids

    def test_list_configs_filter_by_environment(self, api_base, auth_headers, created_config):
        """GET with environment=DEV filter."""
        resp = requests.get(
            _configs_url(api_base),
            params={"environment": "DEV"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert all(c["environment"] == "DEV" for c in data["configs"])

    def test_list_configs_filter_by_entity_type(self, api_base, auth_headers, created_config):
        """GET with entity_type=SUPPLIER filter."""
        resp = requests.get(
            _configs_url(api_base),
            params={"entity_type": "SUPPLIER"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert all(c["entity_type"] == "SUPPLIER" for c in data["configs"])

    def test_list_configs_filter_by_project(
        self, api_base, auth_headers, oracle_test_scaffold, created_config
    ):
        """GET with project_id filter returns only that project's configs."""
        project_id = oracle_test_scaffold["project"]["id"]
        resp = requests.get(
            _configs_url(api_base),
            params={"project_id": project_id},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert all(c["project_id"] == project_id for c in data["configs"])

    def test_list_configs_search(self, api_base, auth_headers, created_config):
        """GET with search param finds config by name."""
        search_term = created_config["config_name"][:10]
        resp = requests.get(
            _configs_url(api_base),
            params={"search": search_term},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1

    def test_list_configs_pagination(self, api_base, auth_headers):
        """GET with skip/limit returns correct page size."""
        resp = requests.get(
            _configs_url(api_base),
            params={"skip": 0, "limit": 2},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["configs"]) <= 2
        assert data["skip"] == 0
        assert data["limit"] == 2

    # ------------------------------------------------------------------
    # GET by Entity Type
    # ------------------------------------------------------------------

    def test_get_configs_by_entity(self, api_base, auth_headers, created_config):
        """GET /oracle-configs/entity/SUPPLIER returns configs for that entity."""
        resp = requests.get(
            f"{_configs_url(api_base)}/entity/SUPPLIER",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)

    # ------------------------------------------------------------------
    # UPDATE
    # ------------------------------------------------------------------

    def test_update_config(self, api_base, auth_headers, created_config):
        """PUT /oracle-configs/{id} updates the config."""
        cfg_id = created_config["id"]
        update_body = {
            "config_name": "Updated E2E Config",
            "environment": "UAT",
            "max_retries": 5,
        }
        resp = requests.put(
            f"{_configs_url(api_base)}/{cfg_id}",
            json=update_body,
            headers=auth_headers,
        )
        assert resp.status_code == 200, f"Expected 200: {resp.text}"
        data = resp.json()
        assert data["config_name"] == "Updated E2E Config"
        assert data["environment"] == "UAT"
        assert data["max_retries"] == 5

    def test_update_config_not_found(self, api_base, auth_headers):
        """PUT with fake ID returns 404."""
        fake_id = str(uuid4())
        resp = requests.put(
            f"{_configs_url(api_base)}/{fake_id}",
            json={"config_name": "Ghost"},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    # ------------------------------------------------------------------
    # DELETE
    # ------------------------------------------------------------------

    def test_delete_config(self, api_base, auth_headers, oracle_test_scaffold):
        """DELETE /oracle-configs/{id} removes the config."""
        # Create one to delete
        body = _make_config_body(
            project_id=oracle_test_scaffold["project"]["id"],
        )
        create_resp = requests.post(
            _configs_url(api_base), json=body, headers=auth_headers,
        )
        create_resp.raise_for_status()
        cfg_id = create_resp.json()["id"]

        # Delete it
        del_resp = requests.delete(
            f"{_configs_url(api_base)}/{cfg_id}",
            headers=auth_headers,
        )
        assert del_resp.status_code == 204

        # Confirm it's gone
        get_resp = requests.get(
            f"{_configs_url(api_base)}/{cfg_id}",
            headers=auth_headers,
        )
        assert get_resp.status_code == 404

    def test_delete_config_not_found(self, api_base, auth_headers):
        """DELETE with fake ID returns 404."""
        fake_id = str(uuid4())
        resp = requests.delete(
            f"{_configs_url(api_base)}/{fake_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 404


# ============================================================================
# Tests — Connection & Authentication
# ============================================================================

class TestOracleConfigConnection:
    """Tests for test-connection and authenticate endpoints."""

    def test_test_connection(self, api_base, auth_headers, created_config):
        """
        POST /oracle-configs/{id}/test-connection.
        Expected to fail (fake URL) but should return a proper response, not crash.
        """
        cfg_id = created_config["id"]
        resp = requests.post(
            f"{_configs_url(api_base)}/{cfg_id}/test-connection",
            json={"timeout_seconds": 10},
            headers=auth_headers,
        )
        # Should return 200 with success=false (connection fails to fake URL)
        assert resp.status_code == 200, f"Expected 200: {resp.text}"
        data = resp.json()
        assert "success" in data
        assert "message" in data
        assert "tested_at" in data

    def test_test_connection_not_found(self, api_base, auth_headers):
        """POST /oracle-configs/{fake_id}/test-connection returns 404."""
        fake_id = str(uuid4())
        resp = requests.post(
            f"{_configs_url(api_base)}/{fake_id}/test-connection",
            json={},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    def test_authenticate(self, api_base, auth_headers, created_config):
        """
        POST /oracle-configs/{id}/authenticate.
        Expected to fail (fake credentials) but should return structured response.
        """
        cfg_id = created_config["id"]
        resp = requests.post(
            f"{_configs_url(api_base)}/{cfg_id}/authenticate",
            json={"force_refresh": False},
            headers=auth_headers,
        )
        assert resp.status_code == 200, f"Expected 200: {resp.text}"
        data = resp.json()
        assert "success" in data
        assert "auth_type" in data
        assert "message" in data

    def test_refresh_token(self, api_base, auth_headers, created_config):
        """POST /oracle-configs/{id}/refresh-token returns structured response."""
        cfg_id = created_config["id"]
        resp = requests.post(
            f"{_configs_url(api_base)}/{cfg_id}/refresh-token",
            headers=auth_headers,
        )
        assert resp.status_code == 200, f"Expected 200: {resp.text}"
        data = resp.json()
        assert "success" in data
        assert "auth_type" in data


# ============================================================================
# Tests — Metadata
# ============================================================================

class TestOracleConfigMetadata:
    """Tests for metadata endpoint."""

    def test_get_metadata(self, api_base, auth_headers, created_config):
        """GET /oracle-configs/{id}/metadata returns API metadata."""
        cfg_id = created_config["id"]
        resp = requests.get(
            f"{_configs_url(api_base)}/{cfg_id}/metadata",
            headers=auth_headers,
        )
        assert resp.status_code == 200, f"Expected 200: {resp.text}"
        data = resp.json()
        assert "entity_type" in data
        assert "available_endpoints" in data
        assert "available_operations" in data

    def test_get_metadata_not_found(self, api_base, auth_headers):
        """GET /oracle-configs/{fake_id}/metadata returns 404."""
        fake_id = str(uuid4())
        resp = requests.get(
            f"{_configs_url(api_base)}/{fake_id}/metadata",
            headers=auth_headers,
        )
        assert resp.status_code == 404


# ============================================================================
# Tests — Full E2E Workflow
# ============================================================================

class TestOracleConfigEndToEndWorkflow:
    """Complete workflow: create → list → update → test-connection → delete."""

    def test_full_lifecycle(self, api_base, auth_headers, oracle_test_scaffold):
        """Run the full E2E credential lifecycle."""
        project_id = oracle_test_scaffold["project"]["id"]

        # Step 1: Create config
        body = _make_config_body(project_id=project_id, auth_type="BASIC")
        create_resp = requests.post(
            _configs_url(api_base), json=body, headers=auth_headers,
        )
        assert create_resp.status_code == 201
        cfg = create_resp.json()

        # Step 2: List and verify it appears
        list_resp = requests.get(
            _configs_url(api_base),
            params={"project_id": project_id},
            headers=auth_headers,
        )
        assert list_resp.status_code == 200
        ids = [c["id"] for c in list_resp.json()["configs"]]
        assert cfg["id"] in ids

        # Step 3: Update
        upd_resp = requests.put(
            f"{_configs_url(api_base)}/{cfg['id']}",
            json={"config_name": "Lifecycle Updated Config", "environment": "PROD"},
            headers=auth_headers,
        )
        assert upd_resp.status_code == 200
        assert upd_resp.json()["environment"] == "PROD"

        # Step 4: Test connection (expected to fail gracefully)
        test_resp = requests.post(
            f"{_configs_url(api_base)}/{cfg['id']}/test-connection",
            json={"timeout_seconds": 10},
            headers=auth_headers,
        )
        assert test_resp.status_code == 200
        assert "success" in test_resp.json()

        # Step 5: Get metadata
        meta_resp = requests.get(
            f"{_configs_url(api_base)}/{cfg['id']}/metadata",
            headers=auth_headers,
        )
        assert meta_resp.status_code == 200

        # Step 6: Delete
        del_resp = requests.delete(
            f"{_configs_url(api_base)}/{cfg['id']}",
            headers=auth_headers,
        )
        assert del_resp.status_code == 204

        # Step 7: Confirm deleted
        get_resp = requests.get(
            f"{_configs_url(api_base)}/{cfg['id']}",
            headers=auth_headers,
        )
        assert get_resp.status_code == 404
