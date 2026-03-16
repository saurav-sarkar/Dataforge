// ─── Entity Types API Client ───────────────────────────────────────────
// frontend/src/lib/entity-types-api.ts
// API layer for global Entity Type CRUD (Settings → ERP Configuration)
// Endpoints: GET/POST /api/v1/entity-types, GET/PUT/DELETE /api/v1/entity-types/{id}
// ────────────────────────────────────────────────────────────────────────

import { api } from './api';

// ─── Types ─────────────────────────────────────────────────────────────

export interface EntityTypeResponse {
  id: string;
  entity_code: string;
  entity_name: string;
  erp_module_id: string | null;
  parent_entity_type_id: string | null;
  category: string | null;
  domain: string | null;
  level: number;
  is_standalone: boolean;
  description: string | null;
  erp_object_name: string | null;
  fbdi_template_name: string | null;
  api_endpoint: string | null;
  expected_row_count_range: string | null;
  default_load_method: string | null;
  supported_load_methods: string[] | null;
  load_method_configs: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  created_by: string | null;
  updated_by: string | null;
  erp_module_name: string | null;
  parent_entity_name: string | null;
  child_count: number | null;
}

export interface EntityTypeListResponse {
  total: number;
  items: EntityTypeResponse[];
  skip: number;
  limit: number;
}

export interface EntityTypeCreate {
  entity_code: string;
  entity_name: string;
  category?: string | null;
  domain?: string | null;
  level?: number;
  is_standalone?: boolean;
  description?: string | null;
  erp_object_name?: string | null;
  fbdi_template_name?: string | null;
  api_endpoint?: string | null;
  expected_row_count_range?: string | null;
  default_load_method?: string | null;
  supported_load_methods?: string[] | null;
  load_method_configs?: Record<string, unknown> | null;
  erp_module_id?: string | null;
  parent_entity_type_id?: string | null;
}

export interface EntityTypeUpdate {
  entity_code?: string | null;
  entity_name?: string | null;
  category?: string | null;
  domain?: string | null;
  level?: number | null;
  is_standalone?: boolean | null;
  description?: string | null;
  erp_object_name?: string | null;
  fbdi_template_name?: string | null;
  api_endpoint?: string | null;
  expected_row_count_range?: string | null;
  default_load_method?: string | null;
  supported_load_methods?: string[] | null;
  load_method_configs?: Record<string, unknown> | null;
  erp_module_id?: string | null;
  parent_entity_type_id?: string | null;
}

export interface EntityTypeTreeNode {
  id: string;
  entity_code: string;
  entity_name: string;
  category: string | null;
  domain: string | null;
  parent_entity_type_id: string | null;
  level: number;
  children: EntityTypeTreeNode[];
}

export interface EntityTypeListParams {
  erp_module_id?: string;
  erp_system_id?: string;
  domain?: string;
  level?: number;
  is_standalone?: boolean;
  search?: string;
  skip?: number;
  limit?: number;
}

// ─── API Functions ─────────────────────────────────────────────────────

/** List all entity types (paginated, filterable) */
export async function listEntityTypes(
  params: EntityTypeListParams = {}
): Promise<EntityTypeListResponse> {
  const searchParams = new URLSearchParams();
  if (params.erp_module_id) searchParams.set('erp_module_id', params.erp_module_id);
  if (params.erp_system_id) searchParams.set('erp_system_id', params.erp_system_id);
  if (params.domain) searchParams.set('domain', params.domain);
  if (params.level !== undefined) searchParams.set('level', String(params.level));
  if (params.is_standalone !== undefined) searchParams.set('is_standalone', String(params.is_standalone));
  if (params.search) searchParams.set('search', params.search);
  if (params.skip !== undefined) searchParams.set('skip', String(params.skip));
  if (params.limit !== undefined) searchParams.set('limit', String(params.limit));

  const qs = searchParams.toString();
  const { data } = await api.get<EntityTypeListResponse>(
    `/api/v1/entity-types/${qs ? `?${qs}` : ''}`
  );
  return data;
}

/** Get a single entity type by ID */
export async function getEntityType(id: string): Promise<EntityTypeResponse> {
  const { data } = await api.get<EntityTypeResponse>(`/api/v1/entity-types/${id}`);
  return data;
}

/** Get entity type by code */
export async function getEntityTypeByCode(code: string): Promise<EntityTypeResponse> {
  const { data } = await api.get<EntityTypeResponse>(`/api/v1/entity-types/by-code/${code}`);
  return data;
}

/** Create a new entity type */
export async function createEntityType(
  payload: EntityTypeCreate
): Promise<EntityTypeResponse> {
  const { data } = await api.post<EntityTypeResponse>('/api/v1/entity-types/', payload);
  return data;
}

/** Update an existing entity type */
export async function updateEntityType(
  id: string,
  payload: EntityTypeUpdate
): Promise<EntityTypeResponse> {
  const { data } = await api.put<EntityTypeResponse>(`/api/v1/entity-types/${id}`, payload);
  return data;
}

/** Delete an entity type */
export async function deleteEntityType(id: string): Promise<void> {
  await api.delete(`/api/v1/entity-types/${id}`);
}

/** Get hierarchical tree view */
export async function getEntityTypeTree(
  params?: { erp_module_id?: string; erp_system_id?: string }
): Promise<EntityTypeTreeNode[]> {
  const searchParams = new URLSearchParams();
  if (params?.erp_module_id) searchParams.set('erp_module_id', params.erp_module_id);
  if (params?.erp_system_id) searchParams.set('erp_system_id', params.erp_system_id);
  const qs = searchParams.toString();
  const { data } = await api.get<EntityTypeTreeNode[]>(`/api/v1/entity-types/hierarchy${qs ? `?${qs}` : ''}`);
  return data;
}

/** Get children of an entity type */
export async function getEntityTypeChildren(id: string): Promise<EntityTypeResponse[]> {
  const { data } = await api.get<EntityTypeResponse[]>(`/api/v1/entity-types/${id}/children`);
  return data;
}

/** Get entity type statistics */
export async function getEntityTypeStatistics(): Promise<unknown> {
  const { data } = await api.get('/api/v1/entity-types/statistics');
  return data;
}
