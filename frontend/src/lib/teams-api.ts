// ============================================================================
// DataForge AI — Teams Integration API Client
// Endpoints: /api/v1/teams/*, /api/v1/teams/channel-mappings/*
// Pattern: Matches project-api.ts (standalone fetch wrapper)
// ============================================================================

import type {
  TeamsConfigCreate,
  TeamsConfigResponse,
  TeamsConfigTestResponse,
  TeamsSyncStatusResponse,
  TeamsSyncTriggerResponse,
  TeamsRoleMappingCreate,
  TeamsRoleMappingUpdate,
  TeamsRoleMappingResponse,
  TeamsRoleMappingListResponse,
  TeamsChannelMappingCreate,
  TeamsChannelMappingResponse,
} from './teams-types';

// ─── Base Helpers (mirrors project-api.ts) ───────────────────────────────────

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
// CONFIG
// ═══════════════════════════════════════════════════════════════════════════

export const teamsConfigApi = {
  /** POST /api/v1/teams/config — Create or update Teams configuration */
  createOrUpdate: (data: TeamsConfigCreate) =>
    request<TeamsConfigResponse>('/api/v1/teams/config', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** GET /api/v1/teams/config — Get current Teams configuration */
  get: () =>
    request<TeamsConfigResponse>('/api/v1/teams/config'),

  /** POST /api/v1/teams/config/test — Test Graph API connectivity */
  testConnection: () =>
    request<TeamsConfigTestResponse>('/api/v1/teams/config/test', {
      method: 'POST',
    }),
};

// ═══════════════════════════════════════════════════════════════════════════
// SYNC
// ═══════════════════════════════════════════════════════════════════════════

export const teamsSyncApi = {
  /** POST /api/v1/teams/sync/full — Trigger full Entra ID user sync */
  triggerFull: () =>
    request<TeamsSyncTriggerResponse>('/api/v1/teams/sync/full', {
      method: 'POST',
    }),

  /** POST /api/v1/teams/sync/delta — Trigger manual delta sync */
  triggerDelta: () =>
    request<TeamsSyncTriggerResponse>('/api/v1/teams/sync/delta', {
      method: 'POST',
    }),

  /** GET /api/v1/teams/sync/status — Get sync status dashboard */
  getStatus: () =>
    request<TeamsSyncStatusResponse>('/api/v1/teams/sync/status'),
};

// ═══════════════════════════════════════════════════════════════════════════
// ROLE MAPPINGS
// ═══════════════════════════════════════════════════════════════════════════

export const teamsRoleMappingApi = {
  /** GET /api/v1/teams/role-mappings — List mappings */
  list: (includeInactive = false) =>
    request<TeamsRoleMappingListResponse>(
      `/api/v1/teams/role-mappings?include_inactive=${includeInactive}`,
    ),

  /** POST /api/v1/teams/role-mappings — Create mapping */
  create: (data: TeamsRoleMappingCreate) =>
    request<TeamsRoleMappingResponse>('/api/v1/teams/role-mappings', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** PUT /api/v1/teams/role-mappings/{id} — Update mapping */
  update: (id: string, data: TeamsRoleMappingUpdate) =>
    request<TeamsRoleMappingResponse>(`/api/v1/teams/role-mappings/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/teams/role-mappings/{id} — Soft-delete */
  delete: (id: string) =>
    request<void>(`/api/v1/teams/role-mappings/${id}`, {
      method: 'DELETE',
    }),
};

// ═══════════════════════════════════════════════════════════════════════════
// CHANNEL MAPPINGS
// ═══════════════════════════════════════════════════════════════════════════

export const teamsChannelMappingApi = {
  /** GET /api/v1/teams/channel-mappings — List project-channel mappings */
  list: (projectId?: string) =>
    request<TeamsChannelMappingResponse[]>(
      `/api/v1/teams/channel-mappings${projectId ? `?project_id=${projectId}` : ''}`,
    ),

  /** POST /api/v1/teams/channel-mappings — Link project to Teams channel */
  create: (data: TeamsChannelMappingCreate) =>
    request<TeamsChannelMappingResponse>('/api/v1/teams/channel-mappings', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/teams/channel-mappings/{id} — Unlink */
  delete: (id: string) =>
    request<void>(`/api/v1/teams/channel-mappings/${id}`, {
      method: 'DELETE',
    }),
};
