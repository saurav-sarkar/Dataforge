// ============================================================================
// DataForge AI — Source Table Management API Client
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

export interface SourceTableListItem {
  id: string;
  project_id: string;
  table_name: string;
  display_name: string | null;
  description: string | null;
  entity_type_id: string | null;
  file_catalog_id: string | null;
  original_filename: string | null;
  total_columns: number;
  row_count: number | null;
  version: number;
  is_active: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export interface SourceTableListResponse {
  items: SourceTableListItem[];
  total: number;
  skip: number;
  limit: number;
}

export interface SourceTableDetail extends SourceTableListItem {
  column_definitions: ColumnDef[];
}

export interface ColumnDef {
  name: string;
  pg_type: string;
  is_nullable?: boolean;
  default?: string | null;
}

export interface SourceTableDataResponse {
  table_name: string;
  rows: Record<string, unknown>[];
  total: number;
  page: number;
  page_size: number;
  columns: string[];
}

export interface SchemaColumn {
  column_name: string;
  data_type: string;
  udt_name: string;
  character_maximum_length: number | null;
  is_nullable: string;
  column_default: string | null;
  ordinal_position: number;
  display_type: string;
}

export interface SourceTableStats {
  table_name: string;
  row_count: number;
  column_count: number;
  column_stats: {
    column_name: string;
    null_count: number;
    distinct_count: number;
    data_type?: string;
  }[];
}

// ─── API Client ─────────────────────────────────────────────────────────────

export const sourceTablesApi = {
  list: (params?: { project_id?: string; is_active?: boolean; skip?: number; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.project_id) qs.set('project_id', params.project_id);
    if (params?.is_active !== undefined) qs.set('is_active', String(params.is_active));
    if (params?.skip !== undefined) qs.set('skip', String(params.skip));
    if (params?.limit !== undefined) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return request<SourceTableListResponse>(`/api/v1/source-tables${q ? `?${q}` : ''}`);
  },

  getDetails: (id: string) =>
    request<SourceTableDetail>(`/api/v1/source-tables/${id}`),

  getData: (id: string, page = 1, pageSize = 100, sortColumn?: string, sortDir?: string) => {
    const qs = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
    if (sortColumn) qs.set('sort_column', sortColumn);
    if (sortDir) qs.set('sort_dir', sortDir);
    return request<SourceTableDataResponse>(`/api/v1/source-tables/${id}/data?${qs}`);
  },

  getSchema: (id: string) =>
    request<SchemaColumn[]>(`/api/v1/source-tables/${id}/schema`),

  addColumn: (id: string, col: { name: string; data_type: string; nullable?: boolean; default_value?: string }) =>
    request<{ success: boolean }>(`/api/v1/source-tables/${id}/columns`, {
      method: 'POST',
      body: JSON.stringify(col),
    }),

  renameColumn: (id: string, oldName: string, newName: string) =>
    request<{ success: boolean }>(`/api/v1/source-tables/${id}/columns/${oldName}/rename`, {
      method: 'PUT',
      body: JSON.stringify({ new_name: newName }),
    }),

  changeColumnType: (id: string, colName: string, newType: string) =>
    request<{ success: boolean }>(`/api/v1/source-tables/${id}/columns/${colName}/type`, {
      method: 'PUT',
      body: JSON.stringify({ new_type: newType }),
    }),

  dropColumn: (id: string, colName: string) =>
    request<{ success: boolean }>(`/api/v1/source-tables/${id}/columns/${colName}`, {
      method: 'DELETE',
    }),

  reorderColumns: (id: string, orderedNames: string[]) =>
    request<{ success: boolean }>(`/api/v1/source-tables/${id}/columns/reorder`, {
      method: 'PUT',
      body: JSON.stringify({ ordered_names: orderedNames }),
    }),

  getStats: (id: string) =>
    request<SourceTableStats>(`/api/v1/source-tables/${id}/stats`),

  dropTable: (id: string, force = false) =>
    request<{ success: boolean; message?: string }>(`/api/v1/source-tables/${id}?force=${force}`, {
      method: 'DELETE',
    }),

  updateRows: (id: string, updates: { row_id: string; column: string; value: unknown }[]) =>
    request<{ updated: number }>(`/api/v1/source-tables/${id}/rows`, {
      method: 'PATCH',
      body: JSON.stringify({ updates }),
    }),

  formatColumn: (id: string, column: string, operation: string) =>
    request<{ affected: number }>(`/api/v1/source-tables/${id}/format-column`, {
      method: 'POST',
      body: JSON.stringify({ column, operation }),
    }),
};
