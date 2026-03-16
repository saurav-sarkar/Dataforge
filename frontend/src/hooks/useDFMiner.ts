// ============================================================================
// DFMiner — React Query Hooks
// ============================================================================

import { useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { dfminerConnectionsApi, dfminerQueriesApi, dfminerAuditApi, dfminerSavedQueriesApi, dfminerSchemaApi, dfminerExportApi, dfminerProjectsApi, dfminerAiApi, dfminerAdminApi, dfminerTableAccessApi, dfminerDataMaskingApi, dfminerGitApi, dfminerPgpApi, dfminerSourceConnectorsApi, dfminerExtractionApi, dfminerSeedPacksApi, dfminerFileImportsApi } from '@/lib/dfminer-api'
import type {
  ConnectionCreate,
  ConnectionUpdate,
  ConnectionFromConfig,
  QueryExecuteRequest,
  BIPSetupRequest,
  SavedQueryCreate,
  SavedQueryUpdate,
  SendToDASMRequest,
  SaveAsRefTableRequest,
  SaveAsSourceTableRequest,
  GenerateSQLRequest,
  FixSQLRequest,
  TableAccessRuleCreate,
  TableAccessRuleUpdate,
  DataMaskingRuleCreate,
  DataMaskingRuleUpdate,
  AIFeedbackSubmit,
  GitConfigCreate,
  GitConfigUpdate,
  GitCommitRequest,
  PGPKeyUpload,
  PGPKeyGenerate,
} from '@/lib/dfminer-types'

// ─── Query Keys ──────────────────────────────────────────────────────────────

export const dfminerKeys = {
  connections: ['dfminer', 'connections'] as const,
  connection: (id: string) => ['dfminer', 'connections', id] as const,
  oracleConfigs: ['dfminer', 'oracleConfigs'] as const,
  history: ['dfminer', 'history'] as const,
  savedQueries: ['dfminer', 'savedQueries'] as const,
  schema: (connId: string) => ['dfminer', 'schema', connId] as const,
  schemaColumns: (connId: string, table: string) => ['dfminer', 'schema', connId, 'columns', table] as const,
  schemaIndexes: (connId: string, table: string) => ['dfminer', 'schema', connId, 'indexes', table] as const,
  schemaPackages: (connId: string) => ['dfminer', 'schema', connId, 'packages'] as const,
  audit: ['dfminer', 'audit'] as const,
  auditStats: ['dfminer', 'audit', 'stats'] as const,
  projects: ['dfminer', 'projects'] as const,
  adminDashboard: ['dfminer', 'admin', 'dashboard'] as const,
  tableAccessRules: ['dfminer', 'admin', 'tableAccess'] as const,
  dataMaskingRules: ['dfminer', 'admin', 'dataMasking'] as const,
  aiQueryHistory: ['dfminer', 'ai', 'queryHistory'] as const,
  aiFeedbackStats: ['dfminer', 'ai', 'feedbackStats'] as const,
  aiTrainingCorpus: ['dfminer', 'ai', 'trainingCorpus'] as const,
  aiTrainingStats: ['dfminer', 'ai', 'trainingStats'] as const,
  gitConfig: ['dfminer', 'git', 'config'] as const,
  gitFiles: ['dfminer', 'git', 'files'] as const,
  gitHistory: ['dfminer', 'git', 'history'] as const,
  pgpKeys: ['dfminer', 'pgp', 'keys'] as const,
  // Schema browse (adapter-based, for non-Oracle connections)
  schemaBrowseTables: (connId: string) => ['dfminer', 'schemaBrowse', connId, 'tables'] as const,
  schemaBrowseColumns: (connId: string, table: string) => ['dfminer', 'schemaBrowse', connId, 'columns', table] as const,
  // Multi-source
  sourceConnectors: ['dfminer', 'sourceConnectors'] as const,
  sourceConnector: (id: string) => ['dfminer', 'sourceConnectors', id] as const,
  connectorTypes: ['dfminer', 'connectorTypes'] as const,
  extractionJobs: ['dfminer', 'extractionJobs'] as const,
  extractionJob: (id: string) => ['dfminer', 'extractionJobs', id] as const,
  seedPacks: ['dfminer', 'seedPacks'] as const,
  seedPacksBySystem: (type: string) => ['dfminer', 'seedPacks', type] as const,
  fileImports: ['dfminer', 'fileImports'] as const,
  fileImport: (id: string) => ['dfminer', 'fileImports', id] as const,
}

// ─── Connection Hooks ────────────────────────────────────────────────────────

export function useDFMinerConnections(projectId?: string) {
  return useQuery({
    queryKey: [...dfminerKeys.connections, projectId],
    queryFn: () => dfminerConnectionsApi.list({ project_id: projectId }),
    staleTime: 30_000,
  })
}

export function useDFMinerOracleConfigs() {
  return useQuery({
    queryKey: dfminerKeys.oracleConfigs,
    queryFn: () => dfminerConnectionsApi.listOracleConfigs(),
    staleTime: 60_000,
  })
}

export function useCreateDFMinerConnectionFromConfig() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: ConnectionFromConfig) => dfminerConnectionsApi.createFromConfig(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.connections })
    },
  })
}

export function useCreateDFMinerConnection() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: ConnectionCreate) => dfminerConnectionsApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.connections })
    },
  })
}

export function useUpdateDFMinerConnection() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: ConnectionUpdate }) =>
      dfminerConnectionsApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.connections })
    },
  })
}

export function useDeleteDFMinerConnection() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerConnectionsApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.connections })
    },
  })
}

export function useTestDFMinerConnection() {
  return useMutation({
    mutationFn: (id: string) => dfminerConnectionsApi.test(id),
  })
}

// ─── MFA Hooks ──────────────────────────────────────────────────────────────

export function useSetupMFA() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerConnectionsApi.setupMfa(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.connections })
    },
  })
}

export function useVerifyMFA() {
  return useMutation({
    mutationFn: ({ id, code }: { id: string; code: string }) =>
      dfminerConnectionsApi.verifyMfa(id, code),
  })
}

export function useDisableMFA() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerConnectionsApi.disableMfa(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.connections })
    },
  })
}

// ─── Query Hooks ─────────────────────────────────────────────────────────────

export function useExecuteDFMinerQuery() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: QueryExecuteRequest) => dfminerQueriesApi.execute(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.history })
    },
  })
}

/** Poll a background query's status until it reaches a terminal state */
export function useDFMinerQueryStatus(queryId: string | null) {
  return useQuery({
    queryKey: ['dfminer', 'queryStatus', queryId],
    queryFn: () => dfminerQueriesApi.status(queryId!),
    enabled: !!queryId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      if (status === 'completed' || status === 'failed' || status === 'cancelled') {
        return false // Stop polling
      }
      return 1500 // Poll every 1.5s while pending/running
    },
    staleTime: 0, // Always refetch
  })
}

export function useCancelDFMinerQuery() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (queryId: string) => dfminerQueriesApi.cancel(queryId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.history })
    },
  })
}

export function useServerValidateSQL() {
  return useMutation({
    mutationFn: (data: { connection_id: string; sql: string }) =>
      dfminerQueriesApi.validateServer(data),
  })
}

export function useDFMinerHistory(params: { connection_id?: string; search?: string; skip?: number; limit?: number } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.history, params],
    queryFn: () => dfminerQueriesApi.history(params),
    staleTime: 10_000,
  })
}

export function useDFMinerQueryDetail(queryId: string | null) {
  return useQuery({
    queryKey: ['dfminer', 'queryDetail', queryId],
    queryFn: () => dfminerQueriesApi.historyDetail(queryId!),
    enabled: !!queryId,
    staleTime: 30_000,
  })
}

// ─── Saved Query Hooks ──────────────────────────────────────────────────────

export function useDFMinerSavedQueries(params: { folder?: string; connection_id?: string; include_shared?: boolean } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.savedQueries, params],
    queryFn: () => dfminerSavedQueriesApi.list(params),
    staleTime: 30_000,
  })
}

export function useCreateDFMinerSavedQuery() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: SavedQueryCreate) => dfminerSavedQueriesApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.savedQueries })
    },
  })
}

export function useUpdateDFMinerSavedQuery() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: SavedQueryUpdate }) =>
      dfminerSavedQueriesApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.savedQueries })
    },
  })
}

export function useDeleteDFMinerSavedQuery() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerSavedQueriesApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.savedQueries })
    },
  })
}

// ─── Schema Browser Hooks ──────────────────────────────────────────────────

export function useDFMinerSchemaTables(connectionId: string | undefined, params: { search?: string; include_views?: boolean } = {}, options: { enabled?: boolean } = {}) {
  const enabled = options.enabled !== undefined ? (!!connectionId && options.enabled) : !!connectionId
  return useQuery({
    queryKey: [...dfminerKeys.schema(connectionId || ''), params],
    queryFn: () => dfminerSchemaApi.tables(connectionId!, params),
    enabled,
    staleTime: 5 * 60_000, // 5 min — backend has its own 30-min cache
  })
}

export function useDFMinerSchemaColumns(connectionId: string | undefined, tableName: string | undefined) {
  return useQuery({
    queryKey: dfminerKeys.schemaColumns(connectionId || '', tableName || ''),
    queryFn: () => dfminerSchemaApi.columns(connectionId!, tableName!),
    enabled: !!connectionId && !!tableName,
    staleTime: 10 * 60_000, // 10 min
  })
}

export function useRefreshDFMinerSchema() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (connectionId: string) => dfminerSchemaApi.refresh(connectionId),
    onSuccess: (_data, connectionId) => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.schema(connectionId) })
    },
  })
}

export function useDFMinerSchemaIndexes(connectionId: string | undefined, tableName: string | undefined) {
  return useQuery({
    queryKey: dfminerKeys.schemaIndexes(connectionId || '', tableName || ''),
    queryFn: () => dfminerSchemaApi.indexes(connectionId!, tableName!),
    enabled: !!connectionId && !!tableName,
    staleTime: 10 * 60_000, // 10 min
  })
}

export function useDFMinerSchemaPackages(connectionId: string | undefined, options: { enabled?: boolean } = {}) {
  const enabled = options.enabled !== undefined ? (!!connectionId && options.enabled) : !!connectionId
  return useQuery({
    queryKey: dfminerKeys.schemaPackages(connectionId || ''),
    queryFn: () => dfminerSchemaApi.packages(connectionId!),
    enabled,
    staleTime: 10 * 60_000, // 10 min
  })
}

// ─── BIP Setup Hooks ────────────────────────────────────────────────────────

export function useSetupDFMinerBip() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data?: BIPSetupRequest }) =>
      dfminerConnectionsApi.setupBip(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.connections })
    },
  })
}

export function useVerifyDFMinerBip() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, reportPath }: { id: string; reportPath?: string }) =>
      dfminerConnectionsApi.verifyBip(id, reportPath),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.connections })
    },
  })
}

export function useDFMinerBipStatus(connectionId: string | undefined) {
  return useQuery({
    queryKey: ['dfminer', 'bip-status', connectionId],
    queryFn: () => dfminerConnectionsApi.getBipStatus(connectionId!),
    enabled: !!connectionId,
    staleTime: 30_000,
  })
}

// ─── Health Hooks ───────────────────────────────────────────────────────────

export function useDFMinerHealth(enabled = true) {
  const apiBase = typeof window !== 'undefined' ? (import.meta.env.VITE_API_URL ?? '') : ''
  return useQuery({
    queryKey: ['dfminer', 'health'],
    queryFn: async () => {
      const token = localStorage.getItem('df_access_token') ?? ''
      const res = await fetch(`${apiBase}/api/dfminer/health`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!res.ok) throw new Error('Health check failed')
      return res.json() as Promise<{ status: string; service: string; version: string }>
    },
    enabled,
    staleTime: 30_000,
    refetchInterval: 60_000,
    retry: false,
  })
}

// ─── Export Hooks ────────────────────────────────────────────────────────

/** Primary export: Save as reference table in Client Data DB */
export function useSaveAsRefTable() {
  return useMutation({
    mutationFn: (data: SaveAsRefTableRequest) => dfminerExportApi.saveAsRefTable(data),
  })
}

/** Optional export: Send to DASM via MinIO */
export function useSendToDASM() {
  return useMutation({
    mutationFn: (data: SendToDASMRequest) => dfminerExportApi.sendToDasm(data),
  })
}

/** Save query results as a source table in Client Data DB */
export function useSaveAsSourceTable() {
  return useMutation({
    mutationFn: (data: SaveAsSourceTableRequest) => dfminerExportApi.saveAsSourceTable(data),
  })
}

// ─── Schema Browse Hooks (adapter-based, for non-Oracle connections) ─────

export function useBrowseSchemaTables(connectionId: string | null, search?: string) {
  return useQuery({
    queryKey: [...dfminerKeys.schemaBrowseTables(connectionId || ''), search],
    queryFn: () => dfminerConnectionsApi.browseTables(connectionId!, search),
    enabled: !!connectionId,
    staleTime: 5 * 60 * 1000, // 5 min cache
  })
}

export function useBrowseSchemaColumns(connectionId: string | null, tableName: string | null) {
  return useQuery({
    queryKey: dfminerKeys.schemaBrowseColumns(connectionId || '', tableName || ''),
    queryFn: () => dfminerConnectionsApi.browseColumns(connectionId!, tableName!),
    enabled: !!connectionId && !!tableName,
    staleTime: 5 * 60 * 1000,
  })
}

// ─── AI SQL Hooks ────────────────────────────────────────────────────────

export function useGenerateSQL() {
  return useMutation({
    mutationFn: (data: GenerateSQLRequest) => dfminerAiApi.generateSql(data),
  })
}

export function useFixSQL() {
  return useMutation({
    mutationFn: (data: FixSQLRequest) => dfminerAiApi.fixSql(data),
  })
}

export function useValidateSQL() {
  return useMutation({
    mutationFn: (data: { sql: string; connection_id: string }) =>
      dfminerAiApi.validateSql(data),
  })
}

export function useStructuredExplain() {
  return useMutation({
    mutationFn: (data: { sql: string; connection_id: string }) =>
      dfminerAiApi.explain(data),
  })
}

export function useSuggestQueries() {
  return useMutation({
    mutationFn: (data: { sql: string; connection_id: string; question?: string }) =>
      dfminerAiApi.suggest(data),
  })
}

export function useAIQueryHistory(params?: { connection_id?: string; skip?: number; limit?: number }) {
  return useQuery({
    queryKey: [...dfminerKeys.aiQueryHistory, params],
    queryFn: () => dfminerAiApi.queryHistory(params),
    staleTime: 10_000,
  })
}

export function useSubmitAIFeedback() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: AIFeedbackSubmit) => dfminerAiApi.submitFeedback(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: dfminerKeys.aiQueryHistory })
      qc.invalidateQueries({ queryKey: dfminerKeys.aiFeedbackStats })
    },
  })
}

export function useAIFeedbackStats(connectionId?: string) {
  return useQuery({
    queryKey: [...dfminerKeys.aiFeedbackStats, connectionId],
    queryFn: () => dfminerAiApi.feedbackStats(connectionId),
    staleTime: 30_000,
  })
}

export function useAITrainingCorpus(params?: { doc_type?: string; is_approved?: boolean }) {
  return useQuery({
    queryKey: [...dfminerKeys.aiTrainingCorpus, params],
    queryFn: () => dfminerAiApi.trainingCorpus(params),
    staleTime: 30_000,
  })
}

export function useApproveTrainingCorpus() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (docIds: string[]) => dfminerAiApi.approveCorpus(docIds),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: dfminerKeys.aiTrainingCorpus })
      qc.invalidateQueries({ queryKey: dfminerKeys.aiTrainingStats })
    },
  })
}

export function useAITrainingStats() {
  return useQuery({
    queryKey: dfminerKeys.aiTrainingStats,
    queryFn: () => dfminerAiApi.trainingStats(),
    staleTime: 30_000,
  })
}

export function useTrainSchema() {
  return useMutation({
    mutationFn: (connectionId: string) => dfminerAiApi.trainSchema(connectionId),
  })
}

export function useTrainSavedQueries() {
  return useMutation({
    mutationFn: (connectionId?: string) => dfminerAiApi.trainSavedQueries(connectionId),
  })
}

export function useReembedAll() {
  return useMutation({
    mutationFn: () => dfminerAiApi.reembedAll(),
  })
}

// ─── Projects Hooks (read-only from DASM) ──────────────────────────────

export function useDASMProjects() {
  return useQuery({
    queryKey: dfminerKeys.projects,
    queryFn: () => dfminerProjectsApi.list(),
    staleTime: 60_000,
  })
}

// ─── SSE Event Stream ──────────────────────────────────────────────────────

/**
 * Hook that subscribes to DFMiner Server-Sent Events.
 * Calls onEvent when a notification arrives (e.g. background query complete).
 * Uses fetch-based SSE reader to support auth headers.
 */
export function useDFMinerEvents(
  onEvent: (event: { type: string; [key: string]: unknown }) => void,
  enabled = true,
) {
  const onEventRef = useRef(onEvent)
  onEventRef.current = onEvent

  useEffect(() => {
    if (!enabled) return

    const token = localStorage.getItem('df_access_token') ?? ''
    const apiBase = typeof window !== 'undefined' ? (import.meta.env.VITE_API_URL ?? '') : ''
    const controller = new AbortController()

    async function connect() {
      try {
        const res = await fetch(`${apiBase}/api/dfminer/events/stream`, {
          headers: token ? { Authorization: `Bearer ${token}` } : {},
          signal: controller.signal,
        })

        if (!res.ok || !res.body) return

        const reader = res.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })

          // Parse SSE messages from buffer
          const parts = buffer.split('\n\n')
          buffer = parts.pop() ?? ''

          for (const part of parts) {
            const lines = part.split('\n')
            let data = ''
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                data = line.slice(6)
              }
            }
            if (data) {
              try {
                const parsed = JSON.parse(data)
                onEventRef.current(parsed)
              } catch {
                // Ignore malformed events
              }
            }
          }
        }
      } catch {
        // Connection closed or aborted — expected on unmount
      }
    }

    connect()
    return () => controller.abort()
  }, [enabled])
}

// ─── Admin Dashboard Hooks ───────────────────────────────────────────────────

export function useDFMinerAdminDashboard(days = 7) {
  return useQuery({
    queryKey: [...dfminerKeys.adminDashboard, days],
    queryFn: () => dfminerAdminApi.dashboard(days),
    staleTime: 30_000,
  })
}

// ─── Table Access Hooks ─────────────────────────────────────────────────────

export function useDFMinerTableAccessRules(params: { connection_id?: string; list_type?: string } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.tableAccessRules, params],
    queryFn: () => dfminerTableAccessApi.list(params),
    staleTime: 30_000,
  })
}

export function useCreateTableAccessRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: TableAccessRuleCreate) => dfminerTableAccessApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.tableAccessRules })
    },
  })
}

export function useUpdateTableAccessRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: TableAccessRuleUpdate }) =>
      dfminerTableAccessApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.tableAccessRules })
    },
  })
}

export function useDeleteTableAccessRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerTableAccessApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.tableAccessRules })
    },
  })
}

// ─── Data Masking Hooks ─────────────────────────────────────────────────────

export function useDFMinerDataMaskingRules(params: { connection_id?: string } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.dataMaskingRules, params],
    queryFn: () => dfminerDataMaskingApi.list(params),
    staleTime: 30_000,
  })
}

export function useCreateDataMaskingRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: DataMaskingRuleCreate) => dfminerDataMaskingApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.dataMaskingRules })
    },
  })
}

export function useUpdateDataMaskingRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: DataMaskingRuleUpdate }) =>
      dfminerDataMaskingApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.dataMaskingRules })
    },
  })
}

export function useDeleteDataMaskingRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerDataMaskingApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.dataMaskingRules })
    },
  })
}

// ─── Audit Hooks ────────────────────────────────────────────────────────────

export function useDFMinerAuditLogs(params: {
  action?: string
  resource_type?: string
  connection_id?: string
  skip?: number
  limit?: number
} = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.audit, params],
    queryFn: () => dfminerAuditApi.list(params),
    staleTime: 10_000,
  })
}

export function useDFMinerAuditStats() {
  return useQuery({
    queryKey: dfminerKeys.auditStats,
    queryFn: () => dfminerAuditApi.stats(),
    staleTime: 30_000,
  })
}

// ─── Git Integration Hooks ──────────────────────────────────────────────────

export function useDFMinerGitConfig() {
  return useQuery({
    queryKey: dfminerKeys.gitConfig,
    queryFn: () => dfminerGitApi.getConfig(),
    retry: false, // 404 = not configured
    staleTime: 60_000,
  })
}

export function useCreateDFMinerGitConfig() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: GitConfigCreate) => dfminerGitApi.createConfig(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitConfig })
    },
  })
}

export function useUpdateDFMinerGitConfig() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: GitConfigUpdate) => dfminerGitApi.updateConfig(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitConfig })
    },
  })
}

export function useDeleteDFMinerGitConfig() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => dfminerGitApi.deleteConfig(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitConfig })
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitFiles })
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitHistory })
    },
  })
}

export function useTestDFMinerGit() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => dfminerGitApi.test(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitConfig })
    },
  })
}

export function useCommitToGit() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: GitCommitRequest) => dfminerGitApi.commit(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitFiles })
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitHistory })
    },
  })
}

export function useDFMinerGitFiles(enabled = true) {
  return useQuery({
    queryKey: dfminerKeys.gitFiles,
    queryFn: () => dfminerGitApi.listFiles(),
    enabled,
    retry: false,
    staleTime: 30_000,
  })
}

export function useDFMinerGitHistory(params: { filepath?: string; limit?: number } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.gitHistory, params],
    queryFn: () => dfminerGitApi.history(params),
    retry: false,
    staleTime: 30_000,
  })
}

export function usePullGit() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => dfminerGitApi.pull(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitFiles })
      void qc.invalidateQueries({ queryKey: dfminerKeys.gitHistory })
    },
  })
}

// ─── PGP Key Management Hooks ────────────────────────────────────────────────

export function useDFMinerPGPKeys() {
  return useQuery({
    queryKey: dfminerKeys.pgpKeys,
    queryFn: () => dfminerPgpApi.listKeys(),
    staleTime: 60_000,
  })
}

export function useUploadPGPKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: PGPKeyUpload) => dfminerPgpApi.uploadKey(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.pgpKeys })
    },
  })
}

export function useGeneratePGPKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: PGPKeyGenerate) => dfminerPgpApi.generateKey(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.pgpKeys })
    },
  })
}

export function useDeletePGPKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerPgpApi.deleteKey(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.pgpKeys })
    },
  })
}

export function useSetDefaultPGPKey() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerPgpApi.setDefault(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.pgpKeys })
    },
  })
}

// ─── Source Connector Hooks ──────────────────────────────────────────────────

export function useSourceConnectors(params: { project_id?: string; connector_type?: string } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.sourceConnectors, params],
    queryFn: () => dfminerSourceConnectorsApi.list(params),
  })
}

export function useSourceConnector(id: string) {
  return useQuery({
    queryKey: dfminerKeys.sourceConnector(id),
    queryFn: () => dfminerSourceConnectorsApi.get(id),
    enabled: !!id,
  })
}

export function useConnectorTypes() {
  return useQuery({
    queryKey: dfminerKeys.connectorTypes,
    queryFn: () => dfminerSourceConnectorsApi.types(),
    staleTime: 1000 * 60 * 60, // 1 hour
  })
}

export function useCreateSourceConnector() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: import('@/lib/dfminer-source-types').SourceConnectorCreate) =>
      dfminerSourceConnectorsApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.sourceConnectors })
    },
  })
}

export function useUpdateSourceConnector() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: import('@/lib/dfminer-source-types').SourceConnectorUpdate }) =>
      dfminerSourceConnectorsApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.sourceConnectors })
    },
  })
}

export function useDeleteSourceConnector() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerSourceConnectorsApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.sourceConnectors })
    },
  })
}

export function useTestSourceConnector() {
  return useMutation({
    mutationFn: (id: string) => dfminerSourceConnectorsApi.test(id),
  })
}

export function useSourceConnectorSchemaTables(id: string, search?: string) {
  return useQuery({
    queryKey: ['dfminer', 'sourceConnectors', id, 'schema', 'tables', search],
    queryFn: () => dfminerSourceConnectorsApi.schemaTables(id, { search }),
    enabled: !!id,
  })
}

export function useSourceConnectorSchemaColumns(id: string, tableName: string) {
  return useQuery({
    queryKey: ['dfminer', 'sourceConnectors', id, 'schema', 'columns', tableName],
    queryFn: () => dfminerSourceConnectorsApi.schemaColumns(id, tableName),
    enabled: !!id && !!tableName,
  })
}

// ─── Extraction Hooks ────────────────────────────────────────────────────────

export function useExtractToSourceTable() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: import('@/lib/dfminer-source-types').ExtractToSourceTableRequest) =>
      dfminerExtractionApi.extractToSourceTable(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.extractionJobs })
    },
  })
}

export function useExtractionJobStatus(jobId: string | undefined) {
  return useQuery({
    queryKey: dfminerKeys.extractionJob(jobId ?? ''),
    queryFn: () => dfminerExtractionApi.jobStatus(jobId!),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      if (status && ['completed', 'failed', 'cancelled'].includes(status)) return false
      return 2000
    },
  })
}

export function useCancelExtractionJob() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (jobId: string) => dfminerExtractionApi.cancelJob(jobId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.extractionJobs })
    },
  })
}

export function useExtractionJobs(params: { project_id?: string; connector_id?: string; status?: string } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.extractionJobs, params],
    queryFn: () => dfminerExtractionApi.listJobs(params),
  })
}

export function useExtractionPreview() {
  return useMutation({
    mutationFn: (data: import('@/lib/dfminer-source-types').ExtractionPreviewRequest) =>
      dfminerExtractionApi.preview(data),
  })
}

export function useExportToSourceTable() {
  return useMutation({
    mutationFn: (data: import('@/lib/dfminer-source-types').ExportToSourceTableRequest) =>
      dfminerExtractionApi.exportToSourceTable(data),
  })
}

// ─── Seed Pack Hooks ─────────────────────────────────────────────────────────

export function useSeedPacks(params: { connector_type?: string; entity_code?: string; domain?: string; category?: string } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.seedPacks, params],
    queryFn: () => dfminerSeedPacksApi.list(params),
  })
}

export function useSeedPacksBySystem(connectorType: string, params: { domain?: string; category?: string } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.seedPacksBySystem(connectorType), params],
    queryFn: () => dfminerSeedPacksApi.bySystem(connectorType, params),
    enabled: !!connectorType,
  })
}

export function useCreateSeedPack() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: import('@/lib/dfminer-source-types').SeedPackCreate) =>
      dfminerSeedPacksApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.seedPacks })
    },
  })
}

export function useUpdateSeedPack() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: import('@/lib/dfminer-source-types').SeedPackUpdate }) =>
      dfminerSeedPacksApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.seedPacks })
    },
  })
}

export function useDeleteSeedPack() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerSeedPacksApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.seedPacks })
    },
  })
}

// ─── File Import Hooks ──────────────────────────────────────────────────────

export function useDFMinerFileImports(params: { status?: string; skip?: number; limit?: number } = {}) {
  return useQuery({
    queryKey: [...dfminerKeys.fileImports, params],
    queryFn: () => dfminerFileImportsApi.list(params),
    staleTime: 15_000,
  })
}

export function useUploadFileImport() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { file: File; sheet_name?: string; display_name?: string; description?: string; save_to_minio?: boolean }) =>
      dfminerFileImportsApi.upload(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.fileImports })
    },
  })
}

export function useFileImportPreview(importId: string | null, rows = 100) {
  return useQuery({
    queryKey: [...dfminerKeys.fileImport(importId || ''), 'preview', rows],
    queryFn: () => dfminerFileImportsApi.preview(importId!, rows),
    enabled: !!importId,
    staleTime: 60_000,
  })
}

export function useCreateRefTableFromFile() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ importId, data }: { importId: string; data: import('@/lib/dfminer-types').CreateRefTableFromFileRequest }) =>
      dfminerFileImportsApi.toRefTable(importId, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.fileImports })
    },
  })
}

export function useCreateSourceTableFromFile() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ importId, data }: { importId: string; data: import('@/lib/dfminer-types').CreateSourceTableFromFileRequest }) =>
      dfminerFileImportsApi.toSourceTable(importId, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.fileImports })
    },
  })
}

export function useDeleteFileImport() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => dfminerFileImportsApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: dfminerKeys.fileImports })
    },
  })
}
