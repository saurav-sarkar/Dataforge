// ============================================================================
// DataForge AI — Shoutouts API Client
// Endpoints: /api/v1/shoutouts/*
// ============================================================================

import type {
  ShoutoutCreate,
  ShoutoutResponse,
  ShoutoutListResponse,
  ShoutoutReactionCreate,
  ShoutoutReactionResponse,
  ShoutoutLeaderboardResponse,
  ShoutoutListParams,
} from './shoutouts-types';

// ─── Base Helpers ────────────────────────────────────────────────────────────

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
    const errorBody = await res.json().catch(() => null);
    const message = errorBody?.detail ?? errorBody?.message ?? `API Error ${res.status}`;
    throw new Error(typeof message === 'string' ? message : JSON.stringify(message));
  }

  if (res.status === 204) return null as T;
  return res.json();
}

function qs(params: ShoutoutListParams): string {
  const entries = Object.entries(params).filter(([, v]) => v != null && v !== '');
  if (!entries.length) return '';
  return '?' + new URLSearchParams(entries.map(([k, v]) => [k, String(v)])).toString();
}

// ═══════════════════════════════════════════════════════════════════════════
// CRUD
// ═══════════════════════════════════════════════════════════════════════════

export const shoutoutsApi = {
  /** POST /api/v1/shoutouts — Create a new shoutout */
  create: (data: ShoutoutCreate) =>
    request<ShoutoutResponse>('/api/v1/shoutouts', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/shoutouts — List shoutouts with filters */
  list: (params: ShoutoutListParams = {}) =>
    request<ShoutoutListResponse>(`/api/v1/shoutouts${qs(params)}`),

  /** GET /api/v1/shoutouts/{id} — Get single shoutout */
  get: (id: string) =>
    request<ShoutoutResponse>(`/api/v1/shoutouts/${id}`),

  /** DELETE /api/v1/shoutouts/{id} — Delete shoutout */
  delete: (id: string) =>
    request<void>(`/api/v1/shoutouts/${id}`, { method: 'DELETE' }),

  /** POST /api/v1/shoutouts/{id}/react — Toggle reaction */
  react: (id: string, data: ShoutoutReactionCreate = {}) =>
    request<ShoutoutReactionResponse>(`/api/v1/shoutouts/${id}/react`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** PUT /api/v1/shoutouts/{id}/pin — Toggle pin */
  togglePin: (id: string) =>
    request<{ shoutout_id: string; is_pinned: boolean }>(`/api/v1/shoutouts/${id}/pin`, {
      method: 'PUT',
    }),

  /** GET /api/v1/shoutouts/leaderboard — Recognition leaderboard */
  leaderboard: (params?: { project_id?: string; period?: string; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', params.project_id);
    if (params?.period) q.set('period', params.period);
    if (params?.limit) q.set('limit', String(params.limit));
    const s = q.toString();
    return request<ShoutoutLeaderboardResponse>(
      `/api/v1/shoutouts/leaderboard${s ? `?${s}` : ''}`,
    );
  },
};
