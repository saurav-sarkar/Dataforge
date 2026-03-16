// ============================================================================
// DataForge AI — AI Gateway API Client
// Uses apiFetch() pattern from api.ts. All endpoints under /ai-admin.
// ============================================================================

import { apiFetch } from './api'
import type {
  // Providers
  AIProviderResponse, AIProviderCreate, AIProviderUpdate,
  // Use Cases
  AIUseCaseResponse, AIUseCaseCreate, AIUseCaseUpdate,
  // Virtual Keys
  VirtualKeyResponse, VirtualKeyCreate, VirtualKeyUpdate,
  // Budgets
  BudgetResponse, BudgetCreate, BudgetUpdate,
  // Rate Limits
  RateLimitResponse, RateLimitCreate, RateLimitUpdate,
  // Project AI Config
  ProjectAIConfigResponse, ProjectAIConfigCreate,
  // Usage Analytics
  UsageSummaryResponse, UsageByDimensionResponse, UsageTimelinePoint,
  CostForecastResponse, PaginatedRequestLogs, RequestLogDetailResponse,
  UsagePeriod, UsageGranularity, RequestLogFilters,
  // Model Pricing
  PaginatedModelPricing, ModelPricingFilters,
  // Cost Alerts
  CostAlertResponse, CostAlertCreate, CostAlertUpdate,
  // Health & Gateway
  AIGatewayHealthResponse, TestProviderResponse, TestProviderRequest,
  GatewayMetricsResponse, GatewayReloadResponse,
} from './ai-gateway-types'

const BASE = '/ai-admin'

// ─── Health & Status ─────────────────────────────────────────────────────────

export const aiGatewayHealthApi = {
  check(): Promise<AIGatewayHealthResponse> {
    return apiFetch(`${BASE}/health`)
  },
}

// ─── Provider Management ─────────────────────────────────────────────────────

export const aiProviderApi = {
  list(): Promise<AIProviderResponse[]> {
    return apiFetch(`${BASE}/providers`)
  },

  create(data: AIProviderCreate): Promise<AIProviderResponse> {
    return apiFetch(`${BASE}/providers`, { method: 'POST', body: data })
  },

  update(id: string, data: AIProviderUpdate): Promise<AIProviderResponse> {
    return apiFetch(`${BASE}/providers/${id}`, { method: 'PUT', body: data })
  },

  delete(id: string): Promise<void> {
    return apiFetch(`${BASE}/providers/${id}`, { method: 'DELETE' })
  },

  toggle(id: string): Promise<AIProviderResponse> {
    return apiFetch(`${BASE}/providers/${id}/toggle`, { method: 'POST' })
  },

  setDefault(id: string): Promise<AIProviderResponse> {
    return apiFetch(`${BASE}/providers/${id}/set-default`, { method: 'POST' })
  },

  test(providerCode: string, data?: TestProviderRequest): Promise<TestProviderResponse> {
    return apiFetch(`${BASE}/test-provider/${providerCode}`, { method: 'POST', body: data })
  },
}

// ─── Use Case Management ─────────────────────────────────────────────────────

export const aiUseCaseApi = {
  list(): Promise<AIUseCaseResponse[]> {
    return apiFetch(`${BASE}/use-cases`)
  },

  create(data: AIUseCaseCreate): Promise<AIUseCaseResponse> {
    return apiFetch(`${BASE}/use-cases`, { method: 'POST', body: data })
  },

  update(id: string, data: AIUseCaseUpdate): Promise<AIUseCaseResponse> {
    return apiFetch(`${BASE}/use-cases/${id}`, { method: 'PUT', body: data })
  },

  toggle(id: string): Promise<AIUseCaseResponse> {
    return apiFetch(`${BASE}/use-cases/${id}/toggle`, { method: 'POST' })
  },
}

// ─── Virtual Key Management ──────────────────────────────────────────────────

export const aiVirtualKeyApi = {
  list(): Promise<VirtualKeyResponse[]> {
    return apiFetch(`${BASE}/virtual-keys`)
  },

  create(data: VirtualKeyCreate): Promise<VirtualKeyResponse> {
    return apiFetch(`${BASE}/virtual-keys`, { method: 'POST', body: data })
  },

  update(id: string, data: VirtualKeyUpdate): Promise<VirtualKeyResponse> {
    return apiFetch(`${BASE}/virtual-keys/${id}`, { method: 'PUT', body: data })
  },

  revoke(id: string): Promise<void> {
    return apiFetch(`${BASE}/virtual-keys/${id}`, { method: 'DELETE' })
  },

  usage(id: string): Promise<Record<string, unknown>> {
    return apiFetch(`${BASE}/virtual-keys/${id}/usage`)
  },
}

// ─── Budget Management ───────────────────────────────────────────────────────

export const aiBudgetApi = {
  list(): Promise<BudgetResponse[]> {
    return apiFetch(`${BASE}/budgets`)
  },

  create(data: BudgetCreate): Promise<BudgetResponse> {
    return apiFetch(`${BASE}/budgets`, { method: 'POST', body: data })
  },

  update(id: string, data: BudgetUpdate): Promise<BudgetResponse> {
    return apiFetch(`${BASE}/budgets/${id}`, { method: 'PUT', body: data })
  },

  delete(id: string): Promise<void> {
    return apiFetch(`${BASE}/budgets/${id}`, { method: 'DELETE' })
  },
}

// ─── Rate Limit Management ───────────────────────────────────────────────────

export const aiRateLimitApi = {
  list(): Promise<RateLimitResponse[]> {
    return apiFetch(`${BASE}/rate-limits`)
  },

  create(data: RateLimitCreate): Promise<RateLimitResponse> {
    return apiFetch(`${BASE}/rate-limits`, { method: 'POST', body: data })
  },

  update(id: string, data: RateLimitUpdate): Promise<RateLimitResponse> {
    return apiFetch(`${BASE}/rate-limits/${id}`, { method: 'PUT', body: data })
  },

  delete(id: string): Promise<void> {
    return apiFetch(`${BASE}/rate-limits/${id}`, { method: 'DELETE' })
  },
}

// ─── Project AI Config ───────────────────────────────────────────────────────

export const aiProjectConfigApi = {
  get(projectId: string): Promise<ProjectAIConfigResponse> {
    return apiFetch(`${BASE}/projects/${projectId}/ai-config`)
  },

  upsert(projectId: string, data: ProjectAIConfigCreate): Promise<ProjectAIConfigResponse> {
    return apiFetch(`${BASE}/projects/${projectId}/ai-config`, { method: 'PUT', body: data })
  },

  getBudget(projectId: string): Promise<Record<string, unknown>> {
    return apiFetch(`${BASE}/projects/${projectId}/ai-budget`)
  },

  getUsage(projectId: string, params?: {
    period?: UsagePeriod
    start_date?: string
    end_date?: string
  }): Promise<Record<string, unknown>> {
    return apiFetch(`${BASE}/projects/${projectId}/ai-usage`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  getAllowedModels(projectId: string): Promise<Record<string, unknown>> {
    return apiFetch(`${BASE}/projects/${projectId}/allowed-models`)
  },

  setAllowedModels(projectId: string, models: string[]): Promise<{ allowed_models: string[] }> {
    return apiFetch(`${BASE}/projects/${projectId}/allowed-models`, {
      method: 'PUT',
      body: models,
    })
  },
}

// ─── Usage Analytics ─────────────────────────────────────────────────────────

export const aiUsageApi = {
  summary(params?: {
    period?: UsagePeriod
    start_date?: string
    end_date?: string
  }): Promise<UsageSummaryResponse> {
    return apiFetch(`${BASE}/usage/summary`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  byProject(params?: {
    period?: UsagePeriod
    start_date?: string
    end_date?: string
  }): Promise<UsageByDimensionResponse[]> {
    return apiFetch(`${BASE}/usage/by-project`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  byProvider(params?: {
    period?: UsagePeriod
    start_date?: string
    end_date?: string
  }): Promise<UsageByDimensionResponse[]> {
    return apiFetch(`${BASE}/usage/by-provider`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  byUseCase(params?: {
    period?: UsagePeriod
    start_date?: string
    end_date?: string
  }): Promise<UsageByDimensionResponse[]> {
    return apiFetch(`${BASE}/usage/by-use-case`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  byModel(params?: {
    period?: UsagePeriod
    start_date?: string
    end_date?: string
  }): Promise<UsageByDimensionResponse[]> {
    return apiFetch(`${BASE}/usage/by-model`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  timeline(params?: {
    period?: UsagePeriod
    granularity?: UsageGranularity
    start_date?: string
    end_date?: string
  }): Promise<UsageTimelinePoint[]> {
    return apiFetch(`${BASE}/usage/timeline`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  logs(filters?: RequestLogFilters): Promise<PaginatedRequestLogs> {
    return apiFetch(`${BASE}/usage/logs`, {
      params: filters as Record<string, string | number | boolean | undefined>,
    })
  },

  logDetail(logId: string): Promise<RequestLogDetailResponse> {
    return apiFetch(`${BASE}/usage/logs/${logId}`)
  },

  costForecast(horizonDays?: number): Promise<CostForecastResponse> {
    return apiFetch(`${BASE}/usage/cost-forecast`, {
      params: horizonDays ? { horizon_days: horizonDays } : undefined,
    })
  },
}

// ─── Model Pricing ───────────────────────────────────────────────────────────

export const aiModelPricingApi = {
  list(filters?: ModelPricingFilters): Promise<PaginatedModelPricing> {
    return apiFetch(`${BASE}/model-pricing`, {
      params: filters as Record<string, string | number | boolean | undefined>,
    })
  },

  sync(): Promise<Record<string, unknown>> {
    return apiFetch(`${BASE}/model-pricing/sync`, { method: 'POST' })
  },

  providers(): Promise<string[]> {
    return apiFetch(`${BASE}/model-pricing/providers`)
  },

  models(): Promise<string[]> {
    return apiFetch(`${BASE}/model-pricing/models`)
  },
}

// ─── Cost Alerts ─────────────────────────────────────────────────────────────

export const aiCostAlertApi = {
  list(): Promise<CostAlertResponse[]> {
    return apiFetch(`${BASE}/cost-alerts`)
  },

  create(data: CostAlertCreate): Promise<CostAlertResponse> {
    return apiFetch(`${BASE}/cost-alerts`, { method: 'POST', body: data })
  },

  update(id: string, data: CostAlertUpdate): Promise<CostAlertResponse> {
    return apiFetch(`${BASE}/cost-alerts/${id}`, { method: 'PUT', body: data })
  },

  delete(id: string): Promise<void> {
    return apiFetch(`${BASE}/cost-alerts/${id}`, { method: 'DELETE' })
  },
}

// ─── Gateway Management ──────────────────────────────────────────────────────

export const aiGatewayMgmtApi = {
  metrics(): Promise<GatewayMetricsResponse> {
    return apiFetch(`${BASE}/gateway/metrics`)
  },

  reloadConfig(): Promise<GatewayReloadResponse> {
    return apiFetch(`${BASE}/gateway/reload-config`, { method: 'POST' })
  },
}
