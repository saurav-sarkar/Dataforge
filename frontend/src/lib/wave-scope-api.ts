/**
 * Wave Scope API Client
 * ─────────────────────────────────────────────────────────────────────────────
 * API functions for Wave-OpCo and Wave-Entity assignment endpoints.
 * These endpoints are nested under /waves/{wave_id}/opcos and /waves/{wave_id}/entities.
 *
 * File: frontend/src/lib/wave-scope-api.ts
 */

import { api } from './api';

// ═══════════════════════════════════════════════════════════════════════════════
// TYPES: Wave-OpCo Assignments
// ═══════════════════════════════════════════════════════════════════════════════

export interface WaveOpCoAssignment {
  id: string;
  wave_id: string;
  operating_company_id: string;
  is_active: boolean;
  assigned_by: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  // Enriched fields from service
  opco_code?: string;
  opco_name?: string;
  opco_country?: string;
  opco_currency?: string;
}

export interface WaveOpCoAssignmentCreate {
  operating_company_id: string;
  notes?: string | null;
}

export interface WaveOpCoAssignmentBulkCreate {
  operating_company_ids: string[];
  notes?: string | null;
}

export interface WaveOpCoAssignmentUpdate {
  is_active?: boolean;
  notes?: string | null;
}

export interface WaveOpCoAssignmentListResponse {
  items: WaveOpCoAssignment[];
  total: number;
  skip: number;
  limit: number;
}

export interface AvailableOpCo {
  id: string;
  opco_code: string;
  opco_name: string;
  country?: string | null;
  currency?: string | null;
  legal_entity?: string | null;
}

// ═══════════════════════════════════════════════════════════════════════════════
// TYPES: Wave-Entity Assignments
// ═══════════════════════════════════════════════════════════════════════════════

export interface WaveEntityAssignment {
  id: string;
  wave_id: string;
  entity_type_id: string;
  operating_company_id: string | null;
  status: 'active' | 'inactive' | 'completed';
  priority: number | null;
  scope_notes: string | null;
  target_record_count: number | null;
  assigned_by: string | null;
  assigned_at: string;
  created_at: string;
  updated_at: string;
  // Enriched fields from service
  entity_code?: string;
  entity_name?: string;
  domain?: string;
  category?: string;
  level?: number;
  erp_module_id?: string;
  erp_module_name?: string;
  parent_entity_name?: string;
}

export interface WaveEntityAssignmentCreate {
  entity_type_id: string;
  operating_company_id?: string | null;
  scope_notes?: string | null;
  priority?: number | null;
  target_record_count?: number | null;
}

export interface WaveEntityAssignmentBulkCreate {
  entity_type_ids: string[];
  operating_company_id?: string | null;
  scope_notes?: string | null;
}

export interface WaveEntityAssignmentUpdate {
  status?: 'active' | 'inactive' | 'completed';
  priority?: number | null;
  scope_notes?: string | null;
  target_record_count?: number | null;
}

export interface WaveEntityAssignmentListResponse {
  items: WaveEntityAssignment[];
  total: number;
  skip: number;
  limit: number;
}

export interface AvailableEntityType {
  id: string;
  entity_code: string;
  entity_name: string;
  domain: string | null;
  level: number;
  erp_module_name: string | null;
  parent_entity_name: string | null;
  is_standalone: boolean;
}

export interface WaveEntityTreeNode {
  id: string;
  entity_type_id: string;
  entity_code: string;
  entity_name: string;
  domain: string | null;
  level: number;
  status: string;
  priority: number | null;
  children: WaveEntityTreeNode[];
}

export interface WaveScopeSummary {
  wave_id: string;
  wave_code: string;
  wave_name: string;
  opco_count: number;
  entity_count: number;
  sub_entity_count: number;
  batch_count: number;
  file_count: number;
  active_opcos: number;
  active_entities: number;
  completed_entities: number;
}

// ═══════════════════════════════════════════════════════════════════════════════
// API: Wave-OpCo Assignments
// ═══════════════════════════════════════════════════════════════════════════════

export const waveOpCoApi = {
  /** List OpCos assigned to a wave */
  list: async (waveId: string, params?: { active_only?: boolean; skip?: number; limit?: number }) => {
    const { data } = await api.get<WaveOpCoAssignmentListResponse>(
      `/api/v1/waves/${waveId}/opcos`,
      { params }
    );
    return data;
  },

  /** Assign a single OpCo to a wave */
  assign: async (waveId: string, payload: WaveOpCoAssignmentCreate) => {
    const { data } = await api.post<WaveOpCoAssignment>(
      `/api/v1/waves/${waveId}/opcos`,
      payload
    );
    return data;
  },

  /** Bulk assign multiple OpCos to a wave */
  bulkAssign: async (waveId: string, payload: WaveOpCoAssignmentBulkCreate) => {
    const { data } = await api.post<WaveOpCoAssignment[]>(
      `/api/v1/waves/${waveId}/opcos/bulk`,
      payload
    );
    return data;
  },

  /** Update an OpCo assignment (toggle active, update notes) */
  update: async (waveId: string, opcoId: string, payload: WaveOpCoAssignmentUpdate) => {
    const { data } = await api.put<WaveOpCoAssignment>(
      `/api/v1/waves/${waveId}/opcos/${opcoId}`,
      payload
    );
    return data;
  },

  /** Remove an OpCo from a wave */
  remove: async (waveId: string, opcoId: string) => {
    const { data } = await api.delete(`/api/v1/waves/${waveId}/opcos/${opcoId}`);
    return data;
  },

  /** List available (unassigned) OpCos for a wave */
  listAvailable: async (waveId: string) => {
    const { data } = await api.get<AvailableOpCo[]>(
      `/api/v1/waves/${waveId}/opcos/available`
    );
    return data;
  },
};

// ═══════════════════════════════════════════════════════════════════════════════
// API: Wave-Entity Assignments
// ═══════════════════════════════════════════════════════════════════════════════

export const waveEntityApi = {
  /** List entities assigned to a wave */
  list: async (waveId: string, params?: { status?: string; skip?: number; limit?: number }) => {
    const { data } = await api.get<WaveEntityAssignmentListResponse>(
      `/api/v1/waves/${waveId}/entities`,
      { params }
    );
    return data;
  },

  /** Assign a single entity to a wave */
  assign: async (waveId: string, payload: WaveEntityAssignmentCreate) => {
    const { data } = await api.post<WaveEntityAssignment>(
      `/api/v1/waves/${waveId}/entities`,
      payload
    );
    return data;
  },

  /** Bulk assign entities to a wave */
  bulkAssign: async (waveId: string, payload: WaveEntityAssignmentBulkCreate) => {
    const { data } = await api.post<WaveEntityAssignment[]>(
      `/api/v1/waves/${waveId}/entities/bulk`,
      payload
    );
    return data;
  },

  /** Update entity assignment (status, priority, notes, target count) */
  update: async (waveId: string, entityTypeId: string, payload: WaveEntityAssignmentUpdate) => {
    const { data } = await api.put<WaveEntityAssignment>(
      `/api/v1/waves/${waveId}/entities/${entityTypeId}`,
      payload
    );
    return data;
  },

  /** Remove entity from a wave */
  remove: async (waveId: string, entityTypeId: string) => {
    const { data } = await api.delete(`/api/v1/waves/${waveId}/entities/${entityTypeId}`);
    return data;
  },

  /** List available (unassigned) entity types for a wave */
  listAvailable: async (waveId: string, erpSystemIds?: string[]) => {
    const params = new URLSearchParams();
    if (erpSystemIds?.length) {
      erpSystemIds.forEach((id) => params.append('erp_system_ids', id));
    }
    const qs = params.toString();
    const { data } = await api.get<AvailableEntityType[]>(
      `/api/v1/waves/${waveId}/entities/available${qs ? `?${qs}` : ''}`
    );
    return data;
  },

  /** Get hierarchical tree view of assigned entities */
  getTree: async (waveId: string) => {
    const { data } = await api.get<WaveEntityTreeNode[]>(
      `/api/v1/waves/${waveId}/entities/tree`
    );
    return data;
  },

  /** Get full wave scope summary */
  getScopeSummary: async (waveId: string) => {
    const { data } = await api.get<WaveScopeSummary>(
      `/api/v1/waves/${waveId}/scope-summary`
    );
    return data;
  },
};
