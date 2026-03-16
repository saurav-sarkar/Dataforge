"""
Tests for DFMiner Redis Schema Cache + Rate Limiter.
Tests both Redis-backed and in-memory fallback paths.
"""
import json
import time
import pytest
from unittest.mock import patch, MagicMock, PropertyMock

from src.services.schema_cache import SchemaCache, TABLE_CACHE_TTL, COLUMN_CACHE_TTL
from src.services.rate_limiter import RateLimiter


# ─── Schema Cache (in-memory fallback) ──────────────────────────────────────


class TestSchemaCacheMemoryFallback:
    """Tests the in-memory fallback when Redis is unavailable."""

    def setup_method(self):
        self.cache = SchemaCache()
        # Force in-memory mode
        self.cache._redis_available = False

    def test_tables_miss(self):
        tables, age = self.cache.get_tables("conn-1")
        assert tables is None
        assert age == 0

    def test_tables_put_and_get(self):
        data = [{"table_name": "AP_SUPPLIERS", "table_type": "TABLE"}]
        self.cache.put_tables("conn-1", data)
        tables, age = self.cache.get_tables("conn-1")
        assert tables is not None
        assert len(tables) == 1
        assert tables[0]["table_name"] == "AP_SUPPLIERS"
        assert age >= 0

    def test_tables_expiry(self):
        data = [{"table_name": "T1", "table_type": "TABLE"}]
        self.cache.put_tables("conn-1", data)
        # Manually expire
        ts = time.time() - TABLE_CACHE_TTL - 10
        self.cache._mem_tables["conn-1"] = (data, ts)
        tables, age = self.cache.get_tables("conn-1")
        assert tables is None

    def test_columns_miss(self):
        assert self.cache.get_columns("conn-1", "T1") is None

    def test_columns_put_and_get(self):
        cols = [{"column_name": "ID", "data_type": "NUMBER"}]
        self.cache.put_columns("conn-1", "T1", cols)
        result = self.cache.get_columns("conn-1", "T1")
        assert result is not None
        assert result[0]["column_name"] == "ID"

    def test_columns_expiry(self):
        cols = [{"column_name": "ID"}]
        self.cache.put_columns("conn-1", "T1", cols)
        ts = time.time() - COLUMN_CACHE_TTL - 10
        self.cache._mem_columns["conn-1:T1"] = (cols, ts)
        assert self.cache.get_columns("conn-1", "T1") is None

    def test_invalidate(self):
        self.cache.put_tables("conn-1", [{"table_name": "T1"}])
        self.cache.put_columns("conn-1", "T1", [{"column_name": "C1"}])
        self.cache.put_columns("conn-1", "T2", [{"column_name": "C2"}])
        self.cache.put_columns("conn-2", "T1", [{"column_name": "C3"}])

        self.cache.invalidate("conn-1")
        assert self.cache.get_tables("conn-1")[0] is None
        assert self.cache.get_columns("conn-1", "T1") is None
        assert self.cache.get_columns("conn-1", "T2") is None
        assert self.cache.get_columns("conn-2", "T1") is not None

    def test_clear(self):
        self.cache.put_tables("conn-1", [])
        self.cache.put_columns("conn-1", "T1", [])
        self.cache.clear()
        assert self.cache.get_tables("conn-1")[0] is None
        assert self.cache.get_columns("conn-1", "T1") is None


# ─── Schema Cache (mocked Redis) ────────────────────────────────────────────


class TestSchemaCacheRedis:
    """Tests the Redis path using a mocked Redis client."""

    def setup_method(self):
        self.cache = SchemaCache()
        self.mock_redis = MagicMock()
        self.cache._redis = self.mock_redis
        self.cache._redis_available = True

    def test_get_tables_hit(self):
        tables = [{"table_name": "AP_SUPPLIERS", "table_type": "TABLE"}]
        ts = str(time.time() - 60)
        self.mock_redis.get.side_effect = [json.dumps(tables), ts]

        result, age = self.cache.get_tables("conn-1")
        assert result is not None
        assert len(result) == 1
        assert result[0]["table_name"] == "AP_SUPPLIERS"
        assert age >= 59

    def test_get_tables_miss(self):
        self.mock_redis.get.return_value = None

        result, age = self.cache.get_tables("conn-1")
        assert result is None
        assert age == 0

    def test_put_tables(self):
        mock_pipe = MagicMock()
        self.mock_redis.pipeline.return_value = mock_pipe
        tables = [{"table_name": "T1"}]

        self.cache.put_tables("conn-1", tables)

        mock_pipe.setex.assert_any_call(
            "dfm:schema:conn-1:tables", TABLE_CACHE_TTL, json.dumps(tables)
        )
        mock_pipe.execute.assert_called_once()

    def test_get_columns_hit(self):
        cols = [{"column_name": "ID", "data_type": "NUMBER"}]
        self.mock_redis.get.return_value = json.dumps(cols)

        result = self.cache.get_columns("conn-1", "T1")
        assert result is not None
        assert result[0]["column_name"] == "ID"
        self.mock_redis.get.assert_called_with("dfm:schema:conn-1:cols:T1")

    def test_get_columns_miss(self):
        self.mock_redis.get.return_value = None
        assert self.cache.get_columns("conn-1", "T1") is None

    def test_put_columns(self):
        cols = [{"column_name": "ID"}]
        self.cache.put_columns("conn-1", "T1", cols)
        self.mock_redis.setex.assert_called_with(
            "dfm:schema:conn-1:cols:T1", COLUMN_CACHE_TTL, json.dumps(cols)
        )

    def test_invalidate(self):
        self.mock_redis.scan_iter.return_value = [
            "dfm:schema:conn-1:tables",
            "dfm:schema:conn-1:tables_ts",
            "dfm:schema:conn-1:cols:T1",
        ]
        self.cache.invalidate("conn-1")
        self.mock_redis.delete.assert_called_once()
        args = self.mock_redis.delete.call_args[0]
        assert len(args) == 3

    def test_invalidate_no_keys(self):
        self.mock_redis.scan_iter.return_value = []
        self.cache.invalidate("conn-1")
        self.mock_redis.delete.assert_not_called()

    def test_clear(self):
        self.mock_redis.scan_iter.return_value = ["k1", "k2"]
        self.cache.clear()
        self.mock_redis.delete.assert_called_once_with("k1", "k2")

    def test_redis_error_falls_back_to_memory(self):
        """On Redis error, get_tables should fall through to in-memory."""
        import redis as redis_lib
        self.mock_redis.get.side_effect = redis_lib.RedisError("connection lost")

        # Put in memory fallback
        self.cache._mem_tables["conn-1"] = ([{"table_name": "T1"}], time.time())

        result, age = self.cache.get_tables("conn-1")
        assert result is not None
        assert result[0]["table_name"] == "T1"


# ─── Rate Limiter (in-memory fallback) ──────────────────────────────────────


class TestRateLimiterMemory:
    """Tests rate limiter with in-memory fallback."""

    def setup_method(self):
        self.limiter = RateLimiter()
        self.limiter._redis_available = False

    def test_first_request_allowed(self):
        result = self.limiter.check("user-1")
        assert result["allowed"] is True
        assert result["remaining"] > 0

    def test_under_limit(self):
        for _ in range(5):
            result = self.limiter.check("user-1")
        assert result["allowed"] is True
        assert result["remaining"] > 0

    @patch("src.services.rate_limiter.settings")
    def test_over_limit(self, mock_settings):
        mock_settings.RATE_LIMIT_PER_HOUR = 3
        mock_settings.redis_cache_url = "redis://localhost:6379/5"
        limiter = RateLimiter()
        limiter._redis_available = False

        for _ in range(3):
            result = limiter.check("user-1")
        assert result["allowed"] is True

        result = limiter.check("user-1")
        assert result["allowed"] is False
        assert result["remaining"] == 0
        assert result["retry_after"] > 0

    def test_different_users_independent(self):
        self.limiter.check("user-1")
        self.limiter.check("user-1")
        result = self.limiter.check("user-2")
        # user-2 should have full quota minus 1
        assert result["allowed"] is True
        assert result["remaining"] > 100

    def test_old_entries_pruned(self):
        """Entries older than 1 hour should be pruned."""
        self.limiter._mem["user-1"] = [time.time() - 7200] * 150
        result = self.limiter.check("user-1")
        assert result["allowed"] is True
        assert len(self.limiter._mem["user-1"]) == 1


# ─── Rate Limiter (mocked Redis) ────────────────────────────────────────────


class TestRateLimiterRedis:
    """Tests rate limiter with mocked Redis."""

    def setup_method(self):
        self.limiter = RateLimiter()
        self.mock_redis = MagicMock()
        self.limiter._redis = self.mock_redis
        self.limiter._redis_available = True

    def test_under_limit(self):
        mock_pipe = MagicMock()
        mock_pipe.execute.return_value = [5, 3500]  # count=5, ttl=3500
        self.mock_redis.pipeline.return_value = mock_pipe

        result = self.limiter.check("user-1")
        assert result["allowed"] is True
        assert result["remaining"] == 115  # 120 - 5

    def test_over_limit(self):
        mock_pipe = MagicMock()
        mock_pipe.execute.return_value = [121, 1800]
        self.mock_redis.pipeline.return_value = mock_pipe

        result = self.limiter.check("user-1")
        assert result["allowed"] is False
        assert result["remaining"] == 0
        assert result["retry_after"] == 1800

    def test_first_request_sets_ttl(self):
        mock_pipe = MagicMock()
        mock_pipe.execute.return_value = [1, -1]  # ttl=-1 means no expiry set
        self.mock_redis.pipeline.return_value = mock_pipe

        result = self.limiter.check("user-1")
        assert result["allowed"] is True
        self.mock_redis.expire.assert_called_once_with("dfm:ratelimit:user-1", 3600)

    def test_redis_error_allows_request(self):
        """Fail-open: Redis errors should allow the request."""
        import redis as redis_lib
        mock_pipe = MagicMock()
        mock_pipe.execute.side_effect = redis_lib.RedisError("timeout")
        self.mock_redis.pipeline.return_value = mock_pipe

        result = self.limiter.check("user-1")
        assert result["allowed"] is True
