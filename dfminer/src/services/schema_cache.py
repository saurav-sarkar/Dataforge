"""
DFMiner — Schema Cache (Redis-backed)
Redis DB 5 cache for Oracle Fusion schema metadata.
Shared across all DFMiner replicas and users.

Keys:
  dfm:schema:{connection_id}:tables   → JSON list of table dicts   (TTL 30 min)
  dfm:schema:{connection_id}:cols:{t} → JSON list of column dicts  (TTL 60 min)

Falls back to in-memory if Redis is unavailable (development/testing).
"""
import json
import logging
import time
from typing import Any

import redis

from src.core.config import settings

logger = logging.getLogger(__name__)

# TTLs in seconds
TABLE_CACHE_TTL = 30 * 60    # 30 minutes
COLUMN_CACHE_TTL = 60 * 60   # 60 minutes
INDEX_CACHE_TTL = 60 * 60    # 60 minutes
PACKAGE_CACHE_TTL = 60 * 60  # 60 minutes

# Redis key prefix
_PREFIX = "dfm:schema"


def _tables_key(connection_id: str) -> str:
    return f"{_PREFIX}:{connection_id}:tables"


def _tables_ts_key(connection_id: str) -> str:
    return f"{_PREFIX}:{connection_id}:tables_ts"


def _columns_key(connection_id: str, table_name: str) -> str:
    return f"{_PREFIX}:{connection_id}:cols:{table_name}"


def _indexes_key(connection_id: str, table_name: str) -> str:
    return f"{_PREFIX}:{connection_id}:idx:{table_name}"


def _packages_key(connection_id: str) -> str:
    return f"{_PREFIX}:{connection_id}:packages"


def _packages_ts_key(connection_id: str) -> str:
    return f"{_PREFIX}:{connection_id}:packages_ts"


class SchemaCache:
    """Redis-backed schema metadata cache keyed by connection_id."""

    def __init__(self):
        self._redis: redis.Redis | None = None
        self._redis_available: bool | None = None  # None = not checked yet
        # In-memory fallback (used when Redis is unavailable)
        self._mem_tables: dict[str, tuple[list, float]] = {}
        self._mem_columns: dict[str, tuple[list, float]] = {}

    def _get_redis(self) -> redis.Redis | None:
        """Lazy-connect to Redis. Returns None if unavailable."""
        if self._redis_available is False:
            return None
        if self._redis is not None:
            return self._redis
        try:
            pool = redis.ConnectionPool.from_url(
                settings.redis_cache_url,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            r = redis.Redis(connection_pool=pool)
            r.ping()
            self._redis = r
            self._redis_available = True
            logger.info("Schema cache connected to Redis (DB %d)", settings.REDIS_CACHE_DB)
            return r
        except Exception as e:
            self._redis_available = False
            logger.warning("Schema cache Redis unavailable, using in-memory fallback: %s", e)
            return None

    # ─── Tables ──────────────────────────────────────────────────────────────

    def get_tables(self, connection_id: str) -> tuple[list[dict[str, Any]] | None, int]:
        """Get cached tables. Returns (tables, age_seconds) or (None, 0)."""
        r = self._get_redis()
        if r is not None:
            try:
                data = r.get(_tables_key(connection_id))
                ts = r.get(_tables_ts_key(connection_id))
                if data is None or ts is None:
                    return None, 0
                age = int(time.time() - float(ts))
                return json.loads(data), age
            except redis.RedisError as e:
                logger.warning("Redis get_tables error: %s", e)
                # fall through to memory

        # In-memory fallback
        entry = self._mem_tables.get(connection_id)
        if entry is None:
            return None, 0
        tables, created_at = entry
        age = time.time() - created_at
        if age >= TABLE_CACHE_TTL:
            self._mem_tables.pop(connection_id, None)
            return None, 0
        return tables, int(age)

    def put_tables(self, connection_id: str, tables: list[dict[str, Any]]) -> None:
        """Cache table list for a connection."""
        r = self._get_redis()
        if r is not None:
            try:
                pipe = r.pipeline()
                pipe.setex(_tables_key(connection_id), TABLE_CACHE_TTL, json.dumps(tables))
                pipe.setex(_tables_ts_key(connection_id), TABLE_CACHE_TTL, str(time.time()))
                pipe.execute()
                logger.debug("Redis: cached %d tables for %s", len(tables), connection_id)
                return
            except redis.RedisError as e:
                logger.warning("Redis put_tables error: %s", e)

        # In-memory fallback
        self._mem_tables[connection_id] = (tables, time.time())
        logger.debug("Memory: cached %d tables for %s", len(tables), connection_id)

    # ─── Columns ─────────────────────────────────────────────────────────────

    def get_columns(
        self, connection_id: str, table_name: str
    ) -> list[dict[str, Any]] | None:
        """Get cached columns for a table. Returns None if expired/missing."""
        r = self._get_redis()
        if r is not None:
            try:
                data = r.get(_columns_key(connection_id, table_name))
                if data is None:
                    return None
                return json.loads(data)
            except redis.RedisError as e:
                logger.warning("Redis get_columns error: %s", e)

        # In-memory fallback
        key = f"{connection_id}:{table_name}"
        entry = self._mem_columns.get(key)
        if entry is None:
            return None
        columns, created_at = entry
        if time.time() - created_at >= COLUMN_CACHE_TTL:
            self._mem_columns.pop(key, None)
            return None
        return columns

    def put_columns(
        self, connection_id: str, table_name: str, columns: list[dict[str, Any]]
    ) -> None:
        """Cache columns for a specific table."""
        r = self._get_redis()
        if r is not None:
            try:
                r.setex(
                    _columns_key(connection_id, table_name),
                    COLUMN_CACHE_TTL,
                    json.dumps(columns),
                )
                return
            except redis.RedisError as e:
                logger.warning("Redis put_columns error: %s", e)

        # In-memory fallback
        key = f"{connection_id}:{table_name}"
        self._mem_columns[key] = (columns, time.time())

    # ─── Indexes ──────────────────────────────────────────────────────────────

    def get_indexes(
        self, connection_id: str, table_name: str
    ) -> list[dict[str, Any]] | None:
        """Get cached indexes for a table. Returns None if expired/missing."""
        r = self._get_redis()
        if r is not None:
            try:
                data = r.get(_indexes_key(connection_id, table_name))
                if data is None:
                    return None
                return json.loads(data)
            except redis.RedisError as e:
                logger.warning("Redis get_indexes error: %s", e)

        # In-memory fallback
        key = f"{connection_id}:idx:{table_name}"
        entry = self._mem_columns.get(key)
        if entry is None:
            return None
        indexes, created_at = entry
        if time.time() - created_at >= INDEX_CACHE_TTL:
            self._mem_columns.pop(key, None)
            return None
        return indexes

    def put_indexes(
        self, connection_id: str, table_name: str, indexes: list[dict[str, Any]]
    ) -> None:
        """Cache indexes for a specific table."""
        r = self._get_redis()
        if r is not None:
            try:
                r.setex(
                    _indexes_key(connection_id, table_name),
                    INDEX_CACHE_TTL,
                    json.dumps(indexes),
                )
                return
            except redis.RedisError as e:
                logger.warning("Redis put_indexes error: %s", e)

        # In-memory fallback
        key = f"{connection_id}:idx:{table_name}"
        self._mem_columns[key] = (indexes, time.time())

    # ─── Packages ─────────────────────────────────────────────────────────────

    def get_packages(self, connection_id: str) -> tuple[list[dict[str, Any]] | None, int]:
        """Get cached packages. Returns (packages, age_seconds) or (None, 0)."""
        r = self._get_redis()
        if r is not None:
            try:
                data = r.get(_packages_key(connection_id))
                ts = r.get(_packages_ts_key(connection_id))
                if data is None or ts is None:
                    return None, 0
                age = int(time.time() - float(ts))
                return json.loads(data), age
            except redis.RedisError as e:
                logger.warning("Redis get_packages error: %s", e)

        # In-memory fallback
        entry = self._mem_tables.get(f"pkg:{connection_id}")
        if entry is None:
            return None, 0
        packages, created_at = entry
        age = time.time() - created_at
        if age >= PACKAGE_CACHE_TTL:
            self._mem_tables.pop(f"pkg:{connection_id}", None)
            return None, 0
        return packages, int(age)

    def put_packages(self, connection_id: str, packages: list[dict[str, Any]]) -> None:
        """Cache package/procedure/function list for a connection."""
        r = self._get_redis()
        if r is not None:
            try:
                pipe = r.pipeline()
                pipe.setex(_packages_key(connection_id), PACKAGE_CACHE_TTL, json.dumps(packages))
                pipe.setex(_packages_ts_key(connection_id), PACKAGE_CACHE_TTL, str(time.time()))
                pipe.execute()
                return
            except redis.RedisError as e:
                logger.warning("Redis put_packages error: %s", e)

        # In-memory fallback
        self._mem_tables[f"pkg:{connection_id}"] = (packages, time.time())

    # ─── Invalidation ────────────────────────────────────────────────────────

    def invalidate(self, connection_id: str) -> None:
        """Remove all cached data for a connection."""
        r = self._get_redis()
        if r is not None:
            try:
                # Find all keys for this connection using SCAN (safe for production)
                pattern = f"{_PREFIX}:{connection_id}:*"
                keys = []
                for key in r.scan_iter(match=pattern, count=100):
                    keys.append(key)
                if keys:
                    r.delete(*keys)
                logger.debug("Redis: invalidated %d keys for %s", len(keys), connection_id)
            except redis.RedisError as e:
                logger.warning("Redis invalidate error: %s", e)

        # Also clear in-memory (in case of fallback)
        self._mem_tables.pop(connection_id, None)
        prefix = f"{connection_id}:"
        for k in [k for k in self._mem_columns if k.startswith(prefix)]:
            self._mem_columns.pop(k, None)

    def clear(self) -> None:
        """Clear all cached schema data."""
        r = self._get_redis()
        if r is not None:
            try:
                keys = list(r.scan_iter(match=f"{_PREFIX}:*", count=200))
                if keys:
                    r.delete(*keys)
                logger.debug("Redis: cleared %d schema cache keys", len(keys))
            except redis.RedisError as e:
                logger.warning("Redis clear error: %s", e)

        self._mem_tables.clear()
        self._mem_columns.clear()


# Global singleton
schema_cache = SchemaCache()
