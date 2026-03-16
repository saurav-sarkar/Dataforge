# DataForge AI — AI Gateway User Interface

## Comprehensive Design & Implementation Playbook

**Version:** 1.0
**Date:** February 2026
**Status:** Architecture & Build Plan
**Audience:** Claude Code, Frontend Engineers, Platform Architects
**Backend:** Bifrost (Maxim AI) — High-Performance LLM Gateway

---

## 1. Executive Summary

DataForge AI uses AI capabilities across multiple modules: data cleansing suggestions, mapping recommendations, deduplication analysis, data chat, and more. All AI traffic is routed through **Bifrost**, a high-performance open-source LLM gateway (written in Go, <11µs overhead at 5K RPS) that provides unified access to 15+ AI providers via an OpenAI-compatible API.

This document defines the comprehensive **AI Gateway Management UI** — a Super User–facing control center that exposes every Bifrost capability through the DataForge AI frontend. The UI enables platform administrators to configure providers, manage virtual keys, set guardrails per project, monitor consumption, enforce budgets, and view real-time analytics — all without touching configuration files.

### What Bifrost Provides (Backend)

- Unified OpenAI-compatible API across all providers (OpenAI, Anthropic, AWS Bedrock, Google Vertex, Mistral, etc.)
- Automatic failover and load balancing across providers/keys
- Semantic caching (vector-based, not exact-match)
- Virtual key management with per-key budgets and rate limits
- Prometheus-format metrics and comprehensive logging
- Governance plugins: budgets, rate limits, access control
- Zero-configuration deployment with web UI

### What We Build (Frontend)

A full-featured **AI Gateway Administration UI** within DataForge AI's existing frontend, accessible to Super Users, providing dashboard-driven visibility and control over all AI operations across the platform.

---

## 2. Existing Backend Infrastructure

### 2.1 Database Tables (Already Deployed)

The platform database already contains the complete schema for AI Gateway governance:

| Table | Purpose | Row Count |
|-------|---------|-----------|
| `ai_provider_configs` | Provider registration (endpoint, auth, models, status) | 3 |
| `ai_use_case_configs` | Use case definitions (cleansing, mapping, dedup, chat) | 5 |
| `ai_usage_logs` | Per-request log (provider, model, tokens, cost, duration, project) | 0 |
| `governance_virtual_keys` | Virtual API keys with budget/rate-limit associations | ~8 |
| `governance_virtual_key_provider_configs` | Per-key provider routing with budget/rate-limit FKs | 8 |
| `governance_model_configs` | Model-level config (rate limits, budgets per model+provider) | 0 |
| `governance_model_pricing` | Pricing per model/provider/mode (input/output/cache tokens) | 2,438 |
| `governance_rate_limits` | Rate limit definitions (token limits, request limits, reset durations) | — |
| `governance_budgets` | Budget definitions (max limit, reset duration, current usage) | — |
| `framework_configs` | Framework-level settings (pricing sync URL, interval) | 0 |

### 2.2 API Endpoints (Already Deployed)

All backend endpoints exist under the `AI Administration` tag group:

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/ai-admin/health` | Check Bifrost gateway health and connectivity |
| `GET` | `/api/v1/ai-admin/virtual-keys` | List all virtual keys configured in Bifrost |
| `POST` | `/api/v1/ai-admin/test-provider/{provider_code}` | Test AI provider connectivity |
| `GET` | `/api/v1/ai-admin/bifrost/metrics` | Get Prometheus-format metrics from Bifrost |
| `POST` | `/api/v1/ai-admin/bifrost/reload-config` | Signal Bifrost to reload its configuration |

### 2.3 Response Schemas (Already Deployed)

```
BifrostHealthResponse:
  - status: string
  - version: string | null
  - uptime_seconds: integer | null
  - providers_active: integer (default: 0)
  - config_store_connected: boolean
  - logs_store_connected: boolean

TestProviderRequest:
  - provider_code: string (required)

TestProviderResponse:
  - provider_code: string
  - success: boolean
  - response_time_ms: integer
  - response: string | null
  - error: string | null
  - model_used: string
```

---

## 3. Backend Enhancements Required

Before the frontend can be fully built, the following additional API endpoints are needed. These extend the existing `ai-admin` router.

### 3.1 New API Endpoints to Build

#### Provider Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/ai-admin/providers` | List all AI provider configurations |
| `POST` | `/api/v1/ai-admin/providers` | Create new AI provider configuration |
| `PUT` | `/api/v1/ai-admin/providers/{provider_id}` | Update provider configuration |
| `DELETE` | `/api/v1/ai-admin/providers/{provider_id}` | Deactivate provider (soft delete) |
| `POST` | `/api/v1/ai-admin/providers/{provider_id}/toggle` | Enable/disable a provider |
| `POST` | `/api/v1/ai-admin/providers/{provider_id}/set-default` | Set as default provider |

#### Use Case Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/ai-admin/use-cases` | List all AI use case configurations |
| `POST` | `/api/v1/ai-admin/use-cases` | Create new use case |
| `PUT` | `/api/v1/ai-admin/use-cases/{use_case_id}` | Update use case config |
| `POST` | `/api/v1/ai-admin/use-cases/{use_case_id}/toggle` | Enable/disable use case |

#### Virtual Key Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/ai-admin/virtual-keys` | Create new virtual key |
| `PUT` | `/api/v1/ai-admin/virtual-keys/{key_id}` | Update virtual key |
| `DELETE` | `/api/v1/ai-admin/virtual-keys/{key_id}` | Revoke virtual key |
| `GET` | `/api/v1/ai-admin/virtual-keys/{key_id}/usage` | Get usage stats for key |

#### Budget & Rate Limit Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/ai-admin/budgets` | List all budget configurations |
| `POST` | `/api/v1/ai-admin/budgets` | Create budget |
| `PUT` | `/api/v1/ai-admin/budgets/{budget_id}` | Update budget |
| `DELETE` | `/api/v1/ai-admin/budgets/{budget_id}` | Delete budget |
| `GET` | `/api/v1/ai-admin/rate-limits` | List all rate limit configs |
| `POST` | `/api/v1/ai-admin/rate-limits` | Create rate limit |
| `PUT` | `/api/v1/ai-admin/rate-limits/{rate_limit_id}` | Update rate limit |
| `DELETE` | `/api/v1/ai-admin/rate-limits/{rate_limit_id}` | Delete rate limit |

#### Project AI Guardrails

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/ai-admin/projects/{project_id}/ai-config` | Get project AI configuration |
| `PUT` | `/api/v1/ai-admin/projects/{project_id}/ai-config` | Update project AI config |
| `GET` | `/api/v1/ai-admin/projects/{project_id}/ai-budget` | Get project AI budget & usage |
| `PUT` | `/api/v1/ai-admin/projects/{project_id}/ai-budget` | Set project AI budget |
| `GET` | `/api/v1/ai-admin/projects/{project_id}/ai-usage` | Get project AI usage summary |
| `GET` | `/api/v1/ai-admin/projects/{project_id}/allowed-models` | Get allowed models for project |
| `PUT` | `/api/v1/ai-admin/projects/{project_id}/allowed-models` | Set allowed models for project |

#### Usage Analytics & Logs

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/ai-admin/usage/summary` | Platform-wide usage summary (tokens, cost, requests) |
| `GET` | `/api/v1/ai-admin/usage/by-project` | Usage breakdown by project |
| `GET` | `/api/v1/ai-admin/usage/by-provider` | Usage breakdown by provider |
| `GET` | `/api/v1/ai-admin/usage/by-use-case` | Usage breakdown by use case |
| `GET` | `/api/v1/ai-admin/usage/by-model` | Usage breakdown by model |
| `GET` | `/api/v1/ai-admin/usage/timeline` | Usage over time (hourly/daily/weekly) |
| `GET` | `/api/v1/ai-admin/usage/logs` | Paginated request-level logs |
| `GET` | `/api/v1/ai-admin/usage/logs/{log_id}` | Individual log detail |
| `GET` | `/api/v1/ai-admin/usage/cost-forecast` | Cost projection based on trends |

#### Model Pricing

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/ai-admin/model-pricing` | List all model pricing (paginated, filterable) |
| `POST` | `/api/v1/ai-admin/model-pricing/sync` | Trigger pricing sync from external source |
| `GET` | `/api/v1/ai-admin/model-pricing/providers` | List distinct providers in pricing table |
| `GET` | `/api/v1/ai-admin/model-pricing/models` | List distinct models in pricing table |

**Total New Endpoints: ~42**

### 3.2 New Database Tables Required

#### `project_ai_configs` — Per-project AI guardrails

```sql
CREATE TABLE project_ai_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id),
    is_ai_enabled BOOLEAN DEFAULT true,
    virtual_key_id VARCHAR(255) REFERENCES governance_virtual_keys(id),
    budget_id VARCHAR(255) REFERENCES governance_budgets(id),
    rate_limit_id VARCHAR(255) REFERENCES governance_rate_limits(id),
    allowed_providers JSONB DEFAULT '[]',       -- ["anthropic", "openai"]
    allowed_models JSONB DEFAULT '[]',          -- ["claude-sonnet-4-5-*", "gpt-4o"]
    blocked_use_cases JSONB DEFAULT '[]',       -- ["ai_chat"] 
    max_tokens_per_request INTEGER DEFAULT 4096,
    max_requests_per_hour INTEGER DEFAULT 100,
    require_approval_above_cost NUMERIC(10,4),  -- governance approval if single request > $X
    cooling_off_period_hours INTEGER DEFAULT 0,
    notes TEXT,
    created_by VARCHAR(100),
    updated_by VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(project_id)
);
```

#### `ai_cost_alerts` — Cost threshold alerting

```sql
CREATE TABLE ai_cost_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scope VARCHAR(20) NOT NULL,            -- 'platform', 'project', 'virtual_key'
    scope_id VARCHAR(255),                 -- project_id or virtual_key_id
    threshold_amount NUMERIC(10,2) NOT NULL,
    threshold_type VARCHAR(20) NOT NULL,   -- 'absolute', 'percentage_of_budget'
    notification_channels JSONB DEFAULT '["in_app"]',
    is_active BOOLEAN DEFAULT true,
    last_triggered_at TIMESTAMPTZ,
    created_by VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### 3.3 New Pydantic Schemas

**File: `schemas/ai_admin_schemas.py`**

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from decimal import Decimal

# --- Provider Schemas ---
class AIProviderCreate(BaseModel):
    provider_code: str = Field(max_length=50)
    provider_name: str = Field(max_length=200)
    provider_type: str = Field(max_length=50)  # "llm", "embedding", "vision"
    description: Optional[str] = None
    api_endpoint: str = Field(max_length=500)
    api_key_encrypted: Optional[str] = None
    api_key_env_var: Optional[str] = None
    auth_type: str = Field(default="api_key", max_length=50)
    default_model: Optional[str] = None
    supported_models: Optional[list] = None
    is_active: bool = True
    is_default: bool = False

class AIProviderResponse(BaseModel):
    id: UUID
    provider_code: str
    provider_name: str
    provider_type: str
    description: Optional[str]
    api_endpoint: str
    auth_type: str
    default_model: Optional[str]
    supported_models: Optional[list]
    is_active: bool
    is_default: bool
    created_at: datetime
    updated_at: datetime

# --- Usage Summary Schemas ---
class UsageSummaryResponse(BaseModel):
    total_requests: int
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    total_cost: Decimal
    avg_duration_ms: float
    success_rate: float
    period_start: datetime
    period_end: datetime

class UsageByProjectResponse(BaseModel):
    project_id: UUID
    project_name: str
    project_code: str
    total_requests: int
    total_tokens: int
    total_cost: Decimal
    budget_limit: Optional[Decimal]
    budget_utilization_pct: Optional[float]

class UsageTimelinePoint(BaseModel):
    timestamp: datetime
    requests: int
    tokens: int
    cost: Decimal
    avg_latency_ms: float

# --- Project AI Config Schemas ---
class ProjectAIConfigCreate(BaseModel):
    is_ai_enabled: bool = True
    virtual_key_id: Optional[str] = None
    budget_id: Optional[str] = None
    rate_limit_id: Optional[str] = None
    allowed_providers: List[str] = []
    allowed_models: List[str] = []
    blocked_use_cases: List[str] = []
    max_tokens_per_request: int = 4096
    max_requests_per_hour: int = 100
    require_approval_above_cost: Optional[Decimal] = None
    notes: Optional[str] = None

class ProjectAIConfigResponse(ProjectAIConfigCreate):
    id: UUID
    project_id: UUID
    created_at: datetime
    updated_at: datetime

# --- Budget Schemas ---
class BudgetCreate(BaseModel):
    id: str = Field(max_length=255)
    max_limit: Decimal
    reset_duration: str = Field(max_length=50)  # "monthly", "weekly", "daily"

class BudgetResponse(BudgetCreate):
    current_usage: Decimal
    last_reset: Optional[datetime]
    utilization_pct: float
    created_at: datetime
    updated_at: datetime

# --- Rate Limit Schemas ---
class RateLimitCreate(BaseModel):
    id: str = Field(max_length=255)
    token_max_limit: Optional[int] = None
    token_reset_duration: Optional[str] = None
    request_max_limit: Optional[int] = None
    request_reset_duration: Optional[str] = None

class RateLimitResponse(RateLimitCreate):
    token_current_usage: int = 0
    request_current_usage: int = 0
    token_last_reset: Optional[datetime]
    request_last_reset: Optional[datetime]
    created_at: datetime
    updated_at: datetime

# --- Cost Alert Schemas ---
class CostAlertCreate(BaseModel):
    scope: str  # 'platform', 'project', 'virtual_key'
    scope_id: Optional[str] = None
    threshold_amount: Decimal
    threshold_type: str  # 'absolute', 'percentage_of_budget'
    notification_channels: List[str] = ["in_app"]

class CostAlertResponse(CostAlertCreate):
    id: UUID
    is_active: bool
    last_triggered_at: Optional[datetime]
    created_at: datetime
```

### 3.4 New Service Layer

**File: `services/ai_admin_service.py`**

Core service methods needed:

```python
class AIAdminService:
    # Provider Management
    async def list_providers(db) -> List[AIProviderResponse]
    async def create_provider(db, data: AIProviderCreate) -> AIProviderResponse
    async def update_provider(db, provider_id, data) -> AIProviderResponse
    async def toggle_provider(db, provider_id) -> AIProviderResponse
    async def set_default_provider(db, provider_id) -> AIProviderResponse
    async def test_provider(db, provider_code, request) -> TestProviderResponse
    
    # Virtual Key Management
    async def list_virtual_keys(db) -> List[VirtualKeyResponse]
    async def create_virtual_key(db, data) -> VirtualKeyResponse
    async def update_virtual_key(db, key_id, data) -> VirtualKeyResponse
    async def revoke_virtual_key(db, key_id) -> dict
    async def get_virtual_key_usage(db, key_id) -> dict
    
    # Budget Management
    async def list_budgets(db) -> List[BudgetResponse]
    async def create_budget(db, data: BudgetCreate) -> BudgetResponse
    async def update_budget(db, budget_id, data) -> BudgetResponse
    async def delete_budget(db, budget_id) -> dict
    
    # Rate Limit Management
    async def list_rate_limits(db) -> List[RateLimitResponse]
    async def create_rate_limit(db, data: RateLimitCreate) -> RateLimitResponse
    async def update_rate_limit(db, rate_limit_id, data) -> RateLimitResponse
    async def delete_rate_limit(db, rate_limit_id) -> dict
    
    # Project AI Config
    async def get_project_ai_config(db, project_id) -> ProjectAIConfigResponse
    async def update_project_ai_config(db, project_id, data) -> ProjectAIConfigResponse
    async def get_project_ai_usage(db, project_id, period) -> UsageSummaryResponse
    
    # Usage Analytics
    async def get_usage_summary(db, period) -> UsageSummaryResponse
    async def get_usage_by_project(db, period) -> List[UsageByProjectResponse]
    async def get_usage_by_provider(db, period) -> List[dict]
    async def get_usage_by_use_case(db, period) -> List[dict]
    async def get_usage_by_model(db, period) -> List[dict]
    async def get_usage_timeline(db, period, granularity) -> List[UsageTimelinePoint]
    async def get_usage_logs(db, filters, page, size) -> PaginatedResponse
    async def get_cost_forecast(db, horizon_days) -> dict
    
    # Model Pricing
    async def list_model_pricing(db, filters) -> PaginatedResponse
    async def sync_model_pricing(db) -> dict
    
    # Bifrost Gateway
    async def check_bifrost_health() -> BifrostHealthResponse
    async def get_bifrost_metrics() -> dict
    async def reload_bifrost_config() -> dict
```

---

## 4. Frontend Architecture

### 4.1 Page Structure

The AI Gateway UI lives under a new top-level sidebar section **"AI Gateway"** (visible only to `SUPER_USER` role), with the following sub-pages:

```
📡 AI Gateway
├── 📊 Dashboard                    → AIGatewayDashboardPage
├── ⚙️ Providers                    → AIProvidersPage
├── 🔑 Virtual Keys                 → AIVirtualKeysPage
├── 📋 Use Cases                    → AIUseCasesPage
├── 💰 Budgets & Rate Limits        → AIBudgetsRateLimitsPage
├── 📈 Usage Analytics              → AIUsageAnalyticsPage
├── 📜 Request Logs                 → AIRequestLogsPage
├── 🏗️ Project Guardrails           → AIProjectGuardrailsPage
├── 💲 Model Pricing                → AIModelPricingPage
└── 🔧 Gateway Settings             → AIGatewaySettingsPage
```

### 4.2 File Structure

```
frontend/src/
├── pages/
│   └── ai-gateway/
│       ├── AIGatewayDashboardPage.tsx
│       ├── AIProvidersPage.tsx
│       ├── AIVirtualKeysPage.tsx
│       ├── AIUseCasesPage.tsx
│       ├── AIBudgetsRateLimitsPage.tsx
│       ├── AIUsageAnalyticsPage.tsx
│       ├── AIRequestLogsPage.tsx
│       ├── AIProjectGuardrailsPage.tsx
│       ├── AIModelPricingPage.tsx
│       └── AIGatewaySettingsPage.tsx
│
├── components/
│   └── ai-gateway/
│       ├── dashboard/
│       │   ├── GatewayHealthCard.tsx
│       │   ├── UsageSummaryCards.tsx
│       │   ├── CostTrendChart.tsx
│       │   ├── ProviderStatusGrid.tsx
│       │   ├── TopProjectsWidget.tsx
│       │   ├── RecentRequestsWidget.tsx
│       │   ├── BudgetGaugesPanel.tsx
│       │   └── AlertsBanner.tsx
│       │
│       ├── providers/
│       │   ├── ProviderCard.tsx
│       │   ├── ProviderCreateDialog.tsx
│       │   ├── ProviderEditDialog.tsx
│       │   ├── ProviderTestButton.tsx
│       │   └── ProviderStatusBadge.tsx
│       │
│       ├── virtual-keys/
│       │   ├── VirtualKeyTable.tsx
│       │   ├── VirtualKeyCreateDialog.tsx
│       │   ├── VirtualKeyEditDialog.tsx
│       │   ├── VirtualKeyUsageChart.tsx
│       │   └── KeyProviderRoutingConfig.tsx
│       │
│       ├── use-cases/
│       │   ├── UseCaseTable.tsx
│       │   ├── UseCaseCreateDialog.tsx
│       │   └── UseCaseProviderSelector.tsx
│       │
│       ├── budgets/
│       │   ├── BudgetTable.tsx
│       │   ├── BudgetCreateDialog.tsx
│       │   ├── BudgetGauge.tsx
│       │   ├── RateLimitTable.tsx
│       │   ├── RateLimitCreateDialog.tsx
│       │   └── CostAlertConfigPanel.tsx
│       │
│       ├── analytics/
│       │   ├── UsageOverTimeChart.tsx
│       │   ├── UsageByProviderChart.tsx
│       │   ├── UsageByProjectChart.tsx
│       │   ├── UsageByModelChart.tsx
│       │   ├── UsageByUseCaseChart.tsx
│       │   ├── CostBreakdownChart.tsx
│       │   ├── LatencyDistributionChart.tsx
│       │   ├── SuccessRateChart.tsx
│       │   ├── CostForecastChart.tsx
│       │   └── DateRangePicker.tsx
│       │
│       ├── logs/
│       │   ├── RequestLogTable.tsx
│       │   ├── RequestLogDetailDrawer.tsx
│       │   ├── LogFilterBar.tsx
│       │   └── RequestPayloadViewer.tsx
│       │
│       ├── project-guardrails/
│       │   ├── ProjectGuardrailsTable.tsx
│       │   ├── ProjectGuardrailEditDialog.tsx
│       │   ├── AllowedModelsSelector.tsx
│       │   ├── ProjectBudgetConfig.tsx
│       │   └── ProjectUsageSummaryCard.tsx
│       │
│       ├── pricing/
│       │   ├── ModelPricingTable.tsx
│       │   ├── PricingSyncButton.tsx
│       │   ├── PricingComparisonView.tsx
│       │   └── PricingFilterBar.tsx
│       │
│       └── settings/
│           ├── BifrostHealthPanel.tsx
│           ├── BifrostConfigReloader.tsx
│           ├── CacheSettingsPanel.tsx
│           └── FailoverSettingsPanel.tsx
│
├── hooks/
│   └── ai-gateway/
│       ├── useAIProviders.ts
│       ├── useVirtualKeys.ts
│       ├── useAIUseCases.ts
│       ├── useAIBudgets.ts
│       ├── useAIRateLimits.ts
│       ├── useAIUsage.ts
│       ├── useAIRequestLogs.ts
│       ├── useProjectAIConfig.ts
│       ├── useModelPricing.ts
│       ├── useBifrostHealth.ts
│       └── useCostAlerts.ts
│
├── services/
│   └── aiGatewayApi.ts
│
└── types/
    └── aiGateway.ts
```

### 4.3 TypeScript Types

**File: `frontend/src/types/aiGateway.ts`**

```typescript
// ===== Provider Types =====
export interface AIProvider {
  id: string;
  provider_code: string;
  provider_name: string;
  provider_type: 'llm' | 'embedding' | 'vision' | 'audio';
  description: string | null;
  api_endpoint: string;
  auth_type: string;
  default_model: string | null;
  supported_models: string[] | null;
  is_active: boolean;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface AIProviderCreateInput {
  provider_code: string;
  provider_name: string;
  provider_type: string;
  description?: string;
  api_endpoint: string;
  api_key?: string;
  api_key_env_var?: string;
  auth_type: string;
  default_model?: string;
  supported_models?: string[];
  is_active?: boolean;
}

export interface ProviderTestResult {
  provider_code: string;
  success: boolean;
  response_time_ms: number;
  response: string | null;
  error: string | null;
  model_used: string;
}

// ===== Virtual Key Types =====
export interface VirtualKey {
  id: string;
  name: string;
  value: string;
  status: string;
  rate_limit_id: string | null;
  budget_id: string | null;
  customer_id: string | null;
  team_id: string | null;
  provider_configs: VirtualKeyProviderConfig[];
  created_at: string;
  updated_at: string;
}

export interface VirtualKeyProviderConfig {
  id: string;
  virtual_key_id: string;
  provider_slug: string;
  api_key_value: string;
  budget_id: string | null;
  rate_limit_id: string | null;
}

// ===== Use Case Types =====
export interface AIUseCase {
  id: string;
  use_case_code: string;
  use_case_name: string;
  description: string | null;
  category: string;
  provider_id: string;
  default_model: string | null;
  system_prompt: string | null;
  max_tokens: number | null;
  temperature: number | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// ===== Budget & Rate Limit Types =====
export interface Budget {
  id: string;
  max_limit: number;
  reset_duration: string;
  current_usage: number;
  last_reset: string | null;
  utilization_pct: number;
  created_at: string;
  updated_at: string;
}

export interface RateLimit {
  id: string;
  token_max_limit: number | null;
  token_reset_duration: string | null;
  token_current_usage: number;
  token_last_reset: string | null;
  request_max_limit: number | null;
  request_reset_duration: string | null;
  request_current_usage: number;
  request_last_reset: string | null;
  created_at: string;
  updated_at: string;
}

// ===== Usage Analytics Types =====
export interface UsageSummary {
  total_requests: number;
  total_tokens: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_cost: number;
  avg_duration_ms: number;
  success_rate: number;
  period_start: string;
  period_end: string;
}

export interface UsageByProject {
  project_id: string;
  project_name: string;
  project_code: string;
  total_requests: number;
  total_tokens: number;
  total_cost: number;
  budget_limit: number | null;
  budget_utilization_pct: number | null;
}

export interface UsageTimelinePoint {
  timestamp: string;
  requests: number;
  tokens: number;
  cost: number;
  avg_latency_ms: number;
}

export interface RequestLog {
  id: string;
  provider_id: string;
  provider_name: string;
  use_case_id: string | null;
  use_case_code: string;
  project_id: string | null;
  project_name: string | null;
  model: string;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  estimated_cost: number;
  duration_ms: number;
  status: 'pending' | 'success' | 'error';
  error_message: string | null;
  error_code: string | null;
  request_timestamp: string;
  response_timestamp: string | null;
  user_id: string | null;
}

// ===== Project AI Config Types =====
export interface ProjectAIConfig {
  id: string;
  project_id: string;
  is_ai_enabled: boolean;
  virtual_key_id: string | null;
  budget_id: string | null;
  rate_limit_id: string | null;
  allowed_providers: string[];
  allowed_models: string[];
  blocked_use_cases: string[];
  max_tokens_per_request: number;
  max_requests_per_hour: number;
  require_approval_above_cost: number | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

// ===== Model Pricing Types =====
export interface ModelPricing {
  id: number;
  model: string;
  provider: string;
  mode: string;
  input_token_cost: number;
  output_token_cost: number;
  cache_read_input_token_cost: number | null;
  cache_read_input_image_token_cost: number | null;
}

// ===== Gateway Health Types =====
export interface BifrostHealth {
  status: string;
  version: string | null;
  uptime_seconds: number | null;
  providers_active: number;
  config_store_connected: boolean;
  logs_store_connected: boolean;
}

// ===== Cost Alert Types =====
export interface CostAlert {
  id: string;
  scope: 'platform' | 'project' | 'virtual_key';
  scope_id: string | null;
  threshold_amount: number;
  threshold_type: 'absolute' | 'percentage_of_budget';
  notification_channels: string[];
  is_active: boolean;
  last_triggered_at: string | null;
  created_at: string;
}

// ===== Filter/Query Types =====
export interface UsageFilterParams {
  period: 'today' | '7d' | '30d' | '90d' | 'custom';
  start_date?: string;
  end_date?: string;
  granularity?: 'hourly' | 'daily' | 'weekly' | 'monthly';
  provider_id?: string;
  project_id?: string;
  use_case_code?: string;
  model?: string;
}

export interface LogFilterParams {
  page: number;
  size: number;
  status?: string;
  provider_id?: string;
  project_id?: string;
  use_case_code?: string;
  model?: string;
  min_cost?: number;
  max_cost?: number;
  start_date?: string;
  end_date?: string;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}
```

### 4.4 API Client Service

**File: `frontend/src/services/aiGatewayApi.ts`**

```typescript
import api from './api'; // existing Axios instance
import {
  AIProvider, AIProviderCreateInput, ProviderTestResult,
  VirtualKey, AIUseCase, Budget, RateLimit,
  UsageSummary, UsageByProject, UsageTimelinePoint, RequestLog,
  ProjectAIConfig, ProjectAIConfigCreate,
  ModelPricing, BifrostHealth, CostAlert,
  UsageFilterParams, LogFilterParams
} from '../types/aiGateway';

const BASE = '/api/v1/ai-admin';

export const aiGatewayApi = {
  // === Gateway Health ===
  getHealth: () => api.get<BifrostHealth>(`${BASE}/health`),
  getMetrics: () => api.get(`${BASE}/bifrost/metrics`),
  reloadConfig: () => api.post(`${BASE}/bifrost/reload-config`),

  // === Providers ===
  listProviders: () => api.get<AIProvider[]>(`${BASE}/providers`),
  createProvider: (data: AIProviderCreateInput) => api.post<AIProvider>(`${BASE}/providers`, data),
  updateProvider: (id: string, data: Partial<AIProviderCreateInput>) =>
    api.put<AIProvider>(`${BASE}/providers/${id}`, data),
  deleteProvider: (id: string) => api.delete(`${BASE}/providers/${id}`),
  toggleProvider: (id: string) => api.post<AIProvider>(`${BASE}/providers/${id}/toggle`),
  setDefaultProvider: (id: string) => api.post<AIProvider>(`${BASE}/providers/${id}/set-default`),
  testProvider: (code: string, request?: any) =>
    api.post<ProviderTestResult>(`${BASE}/test-provider/${code}`, request),

  // === Virtual Keys ===
  listVirtualKeys: () => api.get<VirtualKey[]>(`${BASE}/virtual-keys`),
  createVirtualKey: (data: any) => api.post<VirtualKey>(`${BASE}/virtual-keys`, data),
  updateVirtualKey: (id: string, data: any) => api.put<VirtualKey>(`${BASE}/virtual-keys/${id}`, data),
  revokeVirtualKey: (id: string) => api.delete(`${BASE}/virtual-keys/${id}`),
  getVirtualKeyUsage: (id: string) => api.get(`${BASE}/virtual-keys/${id}/usage`),

  // === Use Cases ===
  listUseCases: () => api.get<AIUseCase[]>(`${BASE}/use-cases`),
  createUseCase: (data: any) => api.post<AIUseCase>(`${BASE}/use-cases`, data),
  updateUseCase: (id: string, data: any) => api.put<AIUseCase>(`${BASE}/use-cases/${id}`, data),
  toggleUseCase: (id: string) => api.post<AIUseCase>(`${BASE}/use-cases/${id}/toggle`),

  // === Budgets ===
  listBudgets: () => api.get<Budget[]>(`${BASE}/budgets`),
  createBudget: (data: any) => api.post<Budget>(`${BASE}/budgets`, data),
  updateBudget: (id: string, data: any) => api.put<Budget>(`${BASE}/budgets/${id}`, data),
  deleteBudget: (id: string) => api.delete(`${BASE}/budgets/${id}`),

  // === Rate Limits ===
  listRateLimits: () => api.get<RateLimit[]>(`${BASE}/rate-limits`),
  createRateLimit: (data: any) => api.post<RateLimit>(`${BASE}/rate-limits`, data),
  updateRateLimit: (id: string, data: any) => api.put<RateLimit>(`${BASE}/rate-limits/${id}`, data),
  deleteRateLimit: (id: string) => api.delete(`${BASE}/rate-limits/${id}`),

  // === Project AI Config ===
  getProjectAIConfig: (projectId: string) =>
    api.get<ProjectAIConfig>(`${BASE}/projects/${projectId}/ai-config`),
  updateProjectAIConfig: (projectId: string, data: ProjectAIConfigCreate) =>
    api.put<ProjectAIConfig>(`${BASE}/projects/${projectId}/ai-config`, data),
  getProjectAIUsage: (projectId: string, params?: UsageFilterParams) =>
    api.get(`${BASE}/projects/${projectId}/ai-usage`, { params }),
  getProjectAIBudget: (projectId: string) =>
    api.get(`${BASE}/projects/${projectId}/ai-budget`),

  // === Usage Analytics ===
  getUsageSummary: (params?: UsageFilterParams) =>
    api.get<UsageSummary>(`${BASE}/usage/summary`, { params }),
  getUsageByProject: (params?: UsageFilterParams) =>
    api.get<UsageByProject[]>(`${BASE}/usage/by-project`, { params }),
  getUsageByProvider: (params?: UsageFilterParams) =>
    api.get(`${BASE}/usage/by-provider`, { params }),
  getUsageByUseCase: (params?: UsageFilterParams) =>
    api.get(`${BASE}/usage/by-use-case`, { params }),
  getUsageByModel: (params?: UsageFilterParams) =>
    api.get(`${BASE}/usage/by-model`, { params }),
  getUsageTimeline: (params?: UsageFilterParams) =>
    api.get<UsageTimelinePoint[]>(`${BASE}/usage/timeline`, { params }),
  getCostForecast: (horizon_days?: number) =>
    api.get(`${BASE}/usage/cost-forecast`, { params: { horizon_days } }),

  // === Request Logs ===
  getRequestLogs: (params: LogFilterParams) =>
    api.get<{ items: RequestLog[]; total: number }>(`${BASE}/usage/logs`, { params }),
  getRequestLogDetail: (logId: string) =>
    api.get<RequestLog>(`${BASE}/usage/logs/${logId}`),

  // === Model Pricing ===
  listModelPricing: (params?: any) =>
    api.get<{ items: ModelPricing[]; total: number }>(`${BASE}/model-pricing`, { params }),
  syncModelPricing: () => api.post(`${BASE}/model-pricing/sync`),
  getDistinctProviders: () => api.get<string[]>(`${BASE}/model-pricing/providers`),
  getDistinctModels: () => api.get<string[]>(`${BASE}/model-pricing/models`),

  // === Cost Alerts ===
  listCostAlerts: () => api.get<CostAlert[]>(`${BASE}/cost-alerts`),
  createCostAlert: (data: any) => api.post<CostAlert>(`${BASE}/cost-alerts`, data),
  updateCostAlert: (id: string, data: any) => api.put<CostAlert>(`${BASE}/cost-alerts/${id}`, data),
  deleteCostAlert: (id: string) => api.delete(`${BASE}/cost-alerts/${id}`),
};
```

---

## 5. Page-by-Page Design Specifications

### 5.1 AI Gateway Dashboard (`AIGatewayDashboardPage.tsx`)

The command center. Super Users land here for a real-time overview of the entire AI infrastructure.

**Layout (4-column grid):**

```
┌─────────────────────────────────────────────────────────────────┐
│  AI Gateway Dashboard                          [Period: 30d ▼]  │
├──────────────┬──────────────┬──────────────┬────────────────────┤
│ ⚡ Gateway   │ 📊 Total     │ 💰 Total     │ ✅ Success        │
│ Status: UP   │ Requests:    │ Cost: $X.XX  │ Rate: 99.2%       │
│ Uptime: 48h  │ 12,450       │ ↑12% vs prev │ Avg: 1.2s         │
├──────────────┴──────────────┴──────────────┴────────────────────┤
│                                                                  │
│  Cost & Token Usage Trend (Line Chart - 30 days)                │
│  ────────────────────────────────────────────────                │
│  [Cost ━━━] [Input Tokens ━━━] [Output Tokens ━━━]             │
│                                                                  │
├─────────────────────────────┬────────────────────────────────────┤
│ Provider Status Grid        │ Budget Utilization Gauges          │
│                              │                                   │
│ ┌──────────┐ ┌──────────┐  │  Platform: ████████░░ 78%         │
│ │ Anthropic │ │ OpenAI   │  │  Project A: ███████░░░ 65%        │
│ │ ● Active  │ │ ● Active │  │  Project B: ██████████ 95% ⚠️    │
│ │ 3 models  │ │ 5 models │  │  Project C: ████░░░░░░ 35%       │
│ │ 450ms avg │ │ 320ms avg│  │                                   │
│ └──────────┘ └──────────┘  │                                   │
│                              │                                   │
│ ┌──────────┐ ┌──────────┐  │                                   │
│ │ Bedrock  │ │ Vertex   │  │                                   │
│ │ ○ Standby│ │ ● Active │  │                                   │
│ │ fallback │ │ 2 models │  │                                   │
│ └──────────┘ └──────────┘  │                                   │
├─────────────────────────────┴────────────────────────────────────┤
│ Top Projects by AI Consumption     │ Recent Requests (live feed) │
│                                     │                             │
│ 1. Alpha Migration  $42.50  ████   │ 12:05 ✅ claude-3.5 1.2s  │
│ 2. Beta Conversion  $28.30  ███    │ 12:04 ✅ gpt-4o     0.8s  │
│ 3. Gamma Rollout    $15.20  ██     │ 12:03 ❌ claude-3.5 err   │
│ 4. Delta Migration  $8.75   █      │ 12:02 ✅ gpt-4o-m   0.3s  │
│ 5. Epsilon Test     $2.10   ▎      │ 12:01 ✅ claude-3.5 1.5s  │
└─────────────────────────────┴───────────────────────────────────┘
```

**Components:**

| Component | Data Source | Refresh |
|-----------|-----------|---------|
| `GatewayHealthCard` | `GET /ai-admin/health` | 30s polling |
| `UsageSummaryCards` | `GET /ai-admin/usage/summary` | 60s polling |
| `CostTrendChart` | `GET /ai-admin/usage/timeline` | 5min |
| `ProviderStatusGrid` | `GET /ai-admin/providers` + `GET /ai-admin/health` | 30s |
| `BudgetGaugesPanel` | `GET /ai-admin/budgets` | 60s |
| `TopProjectsWidget` | `GET /ai-admin/usage/by-project` | 5min |
| `RecentRequestsWidget` | `GET /ai-admin/usage/logs?size=10` | 15s polling |
| `AlertsBanner` | `GET /ai-admin/cost-alerts` (active triggered) | 60s |

**TanStack Query Hook: `useBifrostHealth.ts`**

```typescript
import { useQuery } from '@tanstack/react-query';
import { aiGatewayApi } from '../services/aiGatewayApi';

export function useBifrostHealth() {
  return useQuery({
    queryKey: ['bifrost-health'],
    queryFn: () => aiGatewayApi.getHealth().then(r => r.data),
    refetchInterval: 30_000,
    staleTime: 15_000,
  });
}

export function useUsageSummary(params?: UsageFilterParams) {
  return useQuery({
    queryKey: ['ai-usage-summary', params],
    queryFn: () => aiGatewayApi.getUsageSummary(params).then(r => r.data),
    refetchInterval: 60_000,
  });
}

export function useUsageTimeline(params?: UsageFilterParams) {
  return useQuery({
    queryKey: ['ai-usage-timeline', params],
    queryFn: () => aiGatewayApi.getUsageTimeline(params).then(r => r.data),
    refetchInterval: 300_000,
  });
}
```

---

### 5.2 AI Providers Page (`AIProvidersPage.tsx`)

Manage all AI provider configurations. Card-based layout showing each provider's status, models, and connectivity.

**Features:**

- Provider cards with status indicator (active/inactive/error), model count, avg latency
- Create provider dialog with fields: code, name, type, endpoint, auth type, API key (masked), default model
- Edit inline or via dialog
- "Test Connectivity" button per provider (calls `POST /test-provider/{code}`)
- Set as default provider toggle
- Enable/disable toggle
- Supported models list (expandable)

**Key interactions:**

1. Click "Add Provider" → `ProviderCreateDialog` opens
2. Fill fields → Submit → `POST /ai-admin/providers`
3. Click "Test" on any provider → Shows spinner → Shows result toast (success/fail with latency)
4. Toggle switch → `POST /ai-admin/providers/{id}/toggle`
5. Star icon → `POST /ai-admin/providers/{id}/set-default`

---

### 5.3 Virtual Keys Page (`AIVirtualKeysPage.tsx`)

Manage Bifrost virtual keys with their associated provider configs, budgets, and rate limits.

**Table columns:** Name, Key (masked), Status, Budget (linked), Rate Limit (linked), Providers, Created, Actions

**Features:**

- Create virtual key with name, provider routing config, budget assignment, rate limit assignment
- Edit key configuration
- Revoke key (with confirmation dialog + 24h cooling-off governance pattern)
- View usage per key (mini chart in expandable row)
- Provider routing config: which providers/API keys are accessible through this virtual key

---

### 5.4 Use Cases Page (`AIUseCasesPage.tsx`)

Manage AI use case configurations (data_cleansing, data_mapping, deduplication, ai_chat, data_profiling).

**Table columns:** Use Case Code, Name, Category, Provider, Default Model, Temperature, Max Tokens, Status, Actions

**Features:**

- Edit use case → change provider, model, system prompt, temperature, max_tokens
- Toggle active/inactive
- View usage statistics per use case
- System prompt editor (code editor with syntax highlighting)

---

### 5.5 Budgets & Rate Limits Page (`AIBudgetsRateLimitsPage.tsx`)

Two-tab layout: **Budgets** | **Rate Limits**

#### Budgets Tab

**Table columns:** ID/Name, Max Limit ($), Reset Duration, Current Usage, Utilization %, Last Reset, Actions

**Features:**

- Create budget with name, max limit, reset duration (daily/weekly/monthly)
- Visual gauge showing current utilization
- Edit budget limits
- Delete budget (blocked if assigned to active keys)
- Cost alert configuration: set threshold notifications

#### Rate Limits Tab

**Table columns:** ID/Name, Token Limit, Token Reset, Token Usage, Request Limit, Request Reset, Request Usage, Actions

**Features:**

- Create rate limit with token and/or request limits
- Visual progress bars for current utilization
- Edit and delete
- Reset usage counter (admin action with audit log)

---

### 5.6 Usage Analytics Page (`AIUsageAnalyticsPage.tsx`)

Deep-dive analytics with multiple chart types and drill-down capabilities.

**Layout:**

```
┌────────────────────────────────────────────────────────────────────┐
│ Usage Analytics         [Period: ▼] [From: ___] [To: ___] [Apply] │
├────────────────────────────────────────────────────────────────────┤
│ Summary Cards: Requests | Tokens | Cost | Avg Latency | Success%  │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  Usage Over Time (Area/Line Chart)                                 │
│  Toggle: [Requests] [Tokens] [Cost] [Latency]                    │
│  Granularity: [Hourly] [Daily] [Weekly] [Monthly]                 │
│                                                                    │
├───────────────────────────┬────────────────────────────────────────┤
│ By Provider (Donut Chart) │ By Model (Horizontal Bar Chart)       │
│                            │                                       │
│  Anthropic 45% ████       │ claude-sonnet-4-5  ████████  2,340    │
│  OpenAI    35% ███        │ gpt-4o            ██████    1,820     │
│  Bedrock   20% ██         │ claude-haiku-3.5  ████      1,100     │
│                            │ gpt-4o-mini       ███       890       │
├───────────────────────────┼────────────────────────────────────────┤
│ By Use Case (Bar Chart)   │ By Project (Stacked Bar Chart)        │
│                            │                                       │
│ data_mapping  ████████    │ See cost/tokens split per project     │
│ data_cleansing ██████     │                                       │
│ deduplication  ████       │                                       │
│ ai_chat        ██         │                                       │
├───────────────────────────┴────────────────────────────────────────┤
│ Cost Breakdown & Forecast                                          │
│                                                                    │
│ Input tokens: $XX.XX (60%)  Output tokens: $XX.XX (40%)           │
│ Forecast (next 30 days): $XX.XX based on current trend            │
│ [Line chart with forecast dashed extension]                        │
├────────────────────────────────────────────────────────────────────┤
│ Latency Distribution (Histogram)                                   │
│ P50: 450ms | P90: 1.2s | P99: 3.5s                               │
└────────────────────────────────────────────────────────────────────┘
```

**Charts library:** Recharts (already available in frontend dependencies)

**TanStack Query Hook: `useAIUsage.ts`**

```typescript
import { useQuery } from '@tanstack/react-query';
import { aiGatewayApi } from '../services/aiGatewayApi';
import { UsageFilterParams } from '../types/aiGateway';

export function useUsageByProvider(params?: UsageFilterParams) {
  return useQuery({
    queryKey: ['ai-usage-by-provider', params],
    queryFn: () => aiGatewayApi.getUsageByProvider(params).then(r => r.data),
  });
}

export function useUsageByProject(params?: UsageFilterParams) {
  return useQuery({
    queryKey: ['ai-usage-by-project', params],
    queryFn: () => aiGatewayApi.getUsageByProject(params).then(r => r.data),
  });
}

export function useUsageByModel(params?: UsageFilterParams) {
  return useQuery({
    queryKey: ['ai-usage-by-model', params],
    queryFn: () => aiGatewayApi.getUsageByModel(params).then(r => r.data),
  });
}

export function useUsageByUseCase(params?: UsageFilterParams) {
  return useQuery({
    queryKey: ['ai-usage-by-use-case', params],
    queryFn: () => aiGatewayApi.getUsageByUseCase(params).then(r => r.data),
  });
}

export function useCostForecast(horizonDays: number = 30) {
  return useQuery({
    queryKey: ['ai-cost-forecast', horizonDays],
    queryFn: () => aiGatewayApi.getCostForecast(horizonDays).then(r => r.data),
  });
}
```

---

### 5.7 Request Logs Page (`AIRequestLogsPage.tsx`)

Searchable, filterable, paginated log of every AI request made through the platform.

**Filter Bar:** Status (all/success/error) | Provider | Project | Use Case | Model | Cost Range | Date Range | Sort

**Table columns:** Timestamp, Status (✅/❌), Provider, Model, Use Case, Project, Input Tokens, Output Tokens, Cost, Latency, Actions (→ detail)

**Detail Drawer** (click any row):

- Full request metadata
- Request/response hashes
- Token breakdown visualization
- Cost calculation explanation
- Error details (if failed)
- Link to project context

**TanStack Query Hook: `useAIRequestLogs.ts`**

```typescript
import { useQuery } from '@tanstack/react-query';
import { aiGatewayApi } from '../services/aiGatewayApi';
import { LogFilterParams } from '../types/aiGateway';

export function useRequestLogs(params: LogFilterParams) {
  return useQuery({
    queryKey: ['ai-request-logs', params],
    queryFn: () => aiGatewayApi.getRequestLogs(params).then(r => r.data),
    keepPreviousData: true,
  });
}

export function useRequestLogDetail(logId: string | null) {
  return useQuery({
    queryKey: ['ai-request-log-detail', logId],
    queryFn: () => aiGatewayApi.getRequestLogDetail(logId!).then(r => r.data),
    enabled: !!logId,
  });
}
```

---

### 5.8 Project Guardrails Page (`AIProjectGuardrailsPage.tsx`)

Configure per-project AI access controls, budgets, allowed models, and consumption limits.

**Layout:**

```
┌─────────────────────────────────────────────────────────────────────┐
│ Project AI Guardrails                              [+ Add Project]  │
├──────────┬──────────┬────────────┬─────────┬──────────┬────────────┤
│ Project  │ AI       │ Budget     │ Rate    │ Allowed  │ Usage      │
│          │ Enabled  │ ($100/mo)  │ Limit   │ Models   │ This Month │
├──────────┼──────────┼────────────┼─────────┼──────────┼────────────┤
│ Alpha    │ ✅ Yes   │ $78/$100   │ 500/hr  │ 3 models │ $78.40     │
│ Beta     │ ✅ Yes   │ $45/$200   │ 1000/hr │ 5 models │ $45.20     │
│ Gamma    │ ❌ No    │ —          │ —       │ —        │ $0.00      │
│ Delta    │ ✅ Yes   │ No limit   │ 200/hr  │ All      │ $12.85     │
└──────────┴──────────┴────────────┴─────────┴──────────┴────────────┘
```

**Edit Dialog for a project:**

```
┌───────────────────────────────────────────────────────────┐
│ Configure AI for: Alpha Migration                         │
├───────────────────────────────────────────────────────────┤
│                                                           │
│ Enable AI Features:  [● On / ○ Off]                      │
│                                                           │
│ ── Budget ──                                              │
│ Assign Budget:       [budget-alpha-monthly ▼]            │
│ Monthly Limit:       $100.00                              │
│                                                           │
│ ── Rate Limits ──                                         │
│ Assign Rate Limit:   [rate-limit-standard ▼]             │
│ Max Tokens/Request:  [4096]                               │
│ Max Requests/Hour:   [100]                                │
│                                                           │
│ ── Allowed Providers ──                                   │
│ ☑ Anthropic   ☑ OpenAI   ☐ Bedrock   ☐ Vertex           │
│                                                           │
│ ── Allowed Models ──                                      │
│ ☑ claude-sonnet-4-5  ☑ gpt-4o  ☐ claude-opus-4-5        │
│ ☐ gpt-4o-mini        ☑ claude-haiku-3.5                  │
│                                                           │
│ ── Blocked Use Cases ──                                   │
│ ☐ data_cleansing  ☐ data_mapping  ☐ deduplication        │
│ ☑ ai_chat (blocked for this project)                     │
│                                                           │
│ ── Governance ──                                          │
│ Require approval for requests > $[0.50]                   │
│                                                           │
│ Notes: [_________________________________]                │
│                                                           │
│                          [Cancel]  [Save Configuration]   │
└───────────────────────────────────────────────────────────┘
```

**TanStack Query Hook: `useProjectAIConfig.ts`**

```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { aiGatewayApi } from '../services/aiGatewayApi';

export function useProjectAIConfig(projectId: string) {
  return useQuery({
    queryKey: ['project-ai-config', projectId],
    queryFn: () => aiGatewayApi.getProjectAIConfig(projectId).then(r => r.data),
    enabled: !!projectId,
  });
}

export function useUpdateProjectAIConfig(projectId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: any) => aiGatewayApi.updateProjectAIConfig(projectId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['project-ai-config', projectId] });
    },
  });
}

export function useProjectAIUsage(projectId: string, params?: any) {
  return useQuery({
    queryKey: ['project-ai-usage', projectId, params],
    queryFn: () => aiGatewayApi.getProjectAIUsage(projectId, params).then(r => r.data),
    enabled: !!projectId,
  });
}
```

---

### 5.9 Model Pricing Page (`AIModelPricingPage.tsx`)

Browse and search the complete model pricing database (2,438 models across all providers).

**Features:**

- Searchable/filterable table with 2,438+ rows
- Filter by provider, model name, mode
- Compare models side-by-side (select up to 4)
- Sync pricing from external source (button triggers `POST /model-pricing/sync`)
- Cost calculator: input token count → show estimated cost per model
- Sort by input/output token cost

**Table columns:** Model, Provider, Mode, Input Token Cost, Output Token Cost, Cache Read Cost, Actions

---

### 5.10 Gateway Settings Page (`AIGatewaySettingsPage.tsx`)

System-level Bifrost configuration and health monitoring.

**Sections:**

1. **Bifrost Health Panel**: Real-time health status, version, uptime, store connectivity
2. **Configuration Reload**: Button to signal Bifrost to reload config (with confirmation)
3. **Prometheus Metrics**: Raw metrics display or link to Grafana dashboard
4. **Semantic Cache Settings**: Enable/disable, cache TTL, vector store config
5. **Failover Configuration**: Provider fallback chain ordering
6. **Framework Config**: Pricing sync URL, sync interval

---

## 6. Navigation Integration

### 6.1 Sidebar Configuration

Add to the existing sidebar navigation (only visible to SUPER_USER):

```typescript
// In sidebar navigation config
{
  section: 'AI Gateway',
  icon: 'Cpu',  // from lucide-react
  requiredRole: 'SUPER_USER',
  items: [
    { label: 'Dashboard',           path: '/ai-gateway',                icon: 'LayoutDashboard' },
    { label: 'Providers',           path: '/ai-gateway/providers',      icon: 'Server' },
    { label: 'Virtual Keys',        path: '/ai-gateway/virtual-keys',   icon: 'Key' },
    { label: 'Use Cases',           path: '/ai-gateway/use-cases',      icon: 'Puzzle' },
    { label: 'Budgets & Limits',    path: '/ai-gateway/budgets',        icon: 'Wallet' },
    { label: 'Usage Analytics',     path: '/ai-gateway/analytics',      icon: 'BarChart3' },
    { label: 'Request Logs',        path: '/ai-gateway/logs',           icon: 'ScrollText' },
    { label: 'Project Guardrails',  path: '/ai-gateway/guardrails',     icon: 'Shield' },
    { label: 'Model Pricing',       path: '/ai-gateway/pricing',        icon: 'DollarSign' },
    { label: 'Settings',            path: '/ai-gateway/settings',       icon: 'Settings' },
  ]
}
```

### 6.2 Route Configuration

```typescript
// In App.tsx or router config
<Route path="/ai-gateway" element={<RequireRole role="SUPER_USER"><AIGatewayLayout /></RequireRole>}>
  <Route index element={<AIGatewayDashboardPage />} />
  <Route path="providers" element={<AIProvidersPage />} />
  <Route path="virtual-keys" element={<AIVirtualKeysPage />} />
  <Route path="use-cases" element={<AIUseCasesPage />} />
  <Route path="budgets" element={<AIBudgetsRateLimitsPage />} />
  <Route path="analytics" element={<AIUsageAnalyticsPage />} />
  <Route path="logs" element={<AIRequestLogsPage />} />
  <Route path="guardrails" element={<AIProjectGuardrailsPage />} />
  <Route path="pricing" element={<AIModelPricingPage />} />
  <Route path="settings" element={<AIGatewaySettingsPage />} />
</Route>
```

---

## 7. Implementation Playbook (Claude Code Ready)

### Phase 1: Backend API Enhancements (Days 1–3)

#### Day 1: Database & Models

```bash
# Step 1: Create Alembic migration for project_ai_configs and ai_cost_alerts
cd C:\MyWorkspace\DataForgeAI\dataforgeAI-repos\df-DASM
# Create migration file in migrations/versions/

# Step 2: Create SQLAlchemy models
# File: src/models/ai_gateway_models.py
# Models: ProjectAIConfig, AICostAlert

# Step 3: Create/extend Pydantic schemas
# File: schemas/ai_admin_schemas.py
# Add all schemas from Section 3.3

# Step 4: Run migration
alembic upgrade head

# Step 5: Verify tables created
# SELECT * FROM information_schema.tables WHERE table_name LIKE 'project_ai_%' OR table_name LIKE 'ai_cost_%';
```

#### Day 2: Service Layer

```bash
# Step 6: Extend services/ai_admin_service.py (or create new)
# Implement all methods from Section 3.4
# Focus on: provider CRUD, virtual key CRUD, budget CRUD, rate limit CRUD

# Step 7: Implement usage analytics queries
# Aggregate queries against ai_usage_logs table
# GROUP BY provider, project, use_case, model
# Timeline queries with date_trunc for granularity

# Step 8: Implement project AI config service
# CRUD for project_ai_configs table
# Validation: ensure referenced budgets/rate-limits/virtual-keys exist

# Step 9: Implement cost forecast service
# Linear regression on recent usage data
# Return projected cost for next N days
```

#### Day 3: API Endpoints

```bash
# Step 10: Create/extend api/v1/endpoints/ai_admin.py
# Add all ~42 new endpoints from Section 3.1
# Group by: providers, virtual-keys, use-cases, budgets, rate-limits, 
#           project-config, usage-analytics, model-pricing, cost-alerts

# Step 11: Register new routes in api/v1/router.py
# All routes under prefix /ai-admin with tag "AI Administration"
# Require SUPER_USER role via dependency injection

# Step 12: Write unit tests
# File: tests/unit/test_ai_admin_service.py
# Test: provider CRUD, budget calculations, usage aggregation, 
#       project config validation, cost forecast

# Step 13: Write integration tests
# File: tests/integration/test_ai_admin_endpoints.py
# Test: all 42 endpoints with auth, validation, error cases
```

### Phase 2: Frontend Foundation (Days 4–5)

#### Day 4: Types, API Client, Hooks

```bash
# Step 14: Create TypeScript types
# File: frontend/src/types/aiGateway.ts
# All interfaces from Section 4.3

# Step 15: Create API client service
# File: frontend/src/services/aiGatewayApi.ts
# All API methods from Section 4.4

# Step 16: Create TanStack Query hooks
# Files: frontend/src/hooks/ai-gateway/
# useAIProviders.ts, useVirtualKeys.ts, useAIUseCases.ts,
# useAIBudgets.ts, useAIRateLimits.ts, useAIUsage.ts,
# useAIRequestLogs.ts, useProjectAIConfig.ts, useModelPricing.ts,
# useBifrostHealth.ts, useCostAlerts.ts

# Step 17: Create route configuration
# Add AI Gateway routes to App.tsx with RequireRole wrapper
# Create AIGatewayLayout.tsx with sub-navigation
```

#### Day 5: Navigation & Layout

```bash
# Step 18: Add sidebar navigation section
# Update sidebar config with AI Gateway section (Section 6.1)
# Icon: Cpu from lucide-react
# Role restriction: SUPER_USER only

# Step 19: Create AIGatewayLayout.tsx
# Sub-navigation tabs across top of AI Gateway section
# Breadcrumb: Home > AI Gateway > [Page Name]
# Consistent with existing layout patterns

# Step 20: Create placeholder pages
# All 10 pages from Section 4.1 with basic structure
# Each page: title, breadcrumb, empty content area
# Verify routing works end-to-end
```

### Phase 3: Dashboard & Providers (Days 6–8)

#### Day 6: Dashboard Components

```bash
# Step 21: Build GatewayHealthCard component
# Shows: status badge, version, uptime, store connectivity
# Auto-refreshes every 30s via useBifrostHealth hook
# Visual: green/yellow/red indicator

# Step 22: Build UsageSummaryCards component
# 4 metric cards: Total Requests, Total Tokens, Total Cost, Success Rate
# Each with trend indicator (↑/↓ vs previous period)
# Period selector: Today, 7d, 30d, 90d, Custom

# Step 23: Build CostTrendChart component
# Recharts AreaChart with multiple series
# Series: Cost, Input Tokens, Output Tokens
# Toggleable series via legend clicks
# Granularity: hourly/daily/weekly/monthly

# Step 24: Build ProviderStatusGrid component
# Card grid showing each provider
# Each card: name, status badge, model count, avg latency
# Click → navigates to Providers page

# Step 25: Build BudgetGaugesPanel component
# Circular/linear gauges for each active budget
# Color coding: green (<70%), yellow (70-90%), red (>90%)
# Click → navigates to Budgets page
```

#### Day 7: Dashboard Assembly + Provider Cards

```bash
# Step 26: Build TopProjectsWidget component
# Horizontal bar chart of top 5/10 projects by cost
# Each bar shows project name, cost, % of total

# Step 27: Build RecentRequestsWidget component
# Live feed of recent requests (polling every 15s)
# Each row: timestamp, status icon, model, latency
# Click → opens log detail

# Step 28: Build AlertsBanner component
# Shows active cost alerts that have been triggered
# Dismissible, with link to alert configuration

# Step 29: Assemble AIGatewayDashboardPage
# Grid layout composing all dashboard components
# Responsive: 4-col → 2-col → 1-col
# Period filter at page level, propagated to all components

# Step 30: Build ProviderCard component
# Card with provider logo, name, type, status toggle
# Test connectivity button with inline result
# Model list (expandable)
# Default provider star indicator
```

#### Day 8: Provider Management

```bash
# Step 31: Build ProviderCreateDialog component
# Form: provider_code, provider_name, type (dropdown), endpoint URL,
#        auth type, API key (password field), default model, supported models (tag input)
# Validation: required fields, valid URL, unique code

# Step 32: Build ProviderEditDialog component
# Pre-filled form, same fields as create
# API key field shows "••••••••" (leave blank to keep existing)

# Step 33: Build ProviderTestButton component
# Click → shows spinner → POST /test-provider/{code}
# Result: success toast with latency, or error toast with message
# Inline result display on provider card

# Step 34: Assemble AIProvidersPage
# Header: "AI Providers" + "Add Provider" button
# Provider cards in responsive grid
# Filter/search by name, type, status
# Sort by name, latency, status
```

### Phase 4: Keys, Use Cases, Budgets (Days 9–11)

#### Day 9: Virtual Keys

```bash
# Step 35: Build VirtualKeyTable component
# Columns: Name, Key (masked with copy), Status, Budget, Rate Limit, Providers, Actions
# Expandable rows with usage mini-chart

# Step 36: Build VirtualKeyCreateDialog component
# Form: name, budget selector (dropdown), rate limit selector (dropdown)
# Provider routing section: add provider-specific API key configs
# KeyProviderRoutingConfig sub-component for provider assignments

# Step 37: Build VirtualKeyEditDialog + revoke confirmation
# Edit: all create fields
# Revoke: confirmation dialog with 24h cooling-off warning

# Step 38: Assemble AIVirtualKeysPage
# Header + create button, filterable table, detail drawer
```

#### Day 10: Use Cases + Budgets

```bash
# Step 39: Build UseCaseTable component
# Columns: Code, Name, Category, Provider, Model, Temp, Max Tokens, Status, Actions
# Inline toggle for active/inactive

# Step 40: Build UseCaseCreateDialog + UseCaseProviderSelector
# Form with provider/model dropdown that populates from provider configs
# System prompt editor (textarea with monospace font)

# Step 41: Assemble AIUseCasesPage
# Standard table page with create/edit/toggle

# Step 42: Build BudgetTable + BudgetCreateDialog
# Table with utilization gauge column
# Create: name, max limit (currency input), reset duration dropdown
# Visual gauge component (BudgetGauge)

# Step 43: Build RateLimitTable + RateLimitCreateDialog
# Table with dual progress bars (tokens + requests)
# Create: token limits + request limits with reset durations
```

#### Day 11: Budgets Page + Cost Alerts

```bash
# Step 44: Assemble AIBudgetsRateLimitsPage
# Two-tab layout: Budgets | Rate Limits
# Each tab: table + create button + edit/delete actions

# Step 45: Build CostAlertConfigPanel
# Alert creation: scope (platform/project/key), threshold, type, channels
# Alert list with enable/disable toggles
# Last triggered timestamp display
```

### Phase 5: Analytics & Logs (Days 12–14)

#### Day 12: Analytics Charts

```bash
# Step 46: Build UsageOverTimeChart component
# Recharts AreaChart, multi-series, toggleable
# Granularity selector: hourly/daily/weekly/monthly
# Responsive tooltips with formatted values

# Step 47: Build UsageByProviderChart (Donut/Pie)
# Recharts PieChart with label percentages
# Color-coded by provider

# Step 48: Build UsageByProjectChart (Stacked Bar)
# Horizontal bars, one per project
# Stacked: input tokens vs output tokens

# Step 49: Build UsageByModelChart (Horizontal Bar)
# Top 10 models by usage
# Bar length = token count, label = model name

# Step 50: Build UsageByUseCaseChart (Bar)
# Vertical bars, one per use case
# Color-coded by category
```

#### Day 13: More Analytics + Forecast

```bash
# Step 51: Build CostBreakdownChart
# Pie chart: input vs output token costs
# Summary text below chart

# Step 52: Build LatencyDistributionChart (Histogram)
# Recharts BarChart with latency buckets
# P50, P90, P99 markers

# Step 53: Build CostForecastChart
# Line chart with actual data + dashed forecast line
# Confidence interval shading

# Step 54: Build DateRangePicker component
# Preset buttons: Today, 7d, 30d, 90d
# Custom date range inputs
# Apply button that triggers refetch

# Step 55: Assemble AIUsageAnalyticsPage
# Full layout from Section 5.6
# DateRangePicker at top, propagates to all charts
# Summary cards row, then chart grid
```

#### Day 14: Request Logs

```bash
# Step 56: Build LogFilterBar component
# Multi-filter: status, provider, project, use case, model, cost range, date range
# Reset filters button
# Active filter badges

# Step 57: Build RequestLogTable component
# Paginated table (server-side pagination)
# Sortable columns
# Status icon (✅/❌/⏳)
# Cost formatted as currency
# Latency formatted with color coding

# Step 58: Build RequestLogDetailDrawer component
# Slide-out drawer with full request details
# Token breakdown visualization
# Cost calculation display
# Error details section
# Request/response hash display

# Step 59: Assemble AIRequestLogsPage
# LogFilterBar + RequestLogTable + pagination
# Click row → opens RequestLogDetailDrawer
```

### Phase 6: Project Guardrails & Pricing (Days 15–17)

#### Day 15: Project Guardrails

```bash
# Step 60: Build ProjectGuardrailsTable component
# Table listing all projects with AI config summary
# Columns: Project, AI Enabled, Budget, Rate Limit, Models, Usage
# Filter: by project name, AI enabled status

# Step 61: Build ProjectGuardrailEditDialog component
# Full form from Section 5.8 wireframe
# Sections: Enable/Disable, Budget, Rate Limits, Allowed Providers,
#           Allowed Models, Blocked Use Cases, Governance threshold
# Dropdowns populated from existing budgets/rate-limits/providers

# Step 62: Build AllowedModelsSelector component
# Checkbox grid of available models grouped by provider
# "Select All" / "Deselect All" per provider
# Shows model pricing next to each model name

# Step 63: Build ProjectUsageSummaryCard component
# Mini usage summary for a specific project
# Shows: requests, tokens, cost, budget utilization
# Inline mini chart (sparkline)

# Step 64: Assemble AIProjectGuardrailsPage
# ProjectGuardrailsTable + edit dialog
# Project usage summary expandable per row
```

#### Day 16: Model Pricing

```bash
# Step 65: Build PricingFilterBar component
# Filters: provider (multi-select), model search, mode
# 2,438 models → needs efficient filtering

# Step 66: Build ModelPricingTable component
# Virtualized table for 2,438+ rows (react-window or similar)
# Columns: Model, Provider, Mode, Input Cost, Output Cost, Cache Cost
# Sort by any cost column
# Select up to 4 models for comparison

# Step 67: Build PricingComparisonView component
# Side-by-side comparison of selected models
# Visual bar chart comparing costs
# Cost calculator: input token count → estimated cost per model

# Step 68: Build PricingSyncButton component
# Button to trigger pricing sync
# Shows last sync timestamp
# Progress indicator during sync

# Step 69: Assemble AIModelPricingPage
# PricingFilterBar + ModelPricingTable
# Comparison panel (collapsible)
# Sync button in header
```

#### Day 17: Gateway Settings + Polish

```bash
# Step 70: Build BifrostHealthPanel component
# Real-time health display
# Status: connected/disconnected
# Version, uptime, store connectivity indicators

# Step 71: Build BifrostConfigReloader component
# "Reload Configuration" button with confirmation dialog
# Shows result toast (success/failure)

# Step 72: Assemble AIGatewaySettingsPage
# Sections: Health, Config Reload, Cache Settings, Failover Config
# Framework config: pricing sync URL, interval

# Step 73: Polish all pages
# Loading states (skeletons) for all data-dependent components
# Error states with retry buttons
# Empty states with helpful messages
# Responsive layout testing (desktop, tablet)
# Toast notifications for all mutations
```

### Phase 7: Testing & Integration (Days 18–20)

```bash
# Step 74: Write component unit tests
# Test all dialog forms: validation, submission, error handling
# Test chart components with mock data
# Test filter/search interactions

# Step 75: Write integration tests
# Test full flows: create provider → test → enable
# Test budget workflow: create → assign to project → monitor
# Test guardrails: configure → verify enforcement

# Step 76: Write E2E tests
# Playwright/Cypress tests:
# - Login as SUPER_USER → navigate to AI Gateway → verify dashboard
# - Create provider → test connectivity → verify on dashboard
# - Create budget → assign to project → verify guardrails
# - View analytics → change date range → verify charts update
# - Search logs → click detail → verify drawer content

# Step 77: Accessibility audit
# Keyboard navigation for all interactive elements
# Screen reader labels on charts and gauges
# Color contrast compliance
# Focus management in dialogs

# Step 78: Performance optimization
# Lazy load AI Gateway routes (code splitting)
# Memoize expensive chart renders
# Virtual scrolling for model pricing table (2,438 rows)
# Debounce search/filter inputs
```

---

## 8. Role-Based Access Control

| Feature | SUPER_USER | PROJECT_ADMIN | DATA_ENGINEER | VIEWER |
|---------|------------|---------------|---------------|--------|
| AI Gateway Dashboard | ✅ Full | ❌ | ❌ | ❌ |
| Provider Management | ✅ CRUD | ❌ | ❌ | ❌ |
| Virtual Key Management | ✅ CRUD | ❌ | ❌ | ❌ |
| Use Case Configuration | ✅ CRUD | ❌ | ❌ | ❌ |
| Budget/Rate Limit Mgmt | ✅ CRUD | ❌ | ❌ | ❌ |
| Usage Analytics | ✅ All | ✅ Own Projects | ❌ | ❌ |
| Request Logs | ✅ All | ✅ Own Projects | ❌ | ❌ |
| Project Guardrails | ✅ CRUD | ✅ View Own | ❌ | ❌ |
| Model Pricing | ✅ Full | ✅ View | ✅ View | ❌ |
| Gateway Settings | ✅ Full | ❌ | ❌ | ❌ |

---

## 9. Audit & Governance

All AI Gateway administrative actions must generate audit log entries:

| Action | Audit Event Type | Severity |
|--------|------------------|----------|
| Provider created/updated/deleted | `AI_PROVIDER_MODIFIED` | INFO |
| Provider enabled/disabled | `AI_PROVIDER_TOGGLED` | WARNING |
| Virtual key created/revoked | `AI_VIRTUAL_KEY_MODIFIED` | WARNING |
| Budget created/updated/deleted | `AI_BUDGET_MODIFIED` | INFO |
| Budget limit exceeded | `AI_BUDGET_EXCEEDED` | CRITICAL |
| Rate limit exceeded | `AI_RATE_LIMIT_EXCEEDED` | WARNING |
| Project AI config changed | `AI_PROJECT_CONFIG_MODIFIED` | INFO |
| Project AI disabled | `AI_PROJECT_DISABLED` | WARNING |
| Bifrost config reloaded | `AI_GATEWAY_CONFIG_RELOADED` | INFO |
| Model pricing synced | `AI_PRICING_SYNCED` | INFO |
| Cost alert triggered | `AI_COST_ALERT_TRIGGERED` | WARNING |

---

## 10. Notification Integration

AI Gateway events should trigger notifications via the existing notification system:

| Event | Channel | Recipients |
|-------|---------|------------|
| Budget utilization > 80% | In-app, Email | SUPER_USER, Project Admin |
| Budget utilization > 95% | In-app, Email, Teams | SUPER_USER, Project Admin |
| Budget exhausted (100%) | In-app, Email, Teams | SUPER_USER, Project Admin |
| Provider connectivity failure | In-app | SUPER_USER |
| Rate limit exceeded | In-app | SUPER_USER |
| Cost alert threshold hit | In-app, Email | SUPER_USER |
| Provider failover activated | In-app | SUPER_USER |

---

## 11. Docker Compose Additions

Add Bifrost gateway to the existing `docker-compose.yml`:

```yaml
  bifrost:
    image: maximhq/bifrost:latest
    container_name: df-dasm-bifrost
    ports:
      - "8080:8080"      # API gateway
      - "8787:8787"      # Web UI (optional, for debugging)
    environment:
      - BIFROST_CONFIG_STORE=postgres
      - BIFROST_CONFIG_STORE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - BIFROST_LOG_STORE=postgres
      - BIFROST_LOG_STORE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
    volumes:
      - ./bifrost-config.yaml:/etc/bifrost/config.yaml:ro
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - dataforge-network
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "wget", "-q", "--spider", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

Add environment variables to `.env`:

```env
# ========================================
# Bifrost AI Gateway
# ========================================
BIFROST_HOST=bifrost
BIFROST_PORT=8080
BIFROST_URL=http://bifrost:8080
BIFROST_ADMIN_KEY=bifrost_admin_key_change_me
```

---

## 12. Summary & Metrics

| Metric | Value |
|--------|-------|
| **New Backend Endpoints** | ~42 |
| **New Database Tables** | 2 (project_ai_configs, ai_cost_alerts) |
| **Frontend Pages** | 10 |
| **Frontend Components** | ~45 |
| **TanStack Query Hooks** | 11 |
| **TypeScript Interfaces** | ~20 |
| **Build Duration** | ~20 working days (4 weeks) |
| **Phase 1 (Backend)** | Days 1–3 |
| **Phase 2 (Frontend Foundation)** | Days 4–5 |
| **Phase 3 (Dashboard + Providers)** | Days 6–8 |
| **Phase 4 (Keys + Budgets)** | Days 9–11 |
| **Phase 5 (Analytics + Logs)** | Days 12–14 |
| **Phase 6 (Guardrails + Pricing)** | Days 15–17 |
| **Phase 7 (Testing + Polish)** | Days 18–20 |

---

*This playbook is designed for systematic execution with Claude Code. Each step is self-contained and testable. Follow the phase order — each phase builds on the previous one. All file paths follow existing DataForge AI project conventions.*
