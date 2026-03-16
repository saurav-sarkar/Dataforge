"""
Tests for DFMiner BIP CatalogService client (REST-based)
"""
import pytest
from unittest.mock import MagicMock, patch

from src.services.bip_catalog_service import (
    rest_object_exists,
    rest_create_folder,
    rest_create_object,
    auto_setup_bip,
    BIPCatalogError,
    XDM_TEMPLATE,
    XDO_TEMPLATE,
    REST_CATALOG_PATHS,
)


@pytest.fixture
def mock_response():
    """Create a mock HTTP response."""
    resp = MagicMock()
    resp.status_code = 200
    return resp


class TestObjectExists:
    """Tests for rest_object_exists REST operation."""

    @patch("src.services.bip_catalog_service._rest_request")
    def test_object_exists_true(self, mock_request):
        """Test detecting an existing object."""
        mock_request.return_value = {"objectExistReturn": "true"}

        result = rest_object_exists("https://pod.example.com", "Basic dXNlcjpwYXNz", "/Custom/DFMiner")
        assert result is True

    @patch("src.services.bip_catalog_service._rest_request")
    def test_object_exists_false(self, mock_request):
        """Test detecting a non-existing object."""
        mock_request.return_value = {"objectExistReturn": "false"}

        result = rest_object_exists("https://pod.example.com", "Basic dXNlcjpwYXNz", "/Custom/DFMiner")
        assert result is False

    @patch("src.services.bip_catalog_service._rest_request")
    def test_object_exists_returns_none(self, mock_request):
        """Test handling 404 response (returns None from _rest_request)."""
        mock_request.return_value = None

        result = rest_object_exists("https://pod.example.com", "Basic dXNlcjpwYXNz", "/Custom/DFMiner")
        assert result is False

    @patch("src.services.bip_catalog_service._rest_request")
    def test_object_exists_error(self, mock_request):
        """Test handling CatalogService error gracefully."""
        mock_request.side_effect = BIPCatalogError("Auth failed", status_code=401)

        # Should return False on error, not raise
        result = rest_object_exists("https://pod.example.com", "Basic bad", "/Custom/DFMiner")
        assert result is False


class TestCreateFolder:
    """Tests for rest_create_folder REST operation."""

    @patch("src.services.bip_catalog_service.rest_object_exists")
    def test_folder_already_exists(self, mock_exists):
        """Test skipping creation when folder already exists."""
        mock_exists.return_value = True

        result = rest_create_folder("https://pod.example.com", "Basic dXNlcjpwYXNz", "/Custom/DFMiner")
        assert result is True

    @patch("src.services.bip_catalog_service._rest_request")
    @patch("src.services.bip_catalog_service.rest_object_exists")
    def test_folder_creation(self, mock_exists, mock_request):
        """Test successful folder creation."""
        mock_exists.return_value = False
        mock_request.return_value = {"status": "success"}

        result = rest_create_folder("https://pod.example.com", "Basic dXNlcjpwYXNz", "/Custom/DFMiner")
        assert result is True


class TestCreateObject:
    """Tests for rest_create_object REST operation."""

    @patch("src.services.bip_catalog_service._rest_request")
    def test_create_xdm(self, mock_request):
        """Test creating a data model object."""
        mock_request.return_value = {"status": "success"}

        result = rest_create_object(
            "https://pod.example.com",
            "Basic dXNlcjpwYXNz",
            "/Custom/DFMiner/DFMiner_SQL.xdm",
            "xdm",
            "<xml>test</xml>",
        )
        assert result is True


class TestAutoSetupBip:
    """Tests for the auto_setup_bip orchestrator."""

    @patch("src.services.bip_catalog_service.rest_object_exists")
    def test_already_deployed(self, mock_exists):
        """Test skipping setup when report already exists."""
        mock_exists.return_value = True

        result = auto_setup_bip("https://pod.example.com", "Basic dXNlcjpwYXNz")
        assert result["success"] is True
        assert result["bip_status"] == "available"
        assert "already deployed" in result["message"]

    @patch("src.services.bip_catalog_service.rest_object_exists")
    @patch("src.services.bip_catalog_service.rest_create_folder")
    @patch("src.services.bip_catalog_service.rest_create_object")
    def test_full_setup(self, mock_create, mock_folder, mock_exists):
        """Test successful full BIP setup."""
        # First call: check if report exists → False
        # Second call (verify): check if report exists → True
        mock_exists.side_effect = [False, True]
        mock_folder.return_value = True
        mock_create.return_value = True

        result = auto_setup_bip("https://pod.example.com", "Basic dXNlcjpwYXNz")
        assert result["success"] is True
        assert result["bip_status"] == "available"
        assert result["report_path"] == "/Custom/DFMiner/DFMiner_SQL.xdo"
        assert result["data_source"] == "ApplicationDB_FSCM"

        # Should have created XDM and XDO
        assert mock_create.call_count == 2

    @patch("src.services.bip_catalog_service.rest_create_folder")
    @patch("src.services.bip_catalog_service.rest_object_exists")
    def test_folder_creation_fails(self, mock_exists, mock_folder):
        """Test handling folder creation failure."""
        mock_exists.return_value = False
        mock_folder.side_effect = BIPCatalogError("Permission denied")

        result = auto_setup_bip("https://pod.example.com", "Basic dXNlcjpwYXNz")
        assert result["success"] is False
        assert result["bip_status"] == "setup_failed"
        assert "Failed to create folder" in result["message"]

    @patch("src.services.bip_catalog_service.rest_object_exists")
    @patch("src.services.bip_catalog_service.rest_create_folder")
    @patch("src.services.bip_catalog_service.rest_create_object")
    def test_verification_fails(self, mock_create, mock_folder, mock_exists):
        """Test handling verification failure after deployment."""
        # First call: check if exists → False; second call: verify → False
        mock_exists.side_effect = [False, False]
        mock_folder.return_value = True
        mock_create.return_value = True

        result = auto_setup_bip("https://pod.example.com", "Basic dXNlcjpwYXNz")
        assert result["success"] is False
        assert result["bip_status"] == "setup_failed"

    @patch("src.services.bip_catalog_service.rest_object_exists")
    @patch("src.services.bip_catalog_service.rest_create_folder")
    @patch("src.services.bip_catalog_service.rest_create_object")
    @patch("src.services.bip_catalog_service.rest_delete_object")
    def test_force_redeploy(self, mock_delete, mock_create, mock_folder, mock_exists):
        """Test forced re-deployment when report already exists."""
        # force=True skips the initial check, verify at end → True
        mock_exists.return_value = True
        mock_folder.return_value = True
        mock_create.return_value = True
        mock_delete.return_value = True

        result = auto_setup_bip(
            "https://pod.example.com", "Basic dXNlcjpwYXNz", force=True
        )
        assert result["success"] is True
        assert result["bip_status"] == "available"
        # Should have created both XDM and XDO despite existing
        assert mock_create.call_count == 2

    @patch("src.services.bip_catalog_service.rest_object_exists")
    @patch("src.services.bip_catalog_service.rest_create_folder")
    @patch("src.services.bip_catalog_service.rest_create_object")
    def test_custom_data_source(self, mock_create, mock_folder, mock_exists):
        """Test setup with HCM data source."""
        # First: check exists → False; second: verify → True
        mock_exists.side_effect = [False, True]
        mock_folder.return_value = True
        mock_create.return_value = True

        result = auto_setup_bip(
            "https://pod.example.com",
            "Basic dXNlcjpwYXNz",
            data_source="ApplicationDB_HCM",
        )
        assert result["success"] is True
        assert result["data_source"] == "ApplicationDB_HCM"

        # Check that XDM was created with HCM data source
        xdm_call = mock_create.call_args_list[0]
        # rest_create_object(pod_url, auth_token, object_path, object_type, content)
        xdm_content = xdm_call[0][4] if len(xdm_call[0]) > 4 else xdm_call[1].get("content", "")
        assert "ApplicationDB_HCM" in xdm_content


class TestXDMTemplate:
    """Tests for the XDM template structure."""

    def test_xdm_has_sql_parameter(self):
        """Test that XDM template contains the p_sql parameter."""
        content = XDM_TEMPLATE.format(data_source="ApplicationDB_FSCM")
        assert "p_sql" in content

    def test_xdm_data_source_substitution(self):
        """Test data source substitution in XDM template."""
        for ds in ["ApplicationDB_FSCM", "ApplicationDB_HCM", "ApplicationDB_CRM"]:
            content = XDM_TEMPLATE.format(data_source=ds)
            assert ds in content

    def test_xdo_references_xdm(self):
        """Test that XDO template references the XDM data model."""
        assert "DFMiner_SQL.xdm" in XDO_TEMPLATE


class TestBIPCatalogError:
    """Tests for error handling."""

    def test_error_with_status_code(self):
        err = BIPCatalogError("Auth failed", status_code=401)
        assert str(err) == "Auth failed"
        assert err.status_code == 401

    def test_error_without_status_code(self):
        err = BIPCatalogError("Something went wrong")
        assert err.status_code is None

    def test_catalog_paths_defined(self):
        """Verify REST catalog paths are defined."""
        assert len(REST_CATALOG_PATHS) >= 1
        assert any("catalogservice" in p.lower() for p in REST_CATALOG_PATHS)
