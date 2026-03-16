// ═══════════════════════════════════════════════════════════
// Reports & Analytics Types
// Mirrors: schemas/reporting_schemas.py
// ═══════════════════════════════════════════════════════════

export interface LoadStatisticsResponse {
  total_jobs: number
  jobs_by_status: Record<string, number>
  total_records_submitted: number
  total_records_loaded: number
  total_records_failed: number
  overall_success_rate: number
  average_job_duration_seconds: number
}

export interface QualityMetricsResponse {
  total_reconciliations: number
  average_match_percentage: number
  approved_reconciliations: number
  rejected_reconciliations: number
  approval_rate: number
  total_discrepancies: number
  discrepancies_by_type: Record<string, number>
  discrepancies_by_severity: Record<string, number>
}

export interface PerformanceAnalyticsResponse {
  completed_jobs: number
  average_duration_seconds: number
  min_duration_seconds: number
  max_duration_seconds: number
  average_throughput_records_per_second: number
}

export interface TrendDataPoint {
  date: string
  job_count: number
  total_submitted: number
  total_loaded: number
  total_failed: number
  success_rate: number
  error_rate: number
}

export interface TrendsResponse {
  metric: string
  grouping: string
  data_points: TrendDataPoint[]
}

export interface ExecutiveDashboardResponse {
  summary: Record<string, unknown>
  load_statistics: LoadStatisticsResponse
  quality_metrics: QualityMetricsResponse
  performance_metrics: PerformanceAnalyticsResponse
  sign_off_progress: Record<string, unknown>
}

export interface LoadHistoryItem {
  job_id: string
  job_name: string
  status: string
  submitted_at?: string
  completed_at?: string
  duration_seconds?: number
  records_submitted?: number
  records_loaded?: number
  records_failed?: number
  success_rate: number
  reconciliation_status?: string
  reconciliation_match?: number
  sign_off_status?: string
  sign_off_stage?: string
}

export interface LoadHistoryResponse {
  history: LoadHistoryItem[]
  total: number
}

export interface TrendRequest {
  metric: 'success_rate' | 'throughput' | 'error_rate'
  grouping: 'daily' | 'weekly' | 'monthly'
  days_back?: number
  project_id?: string
  wave_id?: string
}

export interface ExportLoadDataRequest {
  format?: 'CSV' | 'JSON'
  project_id?: string
  wave_id?: string
  date_from?: string
  date_to?: string
}

export interface GenerateReportRequest {
  report_type: 'EXECUTIVE_SUMMARY' | 'DATA_QUALITY' | 'PERFORMANCE_ANALYTICS' | 'SIGN_OFF_PROGRESS'
  project_id?: string
  wave_id?: string
  date_from?: string
  date_to?: string
  include_details?: boolean
}

export interface ReportResponse {
  report_type: string
  generated_at: string
  data: Record<string, unknown>
}
