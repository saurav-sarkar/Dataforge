// ============================================================================
// DataForge AI — Mentions API Client
// Endpoints: /api/v1/mentions/*
// ============================================================================

import type {
  MentionAutocompleteResponse,
  MentionParseRequest,
  MentionParseResponse,
  MentionListResponse,
  MentionMarkAllReadResponse,
  MentionUnreadCountResponse,
  MentionStatsResponse,
} from './mentions-types';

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

// ═══════════════════════════════════════════════════════════════════════════
// AUTOCOMPLETE
// ═══════════════════════════════════════════════════════════════════════════

export const mentionAutocompleteApi = {
  /** GET /api/v1/mentions/autocomplete — Fuzzy user search */
  search: (q: string, projectId?: string, limit = 10) => {
    const params = new URLSearchParams({ q, limit: String(limit) });
    if (projectId) params.set('project_id', projectId);
    return request<MentionAutocompleteResponse>(
      `/api/v1/mentions/autocomplete?${params}`,
    );
  },
};

// ═══════════════════════════════════════════════════════════════════════════
// PARSE
// ═══════════════════════════════════════════════════════════════════════════

export const mentionParseApi = {
  /** POST /api/v1/mentions/parse — Parse text for @mentions */
  parse: (data: MentionParseRequest) =>
    request<MentionParseResponse>('/api/v1/mentions/parse', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
};

// ═══════════════════════════════════════════════════════════════════════════
// RECEIVED / SENT / READ TRACKING
// ═══════════════════════════════════════════════════════════════════════════

export const mentionsApi = {
  /** GET /api/v1/mentions/received — List received mentions */
  listReceived: (params?: {
    source_module?: string;
    is_read?: boolean;
    skip?: number;
    limit?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.source_module) qs.set('source_module', params.source_module);
    if (params?.is_read !== undefined) qs.set('is_read', String(params.is_read));
    if (params?.skip !== undefined) qs.set('skip', String(params.skip));
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return request<MentionListResponse>(
      `/api/v1/mentions/received${q ? `?${q}` : ''}`,
    );
  },

  /** GET /api/v1/mentions/sent — List sent mentions */
  listSent: (params?: { skip?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.skip !== undefined) qs.set('skip', String(params.skip));
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return request<MentionListResponse>(
      `/api/v1/mentions/sent${q ? `?${q}` : ''}`,
    );
  },

  /** PUT /api/v1/mentions/{id}/read — Mark specific mention as read */
  markAsRead: (mentionId: string) =>
    request<MentionMarkAllReadResponse>(`/api/v1/mentions/${mentionId}/read`, {
      method: 'PUT',
    }),

  /** PUT /api/v1/mentions/read-all — Mark all as read */
  markAllAsRead: () =>
    request<MentionMarkAllReadResponse>('/api/v1/mentions/read-all', {
      method: 'PUT',
    }),

  /** GET /api/v1/mentions/unread-count — Badge count */
  getUnreadCount: () =>
    request<MentionUnreadCountResponse>('/api/v1/mentions/unread-count'),

  /** GET /api/v1/mentions/stats — Analytics */
  getStats: () =>
    request<MentionStatsResponse>('/api/v1/mentions/stats'),

  /** DELETE /api/v1/mentions/{id} — Admin moderation */
  delete: (mentionId: string) =>
    request<void>(`/api/v1/mentions/${mentionId}`, { method: 'DELETE' }),
};
