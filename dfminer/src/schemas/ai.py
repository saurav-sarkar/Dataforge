"""
DFMiner — AI SQL Schemas
Pydantic models for AI endpoints: generate, fix, explain, feedback, training corpus, history.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ── Generate SQL ─────────────────────────────────────────────────────────


class GenerateSQLRequest(BaseModel):
    """Request to generate SQL from a natural language prompt."""
    prompt: str = Field(..., min_length=3, max_length=2000, description="Natural language description of the query")
    connection_id: str = Field(..., description="Connection ID (used to load schema context)")
    table_hint: Optional[str] = Field(None, max_length=200, description="Optional table name hint")


class GenerateSQLResponse(BaseModel):
    """Response with generated SQL."""
    sql: str
    explanation: str
    tables_used: list[str] = []
    confidence: str = "medium"  # low, medium, high
    query_id: Optional[str] = None  # AI query history ID


# ── Fix SQL ──────────────────────────────────────────────────────────────


class FixSQLRequest(BaseModel):
    """Request to fix a failed SQL query using AI."""
    sql: str = Field(..., min_length=3, max_length=10000, description="The SQL that failed")
    error_message: str = Field(..., min_length=3, max_length=2000, description="The error message from Oracle/BIP")
    connection_id: str = Field(..., description="Connection ID")


class FixSQLResponse(BaseModel):
    """Response with suggested SQL fix."""
    original_sql: str
    fixed_sql: str
    explanation: str
    changes_made: list[str] = []


# ── Explain SQL ──────────────────────────────────────────────────────────


class ExplainSQLRequest(BaseModel):
    """Request to explain a SQL query in plain language."""
    sql: str = Field(..., min_length=3, max_length=10000, description="SQL to explain")
    connection_id: str = Field(..., description="Connection ID for schema context")


class ExplainSQLResponse(BaseModel):
    """Plain-language explanation of a SQL query."""
    explanation: str
    tables_referenced: list[str] = []
    operations: list[str] = []  # e.g., ["JOIN", "GROUP BY", "FILTER"]


# ── AI Feedback ──────────────────────────────────────────────────────────


class FeedbackCreateRequest(BaseModel):
    """Submit feedback on an AI-generated query."""
    ai_query_id: str = Field(..., description="ID of the AI query to rate")
    rating: int = Field(..., ge=-1, le=1, description="Rating: -1 (bad), 0 (neutral), +1 (good)")
    comment: Optional[str] = Field(None, max_length=2000, description="Optional comment")
    corrected_sql: Optional[str] = Field(None, max_length=10000, description="Corrected SQL if rating is negative")


class FeedbackResponse(BaseModel):
    """Feedback record."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    ai_query_id: str
    user_id: str
    rating: int
    comment: Optional[str] = None
    corrected_sql: Optional[str] = None
    created_at: datetime


# ── Training Corpus ──────────────────────────────────────────────────────


class TrainingCorpusCreateRequest(BaseModel):
    """Create/update a training document."""
    doc_type: str = Field(..., max_length=50, description="Document type: table_doc, column_doc, relationship_doc, template_doc, glossary_doc, query_pair")
    doc_id: str = Field(..., max_length=255, description="Unique document identifier, e.g. table:HZ_PARTIES")
    title: Optional[str] = Field(None, max_length=500)
    text: str = Field(..., min_length=1, max_length=50000, description="Document content")
    metadata: Optional[dict] = None
    source: str = Field("manual", max_length=100, description="Source: schema_extract, manual, approved_query, template")


class TrainingCorpusResponse(BaseModel):
    """Training corpus document."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    doc_type: str
    doc_id: str
    title: Optional[str] = None
    text: str
    metadata: Optional[dict] = Field(None, validation_alias="doc_metadata")
    source: str
    is_approved: bool
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class TrainingCorpusApproveRequest(BaseModel):
    """Approve a training document for AI context."""
    doc_ids: list[str] = Field(..., min_length=1, description="List of document IDs to approve")


# ── AI Query History ─────────────────────────────────────────────────────


class AIQueryHistoryResponse(BaseModel):
    """AI query history record with optional feedbacks."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    connection_id: Optional[str] = None
    question: str
    generated_sql: Optional[str] = None
    executed_sql: Optional[str] = None
    explanation: Optional[str] = None
    tables_used: Optional[list] = None
    confidence: str = "medium"
    correctness_score: Optional[int] = None
    status: str = "generated"
    rows_returned: Optional[int] = None
    execution_time_ms: Optional[int] = None
    created_at: datetime
    feedbacks: list[FeedbackResponse] = []


class AIQueryHistoryListResponse(BaseModel):
    """Paginated AI query history."""
    items: list[AIQueryHistoryResponse]
    total: int
    skip: int
    limit: int


# ── Schema Index ─────────────────────────────────────────────────────────


class SchemaIndexRequest(BaseModel):
    """Request to index (embed) the schema for a connection."""
    connection_id: str = Field(..., description="Connection whose schema to index")


class SchemaIndexResponse(BaseModel):
    """Result of schema indexing."""
    connection_id: str
    tables_indexed: int
    columns_indexed: int
    embeddings_created: int
    message: str


# ── Training Pipeline ────────────────────────────────────────────────


class TrainSchemaRequest(BaseModel):
    """Request to train from schema metadata (async Celery task)."""
    connection_id: str = Field(..., description="Connection whose schema to index")


class TrainSavedQueriesRequest(BaseModel):
    """Request to train from saved queries (async Celery task)."""
    connection_id: Optional[str] = Field(None, description="Filter by connection")


class TrainFromHistoryRequest(BaseModel):
    """Request to mine query history for training (async Celery task)."""
    connection_id: Optional[str] = Field(None, description="Filter by connection")
    min_rating: int = Field(1, ge=-1, le=1, description="Minimum rating to include")


class TrainVannaRequest(BaseModel):
    """Request to train Vanna RAG store (async Celery task)."""
    connection_id: Optional[str] = Field(None, description="Connection for schema cache lookup")


class TrainingTaskResponse(BaseModel):
    """Response after launching an async training task."""
    task_id: str
    task_type: str
    status: str = "queued"
    message: str


class TrainingStatsResponse(BaseModel):
    """Training pipeline statistics."""
    corpus: dict
    embeddings: dict
    queries: dict


# ── Feedback Stats ───────────────────────────────────────────────────


class FeedbackStatsResponse(BaseModel):
    """Feedback statistics."""
    total_feedback: int
    positive: int
    negative: int
    neutral: int
    with_corrections: int
    query_pairs_created: int
    query_pairs_approved: int


# ── SQL Validation ───────────────────────────────────────────────────


class ValidateSQLRequest(BaseModel):
    """Request to validate generated SQL against schema."""
    sql: str = Field(..., min_length=3, max_length=10000, description="SQL to validate")
    connection_id: str = Field(..., description="Connection ID for schema context")


class ValidateSQLResponse(BaseModel):
    """SQL validation result with correctness score."""
    valid: bool
    score: int = Field(..., ge=0, le=100, description="Correctness score 0-100")
    blocked: bool = Field(False, description="True if score is below block threshold")
    errors: list[str] = []
    warnings: list[str] = []
    suggestions: list[str] = []
    tables_found: list[str] = []
    tables_missing: list[str] = []
    columns_found: list[str] = []
    columns_missing: list[str] = []


# ── Structured Explain ───────────────────────────────────────────────


class StructuredExplainRequest(BaseModel):
    """Request for structured SQL explanation with parsing + LLM."""
    sql: str = Field(..., min_length=3, max_length=10000, description="SQL to explain")
    connection_id: str = Field(..., description="Connection ID for schema context")


class SQLStructure(BaseModel):
    """Parsed SQL structure."""
    tables: list[str] = []
    columns: list[str] = []
    joins: list[str] = []
    filters: list[str] = []
    group_by: list[str] = []
    order_by: list[str] = []
    has_subquery: bool = False
    has_aggregation: bool = False
    row_limit: Optional[int] = None


class StructuredExplainResponse(BaseModel):
    """Structured SQL explanation: parsed structure + LLM business meaning."""
    structure: SQLStructure
    explanation: str = ""
    business_meaning: str = ""
    tables_referenced: list[str] = []
    operations: list[str] = []
    validation: Optional[ValidateSQLResponse] = None


# ── Query Suggestions ────────────────────────────────────────────────


class SuggestQueriesRequest(BaseModel):
    """Request for follow-up query suggestions."""
    sql: str = Field(..., min_length=3, max_length=10000, description="Current SQL context")
    connection_id: str = Field(..., description="Connection ID for schema context")
    question: Optional[str] = Field(None, max_length=500, description="Original NL question")


class QuerySuggestion(BaseModel):
    """A single query suggestion."""
    title: str
    description: str
    sql: Optional[str] = None
    source: str = "rule"  # rule, corpus, llm


class SuggestQueriesResponse(BaseModel):
    """Follow-up query suggestions."""
    suggestions: list[QuerySuggestion] = []
