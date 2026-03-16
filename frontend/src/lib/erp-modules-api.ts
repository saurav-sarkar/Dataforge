// ─── ERP Modules API Client ────────────────────────────────────────────
// frontend/src/lib/erp-modules-api.ts
// API layer for ERP Module CRUD (Settings → ERP Configuration → Modules)
// Endpoints: GET/POST /api/v1/erp-modules, GET/PUT/DELETE /api/v1/erp-modules/{id}
// ────────────────────────────────────────────────────────────────────────

import { api } from './api';

// ─── Types ─────────────────────────────────────────────────────────────

export interface ERPModuleResponse {
  id: string;
  erp_system_id: string;
  parent_module_id: string | null;
  module_code: string;
  module_name: string;
  functional_area: string | null;
  sub_area: string | null;
  level: number;
  description: string | null;
  is_active: boolean;
  metadata_: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  erp_system_name: string | null;
  parent_module_name: string | null;
  child_count: number | null;
}

export interface ERPModuleListResponse {
  total: number;
  items: ERPModuleResponse[];
  skip: number;
  limit: number;
}

export interface ERPModuleCreate {
  erp_system_id: string;
  parent_module_id?: string | null;
  module_code: string;
  module_name: string;
  functional_area?: string | null;
  sub_area?: string | null;
  level?: number;
  description?: string | null;
  is_active?: boolean;
  metadata_?: Record<string, unknown> | null;
}

export interface ERPModuleUpdate {
  parent_module_id?: string | null;
  module_code?: string | null;
  module_name?: string | null;
  functional_area?: string | null;
  sub_area?: string | null;
  level?: number | null;
  description?: string | null;
  is_active?: boolean | null;
  metadata_?: Record<string, unknown> | null;
}

export interface ERPModuleTreeNode {
  id: string;
  module_code: string;
  module_name: string;
  functional_area: string | null;
  parent_module_id: string | null;
  level: number;
  children: ERPModuleTreeNode[];
}

export interface ERPModuleListParams {
  erp_system_id?: string;
  functional_area?: string;
  is_active?: boolean;
  search?: string;
  skip?: number;
  limit?: number;
}

// ─── API Functions ─────────────────────────────────────────────────────

export async function listERPModules(
  params: ERPModuleListParams = {}
): Promise<ERPModuleListResponse> {
  const searchParams = new URLSearchParams();
  if (params.erp_system_id) searchParams.set('erp_system_id', params.erp_system_id);
  if (params.functional_area) searchParams.set('functional_area', params.functional_area);
  if (params.is_active !== undefined) searchParams.set('is_active', String(params.is_active));
  if (params.search) searchParams.set('search', params.search);
  if (params.skip !== undefined) searchParams.set('skip', String(params.skip));
  if (params.limit !== undefined) searchParams.set('limit', String(params.limit));

  const qs = searchParams.toString();
  const { data } = await api.get<ERPModuleListResponse>(
    `/api/v1/erp-modules/${qs ? `?${qs}` : ''}`
  );
  return data;
}

export async function getERPModule(id: string): Promise<ERPModuleResponse> {
  const { data } = await api.get<ERPModuleResponse>(`/api/v1/erp-modules/${id}`);
  return data;
}

export async function createERPModule(
  payload: ERPModuleCreate
): Promise<ERPModuleResponse> {
  const { data } = await api.post<ERPModuleResponse>('/api/v1/erp-modules/', payload);
  return data;
}

export async function updateERPModule(
  id: string,
  payload: ERPModuleUpdate
): Promise<ERPModuleResponse> {
  const { data } = await api.put<ERPModuleResponse>(`/api/v1/erp-modules/${id}`, payload);
  return data;
}

export async function deleteERPModule(id: string): Promise<void> {
  await api.delete(`/api/v1/erp-modules/${id}`);
}

export async function getERPModuleTree(
  erpSystemId?: string
): Promise<ERPModuleTreeNode[]> {
  const qs = erpSystemId ? `?erp_system_id=${erpSystemId}` : '';
  const { data } = await api.get<ERPModuleTreeNode[]>(`/api/v1/erp-modules/hierarchy${qs}`);
  return data;
}
