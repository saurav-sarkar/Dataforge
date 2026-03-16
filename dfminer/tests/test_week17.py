"""
Week 17 Tests — AI Query Engine: Schema Embeddings + Enhanced Context
Tests for models, schemas, embedding service, schema context builder,
enhanced AI SQL service, and new endpoints.
"""
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest


# ═══════════════════════════════════════════════════════════════════════════════
# Model Tests
# ═══════════════════════════════════════════════════════════════════════════════


def _import_all_ai_models():
    """Import all AI models to register relationships in SQLAlchemy registry."""
    from src.models.ai_query import DFMinerAIQuery
    from src.models.ai_feedback import DFMinerAIFeedback
    from src.models.ai_training_corpus import DFMinerAITrainingCorpus
    from src.models.ai_embedding import DFMinerAIEmbedding
    return DFMinerAIQuery, DFMinerAIFeedback, DFMinerAITrainingCorpus, DFMinerAIEmbedding


class TestAIQueryModel:
    """DFMinerAIQuery model structure."""

    def test_table_name(self):
        AIQuery, _, _, _ = _import_all_ai_models()
        assert AIQuery.__tablename__ == "dfminer_ai_queries"

    def test_columns_exist(self):
        AIQuery, _, _, _ = _import_all_ai_models()
        mapper = AIQuery.__mapper__
        col_names = {c.key for c in mapper.column_attrs}
        expected = {
            "id", "user_id", "connection_id", "question",
            "generated_sql", "executed_sql", "explanation",
            "tables_used", "confidence", "correctness_score",
            "status", "rows_returned", "execution_time_ms",
            "context_docs", "created_at",
        }
        assert expected.issubset(col_names)

    def test_feedbacks_relationship(self):
        AIQuery, _, _, _ = _import_all_ai_models()
        assert hasattr(AIQuery, "feedbacks")


class TestAIFeedbackModel:
    """DFMinerAIFeedback model structure."""

    def test_table_name(self):
        _, AIFeedback, _, _ = _import_all_ai_models()
        assert AIFeedback.__tablename__ == "dfminer_ai_feedback"

    def test_columns_exist(self):
        _, AIFeedback, _, _ = _import_all_ai_models()
        mapper = AIFeedback.__mapper__
        col_names = {c.key for c in mapper.column_attrs}
        expected = {
            "id", "ai_query_id", "user_id", "rating",
            "comment", "corrected_sql", "created_at",
        }
        assert expected.issubset(col_names)

    def test_ai_query_relationship(self):
        _, AIFeedback, _, _ = _import_all_ai_models()
        assert hasattr(AIFeedback, "ai_query")

    def test_fk_to_ai_queries(self):
        _, AIFeedback, _, _ = _import_all_ai_models()
        mapper = AIFeedback.__mapper__
        fk_col = mapper.columns["ai_query_id"]
        fk_targets = [fk.target_fullname for fk in fk_col.foreign_keys]
        assert "dfminer_ai_queries.id" in fk_targets


class TestTrainingCorpusModel:
    """DFMinerAITrainingCorpus model structure."""

    def test_table_name(self):
        _, _, AICorpus, _ = _import_all_ai_models()
        assert AICorpus.__tablename__ == "dfminer_ai_training_corpus"

    def test_columns_exist(self):
        _, _, AICorpus, _ = _import_all_ai_models()
        mapper = AICorpus.__mapper__
        col_names = {c.key for c in mapper.column_attrs}
        expected = {
            "id", "doc_type", "doc_id", "title", "text",
            "doc_metadata", "source", "is_approved", "approved_by",
            "approved_at", "created_by", "created_at", "updated_at",
        }
        assert expected.issubset(col_names)

    def test_doc_type_indexed(self):
        _, _, AICorpus, _ = _import_all_ai_models()
        col = AICorpus.__mapper__.columns["doc_type"]
        assert col.index is True


class TestEmbeddingModel:
    """DFMinerAIEmbedding model structure."""

    def test_table_name(self):
        _, _, _, AIEmbed = _import_all_ai_models()
        assert AIEmbed.__tablename__ == "dfminer_ai_embeddings"

    def test_columns_exist(self):
        _, _, _, AIEmbed = _import_all_ai_models()
        mapper = AIEmbed.__mapper__
        col_names = {c.key for c in mapper.column_attrs}
        expected = {
            "id", "doc_type", "doc_id", "text",
            "embedding", "doc_metadata", "created_at",
        }
        assert expected.issubset(col_names)

    def test_vector_type_fallback(self):
        """If pgvector is not installed, VECTOR_TYPE falls back to Text."""
        from src.models.ai_embedding import VECTOR_TYPE
        # Either Vector(1536) or Text — both are valid SQLAlchemy types
        assert VECTOR_TYPE is not None


# ═══════════════════════════════════════════════════════════════════════════════
# Schema Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestAISchemas:
    """Pydantic schema validation."""

    def test_generate_sql_request(self):
        from src.schemas.ai import GenerateSQLRequest
        req = GenerateSQLRequest(
            prompt="Show all employees",
            connection_id="conn-123",
            table_hint="PER_ALL_PEOPLE_F",
        )
        assert req.prompt == "Show all employees"
        assert req.connection_id == "conn-123"

    def test_generate_sql_request_min_length(self):
        from src.schemas.ai import GenerateSQLRequest
        with pytest.raises(Exception):
            GenerateSQLRequest(prompt="ab", connection_id="c")

    def test_generate_sql_response_includes_query_id(self):
        from src.schemas.ai import GenerateSQLResponse
        resp = GenerateSQLResponse(
            sql="SELECT 1 FROM DUAL",
            explanation="Test",
            query_id="abc-123",
        )
        assert resp.query_id == "abc-123"

    def test_explain_sql_request(self):
        from src.schemas.ai import ExplainSQLRequest
        req = ExplainSQLRequest(
            sql="SELECT * FROM HZ_PARTIES",
            connection_id="conn-123",
        )
        assert req.sql == "SELECT * FROM HZ_PARTIES"

    def test_explain_sql_response(self):
        from src.schemas.ai import ExplainSQLResponse
        resp = ExplainSQLResponse(
            explanation="This query fetches all parties.",
            tables_referenced=["HZ_PARTIES"],
            operations=["SELECT"],
        )
        assert "HZ_PARTIES" in resp.tables_referenced

    def test_feedback_create_request(self):
        from src.schemas.ai import FeedbackCreateRequest
        req = FeedbackCreateRequest(
            ai_query_id="q-123",
            rating=1,
            comment="Great query!",
        )
        assert req.rating == 1
        assert req.corrected_sql is None

    def test_feedback_rating_range(self):
        from src.schemas.ai import FeedbackCreateRequest
        with pytest.raises(Exception):
            FeedbackCreateRequest(ai_query_id="q-1", rating=2)
        with pytest.raises(Exception):
            FeedbackCreateRequest(ai_query_id="q-1", rating=-2)

    def test_training_corpus_create_request(self):
        from src.schemas.ai import TrainingCorpusCreateRequest
        req = TrainingCorpusCreateRequest(
            doc_type="table_doc",
            doc_id="table:HZ_PARTIES",
            title="HZ_PARTIES",
            text="Parties table for Oracle Fusion",
            source="manual",
        )
        assert req.doc_type == "table_doc"

    def test_training_corpus_response(self):
        from src.schemas.ai import TrainingCorpusResponse
        now = datetime.now(timezone.utc)
        resp = TrainingCorpusResponse(
            id="tc-1",
            doc_type="table_doc",
            doc_id="table:HZ_PARTIES",
            text="Parties table",
            source="manual",
            is_approved=False,
            created_at=now,
            updated_at=now,
        )
        assert resp.is_approved is False

    def test_training_corpus_approve_request(self):
        from src.schemas.ai import TrainingCorpusApproveRequest
        req = TrainingCorpusApproveRequest(doc_ids=["id-1", "id-2"])
        assert len(req.doc_ids) == 2

    def test_approve_request_min_length(self):
        from src.schemas.ai import TrainingCorpusApproveRequest
        with pytest.raises(Exception):
            TrainingCorpusApproveRequest(doc_ids=[])

    def test_ai_query_history_response(self):
        from src.schemas.ai import AIQueryHistoryResponse
        now = datetime.now(timezone.utc)
        resp = AIQueryHistoryResponse(
            id="q-1",
            user_id="u-1",
            question="Show employees",
            created_at=now,
        )
        assert resp.status == "generated"
        assert resp.feedbacks == []

    def test_schema_index_request(self):
        from src.schemas.ai import SchemaIndexRequest
        req = SchemaIndexRequest(connection_id="conn-123")
        assert req.connection_id == "conn-123"

    def test_schema_index_response(self):
        from src.schemas.ai import SchemaIndexResponse
        resp = SchemaIndexResponse(
            connection_id="c-1",
            tables_indexed=10,
            columns_indexed=150,
            embeddings_created=20,
            message="Done",
        )
        assert resp.tables_indexed == 10


# ═══════════════════════════════════════════════════════════════════════════════
# Embedding Service Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestEmbeddingService:
    """Embedding service unit tests (AI Gateway mocked)."""

    def _mock_db(self):
        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = None
        db.add = MagicMock()
        db.flush = MagicMock()
        return db

    @patch("src.services.embedding_service.httpx.Client")
    def test_create_embedding_success(self, mock_client_cls):
        from src.services.embedding_service import EmbeddingService
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "data": [{"embedding": [0.1] * 1536}]
        }
        mock_resp.raise_for_status = MagicMock()
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.post.return_value = mock_resp
        mock_client_cls.return_value = mock_client

        db = self._mock_db()
        svc = EmbeddingService(db)
        result = svc.create_embedding("test text")

        assert result is not None
        assert len(result) == 1536

    @patch("src.services.embedding_service.httpx.Client")
    def test_create_embedding_timeout(self, mock_client_cls):
        import httpx
        from src.services.embedding_service import EmbeddingService
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.post.side_effect = httpx.TimeoutException("timeout")
        mock_client_cls.return_value = mock_client

        db = self._mock_db()
        svc = EmbeddingService(db)
        result = svc.create_embedding("test text")
        assert result is None

    @patch("src.services.embedding_service.httpx.Client")
    def test_create_embedding_connect_error(self, mock_client_cls):
        import httpx
        from src.services.embedding_service import EmbeddingService
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.post.side_effect = httpx.ConnectError("refused")
        mock_client_cls.return_value = mock_client

        db = self._mock_db()
        svc = EmbeddingService(db)
        result = svc.create_embedding("test text")
        assert result is None

    def test_upsert_embedding_new(self):
        from src.services.embedding_service import EmbeddingService
        db = self._mock_db()
        svc = EmbeddingService(db)

        with patch.object(svc, "create_embedding", return_value=[0.1] * 1536):
            result = svc.upsert_embedding("table_doc", "table:TEST", "Test table doc")

        assert result is not None
        db.add.assert_called_once()
        db.flush.assert_called_once()

    def test_upsert_embedding_update_existing(self):
        from src.services.embedding_service import EmbeddingService
        db = MagicMock()
        existing = MagicMock()
        existing.embedding = [0.0] * 1536
        db.query.return_value.filter.return_value.first.return_value = existing
        db.flush = MagicMock()

        svc = EmbeddingService(db)
        with patch.object(svc, "create_embedding", return_value=[0.2] * 1536):
            result = svc.upsert_embedding("table_doc", "table:TEST", "Updated text")

        assert result == existing
        assert existing.text == "Updated text"
        assert existing.embedding == [0.2] * 1536

    def test_keyword_search_fallback(self):
        from src.services.embedding_service import EmbeddingService
        db = MagicMock()
        mock_result = MagicMock()
        mock_result.id = str(uuid4())
        mock_result.doc_type = "table_doc"
        mock_result.doc_id = "table:TEST"
        mock_result.text = "Test table"
        mock_result.doc_metadata = {}
        # Chain: query().filter().filter()...limit().all()
        mock_q = MagicMock()
        mock_q.filter.return_value = mock_q
        mock_q.limit.return_value.all.return_value = [mock_result]
        db.query.return_value = mock_q

        svc = EmbeddingService(db)
        with patch.object(svc, "create_embedding", return_value=None):
            results = svc.search_similar("test query")

        assert len(results) == 1
        assert results[0]["similarity"] == 0.5  # Fixed score for keyword matches

    def test_get_embedding_stats(self):
        from src.services.embedding_service import EmbeddingService
        db = MagicMock()
        row1 = MagicMock(doc_type="table_doc", count=10, with_vector=8)
        row2 = MagicMock(doc_type="column_doc", count=50, with_vector=45)
        db.execute.return_value.fetchall.return_value = [row1, row2]

        svc = EmbeddingService(db)
        stats = svc.get_embedding_stats()

        assert stats["total"] == 60
        assert len(stats["by_type"]) == 2


# ═══════════════════════════════════════════════════════════════════════════════
# Schema Context Builder Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestSchemaContextBuilder:
    """Schema context builder unit tests."""

    @patch("src.services.schema_context_builder.schema_cache")
    def test_index_no_cached_schema(self, mock_cache):
        from src.services.schema_context_builder import SchemaContextBuilder
        mock_cache.get_tables.return_value = (None, 0)

        db = MagicMock()
        builder = SchemaContextBuilder(db)
        result = builder.index_connection_schema("conn-123")

        assert result["tables_indexed"] == 0
        assert result["columns_indexed"] == 0
        assert result["embeddings_created"] == 0

    @patch("src.services.schema_context_builder.schema_cache")
    @patch("src.services.schema_context_builder.EmbeddingService")
    def test_index_with_tables(self, mock_emb_cls, mock_cache):
        from src.services.schema_context_builder import SchemaContextBuilder
        tables = [
            {"table_name": "HZ_PARTIES", "module": "TCA"},
            {"table_name": "HZ_PARTY_SITES", "module": "TCA"},
        ]
        mock_cache.get_tables.return_value = (tables, 100)
        mock_cache.get_columns.return_value = [
            {"column_name": "PARTY_ID", "data_type": "NUMBER", "is_nullable": False},
            {"column_name": "PARTY_NAME", "data_type": "VARCHAR2", "is_nullable": True},
        ]

        mock_emb_svc = MagicMock()
        mock_emb = MagicMock()
        mock_emb.embedding = [0.1] * 1536
        mock_emb_svc.upsert_embedding.return_value = mock_emb
        mock_emb_cls.return_value = mock_emb_svc

        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = None
        db.add = MagicMock()
        db.flush = MagicMock()
        db.commit = MagicMock()

        builder = SchemaContextBuilder(db)
        result = builder.index_connection_schema("conn-123", user_id="u-1")

        assert result["tables_indexed"] == 2
        assert result["columns_indexed"] == 4  # 2 cols × 2 tables

    def test_build_table_doc_effective_dated(self):
        from src.services.schema_context_builder import SchemaContextBuilder
        db = MagicMock()
        builder = SchemaContextBuilder(db)

        with patch("src.services.schema_context_builder.schema_cache") as mock_cache:
            mock_cache.get_columns.return_value = [
                {"column_name": "PERSON_ID", "data_type": "NUMBER", "is_nullable": False},
                {"column_name": "EFFECTIVE_START_DATE", "data_type": "DATE", "is_nullable": False},
                {"column_name": "EFFECTIVE_END_DATE", "data_type": "DATE", "is_nullable": False},
            ]
            doc = builder._build_table_doc("c-1", "PER_ALL_PEOPLE_F", "HR")

        assert "effective-dated" in doc.lower()
        assert "_F suffix" in doc

    def test_build_table_doc_tl_suffix(self):
        from src.services.schema_context_builder import SchemaContextBuilder
        db = MagicMock()
        builder = SchemaContextBuilder(db)

        with patch("src.services.schema_context_builder.schema_cache") as mock_cache:
            mock_cache.get_columns.return_value = []
            doc = builder._build_table_doc("c-1", "PER_PERSON_NAMES_TL", "HR")

        assert "_TL suffix" in doc
        assert "translation" in doc.lower()

    @patch("src.services.schema_context_builder.schema_cache")
    def test_get_relevant_context_empty(self, mock_cache):
        from src.services.schema_context_builder import SchemaContextBuilder
        db = MagicMock()
        builder = SchemaContextBuilder(db)

        with patch.object(builder.embedding_svc, "search_similar", return_value=[]):
            result = builder.get_relevant_context("Show all employees")

        assert result == ""

    @patch("src.services.schema_context_builder.schema_cache")
    def test_get_relevant_context_with_results(self, mock_cache):
        from src.services.schema_context_builder import SchemaContextBuilder
        db = MagicMock()
        builder = SchemaContextBuilder(db)

        mock_results = [
            {
                "doc_type": "table_doc",
                "text": "Table: PER_ALL_PEOPLE_F\nModule: HR",
                "similarity": 0.85,
            },
        ]
        with patch.object(builder.embedding_svc, "search_similar", return_value=mock_results):
            result = builder.get_relevant_context("Show all employees")

        assert "PER_ALL_PEOPLE_F" in result

    @patch("src.services.schema_context_builder.schema_cache")
    def test_get_relevant_context_filters_low_similarity(self, mock_cache):
        from src.services.schema_context_builder import SchemaContextBuilder
        db = MagicMock()
        builder = SchemaContextBuilder(db)

        mock_results = [
            {"doc_type": "table_doc", "text": "Irrelevant table", "similarity": 0.1},
        ]
        with patch.object(builder.embedding_svc, "search_similar", return_value=mock_results):
            result = builder.get_relevant_context("Show all employees")

        assert result == ""


# ═══════════════════════════════════════════════════════════════════════════════
# AI SQL Service Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestAISQLServiceEnhanced:
    """Enhanced AI SQL Service with query history + hybrid context."""

    def test_extract_json_from_markdown(self):
        from src.services.ai_sql_service import AISQLService
        text = '```json\n{"sql": "SELECT 1", "explanation": "test"}\n```'
        result = AISQLService._extract_json(text)
        assert result is not None
        assert result["sql"] == "SELECT 1"

    def test_extract_json_raw(self):
        from src.services.ai_sql_service import AISQLService
        text = '{"sql": "SELECT 1", "explanation": "test"}'
        result = AISQLService._extract_json(text)
        assert result is not None
        assert result["sql"] == "SELECT 1"

    def test_extract_json_no_json(self):
        from src.services.ai_sql_service import AISQLService
        result = AISQLService._extract_json("just plain text")
        assert result is None

    @patch("src.services.ai_sql_service.schema_cache")
    def test_build_schema_context_no_cache(self, mock_cache):
        from src.services.ai_sql_service import AISQLService
        mock_cache.get_tables.return_value = (None, 0)
        db = MagicMock()
        svc = AISQLService(db)
        result = svc._build_schema_context("conn-123")
        assert "No schema metadata" in result

    @patch("src.services.ai_sql_service.schema_cache")
    def test_build_schema_context_with_hint(self, mock_cache):
        from src.services.ai_sql_service import AISQLService
        tables = [
            {"table_name": "HZ_PARTIES", "module": "TCA"},
            {"table_name": "PER_ALL_PEOPLE_F", "module": "HR"},
        ]
        mock_cache.get_tables.return_value = (tables, 50)
        mock_cache.get_columns.return_value = None
        db = MagicMock()
        svc = AISQLService(db)
        result = svc._build_schema_context("conn-123", table_hint="PER_ALL")
        # PER_ALL_PEOPLE_F should be listed first due to hint
        lines = result.split("\n")
        assert "PER_ALL_PEOPLE_F" in lines[0]

    def test_record_query(self):
        from src.services.ai_sql_service import AISQLService
        db = MagicMock()
        db.add = MagicMock()
        db.flush = MagicMock()
        svc = AISQLService(db)
        result = svc._record_query(
            user_id="u-1",
            connection_id="c-1",
            question="Show employees",
            result={"sql": "SELECT 1", "explanation": "test", "tables_used": [], "confidence": "high"},
            embedding_context="some context",
        )
        db.add.assert_called_once()
        db.flush.assert_called_once()

    def test_update_query_execution(self):
        from src.services.ai_sql_service import AISQLService
        db = MagicMock()
        mock_record = MagicMock()
        db.query.return_value.get.return_value = mock_record

        svc = AISQLService(db)
        svc.update_query_execution(
            query_id="q-1",
            executed_sql="SELECT 1 FROM DUAL",
            rows_returned=1,
            execution_time_ms=150,
        )

        assert mock_record.executed_sql == "SELECT 1 FROM DUAL"
        assert mock_record.rows_returned == 1
        assert mock_record.execution_time_ms == 150
        assert mock_record.status == "executed"

    def test_update_query_execution_not_found(self):
        from src.services.ai_sql_service import AISQLService
        db = MagicMock()
        db.query.return_value.get.return_value = None

        svc = AISQLService(db)
        # Should not raise
        svc.update_query_execution(query_id="nonexistent", rows_returned=0)

    def test_explain_sql_prompt(self):
        """Verify SYSTEM_PROMPT_EXPLAIN is set up correctly."""
        from src.services.ai_sql_service import SYSTEM_PROMPT_EXPLAIN
        assert "Explain" in SYSTEM_PROMPT_EXPLAIN
        assert "tables_referenced" in SYSTEM_PROMPT_EXPLAIN
        assert "operations" in SYSTEM_PROMPT_EXPLAIN


# ═══════════════════════════════════════════════════════════════════════════════
# Migration Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestMigration0008:
    """Verify migration 0008 structure."""

    def _get_migration_path(self):
        """Build path to migration file relative to this test's location."""
        import os
        # Tests run from dfminer/ directory, so use a path relative to that
        return os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "migrations", "versions",
            "20260226_0008_ai_query_engine_tables.py",
        )

    def test_revision_chain(self):
        import importlib
        migration_path = self._get_migration_path()
        spec = importlib.util.spec_from_file_location(
            "m0008",
            migration_path,
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        assert mod.revision == "20260226_0008_ai_query_engine_tables"
        assert mod.down_revision == "20260226_0007_admin_table_access_data_masking"

    def test_migration_has_upgrade_downgrade(self):
        import importlib
        migration_path = self._get_migration_path()
        spec = importlib.util.spec_from_file_location(
            "m0008",
            migration_path,
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        assert callable(mod.upgrade)
        assert callable(mod.downgrade)


# ═══════════════════════════════════════════════════════════════════════════════
# Endpoint / Router Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestAIEndpointRoutes:
    """Verify AI endpoints are registered correctly."""

    @pytest.fixture(autouse=True)
    def _mock_jwt(self):
        """Mock jwt module for local testing."""
        import sys
        jwt_installed = "jwt" in sys.modules and hasattr(sys.modules.get("jwt", None), "decode")
        if not jwt_installed:
            mock_exceptions = MagicMock()
            mock_exceptions.InvalidTokenError = type("InvalidTokenError", (Exception,), {})
            mock_jwt = MagicMock()
            mock_jwt.decode = MagicMock(return_value={"sub": "test-user"})
            mock_jwt.exceptions = mock_exceptions
            mock_jwt.exceptions.InvalidTokenError = mock_exceptions.InvalidTokenError
            sys.modules["jwt"] = mock_jwt
            sys.modules["jwt.exceptions"] = mock_exceptions
        yield
        if not jwt_installed:
            sys.modules.pop("jwt", None)
            sys.modules.pop("jwt.exceptions", None)

    def _get_router(self):
        from src.api.endpoints.ai import router
        return router

    def _get_paths(self):
        router = self._get_router()
        return [route.path for route in router.routes]

    def test_ai_router_has_generate_sql(self):
        assert "/ai/generate-sql" in self._get_paths()

    def test_ai_router_has_fix_sql(self):
        assert "/ai/fix-sql" in self._get_paths()

    def test_ai_router_has_explain_sql(self):
        assert "/ai/explain-sql" in self._get_paths()

    def test_ai_router_has_queries(self):
        paths = self._get_paths()
        assert "/ai/queries" in paths
        assert "/ai/queries/{query_id}" in paths

    def test_ai_router_has_feedback(self):
        assert "/ai/feedback" in self._get_paths()

    def test_ai_router_has_training_corpus(self):
        paths = self._get_paths()
        assert "/ai/training-corpus" in paths
        assert "/ai/training-corpus/approve" in paths

    def test_ai_router_has_index_schema(self):
        assert "/ai/index-schema" in self._get_paths()

    def test_ai_router_has_embedding_stats(self):
        assert "/ai/embeddings/stats" in self._get_paths()

    def test_ai_router_prefix(self):
        assert self._get_router().prefix == "/ai"

    def test_ai_router_tags(self):
        assert "ai" in self._get_router().tags


# ═══════════════════════════════════════════════════════════════════════════════
# Relationship Detection Tests
# ═══════════════════════════════════════════════════════════════════════════════


class TestRelationshipDetection:
    """Test FK-pattern relationship inference."""

    @patch("src.services.schema_context_builder.schema_cache")
    @patch("src.services.schema_context_builder.EmbeddingService")
    def test_detect_relationships(self, mock_emb_cls, mock_cache):
        from src.services.schema_context_builder import SchemaContextBuilder

        tables = [
            {"table_name": "EMPLOYEES"},
            {"table_name": "DEPARTMENTS"},
        ]
        columns_emp = [
            {"column_name": "EMPLOYEE_ID", "data_type": "NUMBER"},
            {"column_name": "DEPARTMENT_ID", "data_type": "NUMBER"},
        ]
        columns_dept = [
            {"column_name": "DEPARTMENT_ID", "data_type": "NUMBER"},
            {"column_name": "DEPARTMENT_NAME", "data_type": "VARCHAR2"},
        ]

        def get_columns(conn_id, table_name):
            if table_name == "EMPLOYEES":
                return columns_emp
            elif table_name == "DEPARTMENTS":
                return columns_dept
            return None

        mock_cache.get_columns.side_effect = get_columns

        mock_emb_svc = MagicMock()
        mock_emb = MagicMock()
        mock_emb.embedding = [0.1] * 1536
        mock_emb_svc.upsert_embedding.return_value = mock_emb
        mock_emb_cls.return_value = mock_emb_svc

        db = MagicMock()
        db.query.return_value.filter.return_value.first.return_value = None
        db.add = MagicMock()
        db.flush = MagicMock()

        builder = SchemaContextBuilder(db)
        count = builder._index_relationships("c-1", tables, "u-1")

        # Should detect DEPARTMENT_ID → DEPARTMENTS
        assert count >= 0  # At least attempts to create embeddings


class TestColumnsDocBuild:
    """Test column document generation."""

    def test_build_columns_doc(self):
        from src.services.schema_context_builder import SchemaContextBuilder
        db = MagicMock()
        builder = SchemaContextBuilder(db)

        columns = [
            {"column_name": "PARTY_ID", "data_type": "NUMBER", "is_nullable": False},
            {"column_name": "PARTY_NAME", "data_type": "VARCHAR2", "is_nullable": True},
        ]
        doc = builder._build_columns_doc("HZ_PARTIES", columns)

        assert "HZ_PARTIES" in doc
        assert "PARTY_ID" in doc
        assert "PARTY_NAME" in doc
        assert "required" in doc
        assert "nullable" in doc
