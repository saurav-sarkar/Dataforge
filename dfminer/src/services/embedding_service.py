"""
DFMiner — Embedding Service
Creates and retrieves vector embeddings via AI Gateway.
Uses PGVector for semantic search over schema documentation.

Week 23 additions: Redis cache integration, batch upsert, index tuning.
"""
from __future__ import annotations

import json
import logging
import math
import time
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.core.config import settings
from src.models.ai_embedding import DFMinerAIEmbedding

logger = logging.getLogger(__name__)

# Embedding model (1536 dimensions)
_EMBEDDING_MODEL = "openai/text-embedding-3-large"

# Batch processing chunk size
_BATCH_CHUNK_SIZE = 20


class EmbeddingService:
    """Vector embedding operations via AI Gateway + PGVector."""

    def __init__(self, db: Session, cache_service: Any = None):
        self.db = db
        self._cache = cache_service

    def create_embedding(self, text_input: str) -> list[float] | None:
        """Call AI Gateway to generate an embedding vector for the given text.

        Returns a 1536-dim float list, or None if the gateway is unavailable.
        """
        url = f"{settings.AI_GATEWAY_BASE_URL}/{settings.AI_GATEWAY_API_VERSION}/embeddings"

        payload = {
            "model": _EMBEDDING_MODEL,
            "input": text_input,
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": settings.AI_GATEWAY_VK_EMBEDDINGS,
        }

        try:
            with httpx.Client(timeout=settings.AI_GATEWAY_TIMEOUT) as client:
                resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
        except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError) as exc:
            logger.warning("Embedding API call failed: %s", exc)
            return None

        data = resp.json()
        embeddings = data.get("data", [])
        if not embeddings:
            logger.warning("Embedding API returned no data")
            return None

        return embeddings[0].get("embedding")

    def upsert_embedding(
        self,
        doc_type: str,
        doc_id: str,
        doc_text: str,
        metadata: dict[str, Any] | None = None,
    ) -> DFMinerAIEmbedding | None:
        """Create or update an embedding for a document.

        1. Generate the embedding vector via AI Gateway.
        2. Upsert into dfminer_ai_embeddings.
        Returns the embedding row, or None if vector generation failed.
        """
        vector = self.create_embedding(doc_text)

        # Check if embedding already exists
        existing = (
            self.db.query(DFMinerAIEmbedding)
            .filter(
                DFMinerAIEmbedding.doc_type == doc_type,
                DFMinerAIEmbedding.doc_id == doc_id,
            )
            .first()
        )

        if existing:
            existing.text = doc_text
            existing.doc_metadata = metadata
            if vector:
                existing.embedding = vector
            self.db.flush()
            return existing

        row = DFMinerAIEmbedding(
            doc_type=doc_type,
            doc_id=doc_id,
            text=doc_text,
            embedding=vector,
            doc_metadata=metadata,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def search_similar(
        self,
        query_text: str,
        top_k: int = 10,
        doc_type: str | None = None,
    ) -> list[dict[str, Any]]:
        """Find the most similar documents by cosine distance.

        Falls back to keyword search if vector generation fails or PGVector is unavailable.
        Checks Redis cache first for query embedding before calling AI Gateway.
        """
        # Try cache first for the query embedding
        cache_key = f"query:{hash(query_text)}"
        query_vector = None
        if self._cache:
            query_vector = self._cache.get_cached("query", cache_key)

        if query_vector is None:
            query_vector = self.create_embedding(query_text)
            # Cache the query embedding
            if query_vector and self._cache:
                self._cache.set_cached("query", cache_key, query_vector)

        if query_vector:
            return self._vector_search(query_vector, top_k, doc_type)

        # Fallback: keyword search on text column
        return self._keyword_search(query_text, top_k, doc_type)

    def _vector_search(
        self,
        query_vector: list[float],
        top_k: int,
        doc_type: str | None,
    ) -> list[dict[str, Any]]:
        """PGVector cosine similarity search."""
        vector_str = "[" + ",".join(str(v) for v in query_vector) + "]"

        where_clause = ""
        params: dict[str, Any] = {"vec": vector_str, "top_k": top_k}

        if doc_type:
            where_clause = "WHERE doc_type = :doc_type"
            params["doc_type"] = doc_type

        sql = text(f"""
            SELECT id, doc_type, doc_id, text, metadata,
                   1 - (embedding <=> :vec::vector) AS similarity
            FROM dfminer_ai_embeddings
            {where_clause}
            ORDER BY embedding <=> :vec::vector
            LIMIT :top_k
        """)

        try:
            rows = self.db.execute(sql, params).fetchall()
        except Exception as exc:
            logger.warning("Vector search failed (pgvector not available?): %s", exc)
            try:
                self.db.rollback()
            except Exception:
                pass
            return self._keyword_search_from_vector(query_vector, top_k, doc_type)

        return [
            {
                "id": str(row.id),
                "doc_type": row.doc_type,
                "doc_id": row.doc_id,
                "text": row.text,
                "metadata": row.metadata,
                "similarity": float(row.similarity) if row.similarity else 0.0,
            }
            for row in rows
        ]

    def _keyword_search(
        self,
        query_text: str,
        top_k: int,
        doc_type: str | None,
    ) -> list[dict[str, Any]]:
        """Fallback: basic keyword search using ILIKE."""
        query = self.db.query(DFMinerAIEmbedding)

        if doc_type:
            query = query.filter(DFMinerAIEmbedding.doc_type == doc_type)

        # Simple keyword matching — split query into words, match any
        words = query_text.split()[:5]  # Limit to first 5 words
        for word in words:
            if len(word) >= 3:
                query = query.filter(DFMinerAIEmbedding.text.ilike(f"%{word}%"))

        results = query.limit(top_k).all()

        return [
            {
                "id": str(row.id),
                "doc_type": row.doc_type,
                "doc_id": row.doc_id,
                "text": row.text,
                "metadata": row.doc_metadata,
                "similarity": 0.5,  # Fixed score for keyword matches
            }
            for row in results
        ]

    def _keyword_search_from_vector(
        self,
        query_vector: list[float],
        top_k: int,
        doc_type: str | None,
    ) -> list[dict[str, Any]]:
        """Fallback when pgvector extension is available but query fails."""
        query = self.db.query(DFMinerAIEmbedding)
        if doc_type:
            query = query.filter(DFMinerAIEmbedding.doc_type == doc_type)
        results = query.limit(top_k).all()
        return [
            {
                "id": str(row.id),
                "doc_type": row.doc_type,
                "doc_id": row.doc_id,
                "text": row.text,
                "metadata": row.doc_metadata,
                "similarity": 0.3,
            }
            for row in results
        ]

    def get_embedding_stats(self) -> dict[str, Any]:
        """Get embedding statistics by doc_type."""
        sql = text("""
            SELECT doc_type, COUNT(*) as count,
                   COUNT(embedding) as with_vector
            FROM dfminer_ai_embeddings
            GROUP BY doc_type
            ORDER BY doc_type
        """)
        rows = self.db.execute(sql).fetchall()
        return {
            "total": sum(r.count for r in rows),
            "by_type": [
                {"doc_type": r.doc_type, "count": r.count, "with_vector": r.with_vector}
                for r in rows
            ],
        }

    # ── Week 23: Batch upsert ──────────────────────────────────────────────

    def batch_upsert(self, items: list[dict[str, str]]) -> dict[str, Any]:
        """
        Batch-create or update embeddings for multiple documents.

        Processes items in chunks of 20. For each chunk, calls AI Gateway
        /embeddings with batch input, then upserts results.

        Returns {total, created, updated, failed, errors}.
        """
        total = len(items)
        created = 0
        updated = 0
        failed = 0
        errors: list[str] = []

        for i in range(0, total, _BATCH_CHUNK_SIZE):
            chunk = items[i : i + _BATCH_CHUNK_SIZE]
            texts = [item["text"] for item in chunk]

            # Call AI Gateway batch embeddings
            vectors = self._batch_create_embeddings(texts)

            for j, item in enumerate(chunk):
                try:
                    vector = vectors[j] if j < len(vectors) else None

                    existing = (
                        self.db.query(DFMinerAIEmbedding)
                        .filter(
                            DFMinerAIEmbedding.doc_type == item["doc_type"],
                            DFMinerAIEmbedding.doc_id == item["doc_id"],
                        )
                        .first()
                    )

                    if existing:
                        existing.text = item["text"]
                        if vector:
                            existing.embedding = vector
                        updated += 1
                    else:
                        row = DFMinerAIEmbedding(
                            doc_type=item["doc_type"],
                            doc_id=item["doc_id"],
                            text=item["text"],
                            embedding=vector,
                        )
                        self.db.add(row)
                        created += 1

                except Exception as e:
                    failed += 1
                    errors.append(f"{item['doc_type']}:{item['doc_id']}: {str(e)}")

            self.db.flush()

        return {
            "total": total,
            "created": created,
            "updated": updated,
            "failed": failed,
            "errors": errors,
        }

    def _batch_create_embeddings(self, texts: list[str]) -> list[list[float] | None]:
        """Call AI Gateway to generate embeddings for a batch of texts."""
        url = f"{settings.AI_GATEWAY_BASE_URL}/{settings.AI_GATEWAY_API_VERSION}/embeddings"

        payload = {
            "model": _EMBEDDING_MODEL,
            "input": texts,
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": settings.AI_GATEWAY_VK_EMBEDDINGS,
        }

        try:
            with httpx.Client(timeout=settings.AI_GATEWAY_TIMEOUT) as client:
                resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
        except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError) as exc:
            logger.warning("Batch embedding API call failed: %s", exc)
            return [None] * len(texts)

        data = resp.json()
        embeddings = data.get("data", [])

        # Sort by index and extract vectors
        embeddings.sort(key=lambda x: x.get("index", 0))
        result = []
        for i in range(len(texts)):
            if i < len(embeddings):
                result.append(embeddings[i].get("embedding"))
            else:
                result.append(None)

        return result

    # ── Week 23: Index tuning ──────────────────────────────────────────────

    def get_index_info(self) -> dict[str, Any]:
        """Get PGVector index metadata for dfminer_ai_embeddings."""
        try:
            idx_row = self.db.execute(
                text("""
                    SELECT indexname, indexdef
                    FROM pg_indexes
                    WHERE tablename = 'dfminer_ai_embeddings'
                      AND indexdef LIKE '%ivfflat%'
                    LIMIT 1
                """)
            ).fetchone()

            row_count_result = self.db.execute(
                text("""
                    SELECT reltuples::bigint AS estimate
                    FROM pg_class
                    WHERE relname = 'dfminer_ai_embeddings'
                """)
            ).fetchone()

            estimated_rows = row_count_result.estimate if row_count_result else 0

            if idx_row:
                # Extract lists param from index definition
                definition = idx_row.indexdef
                lists_param = None
                if "lists" in definition:
                    import re
                    m = re.search(r"lists\s*=\s*(\d+)", definition)
                    if m:
                        lists_param = int(m.group(1))
                return {
                    "index_name": idx_row.indexname,
                    "lists_param": lists_param,
                    "estimated_rows": estimated_rows,
                    "definition": definition,
                }

            return {
                "index_name": None,
                "lists_param": None,
                "estimated_rows": estimated_rows,
                "definition": None,
            }

        except Exception as e:
            logger.warning("Could not get index info: %s", e)
            return {
                "index_name": None,
                "lists_param": None,
                "estimated_rows": 0,
                "definition": None,
            }

    def reindex_with_tuned_lists(self, lists: int | None = None) -> dict[str, Any]:
        """
        Drop and recreate the IVFFlat index with tuned lists parameter.

        If lists is None, calculates optimal: max(100, int(sqrt(row_count))).
        Admin-only operation — during reindex, searches fall back to sequential scan.
        """
        start = time.perf_counter()

        # Get current state
        info = self.get_index_info()
        old_lists = info.get("lists_param")
        row_count = info.get("estimated_rows", 0)

        if lists is None:
            lists = max(100, int(math.sqrt(max(row_count, 0))))

        logger.warning(
            "Reindexing dfminer_ai_embeddings: old_lists=%s, new_lists=%d, rows=%d",
            old_lists, lists, row_count,
        )

        # Drop existing IVFFlat index
        if info.get("index_name"):
            self.db.execute(
                text(f"DROP INDEX IF EXISTS {info['index_name']}")
            )

        # Create new IVFFlat index
        self.db.execute(
            text(f"""
                CREATE INDEX ix_dfminer_ai_embeddings_ivfflat
                ON dfminer_ai_embeddings
                USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = {lists})
            """)
        )

        # Run ANALYZE
        self.db.execute(text("ANALYZE dfminer_ai_embeddings"))
        self.db.commit()

        duration_ms = (time.perf_counter() - start) * 1000

        return {
            "old_lists": old_lists,
            "new_lists": lists,
            "rows": row_count,
            "duration_ms": round(duration_ms, 1),
        }
