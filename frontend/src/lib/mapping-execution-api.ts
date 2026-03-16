// ═══════════════════════════════════════════════════════════
// Mapping Execution API Client
// Endpoints: /api/v1/mapping-executions/...
// ═══════════════════════════════════════════════════════════

import { apiFetch } from './api'
import type {
  ExecuteMappingRequest,
  PreviewMappingRequest,
  ValidateMappingRequest,
  ResolveErrorRequest,
  StartExecutionResponse,
  MappingExecutionResponse,
  ExecutionProgressResponse,
  ExecutionListResponse,
  ExecutionRecordListResponse,
  ExecutionErrorListResponse,
  PreviewMappingResponse,
  ValidateMappingResponse,
} from './mapping-execution-types'

const BASE = '/mapping-executions'

export const mappingExecutionApi = {
  /** Start a mapping execution */
  execute(req: ExecuteMappingRequest): Promise<StartExecutionResponse> {
    return apiFetch(BASE, { method: 'POST', body: req })
  },

  /** Get a single execution */
  get(id: string): Promise<MappingExecutionResponse> {
    return apiFetch(`${BASE}/${id}`)
  },

  /** Get execution progress (for polling) */
  progress(id: string): Promise<ExecutionProgressResponse> {
    return apiFetch(`${BASE}/${id}/progress`)
  },

  /** List executions with optional filters */
  list(params?: {
    mapping_id?: string
    project_id?: string
    status?: string
    page?: number
    page_size?: number
  }): Promise<ExecutionListResponse> {
    return apiFetch(BASE, { params: params as Record<string, string | number | boolean | undefined> })
  },

  /** Cancel a running execution */
  cancel(id: string, reason?: string): Promise<MappingExecutionResponse> {
    return apiFetch(`${BASE}/${id}/cancel`, {
      method: 'POST',
      body: { reason },
    })
  },

  /** Get execution records (paginated) */
  records(id: string, params?: {
    status?: string
    page?: number
    page_size?: number
  }): Promise<ExecutionRecordListResponse> {
    return apiFetch(`${BASE}/${id}/records`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  /** Get execution errors */
  errors(id: string, params?: {
    page?: number
    page_size?: number
  }): Promise<ExecutionErrorListResponse> {
    return apiFetch(`${BASE}/${id}/errors`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  /** Resolve an error */
  resolveError(executionId: string, errorId: string, req: ResolveErrorRequest): Promise<void> {
    return apiFetch(`${BASE}/${executionId}/errors/${errorId}/resolve`, {
      method: 'POST',
      body: req,
    })
  },

  /** Preview mapping transformation on sample records */
  preview(req: PreviewMappingRequest): Promise<PreviewMappingResponse> {
    return apiFetch(`${BASE}/preview`, { method: 'POST', body: req })
  },

  /** Validate a mapping configuration */
  validate(req: ValidateMappingRequest): Promise<ValidateMappingResponse> {
    return apiFetch(`${BASE}/validate`, { method: 'POST', body: req })
  },

  /** Retry failed records from an execution */
  retryFailed(id: string): Promise<StartExecutionResponse> {
    return apiFetch(`${BASE}/${id}/retry-failed`, { method: 'POST' })
  },
}
