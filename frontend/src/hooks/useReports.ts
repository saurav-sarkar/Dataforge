// ═══════════════════════════════════════════════════════════
// Reports & Analytics React Query Hooks — Week 25
// ═══════════════════════════════════════════════════════════

import { useQuery, useMutation } from '@tanstack/react-query'
import { reportsApiClient } from '@/lib/reports-api'
import type { TrendRequest, GenerateReportRequest } from '@/lib/reports-types'

// ─── Query Keys ──────────────────────────────────────────

export const reportKeys = {
  loadStats: (params?: Record<string, unknown>) => ['reports', 'load-statistics', params] as const,
  qualityMetrics: (params?: Record<string, unknown>) => ['reports', 'quality-metrics', params] as const,
  performance: (params?: Record<string, unknown>) => ['reports', 'performance', params] as const,
  dashboard: (params?: Record<string, unknown>) => ['reports', 'dashboard', params] as const,
  loadHistory: (params?: Record<string, unknown>) => ['reports', 'load-history', params] as const,
}

// ─── Queries ─────────────────────────────────────────────

/** Load execution statistics */
export function useLoadStatistics(params?: {
  project_id?: string
  wave_id?: string
  date_from?: string
  date_to?: string
}) {
  return useQuery({
    queryKey: reportKeys.loadStats(params),
    queryFn: () => reportsApiClient.loadStatistics(params),
    staleTime: 60_000,
  })
}

/** Data quality metrics */
export function useQualityMetrics(params?: {
  project_id?: string
  wave_id?: string
}) {
  return useQuery({
    queryKey: reportKeys.qualityMetrics(params),
    queryFn: () => reportsApiClient.qualityMetrics(params),
    staleTime: 60_000,
  })
}

/** Performance analytics */
export function usePerformanceAnalytics(params?: {
  project_id?: string
  wave_id?: string
}) {
  return useQuery({
    queryKey: reportKeys.performance(params),
    queryFn: () => reportsApiClient.performanceAnalytics(params),
    staleTime: 60_000,
  })
}

/** Executive dashboard (all metrics combined) */
export function useExecutiveDashboard(params?: {
  project_id?: string
  wave_id?: string
}) {
  return useQuery({
    queryKey: reportKeys.dashboard(params),
    queryFn: () => reportsApiClient.executiveDashboard(params),
    staleTime: 60_000,
  })
}

/** Load history */
export function useLoadHistory(params?: {
  project_id?: string
  wave_id?: string
  skip?: number
  limit?: number
}) {
  return useQuery({
    queryKey: reportKeys.loadHistory(params),
    queryFn: () => reportsApiClient.loadHistory(params),
    staleTime: 60_000,
  })
}

// ─── Mutations ───────────────────────────────────────────

/** Fetch trends data */
export function useTrends() {
  return useMutation({
    mutationFn: (req: TrendRequest) => reportsApiClient.trends(req),
  })
}

/** Export report (downloads blob) */
export function useExportReport() {
  return useMutation({
    mutationFn: (req: { type: 'loads' | 'quality'; format?: string; project_id?: string; wave_id?: string }) => {
      if (req.type === 'loads') {
        return reportsApiClient.exportLoadData({ format: req.format as 'CSV' | 'JSON', project_id: req.project_id, wave_id: req.wave_id })
      }
      return reportsApiClient.exportQualityReport({ format: req.format, project_id: req.project_id, wave_id: req.wave_id })
    },
  })
}

/** Generate custom report */
export function useGenerateReport() {
  return useMutation({
    mutationFn: (req: GenerateReportRequest) => reportsApiClient.generateReport(req),
  })
}
