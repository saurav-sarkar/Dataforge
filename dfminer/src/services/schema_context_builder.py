"""
DFMiner — Schema Context Builder
Converts cached schema metadata into training documents and embeddings
for RAG-powered SQL generation.

Flow:
1. Read tables/columns from schema_cache (Redis)
2. Generate structured text documents per table
3. Store in training corpus (dfminer_ai_training_corpus)
4. Create embeddings via EmbeddingService (dfminer_ai_embeddings)
"""
from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from src.models.ai_training_corpus import DFMinerAITrainingCorpus
from src.services.embedding_service import EmbeddingService
from src.services.schema_cache import schema_cache

logger = logging.getLogger(__name__)


class SchemaContextBuilder:
    """Builds RAG-ready documents from Oracle Fusion schema metadata."""

    def __init__(self, db: Session):
        self.db = db
        self.embedding_svc = EmbeddingService(db)

    def index_connection_schema(
        self,
        connection_id: str,
        user_id: str | None = None,
    ) -> dict[str, int]:
        """Index all cached schema metadata for a connection.

        Creates training corpus documents and embeddings for:
        - Each table (name, module, description)
        - Each table's columns (name, type, nullable)
        - Inferred relationships (FK patterns)

        Returns counts: {tables_indexed, columns_indexed, embeddings_created}.
        """
        tables_data, _ = schema_cache.get_tables(connection_id)
        if not tables_data:
            logger.warning("No cached schema for connection %s", connection_id)
            return {"tables_indexed": 0, "columns_indexed": 0, "embeddings_created": 0}

        tables_indexed = 0
        columns_indexed = 0
        embeddings_created = 0

        for table in tables_data:
            table_name = table.get("table_name", "")
            if not table_name:
                continue

            module = table.get("module", "Unknown")

            # Build table document
            table_doc = self._build_table_doc(connection_id, table_name, module)

            # Upsert training corpus
            doc_id = f"table:{table_name}"
            corpus_doc = self._upsert_corpus(
                doc_type="table_doc",
                doc_id=doc_id,
                title=f"Table: {table_name} ({module})",
                text=table_doc,
                source="schema_extract",
                created_by=user_id,
                metadata={"connection_id": connection_id, "module": module},
            )
            tables_indexed += 1

            # Create embedding for this table document
            emb = self.embedding_svc.upsert_embedding(
                doc_type="table_doc",
                doc_id=doc_id,
                doc_text=table_doc,
                metadata={"connection_id": connection_id, "table": table_name},
            )
            if emb and emb.embedding is not None:
                embeddings_created += 1

            # Build column documents
            columns = schema_cache.get_columns(connection_id, table_name)
            if columns:
                col_count = len(columns)
                columns_indexed += col_count

                # Create column-level document
                col_doc = self._build_columns_doc(table_name, columns)
                col_doc_id = f"columns:{table_name}"
                self._upsert_corpus(
                    doc_type="column_doc",
                    doc_id=col_doc_id,
                    title=f"Columns: {table_name} ({col_count} columns)",
                    text=col_doc,
                    source="schema_extract",
                    created_by=user_id,
                    metadata={"connection_id": connection_id, "table": table_name, "column_count": col_count},
                )

                emb2 = self.embedding_svc.upsert_embedding(
                    doc_type="column_doc",
                    doc_id=col_doc_id,
                    doc_text=col_doc,
                    metadata={"connection_id": connection_id, "table": table_name},
                )
                if emb2 and emb2.embedding is not None:
                    embeddings_created += 1

        # Detect and index relationships
        rel_count = self._index_relationships(connection_id, tables_data, user_id)
        embeddings_created += rel_count

        self.db.commit()

        result = {
            "tables_indexed": tables_indexed,
            "columns_indexed": columns_indexed,
            "embeddings_created": embeddings_created,
        }
        logger.info("Schema indexing complete for %s: %s", connection_id, result)
        return result

    def get_relevant_context(
        self,
        question: str,
        connection_id: str | None = None,
        top_k: int = 8,
    ) -> str:
        """Retrieve the most relevant schema context for a user question.

        Uses hybrid search: embedding similarity + keyword matching.
        Returns a formatted context string for the LLM prompt.
        """
        results = self.embedding_svc.search_similar(
            query_text=question,
            top_k=top_k,
        )

        if not results:
            return ""

        # Build formatted context
        sections: list[str] = []
        for doc in results:
            sim = doc.get("similarity", 0)
            dtype = doc.get("doc_type", "")
            text = doc.get("text", "")
            if sim >= 0.3:  # Only include reasonably relevant docs
                sections.append(f"[{dtype}] (relevance: {sim:.2f})\n{text}")

        return "\n\n---\n\n".join(sections) if sections else ""

    # ── Private helpers ───────────────────────────────────────────────────

    def _build_table_doc(
        self,
        connection_id: str,
        table_name: str,
        module: str,
    ) -> str:
        """Build a natural language document describing a table."""
        columns = schema_cache.get_columns(connection_id, table_name)

        lines = [
            f"Table: {table_name}",
            f"Module: {module}",
        ]

        if columns:
            lines.append(f"Columns ({len(columns)}):")
            for col in columns[:30]:
                cname = col.get("column_name", "?")
                ctype = col.get("data_type", "?")
                nullable = "NULL" if col.get("is_nullable") else "NOT NULL"
                lines.append(f"  - {cname} {ctype} {nullable}")

        # Detect effective-dating pattern
        col_names = [c.get("column_name", "").upper() for c in (columns or [])]
        if "EFFECTIVE_START_DATE" in col_names and "EFFECTIVE_END_DATE" in col_names:
            lines.append("Note: This is an effective-dated table. Use SYSDATE between EFFECTIVE_START_DATE and EFFECTIVE_END_DATE.")

        # Common Oracle Fusion patterns
        if table_name.endswith("_F"):
            lines.append("Note: _F suffix indicates an effective-dated (Fusion) table.")
        elif table_name.endswith("_TL"):
            lines.append("Note: _TL suffix indicates a translation table. Join on LANGUAGE column.")
        elif table_name.endswith("_VL"):
            lines.append("Note: _VL suffix indicates a translated view (base + TL already joined).")

        return "\n".join(lines)

    def _build_columns_doc(
        self,
        table_name: str,
        columns: list[dict[str, Any]],
    ) -> str:
        """Build a detailed column-level document."""
        lines = [f"Column details for {table_name}:"]
        for col in columns:
            cname = col.get("column_name", "?")
            ctype = col.get("data_type", "?")
            nullable = "nullable" if col.get("is_nullable") else "required"
            lines.append(f"  {cname}: {ctype}, {nullable}")
        return "\n".join(lines)

    def _index_relationships(
        self,
        connection_id: str,
        tables: list[dict[str, Any]],
        user_id: str | None,
    ) -> int:
        """Detect and index foreign key relationships from column naming patterns.

        Oracle Fusion convention: columns ending in _ID often reference another table.
        e.g., PERSON_ID in PER_ALL_ASSIGNMENTS_F references PER_ALL_PEOPLE_F.
        """
        table_names = {t.get("table_name", "").upper() for t in tables}
        embeddings_created = 0

        # Collect FK-like columns across all tables
        relationships: list[str] = []
        for table in tables:
            tname = table.get("table_name", "")
            columns = schema_cache.get_columns(connection_id, tname)
            if not columns:
                continue
            for col in columns:
                cname = col.get("column_name", "").upper()
                if cname.endswith("_ID") and cname not in ("ID", "OBJECT_ID", "ROW_ID"):
                    # Infer referenced table from column name
                    ref_base = cname[:-3]  # Remove _ID
                    # Try common table patterns
                    for suffix in ("", "_F", "_TL", "_VL", "S"):
                        candidate = ref_base + suffix
                        if candidate in table_names and candidate != tname.upper():
                            relationships.append(
                                f"{tname}.{cname} → {candidate} (inferred from column name)"
                            )
                            break

        if relationships:
            rel_text = "Inferred table relationships:\n" + "\n".join(relationships[:100])
            doc_id = f"relationships:{connection_id}"
            self._upsert_corpus(
                doc_type="relationship_doc",
                doc_id=doc_id,
                title=f"Relationships for connection {connection_id[:8]}",
                text=rel_text,
                source="schema_extract",
                created_by=user_id,
                metadata={"connection_id": connection_id, "count": len(relationships)},
            )
            emb = self.embedding_svc.upsert_embedding(
                doc_type="relationship_doc",
                doc_id=doc_id,
                doc_text=rel_text,
                metadata={"connection_id": connection_id},
            )
            if emb and emb.embedding is not None:
                embeddings_created += 1

        return embeddings_created

    def _upsert_corpus(
        self,
        doc_type: str,
        doc_id: str,
        title: str,
        text: str,
        source: str,
        created_by: str | None,
        metadata: dict[str, Any] | None = None,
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
            is_approved=True if source == "schema_extract" else False,
            created_by=created_by,
        )
        self.db.add(doc)
        self.db.flush()
        return doc
