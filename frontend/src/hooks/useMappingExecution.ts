// ═══════════════════════════════════════════════════════════
// Mapping Execution React Query Hooks — Week 25
// ═══════════════════════════════════════════════════════════

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { mappingExecutionApi } from '@/lib/mapping-execution-api'
import type {
  ExecuteMappingRequest,
  PreviewMappingRequest,
  ValidateMappingRequest,
  ResolveErrorRequest,
  MappingExecutionStatus,
} from '@/lib/mapping-execution-types'

// ─── Query Keys ──────────────────────────────────────────

export const mappingExecKeys = {
  all: ['mapping-executions'] as const,
  list: (mappingId?: string) => ['mapping-executions', 'list', mappingId] as const,
  detail: (id: string) => ['mapping-executions', 'detail', id] as const,
  progress: (id: string) => ['mapping-executions', 'progress', id] as const,
  records: (id: string, params?: Record<string, unknown>) => ['mapping-executions', 'records', id, params] as const,
  errors: (id: string) => ['mapping-executions', 'errors', id] as const,
}

const ACTIVE_STATUSES: MappingExecutionStatus[] = ['pending', 'queued', 'running', 'paused']

// ─── Queries ─────────────────────────────────────────────

/** List mapping executions, auto-refetch every 5s while any are running */
export function useMappingExecutions(mappingId?: string) {
  return useQuery({
    queryKey: mappingExecKeys.list(mappingId),
    queryFn: () => mappingExecutionApi.list({ mapping_id: mappingId }),
    enabled: !!mappingId,
    refetchInterval: (query) => {
      const items = query.state.data?.items
      const hasActive = items?.some(e => ACTIVE_STATUSES.includes(e.status))
      return hasActive ? 5000 : false
    },
  })
}

/** Poll execution progress every 2s while running */
export function useMappingExecutionProgress(executionId: string | null) {
  return useQuery({
    queryKey: mappingExecKeys.progress(executionId ?? ''),
    queryFn: () => mappingExecutionApi.progress(executionId!),
    enabled: !!executionId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status && ACTIVE_STATUSES.includes(status) ? 2000 : false
    },
  })
}

/** Paginated execution records */
export function useMappingExecutionRecords(
  executionId: string | null,
  params?: { status?: string; page?: number; page_size?: number },
) {
  return useQuery({
    queryKey: mappingExecKeys.records(executionId ?? '', params),
    queryFn: () => mappingExecutionApi.records(executionId!, params),
    enabled: !!executionId,
  })
}

/** Execution error list */
export function useMappingExecutionErrors(executionId: string | null) {
  return useQuery({
    queryKey: mappingExecKeys.errors(executionId ?? ''),
    queryFn: () => mappingExecutionApi.errors(executionId!),
    enabled: !!executionId,
  })
}

// ─── Mutations ───────────────────────────────────────────

/** Start a mapping execution */
export function useExecuteMapping() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (req: ExecuteMappingRequest) => mappingExecutionApi.execute(req),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: mappingExecKeys.all })
    },
  })
}

/** Preview mapping transformation */
export function usePreviewMapping() {
  return useMutation({
    mutationFn: (req: PreviewMappingRequest) => mappingExecutionApi.preview(req),
  })
}

/** Validate mapping configuration */
export function useValidateMapping() {
  return useMutation({
    mutationFn: (req: ValidateMappingRequest) => mappingExecutionApi.validate(req),
  })
}

/** Cancel a running execution */
export function useCancelMappingExecution() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) =>
      mappingExecutionApi.cancel(id, reason),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: mappingExecKeys.all })
    },
  })
}

/** Retry failed records */
export function useRetryFailedRecords() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => mappingExecutionApi.retryFailed(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: mappingExecKeys.all })
    },
  })
}

/** Resolve an execution error */
export function useResolveError() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({
      executionId,
      errorId,
      req,
    }: {
      executionId: string
      errorId: string
      req: ResolveErrorRequest
    }) => mappingExecutionApi.resolveError(executionId, errorId, req),
    onSuccess: (_data, variables) => {
      void qc.invalidateQueries({ queryKey: mappingExecKeys.errors(variables.executionId) })
    },
  })
}
