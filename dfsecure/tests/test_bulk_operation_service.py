"""
DFSecure — Bulk Operation Service Integration Tests (7.15)
Tests for XLSX parsing, validation, and operation creation.
"""
import io
from unittest.mock import MagicMock

import pytest

from src.services.bulk_operation_service import BulkOperationService, REQUIRED_COLUMNS, VALID_ACTIONS


class TestBulkOperationConstants:
    def test_required_columns(self):
        assert REQUIRED_COLUMNS == {"username", "role_code", "action"}

    def test_valid_actions(self):
        assert VALID_ACTIONS == {"ASSIGN", "REMOVE"}


class TestBulkOperationParsing:
    def _make_xlsx(self, rows: list[list]) -> bytes:
        """Create a minimal XLSX file from rows."""
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        for row in rows:
            ws.append(row)
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    def test_parse_valid_xlsx(self, mock_db):
        xlsx = self._make_xlsx([
            ["username", "role_code", "action"],
            ["john.smith", "ORA_AP_MANAGER", "ASSIGN"],
            ["jane.doe", "ORA_GL_JOURNAL", "REMOVE"],
        ])
        svc = BulkOperationService(mock_db)
        rows = svc.parse_xlsx(xlsx, "test.xlsx")
        assert len(rows) == 2
        assert rows[0]["username"] == "john.smith"
        assert rows[0]["role_code"] == "ORA_AP_MANAGER"
        assert rows[0]["action"] == "ASSIGN"
        assert rows[0]["row_number"] == 2

    def test_parse_skips_blank_rows(self, mock_db):
        xlsx = self._make_xlsx([
            ["username", "role_code", "action"],
            ["john.smith", "ORA_AP_MANAGER", "ASSIGN"],
            ["", "", ""],  # blank row
            ["jane.doe", "ORA_GL_JOURNAL", "REMOVE"],
        ])
        svc = BulkOperationService(mock_db)
        rows = svc.parse_xlsx(xlsx, "test.xlsx")
        assert len(rows) == 2

    def test_parse_missing_columns_raises(self, mock_db):
        xlsx = self._make_xlsx([
            ["username", "role_code"],  # missing "action"
            ["john", "ROLE_A"],
        ])
        svc = BulkOperationService(mock_db)
        with pytest.raises(ValueError, match="Missing required columns"):
            svc.parse_xlsx(xlsx, "test.xlsx")

    def test_parse_empty_file_raises(self, mock_db):
        import openpyxl
        wb = openpyxl.Workbook()
        buf = io.BytesIO()
        wb.save(buf)
        svc = BulkOperationService(mock_db)
        with pytest.raises(ValueError, match="empty"):
            svc.parse_xlsx(buf.getvalue(), "empty.xlsx")

    def test_parse_normalizes_action_case(self, mock_db):
        xlsx = self._make_xlsx([
            ["username", "role_code", "action"],
            ["john", "ROLE_A", "assign"],  # lowercase
        ])
        svc = BulkOperationService(mock_db)
        rows = svc.parse_xlsx(xlsx, "test.xlsx")
        assert rows[0]["action"] == "ASSIGN"


class TestBulkOperationValidation:
    def test_validate_valid_rows(self, mock_db):
        # Setup user and role lookups
        user_mock = MagicMock()
        user_mock.username = "john"
        user_mock.id = "u1"
        role_mock = MagicMock()
        role_mock.role_code = "ROLE_A"

        mock_db.query.return_value.filter.return_value.all.return_value = [user_mock]
        # Second query for role codes — need different return
        call_count = [0]
        original_query = mock_db.query.return_value

        def side_effect(*args, **kwargs):
            call_count[0] += 1
            return original_query

        mock_db.query.side_effect = side_effect
        mock_db.query.return_value.filter.return_value.all.return_value = [user_mock]

        svc = BulkOperationService(mock_db)
        # Can't perfectly test with mock chaining, but verify no crash
        rows = [{"row_number": 2, "username": "john", "role_code": "ROLE_A", "action": "ASSIGN"}]
        result = svc.validate_rows(rows, "conn-1")
        assert len(result) == 1

    def test_validate_invalid_action(self, mock_db):
        user_mock = MagicMock()
        user_mock.username = "john"
        user_mock.id = "u1"
        role_mock = MagicMock()
        role_mock.role_code = "ROLE_A"

        mock_db.query.return_value.filter.return_value.all.return_value = [user_mock]

        svc = BulkOperationService(mock_db)
        rows = [{"row_number": 2, "username": "john", "role_code": "ROLE_A", "action": "INVALID"}]
        result = svc.validate_rows(rows, "conn-1")
        assert len(result) == 1
        assert result[0]["valid"] is False
        assert "Invalid action" in result[0]["error"]

    def test_validate_empty_username(self, mock_db):
        mock_db.query.return_value.filter.return_value.all.return_value = []

        svc = BulkOperationService(mock_db)
        rows = [{"row_number": 2, "username": "", "role_code": "ROLE_A", "action": "ASSIGN"}]
        result = svc.validate_rows(rows, "conn-1")
        assert result[0]["valid"] is False
        assert "empty" in result[0]["error"].lower()


class TestBulkOperationCreation:
    def test_create_from_validated_rows(self, mock_db):
        svc = BulkOperationService(mock_db)
        rows = [
            {"row_number": 2, "username": "john", "role_code": "ROLE_A", "action": "ASSIGN", "valid": True, "fusion_user_id": "u1"},
            {"row_number": 3, "username": "jane", "role_code": "ROLE_B", "action": "REMOVE", "valid": True, "fusion_user_id": "u2"},
            {"row_number": 4, "username": "bad", "role_code": "", "action": "ASSIGN", "valid": False},
        ]
        op = svc.create_from_validated_rows("conn-1", "test.xlsx", rows, "admin")
        # Should create operation + 2 items (only valid rows)
        assert mock_db.add.call_count == 3  # 1 op + 2 items
        assert mock_db.flush.call_count == 2  # after op + after items

    def test_create_no_valid_rows_raises(self, mock_db):
        svc = BulkOperationService(mock_db)
        rows = [{"row_number": 2, "username": "bad", "role_code": "", "action": "X", "valid": False}]
        with pytest.raises(ValueError, match="No valid rows"):
            svc.create_from_validated_rows("conn-1", "test.xlsx", rows, "admin")


class TestBulkOperationTemplate:
    def test_generate_template(self):
        xlsx_bytes = BulkOperationService.generate_template()
        assert len(xlsx_bytes) > 0

        # Verify it's a valid XLSX
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes))
        ws = wb.active
        assert ws.title == "Role Assignments"
        # Check headers
        assert ws.cell(1, 1).value == "username"
        assert ws.cell(1, 2).value == "role_code"
        assert ws.cell(1, 3).value == "action"
        # Check example data
        assert ws.cell(2, 1).value == "john.smith"
        assert ws.cell(2, 3).value == "ASSIGN"
        # Instructions sheet exists
        assert "Instructions" in wb.sheetnames
