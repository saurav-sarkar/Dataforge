"""
AI Service Pydantic Schemas

Schemas for AI-related API endpoints including field mapping,
profiling, deduplication, and admin operations.

Location: schemas/ai_schemas.py
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict


# =============================================================================
# ENUMS
# =============================================================================

class AIUseCaseCode(str, Enum):
    FIELD_MAPPING = "field_mapping"
    PROFILING = "profiling"
    DEDUP = "dedup"
    QUALITY = "quality"
    EMBEDDINGS = "embeddings"


class MappingType(str, Enum):
    DIRECT = "direct"
    TRANSFORM = "transform"
    LOOKUP = "lookup"
    CONSTANT = "constant"
    DERIVED = "derived"


class MatchType(str, Enum):
    EXACT = "exact"
    FUZZY = "fuzzy"
    PROBABLE = "probable"
    UNLIKELY = "unlikely"


class IssueSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# =============================================================================
# FIELD MAPPING SCHEMAS
# =============================================================================

class FieldMappingRequest(BaseModel):
    """Request for AI field mapping suggestions"""
    source_fields: List[Dict[str, Any]] = Field(
        ..., description="Source fields with name, type, sample"
    )
    target_fields: List[Dict[str, Any]] = Field(
        ..., description="Target Oracle Fusion fields"
    )
    entity_type: Optional[str] = None
    source_system: Optional[str] = None
    existing_mappings: Optional[List[Dict[str, str]]] = None
    business_rules: Optional[List[str]] = None


class FieldMappingSuggestionResponse(BaseModel):
    """A single field mapping suggestion"""
    source_field: str
    target_field: str
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    mapping_type: MappingType
    transformation: Optional[str] = None
    transform_rule: Optional[Dict[str, Any]] = None


class FieldMappingResponse(BaseModel):
    """Response containing field mapping suggestions"""
    suggestions: List[FieldMappingSuggestionResponse]
    unmapped_source_fields: List[str]
    unmapped_target_fields: List[str]
    ai_model_used: str
    total_tokens_used: int
    request_id: Optional[str] = None
    cached: bool = False


# =============================================================================
# DATA PROFILING SCHEMAS
# =============================================================================

class ColumnProfileInput(BaseModel):
    """Input column profile for AI analysis"""
    column_name: str
    data_type: str
    total_count: int
    null_count: int
    unique_count: int
    sample_values: List[str] = []
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    patterns_detected: List[str] = []


class DataProfilingRequest(BaseModel):
    """Request for AI data profiling analysis"""
    columns: List[ColumnProfileInput]
    total_rows: int
    entity_type: Optional[str] = None
    additional_context: Optional[str] = None


class DataQualityIssueResponse(BaseModel):
    """A data quality issue found during profiling"""
    column_name: str
    issue_type: str
    severity: IssueSeverity
    description: str
    affected_rows_estimate: Optional[int] = None
    sample_values: List[str] = []
    suggested_fix: Optional[str] = None


class ColumnInsightResponse(BaseModel):
    """AI insight about a column"""
    column_name: str
    inferred_semantic_type: str
    confidence: float = Field(ge=0.0, le=1.0)
    insights: List[str]
    recommendations: List[str]


class DataProfilingResponse(BaseModel):
    """Response from AI data profiling"""
    summary: str
    overall_quality_score: float = Field(ge=0.0, le=100.0)
    total_columns: int
    total_rows: int
    issues: List[DataQualityIssueResponse]
    insights: List[ColumnInsightResponse]
    recommendations: List[str]
    ai_model_used: str
    analysis_timestamp: datetime


# =============================================================================
# DEDUPLICATION SCHEMAS
# =============================================================================

class RecordPairInput(BaseModel):
    """A pair of records to evaluate"""
    record_a_id: str
    record_b_id: str
    record_a_data: Dict[str, Any]
    record_b_data: Dict[str, Any]


class DedupMatchRequest(BaseModel):
    """Request for AI dedup matching"""
    pairs: List[RecordPairInput]
    entity_type: Optional[str] = None
    key_fields: Optional[List[str]] = None
    fuzzy_fields: Optional[List[str]] = None
    threshold: float = Field(default=0.8, ge=0.0, le=1.0)


class MatchResultResponse(BaseModel):
    """Result of evaluating a record pair"""
    record_a_id: str
    record_b_id: str
    is_match: bool
    confidence: float = Field(ge=0.0, le=1.0)
    match_type: MatchType
    reasoning: str
    field_comparisons: Dict[str, Dict[str, Any]]
    suggested_golden_record: Optional[Dict[str, Any]] = None


class DedupMatchResponse(BaseModel):
    """Response from AI dedup matching"""
    results: List[MatchResultResponse]
    total_pairs_evaluated: int
    matches_found: int
    high_confidence_matches: int
    ai_model_used: str


class GoldenRecordRequest(BaseModel):
    """Request for AI golden record suggestion"""
    records: List[Dict[str, Any]]
    record_ids: List[str]
    entity_type: Optional[str] = None


class GoldenRecordResponse(BaseModel):
    """Response with suggested golden record"""
    golden_record: Dict[str, Any]
    source_mapping: Dict[str, str]
    merge_notes: List[str]


# =============================================================================
# ADMIN SCHEMAS
# =============================================================================

class AIGatewayHealthResponse(BaseModel):
    """AI Gateway health status"""
    status: str
    version: Optional[str] = None
    uptime_seconds: Optional[int] = None
    providers_active: int = 0
    config_store_connected: bool = False
    logs_store_connected: bool = False


class AIProviderStatusResponse(BaseModel):
    """Status of an AI provider"""
    provider_code: str
    provider_name: str
    provider_type: str
    is_active: bool
    is_default: bool
    last_tested_at: Optional[datetime] = None
    last_test_status: Optional[str] = None
    requests_today: int = 0
    tokens_today: int = 0
    cost_today: Decimal = Decimal("0.0")


class AIUsageSummaryResponse(BaseModel):
    """Summary of AI usage statistics"""
    total_requests: int
    successful_requests: int
    failed_requests: int
    total_tokens: int
    total_cost: Decimal
    by_provider: Dict[str, Dict[str, Any]]
    by_use_case: Dict[str, Dict[str, Any]]
    by_model: Dict[str, Dict[str, Any]]
    period_start: datetime
    period_end: datetime


class TestProviderRequest(BaseModel):
    """Request to test an AI provider"""
    provider_code: str
    test_prompt: str = "Hello, respond with 'OK'."


class TestProviderResponse(BaseModel):
    """Response from provider test"""
    model_config = ConfigDict(protected_namespaces=())

    provider_code: str
    success: bool
    response_time_ms: int
    response: Optional[str] = None
    error: Optional[str] = None
    model_used: str


class AIServiceError(BaseModel):
    """Error response from AI service"""
    error: str
    error_code: str
    details: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None
