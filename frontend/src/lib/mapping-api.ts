// ============================================================================
// DataForge AI — Source-to-Load Mapping API Client (Phase 4)
// ============================================================================

const API_BASE = import.meta.env.VITE_API_URL ?? '';
const TOKEN_KEY = 'df_access_token';
const PREFIX = '/api/v1/oracle-fusion/table-registry';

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

export interface MappingListItem {
  id: string;
  project_id: string;
  source_table_id: string;
  load_table_id: string;
  mapping_name: string;
  description: string | null;
  status: string;
  total_target_fields: number;
  mapped_fields_count: number;
  mapping_percentage: number;
  entity_type_id: string | null;
  source_table_name: string;
  source_display_name: string | null;
  load_table_name: string;
  load_display_name: string | null;
  is_active: boolean;
  created_by: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface MappingDetail extends MappingListItem {
  source_columns: ColumnDef[] | null;
  load_columns: ColumnDef[] | null;
  approved_by: string | null;
  approved_at: string | null;
  additional_source_table_ids: string[] | null;
  reference_table_ids: string[] | null;
}

export interface ColumnDef {
  name: string;
  type?: string;
  data_type?: string;
  nullable?: boolean;
  is_nullable?: boolean;
  is_required?: boolean;
  description?: string;
  max_length?: number | null;
  api_field_path?: string;
  is_required_by_api?: boolean;
  position?: number;
}

export interface FieldMappingDetail {
  id: string;
  table_mapping_id: string;
  target_field_name: string;
  target_field_type: string;
  is_required: boolean;
  mapping_type: string;
  source_field_name: string | null;
  source_fields: Record<string, unknown> | null;
  transformation_rule: Record<string, unknown> | null;
  reference_table_id: string | null;
  lookup_config: Record<string, unknown> | null;
  constant_value: string | null;
  default_value: string | null;
  ai_suggested: boolean;
  ai_confidence: number | null;
  ai_reasoning: string | null;
  is_mapped: boolean;
  is_validated: boolean;
  created_at: string;
  updated_at: string;
}

export interface FieldMappingBulkItem {
  id?: string | null;
  target_field_name: string;
  target_field_type: string;
  source_field_name: string | null;
  mapping_type: string;
  is_required: boolean;
  constant_value?: string | null;
  default_value?: string | null;
  lookup_config?: Record<string, unknown> | null;
  transformation_rule?: Record<string, unknown> | null;
  reference_table_id?: string | null;
  source_fields?: Record<string, unknown> | null;
}

export interface CreateMappingRequest {
  project_id: string;
  source_table_id: string;
  load_table_id: string;
  mapping_name: string;
  description?: string | null;
}

export interface BulkSaveResponse {
  success: boolean;
  mapping_id: string;
  total_fields: number;
  mapped_fields: number;
  mapping_percentage: number;
}

export interface ValidationResult {
  is_valid: boolean;
  errors: { field?: string; message: string }[];
  warnings: { message: string }[];
  unmapped_required_fields: string[];
  unmapped_source_fields: string[];
  mapping_coverage_percent: number;
  total_fields: number;
  mapped_fields: number;
}

export interface AutoMapResponse {
  success: boolean;
  mapping_id: string;
  total_fields: number;
  auto_mapped: number;
  unmapped: number;
  mapping_percentage: number;
  suggestions: AutoMapSuggestion[];
}

export interface AutoMapSuggestion {
  target_field_name: string;
  target_field_type: string;
  is_required: boolean;
  source_field_name: string | null;
  mapping_type: string;
  ai_confidence: number;
  ai_reasoning: string;
  ai_suggested: boolean;
}

export interface SourceTableListItem {
  id: string;
  table_name: string;
  display_name: string | null;
  row_count: number;
  column_count?: number | null;
  total_columns?: number;
  transform_table_name?: string | null;
  transform_display_name?: string | null;
  transform_status?: string | null;
  transform_iteration?: number | null;
  transform_row_count?: number | null;
}

export interface LoadTableListItem {
  id: string;
  table_name: string;
  display_name: string | null;
  column_count: number;
  endpoint_id: string | null;
}

export interface ImportResult {
  success: boolean;
  mapping_id: string;
  matched: number;
  updated: number;
  skipped: number;
  errors: string[];
  total_rows: number;
}

export interface AdditionalSourceTable {
  id: string;
  table_name: string;
  display_name: string | null;
  row_count: number | null;
  total_columns: number;
  column_definitions: ColumnDef[];
}

export interface MappingReferenceTable {
  id: string;
  table_name: string;
  display_name: string | null;
  reference_type: string;
  column_definitions: ColumnDef[];
  key_columns: unknown;
  row_count: number;
}

// ─── API Client ─────────────────────────────────────────────────────────────

export const mappingApi = {
  // ── Mapping CRUD ──────────────────────────────────────────────────────────

  list: (params?: { project_id?: string; entity_type_id?: string; status?: string; skip?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.project_id) qs.set('project_id', params.project_id);
    if (params?.entity_type_id) qs.set('entity_type_id', params.entity_type_id);
    if (params?.status) qs.set('status', params.status);
    if (params?.skip !== undefined) qs.set('skip', String(params.skip));
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return request<MappingListItem[]>(`${PREFIX}/mappings${q ? `?${q}` : ''}`);
  },

  get: (id: string) =>
    request<MappingDetail>(`${PREFIX}/mappings/${id}`),

  create: (data: CreateMappingRequest) =>
    request<MappingListItem>(`${PREFIX}/mappings`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: Record<string, unknown>) =>
    request<Record<string, unknown>>(`${PREFIX}/mappings/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<{ success: boolean }>(`${PREFIX}/mappings/${id}`, {
      method: 'DELETE',
    }),

  // ── Field Mappings ────────────────────────────────────────────────────────

  getFieldMappings: (mappingId: string) =>
    request<FieldMappingDetail[]>(`${PREFIX}/mappings/${mappingId}/field-mappings`),

  saveFieldMappings: (mappingId: string, fieldMappings: FieldMappingBulkItem[]) =>
    request<BulkSaveResponse>(`${PREFIX}/mappings/${mappingId}/field-mappings`, {
      method: 'PUT',
      body: JSON.stringify({ field_mappings: fieldMappings }),
    }),

  validate: (mappingId: string) =>
    request<ValidationResult>(`${PREFIX}/mappings/${mappingId}/validate`, {
      method: 'POST',
    }),

  autoMap: (mappingId: string) =>
    request<AutoMapResponse>(`${PREFIX}/mappings/${mappingId}/auto-map`, {
      method: 'POST',
    }),

  lock: (mappingId: string) =>
    request<{ success: boolean; status: string; message: string }>(`${PREFIX}/mappings/${mappingId}/lock`, {
      method: 'POST',
    }),

  unlock: (mappingId: string) =>
    request<{ success: boolean; status: string; message: string }>(`${PREFIX}/mappings/${mappingId}/unlock`, {
      method: 'POST',
    }),

  // ── Source/Load Table Helpers (from existing table-registry endpoints) ────

  listSourceTables: (projectId: string) =>
    request<SourceTableListItem[]>(`${PREFIX}/source-tables?project_id=${projectId}&include_transforms=true`),

  listLoadTables: (projectId?: string) => {
    const qs = projectId ? `?project_id=${projectId}` : '';
    return request<LoadTableListItem[]>(`${PREFIX}/load-tables${qs}`);
  },

  getSourceTable: (id: string) =>
    request<SourceTableListItem & { columns: ColumnDef[] }>(`${PREFIX}/source-tables/${id}`),

  getLoadTable: (id: string) =>
    request<LoadTableListItem & { columns: ColumnDef[] }>(`${PREFIX}/load-tables/${id}`),

  listReferenceTables: (projectId: string) =>
    request<{ id: string; table_name: string; display_name: string | null; reference_type: string; columns: ColumnDef[] }[]>(
      `${PREFIX}/reference-data/tables?project_id=${projectId}`
    ),

  // ── Export / Import ─────────────────────────────────────────────────────

  exportMapping: (mappingId: string, format: 'xlsx' | 'csv' = 'xlsx') => {
    const token = localStorage.getItem(TOKEN_KEY) ?? '';
    const url = `${API_BASE}${PREFIX}/mappings/${mappingId}/export?format=${format}`;
    return fetch(url, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    }).then(async (res) => {
      if (!res.ok) throw new Error(`Export failed: HTTP ${res.status}`);
      const blob = await res.blob();
      const disposition = res.headers.get('Content-Disposition') || '';
      const match = disposition.match(/filename="?([^"]+)"?/);
      const filename = match?.[1] || `mapping_export.${format}`;
      return { blob, filename };
    });
  },

  importMapping: (mappingId: string, file: File) => {
    const token = localStorage.getItem(TOKEN_KEY) ?? '';
    const formData = new FormData();
    formData.append('file', file);
    const url = `${API_BASE}${PREFIX}/mappings/${mappingId}/import`;
    return fetch(url, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    }).then(async (res) => {
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Import failed: HTTP ${res.status}`);
      }
      return res.json() as Promise<ImportResult>;
    });
  },

  // ── Multi-Source Tables ─────────────────────────────────────────────────

  getAdditionalSources: (mappingId: string) =>
    request<AdditionalSourceTable[]>(`${PREFIX}/mappings/${mappingId}/additional-sources`),

  addAdditionalSource: (mappingId: string, sourceTableId: string) =>
    request<{ success: boolean; additional_source_table_ids: string[] }>(
      `${PREFIX}/mappings/${mappingId}/additional-sources/${sourceTableId}`,
      { method: 'POST' },
    ),

  removeAdditionalSource: (mappingId: string, sourceTableId: string) =>
    request<{ success: boolean; additional_source_table_ids: string[] }>(
      `${PREFIX}/mappings/${mappingId}/additional-sources/${sourceTableId}`,
      { method: 'DELETE' },
    ),

  // ── Multi-Reference Tables ─────────────────────────────────────────────

  getMappingReferenceTables: (mappingId: string) =>
    request<MappingReferenceTable[]>(`${PREFIX}/mappings/${mappingId}/reference-tables`),

  addMappingReferenceTable: (mappingId: string, refTableId: string) =>
    request<{ success: boolean; reference_table_ids: string[] }>(
      `${PREFIX}/mappings/${mappingId}/reference-tables/${refTableId}`,
      { method: 'POST' },
    ),

  removeMappingReferenceTable: (mappingId: string, refTableId: string) =>
    request<{ success: boolean; reference_table_ids: string[] }>(
      `${PREFIX}/mappings/${mappingId}/reference-tables/${refTableId}`,
      { method: 'DELETE' },
    ),
};
