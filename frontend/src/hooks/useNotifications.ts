// ============================================================================
// DataForge AI — Notification React Query Hooks
// Provides: useNotifications, useUnreadCount, useMarkAsRead, useMarkAllAsRead
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { notificationApi, projectCancelApi } from '../lib/api';
import type {
  Notification,
  NotificationListResponse,
  UnreadCountResponse,
  MarkReadResponse,
} from '../lib/types';

// ─── Query Keys ─────────────────────────────────────────────────────────────

export const notificationKeys = {
  all: ['notifications'] as const,
  list: (username: string, params?: NotificationListParams) =>
    ['notifications', 'list', username, params] as const,
  unreadCount: (username: string) =>
    ['notifications', 'unread-count', username] as const,
};

// ─── Param Types ────────────────────────────────────────────────────────────

export interface NotificationListParams {
  is_read?: boolean;
  priority?: string;
  event_type?: string;
  project_id?: string;
  skip?: number;
  limit?: number;
}

// ============================================================================
// QUERIES
// ============================================================================

/** Fetch paginated notifications for a user */
export function useNotifications(
  username: string,
  params?: NotificationListParams,
) {
  const queryClient = useQueryClient();

  const query = useQuery<NotificationListResponse>({
    queryKey: notificationKeys.list(username, params),
    queryFn: () => notificationApi.list(username, params),
    enabled: !!username,
  });

  // ── Mutations scoped to this user ──────────────────────────────────────

  const markAsReadMutation = useMutation<MarkReadResponse, Error, string>({
    mutationFn: (notificationId: string) =>
      notificationApi.markRead(notificationId, username),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: notificationKeys.all });
    },
  });

  const markAllAsReadMutation = useMutation<MarkReadResponse, Error, void>({
    mutationFn: () => notificationApi.markAllRead(username),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: notificationKeys.all });
    },
  });

  return {
    notifications: query.data?.items ?? [],
    unreadCount: query.data?.unread_count ?? 0,
    total: query.data?.total ?? 0,
    loading: query.isLoading,
    error: query.error,
    markAsRead: markAsReadMutation.mutateAsync,
    markAllAsRead: () => markAllAsReadMutation.mutateAsync(),
    refresh: () => queryClient.invalidateQueries({ queryKey: notificationKeys.all }),
  };
}

/** Poll unread count for the bell badge (lightweight, 30s interval) */
export function useUnreadCount(username: string, pollIntervalMs = 30_000) {
  return useQuery<UnreadCountResponse>({
    queryKey: notificationKeys.unreadCount(username),
    queryFn: () => notificationApi.unreadCount(username),
    enabled: !!username,
    refetchInterval: pollIntervalMs,
    staleTime: 10_000, // consider fresh for 10s to avoid double-fetches
  });
}

// ============================================================================
// MUTATIONS (standalone)
// ============================================================================

/** Mark a single notification as read */
export function useMarkAsRead(username: string) {
  const qc = useQueryClient();
  return useMutation<MarkReadResponse, Error, string>({
    mutationFn: (notificationId: string) =>
      notificationApi.markRead(notificationId, username),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: notificationKeys.all });
    },
  });
}

/** Mark all notifications as read */
export function useMarkAllAsRead(username: string) {
  const qc = useQueryClient();
  return useMutation<MarkReadResponse, Error, void>({
    mutationFn: () => notificationApi.markAllRead(username),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: notificationKeys.all });
    },
  });
}

/** Delete a notification */
export function useDeleteNotification(username: string) {
  const qc = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (notificationId: string) =>
      notificationApi.delete(notificationId, username),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: notificationKeys.all });
    },
  });
}

// ============================================================================
// PROJECT CANCEL (kept here for backwards compatibility)
// ============================================================================

export function useProjectCancel() {
  const qc = useQueryClient();

  const cancelMutation = useMutation<
    unknown, Error,
    { projectId: string; reason: string; cancelledBy: string }
  >({
    mutationFn: ({ projectId, reason, cancelledBy }) =>
      projectCancelApi.cancel(projectId, { reason, cancelled_by: cancelledBy }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['projects'] });
    },
  });

  const checkMutation = useMutation<unknown, Error, string>({
    mutationFn: (projectId: string) =>
      projectCancelApi.checkDeleteEligibility(projectId),
  });

  return {
    cancelProject: cancelMutation.mutateAsync,
    checkDeleteEligibility: checkMutation.mutateAsync,
    loading: cancelMutation.isPending,
    error: cancelMutation.error?.message ?? null,
  };
}

// Re-export types for consumers
export type { Notification, NotificationListResponse, UnreadCountResponse, MarkReadResponse };
