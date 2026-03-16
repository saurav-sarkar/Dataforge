// ═══════════════════════════════════════════════════════════
// Reports & Analytics API Client
// Endpoints: /api/v1/reports/...
// ═══════════════════════════════════════════════════════════

import { apiFetch } from './api'
import type {
  LoadStatisticsResponse,
  QualityMetricsResponse,
  PerformanceAnalyticsResponse,
  TrendsResponse,
  TrendRequest,
  ExecutiveDashboardResponse,
  LoadHistoryResponse,
  ExportLoadDataRequest,
  GenerateReportRequest,
  ReportResponse,
} from './reports-types'

const BASE = '/reports'

export const reportsApiClient = {
  /** Load execution statistics */
  loadStatistics(params?: {
    project_id?: string
    wave_id?: string
    date_from?: string
    date_to?: string
  }): Promise<LoadStatisticsResponse> {
    return apiFetch(`${BASE}/load-statistics`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  /** Data quality metrics */
  qualityMetrics(params?: {
    project_id?: string
    wave_id?: string
  }): Promise<QualityMetricsResponse> {
    return apiFetch(`${BASE}/quality-metrics`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  /** Performance analytics */
  performanceAnalytics(params?: {
    project_id?: string
    wave_id?: string
  }): Promise<PerformanceAnalyticsResponse> {
    return apiFetch(`${BASE}/performance-analytics`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  /** Trends analysis */
  trends(req: TrendRequest): Promise<TrendsResponse> {
    return apiFetch(`${BASE}/trends`, { method: 'POST', body: req })
  },

  /** Executive dashboard (aggregated) */
  executiveDashboard(params?: {
    project_id?: string
    wave_id?: string
  }): Promise<ExecutiveDashboardResponse> {
    return apiFetch(`${BASE}/dashboard`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  /** Load history */
  loadHistory(params?: {
    project_id?: string
    wave_id?: string
    skip?: number
    limit?: number
  }): Promise<LoadHistoryResponse> {
    return apiFetch(`${BASE}/load-history`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  /** Export load data (CSV/JSON) */
  exportLoadData(req: ExportLoadDataRequest): Promise<Blob> {
    return apiFetch(`${BASE}/export/loads`, { method: 'POST', body: req })
  },

  /** Export quality report */
  exportQualityReport(req: { format?: string; project_id?: string; wave_id?: string }): Promise<Blob> {
    return apiFetch(`${BASE}/export/quality`, { method: 'POST', body: req })
  },

  /** Generate custom report */
  generateReport(req: GenerateReportRequest): Promise<ReportResponse> {
    return apiFetch(`${BASE}/generate`, { method: 'POST', body: req })
  },
}
