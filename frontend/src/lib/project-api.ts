// ============================================================================
// DataForge AI — Project Management API Service
// Complete API client for Projects, Waves, Batches, OpCos, Datasets, Versions
// ============================================================================

import type {
  ProjectCreate, ProjectUpdate, ProjectResponse,
  WaveCreate, WaveUpdate, WaveResponse,
  BatchCreate, BatchUpdate, BatchResponse,
  OperatingCompanyCreate, OperatingCompanyUpdate, OperatingCompanyResponse, OperatingCompanyTree,
  DatasetCreate, DatasetUpdate, DatasetResponse,
  DatasetVersionCreate, DatasetVersionUpdate, DatasetVersionResponse,
  PaginatedProjectResponse, ProjectListParams, WaveListParams, BatchListParams,
  OpCoListParams, DatasetListParams, ERPSystemResponse,
  ProjectERPSystemResponse, ProjectERPSystemCreate,
  EntityTypeResponse, EntityTypeTreeNode, EntityTypeListParams,
  FileCatalogResponse, FileListParams,
  OracleFusionEndpointResponse, OracleFusionEndpointCreate, OracleFusionEndpointUpdate,
  OracleFusionSchemaResponse, ResponseCaptureSuggestResponse,
  OracleAPIConfigResponse, OracleAPIConfigCreate, OracleAPIConfigUpdate,
  OracleAPIConfigListResponse, TestConnectionResponse, EndpointSummaryResponse,
  SchemaExtractionRequest, SchemaExtractionResponse,
  OracleDataFetchRequest, OracleDataFetchResponse,
  GenerateLoadTableRequest, GenerateLoadTableResponse,
  LoadTablePreviewResponse, LoadTableDefinitionResponse,
  ReferenceTableDefinitionResponse, ReferenceTableDataResponse,
  PromoteToReferenceRequest, PromoteToReferenceResponse,
  ProjectRuleResponse, ProjectRuleCreate, BulkProjectRuleCreate,
  MappingApprovalRuleResponse,
  RoleAssignmentResponse,
  CategorySettingsResponse, SettingsCategoryInfo, BulkSettingUpdate,
} from './project-types';

// ─── Base API Helper ────────────────────────────────────────────────────────

const API_BASE = import.meta.env.VITE_API_URL ?? '';

// ─── Token Storage Keys (MUST match original api.ts) ────────────────────────
const TOKEN_KEY = 'df_access_token';

/** Retrieve the auth token from localStorage */
function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem(TOKEN_KEY) ?? '';
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

/** Generic fetch wrapper with error handling */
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

  // 204 No Content — return null as T
  if (res.status === 204) return null as T;
  return res.json();
}

/** Build query string from params object (skips null/undefined) */
function qs(params: ProjectListParams): string {
  const entries = Object.entries(params).filter(([, v]) => v != null && v !== '');
  if (!entries.length) return '';
  return '?' + new URLSearchParams(entries.map(([k, v]) => [k, String(v)])).toString();
}

// ═══════════════════════════════════════════════════════════════════════════
// ERP SYSTEMS (for Target System dropdown)
// ═══════════════════════════════════════════════════════════════════════════

export const erpSystemsApi = {
  /** GET /api/v1/erp-systems/ — List all ERP systems */
  list: (params: ProjectListParams = {}) =>
    request<PaginatedProjectResponse<ERPSystemResponse>>(`/api/v1/erp-systems/${qs(params)}`),

  /** GET /api/v1/erp-systems/{id} — Get single ERP system */
  get: (id: string) =>
    request<ERPSystemResponse>(`/api/v1/erp-systems/${id}`),

  /** GET /api/v1/erp-systems/by-code/{code} — Get by system code */
  getByCode: (code: string) =>
    request<ERPSystemResponse>(`/api/v1/erp-systems/by-code/${code}`),

  /** POST /api/v1/erp-systems/ — Create ERP system (admin only) */
  create: (data: Partial<ERPSystemResponse>) =>
    request<ERPSystemResponse>('/api/v1/erp-systems/', { method: 'POST', body: JSON.stringify(data) }),

  /** PUT /api/v1/erp-systems/{id} — Update ERP system (admin only) */
  update: (id: string, data: Partial<ERPSystemResponse>) =>
    request<ERPSystemResponse>(`/api/v1/erp-systems/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  /** DELETE /api/v1/erp-systems/{id} — Delete ERP system (admin only) */
  delete: (id: string) =>
    request<void>(`/api/v1/erp-systems/${id}`, { method: 'DELETE' }),
};

// ═══════════════════════════════════════════════════════════════════════════
// PROJECTS  (7 endpoints)
// ═══════════════════════════════════════════════════════════════════════════

export const projectsApi = {
  /** POST /api/v1/projects/ */
  create: (data: ProjectCreate) =>
    request<ProjectResponse>('/api/v1/projects/', { method: 'POST', body: JSON.stringify(data) }),

  /** GET /api/v1/projects/ */
  list: (params: ProjectListParams = {}) =>
    request<PaginatedProjectResponse<ProjectResponse>>(`/api/v1/projects/${qs(params)}`),

  /** GET /api/v1/projects/{id} */
  get: (id: string) =>
    request<ProjectResponse>(`/api/v1/projects/${id}`),

  /** PUT /api/v1/projects/{id} */
  update: (id: string, data: ProjectUpdate) =>
    request<ProjectResponse>(`/api/v1/projects/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  /** DELETE /api/v1/projects/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/projects/${id}`, { method: 'DELETE' }),

  /** GET /api/v1/projects/by-code/{code} */
  getByCode: (code: string) =>
    request<ProjectResponse>(`/api/v1/projects/by-code/${code}`),

  /** GET /api/v1/projects/{id}/statistics */
  statistics: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/projects/${id}/statistics`),
};

// ═══════════════════════════════════════════════════════════════════════════
// PROJECT ERP SYSTEMS (Multi-Target-System junction)
// ═══════════════════════════════════════════════════════════════════════════

export const projectERPSystemsApi = {
  /** GET /api/v1/projects/{id}/erp-systems — list assigned ERP systems */
  list: (projectId: string) =>
    request<ProjectERPSystemResponse[]>(`/api/v1/projects/${projectId}/erp-systems`),

  /** POST /api/v1/projects/{id}/erp-systems — assign an ERP system */
  add: (projectId: string, data: ProjectERPSystemCreate) =>
    request<ProjectERPSystemResponse>(`/api/v1/projects/${projectId}/erp-systems`, {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/projects/{id}/erp-systems/{erpSystemId} — remove assignment */
  remove: (projectId: string, erpSystemId: string) =>
    request<void>(`/api/v1/projects/${projectId}/erp-systems/${erpSystemId}`, {
      method: 'DELETE',
    }),
};

// ═══════════════════════════════════════════════════════════════════════════
// WAVES  (7 endpoints)
// ═══════════════════════════════════════════════════════════════════════════

export const wavesApi = {
  create: (data: WaveCreate) =>
    request<WaveResponse>('/api/v1/waves/', { method: 'POST', body: JSON.stringify(data) }),

  list: (params: WaveListParams = {}) =>
    request<PaginatedProjectResponse<WaveResponse>>(`/api/v1/waves/${qs(params)}`),

  get: (id: string) =>
    request<WaveResponse>(`/api/v1/waves/${id}`),

  update: (id: string, data: WaveUpdate) =>
    request<WaveResponse>(`/api/v1/waves/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  delete: (id: string) =>
    request<void>(`/api/v1/waves/${id}`, { method: 'DELETE' }),

  getByCode: (projectId: string, waveCode: string) =>
    request<WaveResponse>(`/api/v1/waves/by-code/${projectId}/${waveCode}`),

  statistics: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/waves/${id}/statistics`),
};

// ═══════════════════════════════════════════════════════════════════════════
// BATCHES  (7 endpoints)
// ═══════════════════════════════════════════════════════════════════════════

export const batchesApi = {
  create: (data: BatchCreate) =>
    request<BatchResponse>('/api/v1/batches/', { method: 'POST', body: JSON.stringify(data) }),

  list: (params: BatchListParams = {}) =>
    request<PaginatedProjectResponse<BatchResponse>>(`/api/v1/batches/${qs(params)}`),

  get: (id: string) =>
    request<BatchResponse>(`/api/v1/batches/${id}`),

  update: (id: string, data: BatchUpdate) =>
    request<BatchResponse>(`/api/v1/batches/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  delete: (id: string) =>
    request<void>(`/api/v1/batches/${id}`, { method: 'DELETE' }),

  statistics: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/batches/${id}/statistics`),

  recalculateStatistics: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/batches/${id}/recalculate-statistics`, { method: 'POST' }),
};

// ═══════════════════════════════════════════════════════════════════════════
// OPERATING COMPANIES  (9 endpoints)
// ═══════════════════════════════════════════════════════════════════════════

export const opCoApi = {
  create: (data: OperatingCompanyCreate) =>
    request<OperatingCompanyResponse>('/api/v1/operating-companies/', { method: 'POST', body: JSON.stringify(data) }),

  list: (params: OpCoListParams = {}) =>
    request<PaginatedProjectResponse<OperatingCompanyResponse>>(`/api/v1/operating-companies/${qs(params)}`),

  /** GET /api/v1/operating-companies/hierarchy?project_id=... */
  hierarchy: (projectId?: string) =>
    request<OperatingCompanyTree[]>(`/api/v1/operating-companies/hierarchy${qs({ project_id: projectId })}`),

  get: (id: string) =>
    request<OperatingCompanyResponse>(`/api/v1/operating-companies/${id}`),

  update: (id: string, data: OperatingCompanyUpdate) =>
    request<OperatingCompanyResponse>(`/api/v1/operating-companies/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  delete: (id: string) =>
    request<void>(`/api/v1/operating-companies/${id}`, { method: 'DELETE' }),

  getByCode: (code: string) =>
    request<OperatingCompanyResponse>(`/api/v1/operating-companies/by-code/${code}`),

  statistics: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/operating-companies/${id}/statistics`),

  children: (id: string) =>
    request<PaginatedProjectResponse<OperatingCompanyResponse>>(`/api/v1/operating-companies/${id}/children`),
};

// ═══════════════════════════════════════════════════════════════════════════
// DATASETS  (9 endpoints)
// ═══════════════════════════════════════════════════════════════════════════

export const datasetsApi = {
  create: (data: DatasetCreate) =>
    request<DatasetResponse>('/api/v1/datasets/', { method: 'POST', body: JSON.stringify(data) }),

  list: (params: DatasetListParams = {}) =>
    request<PaginatedProjectResponse<DatasetResponse>>(`/api/v1/datasets/${qs(params)}`),

  /** GET /api/v1/datasets/hierarchy?project_id=... */
  hierarchy: (projectId?: string) =>
    request<unknown>(`/api/v1/datasets/hierarchy${qs({ project_id: projectId })}`),

  get: (id: string) =>
    request<DatasetResponse>(`/api/v1/datasets/${id}`),

  update: (id: string, data: DatasetUpdate) =>
    request<DatasetResponse>(`/api/v1/datasets/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  delete: (id: string) =>
    request<void>(`/api/v1/datasets/${id}`, { method: 'DELETE' }),

  getByCode: (projectId: string, code: string) =>
    request<DatasetResponse>(`/api/v1/datasets/by-code/${projectId}/${code}`),

  children: (id: string) =>
    request<PaginatedProjectResponse<DatasetResponse>>(`/api/v1/datasets/${id}/children`),

  statistics: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/datasets/${id}/statistics`),
};

// ═══════════════════════════════════════════════════════════════════════════
// DATASET VERSIONS  (10 endpoints)
// ═══════════════════════════════════════════════════════════════════════════

export const datasetVersionsApi = {
  create: (data: DatasetVersionCreate) =>
    request<DatasetVersionResponse>('/api/v1/dataset-versions/', { method: 'POST', body: JSON.stringify(data) }),

  list: (params: ProjectListParams = {}) =>
    request<PaginatedProjectResponse<DatasetVersionResponse>>(`/api/v1/dataset-versions/${qs(params)}`),

  get: (id: string) =>
    request<DatasetVersionResponse>(`/api/v1/dataset-versions/${id}`),

  update: (id: string, data: DatasetVersionUpdate) =>
    request<DatasetVersionResponse>(`/api/v1/dataset-versions/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  delete: (id: string) =>
    request<void>(`/api/v1/dataset-versions/${id}`, { method: 'DELETE' }),

  /** POST /api/v1/dataset-versions/{id}/status — body: { status: "active" } */
  updateStatus: (id: string, status: string) =>
    request<DatasetVersionResponse>(`/api/v1/dataset-versions/${id}/status`, {
      method: 'POST', body: JSON.stringify({ status }),
    }),

  lock: (id: string) =>
    request<DatasetVersionResponse>(`/api/v1/dataset-versions/${id}/lock`, { method: 'POST' }),

  archive: (id: string) =>
    request<DatasetVersionResponse>(`/api/v1/dataset-versions/${id}/archive`, { method: 'POST' }),

  statistics: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/dataset-versions/${id}/statistics`),

  /** GET /api/v1/dataset-versions/dataset/{datasetId}/versions */
  listByDataset: (datasetId: string) =>
    request<PaginatedProjectResponse<DatasetVersionResponse>>(`/api/v1/dataset-versions/dataset/${datasetId}/versions`),
};

// ─────────────────────────────────────────────────────────────────────────────
// ENTITY TYPES API
// ─────────────────────────────────────────────────────────────────────────────

export const entityTypesApi = {
  list: (params: EntityTypeListParams = {}) =>
    request<PaginatedProjectResponse<EntityTypeResponse>>(`/api/v1/entity-types/${qs(params)}`),

  get: (id: string) =>
    request<EntityTypeResponse>(`/api/v1/entity-types/${id}`),

  getByCode: (code: string) =>
    request<EntityTypeResponse>(`/api/v1/entity-types/by-code/${code}`),

  hierarchy: (params?: { erp_module_id?: string; erp_system_id?: string }) =>
    request<EntityTypeTreeNode[]>(`/api/v1/entity-types/hierarchy${qs(params ?? {})}`),

  statistics: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/entity-types/${id}/statistics`),
};

// ─────────────────────────────────────────────────────────────────────────────
// FILES API (File Catalog)
// ─────────────────────────────────────────────────────────────────────────────

export const filesApi = {
  list: (params: FileListParams = {}) =>
    request<PaginatedProjectResponse<FileCatalogResponse>>(`/api/v1/files/${qs(params)}`),

  get: (id: string) =>
    request<FileCatalogResponse>(`/api/v1/files/${id}`),

  delete: (id: string) =>
    request<void>(`/api/v1/files/${id}`, { method: 'DELETE' }),

  download: (id: string) =>
    `${API_BASE}/api/v1/files/${id}/download`,

  statistics: (projectId: string) =>
    request<Record<string, unknown>>(`/api/v1/files/statistics?project_id=${projectId}`),
};

// ═══════════════════════════════════════════════════════════════════════════
// ORACLE FUSION ENDPOINTS (Project-level connections)
// ═══════════════════════════════════════════════════════════════════════════

export const oracleFusionApi = {
  /** GET /api/v1/oracle-fusion/endpoints */
  listEndpoints: (params: ProjectListParams = {}) =>
    request<OracleFusionEndpointResponse[]>(`/api/v1/oracle-fusion/endpoints${qs(params)}`),

  /** GET /api/v1/oracle-fusion/endpoints/{id} */
  getEndpoint: (id: string) =>
    request<OracleFusionEndpointResponse>(`/api/v1/oracle-fusion/endpoints/${id}`),

  /** GET /api/v1/oracle-fusion/endpoints/summary?project_id=...&erp_system_id=...&wave_id=... */
  getEndpointSummary: (projectId: string, erpSystemId?: string, waveId?: string) =>
    request<EndpointSummaryResponse>(
      `/api/v1/oracle-fusion/endpoints/summary${qs({ project_id: projectId, erp_system_id: erpSystemId, wave_id: waveId })}`
    ),

  /** POST /api/v1/oracle-fusion/endpoints/bulk-configure — Bulk-create endpoints from templates */
  bulkConfigureEndpoints: (payload: { endpoints: Record<string, unknown>[] }) =>
    request<{ created: number; skipped: number; errors: string[] }>('/api/v1/oracle-fusion/endpoints/bulk-configure', {
      method: 'POST', body: JSON.stringify(payload),
    }),

  /** POST /api/v1/oracle-fusion/endpoints — Create new endpoint */
  createEndpoint: (data: OracleFusionEndpointCreate) =>
    request<OracleFusionEndpointResponse>('/api/v1/oracle-fusion/endpoints', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** PUT /api/v1/oracle-fusion/endpoints/{id} — Update endpoint */
  updateEndpoint: (id: string, data: OracleFusionEndpointUpdate) =>
    request<OracleFusionEndpointResponse>(`/api/v1/oracle-fusion/endpoints/${id}`, {
      method: 'PUT', body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/oracle-fusion/endpoints/{id} */
  deleteEndpoint: (id: string) =>
    request<void>(`/api/v1/oracle-fusion/endpoints/${id}`, { method: 'DELETE' }),

  /** POST /api/v1/oracle-fusion/validate/test/{endpointId} */
  testEndpoint: (endpointId: string, payload?: Record<string, unknown>) =>
    request<Record<string, unknown>>(`/api/v1/oracle-fusion/validate/test/${endpointId}`, {
      method: 'POST', body: JSON.stringify(payload ?? {}),
    }),

  /** POST /api/v1/oracle-fusion/validate/endpoint/{endpointId} */
  validateEndpoint: (endpointId: string) =>
    request<Record<string, unknown>>(`/api/v1/oracle-fusion/validate/endpoint/${endpointId}`, { method: 'POST' }),

  /** GET /api/v1/oracle-fusion/schemas/{endpointCode} — Get latest schema for endpoint (null if not found) */
  getSchema: async (endpointCode: string): Promise<OracleFusionSchemaResponse | null> => {
    try {
      return await request<OracleFusionSchemaResponse>(`/api/v1/oracle-fusion/schemas/${endpointCode}`)
    } catch (err) {
      // 404 = no schema extracted yet — return null instead of throwing
      if (err instanceof Error && (err.message.includes('404') || err.message.toLowerCase().includes('no schema found'))) return null
      throw err
    }
  },

  /** GET /api/v1/oracle-fusion/schemas — List all schemas (returns [] on error) */
  listSchemas: async (params: ProjectListParams = {}): Promise<OracleFusionSchemaResponse[]> => {
    try {
      return await request<OracleFusionSchemaResponse[]>(`/api/v1/oracle-fusion/schemas${qs(params)}`)
    } catch {
      return []
    }
  },

  /** POST /api/v1/oracle-fusion/schemas/extract — Trigger async schema extraction */
  extractSchema: (data: SchemaExtractionRequest) =>
    request<SchemaExtractionResponse>('/api/v1/oracle-fusion/schemas/extract', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** GET /api/v1/oracle-fusion/endpoints/{id}/suggest-capture-config — Auto-suggest response capture config */
  suggestCaptureConfig: (endpointId: string) =>
    request<ResponseCaptureSuggestResponse>(`/api/v1/oracle-fusion/endpoints/${endpointId}/suggest-capture-config`),

  /** POST /api/v1/oracle-fusion/data/fetch — Fetch data from Oracle endpoint */
  fetchData: (data: OracleDataFetchRequest) =>
    request<OracleDataFetchResponse>('/api/v1/oracle-fusion/data/fetch', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** POST /api/v1/oracle-fusion/data/promote-reference — Promote data to reference table */
  promoteToReference: (data: PromoteToReferenceRequest) =>
    request<PromoteToReferenceResponse>('/api/v1/oracle-fusion/data/promote-reference', {
      method: 'POST', body: JSON.stringify(data),
    }),
};

// ═══════════════════════════════════════════════════════════════════════════
// REFERENCE TABLES (Client Data DB — via table-registry)
// ═══════════════════════════════════════════════════════════════════════════

export const referenceTablesApi = {
  /** GET /api/v1/oracle-fusion/table-registry/reference-data/tables */
  list: (params: ProjectListParams = {}) =>
    request<ReferenceTableDefinitionResponse[]>(`/api/v1/oracle-fusion/table-registry/reference-data/tables${qs(params)}`),

  /** GET /api/v1/oracle-fusion/table-registry/reference-data/tables/{id} */
  get: (id: string) =>
    request<ReferenceTableDefinitionResponse>(`/api/v1/oracle-fusion/table-registry/reference-data/tables/${id}`),

  /** GET /api/v1/oracle-fusion/table-registry/reference-data/tables/{id}/data */
  getData: (id: string, params: ProjectListParams = {}) =>
    request<ReferenceTableDataResponse>(`/api/v1/oracle-fusion/table-registry/reference-data/tables/${id}/data${qs(params)}`),

  /** POST /api/v1/oracle-fusion/table-registry/reference-data/tables/{id}/refresh */
  refresh: (id: string) =>
    request<Record<string, unknown>>(`/api/v1/oracle-fusion/table-registry/reference-data/tables/${id}/refresh`, {
      method: 'POST',
    }),
};

// ═══════════════════════════════════════════════════════════════════════════
// LOAD TABLES (Client Data DB — via table-registry, generated from schemas)
// ═══════════════════════════════════════════════════════════════════════════

export const loadTablesApi = {
  /** GET /api/v1/oracle-fusion/table-registry/load-tables — List load table definitions */
  list: (params: ProjectListParams = {}) =>
    request<PaginatedProjectResponse<LoadTableDefinitionResponse>>(`/api/v1/oracle-fusion/table-registry/load-tables${qs(params)}`),

  /** GET /api/v1/oracle-fusion/table-registry/load-tables/{id} — Get single load table definition */
  get: (id: string) =>
    request<LoadTableDefinitionResponse>(`/api/v1/oracle-fusion/table-registry/load-tables/${id}`),

  /** POST /api/v1/oracle-fusion/table-registry/load-tables/generate — Generate load table from endpoint schema */
  generate: (data: GenerateLoadTableRequest) =>
    request<GenerateLoadTableResponse>('/api/v1/oracle-fusion/table-registry/load-tables/generate', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** POST /api/v1/oracle-fusion/table-registry/load-tables/{endpointId}/preview — Preview DDL without creating */
  preview: async (endpointId: string, params: { table_name_override?: string; include_standard_columns?: boolean } = {}) => {
    try {
      return await request<LoadTablePreviewResponse>(`/api/v1/oracle-fusion/table-registry/load-tables/${endpointId}/preview${qs(params as ProjectListParams)}`, {
        method: 'POST',
      })
    } catch {
      return null
    }
  },
};

// ═══════════════════════════════════════════════════════════════════════════
// ORACLE API CONFIGS (Project-level credentials)
// ═══════════════════════════════════════════════════════════════════════════

export const oracleConfigsApi = {
  /** GET /api/v1/oracle-configs — list configs (backend returns { configs, total, skip, limit }) */
  list: async (params: ProjectListParams = {}): Promise<PaginatedProjectResponse<OracleAPIConfigResponse>> => {
    const res = await request<OracleAPIConfigListResponse>(`/api/v1/oracle-configs${qs(params)}`);
    return { items: res.configs, total: res.total, skip: res.skip, limit: res.limit };
  },

  /** GET /api/v1/oracle-configs/{id} */
  get: (id: string) =>
    request<OracleAPIConfigResponse>(`/api/v1/oracle-configs/${id}`),

  /** POST /api/v1/oracle-configs — Create new config */
  create: (data: OracleAPIConfigCreate) =>
    request<OracleAPIConfigResponse>('/api/v1/oracle-configs', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** PUT /api/v1/oracle-configs/{id} — Update config */
  update: (id: string, data: OracleAPIConfigUpdate) =>
    request<OracleAPIConfigResponse>(`/api/v1/oracle-configs/${id}`, {
      method: 'PUT', body: JSON.stringify(data),
    }),

  /** POST /api/v1/oracle-configs/{id}/test-connection */
  testConnection: (id: string) =>
    request<TestConnectionResponse>(`/api/v1/oracle-configs/${id}/test-connection`, { method: 'POST' }),

  /** DELETE /api/v1/oracle-configs/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/oracle-configs/${id}`, { method: 'DELETE' }),
};

// ═══════════════════════════════════════════════════════════════════════════
// PROJECT RULES (Rules assigned to a project)
// ═══════════════════════════════════════════════════════════════════════════

export const projectRulesApi = {
  /** GET /api/v1/project-rules/project-rules/project/{projectId} */
  listByProject: (projectId: string, params: ProjectListParams = {}) =>
    request<PaginatedProjectResponse<ProjectRuleResponse>>(
      `/api/v1/project-rules/project-rules/project/${projectId}${qs(params)}`
    ),

  /** POST /api/v1/project-rules/project-rules/ */
  create: (data: ProjectRuleCreate) =>
    request<ProjectRuleResponse>('/api/v1/project-rules/project-rules/', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** POST /api/v1/project-rules/project-rules/bulk */
  bulkCreate: (data: BulkProjectRuleCreate) =>
    request<Record<string, unknown>>('/api/v1/project-rules/project-rules/bulk', {
      method: 'POST', body: JSON.stringify(data),
    }),

  /** PUT /api/v1/project-rules/project-rules/{id} */
  update: (id: string, data: Partial<ProjectRuleCreate>) =>
    request<ProjectRuleResponse>(`/api/v1/project-rules/project-rules/${id}`, {
      method: 'PUT', body: JSON.stringify(data),
    }),

  /** DELETE /api/v1/project-rules/project-rules/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/project-rules/project-rules/${id}`, { method: 'DELETE' }),
};

// ═══════════════════════════════════════════════════════════════════════════
// MAPPING APPROVAL RULES
// ═══════════════════════════════════════════════════════════════════════════

export const mappingApprovalRulesApi = {
  /** GET /api/v1/mapping-approvals/mapping-approvals/rules */
  list: (params: { project_id?: string; include_global?: boolean; active_only?: boolean } = {}) =>
    request<MappingApprovalRuleResponse[]>(
      `/api/v1/mapping-approvals/mapping-approvals/rules${qs(params as ProjectListParams)}`
    ),
};

// ═══════════════════════════════════════════════════════════════════════════
// ROLE ASSIGNMENTS (Project-level team)
// ═══════════════════════════════════════════════════════════════════════════

export const roleAssignmentsApi = {
  /** GET /api/v1/roles/assignments */
  list: (params: ProjectListParams = {}) =>
    request<PaginatedProjectResponse<RoleAssignmentResponse>>(`/api/v1/roles/assignments${qs(params)}`),
};

// ═══════════════════════════════════════════════════════════════════════════
// SYSTEM SETTINGS (Global settings)
// ═══════════════════════════════════════════════════════════════════════════

export const systemSettingsApi = {
  /** GET /api/v1/system-settings/categories */
  listCategories: () =>
    request<SettingsCategoryInfo[]>('/api/v1/system-settings/categories'),

  /** GET /api/v1/system-settings/category/{category} */
  getCategory: (category: string) =>
    request<CategorySettingsResponse>(`/api/v1/system-settings/category/${category}`),

  /** PUT /api/v1/system-settings/category/{category} */
  updateCategory: (category: string, data: BulkSettingUpdate) =>
    request<Record<string, unknown>>(`/api/v1/system-settings/category/${category}`, {
      method: 'PUT', body: JSON.stringify(data),
    }),

  /** GET /api/v1/system-settings/all */
  getAll: () =>
    request<Record<string, unknown>>('/api/v1/system-settings/all'),
};

// ═══════════════════════════════════════════════════════════════════════════
// GLOBAL RULES CATALOG
// ═══════════════════════════════════════════════════════════════════════════

export const rulesCatalogApi = {
  /** GET /api/v1/rules/ */
  list: (params: ProjectListParams = {}) =>
    request<PaginatedProjectResponse<Record<string, unknown>>>(`/api/v1/rules/${qs(params)}`),

  /** GET /api/v1/rules/categories */
  listCategories: () =>
    request<Record<string, unknown>[]>('/api/v1/rules/categories'),
};

// ═══════════════════════════════════════════════════════════════════════════
// ISSUES API (Governance module)
// ═══════════════════════════════════════════════════════════════════════════

import type {
  IssueCreate, IssueResponse, IssueUpdate, IssueStatistics,
  CommentCreate, CommentResponse, HistoryEntry, BulkStatusUpdate, BulkAssignment,
} from './project-types';

export const issuesApi = {
  /** POST /api/v1/issues/issues */
  create: (data: IssueCreate) =>
    request<IssueResponse>('/api/v1/issues/issues', { method: 'POST', body: JSON.stringify(data) }),

  /** GET /api/v1/issues/issues — list with filters */
  list: (params: {
    project_id?: string; wave_id?: string; dataset_id?: string;
    issue_type?: string; severity?: string; status?: string;
    source?: string; assigned_to?: string; raised_by?: string;
    is_auto_generated?: boolean;
    page?: number; page_size?: number;
  } = {}) => request<PaginatedProjectResponse<IssueResponse>>(`/api/v1/issues/issues${qs(params)}`),

  /** GET /api/v1/issues/issues/{id} */
  get: (id: string) =>
    request<IssueResponse>(`/api/v1/issues/issues/${id}`),

  /** PUT /api/v1/issues/issues/{id} */
  update: (id: string, data: IssueUpdate) =>
    request<IssueResponse>(`/api/v1/issues/issues/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  /** DELETE /api/v1/issues/issues/{id} */
  delete: (id: string) =>
    request<void>(`/api/v1/issues/issues/${id}`, { method: 'DELETE' }),

  /** POST /api/v1/issues/issues/{id}/resolve */
  resolve: (id: string, resolvedBy: string, resolutionNotes?: string) =>
    request<IssueResponse>(
      `/api/v1/issues/issues/${id}/resolve?resolved_by=${encodeURIComponent(resolvedBy)}${resolutionNotes ? `&resolution_notes=${encodeURIComponent(resolutionNotes)}` : ''}`,
      { method: 'POST' }
    ),

  /** POST /api/v1/issues/issues/{id}/reopen */
  reopen: (id: string, reopenedBy: string, reason: string) =>
    request<IssueResponse>(
      `/api/v1/issues/issues/${id}/reopen?reopened_by=${encodeURIComponent(reopenedBy)}&reason=${encodeURIComponent(reason)}`,
      { method: 'POST' }
    ),

  /** GET /api/v1/issues/issues/{id}/comments */
  listComments: (issueId: string, skip = 0, limit = 100) =>
    request<{ items: CommentResponse[]; total: number }>(`/api/v1/issues/issues/${issueId}/comments?skip=${skip}&limit=${limit}`),

  /** POST /api/v1/issues/issues/{id}/comments */
  addComment: (issueId: string, commentedBy: string, data: CommentCreate) =>
    request<CommentResponse>(
      `/api/v1/issues/issues/${issueId}/comments?commented_by=${encodeURIComponent(commentedBy)}`,
      { method: 'POST', body: JSON.stringify(data) }
    ),

  /** DELETE /api/v1/issues/issues/{id}/comments/{commentId} */
  deleteComment: (issueId: string, commentId: string) =>
    request<void>(`/api/v1/issues/issues/${issueId}/comments/${commentId}`, { method: 'DELETE' }),

  /** GET /api/v1/issues/issues/{id}/history */
  getHistory: (issueId: string, skip = 0, limit = 100) =>
    request<{ items: HistoryEntry[]; total: number }>(`/api/v1/issues/issues/${issueId}/history?skip=${skip}&limit=${limit}`),

  /** POST /api/v1/issues/issues/bulk/status */
  bulkStatus: (data: BulkStatusUpdate) =>
    request<Record<string, unknown>>('/api/v1/issues/issues/bulk/status', { method: 'POST', body: JSON.stringify(data) }),

  /** POST /api/v1/issues/issues/bulk/assign */
  bulkAssign: (data: BulkAssignment) =>
    request<Record<string, unknown>>('/api/v1/issues/issues/bulk/assign', { method: 'POST', body: JSON.stringify(data) }),

  /** GET /api/v1/issues/issues/statistics/summary */
  statistics: (params: { project_id?: string; wave_id?: string; days?: number } = {}) =>
    request<IssueStatistics>(`/api/v1/issues/issues/statistics/summary${qs(params)}`),
};

// ═══════════════════════════════════════════════════════════════════════════
// DECISIONS API (Governance module)
// ═══════════════════════════════════════════════════════════════════════════

import type { DecisionCreate, DecisionResponse, DecisionApproval } from './project-types';

export const decisionsApi = {
  /** POST /api/v1/decisions/decisions — create a new decision */
  create: (data: DecisionCreate) =>
    request<DecisionResponse>('/api/v1/decisions/decisions', { method: 'POST', body: JSON.stringify(data) }),

  /** GET /api/v1/decisions/decisions — list decisions with filters */
  list: (params: {
    project_id?: string;
    status?: string;
    decision_type?: string;
    impact?: string;
    proposed_by?: string;
    page?: number;
    page_size?: number;
  } = {}) => request<PaginatedProjectResponse<DecisionResponse>>(`/api/v1/decisions/decisions${qs(params)}`),

  /** GET /api/v1/decisions/decisions/{id} */
  get: (id: string) =>
    request<DecisionResponse>(`/api/v1/decisions/decisions/${id}`),

  /** POST /api/v1/decisions/decisions/{id}/submit — submit for approval */
  submitForApproval: (id: string, submittedBy: string) =>
    request<DecisionResponse>(`/api/v1/decisions/decisions/${id}/submit?submitted_by=${encodeURIComponent(submittedBy)}`, { method: 'POST' }),

  /** POST /api/v1/decisions/decisions/{id}/approve — approve or reject */
  approve: (id: string, data: DecisionApproval) =>
    request<DecisionResponse>(`/api/v1/decisions/decisions/${id}/approve`, { method: 'POST', body: JSON.stringify(data) }),

  /** POST /api/v1/decisions/decisions/{id}/implement — mark as implemented */
  implement: (id: string, implementedBy: string) =>
    request<DecisionResponse>(`/api/v1/decisions/decisions/${id}/implement?implemented_by=${encodeURIComponent(implementedBy)}`, { method: 'POST' }),

  /** DELETE /api/v1/projects/{id} — actually delete the project (Super User) */
  deleteProject: (projectId: string) =>
    request<void>(`/api/v1/projects/${projectId}`, { method: 'DELETE' }),
};
