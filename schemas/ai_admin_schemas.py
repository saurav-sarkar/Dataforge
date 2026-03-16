"""
AI Admin Schemas — Pydantic models for AI Gateway management endpoints.

Covers: Providers, Virtual Keys, Use Cases, Budgets, Rate Limits,
Project AI Config, Usage Analytics, Model Pricing, Cost Alerts.

Location: schemas/ai_admin_schemas.py
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Any, Dict
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# =============================================================================
# PROVIDER SCHEMAS (uses existing AIProviderConfig model)
# =============================================================================

class AIProviderListResponse(BaseModel):
    """Provider summary for list endpoint."""
    id: UUID
    provider_code: str
    provider_name: str
    api_endpoint: str
    default_model: str
    available_models: Optional[list] = None
    is_active: bool
    is_default: bool
    cost_per_1k_input_tokens: Optional[float] = None
    cost_per_1k_output_tokens: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AIProviderCreate(BaseModel):
    """Create a new AI provider."""
    provider_code: str = Field(..., max_length=50)
    provider_name: str = Field(..., max_length=100)
    api_endpoint: str = Field(..., max_length=500)
    api_key_encrypted: str = Field(..., description="API key (will be stored encrypted)")
    api_version: Optional[str] = Field(None, max_length=50)
    default_model: str = Field(..., max_length=100)
    available_models: list = Field(default_factory=list)
    requests_per_minute: int = Field(default=60, ge=1)
    tokens_per_minute: int = Field(default=90000, ge=1)
    cost_per_1k_input_tokens: Optional[float] = Field(None, ge=0)
    cost_per_1k_output_tokens: Optional[float] = Field(None, ge=0)
    is_active: bool = True
    is_default: bool = False


class AIProviderUpdate(BaseModel):
    """Update an existing AI provider."""
    provider_name: Optional[str] = Field(None, max_length=100)
    api_endpoint: Optional[str] = Field(None, max_length=500)
    api_key_encrypted: Optional[str] = None
    api_version: Optional[str] = Field(None, max_length=50)
    default_model: Optional[str] = Field(None, max_length=100)
    available_models: Optional[list] = None
    requests_per_minute: Optional[int] = Field(None, ge=1)
    tokens_per_minute: Optional[int] = Field(None, ge=1)
    cost_per_1k_input_tokens: Optional[float] = Field(None, ge=0)
    cost_per_1k_output_tokens: Optional[float] = Field(None, ge=0)
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None


# =============================================================================
# USE CASE SCHEMAS (uses existing AIUseCaseConfig model)
# =============================================================================

class AIUseCaseListResponse(BaseModel):
    """Use case summary for list endpoint."""
    id: UUID
    provider_id: UUID
    use_case_code: str
    use_case_name: str
    description: Optional[str] = None
    model_override: Optional[str] = None
    temperature: float
    max_tokens: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


class AIUseCaseCreate(BaseModel):
    """Create a new use case."""
    model_config = ConfigDict(protected_namespaces=())

    provider_id: UUID
    use_case_code: str = Field(..., max_length=100)
    use_case_name: str = Field(..., max_length=200)
    description: Optional[str] = None
    model_override: Optional[str] = Field(None, max_length=100)
    system_prompt: str
    user_prompt_template: str
    temperature: float = Field(default=0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2000, ge=100, le=200000)
    is_active: bool = True


class AIUseCaseUpdate(BaseModel):
    """Update an existing use case."""
    model_config = ConfigDict(protected_namespaces=())

    provider_id: Optional[UUID] = None
    use_case_name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    model_override: Optional[str] = Field(None, max_length=100)
    system_prompt: Optional[str] = None
    user_prompt_template: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=100, le=200000)
    is_active: Optional[bool] = None


# =============================================================================
# VIRTUAL KEY SCHEMAS (governance_virtual_keys)
# =============================================================================

class VirtualKeyProviderConfigResponse(BaseModel):
    """Provider config within a virtual key."""
    id: int
    virtual_key_id: str
    provider: str
    weight: Optional[float] = None
    allowed_models: Optional[str] = None
    budget_id: Optional[str] = None
    rate_limit_id: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class VirtualKeyResponse(BaseModel):
    """Virtual key response."""
    id: str
    name: str
    description: Optional[str] = None
    value: str
    is_active: Optional[bool] = True
    team_id: Optional[str] = None
    customer_id: Optional[str] = None
    budget_id: Optional[str] = None
    rate_limit_id: Optional[str] = None
    provider_configs: List[VirtualKeyProviderConfigResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VirtualKeyCreate(BaseModel):
    """Create a virtual key."""
    id: str = Field(..., max_length=255)
    name: str = Field(..., max_length=255)
    description: Optional[str] = None
    value: str = Field(..., max_length=255)
    is_active: bool = True
    budget_id: Optional[str] = None
    rate_limit_id: Optional[str] = None
    customer_id: Optional[str] = None
    team_id: Optional[str] = None


class VirtualKeyUpdate(BaseModel):
    """Update a virtual key."""
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    budget_id: Optional[str] = None
    rate_limit_id: Optional[str] = None


# =============================================================================
# BUDGET SCHEMAS
# =============================================================================

class BudgetResponse(BaseModel):
    """Budget response with utilization."""
    id: str
    max_limit: float
    reset_duration: str
    current_usage: float = 0
    last_reset: Optional[datetime] = None
    utilization_pct: float = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BudgetCreate(BaseModel):
    """Create a budget."""
    id: str = Field(..., max_length=255)
    max_limit: float = Field(..., gt=0)
    reset_duration: str = Field(..., max_length=50)


class BudgetUpdate(BaseModel):
    """Update a budget."""
    max_limit: Optional[float] = Field(None, gt=0)
    reset_duration: Optional[str] = Field(None, max_length=50)


# =============================================================================
# RATE LIMIT SCHEMAS
# =============================================================================

class RateLimitResponse(BaseModel):
    """Rate limit response."""
    id: str
    token_max_limit: Optional[int] = None
    token_reset_duration: Optional[str] = None
    token_current_usage: int = 0
    token_last_reset: Optional[datetime] = None
    request_max_limit: Optional[int] = None
    request_reset_duration: Optional[str] = None
    request_current_usage: int = 0
    request_last_reset: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RateLimitCreate(BaseModel):
    """Create a rate limit."""
    id: str = Field(..., max_length=255)
    token_max_limit: Optional[int] = Field(None, ge=1)
    token_reset_duration: Optional[str] = Field(None, max_length=50)
    request_max_limit: Optional[int] = Field(None, ge=1)
    request_reset_duration: Optional[str] = Field(None, max_length=50)


class RateLimitUpdate(BaseModel):
    """Update a rate limit."""
    token_max_limit: Optional[int] = Field(None, ge=1)
    token_reset_duration: Optional[str] = Field(None, max_length=50)
    request_max_limit: Optional[int] = Field(None, ge=1)
    request_reset_duration: Optional[str] = Field(None, max_length=50)


# =============================================================================
# PROJECT AI CONFIG SCHEMAS
# =============================================================================

class ProjectAIConfigResponse(BaseModel):
    """Project AI configuration response."""
    id: UUID
    project_id: UUID
    is_ai_enabled: bool
    virtual_key_id: Optional[str] = None
    budget_id: Optional[str] = None
    rate_limit_id: Optional[str] = None
    allowed_providers: List[str] = []
    allowed_models: List[str] = []
    blocked_use_cases: List[str] = []
    max_tokens_per_request: int
    max_requests_per_hour: int
    require_approval_above_cost: Optional[float] = None
    cooling_off_period_hours: int = 0
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectAIConfigCreate(BaseModel):
    """Create/update project AI configuration."""
    is_ai_enabled: bool = True
    virtual_key_id: Optional[str] = None
    budget_id: Optional[str] = None
    rate_limit_id: Optional[str] = None
    allowed_providers: List[str] = []
    allowed_models: List[str] = []
    blocked_use_cases: List[str] = []
    max_tokens_per_request: int = Field(default=4096, ge=100, le=200000)
    max_requests_per_hour: int = Field(default=100, ge=1)
    require_approval_above_cost: Optional[float] = Field(None, ge=0)
    cooling_off_period_hours: int = Field(default=0, ge=0)
    notes: Optional[str] = None


# =============================================================================
# USAGE ANALYTICS SCHEMAS
# =============================================================================

class UsageSummaryResponse(BaseModel):
    """Platform-wide usage summary."""
    total_requests: int = 0
    total_tokens: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost: float = 0
    avg_duration_ms: float = 0
    success_rate: float = 0
    period_start: datetime
    period_end: datetime


class UsageByDimensionResponse(BaseModel):
    """Usage grouped by a dimension (provider, project, use case, model)."""
    dimension_id: Optional[str] = None
    dimension_name: str
    total_requests: int = 0
    total_tokens: int = 0
    total_cost: float = 0
    avg_duration_ms: float = 0
    success_rate: float = 0


class UsageTimelinePoint(BaseModel):
    """Single point on a usage timeline."""
    timestamp: datetime
    requests: int = 0
    tokens: int = 0
    cost: float = 0
    avg_latency_ms: float = 0


class CostForecastResponse(BaseModel):
    """Cost forecast based on trends."""
    horizon_days: int
    projected_cost: float
    daily_avg_cost: float
    daily_avg_requests: int
    trend_direction: str  # 'increasing', 'decreasing', 'stable'
    confidence: float  # 0-1


# =============================================================================
# REQUEST LOG SCHEMAS
# =============================================================================

class RequestLogResponse(BaseModel):
    """Individual request log entry."""
    id: UUID
    provider_id: UUID
    use_case_id: Optional[UUID] = None
    project_id: Optional[UUID] = None
    model_used: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost: Optional[float] = None
    response_time_ms: Optional[int] = None
    success: bool
    error_message: Optional[str] = None
    requested_by: Optional[str] = None
    request_timestamp: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


class RequestLogDetailResponse(RequestLogResponse):
    """Detailed request log with provider/use case names."""
    provider_name: Optional[str] = None
    use_case_code: Optional[str] = None
    project_name: Optional[str] = None


class PaginatedRequestLogs(BaseModel):
    """Paginated list of request logs."""
    items: List[RequestLogResponse]
    total: int
    skip: int
    limit: int


# =============================================================================
# MODEL PRICING SCHEMAS
# =============================================================================

class ModelPricingResponse(BaseModel):
    """Model pricing entry."""
    id: int
    model: str
    provider: str
    mode: str
    input_cost_per_token: float
    output_cost_per_token: float
    cache_read_input_token_cost: Optional[float] = None
    cache_creation_input_token_cost: Optional[float] = None
    cache_read_input_image_token_cost: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class PaginatedModelPricing(BaseModel):
    """Paginated list of model pricing."""
    items: List[ModelPricingResponse]
    total: int
    skip: int
    limit: int


# =============================================================================
# COST ALERT SCHEMAS
# =============================================================================

class CostAlertResponse(BaseModel):
    """Cost alert response."""
    id: UUID
    scope: str
    scope_id: Optional[str] = None
    threshold_amount: float
    threshold_type: str
    notification_channels: List[str] = ["in_app"]
    is_active: bool
    last_triggered_at: Optional[datetime] = None
    created_by: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CostAlertCreate(BaseModel):
    """Create a cost alert."""
    scope: str = Field(..., pattern="^(platform|project|virtual_key)$")
    scope_id: Optional[str] = None
    threshold_amount: float = Field(..., gt=0)
    threshold_type: str = Field(..., pattern="^(absolute|percentage_of_budget)$")
    notification_channels: List[str] = ["in_app"]


class CostAlertUpdate(BaseModel):
    """Update a cost alert."""
    threshold_amount: Optional[float] = Field(None, gt=0)
    threshold_type: Optional[str] = Field(None, pattern="^(absolute|percentage_of_budget)$")
    notification_channels: Optional[List[str]] = None
    is_active: Optional[bool] = None
