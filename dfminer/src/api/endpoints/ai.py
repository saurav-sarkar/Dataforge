"""
DFMiner — AI SQL Endpoints
Natural language → SQL generation, error fix suggestions, explain,
feedback, training corpus management, schema indexing, training pipeline.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.models.ai_feedback import DFMinerAIFeedback
from src.models.ai_query import DFMinerAIQuery
from src.models.ai_training_corpus import DFMinerAITrainingCorpus
from src.schemas.ai import (
    AIQueryHistoryListResponse,
    AIQueryHistoryResponse,
    ExplainSQLRequest,
    ExplainSQLResponse,
    FeedbackCreateRequest,
    FeedbackResponse,
    FeedbackStatsResponse,
    FixSQLRequest,
    FixSQLResponse,
    GenerateSQLRequest,
    GenerateSQLResponse,
    QuerySuggestion,
    SchemaIndexRequest,
    SchemaIndexResponse,
    SQLStructure,
    StructuredExplainRequest,
    StructuredExplainResponse,
    SuggestQueriesRequest,
    SuggestQueriesResponse,
    TrainFromHistoryRequest,
    TrainSavedQueriesRequest,
    TrainSchemaRequest,
    TrainVannaRequest,
    TrainingCorpusApproveRequest,
    TrainingCorpusCreateRequest,
    TrainingCorpusResponse,
    TrainingStatsResponse,
    TrainingTaskResponse,
    ValidateSQLRequest,
    ValidateSQLResponse,
)
from src.models.connection import DFMinerConnection
from src.services.ai_feedback_service import AIFeedbackService
from src.services.ai_sql_service import AISQLService
from src.services.ai_sql_validator import AISQLValidator
from src.services.ai_suggest_service import AISuggestService
from src.services.audit_service import AuditService
from src.services.embedding_service import EmbeddingService
from src.services.schema_context_builder import SchemaContextBuilder
from src.services.training_pipeline_service import TrainingPipelineService


def _get_connector_type(db: Session, connection_id: str) -> str | None:
    """Look up the connector_type for a connection."""
    conn = db.query(DFMinerConnection).filter(
        DFMinerConnection.id == connection_id
    ).first()
    return conn.connector_type if conn else None

router = APIRouter(prefix="/ai", tags=["ai"])


# ── Generate / Fix / Explain SQL ─────────────────────────────────────────


@router.post("/generate-sql", response_model=GenerateSQLResponse)
async def generate_sql(
    req: GenerateSQLRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Generate Oracle Fusion SQL from a natural language prompt.
    Uses cached schema metadata + embedding-based RAG for context.
    """
    svc = AISQLService(db)
    try:
        result = svc.generate_sql(
            prompt=req.prompt,
            connection_id=req.connection_id,
            user_id=user_id,
            table_hint=req.table_hint,
        )
    except HTTPException as exc:
        AuditService(db).log(
            user_id=user_id,
            action="ai.generate_sql",
            resource_type="ai",
            resource_id=None,
            connection_id=req.connection_id,
            details={"prompt": req.prompt[:200], "error": exc.detail},
            request=request,
            status="failure",
        )
        raise

    AuditService(db).log(
        user_id=user_id,
        action="ai.generate_sql",
        resource_type="ai",
        resource_id=result.get("query_id"),
        connection_id=req.connection_id,
        details={
            "prompt": req.prompt[:200],
            "table_hint": req.table_hint,
            "tables_used": result["tables_used"],
            "confidence": result["confidence"],
        },
        request=request,
        status="success",
    )

    return GenerateSQLResponse(**result)


@router.post("/fix-sql", response_model=FixSQLResponse)
async def fix_sql(
    req: FixSQLRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Suggest a fix for a failed SQL query.
    Analyzes the error message and SQL to provide a corrected query.
    """
    svc = AISQLService(db)
    try:
        result = svc.fix_sql(
            sql=req.sql,
            error_message=req.error_message,
            connection_id=req.connection_id,
            user_id=user_id,
        )
    except HTTPException as exc:
        AuditService(db).log(
            user_id=user_id,
            action="ai.fix_sql",
            resource_type="ai",
            resource_id=None,
            connection_id=req.connection_id,
            details={"error": exc.detail},
            request=request,
            status="failure",
        )
        raise

    AuditService(db).log(
        user_id=user_id,
        action="ai.fix_sql",
        resource_type="ai",
        resource_id=None,
        connection_id=req.connection_id,
        details={
            "error_message": req.error_message[:200],
            "changes_made": result["changes_made"],
        },
        request=request,
        status="success",
    )

    return FixSQLResponse(**result)


@router.post("/explain-sql", response_model=ExplainSQLResponse)
async def explain_sql(
    req: ExplainSQLRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Explain a SQL query in plain language.
    """
    svc = AISQLService(db)
    try:
        result = svc.explain_sql(
            sql=req.sql,
            connection_id=req.connection_id,
            user_id=user_id,
        )
    except HTTPException as exc:
        AuditService(db).log(
            user_id=user_id,
            action="ai.explain_sql",
            resource_type="ai",
            resource_id=None,
            connection_id=req.connection_id,
            details={"error": exc.detail},
            request=request,
            status="failure",
        )
        raise

    AuditService(db).log(
        user_id=user_id,
        action="ai.explain_sql",
        resource_type="ai",
        resource_id=None,
        connection_id=req.connection_id,
        details={"sql_length": len(req.sql)},
        request=request,
        status="success",
    )

    return ExplainSQLResponse(**result)


# ── AI Query History ─────────────────────────────────────────────────────


@router.get("/queries", response_model=AIQueryHistoryListResponse)
async def list_ai_queries(
    connection_id: str | None = Query(None, description="Filter by connection"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    List AI query history for the current user.
    """
    query = db.query(DFMinerAIQuery).filter(DFMinerAIQuery.user_id == user_id)

    if connection_id:
        query = query.filter(DFMinerAIQuery.connection_id == connection_id)

    total = query.count()
    items = (
        query.order_by(DFMinerAIQuery.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return AIQueryHistoryListResponse(
        items=[AIQueryHistoryResponse.model_validate(q) for q in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/queries/{query_id}", response_model=AIQueryHistoryResponse)
async def get_ai_query(
    query_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Get a specific AI query by ID.
    """
    from fastapi import HTTPException, status

    record = db.query(DFMinerAIQuery).get(query_id)
    if not record or record.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Query not found")
    return AIQueryHistoryResponse.model_validate(record)


# ── Feedback ─────────────────────────────────────────────────────────────


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    req: FeedbackCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Submit feedback on an AI-generated query (rating + optional correction).
    Triggers learning loop: negative feedback with corrected SQL creates
    a query_pair training document for admin approval.
    """
    from fastapi import HTTPException, status

    svc = AIFeedbackService(db)
    try:
        feedback = svc.submit_feedback(
            ai_query_id=req.ai_query_id,
            user_id=user_id,
            rating=req.rating,
            comment=req.comment,
            corrected_sql=req.corrected_sql,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI query not found",
        )

    AuditService(db).log(
        user_id=user_id,
        action="ai.feedback",
        resource_type="ai_feedback",
        resource_id=str(feedback.id),
        details={
            "ai_query_id": req.ai_query_id,
            "rating": req.rating,
            "has_correction": req.corrected_sql is not None,
        },
        request=request,
        status="success",
    )

    return FeedbackResponse.model_validate(feedback)


@router.get("/feedback/{query_id}", response_model=list[FeedbackResponse])
async def list_feedback(
    query_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    List all feedback for a specific AI query.
    """
    from fastapi import HTTPException, status

    svc = AIFeedbackService(db)
    try:
        items = svc.list_feedback(ai_query_id=query_id, user_id=user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="AI query not found",
        )
    return [FeedbackResponse.model_validate(f) for f in items]


@router.get("/feedback-stats", response_model=FeedbackStatsResponse)
async def get_feedback_stats(
    connection_id: str | None = Query(None, description="Filter by connection"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Get feedback statistics and learning loop metrics.
    """
    svc = AIFeedbackService(db)
    stats = svc.get_feedback_stats(user_id=user_id, connection_id=connection_id)
    return FeedbackStatsResponse(**stats)


# ── Training Corpus ──────────────────────────────────────────────────────


@router.get("/training-corpus", response_model=list[TrainingCorpusResponse])
async def list_training_corpus(
    doc_type: str | None = Query(None, description="Filter by doc_type"),
    is_approved: bool | None = Query(None, description="Filter by approval status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    List training corpus documents.
    """
    query = db.query(DFMinerAITrainingCorpus)
    if doc_type:
        query = query.filter(DFMinerAITrainingCorpus.doc_type == doc_type)
    if is_approved is not None:
        query = query.filter(DFMinerAITrainingCorpus.is_approved == is_approved)

    items = (
        query.order_by(DFMinerAITrainingCorpus.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [TrainingCorpusResponse.model_validate(i) for i in items]


@router.post("/training-corpus", response_model=TrainingCorpusResponse)
async def create_training_corpus(
    req: TrainingCorpusCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Create a new training corpus document (manual or template).
    """
    doc = DFMinerAITrainingCorpus(
        doc_type=req.doc_type,
        doc_id=req.doc_id,
        title=req.title,
        text=req.text,
        doc_metadata=req.metadata,
        source=req.source,
        is_approved=False,
        created_by=user_id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    AuditService(db).log(
        user_id=user_id,
        action="ai.training_corpus.create",
        resource_type="training_corpus",
        resource_id=str(doc.id),
        details={"doc_type": req.doc_type, "doc_id": req.doc_id},
        request=request,
        status="success",
    )

    return TrainingCorpusResponse.model_validate(doc)


@router.post("/training-corpus/approve")
async def approve_training_corpus(
    req: TrainingCorpusApproveRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Approve training documents for AI context use.
    Approved documents are included in RAG retrieval.
    """
    from datetime import datetime, timezone

    approved_count = 0
    for doc_id in req.doc_ids:
        doc = db.query(DFMinerAITrainingCorpus).get(doc_id)
        if doc and not doc.is_approved:
            doc.is_approved = True
            doc.approved_by = user_id
            doc.approved_at = datetime.now(timezone.utc)
            approved_count += 1

    db.commit()

    AuditService(db).log(
        user_id=user_id,
        action="ai.training_corpus.approve",
        resource_type="training_corpus",
        resource_id=None,
        details={"doc_ids": req.doc_ids, "approved_count": approved_count},
        request=request,
        status="success",
    )

    return {"approved_count": approved_count}


# ── Schema Indexing ──────────────────────────────────────────────────────


@router.post("/index-schema", response_model=SchemaIndexResponse)
async def index_schema(
    req: SchemaIndexRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Index the cached schema for a connection into training corpus + embeddings.
    This creates documents and vector embeddings for semantic search.
    """
    builder = SchemaContextBuilder(db)
    result = builder.index_connection_schema(
        connection_id=req.connection_id,
        user_id=user_id,
    )

    AuditService(db).log(
        user_id=user_id,
        action="ai.index_schema",
        resource_type="ai",
        resource_id=None,
        connection_id=req.connection_id,
        details=result,
        request=request,
        status="success",
    )

    return SchemaIndexResponse(
        connection_id=req.connection_id,
        tables_indexed=result["tables_indexed"],
        columns_indexed=result["columns_indexed"],
        embeddings_created=result["embeddings_created"],
        message=f"Indexed {result['tables_indexed']} tables with {result['embeddings_created']} embeddings",
    )


# ── Embedding Stats ──────────────────────────────────────────────────────


@router.get("/embeddings/stats")
async def get_embedding_stats(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Get statistics about stored embeddings.
    """
    svc = EmbeddingService(db)
    return svc.get_embedding_stats()


# ── Training Pipeline ────────────────────────────────────────────────


@router.post("/train/schema", response_model=TrainingTaskResponse)
async def train_schema(
    req: TrainSchemaRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Launch async training from schema metadata for a connection.
    Creates table, column, and relationship docs + embeddings.
    """
    from src.workers.training_tasks import train_schema_task

    task = train_schema_task.delay(req.connection_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="ai.train.schema",
        resource_type="ai_training",
        resource_id=task.id,
        connection_id=req.connection_id,
        details={"task_id": task.id},
        request=request,
        status="success",
    )

    return TrainingTaskResponse(
        task_id=task.id,
        task_type="train_schema",
        status="queued",
        message=f"Schema training queued for connection {req.connection_id}",
    )


@router.post("/train/saved-queries", response_model=TrainingTaskResponse)
async def train_saved_queries(
    req: TrainSavedQueriesRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Launch async training from saved queries.
    Creates template docs + embeddings from user-saved SQL queries.
    """
    from src.workers.training_tasks import train_saved_queries_task

    task = train_saved_queries_task.delay(req.connection_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="ai.train.saved_queries",
        resource_type="ai_training",
        resource_id=task.id,
        details={"task_id": task.id, "connection_id": req.connection_id},
        request=request,
        status="success",
    )

    return TrainingTaskResponse(
        task_id=task.id,
        task_type="train_saved_queries",
        status="queued",
        message="Saved query training queued",
    )


@router.post("/train/history", response_model=TrainingTaskResponse)
async def train_from_history(
    req: TrainFromHistoryRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Launch async training from AI query history.
    Mines high-rated queries and creates query_pair training docs.
    """
    from src.workers.training_tasks import train_from_history_task

    task = train_from_history_task.delay(
        req.connection_id, req.min_rating, user_id
    )

    AuditService(db).log(
        user_id=user_id,
        action="ai.train.history",
        resource_type="ai_training",
        resource_id=task.id,
        details={
            "task_id": task.id,
            "connection_id": req.connection_id,
            "min_rating": req.min_rating,
        },
        request=request,
        status="success",
    )

    return TrainingTaskResponse(
        task_id=task.id,
        task_type="train_from_history",
        status="queued",
        message="History training queued",
    )


@router.post("/train/reembed", response_model=TrainingTaskResponse)
async def reembed_all(
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Launch async re-embedding of all approved training corpus documents.
    Useful after model updates or batch approvals.
    """
    from src.workers.training_tasks import reembed_all_task

    task = reembed_all_task.delay()

    AuditService(db).log(
        user_id=user_id,
        action="ai.train.reembed",
        resource_type="ai_training",
        resource_id=task.id,
        details={"task_id": task.id},
        request=request,
        status="success",
    )

    return TrainingTaskResponse(
        task_id=task.id,
        task_type="reembed_all",
        status="queued",
        message="Re-embedding all approved documents queued",
    )


@router.post("/train/vanna", response_model=TrainingTaskResponse)
async def train_vanna(
    req: TrainVannaRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Launch async Vanna RAG training from Fusion catalog + schema cache + query pairs.
    Runs automatically daily via Celery Beat, but can be triggered manually.
    """
    from src.workers.training_tasks import train_vanna_all_task

    task = train_vanna_all_task.delay(req.connection_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="ai.train.vanna",
        resource_type="ai_training",
        resource_id=task.id,
        connection_id=req.connection_id,
        details={"task_id": task.id},
        request=request,
        status="success",
    )

    return TrainingTaskResponse(
        task_id=task.id,
        task_type="train_vanna",
        status="queued",
        message="Vanna RAG training queued",
    )


@router.get("/train/{task_id}/status")
async def get_training_task_status(
    task_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Poll the status of an async training task (Celery).
    Returns: {task_id, status, result}
    """
    from src.workers.celery_app import celery_app as capp
    from celery.result import AsyncResult

    ar = AsyncResult(task_id, app=capp)
    response: dict = {"task_id": task_id, "status": ar.status}
    if ar.ready():
        try:
            response["result"] = ar.result
        except Exception:
            response["result"] = None
            response["error"] = str(ar.result)
    return response


@router.get("/training/stats", response_model=TrainingStatsResponse)
async def get_training_stats(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Get training pipeline statistics: corpus counts, embeddings, query metrics.
    """
    svc = TrainingPipelineService(db)
    stats = svc.get_training_stats()
    return TrainingStatsResponse(**stats)


# ── SQL Validation ───────────────────────────────────────────────────


@router.post("/validate-sql", response_model=ValidateSQLResponse)
async def validate_sql(
    req: ValidateSQLRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Validate AI-generated SQL against schema metadata.
    Returns a correctness score (0-100) with errors, warnings, and suggestions.
    Advisory by default; blocks execution if score < AI_SQL_BLOCK_THRESHOLD.
    """
    ct = _get_connector_type(db, req.connection_id)
    validator = AISQLValidator(req.connection_id, connector_type=ct)
    result = validator.validate(req.sql)

    AuditService(db).log(
        user_id=user_id,
        action="ai.validate_sql",
        resource_type="ai",
        resource_id=None,
        connection_id=req.connection_id,
        details={
            "score": result.score,
            "valid": result.valid,
            "blocked": result.blocked,
            "error_count": len(result.errors),
            "connector_type": ct,
        },
        request=request,
        status="success",
    )

    return ValidateSQLResponse(**result.to_dict())


# ── Structured Explain ───────────────────────────────────────────────


@router.post("/explain", response_model=StructuredExplainResponse)
async def structured_explain(
    req: StructuredExplainRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Structured SQL explanation: parse SQL structure + LLM business meaning.
    Combines deterministic parsing (tables, joins, filters) with AI explanation.
    Also runs validation to provide a correctness score.
    """
    svc = AISQLService(db)
    ct = _get_connector_type(db, req.connection_id)

    # Step 1: Parse SQL structure (deterministic)
    structure = svc.parse_sql_structure(req.sql, connector_type=ct)

    # Step 2: Get LLM explanation (business meaning)
    llm_result = svc.explain_sql(
        sql=req.sql,
        connection_id=req.connection_id,
        user_id=user_id,
    )

    # Step 3: Run validation (dialect-aware)
    validator = AISQLValidator(req.connection_id, connector_type=ct)
    validation = validator.validate(req.sql)

    # Build operations list from structure
    operations: list[str] = []
    if structure.get("joins"):
        operations.append("JOIN")
    if structure.get("filters"):
        operations.append("FILTER")
    if structure.get("group_by"):
        operations.append("GROUP BY")
    if structure.get("order_by"):
        operations.append("ORDER BY")
    if structure.get("has_aggregation"):
        operations.append("AGGREGATION")
    if structure.get("has_subquery"):
        operations.append("SUBQUERY")

    AuditService(db).log(
        user_id=user_id,
        action="ai.explain",
        resource_type="ai",
        resource_id=None,
        connection_id=req.connection_id,
        details={
            "tables": structure.get("tables", []),
            "operations": operations,
            "validation_score": validation.score,
        },
        request=request,
        status="success",
    )

    return StructuredExplainResponse(
        structure=SQLStructure(**structure),
        explanation=llm_result.get("explanation", ""),
        business_meaning=llm_result.get("explanation", ""),
        tables_referenced=structure.get("tables", []),
        operations=operations,
        validation=ValidateSQLResponse(**validation.to_dict()),
    )


# ── Query Suggestions ────────────────────────────────────────────────


@router.post("/suggest", response_model=SuggestQueriesResponse)
async def suggest_queries(
    req: SuggestQueriesRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Generate follow-up query suggestions based on current context.
    Hybrid approach: rule-based patterns + training corpus + LLM.
    """
    svc = AISuggestService(db)
    suggestions = svc.suggest(
        sql=req.sql,
        connection_id=req.connection_id,
        question=req.question,
    )

    AuditService(db).log(
        user_id=user_id,
        action="ai.suggest",
        resource_type="ai",
        resource_id=None,
        connection_id=req.connection_id,
        details={"suggestion_count": len(suggestions)},
        request=request,
        status="success",
    )

    return SuggestQueriesResponse(
        suggestions=[QuerySuggestion(**s) for s in suggestions],
    )


# ── Embedding Batch & Tuning (Week 23) ─────────────────────────────────


@router.post("/embeddings/batch")
async def batch_create_embeddings(
    req: dict,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Batch-create or update embeddings for multiple documents.
    Processes items in chunks of 20 via AI Gateway.
    """
    from src.schemas.embedding_tuning import BatchEmbeddingResponse

    items = req.get("items", [])
    svc = EmbeddingService(db)
    result = svc.batch_upsert(items)

    AuditService(db).log(
        user_id=user_id,
        action="ai.embeddings.batch",
        resource_type="ai_embedding",
        resource_id=None,
        details={
            "total": result["total"],
            "created": result["created"],
            "updated": result["updated"],
            "failed": result["failed"],
        },
        request=request,
        status="success",
    )

    return BatchEmbeddingResponse(**result)


@router.post("/embeddings/reindex")
async def reindex_embeddings(
    request: Request,
    lists: int | None = Query(None, description="IVFFlat lists param (auto-calculated if omitted)"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Drop and recreate IVFFlat index with tuned lists parameter.
    Admin-only. During reindex, searches fall back to sequential scan.
    """
    svc = EmbeddingService(db)
    result = svc.reindex_with_tuned_lists(lists=lists)

    AuditService(db).log(
        user_id=user_id,
        action="ai.embeddings.reindex",
        resource_type="ai_embedding",
        resource_id=None,
        details=result,
        request=request,
        status="success",
    )

    return result


@router.get("/embeddings/tuning-stats")
async def get_embedding_tuning_stats(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Get comprehensive embedding statistics: totals, index info, cache stats.
    """
    from src.schemas.embedding_tuning import EmbeddingIndexInfo, EmbeddingTuningStatsResponse

    svc = EmbeddingService(db)
    stats = svc.get_embedding_stats()
    index_info = svc.get_index_info()

    # Get cache stats if available
    cache_stats: dict = {}
    try:
        import redis
        from src.core.config import settings as cfg
        r = redis.Redis.from_url(cfg.redis_cache_url)
        from src.services.embedding_cache_service import EmbeddingCacheService
        cache_svc = EmbeddingCacheService(r)
        cache_stats = cache_svc.get_cache_stats()
    except Exception:
        cache_stats = {"cached_count": 0, "prefix": "dfminer:emb", "ttl_seconds": 3600}

    return EmbeddingTuningStatsResponse(
        total_embeddings=stats["total"],
        by_doc_type=stats["by_type"],
        index_info=EmbeddingIndexInfo(**index_info) if index_info else None,
        cache_stats=cache_stats,
    )
