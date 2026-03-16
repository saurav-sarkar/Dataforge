"""
DFSecure — Load Tests (7.18)
Locust load testing for DFSecure API endpoints.

Usage:
    pip install locust
    locust -f dfsecure/tests/load/locustfile.py --host=http://localhost:8002

    # Headless mode (CI):
    locust -f dfsecure/tests/load/locustfile.py --host=http://localhost:8002 \
        --headless -u 50 -r 5 --run-time 2m
"""
import json
import os
import random

from locust import HttpUser, between, task, tag


# Get auth token from env or use a default test token
AUTH_TOKEN = os.getenv("DFSECURE_TEST_TOKEN", "")
AUTH_HEADERS = {"Authorization": f"Bearer {AUTH_TOKEN}"} if AUTH_TOKEN else {}


class DFSecureHealthUser(HttpUser):
    """Lightweight user that hammers health/metrics endpoints."""

    weight = 3
    wait_time = between(0.5, 2)

    @task(5)
    @tag("health")
    def health_check(self):
        self.client.get("/api/dfsecure/health", name="/health")

    @task(2)
    @tag("health")
    def health_detailed(self):
        self.client.get("/api/dfsecure/health/detailed", name="/health/detailed")

    @task(1)
    @tag("metrics")
    def metrics(self):
        self.client.get("/api/dfsecure/metrics", name="/metrics")


class DFSecureReadUser(HttpUser):
    """Simulates read-heavy users browsing role catalog, scans, audit trail."""

    weight = 5
    wait_time = between(1, 3)

    @task(5)
    @tag("roles")
    def list_roles(self):
        skip = random.choice([0, 20, 40, 60])
        self.client.get(
            f"/api/dfsecure/roles?skip={skip}&limit=20",
            headers=AUTH_HEADERS,
            name="/roles (paginated)",
        )

    @task(3)
    @tag("roles")
    def search_roles(self):
        term = random.choice(["AP", "GL", "PO", "AR", "FA", "INV", "manager", "clerk"])
        self.client.get(
            f"/api/dfsecure/roles/search?q={term}&limit=20",
            headers=AUTH_HEADERS,
            name="/roles/search",
        )

    @task(2)
    @tag("audit")
    def list_audit_logs(self):
        self.client.get(
            "/api/dfsecure/audit?limit=50",
            headers=AUTH_HEADERS,
            name="/audit",
        )

    @task(1)
    @tag("audit")
    def distinct_actions(self):
        self.client.get(
            "/api/dfsecure/audit/actions",
            headers=AUTH_HEADERS,
            name="/audit/actions",
        )

    @task(2)
    @tag("templates")
    def list_data_security_templates(self):
        self.client.get(
            "/api/dfsecure/data-security-templates",
            headers=AUTH_HEADERS,
            name="/data-security-templates",
        )

    @task(1)
    @tag("templates")
    def list_security_contexts(self):
        self.client.get(
            "/api/dfsecure/data-security-templates/contexts",
            headers=AUTH_HEADERS,
            name="/data-security-templates/contexts",
        )

    @task(2)
    @tag("connections")
    def list_connections(self):
        self.client.get(
            "/api/dfsecure/connections",
            headers=AUTH_HEADERS,
            name="/connections",
        )

    @task(1)
    @tag("sod")
    def list_sod_rules(self):
        self.client.get(
            "/api/dfsecure/sod/rules?limit=50",
            headers=AUTH_HEADERS,
            name="/sod/rules",
        )

    @task(1)
    @tag("profiles")
    def list_role_profiles(self):
        self.client.get(
            "/api/dfsecure/role-profiles",
            headers=AUTH_HEADERS,
            name="/role-profiles",
        )

    @task(1)
    @tag("requirements")
    def list_requirements(self):
        self.client.get(
            "/api/dfsecure/requirements?limit=50",
            headers=AUTH_HEADERS,
            name="/requirements",
        )


class DFSecureWriteUser(HttpUser):
    """Simulates write operations — scans, bulk ops, approvals."""

    weight = 1
    wait_time = between(3, 8)

    @task(2)
    @tag("bulk")
    def list_bulk_operations(self):
        self.client.get(
            "/api/dfsecure/bulk-operations?limit=20",
            headers=AUTH_HEADERS,
            name="/bulk-operations",
        )

    @task(1)
    @tag("bulk")
    def download_template(self):
        self.client.get(
            "/api/dfsecure/bulk-operations/template",
            name="/bulk-operations/template",
        )

    @task(1)
    @tag("approvals")
    def list_approvals(self):
        self.client.get(
            "/api/dfsecure/approvals?limit=20",
            headers=AUTH_HEADERS,
            name="/approvals",
        )

    @task(1)
    @tag("reviews")
    def list_access_reviews(self):
        self.client.get(
            "/api/dfsecure/access-reviews",
            headers=AUTH_HEADERS,
            name="/access-reviews",
        )

    @task(1)
    @tag("scans")
    def list_scans(self):
        self.client.get(
            "/api/dfsecure/scans?limit=20",
            headers=AUTH_HEADERS,
            name="/scans",
        )
