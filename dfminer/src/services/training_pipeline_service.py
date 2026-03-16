"""
DFMiner — Training Pipeline Service
Orchestrates training data generation from multiple sources:
1. Schema metadata → table/column/relationship docs + embeddings
2. Saved queries → template docs + embeddings
3. Query history → high-rated query pairs + embeddings
4. Re-embedding of all approved corpus docs

All heavy operations return counts/stats synchronously but can also be
invoked as Celery tasks for background execution.
"""
from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.core.config import settings
from src.models.ai_embedding import DFMinerAIEmbedding
from src.models.ai_feedback import DFMinerAIFeedback  # noqa: F401 — must import before DFMinerAIQuery for relationship resolution
from src.models.ai_query import DFMinerAIQuery
from src.models.ai_training_corpus import DFMinerAITrainingCorpus
from src.models.saved_query import DFMinerSavedQuery
from src.services.embedding_service import EmbeddingService
from src.services.schema_context_builder import SchemaContextBuilder

logger = logging.getLogger(__name__)


class TrainingPipelineService:
    """Orchestrates the full training data pipeline."""

    def __init__(self, db: Session):
        self.db = db
        self.embedding_svc = EmbeddingService(db)
        self.schema_builder = SchemaContextBuilder(db)

    def train_from_schema(
        self,
        connection_id: str,
        user_id: str | None = None,
    ) -> dict[str, int]:
        """Index schema metadata for a connection.

        Delegates to SchemaContextBuilder.index_connection_schema().
        """
        return self.schema_builder.index_connection_schema(
            connection_id=connection_id,
            user_id=user_id,
        )

    def train_from_saved_queries(
        self,
        connection_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, int]:
        """Extract saved queries and create template_doc training documents.

        For each saved query:
        1. Build a template document: name + description + SQL
        2. Upsert into training corpus as template_doc
        3. Create embedding for semantic search

        Returns: {templates_created, embeddings_created}
        """
        query = self.db.query(DFMinerSavedQuery)

        if connection_id:
            query = query.filter(DFMinerSavedQuery.connection_id == connection_id)
        if user_id:
            query = query.filter(DFMinerSavedQuery.user_id == user_id)

        # Only index shared queries or queries owned by the training user
        saved_queries = query.all()

        templates_created = 0
        embeddings_created = 0

        for sq in saved_queries:
            doc_id = f"template:{sq.id}"
            text = self._build_template_doc(sq)

            # Upsert corpus doc
            self._upsert_corpus(
                doc_type="template_doc",
                doc_id=doc_id,
                title=f"Template: {sq.name}",
                text=text,
                source="template",
                created_by=user_id,
                metadata={
                    "saved_query_id": str(sq.id),
                    "connection_id": str(sq.connection_id) if sq.connection_id else None,
                    "folder": sq.folder,
                    "is_shared": sq.is_shared,
                },
            )
            templates_created += 1

            # Create embedding
            emb = self.embedding_svc.upsert_embedding(
                doc_type="template_doc",
                doc_id=doc_id,
                doc_text=text,
                metadata={
                    "saved_query_id": str(sq.id),
                    "connection_id": str(sq.connection_id) if sq.connection_id else None,
                },
            )
            if emb and emb.embedding is not None:
                embeddings_created += 1

        self.db.commit()

        result = {
            "templates_created": templates_created,
            "embeddings_created": embeddings_created,
        }
        logger.info("Saved query training complete: %s", result)
        return result

    def train_from_history(
        self,
        connection_id: str | None = None,
        min_rating: int = 1,
        user_id: str | None = None,
    ) -> dict[str, int]:
        """Mine query history for high-rated queries and create query_pair docs.

        Finds AI queries with correctness_score >= min_rating and creates
        training documents from the question→SQL pairs.

        Returns: {pairs_created, embeddings_created}
        """
        query = (
            self.db.query(DFMinerAIQuery)
            .filter(
                DFMinerAIQuery.correctness_score >= min_rating,
                DFMinerAIQuery.generated_sql.isnot(None),
            )
        )

        if connection_id:
            query = query.filter(DFMinerAIQuery.connection_id == connection_id)

        ai_queries = query.all()

        pairs_created = 0
        embeddings_created = 0

        for aq in ai_queries:
            doc_id = f"query_pair:history:{aq.id}"

            # Check if already exists
            existing = (
                self.db.query(DFMinerAITrainingCorpus)
                .filter(
                    DFMinerAITrainingCorpus.doc_type == "query_pair",
                    DFMinerAITrainingCorpus.doc_id == doc_id,
                )
                .first()
            )
            if existing:
                continue  # Already mined

            text = f"Question: {aq.question}\nSQL: {aq.generated_sql}"

            self._upsert_corpus(
                doc_type="query_pair",
                doc_id=doc_id,
                title=f"Mined query: {aq.question[:80]}",
                text=text,
                source="approved_query",
                created_by=user_id,
                metadata={
                    "ai_query_id": str(aq.id),
                    "connection_id": str(aq.connection_id) if aq.connection_id else None,
                    "source_type": "history_mining",
                    "correctness_score": aq.correctness_score,
                    "tables_used": aq.tables_used,
                },
                auto_approve=True,  # High-rated → auto-approved
            )
            pairs_created += 1

            # Create embedding
            emb = self.embedding_svc.upsert_embedding(
                doc_type="query_pair",
                doc_id=doc_id,
                doc_text=text,
                metadata={
                    "ai_query_id": str(aq.id),
                    "connection_id": str(aq.connection_id) if aq.connection_id else None,
                },
            )
            if emb and emb.embedding is not None:
                embeddings_created += 1

        self.db.commit()

        result = {
            "pairs_created": pairs_created,
            "embeddings_created": embeddings_created,
        }
        logger.info("History training complete: %s", result)
        return result

    def train_vanna_from_schema(
        self,
        connection_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Train Vanna's RAG store from multiple sources.

        Phase 1: FUSION_TABLES catalog (119 tables) — table DDL with name + module + description
        Phase 2: SUPPLIER_COLUMNS constant — detailed DDL for POZ_SUPPLIERS with 50 real columns
        Phase 3: Schema cache columns — full DDL for tables with cached column details
        Phase 4: Approved query pairs from training corpus

        Returns: {ddl_trained, doc_trained, qsql_trained, errors}
        """
        from src.services.vanna_engine import (
            VannaEngineFactory,
            build_oracle_table_ddl,
            build_oracle_module_doc,
            SUPPLIER_COLUMNS,
        )
        from src.services.fusion_catalog import FUSION_TABLES
        from src.services.schema_cache import schema_cache

        vn = VannaEngineFactory.create(
            db=self.db,
            connection_id=connection_id,
        )

        ddl_trained = 0
        doc_trained = 0
        qsql_trained = 0
        errors: list[str] = []

        # ── Phase 1: Train DDL from Fusion catalog (119 tables) ──────────
        modules: dict[str, list[tuple[str, str]]] = {}
        for table_name, module, description in FUSION_TABLES:
            try:
                # Check if schema cache has columns for this table
                columns = None
                if connection_id:
                    cached_cols = schema_cache.get_columns(connection_id, table_name)
                    if cached_cols:
                        columns = cached_cols

                ddl = build_oracle_table_ddl(table_name, module, description, columns)
                vn.add_ddl(ddl)
                ddl_trained += 1

                # Group by module for doc generation
                modules.setdefault(module, []).append((table_name, description))
            except Exception as exc:
                errors.append(f"DDL:{table_name}: {exc}")

        # ── Phase 2: Inject detailed Supplier DDL with real columns ──────
        try:
            supplier_cols = [
                {"column_name": col, "data_type": "VARCHAR2(240)", "is_nullable": True}
                for col in SUPPLIER_COLUMNS
            ]
            supplier_ddl = build_oracle_table_ddl(
                "POZ_SUPPLIERS",
                "PO",
                "Suppliers master — with known columns from Oracle Fusion export",
                supplier_cols,
            )
            vn.add_ddl(supplier_ddl)
            ddl_trained += 1

            # Also train the supplier sites table with common site columns
            site_cols = [
                c for c in SUPPLIER_COLUMNS
                if c.startswith("SITE_") or c in (
                    "VENDOR_SITE_ID", "VENDOR_SITE_CODE",
                    "ADDRESS1", "ADDRESS2", "ADDRESS3", "ADDRESS4",
                    "CITY", "POSTAL_CODE", "STATE", "COUNTRY",
                    "FAX_NUMBER", "EMAIL_ADDRESS", "PHONE_NUMBER",
                )
            ]
            site_col_defs = [
                {"column_name": col, "data_type": "VARCHAR2(240)", "is_nullable": True}
                for col in site_cols
            ]
            sites_ddl = build_oracle_table_ddl(
                "POZ_SUPPLIER_SITES_ALL_M",
                "PO",
                "Supplier sites (merged) — with known site-level columns",
                site_col_defs,
            )
            vn.add_ddl(sites_ddl)
            ddl_trained += 1
        except Exception as exc:
            errors.append(f"DDL:SUPPLIER_COLUMNS: {exc}")

        # ── Phase 3: Module documentation ────────────────────────────────
        for module, tables in modules.items():
            try:
                doc = build_oracle_module_doc(module, tables)
                vn.add_documentation(doc)
                doc_trained += 1
            except Exception as exc:
                errors.append(f"DOC:{module}: {exc}")

        # ── Phase 4: Approved query pairs from training corpus ───────────
        approved_pairs = (
            self.db.query(DFMinerAITrainingCorpus)
            .filter(
                DFMinerAITrainingCorpus.doc_type == "query_pair",
                DFMinerAITrainingCorpus.is_approved.is_(True),
            )
            .all()
        )
        for pair in approved_pairs:
            try:
                # Parse "Question: ...\nSQL: ..." format
                text = pair.text
                if "\nSQL:" in text:
                    parts = text.split("\nSQL:", 1)
                    question = parts[0].replace("Question:", "").strip()
                    sql = parts[1].strip()
                    vn.add_question_sql(question, sql)
                    qsql_trained += 1
            except Exception as exc:
                errors.append(f"QSQL:{pair.doc_id}: {exc}")

        self.db.commit()

        result = {
            "ddl_trained": ddl_trained,
            "doc_trained": doc_trained,
            "qsql_trained": qsql_trained,
            "errors": errors,
        }
        logger.info("Vanna training complete: %s", result)
        return result

    def reembed_all(self) -> dict[str, int]:
        """Re-generate embeddings for all approved training corpus documents.

        Used for periodic refresh (e.g., when embedding model is updated)
        or when new documents have been approved.

        Returns: {docs_processed, embeddings_created, errors}
        """
        approved_docs = (
            self.db.query(DFMinerAITrainingCorpus)
            .filter(DFMinerAITrainingCorpus.is_approved.is_(True))
            .all()
        )

        docs_processed = 0
        embeddings_created = 0
        errors = 0

        for doc in approved_docs:
            try:
                emb = self.embedding_svc.upsert_embedding(
                    doc_type=doc.doc_type,
                    doc_id=doc.doc_id,
                    doc_text=doc.text,
                    metadata={
                        "corpus_id": str(doc.id),
                        "source": doc.source,
                    },
                )
                docs_processed += 1
                if emb and emb.embedding is not None:
                    embeddings_created += 1
            except Exception as exc:
                errors += 1
                logger.warning(
                    "Failed to embed doc %s/%s: %s", doc.doc_type, doc.doc_id, exc
                )

        self.db.commit()

        result = {
            "docs_processed": docs_processed,
            "embeddings_created": embeddings_created,
            "errors": errors,
        }
        logger.info("Re-embedding complete: %s", result)
        return result

    def get_training_stats(self) -> dict[str, Any]:
        """Get training pipeline statistics."""
        # Corpus stats by type
        corpus_stats = (
            self.db.query(
                DFMinerAITrainingCorpus.doc_type,
                func.count(DFMinerAITrainingCorpus.id).label("count"),
                func.count(
                    func.nullif(DFMinerAITrainingCorpus.is_approved, False)
                ).label("approved"),
            )
            .group_by(DFMinerAITrainingCorpus.doc_type)
            .all()
        )

        # Embedding stats
        embedding_stats = self.embedding_svc.get_embedding_stats()

        # Query stats
        total_queries = self.db.query(func.count(DFMinerAIQuery.id)).scalar() or 0
        rated_queries = (
            self.db.query(func.count(DFMinerAIQuery.id))
            .filter(DFMinerAIQuery.correctness_score.isnot(None))
            .scalar() or 0
        )

        return {
            "corpus": {
                "by_type": [
                    {
                        "doc_type": row.doc_type,
                        "count": row.count,
                        "approved": row.approved,
                    }
                    for row in corpus_stats
                ],
                "total": sum(row.count for row in corpus_stats),
            },
            "embeddings": embedding_stats,
            "queries": {
                "total": total_queries,
                "rated": rated_queries,
            },
        }

    def _build_template_doc(self, saved_query: DFMinerSavedQuery) -> str:
        """Build a template document from a saved query."""
        lines = [
            f"Template: {saved_query.name}",
        ]
        if saved_query.description:
            lines.append(f"Description: {saved_query.description}")
        if saved_query.folder:
            lines.append(f"Category: {saved_query.folder}")
        lines.append(f"SQL:\n{saved_query.sql_text}")
        return "\n".join(lines)

    def _upsert_corpus(
        self,
        doc_type: str,
        doc_id: str,
        title: str,
        text: str,
        source: str,
        created_by: str | None,
        metadata: dict[str, Any] | None = None,
        auto_approve: bool = False,
    ) -> DFMinerAITrainingCorpus:
        """Create or update a training corpus document."""
        existing = (
            self.db.query(DFMinerAITrainingCorpus)
            .filter(
                DFMinerAITrainingCorpus.doc_type == doc_type,
                DFMinerAITrainingCorpus.doc_id == doc_id,
            )
            .first()
        )

        if existing:
            existing.title = title
            existing.text = text
            existing.doc_metadata = metadata
            self.db.flush()
            return existing

        doc = DFMinerAITrainingCorpus(
            doc_type=doc_type,
            doc_id=doc_id,
            title=title,
            text=text,
            doc_metadata=metadata,
            source=source,
            is_approved=auto_approve,
            created_by=created_by,
        )
        self.db.add(doc)
        self.db.flush()
        return doc
