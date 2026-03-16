"""
Integration tests for Oracle Discovery API endpoints.

Tests the full request/response cycle through FastAPI test client.
Requires a running PostgreSQL database with migrations applied.
"""

import pytest
from uuid import uuid4


# Skip if test infrastructure not available
pytestmark = pytest.mark.skipif(
    True,  # Set to False when DB fixtures are available
    reason="Integration tests require running database"
)


class TestDiscoveryRunEndpoints:
    """Test discovery run CRUD endpoints."""

    def test_list_runs_empty(self, client):
        """GET /oracle-discovery/runs returns empty list initially."""
        resp = client.get("/api/v1/oracle-discovery/runs")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    def test_start_discovery(self, client, project_id):
        """POST /oracle-discovery/runs creates a new run."""
        resp = client.post("/api/v1/oracle-discovery/runs", json={
            "project_id": str(project_id),
            "pod_base_url": "https://test-pod.oraclecloud.com",
            "discovery_type": "rest",
            "auth_type": "BASIC",
            "rest_version": "11.13.18.05",
            "initiated_by": "test",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "pending"
        assert data["project_id"] == str(project_id)
        return data["id"]

    def test_get_run(self, client, project_id):
        """GET /oracle-discovery/runs/{id} returns run detail."""
        # Create a run first
        create_resp = client.post("/api/v1/oracle-discovery/runs", json={
            "project_id": str(project_id),
            "pod_base_url": "https://test.oraclecloud.com",
            "initiated_by": "test",
        })
        run_id = create_resp.json()["id"]

        resp = client.get(f"/api/v1/oracle-discovery/runs/{run_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == run_id

    def test_get_run_not_found(self, client):
        """GET /oracle-discovery/runs/{id} returns 404 for missing."""
        resp = client.get(f"/api/v1/oracle-discovery/runs/{uuid4()}")
        assert resp.status_code == 404

    def test_cancel_run(self, client, project_id):
        """POST /oracle-discovery/runs/{id}/cancel marks as cancelled."""
        create_resp = client.post("/api/v1/oracle-discovery/runs", json={
            "project_id": str(project_id),
            "pod_base_url": "https://test.oraclecloud.com",
            "initiated_by": "test",
        })
        run_id = create_resp.json()["id"]

        resp = client.post(f"/api/v1/oracle-discovery/runs/{run_id}/cancel")
        assert resp.status_code == 200
        assert resp.json()["status"] == "cancelled"

    def test_list_runs_with_filter(self, client, project_id):
        """GET /oracle-discovery/runs?project_id=... filters correctly."""
        # Create runs
        client.post("/api/v1/oracle-discovery/runs", json={
            "project_id": str(project_id),
            "pod_base_url": "https://test.oraclecloud.com",
            "initiated_by": "test",
        })

        resp = client.get(
            f"/api/v1/oracle-discovery/runs?project_id={project_id}"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1


class TestDiscoveryResultEndpoints:
    """Test discovery result endpoints."""

    def test_get_results_empty(self, client):
        """GET /oracle-discovery/runs/{id}/results returns empty for new run."""
        run_id = uuid4()
        resp = client.get(f"/api/v1/oracle-discovery/runs/{run_id}/results")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []

    def test_get_summary(self, client, project_id):
        """GET /oracle-discovery/runs/{id}/results/summary returns stats."""
        create_resp = client.post("/api/v1/oracle-discovery/runs", json={
            "project_id": str(project_id),
            "pod_base_url": "https://test.oraclecloud.com",
            "initiated_by": "test",
        })
        run_id = create_resp.json()["id"]

        resp = client.get(
            f"/api/v1/oracle-discovery/runs/{run_id}/results/summary"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "total_resources_found" in data
        assert "pending_review" in data


class TestDiscoveryCommitEndpoints:
    """Test commit workflow."""

    def test_commit_no_approved_results(self, client, project_id):
        """POST /oracle-discovery/runs/{id}/commit with no approved results."""
        create_resp = client.post("/api/v1/oracle-discovery/runs", json={
            "project_id": str(project_id),
            "pod_base_url": "https://test.oraclecloud.com",
            "initiated_by": "test",
        })
        run_id = create_resp.json()["id"]

        resp = client.post(f"/api/v1/oracle-discovery/runs/{run_id}/commit", json={
            "commit_new": True,
            "commit_updated": True,
            "committed_by": "test",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["endpoints_created"] == 0
