// ============================================================================
// DataForge AI — Shoutouts React Query Hooks
// Provides: CRUD, reactions, pin, leaderboard
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { shoutoutsApi } from '../lib/shoutouts-api';
import type {
  ShoutoutCreate,
  ShoutoutResponse,
  ShoutoutListResponse,
  ShoutoutReactionCreate,
  ShoutoutReactionResponse,
  ShoutoutLeaderboardResponse,
  ShoutoutListParams,
} from '../lib/shoutouts-types';

// ─── Query Keys ──────────────────────────────────────────────────────────────

export const shoutoutKeys = {
  all: ['shoutouts'] as const,
  list: (params?: ShoutoutListParams) => ['shoutouts', 'list', params] as const,
  detail: (id: string) => ['shoutouts', 'detail', id] as const,
  leaderboard: (params?: { project_id?: string; period?: string; limit?: number }) =>
    ['shoutouts', 'leaderboard', params] as const,
};

// ═══════════════════════════════════════════════════════════════════════════
// LIST / DETAIL
// ═══════════════════════════════════════════════════════════════════════════

/** List shoutouts with filters */
export function useShoutouts(params?: ShoutoutListParams) {
  return useQuery<ShoutoutListResponse>({
    queryKey: shoutoutKeys.list(params),
    queryFn: () => shoutoutsApi.list(params),
  });
}

/** Get a single shoutout */
export function useShoutout(id: string) {
  return useQuery<ShoutoutResponse>({
    queryKey: shoutoutKeys.detail(id),
    queryFn: () => shoutoutsApi.get(id),
    enabled: !!id,
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// CREATE / DELETE
// ═══════════════════════════════════════════════════════════════════════════

/** Create a new shoutout */
export function useCreateShoutout() {
  const qc = useQueryClient();
  return useMutation<ShoutoutResponse, Error, ShoutoutCreate>({
    mutationFn: (data) => shoutoutsApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: shoutoutKeys.all });
    },
  });
}

/** Delete a shoutout */
export function useDeleteShoutout() {
  const qc = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => shoutoutsApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: shoutoutKeys.all });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// REACTIONS
// ═══════════════════════════════════════════════════════════════════════════

/** Toggle reaction on a shoutout */
export function useToggleReaction() {
  const qc = useQueryClient();
  return useMutation<
    ShoutoutReactionResponse,
    Error,
    { shoutoutId: string; data?: ShoutoutReactionCreate }
  >({
    mutationFn: ({ shoutoutId, data }) => shoutoutsApi.react(shoutoutId, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: shoutoutKeys.all });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// PIN
// ═══════════════════════════════════════════════════════════════════════════

/** Toggle pin on a shoutout */
export function useTogglePin() {
  const qc = useQueryClient();
  return useMutation<{ shoutout_id: string; is_pinned: boolean }, Error, string>({
    mutationFn: (id) => shoutoutsApi.togglePin(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: shoutoutKeys.all });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// LEADERBOARD
// ═══════════════════════════════════════════════════════════════════════════

/** Recognition leaderboard */
export function useShoutoutLeaderboard(params?: {
  project_id?: string;
  period?: string;
  limit?: number;
}) {
  return useQuery<ShoutoutLeaderboardResponse>({
    queryKey: shoutoutKeys.leaderboard(params),
    queryFn: () => shoutoutsApi.leaderboard(params),
  });
}
