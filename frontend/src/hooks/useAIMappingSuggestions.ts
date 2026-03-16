// ═══════════════════════════════════════════════════════════
// AI Mapping Suggestions — React Query hooks
// Queries + mutations with structured cache invalidation
// ═══════════════════════════════════════════════════════════

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { aiMappingApi } from '@/lib/ai-mapping-api'
import type {
  AISuggestRequest,
  BulkAcceptRequest,
  BulkSuggestRequest,
  SuggestionModifyRequest,
  TransformGenerateRequest,
  ReferenceResolveRequest,
} from '@/lib/ai-mapping-types'

// ─── Query Keys ─────────────────────────────────────────────

const aiMappingKeys = {
  all: ['ai-mapping'] as const,
  suggestions: (mappingId: string) => ['ai-mapping', 'suggestions', mappingId] as const,
  suggestionList: (mappingId: string, filters?: Record<string, unknown>) =>
    ['ai-mapping', 'suggestions', mappingId, filters] as const,
  quality: (mappingId: string) => ['ai-mapping', 'quality', mappingId] as const,
  bulkStatus: (mappingId: string, taskId: string) =>
    ['ai-mapping', 'bulk-status', mappingId, taskId] as const,
}

// ─── Queries ────────────────────────────────────────────────

/** List AI suggestions for a mapping with optional filters */
export function useAISuggestions(
  mappingId: string | null,
  filters?: { status?: string; min_confidence?: number },
) {
  return useQuery({
    queryKey: aiMappingKeys.suggestionList(mappingId ?? '', filters),
    queryFn: () => aiMappingApi.listSuggestions(mappingId!, filters),
    enabled: !!mappingId,
    staleTime: 15_000,
  })
}

/** Get 6-dimension quality score */
export function useMappingQualityScore(mappingId: string | null) {
  return useQuery({
    queryKey: aiMappingKeys.quality(mappingId ?? ''),
    queryFn: () => aiMappingApi.qualityScore(mappingId!),
    enabled: !!mappingId,
    staleTime: 30_000,
  })
}

/** Poll Celery task status for bulk suggest-all */
export function useBulkSuggestStatus(
  mappingId: string | null,
  taskId: string | null,
  enabled: boolean,
) {
  return useQuery({
    queryKey: aiMappingKeys.bulkStatus(mappingId ?? '', taskId ?? ''),
    queryFn: () => aiMappingApi.suggestAllStatus(mappingId!, taskId!),
    enabled: enabled && !!mappingId && !!taskId,
    refetchInterval: (query) => {
      const state = query.state.data?.state
      if (state === 'SUCCESS' || state === 'FAILURE') return false
      return 2000
    },
  })
}

// ─── Mutations ──────────────────────────────────────────────

function useInvalidateMapping(mappingId: string) {
  const qc = useQueryClient()
  return () => {
    qc.invalidateQueries({ queryKey: aiMappingKeys.suggestions(mappingId) })
    qc.invalidateQueries({ queryKey: aiMappingKeys.quality(mappingId) })
    qc.invalidateQueries({ queryKey: ['field-mappings', mappingId] })
    qc.invalidateQueries({ queryKey: ['mapping-detail', mappingId] })
  }
}

/** Generate AI suggestions (single batch) */
export function useGenerateSuggestions(mappingId: string) {
  const invalidate = useInvalidateMapping(mappingId)
  return useMutation({
    mutationFn: (req?: AISuggestRequest) => aiMappingApi.suggest(mappingId, req),
    onSuccess: (data) => {
      toast.success(`Generated ${data.total_suggestions} AI suggestions`)
      invalidate()
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

/** Accept a single suggestion */
export function useAcceptSuggestion(mappingId: string) {
  const invalidate = useInvalidateMapping(mappingId)
  return useMutation({
    mutationFn: (suggestionId: string) => aiMappingApi.acceptSuggestion(mappingId, suggestionId),
    onSuccess: () => {
      toast.success('Suggestion accepted')
      invalidate()
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

/** Reject a single suggestion */
export function useRejectSuggestion(mappingId: string) {
  const invalidate = useInvalidateMapping(mappingId)
  return useMutation({
    mutationFn: (args: { suggestionId: string; reason: string }) =>
      aiMappingApi.rejectSuggestion(mappingId, args.suggestionId, args.reason),
    onSuccess: () => {
      toast.success('Suggestion rejected')
      invalidate()
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

/** Modify then accept a suggestion */
export function useModifySuggestion(mappingId: string) {
  const invalidate = useInvalidateMapping(mappingId)
  return useMutation({
    mutationFn: (args: { suggestionId: string; modifications: SuggestionModifyRequest }) =>
      aiMappingApi.modifySuggestion(mappingId, args.suggestionId, args.modifications),
    onSuccess: (data) => {
      toast.success(`Modified & accepted (${data.modifications_applied.join(', ')})`)
      invalidate()
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

/** Bulk accept suggestions */
export function useBulkAcceptSuggestions(mappingId: string) {
  const invalidate = useInvalidateMapping(mappingId)
  return useMutation({
    mutationFn: (req: BulkAcceptRequest) => aiMappingApi.bulkAccept(mappingId, req),
    onSuccess: (data) => {
      toast.success(`Bulk accepted: ${data.accepted}/${data.total_processed} (${data.failed} failed)`)
      invalidate()
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

/** Queue bulk suggest-all Celery task (no invalidation — polling handles it) */
export function useBulkSuggestAll(mappingId: string) {
  return useMutation({
    mutationFn: (req?: BulkSuggestRequest) => aiMappingApi.suggestAll(mappingId, req),
    onSuccess: (data) => {
      toast.success(`Queued suggestion for ${data.total_target_fields} fields`)
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

/** Generate transformation rule */
export function useGenerateTransform(mappingId: string) {
  return useMutation({
    mutationFn: (req: TransformGenerateRequest) => aiMappingApi.generateTransform(mappingId, req),
    onError: (e: Error) => toast.error(e.message),
  })
}

/** Resolve reference table */
export function useResolveReference(mappingId: string) {
  return useMutation({
    mutationFn: (req: ReferenceResolveRequest) => aiMappingApi.resolveReference(mappingId, req),
    onError: (e: Error) => toast.error(e.message),
  })
}
