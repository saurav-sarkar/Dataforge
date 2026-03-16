// ═══════════════════════════════════════════════════════════
// Oracle Discovery API Client
// Uses the Axios-like adapter from api.ts
// ═══════════════════════════════════════════════════════════

import { api } from './api'

const BASE = '/api/v1/oracle-discovery'

// ─── Types ───────────────────────────────────────────────

export interface ThrottleConfig {
  max_requests_per_second: number
  max_concurrent_requests: number
  timeout_seconds: number
}

export interface StartDiscoveryRequest {
  project_id: string
  pod_base_url: string
  discovery_type?: string
  rest_version?: string
  auth_type?: string
  username?: string
  password?: string
  oracle_config_id?: string
  erp_system_id?: string
  throttle?: Partial<ThrottleConfig>
  initiated_by?: string
}

export interface ReviewResultRequest {
  review_status: string
  review_notes?: string
  reviewed_by?: string
  override_entity_code?: string
  override_entity_name?: string
  override_module_code?: string
}

export interface BulkReviewRequest {
  result_ids: string[]
  review_status: string
  review_notes?: string
  reviewed_by?: string
}

export interface CommitDiscoveryRequest {
  commit_new?: boolean
  commit_updated?: boolean
  committed_by?: string
}

export interface DiscoveryRun {
  id: string
  project_id: string
  oracle_config_id: string | null
  erp_system_id: string | null
  discovery_type: string
  pod_base_url: string
  rest_version: string | null
  auth_type: string
  status: string
  status_message: string | null
  progress_pct: number
  total_resources_found: number
  new_resources: number
  updated_resources: number
  unchanged_resources: number
  deprecated_resources: number
  errors_count: number
  started_at: string | null
  completed_at: string | null
  duration_seconds: number | null
  celery_task_id: string | null
  initiated_by: string
  created_at: string
  updated_at: string
}

export interface DiscoveryResult {
  id: string
  discovery_run_id: string
  resource_name: string
  resource_url: string | null
  protocol: string
  suggested_entity_code: string | null
  suggested_entity_name: string | null
  suggested_module_code: string | null
  suggested_domain: string | null
  classification_confidence: number | null
  action: string
  diff_summary: string | null
  diff_details: Record<string, unknown> | null
  is_breaking_change: boolean
  discovered_schema: Record<string, unknown> | null
  discovered_fields: Record<string, unknown>[] | null
  discovered_child_resources: Record<string, unknown>[] | null
  matched_endpoint_id: string | null
  matched_entity_type_id: string | null
  review_status: string
  reviewed_by: string | null
  reviewed_at: string | null
  review_notes: string | null
  committed: boolean
  committed_at: string | null
  committed_endpoint_id: string | null
  committed_entity_type_id: string | null
  created_at: string
  updated_at: string
}

export interface DiscoveryRunSummary {
  run_id: string
  status: string
  total_resources_found: number
  new_resources: number
  updated_resources: number
  unchanged_resources: number
  deprecated_resources: number
  errors_count: number
  pending_review: number
  approved: number
  rejected: number
  deferred: number
  committed: number
  progress_pct: number
}

export interface DiffReport {
  run_id: string
  total_diffs: number
  new_resources: Record<string, unknown>[]
  updated_resources: Record<string, unknown>[]
  deprecated_resources: Record<string, unknown>[]
  breaking_changes: Record<string, unknown>[]
}

export interface CommitResult {
  run_id: string
  endpoints_created: number
  endpoints_updated: number
  entity_types_created: number
  schemas_created: number
  errors: string[]
}

interface PaginatedList<T> {
  items: T[]
  total: number
  skip: number
  limit: number
}

// ─── API Functions ───────────────────────────────────────

export const discoveryApi = {
  // Runs
  startRun(data: StartDiscoveryRequest): Promise<DiscoveryRun> {
    return api.post<DiscoveryRun>(`${BASE}/runs`, data).then(r => r.data)
  },

  listRuns(params?: {
    project_id?: string
    status?: string
    skip?: number
    limit?: number
  }): Promise<PaginatedList<DiscoveryRun>> {
    return api.get<PaginatedList<DiscoveryRun>>(`${BASE}/runs`, { params: params as any }).then(r => r.data)
  },

  getRun(runId: string): Promise<DiscoveryRun> {
    return api.get<DiscoveryRun>(`${BASE}/runs/${runId}`).then(r => r.data)
  },

  cancelRun(runId: string): Promise<DiscoveryRun> {
    return api.post<DiscoveryRun>(`${BASE}/runs/${runId}/cancel`).then(r => r.data)
  },

  // Results
  getResults(runId: string, params?: {
    action?: string
    review_status?: string
    skip?: number
    limit?: number
  }): Promise<PaginatedList<DiscoveryResult>> {
    return api.get<PaginatedList<DiscoveryResult>>(
      `${BASE}/runs/${runId}/results`,
      { params: params as any },
    ).then(r => r.data)
  },

  getSummary(runId: string): Promise<DiscoveryRunSummary> {
    return api.get<DiscoveryRunSummary>(`${BASE}/runs/${runId}/results/summary`).then(r => r.data)
  },

  reviewResult(runId: string, resultId: string, data: ReviewResultRequest): Promise<DiscoveryResult> {
    // PATCH uses the api adapter
    return api.put<DiscoveryResult>(`${BASE}/runs/${runId}/results/${resultId}`, data).then(r => r.data)
  },

  bulkReview(runId: string, data: BulkReviewRequest): Promise<{ updated: number; run_id: string }> {
    return api.post<{ updated: number; run_id: string }>(
      `${BASE}/runs/${runId}/results/bulk-review`,
      data,
    ).then(r => r.data)
  },

  // Commit
  commitRun(runId: string, data: CommitDiscoveryRequest): Promise<CommitResult> {
    return api.post<CommitResult>(`${BASE}/runs/${runId}/commit`, data).then(r => r.data)
  },

  // Diff report
  getDiffReport(runId: string): Promise<DiffReport> {
    return api.get<DiffReport>(`${BASE}/runs/${runId}/diff-report`).then(r => r.data)
  },

  // CSV Export
  async exportResultsCsv(runId: string): Promise<void> {
    const token = localStorage.getItem('df_access_token') ?? ''
    const res = await fetch(`${BASE}/runs/${runId}/results/export`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error(`Export failed: ${res.status}`)
    const blob = await res.blob()
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    const disposition = res.headers.get('Content-Disposition') ?? ''
    const match = disposition.match(/filename="?(.+?)"?$/)
    a.download = match ? match[1] : `discovery_${runId}.csv`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(a.href)
  },

  // Preview (dry-run)
  preview(data: {
    project_id: string
    pod_base_url: string
    rest_version?: string
    auth_type?: string
    username?: string
    password?: string
    discovery_type?: string
  }): Promise<{ resources_found: number; resources: Record<string, unknown>[]; errors: string[] }> {
    return api.post<{ resources_found: number; resources: Record<string, unknown>[]; errors: string[] }>(
      `${BASE}/preview`,
      data,
    ).then(r => r.data)
  },
}
