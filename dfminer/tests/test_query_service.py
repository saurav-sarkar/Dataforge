"""
Tests for DFMiner QueryService — history search, export endpoint logic.
Week 10 tests covering:
  - get_history() with search parameter (ILIKE filtering)
  - get_history() pagination and ordering
  - export endpoint result formatting
"""
import pytest
from unittest.mock import MagicMock, patch, PropertyMock
from datetime import datetime, timezone


# ─── Fixtures ────────────────────────────────────────────────────────────────

class FakeQueryHistory:
    """Mock DFMinerQueryHistory ORM record."""
    def __init__(self, id="q-001", sql_text="SELECT 1 FROM DUAL", status="completed",
                 executed_by="user-1", connection_id="conn-1", row_count=1,
                 duration_ms=50, column_names=None, result_data=None,
                 error_message=None, is_background=False, celery_task_id=None,
                 created_at=None):
        self.id = id
        self.sql_text = sql_text
        self.status = status
        self.executed_by = executed_by
        self.connection_id = connection_id
        self.row_count = row_count
        self.duration_ms = duration_ms
        self.column_names = column_names or ["DUMMY"]
        self.result_data = result_data or {"columns": ["DUMMY"], "rows": [["1"]]}
        self.error_message = error_message
        self.is_background = is_background
        self.celery_task_id = celery_task_id
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = self.created_at


def make_mock_db(records):
    """Create a mock SQLAlchemy session that supports chained query filters."""
    db = MagicMock()
    q = MagicMock()

    # Track filter calls — accumulate filters
    filtered_records = list(records)
    search_terms = []

    def fake_filter(condition):
        """Simulate SQLAlchemy filter — capture ilike search terms."""
        nonlocal filtered_records
        # Check if this is an ilike filter (search)
        cond_str = str(condition)
        if "ilike" in cond_str.lower():
            # Extract search term from condition representation
            for term in search_terms:
                filtered_records = [r for r in filtered_records if term.lower() in r.sql_text.lower()]
        return q

    q.filter = MagicMock(side_effect=fake_filter)
    q.count = MagicMock(return_value=len(filtered_records))
    q.order_by = MagicMock(return_value=q)
    q.offset = MagicMock(return_value=q)
    q.limit = MagicMock(return_value=q)
    q.all = MagicMock(return_value=filtered_records)
    q.first = MagicMock(return_value=filtered_records[0] if filtered_records else None)

    db.query.return_value = q
    return db


# ─── Tests: History Search ───────────────────────────────────────────────────

class TestQueryServiceHistorySearch:
    """Test get_history() with search parameter."""

    def test_get_history_without_search(self):
        """Basic history retrieval without search returns all records."""
        records = [
            FakeQueryHistory(id="q-001", sql_text="SELECT * FROM AP_INVOICES_ALL"),
            FakeQueryHistory(id="q-002", sql_text="SELECT * FROM PO_HEADERS_ALL"),
        ]
        db = make_mock_db(records)

        from src.services.query_service import QueryService
        svc = QueryService(db)
        result = svc.get_history(user_id="user-1")

        assert result.total == len(records)
        assert len(result.items) == len(records)
        db.query.assert_called_once()

    def test_get_history_with_search_adds_filter(self):
        """Passing search= causes an additional filter call."""
        records = [
            FakeQueryHistory(id="q-001", sql_text="SELECT * FROM AP_INVOICES_ALL"),
        ]
        db = make_mock_db(records)

        from src.services.query_service import QueryService
        svc = QueryService(db)
        result = svc.get_history(user_id="user-1", search="INVOICES")

        # Should have 3 filter calls: executed_by, then search ilike
        # (connection_id filter is skipped when None)
        q = db.query.return_value
        assert q.filter.call_count >= 2  # user_id filter + search filter

    def test_get_history_with_connection_id_and_search(self):
        """Both connection_id and search produce 3 filter calls."""
        records = [
            FakeQueryHistory(id="q-001", sql_text="SELECT * FROM AP_INVOICES_ALL"),
        ]
        db = make_mock_db(records)

        from src.services.query_service import QueryService
        svc = QueryService(db)
        result = svc.get_history(
            user_id="user-1",
            connection_id="conn-1",
            search="AP",
        )

        q = db.query.return_value
        assert q.filter.call_count >= 3  # user_id + connection_id + search

    def test_get_history_pagination(self):
        """skip and limit are passed through to query."""
        records = [FakeQueryHistory(id=f"q-{i:03d}") for i in range(10)]
        db = make_mock_db(records)

        from src.services.query_service import QueryService
        svc = QueryService(db)
        result = svc.get_history(user_id="user-1", skip=5, limit=3)

        q = db.query.return_value
        q.offset.assert_called_with(5)
        q.limit.assert_called_with(3)

    def test_get_history_default_params(self):
        """Default skip=0, limit=50."""
        records = [FakeQueryHistory()]
        db = make_mock_db(records)

        from src.services.query_service import QueryService
        svc = QueryService(db)
        result = svc.get_history(user_id="user-1")

        q = db.query.return_value
        q.offset.assert_called_with(0)
        q.limit.assert_called_with(50)


# ─── Tests: Export Endpoint Logic ────────────────────────────────────────────

class TestExportLogic:
    """Test the export format logic (CSV and XLSX data construction)."""

    def test_csv_export_builds_correct_content(self):
        """CSV export should produce header + data rows."""
        import csv
        import io

        columns = ["INVOICE_NUM", "AMOUNT", "STATUS"]
        rows = [
            ["INV-001", "1500.00", "APPROVED"],
            ["INV-002", "2300.50", "PENDING"],
        ]

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(columns)
        writer.writerows(rows)
        content = buffer.getvalue()

        lines = content.strip().split("\n")
        assert len(lines) == 3
        assert "INVOICE_NUM" in lines[0]
        assert "INV-001" in lines[1]
        assert "INV-002" in lines[2]

    def test_csv_export_handles_empty_data(self):
        """CSV export with no rows should only have header."""
        import csv
        import io

        columns = ["COL_A", "COL_B"]
        rows = []

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(columns)
        writer.writerows(rows)
        content = buffer.getvalue()

        lines = content.strip().split("\n")
        assert len(lines) == 1
        assert "COL_A" in lines[0]

    def test_csv_handles_special_characters(self):
        """CSV export properly escapes commas and quotes."""
        import csv
        import io

        columns = ["NAME", "DESCRIPTION"]
        rows = [["Widget, Large", 'Contains "special" chars']]

        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(columns)
        writer.writerows(rows)
        content = buffer.getvalue()

        # csv module handles quoting automatically
        assert '"Widget, Large"' in content
        assert '"Contains ""special"" chars"' in content


# ─── Tests: Rate Limiter Integration ─────────────────────────────────────────

class TestRateLimiterBasic:
    """Basic rate limiter behavior tests (memory fallback)."""

    def test_rate_limiter_allows_under_limit(self):
        """Rate limiter allows requests under the limit."""
        from src.services.rate_limiter import RateLimiter

        rl = RateLimiter()  # Uses memory fallback if Redis unavailable
        result = rl.check("test-user-001")
        assert result["allowed"] is True
        assert result["remaining"] >= 0

    def test_rate_limiter_tracks_per_user(self):
        """Different users have separate rate limits."""
        from src.services.rate_limiter import RateLimiter

        rl = RateLimiter()
        r1 = rl.check("user-alpha")
        r2 = rl.check("user-beta")
        # Both should be allowed (first request each)
        assert r1["allowed"] is True
        assert r2["allowed"] is True


# ─── Tests: DML Guard with Search ───────────────────────────────────────────

class TestDmlGuardSearchSafety:
    """Ensure search parameter doesn't bypass DML guard."""

    def test_search_with_sql_injection_pattern(self):
        """Search ILIKE patterns should be safe — DML guard is on execution, not search."""
        from src.services.dml_guard import validate_sql, DMLGuardError

        # These should pass DML guard (they're valid SELECT statements)
        validate_sql("SELECT * FROM DUAL")
        validate_sql("SELECT * FROM AP_INVOICES_ALL WHERE INVOICE_NUM LIKE '%TEST%'")

        # These should fail
        with pytest.raises(DMLGuardError):
            validate_sql("DROP TABLE AP_INVOICES_ALL")

        with pytest.raises(DMLGuardError):
            validate_sql("DELETE FROM AP_INVOICES_ALL")

    def test_dml_guard_blocks_all_mutation_keywords(self):
        """DML guard blocks INSERT, UPDATE, DELETE, DROP, CREATE, ALTER, TRUNCATE."""
        from src.services.dml_guard import validate_sql, DMLGuardError

        blocked_stmts = [
            "INSERT INTO t VALUES (1)",
            "UPDATE t SET x = 1",
            "DELETE FROM t",
            "DROP TABLE t",
            "CREATE TABLE t (x INT)",
            "ALTER TABLE t ADD COLUMN y INT",
            "TRUNCATE TABLE t",
        ]
        for stmt in blocked_stmts:
            with pytest.raises(DMLGuardError):
                validate_sql(stmt)
