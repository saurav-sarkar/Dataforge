"""
Week 15 Tests — Admin Dashboard, Table Access Rules, Data Masking
"""
from unittest.mock import patch, MagicMock
import pytest


# ═══════════════════════════════════════════════════════════════════════════════
# Test Table Name Extraction from SQL
# ═══════════════════════════════════════════════════════════════════════════════

class TestExtractTables:
    """Tests for SQL table name extraction utility."""

    def test_simple_select(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables("SELECT * FROM employees")
        assert "EMPLOYEES" in tables

    def test_schema_qualified(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables("SELECT * FROM hr.employees")
        assert "EMPLOYEES" in tables
        assert "HR.EMPLOYEES" not in tables

    def test_multiple_tables_join(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables(
            "SELECT e.name, d.dept_name FROM employees e "
            "JOIN departments d ON e.dept_id = d.id"
        )
        assert "EMPLOYEES" in tables
        assert "DEPARTMENTS" in tables

    def test_comma_separated_tables(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables("SELECT * FROM t1, t2, t3 WHERE t1.id = t2.id")
        assert "T1" in tables
        assert "T2" in tables
        assert "T3" in tables

    def test_subquery_tables(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables(
            "SELECT * FROM employees WHERE dept_id IN (SELECT id FROM departments)"
        )
        assert "EMPLOYEES" in tables
        assert "DEPARTMENTS" in tables

    def test_excludes_dual(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables("SELECT 1 FROM DUAL")
        assert "DUAL" not in tables

    def test_with_comments(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables("SELECT * /* comment */ FROM employees -- line comment")
        assert "EMPLOYEES" in tables

    def test_empty_sql(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables("")
        assert tables == set()

    def test_left_join(self):
        from src.services.table_access_service import extract_tables
        tables = extract_tables(
            "SELECT * FROM per_all_people_f p "
            "LEFT JOIN per_all_assignments_m a ON p.person_id = a.person_id"
        )
        assert "PER_ALL_PEOPLE_F" in tables
        assert "PER_ALL_ASSIGNMENTS_M" in tables


# ═══════════════════════════════════════════════════════════════════════════════
# Test Pattern Matching
# ═══════════════════════════════════════════════════════════════════════════════

class TestPatternMatching:
    """Tests for SQL LIKE pattern matching."""

    def test_exact_match(self):
        from src.services.table_access_service import _match_pattern
        assert _match_pattern("EMPLOYEES", "EMPLOYEES") is True

    def test_percent_wildcard(self):
        from src.services.table_access_service import _match_pattern
        assert _match_pattern("PER_ALL_PEOPLE_F", "PER_%") is True
        assert _match_pattern("EMPLOYEES", "PER_%") is False

    def test_underscore_wildcard(self):
        from src.services.table_access_service import _match_pattern
        assert _match_pattern("T1", "T_") is True
        assert _match_pattern("T12", "T_") is False

    def test_case_insensitive(self):
        from src.services.table_access_service import _match_pattern
        assert _match_pattern("employees", "EMPLOYEES") is True
        assert _match_pattern("EMPLOYEES", "employees") is True


# ═══════════════════════════════════════════════════════════════════════════════
# Test Table Access Service — Validation Logic
# ═══════════════════════════════════════════════════════════════════════════════

class TestTableAccessValidation:
    """Tests for table access rule validation."""

    def _make_rule(self, **kwargs):
        rule = MagicMock()
        rule.id = kwargs.get("id", "rule-1")
        rule.connection_id = kwargs.get("connection_id", None)
        rule.table_pattern = kwargs.get("table_pattern", "%")
        rule.list_type = kwargs.get("list_type", "block")
        rule.is_active = kwargs.get("is_active", True)
        rule.priority = kwargs.get("priority", 0)
        rule.created_at = None
        return rule

    def test_no_rules_allows_all(self):
        from src.services.table_access_service import TableAccessService
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = []
        svc = TableAccessService(mock_db)
        result = svc.validate_sql("conn-1", "SELECT * FROM employees")
        assert result.allowed is True

    def test_block_rule_blocks_table(self):
        from src.services.table_access_service import TableAccessService
        block_rule = self._make_rule(table_pattern="EMPLOYEES", list_type="block")
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [block_rule]
        svc = TableAccessService(mock_db)
        result = svc.validate_sql("conn-1", "SELECT * FROM employees")
        assert result.allowed is False
        assert "EMPLOYEES" in result.blocked_tables

    def test_allow_rule_requires_match(self):
        from src.services.table_access_service import TableAccessService
        allow_rule = self._make_rule(table_pattern="PER_%", list_type="allow")
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [allow_rule]
        svc = TableAccessService(mock_db)
        result = svc.validate_sql("conn-1", "SELECT * FROM employees")
        assert result.allowed is False
        assert "EMPLOYEES" in result.blocked_tables

    def test_allow_rule_passes_matching(self):
        from src.services.table_access_service import TableAccessService
        allow_rule = self._make_rule(table_pattern="PER_%", list_type="allow")
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [allow_rule]
        svc = TableAccessService(mock_db)
        result = svc.validate_sql("conn-1", "SELECT * FROM per_all_people_f")
        assert result.allowed is True

    def test_wildcard_block_all(self):
        from src.services.table_access_service import TableAccessService
        block_all = self._make_rule(table_pattern="%", list_type="block")
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [block_all]
        svc = TableAccessService(mock_db)
        result = svc.validate_sql("conn-1", "SELECT * FROM any_table")
        assert result.allowed is False

    def test_priority_override_allow_over_block(self):
        from src.services.table_access_service import TableAccessService
        block_rule = self._make_rule(table_pattern="%", list_type="block", priority=10)
        allow_rule = self._make_rule(table_pattern="EMPLOYEES", list_type="allow", priority=20)
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [
            allow_rule, block_rule,
        ]
        svc = TableAccessService(mock_db)
        result = svc.validate_sql("conn-1", "SELECT * FROM employees")
        assert result.allowed is True

    def test_no_tables_in_sql_allows(self):
        from src.services.table_access_service import TableAccessService
        mock_db = MagicMock()
        svc = TableAccessService(mock_db)
        result = svc.validate_sql("conn-1", "SELECT 1 FROM DUAL")
        assert result.allowed is True


# ═══════════════════════════════════════════════════════════════════════════════
# Test Data Masking
# ═══════════════════════════════════════════════════════════════════════════════

class TestDataMaskingFunctions:
    """Test individual masking functions."""

    def test_full_mask(self):
        from src.services.data_masking_service import _mask_value
        assert _mask_value("John Doe", "full", {}) == "***"

    def test_full_mask_none(self):
        from src.services.data_masking_service import _mask_value
        assert _mask_value(None, "full", {}) is None

    def test_partial_mask_default(self):
        from src.services.data_masking_service import _mask_value
        result = _mask_value("1234567890", "partial", {"show_first": 3, "show_last": 2})
        assert result.startswith("123")
        assert result.endswith("90")
        assert "*" in result

    def test_partial_mask_too_short(self):
        from src.services.data_masking_service import _mask_value
        result = _mask_value("AB", "partial", {"show_first": 3, "show_last": 2})
        assert result == "***"

    def test_hash_mask(self):
        from src.services.data_masking_service import _mask_value
        result = _mask_value("test@email.com", "hash", {})
        assert len(result) == 12  # truncated SHA-256

    def test_hash_mask_deterministic(self):
        from src.services.data_masking_service import _mask_value
        r1 = _mask_value("same_value", "hash", {})
        r2 = _mask_value("same_value", "hash", {})
        assert r1 == r2

    def test_null_mask(self):
        from src.services.data_masking_service import _mask_value
        assert _mask_value("anything", "null", {}) is None

    def test_redact_mask(self):
        from src.services.data_masking_service import _mask_value
        assert _mask_value("secret", "redact", {}) == "[REDACTED]"

    def test_redact_mask_custom(self):
        from src.services.data_masking_service import _mask_value
        assert _mask_value("secret", "redact", {"replacement": "HIDDEN"}) == "HIDDEN"

    def test_unknown_type_defaults_full(self):
        from src.services.data_masking_service import _mask_value
        assert _mask_value("test", "unknown", {}) == "***"


class TestDataMaskingApply:
    """Test the apply_masking engine."""

    def _make_rule(self, **kwargs):
        rule = MagicMock()
        rule.connection_id = kwargs.get("connection_id", None)
        rule.table_pattern = kwargs.get("table_pattern", "%")
        rule.column_pattern = kwargs.get("column_pattern", "%")
        rule.masking_type = kwargs.get("masking_type", "full")
        rule.masking_config = kwargs.get("masking_config", {})
        rule.is_active = True
        rule.priority = kwargs.get("priority", 0)
        return rule

    def test_no_rules_returns_unchanged(self):
        from src.services.data_masking_service import DataMaskingService
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = []
        svc = DataMaskingService(mock_db)
        rows = [["John", "Smith"], ["Jane", "Doe"]]
        result = svc.apply_masking("conn-1", "SELECT name, surname FROM employees", ["NAME", "SURNAME"], rows)
        assert result == rows

    def test_mask_specific_column(self):
        from src.services.data_masking_service import DataMaskingService
        rule = self._make_rule(table_pattern="EMPLOYEES", column_pattern="SSN", masking_type="full")
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [rule]
        svc = DataMaskingService(mock_db)
        rows = [["John", "123-45-6789"], ["Jane", "987-65-4321"]]
        result = svc.apply_masking("conn-1", "SELECT name, ssn FROM employees", ["NAME", "SSN"], rows)
        assert result[0][0] == "John"  # name not masked
        assert result[0][1] == "***"   # SSN masked
        assert result[1][1] == "***"

    def test_mask_with_wildcard_column(self):
        from src.services.data_masking_service import DataMaskingService
        rule = self._make_rule(table_pattern="%", column_pattern="%EMAIL%", masking_type="hash")
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [rule]
        svc = DataMaskingService(mock_db)
        rows = [["John", "john@test.com"]]
        result = svc.apply_masking("conn-1", "SELECT name, email_address FROM employees", ["NAME", "EMAIL_ADDRESS"], rows)
        assert result[0][0] == "John"
        assert result[0][1] != "john@test.com"
        assert len(result[0][1]) == 12  # SHA hash


# ═══════════════════════════════════════════════════════════════════════════════
# Test Admin Dashboard Service
# ═══════════════════════════════════════════════════════════════════════════════

class TestAdminDashboard:
    """Tests for admin dashboard analytics."""

    def test_empty_analytics(self):
        from src.services.admin_dashboard_service import AdminDashboardService
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.count.return_value = 0
        svc = AdminDashboardService(mock_db)
        result = svc.get_query_analytics(7)
        assert result.total_queries == 0
        assert result.error_rate == 0.0

    def test_connection_health_empty(self):
        from src.services.admin_dashboard_service import AdminDashboardService
        mock_db = MagicMock()
        mock_db.query.return_value.all.return_value = []
        svc = AdminDashboardService(mock_db)
        result = svc.get_connection_health()
        assert result.total_connections == 0
        assert result.active == 0

    def test_connection_health_counts(self):
        from src.services.admin_dashboard_service import AdminDashboardService
        conn1 = MagicMock()
        conn1.id = "c1"
        conn1.name = "DEV"
        conn1.environment = "DEV"
        conn1.is_active = True
        conn1.bip_setup_status = "available"
        conn1.last_test_status = "success"
        conn1.last_tested_at = None

        conn2 = MagicMock()
        conn2.id = "c2"
        conn2.name = "TEST"
        conn2.environment = "TEST"
        conn2.is_active = False
        conn2.bip_setup_status = None
        conn2.last_test_status = None
        conn2.last_tested_at = None

        mock_db = MagicMock()
        mock_db.query.return_value.all.return_value = [conn1, conn2]
        svc = AdminDashboardService(mock_db)
        result = svc.get_connection_health()
        assert result.total_connections == 2
        assert result.active == 1
        assert result.inactive == 1
        assert result.bip_available == 1

    def test_rate_limit_status(self):
        from src.services.admin_dashboard_service import AdminDashboardService
        mock_db = MagicMock()
        with patch("src.core.config.settings") as mock_settings:
            mock_settings.RATE_LIMIT_PER_MINUTE = 100
            svc = AdminDashboardService(mock_db)
            result = svc.get_rate_limit_status()
            assert result.limit_per_minute == 100

    def test_dashboard_returns_all_sections(self):
        from src.services.admin_dashboard_service import AdminDashboardService
        mock_db = MagicMock()
        mock_db.query.return_value.filter.return_value.count.return_value = 0
        mock_db.query.return_value.all.return_value = []
        with patch("src.core.config.settings") as mock_settings:
            mock_settings.RATE_LIMIT_PER_MINUTE = 60
            svc = AdminDashboardService(mock_db)
            result = svc.get_dashboard(7)
            assert result.query_analytics is not None
            assert result.connection_health is not None
            assert result.rate_limit_status is not None


# ═══════════════════════════════════════════════════════════════════════════════
# Test Table Access CRUD
# ═══════════════════════════════════════════════════════════════════════════════

class TestTableAccessCRUD:
    """Tests for table access rule CRUD operations."""

    def test_create_rule(self):
        from src.services.table_access_service import TableAccessService
        from src.schemas.table_access_rule import TableAccessRuleCreate
        mock_db = MagicMock()
        svc = TableAccessService(mock_db)
        data = TableAccessRuleCreate(
            table_pattern="HR_%",
            list_type="block",
            reason="Sensitive HR tables",
            priority=10,
        )
        result = svc.create(data, "user-1")
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        assert result.table_pattern == "HR_%"
        assert result.list_type == "block"
        assert result.created_by == "user-1"

    def test_delete_rule_not_found(self):
        from src.services.table_access_service import TableAccessService
        mock_db = MagicMock()
        mock_db.query.return_value.filter_by.return_value.first.return_value = None
        svc = TableAccessService(mock_db)
        assert svc.delete("nonexistent") is False

    def test_delete_rule_success(self):
        from src.services.table_access_service import TableAccessService
        mock_rule = MagicMock()
        mock_db = MagicMock()
        mock_db.query.return_value.filter_by.return_value.first.return_value = mock_rule
        svc = TableAccessService(mock_db)
        assert svc.delete("rule-1") is True
        mock_db.delete.assert_called_once_with(mock_rule)

    def test_update_rule_not_found(self):
        from src.services.table_access_service import TableAccessService
        from src.schemas.table_access_rule import TableAccessRuleUpdate
        mock_db = MagicMock()
        mock_db.query.return_value.filter_by.return_value.first.return_value = None
        svc = TableAccessService(mock_db)
        result = svc.update("nonexistent", TableAccessRuleUpdate(priority=5), "user-1")
        assert result is None


# ═══════════════════════════════════════════════════════════════════════════════
# Test Data Masking CRUD
# ═══════════════════════════════════════════════════════════════════════════════

class TestDataMaskingCRUD:
    """Tests for data masking rule CRUD operations."""

    def test_create_rule(self):
        from src.services.data_masking_service import DataMaskingService
        from src.schemas.data_masking_rule import DataMaskingRuleCreate
        mock_db = MagicMock()
        svc = DataMaskingService(mock_db)
        data = DataMaskingRuleCreate(
            table_pattern="PER_%",
            column_pattern="%SSN%",
            masking_type="full",
            reason="PII",
        )
        result = svc.create(data, "user-1")
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        assert result.table_pattern == "PER_%"
        assert result.masking_type == "full"

    def test_delete_rule_not_found(self):
        from src.services.data_masking_service import DataMaskingService
        mock_db = MagicMock()
        mock_db.query.return_value.filter_by.return_value.first.return_value = None
        svc = DataMaskingService(mock_db)
        assert svc.delete("nonexistent") is False

    def test_update_rule(self):
        from src.services.data_masking_service import DataMaskingService
        from src.schemas.data_masking_rule import DataMaskingRuleUpdate
        mock_rule = MagicMock()
        mock_db = MagicMock()
        mock_db.query.return_value.filter_by.return_value.first.return_value = mock_rule
        svc = DataMaskingService(mock_db)
        data = DataMaskingRuleUpdate(masking_type="hash", priority=50)
        result = svc.update("rule-1", data, "user-1")
        assert result is not None
        assert mock_rule.updated_by == "user-1"


# ═══════════════════════════════════════════════════════════════════════════════
# Test QueryService Integration
# ═══════════════════════════════════════════════════════════════════════════════

class TestQueryServiceIntegration:
    """Tests for table access + data masking integration in query pipeline."""

    def test_blocked_table_returns_403(self):
        """Verify that QueryService.execute raises 403 for blocked tables."""
        from src.services.query_service import QueryService
        from src.schemas.query import QueryExecuteRequest
        from fastapi import HTTPException

        mock_db = MagicMock()
        svc = QueryService(mock_db)

        req = QueryExecuteRequest(connection_id="conn-1", sql="SELECT * FROM blocked_table")

        # Mock DML guard pass
        with patch("src.services.query_service.validate_sql"):
            # Mock table access returns blocked
            with patch("src.services.query_service.TableAccessService") as MockTAS:
                mock_access = MagicMock()
                mock_access.allowed = False
                mock_access.blocked_tables = ["BLOCKED_TABLE"]
                MockTAS.return_value.validate_sql.return_value = mock_access

                with pytest.raises(HTTPException) as exc_info:
                    svc.execute(req, "user-1")
                assert exc_info.value.status_code == 403
                assert "BLOCKED_TABLE" in str(exc_info.value.detail)


# ═══════════════════════════════════════════════════════════════════════════════
# Test Schema Validation
# ═══════════════════════════════════════════════════════════════════════════════

class TestSchemaValidation:
    """Tests for Pydantic schema validation."""

    def test_table_access_rule_create_valid(self):
        from src.schemas.table_access_rule import TableAccessRuleCreate
        rule = TableAccessRuleCreate(table_pattern="HR_%", list_type="block")
        assert rule.list_type == "block"
        assert rule.is_active is True
        assert rule.priority == 0

    def test_table_access_rule_create_invalid_type(self):
        from src.schemas.table_access_rule import TableAccessRuleCreate
        with pytest.raises(Exception):
            TableAccessRuleCreate(table_pattern="HR_%", list_type="invalid")

    def test_data_masking_rule_create_valid(self):
        from src.schemas.data_masking_rule import DataMaskingRuleCreate
        rule = DataMaskingRuleCreate(
            table_pattern="%",
            column_pattern="%SSN%",
            masking_type="partial",
            masking_config={"show_first": 3, "show_last": 2},
        )
        assert rule.masking_type == "partial"
        assert rule.masking_config["show_first"] == 3

    def test_data_masking_rule_create_invalid_type(self):
        from src.schemas.data_masking_rule import DataMaskingRuleCreate
        with pytest.raises(Exception):
            DataMaskingRuleCreate(
                table_pattern="%",
                column_pattern="%",
                masking_type="invalid_type",
            )

    def test_admin_dashboard_schema(self):
        from src.schemas.admin import AdminDashboardResponse, QueryAnalytics, ConnectionHealthOverview, RateLimitStatus
        dashboard = AdminDashboardResponse(
            query_analytics=QueryAnalytics(),
            connection_health=ConnectionHealthOverview(),
            rate_limit_status=RateLimitStatus(),
        )
        assert dashboard.query_analytics.total_queries == 0
        assert dashboard.connection_health.total_connections == 0
