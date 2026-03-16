"""
DFMiner — Week 18 Tests
Training Pipeline + Feedback Service + Query Learning Loop + Celery Tasks.

Coverage:
- AIFeedbackService: submit, learning loop (query_pair creation), stats
- TrainingPipelineService: train_from_schema, train_from_saved_queries,
  train_from_history, reembed_all, get_training_stats
- Training Celery tasks: task registration and routing
- AI endpoint extensions: feedback list, feedback stats, training endpoints
"""
import sys
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch, PropertyMock

import pytest


# ── Helpers ──────────────────────────────────────────────────────────


def _import_all_ai_models():
    """Ensure all AI models are in the SQLAlchemy registry."""
    import src.models.ai_query  # noqa: F401
    import src.models.ai_feedback  # noqa: F401
    import src.models.ai_training_corpus  # noqa: F401
    import src.models.ai_embedding  # noqa: F401


def _ensure_jwt_mock():
    """Mock jwt module if not available locally."""
    if "jwt" not in sys.modules:
        mock_jwt = MagicMock()
        mock_jwt_exc = MagicMock()
        mock_jwt_exc.ExpiredSignatureError = type("ExpiredSignatureError", (Exception,), {})
        mock_jwt_exc.InvalidTokenError = type("InvalidTokenError", (Exception,), {})
        mock_jwt.exceptions = mock_jwt_exc
        mock_jwt.ExpiredSignatureError = mock_jwt_exc.ExpiredSignatureError
        mock_jwt.InvalidTokenError = mock_jwt_exc.InvalidTokenError
        sys.modules["jwt"] = mock_jwt
        sys.modules["jwt.exceptions"] = mock_jwt_exc


_ensure_jwt_mock()
_import_all_ai_models()


# ── AIFeedbackService Tests ──────────────────────────────────────────


class TestAIFeedbackServiceSubmit:
    """Test AIFeedbackService.submit_feedback()."""

    def test_submit_positive_feedback_creates_query_pair(self):
        """Positive rating creates auto-approved query_pair in training corpus."""
        from src.services.ai_feedback_service import AIFeedbackService
        from src.models.ai_query import DFMinerAIQuery

        mock_db = MagicMock()
        svc = AIFeedbackService(mock_db)

        # Mock AI query
        mock_query = MagicMock(spec=DFMinerAIQuery)
        mock_query.id = "q-001"
        mock_query.user_id = "user-1"
        mock_query.question = "Show all employees"
        mock_query.generated_sql = "SELECT * FROM PER_ALL_PEOPLE_F"
        mock_query.connection_id = "conn-1"
        mock_query.tables_used = ["PER_ALL_PEOPLE_F"]
        mock_query.correctness_score = None
        mock_db.query.return_value.get.return_value = mock_query

        # No existing query_pair
        mock_filter_chain = MagicMock()
        mock_filter_chain.filter.return_value = mock_filter_chain
        mock_filter_chain.first.return_value = None
        # First call = query.get(), subsequent = filter chain for query_pair check
        mock_db.query.return_value.filter.return_value = mock_filter_chain

        feedback = svc.submit_feedback(
            ai_query_id="q-001",
            user_id="user-1",
            rating=1,
            comment="Perfect query!",
        )

        # Should have added feedback + positive query_pair
        assert mock_db.add.call_count >= 1
        mock_db.commit.assert_called_once()

    def test_submit_negative_feedback_with_correction_creates_pair(self):
        """Negative rating + corrected SQL creates pending query_pair."""
        from src.services.ai_feedback_service import AIFeedbackService
        from src.models.ai_query import DFMinerAIQuery

        mock_db = MagicMock()
        svc = AIFeedbackService(mock_db)

        mock_query = MagicMock(spec=DFMinerAIQuery)
        mock_query.id = "q-002"
        mock_query.user_id = "user-1"
        mock_query.question = "Get supplier invoices"
        mock_query.generated_sql = "SELECT * FROM AP_INVOICES"
        mock_query.connection_id = "conn-1"
        mock_db.query.return_value.get.return_value = mock_query

        mock_filter_chain = MagicMock()
        mock_filter_chain.filter.return_value = mock_filter_chain
        mock_filter_chain.first.return_value = None
        mock_db.query.return_value.filter.return_value = mock_filter_chain

        feedback = svc.submit_feedback(
            ai_query_id="q-002",
            user_id="user-1",
            rating=-1,
            corrected_sql="SELECT * FROM AP_INVOICES_ALL WHERE INVOICE_TYPE = 'STANDARD'",
        )

        assert mock_db.add.call_count >= 1
        mock_db.commit.assert_called_once()

    def test_submit_feedback_query_not_found(self):
        """ValueError raised when query doesn't exist."""
        from src.services.ai_feedback_service import AIFeedbackService

        mock_db = MagicMock()
        svc = AIFeedbackService(mock_db)
        mock_db.query.return_value.get.return_value = None

        with pytest.raises(ValueError, match="AI query not found"):
            svc.submit_feedback("bad-id", "user-1", 1)

    def test_submit_feedback_wrong_user(self):
        """ValueError raised when query belongs to different user."""
        from src.services.ai_feedback_service import AIFeedbackService
        from src.models.ai_query import DFMinerAIQuery

        mock_db = MagicMock()
        svc = AIFeedbackService(mock_db)

        mock_query = MagicMock(spec=DFMinerAIQuery)
        mock_query.user_id = "other-user"
        mock_db.query.return_value.get.return_value = mock_query

        with pytest.raises(ValueError, match="AI query not found"):
            svc.submit_feedback("q-001", "user-1", 1)

    def test_neutral_feedback_no_query_pair(self):
        """Neutral rating (0) does not create a query_pair."""
        from src.services.ai_feedback_service import AIFeedbackService
        from src.models.ai_query import DFMinerAIQuery

        mock_db = MagicMock()
        svc = AIFeedbackService(mock_db)

        mock_query = MagicMock(spec=DFMinerAIQuery)
        mock_query.id = "q-003"
        mock_query.user_id = "user-1"
        mock_query.generated_sql = "SELECT 1"
        mock_query.correctness_score = None
        mock_db.query.return_value.get.return_value = mock_query

        svc.submit_feedback("q-003", "user-1", 0)

        # flush called (for feedback itself), but no query_pair add
        # correctness_score should NOT be updated for neutral
        assert mock_query.correctness_score is None


class TestAIFeedbackServiceLearningLoop:
    """Test the query_pair creation logic."""

    def test_format_query_pair_with_correction(self):
        """Query pair includes original and corrected SQL."""
        from src.services.ai_feedback_service import AIFeedbackService

        text = AIFeedbackService._format_query_pair(
            question="Get all departments",
            sql="SELECT * FROM HR_DEPARTMENTS",
            original_sql="SELECT * FROM DEPARTMENTS",
        )
        assert "Question: Get all departments" in text
        assert "SQL: SELECT * FROM HR_DEPARTMENTS" in text
        assert "Original (incorrect) SQL: SELECT * FROM DEPARTMENTS" in text

    def test_format_query_pair_without_correction(self):
        """Query pair from positive feedback (no original SQL)."""
        from src.services.ai_feedback_service import AIFeedbackService

        text = AIFeedbackService._format_query_pair(
            question="List projects",
            sql="SELECT * FROM PJF_PROJECTS_ALL_VL",
        )
        assert "Question: List projects" in text
        assert "SQL: SELECT * FROM PJF_PROJECTS_ALL_VL" in text
        assert "Original" not in text


class TestAIFeedbackServiceStats:
    """Test AIFeedbackService.get_feedback_stats()."""

    def test_get_feedback_stats_returns_metrics(self):
        """Stats include all feedback metrics and learning loop counts."""
        from src.services.ai_feedback_service import AIFeedbackService

        mock_db = MagicMock()
        svc = AIFeedbackService(mock_db)

        # Mock aggregation query
        mock_row = MagicMock()
        mock_row.total = 10
        mock_row.positive = 6
        mock_row.negative = 3
        mock_row.neutral = 1
        mock_row.with_corrections = 2
        mock_db.query.return_value.first.return_value = mock_row

        # Mock query_pair count queries
        mock_db.query.return_value.filter.return_value.scalar.return_value = 3

        stats = svc.get_feedback_stats()

        assert stats["total_feedback"] == 10
        assert stats["positive"] == 6
        assert stats["negative"] == 3
        assert "query_pairs_created" in stats


class TestAIFeedbackServiceList:
    """Test AIFeedbackService.list_feedback()."""

    def test_list_feedback_success(self):
        """Returns feedback list for a valid query."""
        from src.services.ai_feedback_service import AIFeedbackService
        from src.models.ai_query import DFMinerAIQuery
        from src.models.ai_feedback import DFMinerAIFeedback

        mock_db = MagicMock()
        svc = AIFeedbackService(mock_db)

        mock_query = MagicMock(spec=DFMinerAIQuery)
        mock_query.user_id = "user-1"
        mock_db.query.return_value.get.return_value = mock_query

        mock_fb = MagicMock(spec=DFMinerAIFeedback)
        mock_filter = MagicMock()
        mock_filter.order_by.return_value.all.return_value = [mock_fb]
        mock_db.query.return_value.filter.return_value = mock_filter

        items = svc.list_feedback("q-001", "user-1")
        assert len(items) == 1

    def test_list_feedback_query_not_found(self):
        """ValueError for non-existent query."""
        from src.services.ai_feedback_service import AIFeedbackService

        mock_db = MagicMock()
        svc = AIFeedbackService(mock_db)
        mock_db.query.return_value.get.return_value = None

        with pytest.raises(ValueError):
            svc.list_feedback("bad-id", "user-1")


# ── TrainingPipelineService Tests ────────────────────────────────────


class TestTrainingPipelineSchema:
    """Test TrainingPipelineService.train_from_schema()."""

    def test_delegates_to_schema_builder(self):
        """train_from_schema delegates to SchemaContextBuilder."""
        from src.services.training_pipeline_service import TrainingPipelineService

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)
        svc.schema_builder = MagicMock()
        svc.schema_builder.index_connection_schema.return_value = {
            "tables_indexed": 5,
            "columns_indexed": 50,
            "embeddings_created": 10,
        }

        result = svc.train_from_schema("conn-1", "user-1")

        svc.schema_builder.index_connection_schema.assert_called_once_with(
            connection_id="conn-1",
            user_id="user-1",
        )
        assert result["tables_indexed"] == 5


class TestTrainingPipelineSavedQueries:
    """Test TrainingPipelineService.train_from_saved_queries()."""

    def test_creates_templates_from_saved_queries(self):
        """Extracts saved queries and creates template docs."""
        from src.services.training_pipeline_service import TrainingPipelineService
        from src.models.saved_query import DFMinerSavedQuery
        from src.models.ai_training_corpus import DFMinerAITrainingCorpus

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)
        svc.embedding_svc = MagicMock()

        # Mock saved query
        sq = MagicMock(spec=DFMinerSavedQuery)
        sq.id = "sq-001"
        sq.name = "Active Employees"
        sq.description = "Get all active employees"
        sq.sql_text = "SELECT * FROM PER_ALL_PEOPLE_F WHERE EFFECTIVE_END_DATE >= SYSDATE"
        sq.connection_id = "conn-1"
        sq.folder = "HR"
        sq.is_shared = True

        # Use side_effect to return different things based on the model being queried
        def query_side_effect(model):
            q = MagicMock()
            if model is DFMinerSavedQuery:
                q.filter.return_value = q
                q.all.return_value = [sq]
            elif model is DFMinerAITrainingCorpus:
                q.filter.return_value = q
                q.first.return_value = None  # No existing corpus doc
            return q

        mock_db.query.side_effect = query_side_effect

        # Mock embedding
        mock_emb = MagicMock()
        mock_emb.embedding = [0.1] * 1536
        svc.embedding_svc.upsert_embedding.return_value = mock_emb

        result = svc.train_from_saved_queries("conn-1", "user-1")

        assert result["templates_created"] == 1
        assert result["embeddings_created"] == 1
        mock_db.commit.assert_called_once()

    def test_no_saved_queries_returns_zero(self):
        """Returns zeros when no saved queries found."""
        from src.services.training_pipeline_service import TrainingPipelineService

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)
        svc.embedding_svc = MagicMock()

        mock_db.query.return_value.filter.return_value.all.return_value = []

        result = svc.train_from_saved_queries()
        assert result["templates_created"] == 0
        assert result["embeddings_created"] == 0


class TestTrainingPipelineHistory:
    """Test TrainingPipelineService.train_from_history()."""

    def test_mines_high_rated_queries(self):
        """Creates query_pair docs from high-rated queries."""
        from src.services.training_pipeline_service import TrainingPipelineService
        from src.models.ai_query import DFMinerAIQuery
        from src.models.ai_training_corpus import DFMinerAITrainingCorpus

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)
        svc.embedding_svc = MagicMock()

        # Mock high-rated query
        aq = MagicMock(spec=DFMinerAIQuery)
        aq.id = "aq-001"
        aq.question = "List all suppliers"
        aq.generated_sql = "SELECT * FROM AP_SUPPLIERS"
        aq.connection_id = "conn-1"
        aq.correctness_score = 1
        aq.tables_used = ["AP_SUPPLIERS"]

        def query_side_effect(model):
            q = MagicMock()
            if model is DFMinerAIQuery:
                q.filter.return_value = q
                q.all.return_value = [aq]
            elif model is DFMinerAITrainingCorpus:
                q.filter.return_value = q
                q.first.return_value = None  # No existing query_pair
            return q

        mock_db.query.side_effect = query_side_effect

        # Mock embedding
        mock_emb = MagicMock()
        mock_emb.embedding = [0.1] * 1536
        svc.embedding_svc.upsert_embedding.return_value = mock_emb

        result = svc.train_from_history("conn-1", min_rating=1)

        assert result["pairs_created"] == 1
        assert result["embeddings_created"] == 1

    def test_skips_already_mined_queries(self):
        """Skips queries that already have query_pair docs."""
        from src.services.training_pipeline_service import TrainingPipelineService
        from src.models.ai_query import DFMinerAIQuery

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)
        svc.embedding_svc = MagicMock()

        aq = MagicMock(spec=DFMinerAIQuery)
        aq.id = "aq-002"
        aq.question = "test"
        aq.generated_sql = "SELECT 1"
        aq.connection_id = None
        aq.correctness_score = 1

        mock_filter = MagicMock()
        mock_filter.filter.return_value = mock_filter
        mock_filter.all.return_value = [aq]
        mock_db.query.return_value.filter.return_value = mock_filter

        # Existing query_pair found
        mock_filter2 = MagicMock()
        mock_filter2.filter.return_value = mock_filter2
        mock_filter2.first.return_value = MagicMock()  # Already exists
        mock_db.query.return_value.filter.return_value.filter.return_value = mock_filter2

        result = svc.train_from_history()
        assert result["pairs_created"] == 0


class TestTrainingPipelineReembed:
    """Test TrainingPipelineService.reembed_all()."""

    def test_reembeds_approved_docs(self):
        """Re-generates embeddings for all approved corpus docs."""
        from src.services.training_pipeline_service import TrainingPipelineService
        from src.models.ai_training_corpus import DFMinerAITrainingCorpus

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)
        svc.embedding_svc = MagicMock()

        doc1 = MagicMock(spec=DFMinerAITrainingCorpus)
        doc1.id = "d-001"
        doc1.doc_type = "table_doc"
        doc1.doc_id = "table:HZ_PARTIES"
        doc1.text = "Table: HZ_PARTIES"
        doc1.source = "schema_extract"

        doc2 = MagicMock(spec=DFMinerAITrainingCorpus)
        doc2.id = "d-002"
        doc2.doc_type = "query_pair"
        doc2.doc_id = "query_pair:positive:q-001"
        doc2.text = "Question: ... SQL: ..."
        doc2.source = "approved_query"

        mock_db.query.return_value.filter.return_value.all.return_value = [doc1, doc2]

        mock_emb = MagicMock()
        mock_emb.embedding = [0.1] * 1536
        svc.embedding_svc.upsert_embedding.return_value = mock_emb

        result = svc.reembed_all()

        assert result["docs_processed"] == 2
        assert result["embeddings_created"] == 2
        assert result["errors"] == 0

    def test_reembed_handles_errors_gracefully(self):
        """Errors on individual docs don't stop the batch."""
        from src.services.training_pipeline_service import TrainingPipelineService
        from src.models.ai_training_corpus import DFMinerAITrainingCorpus

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)
        svc.embedding_svc = MagicMock()

        doc = MagicMock(spec=DFMinerAITrainingCorpus)
        doc.id = "d-err"
        doc.doc_type = "table_doc"
        doc.doc_id = "table:BROKEN"
        doc.text = "broken"
        doc.source = "manual"

        mock_db.query.return_value.filter.return_value.all.return_value = [doc]
        svc.embedding_svc.upsert_embedding.side_effect = Exception("Embedding API error")

        result = svc.reembed_all()

        assert result["docs_processed"] == 0
        assert result["errors"] == 1


class TestTrainingPipelineStats:
    """Test TrainingPipelineService.get_training_stats()."""

    def test_returns_structured_stats(self):
        """Returns corpus, embedding, and query stats."""
        from src.services.training_pipeline_service import TrainingPipelineService

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)
        svc.embedding_svc = MagicMock()
        svc.embedding_svc.get_embedding_stats.return_value = {"total": 5, "by_type": []}

        # Mock corpus stats
        mock_corpus_row = MagicMock()
        mock_corpus_row.doc_type = "table_doc"
        mock_corpus_row.count = 10
        mock_corpus_row.approved = 8
        mock_db.query.return_value.group_by.return_value.all.return_value = [mock_corpus_row]

        # Mock query count
        mock_db.query.return_value.scalar.return_value = 25
        mock_db.query.return_value.filter.return_value.scalar.return_value = 15

        stats = svc.get_training_stats()

        assert "corpus" in stats
        assert "embeddings" in stats
        assert "queries" in stats
        assert stats["embeddings"]["total"] == 5


class TestTrainingPipelineBuildTemplate:
    """Test template document building."""

    def test_builds_template_with_description(self):
        """Template includes name, description, folder, and SQL."""
        from src.services.training_pipeline_service import TrainingPipelineService

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)

        sq = MagicMock()
        sq.name = "Active Employees"
        sq.description = "All active employees with current assignment"
        sq.folder = "HR Queries"
        sq.sql_text = "SELECT * FROM PER_ALL_PEOPLE_F"

        text = svc._build_template_doc(sq)

        assert "Template: Active Employees" in text
        assert "Description: All active employees" in text
        assert "Category: HR Queries" in text
        assert "SELECT * FROM PER_ALL_PEOPLE_F" in text

    def test_builds_template_without_description(self):
        """Template works without optional fields."""
        from src.services.training_pipeline_service import TrainingPipelineService

        mock_db = MagicMock()
        svc = TrainingPipelineService(mock_db)

        sq = MagicMock()
        sq.name = "Simple Query"
        sq.description = None
        sq.folder = None
        sq.sql_text = "SELECT 1 FROM DUAL"

        text = svc._build_template_doc(sq)

        assert "Template: Simple Query" in text
        assert "Description" not in text
        assert "Category" not in text
        assert "SELECT 1 FROM DUAL" in text


# ── Celery Tasks Tests ───────────────────────────────────────────────


class TestTrainingTaskRegistration:
    """Test Celery task registration and routing."""

    def test_train_schema_task_registered(self):
        """train_schema task is registered with correct name."""
        from src.workers.training_tasks import train_schema_task

        assert train_schema_task.name == "dfminer.train_schema"

    def test_train_saved_queries_task_registered(self):
        """train_saved_queries task is registered."""
        from src.workers.training_tasks import train_saved_queries_task

        assert train_saved_queries_task.name == "dfminer.train_saved_queries"

    def test_train_from_history_task_registered(self):
        """train_from_history task is registered."""
        from src.workers.training_tasks import train_from_history_task

        assert train_from_history_task.name == "dfminer.train_from_history"

    def test_reembed_all_task_registered(self):
        """reembed_all task is registered with appropriate time limits."""
        from src.workers.training_tasks import reembed_all_task

        assert reembed_all_task.name == "dfminer.reembed_all"
        assert reembed_all_task.soft_time_limit == 1800  # 30 min


class TestCeleryConfig:
    """Test Celery configuration updates."""

    def test_training_tasks_routed_to_dfminer_queue(self):
        """All training tasks are routed to the dfminer queue."""
        import celeryconfig

        assert "dfminer.train_schema" in celeryconfig.task_routes
        assert "dfminer.train_saved_queries" in celeryconfig.task_routes
        assert "dfminer.train_from_history" in celeryconfig.task_routes
        assert "dfminer.reembed_all" in celeryconfig.task_routes

        for task_name in [
            "dfminer.train_schema",
            "dfminer.train_saved_queries",
            "dfminer.train_from_history",
            "dfminer.reembed_all",
        ]:
            assert celeryconfig.task_routes[task_name] == {"queue": "dfminer"}

    def test_reembed_rate_limited(self):
        """Reembed task has rate limiting."""
        import celeryconfig

        assert "dfminer.reembed_all" in celeryconfig.task_annotations
        assert celeryconfig.task_annotations["dfminer.reembed_all"]["rate_limit"] == "1/h"

    def test_weekly_reembed_beat_schedule(self):
        """Weekly re-embed is scheduled in Celery Beat."""
        import celeryconfig

        assert "reembed-approved-corpus-weekly" in celeryconfig.beat_schedule
        schedule_entry = celeryconfig.beat_schedule["reembed-approved-corpus-weekly"]
        assert schedule_entry["task"] == "dfminer.reembed_all"
        assert schedule_entry["options"]["queue"] == "dfminer"


# ── Endpoint Tests ───────────────────────────────────────────────────


class TestFeedbackEndpoints:
    """Test enhanced feedback endpoints."""

    def test_feedback_endpoint_path(self):
        """Feedback list endpoint registered at /ai/feedback/{query_id}."""
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/feedback/{query_id}" in paths

    def test_feedback_stats_endpoint_path(self):
        """Feedback stats endpoint registered at /ai/feedback-stats."""
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/feedback-stats" in paths


class TestTrainingEndpoints:
    """Test training pipeline endpoints."""

    def test_train_schema_endpoint_path(self):
        """Train schema endpoint registered at /ai/train/schema."""
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/train/schema" in paths

    def test_train_saved_queries_endpoint_path(self):
        """Train saved queries endpoint registered."""
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/train/saved-queries" in paths

    def test_train_history_endpoint_path(self):
        """Train from history endpoint registered."""
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/train/history" in paths

    def test_reembed_endpoint_path(self):
        """Reembed all endpoint registered."""
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/train/reembed" in paths

    def test_training_stats_endpoint_path(self):
        """Training stats endpoint registered."""
        from src.api.endpoints.ai import router

        paths = [r.path for r in router.routes]
        assert "/ai/training/stats" in paths


# ── Schema Tests ─────────────────────────────────────────────────────


class TestTrainingSchemas:
    """Test new Pydantic schemas."""

    def test_train_schema_request_validation(self):
        """TrainSchemaRequest requires connection_id."""
        from src.schemas.ai import TrainSchemaRequest

        req = TrainSchemaRequest(connection_id="conn-1")
        assert req.connection_id == "conn-1"

    def test_train_saved_queries_request_optional_connection(self):
        """TrainSavedQueriesRequest has optional connection_id."""
        from src.schemas.ai import TrainSavedQueriesRequest

        req = TrainSavedQueriesRequest()
        assert req.connection_id is None

        req2 = TrainSavedQueriesRequest(connection_id="conn-1")
        assert req2.connection_id == "conn-1"

    def test_train_from_history_request_defaults(self):
        """TrainFromHistoryRequest defaults min_rating to 1."""
        from src.schemas.ai import TrainFromHistoryRequest

        req = TrainFromHistoryRequest()
        assert req.min_rating == 1
        assert req.connection_id is None

    def test_training_task_response_structure(self):
        """TrainingTaskResponse has all required fields."""
        from src.schemas.ai import TrainingTaskResponse

        resp = TrainingTaskResponse(
            task_id="abc-123",
            task_type="train_schema",
            message="Training queued",
        )
        assert resp.task_id == "abc-123"
        assert resp.status == "queued"

    def test_feedback_stats_response_structure(self):
        """FeedbackStatsResponse has all metrics."""
        from src.schemas.ai import FeedbackStatsResponse

        resp = FeedbackStatsResponse(
            total_feedback=10,
            positive=6,
            negative=3,
            neutral=1,
            with_corrections=2,
            query_pairs_created=5,
            query_pairs_approved=3,
        )
        assert resp.total_feedback == 10
        assert resp.query_pairs_created == 5

    def test_training_stats_response(self):
        """TrainingStatsResponse accepts dict fields."""
        from src.schemas.ai import TrainingStatsResponse

        resp = TrainingStatsResponse(
            corpus={"total": 20, "by_type": []},
            embeddings={"total": 15, "by_type": []},
            queries={"total": 50, "rated": 20},
        )
        assert resp.corpus["total"] == 20
