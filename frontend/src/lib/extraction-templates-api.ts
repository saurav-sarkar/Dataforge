/**
 * Fusion Extraction Templates API client.
 *
 * Phase 6 of Reference Data Framework — Platform DB.
 * Templates are seed-data managed (no POST create).
 */

import { api, apiFetch } from './api';

// ── Types ─────────────────────────────────────────────────────────────────

export interface FusionExtractionTemplateResponse {
  id: string;
  object_name: string;
  object_category: string;
  display_name: string;
  description: string | null;
  bip_sql_template: string;
  source_tables: string[] | null;
  column_mapping: Record<string, string>;
  natural_keys: string[];
  target_table: string;
  target_model: string;
  conflict_columns: string[];
  display_order: number;
  is_active: boolean;
  bip_service: string;
  estimated_rows: string | null;
  created_at: string;
  updated_at: string;
}

export interface FusionExtractionTemplateListItem {
  id: string;
  object_name: string;
  object_category: string;
  display_name: string;
  target_table: string;
  bip_service: string;
  estimated_rows: string | null;
  is_active: boolean;
  display_order: number;
  bip_sql_template?: string;
}

export interface FusionExtractionTemplateListResponse {
  items: FusionExtractionTemplateListItem[];
  total: number;
}

export interface FusionExtractionTemplateUpdate {
  bip_sql_template?: string | null;
  column_mapping?: Record<string, string> | null;
  natural_keys?: string[] | null;
  conflict_columns?: string[] | null;
  source_tables?: string[] | null;
  description?: string | null;
  display_name?: string | null;
  is_active?: boolean | null;
  bip_service?: string | null;
  estimated_rows?: string | null;
  display_order?: number | null;
}

export interface TemplateCategory {
  category: string;
  count: number;
}

// ── API client ────────────────────────────────────────────────────────────

const BASE = '/fusion-extraction-templates';

export const extractionTemplatesApi = {
  listTemplates: async (params?: {
    category?: string;
    active_only?: boolean;
    bip_service?: string;
    include_sql?: boolean;
  }) => {
    const res = await api.get<FusionExtractionTemplateListResponse>(BASE, { params });
    return res.data;
  },

  getCategories: async () => {
    const res = await api.get<TemplateCategory[]>(`${BASE}/categories`);
    return res.data;
  },

  getTemplate: async (id: string) => {
    const res = await api.get<FusionExtractionTemplateResponse>(`${BASE}/${id}`);
    return res.data;
  },

  updateTemplate: async (id: string, data: FusionExtractionTemplateUpdate) => {
    return apiFetch<FusionExtractionTemplateResponse>(`${BASE}/${id}`, {
      method: 'PATCH',
      body: data,
    });
  },
};
