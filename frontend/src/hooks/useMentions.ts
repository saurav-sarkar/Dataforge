// ============================================================================
// DataForge AI — Mentions React Query Hooks
// Provides: autocomplete, received/sent lists, read tracking, stats
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { mentionAutocompleteApi, mentionParseApi, mentionsApi } from '../lib/mentions-api';
import type {
  MentionAutocompleteResponse,
  MentionParseRequest,
  MentionParseResponse,
  MentionListResponse,
  MentionMarkAllReadResponse,
  MentionUnreadCountResponse,
  MentionStatsResponse,
} from '../lib/mentions-types';

// ─── Query Keys ──────────────────────────────────────────────────────────────

export const mentionKeys = {
  all: ['mentions'] as const,
  autocomplete: (q: string, projectId?: string) =>
    ['mentions', 'autocomplete', q, projectId] as const,
  received: (params?: { source_module?: string; is_read?: boolean; skip?: number; limit?: number }) =>
    ['mentions', 'received', params] as const,
  sent: (params?: { skip?: number; limit?: number }) =>
    ['mentions', 'sent', params] as const,
  unreadCount: ['mentions', 'unread-count'] as const,
  stats: ['mentions', 'stats'] as const,
};

// ═══════════════════════════════════════════════════════════════════════════
// AUTOCOMPLETE
// ═══════════════════════════════════════════════════════════════════════════

/** Fuzzy search for @mention dropdown (debounce in component) */
export function useMentionAutocomplete(q: string, projectId?: string, limit = 10) {
  return useQuery<MentionAutocompleteResponse>({
    queryKey: mentionKeys.autocomplete(q, projectId),
    queryFn: () => mentionAutocompleteApi.search(q, projectId, limit),
    enabled: q.length >= 2,
    staleTime: 30_000,
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// PARSE
// ═══════════════════════════════════════════════════════════════════════════

/** Parse text for @mentions and create mention records */
export function useParseMentions() {
  const qc = useQueryClient();
  return useMutation<MentionParseResponse, Error, MentionParseRequest>({
    mutationFn: (data) => mentionParseApi.parse(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: mentionKeys.all });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// RECEIVED / SENT
// ═══════════════════════════════════════════════════════════════════════════

/** List mentions received by current user */
export function useReceivedMentions(params?: {
  source_module?: string;
  is_read?: boolean;
  skip?: number;
  limit?: number;
}) {
  return useQuery<MentionListResponse>({
    queryKey: mentionKeys.received(params),
    queryFn: () => mentionsApi.listReceived(params),
  });
}

/** List mentions sent by current user */
export function useSentMentions(params?: { skip?: number; limit?: number }) {
  return useQuery<MentionListResponse>({
    queryKey: mentionKeys.sent(params),
    queryFn: () => mentionsApi.listSent(params),
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// READ TRACKING
// ═══════════════════════════════════════════════════════════════════════════

/** Mark a specific mention as read */
export function useMarkMentionAsRead() {
  const qc = useQueryClient();
  return useMutation<MentionMarkAllReadResponse, Error, string>({
    mutationFn: (mentionId) => mentionsApi.markAsRead(mentionId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: mentionKeys.all });
    },
  });
}

/** Mark all mentions as read */
export function useMarkAllMentionsAsRead() {
  const qc = useQueryClient();
  return useMutation<MentionMarkAllReadResponse, Error, void>({
    mutationFn: () => mentionsApi.markAllAsRead(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: mentionKeys.all });
    },
  });
}

/** Poll unread count for badge (30s default) */
export function useMentionUnreadCount(pollIntervalMs = 30_000) {
  return useQuery<MentionUnreadCountResponse>({
    queryKey: mentionKeys.unreadCount,
    queryFn: () => mentionsApi.getUnreadCount(),
    refetchInterval: pollIntervalMs,
    staleTime: 10_000,
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// STATS
// ═══════════════════════════════════════════════════════════════════════════

/** Mention analytics for current user */
export function useMentionStats() {
  return useQuery<MentionStatsResponse>({
    queryKey: mentionKeys.stats,
    queryFn: () => mentionsApi.getStats(),
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// DELETE (admin)
// ═══════════════════════════════════════════════════════════════════════════

export function useDeleteMention() {
  const qc = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (mentionId) => mentionsApi.delete(mentionId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: mentionKeys.all });
    },
  });
}
