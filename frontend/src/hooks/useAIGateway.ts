// ============================================================================
// DataForge AI — AI Gateway React Query Hooks
// Provides query & mutation hooks for all AI Gateway admin endpoints.
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  aiGatewayHealthApi, aiProviderApi, aiUseCaseApi, aiVirtualKeyApi,
  aiBudgetApi, aiRateLimitApi, aiProjectConfigApi, aiUsageApi,
  aiModelPricingApi, aiCostAlertApi, aiGatewayMgmtApi,
} from '../lib/ai-gateway-api'
import type {
  AIProviderCreate, AIProviderUpdate,
  AIUseCaseCreate, AIUseCaseUpdate,
  VirtualKeyCreate, VirtualKeyUpdate,
  BudgetCreate, BudgetUpdate,
  RateLimitCreate, RateLimitUpdate,
  ProjectAIConfigCreate,
  UsagePeriod, UsageGranularity, RequestLogFilters,
  ModelPricingFilters,
  CostAlertCreate, CostAlertUpdate,
  TestProviderRequest,
} from '../lib/ai-gateway-types'

// ─── Query Keys ──────────────────────────────────────────────────────────────

export const aiKeys = {
  health: ['ai-gateway', 'health'] as const,
  providers: {
    all: ['ai-gateway', 'providers'] as const,
  },
  useCases: {
    all: ['ai-gateway', 'use-cases'] as const,
  },
  virtualKeys: {
    all: ['ai-gateway', 'virtual-keys'] as const,
    usage: (id: string) => ['ai-gateway', 'virtual-keys', 'usage', id] as const,
  },
  budgets: {
    all: ['ai-gateway', 'budgets'] as const,
  },
  rateLimits: {
    all: ['ai-gateway', 'rate-limits'] as const,
  },
  projectConfig: {
    detail: (projectId: string) => ['ai-gateway', 'project-config', projectId] as const,
    budget: (projectId: string) => ['ai-gateway', 'project-budget', projectId] as const,
    usage: (projectId: string, params?: Record<string, unknown>) =>
      ['ai-gateway', 'project-usage', projectId, params ?? {}] as const,
    allowedModels: (projectId: string) => ['ai-gateway', 'allowed-models', projectId] as const,
  },
  usage: {
    summary: (params?: Record<string, unknown>) => ['ai-gateway', 'usage', 'summary', params ?? {}] as const,
    byProject: (params?: Record<string, unknown>) => ['ai-gateway', 'usage', 'by-project', params ?? {}] as const,
    byProvider: (params?: Record<string, unknown>) => ['ai-gateway', 'usage', 'by-provider', params ?? {}] as const,
    byUseCase: (params?: Record<string, unknown>) => ['ai-gateway', 'usage', 'by-use-case', params ?? {}] as const,
    byModel: (params?: Record<string, unknown>) => ['ai-gateway', 'usage', 'by-model', params ?? {}] as const,
    timeline: (params?: Record<string, unknown>) => ['ai-gateway', 'usage', 'timeline', params ?? {}] as const,
    logs: (filters?: RequestLogFilters) => ['ai-gateway', 'usage', 'logs', filters ?? {}] as const,
    logDetail: (id: string) => ['ai-gateway', 'usage', 'logs', 'detail', id] as const,
    costForecast: (days?: number) => ['ai-gateway', 'usage', 'cost-forecast', days ?? 30] as const,
  },
  modelPricing: {
    all: ['ai-gateway', 'model-pricing'] as const,
    list: (filters?: ModelPricingFilters) => ['ai-gateway', 'model-pricing', 'list', filters ?? {}] as const,
    providers: ['ai-gateway', 'model-pricing', 'providers'] as const,
    models: ['ai-gateway', 'model-pricing', 'models'] as const,
  },
  costAlerts: {
    all: ['ai-gateway', 'cost-alerts'] as const,
  },
  gateway: {
    metrics: ['ai-gateway', 'gateway', 'metrics'] as const,
  },
}

// ─── Health ──────────────────────────────────────────────────────────────────

export function useAIGatewayHealth() {
  return useQuery({
    queryKey: aiKeys.health,
    queryFn: () => aiGatewayHealthApi.check(),
    refetchInterval: 30_000,
  })
}

// ─── Providers ───────────────────────────────────────────────────────────────

export function useAIProviders() {
  return useQuery({
    queryKey: aiKeys.providers.all,
    queryFn: () => aiProviderApi.list(),
  })
}

export function useCreateAIProvider() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: AIProviderCreate) => aiProviderApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.providers.all })
    },
  })
}

export function useUpdateAIProvider() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: AIProviderUpdate }) =>
      aiProviderApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.providers.all })
    },
  })
}

export function useDeleteAIProvider() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => aiProviderApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.providers.all })
    },
  })
}

export function useToggleAIProvider() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => aiProviderApi.toggle(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.providers.all })
    },
  })
}

export function useSetDefaultAIProvider() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => aiProviderApi.setDefault(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.providers.all })
    },
  })
}

export function useTestAIProvider() {
  return useMutation({
    mutationFn: ({ code, data }: { code: string; data?: TestProviderRequest }) =>
      aiProviderApi.test(code, data),
  })
}

// ─── Use Cases ───────────────────────────────────────────────────────────────

export function useAIUseCases() {
  return useQuery({
    queryKey: aiKeys.useCases.all,
    queryFn: () => aiUseCaseApi.list(),
  })
}

export function useCreateAIUseCase() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: AIUseCaseCreate) => aiUseCaseApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.useCases.all })
    },
  })
}

export function useUpdateAIUseCase() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: AIUseCaseUpdate }) =>
      aiUseCaseApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.useCases.all })
    },
  })
}

export function useToggleAIUseCase() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => aiUseCaseApi.toggle(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.useCases.all })
    },
  })
}

// ─── Virtual Keys ────────────────────────────────────────────────────────────

export function useAIVirtualKeys() {
  return useQuery({
    queryKey: aiKeys.virtualKeys.all,
    queryFn: () => aiVirtualKeyApi.list(),
  })
}

export function useCreateAIVirtualKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: VirtualKeyCreate) => aiVirtualKeyApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.virtualKeys.all })
    },
  })
}

export function useUpdateAIVirtualKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: VirtualKeyUpdate }) =>
      aiVirtualKeyApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.virtualKeys.all })
    },
  })
}

export function useRevokeAIVirtualKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => aiVirtualKeyApi.revoke(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.virtualKeys.all })
    },
  })
}

export function useAIVirtualKeyUsage(id: string) {
  return useQuery({
    queryKey: aiKeys.virtualKeys.usage(id),
    queryFn: () => aiVirtualKeyApi.usage(id),
    enabled: !!id,
  })
}

// ─── Budgets ─────────────────────────────────────────────────────────────────

export function useAIBudgets() {
  return useQuery({
    queryKey: aiKeys.budgets.all,
    queryFn: () => aiBudgetApi.list(),
  })
}

export function useCreateAIBudget() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: BudgetCreate) => aiBudgetApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.budgets.all })
    },
  })
}

export function useUpdateAIBudget() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: BudgetUpdate }) =>
      aiBudgetApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.budgets.all })
    },
  })
}

export function useDeleteAIBudget() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => aiBudgetApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.budgets.all })
    },
  })
}

// ─── Rate Limits ─────────────────────────────────────────────────────────────

export function useAIRateLimits() {
  return useQuery({
    queryKey: aiKeys.rateLimits.all,
    queryFn: () => aiRateLimitApi.list(),
  })
}

export function useCreateAIRateLimit() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: RateLimitCreate) => aiRateLimitApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.rateLimits.all })
    },
  })
}

export function useUpdateAIRateLimit() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RateLimitUpdate }) =>
      aiRateLimitApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.rateLimits.all })
    },
  })
}

export function useDeleteAIRateLimit() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => aiRateLimitApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.rateLimits.all })
    },
  })
}

// ─── Project AI Config ───────────────────────────────────────────────────────

export function useProjectAIConfig(projectId: string | undefined) {
  return useQuery({
    queryKey: aiKeys.projectConfig.detail(projectId ?? ''),
    queryFn: () => aiProjectConfigApi.get(projectId!),
    enabled: !!projectId,
  })
}

export function useUpsertProjectAIConfig() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ projectId, data }: { projectId: string; data: ProjectAIConfigCreate }) =>
      aiProjectConfigApi.upsert(projectId, data),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: aiKeys.projectConfig.detail(variables.projectId) })
    },
  })
}

export function useProjectAIBudget(projectId: string | undefined) {
  return useQuery({
    queryKey: aiKeys.projectConfig.budget(projectId ?? ''),
    queryFn: () => aiProjectConfigApi.getBudget(projectId!),
    enabled: !!projectId,
  })
}

export function useProjectAIUsage(projectId: string | undefined, params?: {
  period?: UsagePeriod
  start_date?: string
  end_date?: string
}) {
  return useQuery({
    queryKey: aiKeys.projectConfig.usage(projectId ?? '', params),
    queryFn: () => aiProjectConfigApi.getUsage(projectId!, params),
    enabled: !!projectId,
  })
}

export function useProjectAllowedModels(projectId: string | undefined) {
  return useQuery({
    queryKey: aiKeys.projectConfig.allowedModels(projectId ?? ''),
    queryFn: () => aiProjectConfigApi.getAllowedModels(projectId!),
    enabled: !!projectId,
  })
}

export function useSetProjectAllowedModels() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ projectId, models }: { projectId: string; models: string[] }) =>
      aiProjectConfigApi.setAllowedModels(projectId, models),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: aiKeys.projectConfig.allowedModels(variables.projectId) })
    },
  })
}

// ─── Usage Analytics ─────────────────────────────────────────────────────────

export function useAIUsageSummary(params?: {
  period?: UsagePeriod
  start_date?: string
  end_date?: string
}) {
  return useQuery({
    queryKey: aiKeys.usage.summary(params),
    queryFn: () => aiUsageApi.summary(params),
  })
}

export function useAIUsageByProject(params?: {
  period?: UsagePeriod
  start_date?: string
  end_date?: string
}) {
  return useQuery({
    queryKey: aiKeys.usage.byProject(params),
    queryFn: () => aiUsageApi.byProject(params),
  })
}

export function useAIUsageByProvider(params?: {
  period?: UsagePeriod
  start_date?: string
  end_date?: string
}) {
  return useQuery({
    queryKey: aiKeys.usage.byProvider(params),
    queryFn: () => aiUsageApi.byProvider(params),
  })
}

export function useAIUsageByUseCase(params?: {
  period?: UsagePeriod
  start_date?: string
  end_date?: string
}) {
  return useQuery({
    queryKey: aiKeys.usage.byUseCase(params),
    queryFn: () => aiUsageApi.byUseCase(params),
  })
}

export function useAIUsageByModel(params?: {
  period?: UsagePeriod
  start_date?: string
  end_date?: string
}) {
  return useQuery({
    queryKey: aiKeys.usage.byModel(params),
    queryFn: () => aiUsageApi.byModel(params),
  })
}

export function useAIUsageTimeline(params?: {
  period?: UsagePeriod
  granularity?: UsageGranularity
  start_date?: string
  end_date?: string
}) {
  return useQuery({
    queryKey: aiKeys.usage.timeline(params),
    queryFn: () => aiUsageApi.timeline(params),
  })
}

export function useAIUsageLogs(filters?: RequestLogFilters) {
  return useQuery({
    queryKey: aiKeys.usage.logs(filters),
    queryFn: () => aiUsageApi.logs(filters),
  })
}

export function useAIUsageLogDetail(logId: string | undefined) {
  return useQuery({
    queryKey: aiKeys.usage.logDetail(logId ?? ''),
    queryFn: () => aiUsageApi.logDetail(logId!),
    enabled: !!logId,
  })
}

export function useAICostForecast(horizonDays?: number) {
  return useQuery({
    queryKey: aiKeys.usage.costForecast(horizonDays),
    queryFn: () => aiUsageApi.costForecast(horizonDays),
  })
}

// ─── Model Pricing ───────────────────────────────────────────────────────────

export function useAIModelPricing(filters?: ModelPricingFilters) {
  return useQuery({
    queryKey: aiKeys.modelPricing.list(filters),
    queryFn: () => aiModelPricingApi.list(filters),
  })
}

export function useSyncAIModelPricing() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => aiModelPricingApi.sync(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.modelPricing.all })
    },
  })
}

export function useAIModelPricingProviders() {
  return useQuery({
    queryKey: aiKeys.modelPricing.providers,
    queryFn: () => aiModelPricingApi.providers(),
  })
}

export function useAIModelPricingModels() {
  return useQuery({
    queryKey: aiKeys.modelPricing.models,
    queryFn: () => aiModelPricingApi.models(),
  })
}

// ─── Cost Alerts ─────────────────────────────────────────────────────────────

export function useAICostAlerts() {
  return useQuery({
    queryKey: aiKeys.costAlerts.all,
    queryFn: () => aiCostAlertApi.list(),
  })
}

export function useCreateAICostAlert() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: CostAlertCreate) => aiCostAlertApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.costAlerts.all })
    },
  })
}

export function useUpdateAICostAlert() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: CostAlertUpdate }) =>
      aiCostAlertApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.costAlerts.all })
    },
  })
}

export function useDeleteAICostAlert() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => aiCostAlertApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aiKeys.costAlerts.all })
    },
  })
}

// ─── Gateway Management ──────────────────────────────────────────────────────

export function useAIGatewayMetrics() {
  return useQuery({
    queryKey: aiKeys.gateway.metrics,
    queryFn: () => aiGatewayMgmtApi.metrics(),
    refetchInterval: 60_000,
  })
}

export function useReloadAIGatewayConfig() {
  return useMutation({
    mutationFn: () => aiGatewayMgmtApi.reloadConfig(),
  })
}
