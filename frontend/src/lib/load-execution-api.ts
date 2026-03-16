// ============================================================================
// DataForge AI — Load Execution API Client (Phase 5B)
// ============================================================================

const API_BASE = import.meta.env.VITE_API_URL ?? '';
const TOKEN_KEY = 'df_access_token';
const PREFIX = '/api/v1/load-executions';

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem(TOKEN_KEY) ?? '';
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    ...options,
    headers: { ...getAuthHeaders(), ...((options.headers as Record<string, string>) ?? {}) },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `HTTP ${res.status}`);
  }
  if (res.status === 204) return null as T;
  return res.json();
}

// ─── Types ──────────────────────────────────────────────────────────────────

export interface LoadExecutionItem {
  id: string;
  endpoint_id: string;
  project_id: string | null;
  status: string;
  execution_mode: string;
  total_records: number | null;
  records_processed: number;
  records_succeeded: number;
  records_failed: number;
  records_skipped: number;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
  error_summary: Record<string, unknown> | null;
  celery_task_id: string | null;
  initiated_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface StartLoadExecutionResponse {
  execution_id: string;
  status: string;
  message: string;
  total_records: number | null;
  celery_task_id: string | null;
}

export interface LoadExecutionProgress {
  execution_id: string;
  status: string;
  total_records: number | null;
  records_processed: number;
  records_succeeded: number;
  records_failed: number;
  records_skipped: number;
  progress_percent: number;
  started_at: string | null;
  estimated_completion: string | null;
}

export interface LoadDetailItem {
  id: string;
  execution_id: string;
  endpoint_id: string;
  source_record_id: string | null;
  source_row_number: number | null;
  request_payload: Record<string, unknown> | null;
  response_status_code: number | null;
  response_body: Record<string, unknown> | null;
  oracle_ids_captured: Record<string, string> | null;
  load_status: string;
  error_message: string | null;
  error_code: string | null;
  retry_count: number;
  processing_time_ms: number | null;
  created_at: string;
}

export interface CreateLoadExecutionRequest {
  endpoint_id: string;
  load_table_id: string;
  project_id: string;
  mapping_id?: string | null;
  execution_mode?: 'serial' | 'parallel';
  batch_size?: number;
  max_parallel_threads?: number;
  dry_run?: boolean;
  record_filter?: Record<string, unknown> | null;
}

export interface PayloadPreviewChild {
  endpoint_code: string;
  endpoint_name: string;
  resource_name: string;
  count: number;
}

export interface PayloadPreviewItem {
  payload: Record<string, unknown>;
  endpoint_code: string;
  endpoint_name: string;
  post_url: string;
  field_count: number;
  children: PayloadPreviewChild[];
}

export interface PayloadPreviewResponse {
  endpoint_code: string;
  endpoint_name: string;
  post_url: string;
  sample_count: number;
  payloads: PayloadPreviewItem[];
  message?: string;
}

export interface LoadTableDataResponse {
  table_name: string;
  rows: Record<string, unknown>[];
  total_rows: number;
  columns: string[];
  status_counts: {
    pending: number;
    success: number;
    failed: number;
  };
}

export interface RecordSelection {
  mode: 'all_pending' | 'selected' | 'limit';
  recordIds?: string[];
  limit?: number;
  totalPending: number;
  selectedCount: number;
}

// ─── API Client ─────────────────────────────────────────────────────────────

export const loadExecutionApi = {
  create: (data: CreateLoadExecutionRequest) =>
    request<StartLoadExecutionResponse>(PREFIX, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  get: (id: string) =>
    request<LoadExecutionItem>(`${PREFIX}/${id}`),

  progress: (id: string) =>
    request<LoadExecutionProgress>(`${PREFIX}/${id}/progress`),

  list: (params?: { project_id?: string; endpoint_id?: string; status?: string; skip?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.project_id) qs.set('project_id', params.project_id);
    if (params?.endpoint_id) qs.set('endpoint_id', params.endpoint_id);
    if (params?.status) qs.set('status', params.status);
    if (params?.skip !== undefined) qs.set('skip', String(params.skip));
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return request<{ items: LoadExecutionItem[]; total: number }>(`${PREFIX}${q ? `?${q}` : ''}`);
  },

  cancel: (id: string, reason?: string) =>
    request<LoadExecutionItem>(`${PREFIX}/${id}/cancel`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),

  details: (id: string, params?: { load_status?: string; skip?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.load_status) qs.set('load_status', params.load_status);
    if (params?.skip !== undefined) qs.set('skip', String(params.skip));
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return request<{ items: LoadDetailItem[]; total: number }>(`${PREFIX}/${id}/details${q ? `?${q}` : ''}`);
  },

  retryFailed: (id: string, maxRetries: number = 3, executionMode?: 'serial' | 'parallel') =>
    request<StartLoadExecutionResponse>(`${PREFIX}/${id}/retry-failed`, {
      method: 'POST',
      body: JSON.stringify({ max_retries: maxRetries, execution_mode: executionMode }),
    }),

  previewPayload: (endpointId: string, loadTableId: string, sampleSize: number = 3) => {
    const qs = new URLSearchParams({
      endpoint_id: endpointId,
      load_table_id: loadTableId,
      sample_size: String(sampleSize),
    });
    return request<PayloadPreviewResponse>(`${PREFIX}/preview-payload?${qs}`, { method: 'POST' });
  },

  loadTableData: (loadTableId: string, params?: {
    load_status?: string;
    columns?: string;
    order_by?: string;
    limit?: number;
    offset?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.load_status) qs.set('load_status', params.load_status);
    if (params?.columns) qs.set('columns', params.columns);
    if (params?.order_by) qs.set('order_by', params.order_by);
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    if (params?.offset !== undefined) qs.set('offset', String(params.offset));
    const q = qs.toString();
    return request<LoadTableDataResponse>(
      `/api/v1/oracle-fusion/table-registry/load-tables/${loadTableId}/data${q ? `?${q}` : ''}`
    );
  },
};
