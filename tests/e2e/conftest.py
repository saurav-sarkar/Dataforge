"""
E2E Test Fixtures
Shared fixtures for end-to-end tests against the running Docker stack.

Requires:
  - Docker stack running: docker compose up -d
  - API accessible at http://localhost:8000
"""
import os
import time
import pytest
import requests
from uuid import uuid4


# ============================================================================
# Configuration
# ============================================================================

API_BASE = os.getenv("E2E_API_BASE", "http://localhost:8000/api/v1")
ADMIN_USERNAME = os.getenv("E2E_ADMIN_USER", "Admin")
ADMIN_PASSWORD = os.getenv("E2E_ADMIN_PASS", "Admin")


# ============================================================================
# Health Check
# ============================================================================

@pytest.fixture(scope="session", autouse=True)
def check_api_health():
    """Verify the API is reachable before running any E2E tests."""
    health_url = API_BASE.replace("/api/v1", "/health")
    try:
        resp = requests.get(health_url, timeout=5)
        resp.raise_for_status()
    except Exception as exc:
        pytest.skip(
            f"API not reachable at {health_url}. "
            f"Start Docker stack first: docker compose up -d. "
            f"Error: {exc}"
        )


# ============================================================================
# E2E Data Cleanup (runs before any tests)
# ============================================================================

# Code prefixes used by E2E test factories and golden path test
_E2E_ENDPOINT_PREFIXES = ("E2E_EP_",)
_E2E_WAVE_PREFIXES = ("WAVE1_",)
_E2E_OPCO_PREFIXES = ("EP_",)
_E2E_PROJECT_PREFIXES = ("E2E_",)
_E2E_ENTITY_PREFIXES = ("SUPPLIER_", "EMPLOYEE_", "E2E_ENT_", "SUPPLIERS_")
_E2E_MODULE_PREFIXES = ("E2E_M_", "E2E_MOD_", "FIN_")
_E2E_ERP_PREFIXES = ("E2E_FLOW_", "E2E_ERP_", "OFCL_")


def _login():
    """Login and return auth headers."""
    resp = requests.post(
        f"{API_BASE}/users/login",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    resp.raise_for_status()
    token = resp.json()["token"]["access_token"]
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def _matches(value, prefixes):
    """Return True if value starts with any of the given prefixes."""
    return any(value.startswith(p) for p in prefixes)


def _get_list(url, headers, key_field=None, code_field=None, prefixes=None):
    """
    GET a list endpoint and optionally filter by code prefix.
    Handles both flat list and paginated {items: [...]} responses.
    """
    resp = requests.get(url, headers=headers, params={"limit": 500})
    if resp.status_code != 200:
        return []
    data = resp.json()
    items = data.get("items", data) if isinstance(data, dict) else data
    if not isinstance(items, list):
        return []
    if prefixes and code_field:
        items = [i for i in items if _matches(i.get(code_field, ""), prefixes)]
    return items


@pytest.fixture(scope="session", autouse=True)
def cleanup_previous_e2e_data(check_api_health):
    """
    Clean up data left over from previous E2E test runs.

    Deletion order respects FK constraints (leaf → root):
      1. Oracle Fusion Endpoints
      2. Waves (cascades wave-opco / wave-entity assignments)
      3. Operating Companies
      4. Entity Types (E2E-created only, not seeded)
      5. ERP Modules
      6. ERP Systems
      7. Projects → initiate cancellation (24-hour governance workflow)

    Files are NOT deleted — the golden path continues after the test.
    """
    headers = _login()
    deleted = {"endpoints": 0, "waves": 0, "opcos": 0, "entity_types": 0,
               "erp_modules": 0, "erp_systems": 0, "projects_cancelled": 0}

    print("\n" + "-" * 64)
    print("  Cleanup — Removing previous E2E test data")
    print("-" * 64)

    # 1. Delete E2E endpoints
    items = _get_list(
        f"{API_BASE}/oracle-fusion/endpoints", headers,
        code_field="endpoint_code", prefixes=_E2E_ENDPOINT_PREFIXES,
    )
    for ep in items:
        r = requests.delete(f"{API_BASE}/oracle-fusion/endpoints/{ep['id']}", headers=headers)
        if r.status_code == 204:
            deleted["endpoints"] += 1
    if deleted["endpoints"]:
        print(f"  Deleted {deleted['endpoints']} endpoint(s)")

    # 2. Delete E2E waves (cascades assignments)
    items = _get_list(
        f"{API_BASE}/waves/", headers,
        code_field="wave_code", prefixes=_E2E_WAVE_PREFIXES,
    )
    for w in items:
        r = requests.delete(f"{API_BASE}/waves/{w['id']}", headers=headers)
        if r.status_code == 204:
            deleted["waves"] += 1
    if deleted["waves"]:
        print(f"  Deleted {deleted['waves']} wave(s)")

    # 3. Delete E2E operating companies
    items = _get_list(
        f"{API_BASE}/operating-companies/", headers,
        code_field="opco_code", prefixes=_E2E_OPCO_PREFIXES,
    )
    for opco in items:
        r = requests.delete(f"{API_BASE}/operating-companies/{opco['id']}", headers=headers)
        if r.status_code == 204:
            deleted["opcos"] += 1
    if deleted["opcos"]:
        print(f"  Deleted {deleted['opcos']} operating company(s)")

    # 4. Delete E2E entity types (NOT seeded ones)
    items = _get_list(
        f"{API_BASE}/entity-types/", headers,
        code_field="entity_code", prefixes=_E2E_ENTITY_PREFIXES,
    )
    for et in items:
        r = requests.delete(f"{API_BASE}/entity-types/{et['id']}", headers=headers)
        if r.status_code == 204:
            deleted["entity_types"] += 1
    if deleted["entity_types"]:
        print(f"  Deleted {deleted['entity_types']} entity type(s)")

    # 5. Delete E2E ERP modules
    items = _get_list(
        f"{API_BASE}/erp-modules/", headers,
        code_field="module_code", prefixes=_E2E_MODULE_PREFIXES,
    )
    for mod in items:
        r = requests.delete(f"{API_BASE}/erp-modules/{mod['id']}", headers=headers)
        if r.status_code == 204:
            deleted["erp_modules"] += 1
    if deleted["erp_modules"]:
        print(f"  Deleted {deleted['erp_modules']} ERP module(s)")

    # 6. Delete E2E ERP systems
    items = _get_list(
        f"{API_BASE}/erp-systems/", headers,
        code_field="system_code", prefixes=_E2E_ERP_PREFIXES,
    )
    for erp in items:
        r = requests.delete(f"{API_BASE}/erp-systems/{erp['id']}", headers=headers)
        if r.status_code == 204:
            deleted["erp_systems"] += 1
    if deleted["erp_systems"]:
        print(f"  Deleted {deleted['erp_systems']} ERP system(s)")

    # 7. Cancel E2E projects (initiate deletion — 24hr governance workflow)
    items = _get_list(
        f"{API_BASE}/projects/", headers,
        code_field="project_code", prefixes=_E2E_PROJECT_PREFIXES,
    )
    for proj in items:
        if proj.get("status") == "cancelled":
            continue  # Already cancelled
        r = requests.put(
            f"{API_BASE}/projects/{proj['id']}",
            json={
                "status": "cancelled",
                "cancellation_reason": "E2E cleanup — previous test run data",
            },
            headers=headers,
        )
        if r.status_code == 200:
            deleted["projects_cancelled"] += 1
    if deleted["projects_cancelled"]:
        print(f"  Cancelled {deleted['projects_cancelled']} project(s) (deletion initiated)")

    total = sum(deleted.values())
    if total == 0:
        print("  No previous E2E data found — clean slate")
    else:
        print(f"  Total: {total} item(s) cleaned up")
    print("-" * 64 + "\n")


# ============================================================================
# Authentication Fixtures
# ============================================================================

@pytest.fixture(scope="session")
def admin_session():
    """
    Login as Admin and return session info.

    Returns dict with keys: token, user_id, username, headers
    """
    resp = requests.post(
        f"{API_BASE}/users/login",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    resp.raise_for_status()
    data = resp.json()

    token = data["token"]["access_token"]
    user_id = data["user"]["id"]
    username = data["user"]["username"]

    return {
        "token": token,
        "user_id": user_id,
        "username": username,
        "headers": {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        "auth_header": {
            "Authorization": f"Bearer {token}",
        },
    }


# ============================================================================
# Convenience Accessors
# ============================================================================

@pytest.fixture(scope="session")
def api_base():
    """Return the API base URL."""
    return API_BASE


@pytest.fixture(scope="session")
def auth_headers(admin_session):
    """Return JSON headers with Bearer token."""
    return admin_session["headers"]


@pytest.fixture(scope="session")
def auth_header_only(admin_session):
    """Return Authorization header without Content-Type (for multipart uploads)."""
    return admin_session["auth_header"]


@pytest.fixture(scope="session")
def user_id(admin_session):
    """Return the logged-in user's UUID."""
    return admin_session["user_id"]


# ============================================================================
# Project Factory
# ============================================================================

@pytest.fixture
def create_project(api_base, auth_headers):
    """
    Factory fixture that creates a project and returns its data.

    Usage:
        project = create_project()
        project = create_project(code="MY_CODE", name="My Project")
    """

    def _create(code=None, name=None, **kwargs):
        if code is None:
            code = f"E2E_{int(time.time())}_{uuid4().hex[:6]}"
        if name is None:
            name = f"E2E Test Project {code}"

        body = {
            "project_code": code,
            "project_name": name,
            "description": "Auto-created by E2E test",
            "source_system": "E2E Test",
            "status": "draft",
            **kwargs,
        }
        resp = requests.post(
            f"{api_base}/projects/",
            json=body,
            headers=auth_headers,
        )
        resp.raise_for_status()
        return resp.json()

    return _create


# ============================================================================
# ERP System / Module / Entity Type Factories
# ============================================================================

@pytest.fixture
def create_erp_system(api_base, auth_headers):
    """
    Factory fixture that creates an ERP system and returns its data.

    Usage:
        erp = create_erp_system()
        erp = create_erp_system(system_code="SAP", system_name="SAP S/4HANA")
    """

    def _create(system_code=None, system_name=None, **kwargs):
        if system_code is None:
            system_code = f"E2E_ERP_{uuid4().hex[:6]}"
        if system_name is None:
            system_name = f"E2E ERP System {system_code}"

        body = {
            "system_code": system_code,
            "system_name": system_name,
            "vendor": kwargs.pop("vendor", "E2E Test Vendor"),
            "description": "Auto-created by E2E test",
            "supports_rest_api": True,
            **kwargs,
        }
        resp = requests.post(
            f"{api_base}/erp-systems/",
            json=body,
            headers=auth_headers,
        )
        resp.raise_for_status()
        return resp.json()

    return _create


@pytest.fixture
def create_erp_module(api_base, auth_headers):
    """
    Factory fixture that creates an ERP module.

    Usage:
        mod = create_erp_module(erp_system_id=erp["id"])
    """

    def _create(erp_system_id, module_code=None, module_name=None, **kwargs):
        if module_code is None:
            module_code = f"E2E_MOD_{uuid4().hex[:6]}"
        if module_name is None:
            module_name = f"E2E Module {module_code}"

        body = {
            "module_code": module_code,
            "module_name": module_name,
            "erp_system_id": erp_system_id,
            "description": "Auto-created by E2E test",
            **kwargs,
        }
        resp = requests.post(
            f"{api_base}/erp-modules/",
            json=body,
            headers=auth_headers,
        )
        resp.raise_for_status()
        return resp.json()

    return _create


@pytest.fixture
def create_entity_type(api_base, auth_headers):
    """
    Factory fixture that creates an entity type.

    Usage:
        et = create_entity_type(erp_module_id=mod["id"])
    """

    def _create(erp_module_id=None, entity_code=None, entity_name=None, **kwargs):
        if entity_code is None:
            entity_code = f"E2E_ENT_{uuid4().hex[:6]}"
        if entity_name is None:
            entity_name = f"E2E Entity {entity_code}"

        body = {
            "entity_code": entity_code,
            "entity_name": entity_name,
            "description": "Auto-created by E2E test",
            **kwargs,
        }
        if erp_module_id:
            body["erp_module_id"] = erp_module_id

        resp = requests.post(
            f"{api_base}/entity-types/",
            json=body,
            headers=auth_headers,
        )
        resp.raise_for_status()
        return resp.json()

    return _create


@pytest.fixture
def assign_erp_to_project(api_base, auth_headers):
    """
    Factory fixture that assigns an ERP system to a project.

    Usage:
        assign_erp_to_project(project_id, erp_system_id)
    """

    def _assign(project_id, erp_system_id, is_primary=True, **kwargs):
        body = {
            "erp_system_id": erp_system_id,
            "is_primary": is_primary,
            **kwargs,
        }
        resp = requests.post(
            f"{api_base}/projects/{project_id}/erp-systems",
            json=body,
            headers=auth_headers,
        )
        resp.raise_for_status()
        return resp.json()

    return _assign


@pytest.fixture
def oracle_test_scaffold(
    create_project, create_erp_system, create_erp_module,
    create_entity_type, assign_erp_to_project
):
    """
    Composite fixture that creates a full hierarchy for Oracle E2E tests:
    Project → ERP System → Module → Entity Type (+ assignment).

    Returns a dict with all created objects.
    """
    project = create_project()
    erp = create_erp_system(
        system_code=f"OFCL_{uuid4().hex[:6]}",
        system_name="Oracle Fusion Cloud (E2E)",
        vendor="Oracle",
    )
    module = create_erp_module(
        erp_system_id=erp["id"],
        module_code=f"FIN_{uuid4().hex[:6]}",
        module_name="Financials (E2E)",
    )
    entity = create_entity_type(
        erp_module_id=module["id"],
        entity_code=f"SUPPLIERS_{uuid4().hex[:6]}",
        entity_name="Suppliers (E2E)",
    )
    assign_erp_to_project(project["id"], erp["id"])

    return {
        "project": project,
        "erp_system": erp,
        "module": module,
        "entity_type": entity,
    }
