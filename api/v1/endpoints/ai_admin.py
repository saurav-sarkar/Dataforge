"""
AI Admin Endpoints (Super User Only)

Administrative endpoints for managing AI services, monitoring usage,
and configuring the AI Gateway.

Organized by domain:
- AI Gateway Health & Status
- Provider Management (CRUD)
- Use Case Management (CRUD)
- Virtual Key Management (CRUD)
- Budget & Rate Limit Management (CRUD)
- Project AI Config (guardrails)
- Usage Analytics & Logs
- Model Pricing
- Cost Alerts

Location: api/v1/endpoints/ai_admin.py
"""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies.auth import get_current_super_user
from src.core.database import get_platform_db
from schemas.ai_schemas import (
    AIGatewayHealthResponse,
    TestProviderRequest,
    TestProviderResponse,
)
from schemas.ai_admin_schemas import (
    # Provider
    AIProviderListResponse,
    AIProviderCreate,
    AIProviderUpdate,
    # Use Case
    AIUseCaseListResponse,
    AIUseCaseCreate,
    AIUseCaseUpdate,
    # Virtual Key
    VirtualKeyResponse,
    VirtualKeyCreate,
    VirtualKeyUpdate,
    # Budget
    BudgetResponse,
    BudgetCreate,
    BudgetUpdate,
    # Rate Limit
    RateLimitResponse,
    RateLimitCreate,
    RateLimitUpdate,
    # Project AI Config
    ProjectAIConfigResponse,
    ProjectAIConfigCreate,
    # Usage
    UsageSummaryResponse,
    UsageByDimensionResponse,
    UsageTimelinePoint,
    CostForecastResponse,
    RequestLogResponse,
    PaginatedRequestLogs,
    # Model Pricing
    ModelPricingResponse,
    PaginatedModelPricing,
    # Cost Alerts
    CostAlertResponse,
    CostAlertCreate,
    CostAlertUpdate,
)
from services.ai_admin_service import (
    ProviderService,
    UseCaseService,
    VirtualKeyService,
    BudgetService,
    RateLimitService,
    ProjectAIConfigService,
    UsageAnalyticsService,
    ModelPricingService,
    CostAlertService,
)
from services.ai_gateway_client import (
    AIGatewayClient,
    AIGatewayError,
    AIGatewayConnectionError,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/ai-admin",
    tags=["AI Administration"],
    dependencies=[Depends(get_current_super_user)],
)


# =============================================================================
# AI GATEWAY HEALTH & STATUS
# =============================================================================

@router.get(
    "/health",
    response_model=AIGatewayHealthResponse,
    summary="Check AI Gateway Health",
)
async def check_ai_gateway_health():
    """Check AI Gateway health and connectivity."""
    client = AIGatewayClient()
    try:
        health = await client.health_check()
        try:
            providers = await client.get_provider_status()
            providers_active = len([p for p in providers.get("providers", []) if p.get("active")])
        except Exception:
            providers_active = 0
        return AIGatewayHealthResponse(
            status=health.status,
            version=health.version,
            uptime_seconds=health.uptime_seconds,
            providers_active=providers_active,
            config_store_connected=health.status in ["healthy", "ok"],
            logs_store_connected=health.status in ["healthy", "ok"],
        )
    except AIGatewayConnectionError:
        return AIGatewayHealthResponse(
            status="unavailable",
            providers_active=0,
            config_store_connected=False,
            logs_store_connected=False,
        )
    finally:
        await client.close()


# =============================================================================
# PROVIDER MANAGEMENT
# =============================================================================

@router.get("/providers", response_model=List[AIProviderListResponse], summary="List AI Providers")
def list_providers(db: Session = Depends(get_platform_db)):
    """List all AI provider configurations."""
    return ProviderService.list_providers(db)


@router.post("/providers", response_model=AIProviderListResponse, status_code=201, summary="Create Provider")
def create_provider(data: AIProviderCreate, db: Session = Depends(get_platform_db)):
    """Create a new AI provider configuration."""
    return ProviderService.create_provider(db, data.model_dump())


@router.put("/providers/{provider_id}", response_model=AIProviderListResponse, summary="Update Provider")
def update_provider(provider_id: UUID, data: AIProviderUpdate, db: Session = Depends(get_platform_db)):
    """Update an existing provider configuration."""
    return ProviderService.update_provider(db, provider_id, data.model_dump(exclude_unset=True))


@router.delete("/providers/{provider_id}", summary="Deactivate Provider")
def delete_provider(provider_id: UUID, db: Session = Depends(get_platform_db)):
    """Soft-delete (deactivate) a provider."""
    return ProviderService.delete_provider(db, provider_id)


@router.post("/providers/{provider_id}/toggle", response_model=AIProviderListResponse, summary="Toggle Provider")
def toggle_provider(provider_id: UUID, db: Session = Depends(get_platform_db)):
    """Enable or disable a provider."""
    return ProviderService.toggle_provider(db, provider_id)


@router.post("/providers/{provider_id}/set-default", response_model=AIProviderListResponse, summary="Set Default Provider")
def set_default_provider(provider_id: UUID, db: Session = Depends(get_platform_db)):
    """Set a provider as the default."""
    return ProviderService.set_default_provider(db, provider_id)


# =============================================================================
# PROVIDER TESTING (existing, kept as-is)
# =============================================================================

@router.post(
    "/test-provider/{provider_code}",
    response_model=TestProviderResponse,
    summary="Test AI Provider Connectivity",
)
async def test_provider(
    provider_code: str,
    request: Optional[TestProviderRequest] = None,
    db: Session = Depends(get_platform_db),
):
    """Send a test request to verify AI provider connectivity."""
    import time

    provider_models = {
        "anthropic": "claude-3-5-haiku-20241022",
        "openai": "gpt-4o-mini",
        "gemini": "gemini-1.5-flash",
        "ollama": "llama3.2",
    }

    model = provider_models.get(provider_code.lower())
    if not model:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {provider_code}")

    test_prompt = request.test_prompt if request else "Hello, respond with 'OK'."
    client = AIGatewayClient()
    start_time = time.time()

    try:
        response = await client.chat_completion(
            messages=[{"role": "user", "content": test_prompt}],
            model=model,
            max_tokens=50,
            temperature=0,
        )
        response_time_ms = int((time.time() - start_time) * 1000)
        response_text = response.choices[0].message.content if response.choices else None
        return TestProviderResponse(
            provider_code=provider_code,
            success=True,
            response_time_ms=response_time_ms,
            response=response_text,
            error=None,
            model_used=model,
        )
    except AIGatewayError as e:
        response_time_ms = int((time.time() - start_time) * 1000)
        return TestProviderResponse(
            provider_code=provider_code,
            success=False,
            response_time_ms=response_time_ms,
            response=None,
            error=e.message,
            model_used=model,
        )
    finally:
        await client.close()


# =============================================================================
# USE CASE MANAGEMENT
# =============================================================================

@router.get("/use-cases", response_model=List[AIUseCaseListResponse], summary="List Use Cases")
def list_use_cases(db: Session = Depends(get_platform_db)):
    """List all AI use case configurations."""
    return UseCaseService.list_use_cases(db)


@router.post("/use-cases", response_model=AIUseCaseListResponse, status_code=201, summary="Create Use Case")
def create_use_case(data: AIUseCaseCreate, db: Session = Depends(get_platform_db)):
    """Create a new AI use case configuration."""
    return UseCaseService.create_use_case(db, data.model_dump())


@router.put("/use-cases/{use_case_id}", response_model=AIUseCaseListResponse, summary="Update Use Case")
def update_use_case(use_case_id: UUID, data: AIUseCaseUpdate, db: Session = Depends(get_platform_db)):
    """Update an existing use case configuration."""
    return UseCaseService.update_use_case(db, use_case_id, data.model_dump(exclude_unset=True))


@router.post("/use-cases/{use_case_id}/toggle", response_model=AIUseCaseListResponse, summary="Toggle Use Case")
def toggle_use_case(use_case_id: UUID, db: Session = Depends(get_platform_db)):
    """Enable or disable a use case."""
    return UseCaseService.toggle_use_case(db, use_case_id)


# =============================================================================
# VIRTUAL KEY MANAGEMENT
# =============================================================================

@router.get("/virtual-keys", response_model=List[VirtualKeyResponse], summary="List Virtual Keys")
def list_virtual_keys_db(db: Session = Depends(get_platform_db)):
    """List all virtual keys from the governance database."""
    return VirtualKeyService.list_virtual_keys(db)


@router.post("/virtual-keys", response_model=VirtualKeyResponse, status_code=201, summary="Create Virtual Key")
def create_virtual_key(data: VirtualKeyCreate, db: Session = Depends(get_platform_db)):
    """Create a new virtual key."""
    return VirtualKeyService.create_virtual_key(db, data.model_dump())


@router.put("/virtual-keys/{key_id}", response_model=VirtualKeyResponse, summary="Update Virtual Key")
def update_virtual_key(key_id: str, data: VirtualKeyUpdate, db: Session = Depends(get_platform_db)):
    """Update a virtual key."""
    return VirtualKeyService.update_virtual_key(db, key_id, data.model_dump(exclude_unset=True))


@router.delete("/virtual-keys/{key_id}", summary="Revoke Virtual Key")
def revoke_virtual_key(key_id: str, db: Session = Depends(get_platform_db)):
    """Revoke (deactivate) a virtual key."""
    return VirtualKeyService.revoke_virtual_key(db, key_id)


@router.get("/virtual-keys/{key_id}/usage", summary="Virtual Key Usage")
def get_virtual_key_usage(key_id: str, db: Session = Depends(get_platform_db)):
    """Get usage statistics for a virtual key."""
    return VirtualKeyService.get_virtual_key_usage(db, key_id)


# =============================================================================
# BUDGET MANAGEMENT
# =============================================================================

@router.get("/budgets", response_model=List[BudgetResponse], summary="List Budgets")
def list_budgets(db: Session = Depends(get_platform_db)):
    """List all budget configurations."""
    return BudgetService.list_budgets(db)


@router.post("/budgets", response_model=BudgetResponse, status_code=201, summary="Create Budget")
def create_budget(data: BudgetCreate, db: Session = Depends(get_platform_db)):
    """Create a new budget."""
    budget = BudgetService.create_budget(db, data.model_dump())
    max_limit = float(budget.max_limit) if budget.max_limit else 0
    return BudgetResponse(
        id=budget.id, max_limit=max_limit, reset_duration=budget.reset_duration,
        current_usage=0, utilization_pct=0, created_at=budget.created_at,
        updated_at=budget.updated_at,
    )


@router.put("/budgets/{budget_id}", response_model=BudgetResponse, summary="Update Budget")
def update_budget(budget_id: str, data: BudgetUpdate, db: Session = Depends(get_platform_db)):
    """Update a budget."""
    budget = BudgetService.update_budget(db, budget_id, data.model_dump(exclude_unset=True))
    max_limit = float(budget.max_limit) if budget.max_limit else 0
    current_usage = float(budget.current_usage) if budget.current_usage else 0
    utilization_pct = (current_usage / max_limit * 100) if max_limit > 0 else 0
    return BudgetResponse(
        id=budget.id, max_limit=max_limit, reset_duration=budget.reset_duration,
        current_usage=current_usage, last_reset=budget.last_reset,
        utilization_pct=round(utilization_pct, 2),
        created_at=budget.created_at, updated_at=budget.updated_at,
    )


@router.delete("/budgets/{budget_id}", summary="Delete Budget")
def delete_budget(budget_id: str, db: Session = Depends(get_platform_db)):
    """Delete a budget (blocked if assigned to active keys)."""
    return BudgetService.delete_budget(db, budget_id)


# =============================================================================
# RATE LIMIT MANAGEMENT
# =============================================================================

@router.get("/rate-limits", response_model=List[RateLimitResponse], summary="List Rate Limits")
def list_rate_limits(db: Session = Depends(get_platform_db)):
    """List all rate limit configurations."""
    return RateLimitService.list_rate_limits(db)


@router.post("/rate-limits", response_model=RateLimitResponse, status_code=201, summary="Create Rate Limit")
def create_rate_limit(data: RateLimitCreate, db: Session = Depends(get_platform_db)):
    """Create a new rate limit."""
    return RateLimitService.create_rate_limit(db, data.model_dump())


@router.put("/rate-limits/{rate_limit_id}", response_model=RateLimitResponse, summary="Update Rate Limit")
def update_rate_limit(rate_limit_id: str, data: RateLimitUpdate, db: Session = Depends(get_platform_db)):
    """Update a rate limit."""
    return RateLimitService.update_rate_limit(db, rate_limit_id, data.model_dump(exclude_unset=True))


@router.delete("/rate-limits/{rate_limit_id}", summary="Delete Rate Limit")
def delete_rate_limit(rate_limit_id: str, db: Session = Depends(get_platform_db)):
    """Delete a rate limit (blocked if assigned)."""
    return RateLimitService.delete_rate_limit(db, rate_limit_id)


# =============================================================================
# PROJECT AI CONFIG (Guardrails)
# =============================================================================

@router.get("/projects/{project_id}/ai-config", response_model=ProjectAIConfigResponse,
            summary="Get Project AI Config")
def get_project_ai_config(project_id: UUID, db: Session = Depends(get_platform_db)):
    """Get AI configuration for a project."""
    config = ProjectAIConfigService.get_config(db, project_id)
    if not config:
        raise HTTPException(status_code=404, detail="No AI config for this project")
    return config


@router.put("/projects/{project_id}/ai-config", response_model=ProjectAIConfigResponse,
            summary="Update Project AI Config")
def update_project_ai_config(project_id: UUID, data: ProjectAIConfigCreate,
                             db: Session = Depends(get_platform_db)):
    """Create or update AI configuration for a project."""
    return ProjectAIConfigService.upsert_config(db, project_id, data.model_dump())


@router.get("/projects/{project_id}/ai-budget", summary="Get Project AI Budget")
def get_project_ai_budget(project_id: UUID, db: Session = Depends(get_platform_db)):
    """Get AI budget and usage for a project."""
    return ProjectAIConfigService.get_project_budget(db, project_id)


@router.get("/projects/{project_id}/ai-usage", summary="Get Project AI Usage")
def get_project_ai_usage(
    project_id: UUID,
    period: str = Query("30d", regex="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_platform_db),
):
    """Get AI usage summary for a project."""
    return ProjectAIConfigService.get_project_usage(db, project_id, period, start_date, end_date)


@router.get("/projects/{project_id}/allowed-models", summary="Get Allowed Models")
def get_allowed_models(project_id: UUID, db: Session = Depends(get_platform_db)):
    """Get the list of allowed AI models for a project."""
    return ProjectAIConfigService.get_allowed_models(db, project_id)


@router.put("/projects/{project_id}/allowed-models", summary="Set Allowed Models")
def set_allowed_models(project_id: UUID, models: List[str],
                       db: Session = Depends(get_platform_db)):
    """Set the list of allowed AI models for a project."""
    config = ProjectAIConfigService.set_allowed_models(db, project_id, models)
    return {"allowed_models": config.allowed_models}


# =============================================================================
# USAGE ANALYTICS & LOGS
# =============================================================================

@router.get("/usage/summary", response_model=UsageSummaryResponse, summary="Usage Summary")
def get_usage_summary(
    period: str = Query("30d", regex="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_platform_db),
):
    """Get platform-wide usage summary."""
    return UsageAnalyticsService.get_summary(db, period, start_date, end_date)


@router.get("/usage/by-project", response_model=List[UsageByDimensionResponse], summary="Usage by Project")
def get_usage_by_project(
    period: str = Query("30d", regex="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_platform_db),
):
    """Get usage breakdown by project."""
    return UsageAnalyticsService.get_by_project(db, period, start_date, end_date)


@router.get("/usage/by-provider", response_model=List[UsageByDimensionResponse], summary="Usage by Provider")
def get_usage_by_provider(
    period: str = Query("30d", regex="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_platform_db),
):
    """Get usage breakdown by provider."""
    return UsageAnalyticsService.get_by_provider(db, period, start_date, end_date)


@router.get("/usage/by-use-case", response_model=List[UsageByDimensionResponse], summary="Usage by Use Case")
def get_usage_by_use_case(
    period: str = Query("30d", regex="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_platform_db),
):
    """Get usage breakdown by use case."""
    return UsageAnalyticsService.get_by_use_case(db, period, start_date, end_date)


@router.get("/usage/by-model", response_model=List[UsageByDimensionResponse], summary="Usage by Model")
def get_usage_by_model(
    period: str = Query("30d", regex="^(today|7d|30d|90d|custom)$"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_platform_db),
):
    """Get usage breakdown by model."""
    return UsageAnalyticsService.get_by_model(db, period, start_date, end_date)


@router.get("/usage/timeline", response_model=List[UsageTimelinePoint], summary="Usage Timeline")
def get_usage_timeline(
    period: str = Query("30d", regex="^(today|7d|30d|90d|custom)$"),
    granularity: str = Query("daily", regex="^(hourly|daily|weekly|monthly)$"),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_platform_db),
):
    """Get usage over time with configurable granularity."""
    return UsageAnalyticsService.get_timeline(db, period, granularity, start_date, end_date)


@router.get("/usage/logs", response_model=PaginatedRequestLogs, summary="Request Logs")
def get_usage_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    status: Optional[str] = Query(None, alias="status"),
    provider_id: Optional[str] = None,
    project_id: Optional[str] = None,
    use_case_code: Optional[str] = None,
    model: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    sort_by: str = Query("request_timestamp"),
    sort_order: str = Query("desc", regex="^(asc|desc)$"),
    db: Session = Depends(get_platform_db),
):
    """Get paginated request-level logs."""
    return UsageAnalyticsService.get_logs(
        db, skip=skip, limit=limit, status_filter=status,
        provider_id=provider_id, project_id=project_id,
        use_case_code=use_case_code, model=model,
        start_date=start_date, end_date=end_date,
        sort_by=sort_by, sort_order=sort_order,
    )


@router.get("/usage/logs/{log_id}", response_model=RequestLogResponse, summary="Request Log Detail")
def get_usage_log_detail(log_id: UUID, db: Session = Depends(get_platform_db)):
    """Get individual request log detail."""
    return UsageAnalyticsService.get_log_detail(db, log_id)


@router.get("/usage/cost-forecast", response_model=CostForecastResponse, summary="Cost Forecast")
def get_cost_forecast(
    horizon_days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_platform_db),
):
    """Get cost projection based on recent trends."""
    return UsageAnalyticsService.get_cost_forecast(db, horizon_days)


# =============================================================================
# MODEL PRICING
# =============================================================================

@router.get("/model-pricing", response_model=PaginatedModelPricing, summary="List Model Pricing")
def list_model_pricing(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    provider: Optional[str] = None,
    model: Optional[str] = None,
    mode: Optional[str] = None,
    db: Session = Depends(get_platform_db),
):
    """List all model pricing (paginated, filterable)."""
    return ModelPricingService.list_pricing(db, skip=skip, limit=limit,
                                            provider=provider, model=model, mode=mode)


@router.post("/model-pricing/sync", summary="Sync Model Pricing")
def sync_model_pricing(db: Session = Depends(get_platform_db)):
    """Trigger pricing sync from external source."""
    return ModelPricingService.sync_pricing(db)


@router.get("/model-pricing/providers", response_model=List[str], summary="Distinct Pricing Providers")
def get_pricing_providers(db: Session = Depends(get_platform_db)):
    """List distinct providers in the pricing table."""
    return ModelPricingService.get_distinct_providers(db)


@router.get("/model-pricing/models", response_model=List[str], summary="Distinct Pricing Models")
def get_pricing_models(db: Session = Depends(get_platform_db)):
    """List distinct models in the pricing table."""
    return ModelPricingService.get_distinct_models(db)


# =============================================================================
# COST ALERTS
# =============================================================================

@router.get("/cost-alerts", response_model=List[CostAlertResponse], summary="List Cost Alerts")
def list_cost_alerts(db: Session = Depends(get_platform_db)):
    """List all cost alert configurations."""
    return CostAlertService.list_alerts(db)


@router.post("/cost-alerts", response_model=CostAlertResponse, status_code=201, summary="Create Cost Alert")
def create_cost_alert(data: CostAlertCreate, db: Session = Depends(get_platform_db)):
    """Create a new cost alert."""
    return CostAlertService.create_alert(db, data.model_dump())


@router.put("/cost-alerts/{alert_id}", response_model=CostAlertResponse, summary="Update Cost Alert")
def update_cost_alert(alert_id: UUID, data: CostAlertUpdate, db: Session = Depends(get_platform_db)):
    """Update a cost alert."""
    return CostAlertService.update_alert(db, alert_id, data.model_dump(exclude_unset=True))


@router.delete("/cost-alerts/{alert_id}", summary="Delete Cost Alert")
def delete_cost_alert(alert_id: UUID, db: Session = Depends(get_platform_db)):
    """Delete a cost alert."""
    return CostAlertService.delete_alert(db, alert_id)


# =============================================================================
# AI GATEWAY MANAGEMENT
# =============================================================================

@router.get("/gateway/metrics", summary="Get AI Gateway Metrics")
async def get_ai_gateway_metrics():
    """Get Prometheus-format metrics from AI Gateway."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get("http://ai-gateway:8080/metrics")
            if response.status_code != 200:
                raise HTTPException(status_code=503, detail="Metrics unavailable")
            return {"content_type": "text/plain", "data": response.text}
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Failed: {str(e)}")


@router.post("/gateway/reload-config", summary="Reload AI Gateway Config")
async def reload_ai_gateway_config():
    """Signal AI Gateway to reload its configuration."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post("http://ai-gateway:8080/management/v1/config/reload")
            if response.status_code == 200:
                return {"status": "success", "message": "Config reloaded"}
            elif response.status_code == 404:
                return {"status": "not_supported", "message": "Reload not supported"}
            else:
                return {"status": "error", "message": f"Response: {response.status_code}"}
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Failed: {str(e)}")
