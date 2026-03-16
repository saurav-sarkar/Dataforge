"""
Tests for DFMiner Week 12 — Scheduled Jobs + SSE + Performance
  - Celery Beat schema refresh task
  - SSE event bus (publish/subscribe)
  - Performance timer utility
"""
import json
import pytest
from unittest.mock import MagicMock, patch, call


# ═══════════════════════════════════════════════════════════════════════════
# CELERY BEAT SCHEMA REFRESH TASK
# ═══════════════════════════════════════════════════════════════════════════

class TestSchemaRefreshTask:
    """Tests for the refresh_all_schemas Celery Beat task."""

    @patch("src.services.fusion_catalog.get_catalog_tables")
    @patch("src.services.schema_cache.schema_cache")
    @patch("src.core.database.SessionLocal")
    def test_refresh_all_schemas_no_connections(self, mock_session_cls, mock_cache, mock_catalog):
        """Task exits early when there are no active connections."""
        from src.workers.schema_tasks import refresh_all_schemas_task

        mock_db = MagicMock()
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = []
        mock_db.query.return_value = mock_query
        mock_session_cls.return_value = mock_db

        result = refresh_all_schemas_task()
        assert result["refreshed"] == 0
        assert result["total"] == 0
        mock_catalog.assert_not_called()

    @patch("src.services.fusion_catalog.get_catalog_tables")
    @patch("src.services.schema_cache.schema_cache")
    @patch("src.core.database.SessionLocal")
    def test_refresh_all_schemas_with_connections(self, mock_session_cls, mock_cache, mock_catalog):
        """Task refreshes cache for each active connection."""
        from src.workers.schema_tasks import refresh_all_schemas_task

        # Setup: 2 active connections
        conn1 = MagicMock()
        conn1.id = "conn-1"
        conn2 = MagicMock()
        conn2.id = "conn-2"

        mock_db = MagicMock()
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = [conn1, conn2]
        mock_db.query.return_value = mock_query
        mock_session_cls.return_value = mock_db

        # Catalog returns 3 tables
        mock_catalog.return_value = [
            {"table_name": "PER_ALL_PEOPLE_F", "table_type": "TABLE", "module": "HCM"},
            {"table_name": "PER_PERSON_NAMES_F", "table_type": "TABLE", "module": "HCM"},
            {"table_name": "PER_ALL_ASSIGNMENTS_M", "table_type": "TABLE", "module": "HCM"},
        ]

        result = refresh_all_schemas_task()
        assert result["refreshed"] == 2
        assert result["errors"] == 0
        assert result["total"] == 2
        assert result["table_count"] == 3

        # Verify cache was invalidated and repopulated for each connection
        assert mock_cache.invalidate.call_count == 2
        assert mock_cache.put_tables.call_count == 2
        mock_cache.invalidate.assert_any_call("conn-1")
        mock_cache.invalidate.assert_any_call("conn-2")

    @patch("src.services.fusion_catalog.get_catalog_tables")
    @patch("src.services.schema_cache.schema_cache")
    @patch("src.core.database.SessionLocal")
    def test_refresh_handles_cache_error(self, mock_session_cls, mock_cache, mock_catalog):
        """Task continues when a single connection refresh fails."""
        from src.workers.schema_tasks import refresh_all_schemas_task

        conn1 = MagicMock()
        conn1.id = "conn-1"
        conn2 = MagicMock()
        conn2.id = "conn-2"

        mock_db = MagicMock()
        mock_query = MagicMock()
        mock_query.filter.return_value = mock_query
        mock_query.all.return_value = [conn1, conn2]
        mock_db.query.return_value = mock_query
        mock_session_cls.return_value = mock_db

        mock_catalog.return_value = [{"table_name": "T1", "table_type": "TABLE"}]

        # First invalidate succeeds, but put_tables fails for conn-1
        call_count = 0
        def side_effect(conn_id, tables):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError("Redis timeout")
        mock_cache.put_tables.side_effect = side_effect

        result = refresh_all_schemas_task()
        assert result["refreshed"] == 1
        assert result["errors"] == 1


# ═══════════════════════════════════════════════════════════════════════════
# EVENT BUS (Redis Pub/Sub)
# ═══════════════════════════════════════════════════════════════════════════

class TestEventBus:
    """Tests for the Redis Pub/Sub event bus."""

    @patch("src.core.event_bus._get_sync_redis")
    def test_publish_event_success(self, mock_get_redis):
        """publish_event sends JSON to the correct channel."""
        from src.core.event_bus import publish_event, CHANNEL_PREFIX

        mock_redis = MagicMock()
        mock_get_redis.return_value = mock_redis

        result = publish_event("user-123", {
            "type": "query_complete",
            "query_id": "q-001",
            "status": "completed",
        })

        assert result is True
        mock_redis.publish.assert_called_once()
        channel, payload = mock_redis.publish.call_args[0]
        assert channel == f"{CHANNEL_PREFIX}:user-123"
        data = json.loads(payload)
        assert data["type"] == "query_complete"
        assert data["query_id"] == "q-001"

    @patch("src.core.event_bus._get_sync_redis")
    def test_publish_event_redis_unavailable(self, mock_get_redis):
        """publish_event returns False when Redis is unavailable."""
        from src.core.event_bus import publish_event

        mock_get_redis.return_value = None
        result = publish_event("user-123", {"type": "test"})
        assert result is False

    @patch("src.core.event_bus._get_sync_redis")
    def test_publish_event_redis_error(self, mock_get_redis):
        """publish_event handles Redis errors gracefully."""
        from src.core.event_bus import publish_event

        mock_redis = MagicMock()
        mock_redis.publish.side_effect = ConnectionError("Redis down")
        mock_get_redis.return_value = mock_redis

        result = publish_event("user-123", {"type": "test"})
        assert result is False


# ═══════════════════════════════════════════════════════════════════════════
# PERFORMANCE TIMER
# ═══════════════════════════════════════════════════════════════════════════

class TestPerfTimer:
    """Tests for the performance timing utilities."""

    def test_perf_timer_context_manager(self):
        """perf_timer context manager runs without error."""
        from src.core.perf import perf_timer

        with perf_timer("test_operation"):
            total = sum(range(1000))
        assert total == 499500  # Sanity check

    def test_timed_decorator_sync(self):
        """@timed decorator works on sync functions."""
        from src.core.perf import timed

        @timed("test_func")
        def add(a, b):
            return a + b

        result = add(3, 4)
        assert result == 7

    def test_timed_decorator_preserves_exceptions(self):
        """@timed decorator re-raises exceptions."""
        from src.core.perf import timed

        @timed("test_error")
        def fail():
            raise ValueError("boom")

        with pytest.raises(ValueError, match="boom"):
            fail()


# ═══════════════════════════════════════════════════════════════════════════
# CELERY CONFIG VALIDATION
# ═══════════════════════════════════════════════════════════════════════════

class TestCeleryConfig:
    """Tests for Celery configuration correctness."""

    def test_beat_schedule_exists(self):
        """Celery config includes beat_schedule with schema refresh."""
        import celeryconfig
        assert hasattr(celeryconfig, "beat_schedule")
        assert "refresh-schema-cache-daily" in celeryconfig.beat_schedule

    def test_beat_schedule_task_name(self):
        """Beat schedule references the correct task name."""
        import celeryconfig
        entry = celeryconfig.beat_schedule["refresh-schema-cache-daily"]
        assert entry["task"] == "dfminer.refresh_all_schemas"

    def test_task_routes_include_schema_task(self):
        """Task routing includes the schema refresh task."""
        import celeryconfig
        assert "dfminer.refresh_all_schemas" in celeryconfig.task_routes

    def test_broker_uses_redis_db_3(self):
        """Broker URL uses Redis DB 3."""
        import celeryconfig
        assert "/3" in celeryconfig.broker_url

    def test_backend_uses_redis_db_4(self):
        """Result backend URL uses Redis DB 4."""
        import celeryconfig
        assert "/4" in celeryconfig.result_backend
