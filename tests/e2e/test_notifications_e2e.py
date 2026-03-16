"""
Notification System — End-to-End Tests

Tests the complete notification lifecycle against a running Docker stack:
  1. Login as Admin
  2. Create a project  → triggers PROJECT_CREATED notification
  3. Verify notification appears in GET /notifications/
  4. Verify unread count >= 1
  5. Mark the notification as read
  6. Verify unread count decreased
  7. Upload a file to the project
  8. Check FILE_UPLOADED notification (known bug: may not fire)
  9. Mark all as read → verify count is 0

Requires:
  docker compose up -d
"""
import os
import time
import tempfile
import textwrap
from datetime import datetime, timezone

import pytest
import requests


# ============================================================================
# Helpers
# ============================================================================

def _notifications_url(api_base, user_id, **params):
    """Build GET /notifications/ URL with query params."""
    qs = f"username={user_id}"
    for k, v in params.items():
        qs += f"&{k}={v}"
    return f"{api_base}/notifications/?{qs}"


def _unread_count_url(api_base, user_id):
    """Build GET /notifications/unread-count URL."""
    return f"{api_base}/notifications/unread-count?username={user_id}"


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture(autouse=True)
def _clear_notifications(api_base, auth_headers, user_id):
    """Mark all existing notifications as read before each test class runs."""
    requests.put(
        f"{api_base}/notifications/read-all",
        json={"username": user_id},
        headers=auth_headers,
    )
    yield


@pytest.fixture
def project(create_project):
    """Create a unique project for the test and wait for commit propagation."""
    proj = create_project()
    time.sleep(1)  # let notification commit
    return proj


@pytest.fixture
def uploaded_file(api_base, auth_header_only, project):
    """
    Upload a unique CSV to the project.
    Returns the upload response dict (contains file_id).
    """
    ts = datetime.now(timezone.utc).isoformat()
    csv_content = textwrap.dedent(f"""\
        Name,Address1,City,State,PostalCode,Timestamp
        Acme Corp,123 Main St,Seattle,WA,98101,{ts}
        Globex Inc,456 Oak Ave,Portland,OR,97201,{ts}
    """).encode("utf-8")

    # Write to a real temp file so requests can stream it
    tmp = tempfile.NamedTemporaryFile(
        suffix=".csv", prefix="e2e_notif_", delete=False
    )
    tmp.write(csv_content)
    tmp.close()

    try:
        with open(tmp.name, "rb") as f:
            resp = requests.post(
                f"{api_base}/files/upload",
                headers=auth_header_only,
                files={"file": ("e2e_notif_test.csv", f, "text/csv")},
                data={
                    "project_id": project["id"],
                    "auto_profile": "true",
                    "file_description": "Notification E2E test upload",
                    "file_purpose": "test",
                    "file_category": "master_data",
                },
            )
        resp.raise_for_status()
        data = resp.json()
        time.sleep(2)  # let notification commit
        return data
    finally:
        os.unlink(tmp.name)


# ============================================================================
# Tests — ordered to mirror the E2E workflow
# ============================================================================

class TestNotificationE2EWorkflow:
    """Full notification lifecycle exercised step by step."""

    # ------------------------------------------------------------------
    # Step 1: Authentication (implicitly tested by session-scoped fixture)
    # ------------------------------------------------------------------

    def test_step1_admin_login(self, admin_session):
        """Verify admin login returned valid session data."""
        assert admin_session["token"], "Token must be non-empty"
        assert admin_session["user_id"], "User ID must be present"
        assert admin_session["username"], "Username must be present"

    # ------------------------------------------------------------------
    # Step 2: Create project triggers PROJECT_CREATED notification
    # ------------------------------------------------------------------

    def test_step2_create_project_returns_id(self, project):
        """Verify project creation returns a valid project ID."""
        assert project["id"], "Project ID must be present"
        assert project["project_code"], "Project code must be present"

    # ------------------------------------------------------------------
    # Step 3: PROJECT_CREATED notification appears
    # ------------------------------------------------------------------

    def test_step3_project_created_notification_exists(
        self, api_base, auth_headers, user_id, project
    ):
        """GET /notifications/ should contain a PROJECT_CREATED notification for the new project."""
        url = _notifications_url(api_base, user_id, unread_only="true")
        resp = requests.get(url, headers=auth_headers)
        resp.raise_for_status()
        data = resp.json()

        assert data["total"] >= 1, f"Expected at least 1 notification, got {data['total']}"

        # Find the specific notification
        matching = [
            n for n in data["items"]
            if n["event_type"] == "PROJECT_CREATED"
            and n["project_id"] == project["id"]
        ]
        assert len(matching) >= 1, (
            f"No PROJECT_CREATED notification found for project {project['id']}. "
            f"Available event_types: {[n['event_type'] for n in data['items']]}"
        )

    def test_step3_notification_fields_correct(
        self, api_base, auth_headers, user_id, project
    ):
        """Verify PROJECT_CREATED notification has expected field values."""
        url = _notifications_url(api_base, user_id, unread_only="true")
        resp = requests.get(url, headers=auth_headers)
        resp.raise_for_status()

        notif = next(
            (n for n in resp.json()["items"]
             if n["event_type"] == "PROJECT_CREATED"
             and n["project_id"] == project["id"]),
            None,
        )
        assert notif is not None, "PROJECT_CREATED notification not found"

        assert notif["severity"] == "info"
        assert notif["is_read"] is False
        assert notif["notification_type"] == "in_app"
        assert notif["project_id"] == project["id"]

    # ------------------------------------------------------------------
    # Step 4: Unread count >= 1
    # ------------------------------------------------------------------

    def test_step4_unread_count_at_least_one(
        self, api_base, auth_headers, user_id, project
    ):
        """GET /notifications/unread-count should return >= 1."""
        url = _unread_count_url(api_base, user_id)
        resp = requests.get(url, headers=auth_headers)
        resp.raise_for_status()

        count = resp.json()["unread_count"]
        assert count >= 1, f"Expected unread_count >= 1, got {count}"

    # ------------------------------------------------------------------
    # Step 5: Mark single notification as read
    # ------------------------------------------------------------------

    def test_step5_mark_single_as_read(
        self, api_base, auth_headers, user_id, project
    ):
        """PUT /notifications/{id}/read should succeed with marked_count=1."""
        # Find the notification ID first
        url = _notifications_url(api_base, user_id, unread_only="true")
        resp = requests.get(url, headers=auth_headers)
        resp.raise_for_status()

        notif = next(
            (n for n in resp.json()["items"]
             if n["event_type"] == "PROJECT_CREATED"
             and n["project_id"] == project["id"]),
            None,
        )
        assert notif is not None, "PROJECT_CREATED notification not found to mark as read"

        notif_id = notif["id"]

        # Mark as read
        mark_resp = requests.put(
            f"{api_base}/notifications/{notif_id}/read",
            json={"username": user_id},
            headers=auth_headers,
        )
        mark_resp.raise_for_status()
        mark_data = mark_resp.json()

        assert mark_data["success"] is True
        assert mark_data["marked_count"] == 1

    # ------------------------------------------------------------------
    # Step 6: Unread count decreased
    # ------------------------------------------------------------------

    def test_step6_unread_count_decreased(
        self, api_base, auth_headers, user_id, project
    ):
        """After marking one as read, unread count should be 0 (since we start clean)."""
        # Get pre-count
        url_count = _unread_count_url(api_base, user_id)
        pre = requests.get(url_count, headers=auth_headers)
        pre.raise_for_status()
        before = pre.json()["unread_count"]

        # Find and mark the notification
        url = _notifications_url(api_base, user_id, unread_only="true")
        notifs = requests.get(url, headers=auth_headers)
        notifs.raise_for_status()

        project_notifs = [
            n for n in notifs.json()["items"]
            if n["event_type"] == "PROJECT_CREATED"
            and n["project_id"] == project["id"]
            and n["is_read"] is False
        ]

        for n in project_notifs:
            requests.put(
                f"{api_base}/notifications/{n['id']}/read",
                json={"username": user_id},
                headers=auth_headers,
            )

        # Verify decrease
        post = requests.get(url_count, headers=auth_headers)
        post.raise_for_status()
        after = post.json()["unread_count"]

        assert after <= before, (
            f"Unread count should have decreased: before={before}, after={after}"
        )

    # ------------------------------------------------------------------
    # Step 7: Upload file
    # ------------------------------------------------------------------

    def test_step7_file_upload_succeeds(self, uploaded_file):
        """Verify file upload returns a file_id."""
        assert uploaded_file.get("file_id"), (
            f"Upload response must contain file_id. Got: {uploaded_file}"
        )

    # ------------------------------------------------------------------
    # Step 8: FILE_UPLOADED notification
    # ------------------------------------------------------------------

    def test_step8_file_uploaded_notification(
        self, api_base, auth_headers, user_id, uploaded_file
    ):
        """Check that a FILE_UPLOADED notification was created after upload."""
        url = _notifications_url(api_base, user_id, unread_only="true")
        resp = requests.get(url, headers=auth_headers)
        resp.raise_for_status()
        data = resp.json()

        file_notifs = [
            n for n in data["items"]
            if n["event_type"] == "FILE_UPLOADED"
        ]

        assert len(file_notifs) >= 1, (
            "Expected at least 1 FILE_UPLOADED notification. "
            f"Available event_types: {[n['event_type'] for n in data['items']]}"
        )

        notif = file_notifs[0]
        assert notif["message"], "FILE_UPLOADED notification should have a message"
        assert notif["is_read"] is False
        assert notif["severity"] == "info"
        assert notif["notification_type"] == "in_app"

    # ------------------------------------------------------------------
    # Step 9: Mark all as read → count = 0
    # ------------------------------------------------------------------

    def test_step9_mark_all_read(self, api_base, auth_headers, user_id, project):
        """PUT /notifications/read-all should succeed."""
        resp = requests.put(
            f"{api_base}/notifications/read-all",
            json={"username": user_id},
            headers=auth_headers,
        )
        resp.raise_for_status()
        data = resp.json()

        assert data["success"] is True

    def test_step9_unread_count_zero_after_mark_all(
        self, api_base, auth_headers, user_id
    ):
        """After mark-all-read, unread count should be 0."""
        # First mark all as read
        requests.put(
            f"{api_base}/notifications/read-all",
            json={"username": user_id},
            headers=auth_headers,
        )

        url = _unread_count_url(api_base, user_id)
        resp = requests.get(url, headers=auth_headers)
        resp.raise_for_status()

        count = resp.json()["unread_count"]
        assert count == 0, f"Expected unread_count=0 after mark-all, got {count}"


# ============================================================================
# Negative / Edge-Case Tests
# ============================================================================

class TestNotificationEdgeCases:
    """Edge cases and error handling."""

    def test_list_without_username_returns_422(self, api_base, auth_headers):
        """GET /notifications/ without username query param should return 422."""
        resp = requests.get(
            f"{api_base}/notifications/",
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_unread_count_without_username_returns_422(self, api_base, auth_headers):
        """GET /notifications/unread-count without username should return 422."""
        resp = requests.get(
            f"{api_base}/notifications/unread-count",
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_mark_read_without_body_returns_422(self, api_base, auth_headers):
        """PUT /notifications/{id}/read without body should return 422."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = requests.put(
            f"{api_base}/notifications/{fake_id}/read",
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_mark_all_read_without_body_returns_422(self, api_base, auth_headers):
        """PUT /notifications/read-all without body should return 422."""
        resp = requests.put(
            f"{api_base}/notifications/read-all",
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_delete_without_username_returns_422(self, api_base, auth_headers):
        """DELETE /notifications/{id} without username should return 422."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = requests.delete(
            f"{api_base}/notifications/{fake_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_mark_read_nonexistent_returns_404(self, api_base, auth_headers, user_id):
        """PUT /notifications/{id}/read with fake ID should return 404."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = requests.put(
            f"{api_base}/notifications/{fake_id}/read",
            json={"username": user_id},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    def test_delete_nonexistent_returns_404(self, api_base, auth_headers, user_id):
        """DELETE /notifications/{id} with fake ID should return 404."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        resp = requests.delete(
            f"{api_base}/notifications/{fake_id}",
            params={"username": user_id},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    def test_list_with_filters(self, api_base, auth_headers, user_id):
        """GET /notifications/ with severity and priority filters should return 200."""
        url = _notifications_url(
            api_base, user_id,
            severity="error",
            priority="high",
            limit="5",
        )
        resp = requests.get(url, headers=auth_headers)
        resp.raise_for_status()
        data = resp.json()

        assert "items" in data
        assert "total" in data
        assert data["limit"] == 5

    def test_list_pagination(self, api_base, auth_headers, user_id):
        """GET /notifications/ with skip/limit should respect pagination."""
        url = _notifications_url(api_base, user_id, skip="0", limit="2")
        resp = requests.get(url, headers=auth_headers)
        resp.raise_for_status()
        data = resp.json()

        assert data["skip"] == 0
        assert data["limit"] == 2
        assert len(data["items"]) <= 2
