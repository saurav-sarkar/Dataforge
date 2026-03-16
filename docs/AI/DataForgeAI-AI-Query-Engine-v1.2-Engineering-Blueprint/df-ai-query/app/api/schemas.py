from pydantic import BaseModel, Field
from typing import Any, Optional, Dict, List

class GenerateSQLRequest(BaseModel):
    question: str = Field(..., min_length=3)
    user_id: Optional[str] = None
    # optional hints
    module: Optional[str] = None
    limit: Optional[int] = None

class GenerateSQLResponse(BaseModel):
    sql: str
    explanation: str
    confidence: float = 0.5
    assumptions: List[str] = []

class ValidateSQLRequest(BaseModel):
    sql: str
    user_id: Optional[str] = None

class ValidateSQLResponse(BaseModel):
    is_valid: bool
    safe_sql: Optional[str] = None
    issues: List[str] = []
    warnings: List[str] = []

class ExecuteRequest(BaseModel):
    sql: str
    user_id: Optional[str] = None

class ExecuteResponse(BaseModel):
    columns: List[str]
    rows: List[List[Any]]
    row_count: int

class ExplainRequest(BaseModel):
    sql: str

class ExplainResponse(BaseModel):
    tables_used: List[str] = []
    columns_used: List[str] = []
    filters: List[str] = []
    joins: List[str] = []
    summary: str = ""

class TrainRequest(BaseModel):
    # Minimal v1.2: accept text docs; in production accept structured docs + sources
    docs: List[Dict[str, Any]] = Field(default_factory=list)
    mode: str = "upsert"  # upsert|replace
    user_id: Optional[str] = None

class TrainResponse(BaseModel):
    ingested: int
    message: str

class FeedbackRequest(BaseModel):
    ai_query_id: int
    rating: int = Field(..., ge=-1, le=1)
    comment: Optional[str] = None
    corrected_sql: Optional[str] = None
    user_id: Optional[str] = None

class FeedbackResponse(BaseModel):
    ok: bool
