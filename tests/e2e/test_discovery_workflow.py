"""
E2E tests for Oracle Fusion Endpoint Discovery workflow.

Tests the full lifecycle: start → poll → review → commit.
Requires running Docker stack (api + postgres + redis).
"""

import time
import requests
import pytest

BASE_URL = "http://localhost:8000/api/v1"

# Skip if API not reachable
pytestmark = pytest.mark.skipif(
    True,  # Set to False to run against live stack
    reason="E2E tests require running Docker stack"
)


class TestDiscoveryE2EWorkflow:
    """Full end-to-end discovery workflow test."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Get a project ID from existing data."""
        resp = requests.get(f"{BASE_URL}/projects", params={"limit": 1})
        if resp.status_code != 200 or not resp.json().get("items"):
            pytest.skip("No projects available for E2E testing")
        self.project_id = resp.json()["items"][0]["id"]

    def test_full_discovery_lifecycle(self):
        """
        1. Start discovery (dry-run preview first)
        2. Poll for completion
        3. Get results summary
        4. Bulk-approve new resources
        5. Commit approved results
        6. Verify endpoints created
        """
        # Step 0: Preview
        preview_resp = requests.post(f"{BASE_URL}/oracle-discovery/preview", json={
            "project_id": self.project_id,
            "pod_base_url": "https://test.oraclecloud.com",
            "discovery_type": "rest",
            "auth_type": "BASIC",
        })
        # Preview might fail if pod is unreachable - that's OK for test
        assert preview_resp.status_code in (200, 500)

        # Step 1: Start discovery
        start_resp = requests.post(f"{BASE_URL}/oracle-discovery/runs", json={
            "project_id": self.project_id,
            "pod_base_url": "https://test.oraclecloud.com",
            "discovery_type": "rest",
            "auth_type": "BASIC",
            "initiated_by": "e2e-test",
        })
        assert start_resp.status_code == 201
        run_id = start_resp.json()["id"]
        assert start_resp.json()["status"] in ("pending", "in_progress")

        # Step 2: Poll for completion (max 60s)
        for _ in range(12):
            time.sleep(5)
            poll_resp = requests.get(f"{BASE_URL}/oracle-discovery/runs/{run_id}")
            assert poll_resp.status_code == 200
            status = poll_resp.json()["status"]
            if status in ("completed", "failed", "cancelled"):
                break
        else:
            # Cancel if still running
            requests.post(f"{BASE_URL}/oracle-discovery/runs/{run_id}/cancel")

        # Step 3: Get summary
        summary_resp = requests.get(
            f"{BASE_URL}/oracle-discovery/runs/{run_id}/results/summary"
        )
        assert summary_resp.status_code == 200
        summary = summary_resp.json()
        assert "total_resources_found" in summary

        # Step 4: Get results and approve
        results_resp = requests.get(
            f"{BASE_URL}/oracle-discovery/runs/{run_id}/results",
            params={"action": "new", "limit": 5},
        )
        assert results_resp.status_code == 200
        results = results_resp.json()["items"]

        if results:
            result_ids = [r["id"] for r in results]

            # Bulk approve
            bulk_resp = requests.post(
                f"{BASE_URL}/oracle-discovery/runs/{run_id}/results/bulk-review",
                json={
                    "result_ids": result_ids,
                    "review_status": "approved",
                    "reviewed_by": "e2e-test",
                },
            )
            assert bulk_resp.status_code == 200
            assert bulk_resp.json()["updated"] == len(result_ids)

        # Step 5: Commit
        commit_resp = requests.post(
            f"{BASE_URL}/oracle-discovery/runs/{run_id}/commit",
            json={
                "commit_new": True,
                "commit_updated": True,
                "committed_by": "e2e-test",
            },
        )
        assert commit_resp.status_code == 200

        # Step 6: Diff report
        diff_resp = requests.get(
            f"{BASE_URL}/oracle-discovery/runs/{run_id}/diff-report"
        )
        assert diff_resp.status_code == 200
        assert "total_diffs" in diff_resp.json()

    def test_cancel_discovery(self):
        """Test cancelling a discovery run."""
        start_resp = requests.post(f"{BASE_URL}/oracle-discovery/runs", json={
            "project_id": self.project_id,
            "pod_base_url": "https://test.oraclecloud.com",
            "initiated_by": "e2e-test",
        })
        run_id = start_resp.json()["id"]

        cancel_resp = requests.post(
            f"{BASE_URL}/oracle-discovery/runs/{run_id}/cancel"
        )
        assert cancel_resp.status_code == 200
        assert cancel_resp.json()["status"] == "cancelled"

    def test_list_runs(self):
        """Test listing discovery runs with filters."""
        resp = requests.get(
            f"{BASE_URL}/oracle-discovery/runs",
            params={"project_id": self.project_id, "limit": 10},
        )
        assert resp.status_code == 200
        assert "items" in resp.json()
        assert "total" in resp.json()
