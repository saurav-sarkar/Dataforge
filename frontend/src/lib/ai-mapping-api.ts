// ═══════════════════════════════════════════════════════════
// AI Mapping API Client
// Uses apiFetch() from lib/api.ts (modern pattern with auto-logout on 401)
// Routes: /api/v1/mappings/{id}/... (NOT /oracle-fusion/table-registry/...)
// ═══════════════════════════════════════════════════════════

import { apiFetch } from './api'
import type {
  AISuggestRequest,
  AISuggestResponse,
  AISuggestionListResponse,
  MappingAISuggestion,
  SuggestionAcceptResponse,
  SuggestionRejectResponse,
  SuggestionModifyRequest,
  SuggestionModifyResponse,
  BulkAcceptRequest,
  BulkAcceptResponse,
  BulkSuggestRequest,
  BulkSuggestTaskResponse,
  BulkSuggestStatusResponse,
  TransformGenerateRequest,
  TransformGenerateResponse,
  ReferenceResolveRequest,
  ReferenceResolveResponse,
  MappingQualityScoreResponse,
} from './ai-mapping-types'

export const aiMappingApi = {
  /** Generate AI suggestions for unmapped fields */
  suggest(mappingId: string, req?: AISuggestRequest): Promise<AISuggestResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-suggest`, {
      method: 'POST',
      body: req ?? {},
    })
  },

  /** List all suggestions for a mapping, with optional status/confidence filter */
  listSuggestions(
    mappingId: string,
    params?: { status?: string; min_confidence?: number },
  ): Promise<AISuggestionListResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-suggestions`, {
      params: params as Record<string, string | number | boolean | undefined>,
    })
  },

  /** Get a single suggestion by ID */
  getSuggestion(mappingId: string, suggestionId: string): Promise<MappingAISuggestion> {
    return apiFetch(`/mappings/${mappingId}/ai-suggestions/${suggestionId}`)
  },

  /** Accept a pending suggestion */
  acceptSuggestion(mappingId: string, suggestionId: string): Promise<SuggestionAcceptResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-suggestions/${suggestionId}/accept`, {
      method: 'POST',
    })
  },

  /** Reject a pending suggestion with reason */
  rejectSuggestion(mappingId: string, suggestionId: string, reason: string): Promise<SuggestionRejectResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-suggestions/${suggestionId}/reject`, {
      method: 'POST',
      body: { reason },
    })
  },

  /** Modify a suggestion then accept it */
  modifySuggestion(
    mappingId: string,
    suggestionId: string,
    modifications: SuggestionModifyRequest,
  ): Promise<SuggestionModifyResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-suggestions/${suggestionId}/modify`, {
      method: 'POST',
      body: modifications,
    })
  },

  /** Bulk accept suggestions by IDs, batch, or confidence threshold */
  bulkAccept(mappingId: string, req: BulkAcceptRequest): Promise<BulkAcceptResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-suggestions/bulk-accept`, {
      method: 'POST',
      body: req,
    })
  },

  /** Queue async Celery task to suggest all unmapped fields */
  suggestAll(mappingId: string, req?: BulkSuggestRequest): Promise<BulkSuggestTaskResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-suggest-all`, {
      method: 'POST',
      body: req ?? {},
    })
  },

  /** Poll Celery task status for bulk suggest */
  suggestAllStatus(mappingId: string, taskId: string): Promise<BulkSuggestStatusResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-suggest-all/${taskId}/status`)
  },

  /** Generate a transformation rule for a source→target field pair */
  generateTransform(mappingId: string, req: TransformGenerateRequest): Promise<TransformGenerateResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-generate-transform`, {
      method: 'POST',
      body: req,
    })
  },

  /** Resolve a reference/lookup table for a target field */
  resolveReference(mappingId: string, req: ReferenceResolveRequest): Promise<ReferenceResolveResponse> {
    return apiFetch(`/mappings/${mappingId}/ai-resolve-reference`, {
      method: 'POST',
      body: req,
    })
  },

  /** Get 6-dimension quality score for a mapping */
  qualityScore(mappingId: string): Promise<MappingQualityScoreResponse> {
    return apiFetch(`/mappings/${mappingId}/quality-score`)
  },
}
