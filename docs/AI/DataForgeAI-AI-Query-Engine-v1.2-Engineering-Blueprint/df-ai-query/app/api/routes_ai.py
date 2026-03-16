from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.schemas import (
    GenerateSQLRequest, GenerateSQLResponse,
    ValidateSQLRequest, ValidateSQLResponse,
    ExecuteRequest, ExecuteResponse,
    ExplainRequest, ExplainResponse,
    TrainRequest, TrainResponse,
    FeedbackRequest, FeedbackResponse
)
from app.services.schema_context import build_schema_context
from app.services.vanna_engine import generate_sql_with_vanna, explain_sql
from app.services.sql_validator import validate_and_sanitize_sql
from app.services.executor import execute_sql
from app.services.training import ingest_training_docs
from app.services.feedback import save_feedback

router = APIRouter(prefix="/api/ai", tags=["AI Query Engine"])

@router.post("/generate-sql", response_model=GenerateSQLResponse)
def generate_sql(payload: GenerateSQLRequest, db: Session = Depends(get_db)):
    context = build_schema_context(db=db, question=payload.question, user_id=payload.user_id)
    sql, explanation, confidence, assumptions = generate_sql_with_vanna(
        question=payload.question,
        context=context,
    )
    # Pre-validate & inject limits early
    ok, safe_sql, issues, warnings = validate_and_sanitize_sql(sql, max_rows=payload.limit)
    if not ok:
        raise HTTPException(status_code=400, detail={"issues": issues, "warnings": warnings, "sql": sql})
    return GenerateSQLResponse(sql=safe_sql, explanation=explanation, confidence=confidence, assumptions=assumptions)

@router.post("/validate-sql", response_model=ValidateSQLResponse)
def validate_sql(payload: ValidateSQLRequest):
    ok, safe_sql, issues, warnings = validate_and_sanitize_sql(payload.sql, max_rows=None)
    return ValidateSQLResponse(is_valid=ok, safe_sql=safe_sql if ok else None, issues=issues, warnings=warnings)

@router.post("/execute", response_model=ExecuteResponse)
def execute(payload: ExecuteRequest, db: Session = Depends(get_db)):
    ok, safe_sql, issues, warnings = validate_and_sanitize_sql(payload.sql, max_rows=None)
    if not ok:
        raise HTTPException(status_code=400, detail={"issues": issues, "warnings": warnings})
    cols, rows = execute_sql(db=db, sql=safe_sql)
    return ExecuteResponse(columns=cols, rows=rows, row_count=len(rows))

@router.post("/explain", response_model=ExplainResponse)
def explain(payload: ExplainRequest):
    return explain_sql(payload.sql)

@router.post("/train", response_model=TrainResponse)
def train(payload: TrainRequest, db: Session = Depends(get_db)):
    # TODO: enforce RBAC (dfminer.ai.train) at gateway / middleware
    ingested = ingest_training_docs(db=db, docs=payload.docs, mode=payload.mode)
    return TrainResponse(ingested=ingested, message="Training docs ingested (embeddings optional in v1.2).")

@router.post("/feedback", response_model=FeedbackResponse)
def feedback(payload: FeedbackRequest, db: Session = Depends(get_db)):
    save_feedback(db=db, payload=payload)
    return FeedbackResponse(ok=True)
