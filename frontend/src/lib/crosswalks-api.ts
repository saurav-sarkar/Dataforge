/**
 * Crosswalk Mapping API client.
 *
 * Phase 4 of Reference Data Framework — Platform DB.
 */

import { api, apiFetch } from './api';

// ── Types ─────────────────────────────────────────────────────────────────

export interface CrosswalkSetCreate {
  project_id: string;
  crosswalk_key: string;
  display_name?: string | null;
  source_system: string;
  target_system?: string;
  object_name: string;
  source_ref_table?: string | null;
  target_ref_table?: string | null;
  description?: string | null;
}

export interface CrosswalkSetUpdate {
  display_name?: string | null;
  source_system?: string | null;
  target_system?: string | null;
  object_name?: string | null;
  source_ref_table?: string | null;
  target_ref_table?: string | null;
  description?: string | null;
  status?: string | null;
  is_locked?: boolean | null;
}

export interface CrosswalkSetResponse {
  id: string;
  project_id: string;
  crosswalk_key: string;
  display_name: string | null;
  source_system: string;
  target_system: string;
  object_name: string;
  source_ref_table: string | null;
  target_ref_table: string | null;
  description: string | null;
  status: string;
  is_locked: boolean;
  created_at: string;
  updated_at: string;
  created_by: string | null;
  updated_by: string | null;
  rule_count: number;
  approved_count: number;
  pending_count: number;
  unmapped_count: number;
}

export interface CrosswalkSetListResponse {
  items: CrosswalkSetResponse[];
  total: number;
}

export interface CrosswalkSetStats {
  crosswalk_set_id: string;
  total_rules: number;
  mapped_count: number;
  unmapped_count: number;
  approved_count: number;
  pending_count: number;
  rejected_count: number;
  ai_suggested_count: number;
  user_created_count: number;
  avg_confidence: number | null;
  completion_pct: number;
  approval_pct: number;
}

export interface CrosswalkRuleCreate {
  source_code: string;
  source_label?: string | null;
  target_code?: string | null;
  target_label?: string | null;
  confidence_score?: number | null;
  suggested_by?: string;
  suggestion_reason?: string | null;
  sort_order?: number;
}

export interface CrosswalkRuleBulkCreate {
  rules: CrosswalkRuleCreate[];
}

export interface CrosswalkRuleUpdate {
  source_label?: string | null;
  target_code?: string | null;
  target_label?: string | null;
  confidence_score?: number | null;
  suggested_by?: string | null;
  suggestion_reason?: string | null;
  sort_order?: number | null;
  is_active?: boolean | null;
}

export interface CrosswalkRuleApprove {
  approval_status: string;
  rejection_reason?: string | null;
}

export interface CrosswalkRuleBulkApprove {
  rule_ids: string[];
  approval_status: string;
  rejection_reason?: string | null;
}

export interface CrosswalkRuleResponse {
  id: string;
  crosswalk_set_id: string;
  source_code: string;
  source_label: string | null;
  target_code: string | null;
  target_label: string | null;
  confidence_score: number | null;
  suggested_by: string;
  suggestion_reason: string | null;
  approval_status: string;
  approved_by: string | null;
  approved_at: string | null;
  rejection_reason: string | null;
  sort_order: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  created_by: string | null;
  updated_by: string | null;
}

export interface CrosswalkRuleListResponse {
  items: CrosswalkRuleResponse[];
  total: number;
  crosswalk_set_id: string | null;
}

// ── API client ────────────────────────────────────────────────────────────

const BASE = '/crosswalks';

export const crosswalksApi = {
  // ── Sets ──────────────────────────────────────────────────────────────

  listSets: async (params: {
    project_id: string;
    status?: string;
    object_name?: string;
    source_system?: string;
    search?: string;
    skip?: number;
    limit?: number;
  }) => {
    const res = await api.get<CrosswalkSetListResponse>(`${BASE}/sets`, { params });
    return res.data;
  },

  getSet: async (setId: string) => {
    const res = await api.get<CrosswalkSetResponse>(`${BASE}/sets/${setId}`);
    return res.data;
  },

  createSet: async (data: CrosswalkSetCreate) => {
    const res = await api.post<CrosswalkSetResponse>(`${BASE}/sets`, data);
    return res.data;
  },

  updateSet: async (setId: string, data: CrosswalkSetUpdate) => {
    return apiFetch<CrosswalkSetResponse>(`${BASE}/sets/${setId}`, {
      method: 'PATCH',
      body: data,
    });
  },

  deleteSet: async (setId: string) => {
    await api.delete(`${BASE}/sets/${setId}`);
  },

  getSetStats: async (setId: string) => {
    const res = await api.get<CrosswalkSetStats>(`${BASE}/sets/${setId}/stats`);
    return res.data;
  },

  // ── Rules ─────────────────────────────────────────────────────────────

  listRules: async (setId: string, params?: {
    approval_status?: string;
    suggested_by?: string;
    unmapped_only?: boolean;
    search?: string;
    active_only?: boolean;
    skip?: number;
    limit?: number;
  }) => {
    const res = await api.get<CrosswalkRuleListResponse>(
      `${BASE}/sets/${setId}/rules`,
      { params },
    );
    return res.data;
  },

  getRule: async (ruleId: string) => {
    const res = await api.get<CrosswalkRuleResponse>(`${BASE}/rules/${ruleId}`);
    return res.data;
  },

  createRule: async (setId: string, data: CrosswalkRuleCreate) => {
    const res = await api.post<CrosswalkRuleResponse>(
      `${BASE}/sets/${setId}/rules`,
      data,
    );
    return res.data;
  },

  bulkCreateRules: async (setId: string, data: CrosswalkRuleBulkCreate) => {
    const res = await api.post<{ created: number; skipped: number; total_submitted: number }>(
      `${BASE}/sets/${setId}/rules/bulk`,
      data,
    );
    return res.data;
  },

  updateRule: async (ruleId: string, data: CrosswalkRuleUpdate) => {
    return apiFetch<CrosswalkRuleResponse>(`${BASE}/rules/${ruleId}`, {
      method: 'PATCH',
      body: data,
    });
  },

  deleteRule: async (ruleId: string) => {
    await api.delete(`${BASE}/rules/${ruleId}`);
  },

  // ── Approval ──────────────────────────────────────────────────────────

  approveRule: async (ruleId: string, data: CrosswalkRuleApprove) => {
    const res = await api.post<CrosswalkRuleResponse>(
      `${BASE}/rules/${ruleId}/approve`,
      data,
    );
    return res.data;
  },

  bulkApproveRules: async (data: CrosswalkRuleBulkApprove) => {
    const res = await api.post<{ updated: number; approval_status: string }>(
      `${BASE}/rules/bulk-approve`,
      data,
    );
    return res.data;
  },
};
