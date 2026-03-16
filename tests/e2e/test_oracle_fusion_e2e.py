"""
Oracle Fusion Endpoints — End-to-End Tests

Tests the complete Oracle Fusion endpoint lifecycle against a running Docker stack:
  1. Create endpoint configuration (REST + SOAP)
  2. List / filter / get by ID and code
  3. Update endpoint configuration
  4. Get hierarchical summary by project
  5. Validate endpoint configuration
  6. Delete endpoint
  7. Edge cases (404, 422, duplicates)

Requires:
  docker compose up -d
"""
import os
import time
from uuid import uuid4

import pytest
import requests


# ============================================================================
# Helpers
# ============================================================================

def _endpoints_url(api_base):
    return f"{api_base}/oracle-fusion/endpoints"


def _make_endpoint_body(
    project_id, erp_system_id, erp_module_id, entity_type_id,
    endpoint_code=None, protocol="REST", **overrides
):
    """Build a valid OracleFusionEndpointCreate payload."""
    if endpoint_code is None:
        endpoint_code = f"E2E_EP_{uuid4().hex[:8]}"

    body = {
        "endpoint_code": endpoint_code,
        "endpoint_name": f"E2E Endpoint {endpoint_code}",
        "description": "Auto-created by E2E test",
        "project_id": project_id,
        "erp_system_id": erp_system_id,
        "erp_module_id": erp_module_id,
        "entity_type_id": entity_type_id,
        "protocol": protocol,
        "clientdata_table_name": "e2e_test_suppliers",
        "clientdata_schema_name": "public",
        "field_mappings": {
            "source_col_1": "TargetField1",
            "source_col_2": "TargetField2",
        },
        "batch_size": 50,
        "max_parallel_threads": 3,
        "retry_count": 2,
        "retry_delay_seconds": 5,
        "timeout_seconds": 120,
        "is_active": True,
        "is_test_mode": True,
    }
    if protocol == "REST":
        body.update({
            "rest_endpoint_url": "https://oracle.example.com/fscmRestApi/resources/suppliers",
            "rest_method": "POST",
        })
    elif protocol == "SOAP":
        body.update({
            "soap_service_url": "https://oracle.example.com/services/SupplierService",
            "soap_operation": "importSuppliers",
            "soap_namespace": "http://xmlns.oracle.com/apps/fin/suppliers",
        })
    body.update(overrides)
    return body


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def scaffold(oracle_test_scaffold):
    """Alias for oracle_test_scaffold — shorter name for readability."""
    return oracle_test_scaffold


@pytest.fixture
def created_endpoint(api_base, auth_headers, scaffold):
    """Create a REST endpoint and return its response data."""
    body = _make_endpoint_body(
        project_id=scaffold["project"]["id"],
        erp_system_id=scaffold["erp_system"]["id"],
        erp_module_id=scaffold["module"]["id"],
        entity_type_id=scaffold["entity_type"]["id"],
    )
    resp = requests.post(
        _endpoints_url(api_base),
        json=body,
        headers=auth_headers,
    )
    resp.raise_for_status()
    return resp.json()


# ============================================================================
# Tests — CRUD Workflow
# ============================================================================

class TestOracleFusionEndpointCRUD:
    """Full CRUD lifecycle for Oracle Fusion endpoints."""

    # ------------------------------------------------------------------
    # CREATE
    # ------------------------------------------------------------------

    def test_create_rest_endpoint(self, api_base, auth_headers, scaffold):
        """POST /oracle-fusion/endpoints creates a REST endpoint."""
        body = _make_endpoint_body(
            project_id=scaffold["project"]["id"],
            erp_system_id=scaffold["erp_system"]["id"],
            erp_module_id=scaffold["module"]["id"],
            entity_type_id=scaffold["entity_type"]["id"],
            protocol="REST",
        )
        resp = requests.post(
            _endpoints_url(api_base),
            json=body,
            headers=auth_headers,
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        data = resp.json()

        assert data["id"], "Endpoint must have an ID"
        assert data["endpoint_code"] == body["endpoint_code"]
        assert data["protocol"] == "REST"
        assert data["rest_endpoint_url"] == body["rest_endpoint_url"]
        assert data["rest_method"] == "POST"
        assert data["is_active"] is True
        assert data["is_test_mode"] is True

    def test_create_soap_endpoint(self, api_base, auth_headers, scaffold):
        """POST /oracle-fusion/endpoints creates a SOAP endpoint."""
        body = _make_endpoint_body(
            project_id=scaffold["project"]["id"],
            erp_system_id=scaffold["erp_system"]["id"],
            erp_module_id=scaffold["module"]["id"],
            entity_type_id=scaffold["entity_type"]["id"],
            protocol="SOAP",
        )
        resp = requests.post(
            _endpoints_url(api_base),
            json=body,
            headers=auth_headers,
        )
        assert resp.status_code == 201, f"Expected 201: {resp.text}"
        data = resp.json()

        assert data["protocol"] == "SOAP"
        assert data["soap_service_url"] == body["soap_service_url"]
        assert data["soap_operation"] == body["soap_operation"]
        assert data["soap_namespace"] == body["soap_namespace"]

    def test_create_endpoint_missing_required_fields(self, api_base, auth_headers):
        """POST with missing required fields returns 422."""
        resp = requests.post(
            _endpoints_url(api_base),
            json={"endpoint_code": "INCOMPLETE"},
            headers=auth_headers,
        )
        assert resp.status_code == 422

    # ------------------------------------------------------------------
    # READ — Get by ID
    # ------------------------------------------------------------------

    def test_get_endpoint_by_id(self, api_base, auth_headers, created_endpoint):
        """GET /oracle-fusion/endpoints/{id} returns the endpoint."""
        ep_id = created_endpoint["id"]
        resp = requests.get(
            f"{_endpoints_url(api_base)}/{ep_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == ep_id
        assert data["endpoint_code"] == created_endpoint["endpoint_code"]

    def test_get_endpoint_not_found(self, api_base, auth_headers):
        """GET /oracle-fusion/endpoints/{fake_id} returns 404."""
        fake_id = str(uuid4())
        resp = requests.get(
            f"{_endpoints_url(api_base)}/{fake_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 404

    # ------------------------------------------------------------------
    # READ — Get by code
    # ------------------------------------------------------------------

    def test_get_endpoint_by_code(self, api_base, auth_headers, created_endpoint):
        """GET /oracle-fusion/endpoints/code/{code} returns the endpoint."""
        code = created_endpoint["endpoint_code"]
        resp = requests.get(
            f"{_endpoints_url(api_base)}/code/{code}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["endpoint_code"] == code

    def test_get_endpoint_by_code_not_found(self, api_base, auth_headers):
        """GET /oracle-fusion/endpoints/code/{fake} returns 404."""
        resp = requests.get(
            f"{_endpoints_url(api_base)}/code/NONEXISTENT_CODE",
            headers=auth_headers,
        )
        assert resp.status_code == 404

    # ------------------------------------------------------------------
    # LIST + FILTERS
    # ------------------------------------------------------------------

    def test_list_endpoints(self, api_base, auth_headers, created_endpoint):
        """GET /oracle-fusion/endpoints returns a list including the created endpoint."""
        resp = requests.get(
            _endpoints_url(api_base),
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        ids = [ep["id"] for ep in data]
        assert created_endpoint["id"] in ids

    def test_list_endpoints_filter_by_project(
        self, api_base, auth_headers, scaffold, created_endpoint
    ):
        """GET with project_id filter returns only project's endpoints."""
        project_id = scaffold["project"]["id"]
        resp = requests.get(
            _endpoints_url(api_base),
            params={"project_id": project_id},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert all(
            ep["project_id"] == project_id or ep["project_id"] is None
            for ep in data
        )

    def test_list_endpoints_filter_by_protocol(
        self, api_base, auth_headers, created_endpoint
    ):
        """GET with protocol=REST filter returns only REST endpoints."""
        resp = requests.get(
            _endpoints_url(api_base),
            params={"protocol": "REST"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert all(ep["protocol"] == "REST" for ep in data)

    def test_list_endpoints_filter_by_active(
        self, api_base, auth_headers, created_endpoint
    ):
        """GET with is_active=true filter returns only active endpoints."""
        resp = requests.get(
            _endpoints_url(api_base),
            params={"is_active": True},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert all(ep["is_active"] is True for ep in data)

    def test_list_endpoints_pagination(self, api_base, auth_headers):
        """GET with skip/limit returns correct page size."""
        resp = requests.get(
            _endpoints_url(api_base),
            params={"skip": 0, "limit": 2},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) <= 2

    # ------------------------------------------------------------------
    # UPDATE
    # ------------------------------------------------------------------

    def test_update_endpoint(self, api_base, auth_headers, created_endpoint):
        """PUT /oracle-fusion/endpoints/{id} updates the endpoint."""
        ep_id = created_endpoint["id"]
        update_body = {
            "endpoint_name": "Updated E2E Endpoint Name",
            "batch_size": 200,
            "is_test_mode": False,
        }
        resp = requests.put(
            f"{_endpoints_url(api_base)}/{ep_id}",
            json=update_body,
            headers=auth_headers,
        )
        assert resp.status_code == 200, f"Expected 200: {resp.text}"
        data = resp.json()
        assert data["endpoint_name"] == "Updated E2E Endpoint Name"
        assert data["batch_size"] == 200
        assert data["is_test_mode"] is False

    def test_update_endpoint_not_found(self, api_base, auth_headers):
        """PUT with fake ID returns 404."""
        fake_id = str(uuid4())
        resp = requests.put(
            f"{_endpoints_url(api_base)}/{fake_id}",
            json={"endpoint_name": "Ghost"},
            headers=auth_headers,
        )
        assert resp.status_code == 404

    # ------------------------------------------------------------------
    # DELETE
    # ------------------------------------------------------------------

    def test_delete_endpoint(self, api_base, auth_headers, scaffold):
        """DELETE /oracle-fusion/endpoints/{id} removes the endpoint."""
        # Create one to delete
        body = _make_endpoint_body(
            project_id=scaffold["project"]["id"],
            erp_system_id=scaffold["erp_system"]["id"],
            erp_module_id=scaffold["module"]["id"],
            entity_type_id=scaffold["entity_type"]["id"],
        )
        create_resp = requests.post(
            _endpoints_url(api_base), json=body, headers=auth_headers,
        )
        create_resp.raise_for_status()
        ep_id = create_resp.json()["id"]

        # Delete it
        del_resp = requests.delete(
            f"{_endpoints_url(api_base)}/{ep_id}",
            headers=auth_headers,
        )
        assert del_resp.status_code == 204

        # Confirm it's gone
        get_resp = requests.get(
            f"{_endpoints_url(api_base)}/{ep_id}",
            headers=auth_headers,
        )
        assert get_resp.status_code == 404

    def test_delete_endpoint_not_found(self, api_base, auth_headers):
        """DELETE with fake ID returns 404."""
        fake_id = str(uuid4())
        resp = requests.delete(
            f"{_endpoints_url(api_base)}/{fake_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 404


# ============================================================================
# Tests — Endpoint Summary
# ============================================================================

class TestOracleFusionEndpointSummary:
    """Tests for the hierarchical endpoint summary API."""

    def test_endpoint_summary(self, api_base, auth_headers, scaffold, created_endpoint):
        """GET /oracle-fusion/endpoints/summary returns module/entity hierarchy."""
        project_id = scaffold["project"]["id"]
        resp = requests.get(
            f"{_endpoints_url(api_base)}/summary",
            params={"project_id": project_id},
            headers=auth_headers,
        )
        assert resp.status_code == 200, f"Expected 200: {resp.text}"
        data = resp.json()

        assert data["project_id"] == project_id
        assert "modules" in data
        assert "total_endpoints" in data
        assert data["total_endpoints"] >= 1

    def test_endpoint_summary_with_erp_system(
        self, api_base, auth_headers, scaffold, created_endpoint
    ):
        """GET /oracle-fusion/endpoints/summary with erp_system_id filter."""
        resp = requests.get(
            f"{_endpoints_url(api_base)}/summary",
            params={
                "project_id": scaffold["project"]["id"],
                "erp_system_id": scaffold["erp_system"]["id"],
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_endpoints"] >= 1

    def test_endpoint_summary_missing_project_returns_422(
        self, api_base, auth_headers
    ):
        """GET /oracle-fusion/endpoints/summary without project_id returns 422."""
        resp = requests.get(
            f"{_endpoints_url(api_base)}/summary",
            headers=auth_headers,
        )
        assert resp.status_code == 422


# ============================================================================
# Tests — Validation
# ============================================================================

class TestOracleFusionEndpointValidation:
    """Tests for endpoint validation API."""

    def test_validate_endpoint(self, api_base, auth_headers, created_endpoint):
        """POST /oracle-fusion/validate/endpoint/{id} returns validation result."""
        ep_id = created_endpoint["id"]
        resp = requests.post(
            f"{api_base}/oracle-fusion/validate/endpoint/{ep_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200, f"Expected 200: {resp.text}"
        data = resp.json()
        assert "is_valid" in data

    def test_validate_endpoint_not_found(self, api_base, auth_headers):
        """POST /oracle-fusion/validate/endpoint/{fake_id} returns 404."""
        fake_id = str(uuid4())
        resp = requests.post(
            f"{api_base}/oracle-fusion/validate/endpoint/{fake_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 404


# ============================================================================
# Tests — Health Check
# ============================================================================

class TestOracleFusionHealth:
    """Tests for Oracle Fusion health endpoint."""

    def test_health_check(self, api_base, auth_headers):
        """GET /oracle-fusion/health returns healthy status."""
        resp = requests.get(
            f"{api_base}/oracle-fusion/health",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["service"] == "Oracle Fusion Loader API"


# ============================================================================
# Tests — Full E2E Workflow
# ============================================================================

class TestOracleFusionEndToEndWorkflow:
    """
    Complete workflow:
      1. Create project
      2. Create ERP hierarchy (Supplier Master + Employee Master)
      3. Assign ERP to project
      4. Open Wave 1 and assign BUs (All OpCos, EP)
      5. Assign Entity Types to Wave 1 for BU (EP)
      6. Create endpoint
      7. Validate endpoint
      8. Update endpoint
      9. Upload Supplier Master source file
     10. Endpoint summary
     11. Delete endpoint
     12. Confirm deleted
    """

    def test_full_lifecycle(
        self, api_base, auth_headers,
        create_project, create_erp_system, create_erp_module,
        create_entity_type, assign_erp_to_project
    ):
        """Run the full E2E lifecycle."""
        print("\n" + "=" * 64)
        print("  DataForge AI — Oracle Fusion E2E Golden Path")
        print("=" * 64)

        # Step 1: Create Project
        project = create_project()
        assert project["id"]
        print(f"\nStep 1: Create Project ({project['project_name']})")

        # Step 2: Create ERP Hierarchy
        erp = create_erp_system(
            system_code=f"E2E_FLOW_{uuid4().hex[:6]}",
            vendor="Oracle",
        )
        module = create_erp_module(
            erp_system_id=erp["id"],
            module_code=f"E2E_M_{uuid4().hex[:6]}",
        )
        supplier_entity = create_entity_type(
            erp_module_id=module["id"],
            entity_code=f"SUPPLIER_{uuid4().hex[:6]}",
            entity_name="Supplier Master",
        )
        employee_entity = create_entity_type(
            erp_module_id=module["id"],
            entity_code=f"EMPLOYEE_{uuid4().hex[:6]}",
            entity_name="Employee Master",
        )
        print(f"Step 2: Create ERP Hierarchy (ERP: {erp['system_code']}, Module: {module['module_code']}, Entities: Supplier Master, Employee Master)")

        # Step 3: Assign ERP to Project
        assign_erp_to_project(project["id"], erp["id"])
        print(f"Step 3: Assign ERP to Project ({erp['system_code']} -> {project['project_name']})")

        # Step 4: Open Wave 1 and assign BUs (All OpCos, EP)
        wave_resp = requests.post(
            f"{api_base}/waves/",
            json={
                "wave_code": f"WAVE1_{uuid4().hex[:6]}",
                "wave_name": "Wave 1",
                "wave_number": 1,
                "project_id": project["id"],
                "description": "E2E Test Wave 1",
            },
            headers=auth_headers,
        )
        assert wave_resp.status_code == 201, f"Wave create failed: {wave_resp.text}"
        wave = wave_resp.json()

        opco_resp = requests.post(
            f"{api_base}/operating-companies/",
            json={
                "opco_code": f"EP_{uuid4().hex[:6]}",
                "opco_name": "EP",
                "short_name": "EP",
                "project_id": project["id"],
            },
            headers=auth_headers,
        )
        assert opco_resp.status_code == 201, f"OpCo create failed: {opco_resp.text}"
        opco = opco_resp.json()

        assign_opco_resp = requests.post(
            f"{api_base}/waves/{wave['id']}/opcos",
            json={
                "operating_company_id": opco["id"],
            },
            headers=auth_headers,
        )
        assert assign_opco_resp.status_code == 201, f"OpCo assign failed: {assign_opco_resp.text}"
        print(f"Step 4: Open Wave 1 and assign BUs (All OpCos, {opco['opco_name']})")

        # Step 5: Assign Entity Types to Wave 1 for BU (EP)
        assign_supplier_resp = requests.post(
            f"{api_base}/waves/{wave['id']}/entities",
            json={
                "entity_type_id": supplier_entity["id"],
                "operating_company_id": opco["id"],
            },
            headers=auth_headers,
        )
        assert assign_supplier_resp.status_code == 201, f"Supplier assign failed: {assign_supplier_resp.text}"
        print(f"Step 5: Assign Entity Types (Supplier Master) to {wave['wave_name']} for BU ({opco['opco_name']})")

        assign_employee_resp = requests.post(
            f"{api_base}/waves/{wave['id']}/entities",
            json={
                "entity_type_id": employee_entity["id"],
                "operating_company_id": opco["id"],
            },
            headers=auth_headers,
        )
        assert assign_employee_resp.status_code == 201, f"Employee assign failed: {assign_employee_resp.text}"
        print(f"Step 5: Assign Entity Types (Employee Master) to {wave['wave_name']} for BU ({opco['opco_name']})")

        # Step 6: Create Endpoint
        body = _make_endpoint_body(
            project_id=project["id"],
            erp_system_id=erp["id"],
            erp_module_id=module["id"],
            entity_type_id=supplier_entity["id"],
        )
        create_resp = requests.post(
            _endpoints_url(api_base), json=body, headers=auth_headers,
        )
        assert create_resp.status_code == 201
        ep = create_resp.json()
        print(f"Step 6: Create Endpoint ({ep['endpoint_code']}, protocol={ep['protocol']})")

        # Step 7: Validate Endpoint
        val_resp = requests.post(
            f"{api_base}/oracle-fusion/validate/endpoint/{ep['id']}",
            headers=auth_headers,
        )
        assert val_resp.status_code == 200
        print(f"Step 7: Validate Endpoint ({ep['endpoint_code']}, is_valid={val_resp.json().get('is_valid')})")

        # Step 8: Update Endpoint
        upd_resp = requests.put(
            f"{_endpoints_url(api_base)}/{ep['id']}",
            json={"endpoint_name": "Lifecycle Updated", "batch_size": 500},
            headers=auth_headers,
        )
        assert upd_resp.status_code == 200
        assert upd_resp.json()["batch_size"] == 500
        print(f"Step 8: Update Endpoint ({ep['endpoint_code']}, batch_size=500)")

        # Step 9: Upload Source File (Supplier Master)
        file_path = os.path.join(os.path.dirname(__file__), "..", "test_data", "SUPPLIER_Source_Data.xlsx")
        assert os.path.exists(file_path), f"Test file not found: {file_path}"

        with open(file_path, "rb") as f:
            upload_resp = requests.post(
                f"{api_base}/files/upload",
                files={
                    "file": (
                        "SUPPLIER_Source_Data.xlsx",
                        f,
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                },
                data={
                    "project_id": project["id"],
                    "wave_id": wave["id"],
                    "entity_type_id": supplier_entity["id"],
                    "operating_company_id": opco["id"],
                    "source_system": "Supplier Master",
                },
                headers={"Authorization": auth_headers["Authorization"]},
            )
        assert upload_resp.status_code in (201, 409), f"Expected 201 or 409: {upload_resp.text}"
        if upload_resp.status_code == 201:
            uploaded_file = upload_resp.json()
            assert uploaded_file["file_id"], "Uploaded file must have a file_id"
            assert uploaded_file["processing_status"] == "uploaded"
            print(f"Step 9: Upload Source File (SUPPLIER_Source_Data.xlsx, entity=Supplier Master, wave={wave['wave_name']}, BU={opco['opco_name']}, status=uploaded)")
        else:
            print(f"Step 9: Upload Source File (SUPPLIER_Source_Data.xlsx, entity=Supplier Master, status=409 duplicate — OK)")

        # Step 10: Endpoint Summary
        sum_resp = requests.get(
            f"{_endpoints_url(api_base)}/summary",
            params={"project_id": project["id"]},
            headers=auth_headers,
        )
        assert sum_resp.status_code == 200
        summary = sum_resp.json()
        assert summary["total_endpoints"] >= 1
        print(f"Step 10: Endpoint Summary (project={project['project_name']}, total_endpoints={summary['total_endpoints']})")

        # Step 11: Delete Endpoint
        del_resp = requests.delete(
            f"{_endpoints_url(api_base)}/{ep['id']}",
            headers=auth_headers,
        )
        assert del_resp.status_code == 204
        print(f"Step 11: Delete Endpoint ({ep['endpoint_code']})")

        # Step 12: Confirm Deleted
        get_resp = requests.get(
            f"{_endpoints_url(api_base)}/{ep['id']}",
            headers=auth_headers,
        )
        assert get_resp.status_code == 404
        print(f"Step 12: Confirm Deleted ({ep['endpoint_code']}, status=404)")

        print("\n" + "=" * 64)
        print("  Golden Path Test PASSED")
        print("=" * 64)
