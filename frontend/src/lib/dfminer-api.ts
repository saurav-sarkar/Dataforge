// ============================================================================
// DFMiner — API Client
// Uses the same request<T>() pattern as project-api.ts
// Base path: /api/dfminer (proxied via Vite + Nginx)
// ============================================================================

import type {
  ConnectionCreate,
  ConnectionUpdate,
  ConnectionResponse,
  ConnectionTestResponse,
  ConnectionFromConfig,
  OracleConfigSummary,
  MFASetupResponse,
  MFAVerifyResponse,
  QueryExecuteRequest,
  QueryExecuteResponse,
  QueryStatusResponse,
  QueryHistoryListResponse,
  QueryHistoryDetail,
  SavedQueryCreate,
  SavedQueryUpdate,
  SavedQueryResponse,
  BIPSetupRequest,
  BIPSetupResponse,
  BIPSetupStatusResponse,
  AuditLogListResponse,
  AuditLogStats,
  SchemaTablesResponse,
  SchemaColumnsResponse,
  SchemaIndexResponse,
  SchemaPackagesResponse,
  AutocompleteResponse,
  SendToDASMRequest,
  SendToDASMResponse,
  SaveAsRefTableRequest,
  SaveAsRefTableResponse,
  GenerateSQLRequest,
  GenerateSQLResponse,
  FixSQLRequest,
  FixSQLResponse,
  DASMProjectSummary,
  AdminDashboardResponse,
  QueryAnalytics,
  ConnectionHealthOverview,
  RateLimitStatus,
  TableAccessRuleCreate,
  TableAccessRuleUpdate,
  TableAccessRuleResponse,
  TableAccessRuleListResponse,
  DataMaskingRuleCreate,
  DataMaskingRuleUpdate,
  DataMaskingRuleResponse,
  DataMaskingRuleListResponse,
  AIQueryHistoryListResponse,
  AIFeedbackItem,
  AIFeedbackSubmit,
  AIFeedbackStats,
  AITrainingCorpusItem,
  AITrainingStats,
  AIValidationResult,
  AIStructuredExplainResponse,
  AISuggestResponse,
  AITrainingTaskResponse,
  GitConfigCreate,
  GitConfigUpdate,
  GitConfigResponse,
  GitTestResponse,
  GitCommitRequest,
  GitCommitResponse,
  GitFileListResponse,
  GitFileContentResponse,
  GitHistoryResponse,
  GitPullResponse,
  PGPKeyUpload,
  PGPKeyGenerate,
  PGPKeyResponse,
  PGPKeyGenerateResponse,
  PGPKeyListResponse,
  SchemaBrowseTablesResponse,
  SchemaBrowseColumnsResponse,
  SaveAsSourceTableRequest,
  SaveAsSourceTableResponse,
  TrainingTaskStatusResponse,
  FileImportResponse,
  FileImportListResponse,
  FileImportPreviewResponse,
  CreateRefTableFromFileRequest,
  CreateSourceTableFromFileRequest,
} from './dfminer-types'

// ─── Base API Helper ────────────────────────────────────────────────────────

const API_BASE = import.meta.env.VITE_API_URL ?? ''
const TOKEN_KEY = 'df_access_token'

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem(TOKEN_KEY) ?? ''
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${path}`
  const res = await fetch(url, {
    ...options,
    headers: { ...getAuthHeaders(), ...((options.headers as Record<string, string>) ?? {}) },
  })

  if (!res.ok) {
    // Try JSON first, then fall back to text (Nginx HTML 502 pages)
    let message: string
    const text = await res.text().catch(() => '')
    try {
      const errorBody = JSON.parse(text)
      const raw = errorBody?.detail ?? errorBody?.message
      message = typeof raw === 'string' ? raw : raw ? JSON.stringify(raw) : ''
    } catch {
      message = ''
    }
    if (!message) {
      // Provide user-friendly fallback for common HTTP statuses
      if (res.status === 502) message = 'AI service is temporarily unavailable — please try again in a moment'
      else if (res.status === 503) message = 'Service is not reachable — please try again shortly'
      else if (res.status === 504) message = 'Request timed out — please try again'
      else if (res.status === 401) message = 'Session expired — please log in again'
      else message = `Request failed (${res.status}) — please try again`
    }
    throw new Error(message)
  }

  if (res.status === 204) return null as T
  return res.json()
}

function qs(params: Record<string, unknown>): string {
  const entries = Object.entries(params).filter(([, v]) => v != null && v !== '')
  if (!entries.length) return ''
  return '?' + new URLSearchParams(entries.map(([k, v]) => [k, String(v)])).toString()
}

// ═══════════════════════════════════════════════════════════════════════════
// CONNECTIONS
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerConnectionsApi = {
  /** List Oracle API configs from Platform DB (no secrets) */
  listOracleConfigs: () =>
    request<OracleConfigSummary[]>('/api/dfminer/connections/oracle-configs'),

  /** Create a DFMiner connection from an existing Oracle API config */
  createFromConfig: (data: ConnectionFromConfig) =>
    request<ConnectionResponse>('/api/dfminer/connections/from-config', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  list: (params: { project_id?: string; connector_type?: string; skip?: number; limit?: number } = {}) =>
    request<ConnectionResponse[]>(`/api/dfminer/connections${qs(params)}`),

  get: (id: string) =>
    request<ConnectionResponse>(`/api/dfminer/connections/${id}`),

  create: (data: ConnectionCreate) =>
    request<ConnectionResponse>('/api/dfminer/connections', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: ConnectionUpdate) =>
    request<ConnectionResponse>(`/api/dfminer/connections/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/api/dfminer/connections/${id}`, { method: 'DELETE' }),

  test: (id: string) =>
    request<ConnectionTestResponse>(`/api/dfminer/connections/${id}/test`, {
      method: 'POST',
    }),

  /** Auto-provision BIP report on the connection's Oracle pod */
  setupBip: (id: string, data: BIPSetupRequest = {}) =>
    request<BIPSetupResponse>(`/api/dfminer/connections/${id}/bip-setup`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Get current BIP setup status for a connection */
  getBipStatus: (id: string) =>
    request<BIPSetupStatusResponse>(`/api/dfminer/connections/${id}/bip-status`),

  /** Verify a manually-deployed BIP report by running SELECT 1 FROM DUAL */
  verifyBip: (id: string, reportPath?: string) =>
    request<BIPSetupResponse>(
      `/api/dfminer/connections/${id}/bip-verify${reportPath ? `?report_path=${encodeURIComponent(reportPath)}` : ''}`,
      { method: 'POST' },
    ),

  /** Setup MFA (TOTP) for a connection — returns provisioning URI for QR code */
  setupMfa: (id: string) =>
    request<MFASetupResponse>(`/api/dfminer/connections/${id}/mfa/setup`, {
      method: 'POST',
    }),

  /** Verify a TOTP code against a connection's MFA secret */
  verifyMfa: (id: string, code: string) =>
    request<MFAVerifyResponse>(`/api/dfminer/connections/${id}/mfa/verify`, {
      method: 'POST',
      body: JSON.stringify({ code }),
    }),

  /** Disable MFA for a connection */
  disableMfa: (id: string) =>
    request<{ mfa_enabled: boolean; message: string }>(`/api/dfminer/connections/${id}/mfa`, {
      method: 'DELETE',
    }),

  /** Browse tables in a connection's source system via adapter */
  browseTables: (id: string, search?: string) =>
    request<SchemaBrowseTablesResponse>(
      `/api/dfminer/connections/${id}/schema/tables${search ? qs({ search }) : ''}`,
    ),

  /** Browse columns for a specific table via adapter */
  browseColumns: (id: string, tableName: string) =>
    request<SchemaBrowseColumnsResponse>(
      `/api/dfminer/connections/${id}/schema/columns/${encodeURIComponent(tableName)}`,
    ),
}

// ═══════════════════════════════════════════════════════════════════════════
// QUERIES
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerQueriesApi = {
  /** Execute SQL (sync or async depending on background flag) */
  execute: (data: QueryExecuteRequest) =>
    request<QueryExecuteResponse>('/api/dfminer/execute', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Poll status of a background query */
  status: (queryId: string) =>
    request<QueryStatusResponse>(`/api/dfminer/execute/${queryId}/status`),

  /** Cancel a pending/running background query */
  cancel: (queryId: string) =>
    request<QueryStatusResponse>(`/api/dfminer/execute/${queryId}/cancel`, {
      method: 'POST',
    }),

  /** List query history (with optional full-text search on SQL) */
  history: (params: { connection_id?: string; search?: string; skip?: number; limit?: number } = {}) =>
    request<QueryHistoryListResponse>(`/api/dfminer/history${qs(params)}`),

  /** Get full query detail including results */
  historyDetail: (queryId: string) =>
    request<QueryHistoryDetail>(`/api/dfminer/history/${queryId}`),

  /** Server-side SQL validation (parse without executing) */
  validateServer: (data: { connection_id: string; sql: string }) =>
    request<{ valid: boolean; method: string; message?: string; error_type?: string }>('/api/dfminer/queries/validate', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
}

// ═══════════════════════════════════════════════════════════════════════════
// SAVED QUERIES
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerSavedQueriesApi = {
  list: (params: { folder?: string; connection_id?: string; include_shared?: boolean } = {}) =>
    request<SavedQueryResponse[]>(`/api/dfminer/saved-queries${qs(params)}`),

  get: (id: string) =>
    request<SavedQueryResponse>(`/api/dfminer/saved-queries/${id}`),

  create: (data: SavedQueryCreate) =>
    request<SavedQueryResponse>('/api/dfminer/saved-queries', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: SavedQueryUpdate) =>
    request<SavedQueryResponse>(`/api/dfminer/saved-queries/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/api/dfminer/saved-queries/${id}`, { method: 'DELETE' }),
}

// ═══════════════════════════════════════════════════════════════════════════
// SCHEMA BROWSER
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerSchemaApi = {
  /** List tables (and optionally views) from connected Oracle pod */
  tables: (connectionId: string, params: { search?: string; include_views?: boolean } = {}) =>
    request<SchemaTablesResponse>(`/api/dfminer/schema/${connectionId}/tables${qs(params)}`),

  /** List columns for a specific table */
  columns: (connectionId: string, tableName: string) =>
    request<SchemaColumnsResponse>(`/api/dfminer/schema/${connectionId}/tables/${tableName}/columns`),

  /** List indexes for a specific table */
  indexes: (connectionId: string, tableName: string) =>
    request<SchemaIndexResponse>(`/api/dfminer/schema/${connectionId}/tables/${tableName}/indexes`),

  /** List packages, procedures, and functions */
  packages: (connectionId: string, params: { search?: string } = {}) =>
    request<SchemaPackagesResponse>(`/api/dfminer/schema/${connectionId}/packages${qs(params)}`),

  /** Get autocomplete suggestions */
  autocomplete: (connectionId: string, params: { q?: string; table?: string } = {}) =>
    request<AutocompleteResponse>(`/api/dfminer/schema/${connectionId}/autocomplete${qs(params)}`),

  /** Force refresh schema cache */
  refresh: (connectionId: string) =>
    request<SchemaTablesResponse>(`/api/dfminer/schema/${connectionId}/refresh`, {
      method: 'POST',
    }),
}

// ═══════════════════════════════════════════════════════════════════════════
// AUDIT
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerAuditApi = {
  list: (params: {
    action?: string
    resource_type?: string
    connection_id?: string
    skip?: number
    limit?: number
  } = {}) =>
    request<AuditLogListResponse>(`/api/dfminer/audit${qs(params)}`),

  stats: () =>
    request<AuditLogStats>('/api/dfminer/audit/stats'),
}

// ═══════════════════════════════════════════════════════════════════════════
// EXPORT (Send to DASM)
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerExportApi = {
  /** Save query results as a reference table in Client Data DB (primary export) */
  saveAsRefTable: (data: SaveAsRefTableRequest) =>
    request<SaveAsRefTableResponse>('/api/dfminer/export/to-reference-table', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Save query results as a source table in Client Data DB */
  saveAsSourceTable: (data: SaveAsSourceTableRequest) =>
    request<SaveAsSourceTableResponse>('/api/dfminer/export/to-source-table', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Send query results to DASM as a file via MinIO (optional) */
  sendToDasm: (data: SendToDASMRequest) =>
    request<SendToDASMResponse>('/api/dfminer/export/to-dasm', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
}

// ═══════════════════════════════════════════════════════════════════════════
// AI SQL
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerAiApi = {
  /** Generate SQL from natural language prompt */
  generateSql: (data: GenerateSQLRequest) =>
    request<GenerateSQLResponse>('/api/dfminer/ai/generate-sql', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Get AI suggestion to fix a failed SQL query */
  fixSql: (data: FixSQLRequest) =>
    request<FixSQLResponse>('/api/dfminer/ai/fix-sql', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Validate SQL against schema metadata */
  validateSql: (data: { sql: string; connection_id: string }) =>
    request<AIValidationResult>('/api/dfminer/ai/validate-sql', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Structured SQL explanation (parsing + LLM) */
  explain: (data: { sql: string; connection_id: string }) =>
    request<AIStructuredExplainResponse>('/api/dfminer/ai/explain', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Follow-up query suggestions */
  suggest: (data: { sql: string; connection_id: string; question?: string }) =>
    request<AISuggestResponse>('/api/dfminer/ai/suggest', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** AI query history */
  queryHistory: (params?: { connection_id?: string; skip?: number; limit?: number }) => {
    const qs = new URLSearchParams()
    if (params?.connection_id) qs.set('connection_id', params.connection_id)
    if (params?.skip) qs.set('skip', String(params.skip))
    if (params?.limit) qs.set('limit', String(params.limit))
    const q = qs.toString()
    return request<AIQueryHistoryListResponse>(`/api/dfminer/ai/queries${q ? `?${q}` : ''}`)
  },

  /** Submit feedback on AI query */
  submitFeedback: (data: AIFeedbackSubmit) =>
    request<AIFeedbackItem>('/api/dfminer/ai/feedback', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Get feedback for a query */
  listFeedback: (queryId: string) =>
    request<AIFeedbackItem[]>(`/api/dfminer/ai/feedback/${queryId}`),

  /** Get feedback stats */
  feedbackStats: (connectionId?: string) => {
    const qs = connectionId ? `?connection_id=${connectionId}` : ''
    return request<AIFeedbackStats>(`/api/dfminer/ai/feedback-stats${qs}`)
  },

  /** List training corpus */
  trainingCorpus: (params?: { doc_type?: string; is_approved?: boolean; skip?: number; limit?: number }) => {
    const qs = new URLSearchParams()
    if (params?.doc_type) qs.set('doc_type', params.doc_type)
    if (params?.is_approved !== undefined) qs.set('is_approved', String(params.is_approved))
    if (params?.skip) qs.set('skip', String(params.skip))
    if (params?.limit) qs.set('limit', String(params.limit))
    const q = qs.toString()
    return request<AITrainingCorpusItem[]>(`/api/dfminer/ai/training-corpus${q ? `?${q}` : ''}`)
  },

  /** Approve training docs */
  approveCorpus: (docIds: string[]) =>
    request<{ approved_count: number }>('/api/dfminer/ai/training-corpus/approve', {
      method: 'POST',
      body: JSON.stringify({ doc_ids: docIds }),
    }),

  /** Get training stats */
  trainingStats: () =>
    request<AITrainingStats>('/api/dfminer/ai/training/stats'),

  /** Trigger async training tasks */
  trainSchema: (connectionId: string) =>
    request<AITrainingTaskResponse>('/api/dfminer/ai/train/schema', {
      method: 'POST',
      body: JSON.stringify({ connection_id: connectionId }),
    }),

  trainSavedQueries: (connectionId?: string) =>
    request<AITrainingTaskResponse>('/api/dfminer/ai/train/saved-queries', {
      method: 'POST',
      body: JSON.stringify({ connection_id: connectionId }),
    }),

  trainHistory: (connectionId?: string, minRating?: number) =>
    request<AITrainingTaskResponse>('/api/dfminer/ai/train/history', {
      method: 'POST',
      body: JSON.stringify({ connection_id: connectionId, min_rating: minRating ?? 1 }),
    }),

  reembedAll: () =>
    request<AITrainingTaskResponse>('/api/dfminer/ai/train/reembed', {
      method: 'POST',
    }),

  /** Trigger Vanna RAG training */
  trainVanna: (connectionId?: string) =>
    request<AITrainingTaskResponse>('/api/dfminer/ai/train/vanna', {
      method: 'POST',
      body: JSON.stringify({ connection_id: connectionId }),
    }),

  /** Poll training task status */
  trainingTaskStatus: (taskId: string) =>
    request<TrainingTaskStatusResponse>(`/api/dfminer/ai/train/${taskId}/status`),
}

// ═══════════════════════════════════════════════════════════════════════════
// PROJECTS (read-only from DASM)
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerProjectsApi = {
  /** List active DASM projects */
  list: () =>
    request<DASMProjectSummary[]>('/api/dfminer/projects'),
}

// ═══════════════════════════════════════════════════════════════════════════
// ADMIN DASHBOARD
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerAdminApi = {
  /** Full admin dashboard (analytics + health + rate limits) */
  dashboard: (days = 7) =>
    request<AdminDashboardResponse>(`/api/dfminer/admin/dashboard${qs({ days })}`),

  /** Query analytics only */
  queryAnalytics: (days = 7) =>
    request<QueryAnalytics>(`/api/dfminer/admin/query-analytics${qs({ days })}`),

  /** Connection health overview */
  connectionHealth: () =>
    request<ConnectionHealthOverview>('/api/dfminer/admin/connection-health'),

  /** Rate limit status */
  rateLimitStatus: () =>
    request<RateLimitStatus>('/api/dfminer/admin/rate-limit-status'),
}

// ═══════════════════════════════════════════════════════════════════════════
// TABLE ACCESS RULES
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerTableAccessApi = {
  list: (params: { connection_id?: string; list_type?: string; skip?: number; limit?: number } = {}) =>
    request<TableAccessRuleListResponse>(`/api/dfminer/admin/table-access${qs(params)}`),

  create: (data: TableAccessRuleCreate) =>
    request<TableAccessRuleResponse>('/api/dfminer/admin/table-access', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: TableAccessRuleUpdate) =>
    request<TableAccessRuleResponse>(`/api/dfminer/admin/table-access/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/api/dfminer/admin/table-access/${id}`, { method: 'DELETE' }),
}

// ═══════════════════════════════════════════════════════════════════════════
// DATA MASKING RULES
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerDataMaskingApi = {
  list: (params: { connection_id?: string; skip?: number; limit?: number } = {}) =>
    request<DataMaskingRuleListResponse>(`/api/dfminer/admin/data-masking${qs(params)}`),

  create: (data: DataMaskingRuleCreate) =>
    request<DataMaskingRuleResponse>('/api/dfminer/admin/data-masking', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: DataMaskingRuleUpdate) =>
    request<DataMaskingRuleResponse>(`/api/dfminer/admin/data-masking/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/api/dfminer/admin/data-masking/${id}`, { method: 'DELETE' }),
}

// ═══════════════════════════════════════════════════════════════════════════
// GIT INTEGRATION
// ═══════════════════════════════════════════════════════════════════════════

// ═══════════════════════════════════════════════════════════════════════════
// PGP KEY MANAGEMENT
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerPgpApi = {
  listKeys: () =>
    request<PGPKeyListResponse>('/api/dfminer/pgp/keys'),

  uploadKey: (data: PGPKeyUpload) =>
    request<PGPKeyResponse>('/api/dfminer/pgp/keys', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  generateKey: (data: PGPKeyGenerate) =>
    request<PGPKeyGenerateResponse>('/api/dfminer/pgp/keys/generate', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  deleteKey: (id: string) =>
    request<void>(`/api/dfminer/pgp/keys/${id}`, { method: 'DELETE' }),

  setDefault: (id: string) =>
    request<PGPKeyResponse>(`/api/dfminer/pgp/keys/${id}/default`, {
      method: 'PATCH',
    }),
}

// ═══════════════════════════════════════════════════════════════════════════
// GIT INTEGRATION
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerGitApi = {
  getConfig: () =>
    request<GitConfigResponse>('/api/dfminer/git/config'),

  createConfig: (data: GitConfigCreate) =>
    request<GitConfigResponse>('/api/dfminer/git/config', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateConfig: (data: GitConfigUpdate) =>
    request<GitConfigResponse>('/api/dfminer/git/config', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  deleteConfig: () =>
    request<void>('/api/dfminer/git/config', { method: 'DELETE' }),

  test: () =>
    request<GitTestResponse>('/api/dfminer/git/test', { method: 'POST' }),

  commit: (data: GitCommitRequest) =>
    request<GitCommitResponse>('/api/dfminer/git/commit', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  listFiles: () =>
    request<GitFileListResponse>('/api/dfminer/git/files'),

  getFile: (filepath: string) =>
    request<GitFileContentResponse>(`/api/dfminer/git/files/${filepath}`),

  history: (params: { filepath?: string; limit?: number } = {}) =>
    request<GitHistoryResponse>(`/api/dfminer/git/history${qs(params)}`),

  pull: () =>
    request<GitPullResponse>('/api/dfminer/git/pull', { method: 'POST' }),
}

// ═══════════════════════════════════════════════════════════════════════════
// SOURCE CONNECTORS — Multi-Source Support
// ═══════════════════════════════════════════════════════════════════════════

import type {
  SourceConnectorCreate,
  SourceConnectorUpdate,
  SourceConnectorResponse,
  SourceConnectorListResponse,
  ConnectionTestResponse as SourceConnectionTestResponse,
  ConnectorTypeInfo,
  SchemaTablesResponse as SourceSchemaTablesResponse,
  SchemaColumnsResponse as SourceSchemaColumnsResponse,
  ExtractToSourceTableRequest,
  ExtractToSourceTableResponse,
  ExtractionJobResponse,
  ExtractionJobListResponse,
  ExtractionPreviewRequest,
  ExtractionPreviewResponse,
  ExportToSourceTableRequest,
  ExportToSourceTableResponse,
  SeedPackCreate,
  SeedPackUpdate,
  SeedPackResponse,
  SeedPackListResponse,
} from './dfminer-source-types'

export const dfminerSourceConnectorsApi = {
  types: () =>
    request<ConnectorTypeInfo[]>('/api/dfminer/source-connectors/types'),

  list: (params: { project_id?: string; connector_type?: string; is_active?: boolean; skip?: number; limit?: number } = {}) =>
    request<SourceConnectorListResponse>(`/api/dfminer/source-connectors${qs(params)}`),

  get: (id: string) =>
    request<SourceConnectorResponse>(`/api/dfminer/source-connectors/${id}`),

  create: (data: SourceConnectorCreate) =>
    request<SourceConnectorResponse>('/api/dfminer/source-connectors', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: SourceConnectorUpdate) =>
    request<SourceConnectorResponse>(`/api/dfminer/source-connectors/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<null>(`/api/dfminer/source-connectors/${id}`, { method: 'DELETE' }),

  test: (id: string) =>
    request<SourceConnectionTestResponse>(`/api/dfminer/source-connectors/${id}/test`, {
      method: 'POST',
    }),

  schemaTables: (id: string, params: { search?: string } = {}) =>
    request<SourceSchemaTablesResponse>(`/api/dfminer/source-connectors/${id}/schema/tables${qs(params)}`),

  schemaColumns: (id: string, tableName: string) =>
    request<SourceSchemaColumnsResponse>(`/api/dfminer/source-connectors/${id}/schema/columns/${tableName}`),
}

// ═══════════════════════════════════════════════════════════════════════════
// SOURCE EXTRACTION
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerExtractionApi = {
  extractToSourceTable: (data: ExtractToSourceTableRequest) =>
    request<ExtractToSourceTableResponse>('/api/dfminer/extract/to-source-table', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  jobStatus: (jobId: string) =>
    request<ExtractionJobResponse>(`/api/dfminer/extract/${jobId}/status`),

  cancelJob: (jobId: string) =>
    request<{ success: boolean; message: string }>(`/api/dfminer/extract/${jobId}/cancel`, {
      method: 'POST',
    }),

  listJobs: (params: { project_id?: string; connector_id?: string; status?: string; skip?: number; limit?: number } = {}) =>
    request<ExtractionJobListResponse>(`/api/dfminer/extract/jobs${qs(params)}`),

  preview: (data: ExtractionPreviewRequest) =>
    request<ExtractionPreviewResponse>('/api/dfminer/extract/preview', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  exportToSourceTable: (data: ExportToSourceTableRequest) =>
    request<ExportToSourceTableResponse>('/api/dfminer/export/to-source-table', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
}

// ═══════════════════════════════════════════════════════════════════════════
// SEED PACKS
// ═══════════════════════════════════════════════════════════════════════════

export const dfminerSeedPacksApi = {
  list: (params: { connector_type?: string; entity_code?: string; domain?: string; category?: string; erp_system_id?: string; skip?: number; limit?: number } = {}) =>
    request<SeedPackListResponse>(`/api/dfminer/seed-packs${qs(params)}`),

  bySystem: (connectorType: string, params: { domain?: string; category?: string } = {}) =>
    request<SeedPackResponse[]>(`/api/dfminer/seed-packs/by-system/${connectorType}${qs(params)}`),

  create: (data: SeedPackCreate) =>
    request<SeedPackResponse>('/api/dfminer/seed-packs', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: SeedPackUpdate) =>
    request<SeedPackResponse>(`/api/dfminer/seed-packs/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<null>(`/api/dfminer/seed-packs/${id}`, { method: 'DELETE' }),
}

// ═══════════════════════════════════════════════════════════════════════════
// FILE IMPORTS
// ═══════════════════════════════════════════════════════════════════════════

/** Multipart upload (no Content-Type — browser sets boundary). */
async function uploadMultipart<T>(path: string, formData: FormData): Promise<T> {
  const url = `${API_BASE}${path}`
  const token = localStorage.getItem(TOKEN_KEY) ?? ''
  const headers: Record<string, string> = {}
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(url, { method: 'POST', headers, body: formData })
  if (!res.ok) {
    let message = ''
    const text = await res.text().catch(() => '')
    try {
      const body = JSON.parse(text)
      const raw = body?.detail ?? body?.message
      message = typeof raw === 'string' ? raw : raw ? JSON.stringify(raw) : ''
    } catch { /* */ }
    if (!message) message = `Upload failed (${res.status})`
    throw new Error(message)
  }
  return res.json()
}

export const dfminerFileImportsApi = {
  upload: (data: { file: File; sheet_name?: string; display_name?: string; description?: string; save_to_minio?: boolean }) => {
    const fd = new FormData()
    fd.append('file', data.file)
    if (data.sheet_name) fd.append('sheet_name', data.sheet_name)
    if (data.display_name) fd.append('display_name', data.display_name)
    if (data.description) fd.append('description', data.description)
    if (data.save_to_minio) fd.append('save_to_minio', 'true')
    return uploadMultipart<FileImportResponse>('/api/dfminer/file-imports', fd)
  },

  list: (params: { status?: string; skip?: number; limit?: number } = {}) =>
    request<FileImportListResponse>(`/api/dfminer/file-imports${qs(params)}`),

  get: (id: string) =>
    request<FileImportResponse>(`/api/dfminer/file-imports/${id}`),

  preview: (id: string, rows = 100) =>
    request<FileImportPreviewResponse>(`/api/dfminer/file-imports/${id}/preview${qs({ rows })}`),

  delete: (id: string) =>
    request<null>(`/api/dfminer/file-imports/${id}`, { method: 'DELETE' }),

  toRefTable: (importId: string, data: CreateRefTableFromFileRequest) =>
    request<SaveAsRefTableResponse>(`/api/dfminer/file-imports/${importId}/to-reference-table`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  toSourceTable: (importId: string, data: CreateSourceTableFromFileRequest) =>
    request<SaveAsSourceTableResponse>(`/api/dfminer/file-imports/${importId}/to-source-table`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
}
