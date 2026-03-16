"""
DFMiner — Embedding Cache Service (Week 23 — Task 23.4)

Redis-backed cache for embedding vectors.
Uses Redis DB 5 (shared with schema cache), key prefix 'dfminer:emb:'.
TTL: 1 hour (3600 seconds).

Location: dfminer/src/services/embedding_cache_service.py
"""
from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

CACHE_PREFIX = "dfminer:emb"
CACHE_TTL = 3600  # 1 hour


class EmbeddingCacheService:
    """Redis cache for embedding vectors to avoid redundant AI Gateway calls."""

    def __init__(self, redis_client: Any):
        self.redis = redis_client

    def _key(self, doc_type: str, doc_id: str) -> str:
        return f"{CACHE_PREFIX}:{doc_type}:{doc_id}"

    def get_cached(self, doc_type: str, doc_id: str) -> list[float] | None:
        """Get a cached embedding vector. Returns None on miss."""
        try:
            raw = self.redis.get(self._key(doc_type, doc_id))
            if raw is None:
                return None
            return json.loads(raw)
        except Exception as e:
            logger.debug("Cache get failed for %s:%s: %s", doc_type, doc_id, e)
            return None

    def set_cached(
        self, doc_type: str, doc_id: str, vector: list[float]
    ) -> None:
        """Cache an embedding vector with TTL."""
        try:
            self.redis.set(
                self._key(doc_type, doc_id),
                json.dumps(vector),
                ex=CACHE_TTL,
            )
        except Exception as e:
            logger.debug("Cache set failed for %s:%s: %s", doc_type, doc_id, e)

    def invalidate(self, doc_type: str, doc_id: str) -> None:
        """Remove a cached embedding."""
        try:
            self.redis.delete(self._key(doc_type, doc_id))
        except Exception as e:
            logger.debug("Cache invalidate failed for %s:%s: %s", doc_type, doc_id, e)

    def warm_cache(self, db: Any, top_k: int = 100) -> int:
        """
        Pre-populate cache with the most recently accessed embeddings.

        Reads from DB (dfminer_ai_embeddings), caches vectors in Redis.
        Returns count of entries cached.
        """
        from sqlalchemy import text

        try:
            rows = db.execute(
                text("""
                    SELECT doc_type, doc_id, embedding
                    FROM dfminer_ai_embeddings
                    WHERE embedding IS NOT NULL
                    ORDER BY updated_at DESC
                    LIMIT :top_k
                """),
                {"top_k": top_k},
            ).fetchall()
        except Exception as e:
            logger.warning("Cache warm failed — cannot read embeddings: %s", e)
            return 0

        cached = 0
        for row in rows:
            if row.embedding:
                vector = list(row.embedding) if not isinstance(row.embedding, list) else row.embedding
                self.set_cached(row.doc_type, row.doc_id, vector)
                cached += 1

        logger.info("Cache warmed with %d embeddings", cached)
        return cached

    def get_cache_stats(self) -> dict[str, Any]:
        """Return cache statistics by scanning key prefix."""
        try:
            cursor = 0
            count = 0
            while True:
                cursor, keys = self.redis.scan(
                    cursor=cursor, match=f"{CACHE_PREFIX}:*", count=100
                )
                count += len(keys)
                if cursor == 0:
                    break
            return {"cached_count": count, "prefix": CACHE_PREFIX, "ttl_seconds": CACHE_TTL}
        except Exception as e:
            logger.debug("Cache stats failed: %s", e)
            return {"cached_count": 0, "prefix": CACHE_PREFIX, "ttl_seconds": CACHE_TTL}
