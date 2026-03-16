// ============================================================================
// DataForge AI — File Promotion API Client
// ============================================================================

const API_BASE = import.meta.env.VITE_API_URL ?? '';
const TOKEN_KEY = 'df_access_token';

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
  return res.json();
}

// ─── Types ──────────────────────────────────────────────────────────────────

export interface PromotionRecommendation {
  file_id: string;
  eligible: boolean;
  readiness_score: number | null;
  qualification_decision: string | null;
  reason: string;
  threshold: number;
  already_promoted: boolean;
  promotion_status?: string | null;
}

export interface PromoteFileRequest {
  file_id: string;
  project_id: string;
  entity_name: string;
  table_name_override?: string;
  version?: string;
  promoted_by?: string;
}

export interface FilePromotionResponse {
  id: string;
  file_id: string;
  project_id: string;
  entity_type_id: string | null;
  qualification_score_id: string | null;
  readiness_score: number | null;
  qualification_decision: string | null;
  source_table_id: string | null;
  source_table_name: string | null;
  schema_name: string | null;
  original_filename: string | null;
  file_size_bytes: number | null;
  row_count: number | null;
  column_count: number | null;
  promotion_status: string;
  promotion_trigger: string | null;
  promoted_at: string | null;
  promotion_duration_secs: number | null;
  error_message: string | null;
  celery_task_id: string | null;
  promoted_by: string | null;
  created_at: string;
  updated_at: string;
}

export interface FilePromotionListResponse {
  items: FilePromotionResponse[];
  total: number;
  skip: number;
  limit: number;
}

export interface PromotionTaskProgress {
  task_id: string;
  status: string;
  progress: number;
  step: string | null;
  rows_loaded: number | null;
  total_rows: number | null;
  elapsed_secs: number | null;
  estimated_remaining_secs: number | null;
  error: string | null;
  result: Record<string, unknown> | null;
}

export interface PromotionThreshold {
  threshold: number;
}

// ─── API Client ─────────────────────────────────────────────────────────────

export const filePromotionApi = {
  getRecommendation: (fileId: string) =>
    request<PromotionRecommendation>(`/api/v1/file-promotions/recommend/${fileId}`),

  promote: (req: PromoteFileRequest) =>
    request<FilePromotionResponse>('/api/v1/file-promotions/promote', {
      method: 'POST',
      body: JSON.stringify(req),
    }),

  getStatus: async (fileId: string): Promise<FilePromotionResponse | null> => {
    try {
      return await request<FilePromotionResponse>(`/api/v1/file-promotions/status/${fileId}`);
    } catch {
      // 404 = not promoted yet — return null instead of throwing
      return null;
    }
  },

  getTaskProgress: (taskId: string) =>
    request<PromotionTaskProgress>(`/api/v1/file-promotions/task-progress/${taskId}`),

  list: (params?: { project_id?: string; status?: string; skip?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.project_id) qs.set('project_id', params.project_id);
    if (params?.status) qs.set('status', params.status);
    if (params?.skip !== undefined) qs.set('skip', String(params.skip));
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return request<FilePromotionListResponse>(`/api/v1/file-promotions${q ? `?${q}` : ''}`);
  },

  get: (promotionId: string) =>
    request<FilePromotionResponse>(`/api/v1/file-promotions/${promotionId}`),

  getThreshold: () =>
    request<PromotionThreshold>('/api/v1/file-promotions/settings/threshold'),

  updateThreshold: (threshold: number) =>
    request<PromotionThreshold>('/api/v1/file-promotions/settings/threshold', {
      method: 'PUT',
      body: JSON.stringify({ threshold }),
    }),
};
