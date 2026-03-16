// ============================================================================
// DataForge AI — File Promotion React Query Hooks
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { filePromotionApi, type PromoteFileRequest, type PromotionTaskProgress } from '../lib/file-promotion-api';

export function usePromotionRecommendation(fileId: string | undefined) {
  return useQuery({
    queryKey: ['promotion-recommendation', fileId],
    queryFn: () => filePromotionApi.getRecommendation(fileId!),
    enabled: !!fileId,
  });
}

export function usePromotionStatus(fileId: string | undefined) {
  return useQuery({
    queryKey: ['promotion-status', fileId],
    queryFn: () => filePromotionApi.getStatus(fileId!),
    enabled: !!fileId,
    retry: false,
    refetchInterval: (query) => {
      const status = query.state.data?.promotion_status;
      if (status === 'in_progress' || status === 'pending') {
        return 3_000;
      }
      return false;
    },
  });
}

export function usePromotionList(params?: { project_id?: string; status?: string }) {
  return useQuery({
    queryKey: ['promotions', params],
    queryFn: () => filePromotionApi.list(params),
    staleTime: 0,
    refetchInterval: (query) => {
      const data = query.state.data;
      const hasActive = data?.items?.some(
        (p: { promotion_status: string }) =>
          p.promotion_status === 'in_progress' || p.promotion_status === 'pending'
      );
      return hasActive ? 3_000 : false;
    },
  });
}

export function usePromotionTaskProgress(taskId: string | undefined) {
  return useQuery({
    queryKey: ['promotion-task-progress', taskId],
    queryFn: () => filePromotionApi.getTaskProgress(taskId!),
    enabled: !!taskId,
    refetchInterval: (query) => {
      const data = query.state.data as PromotionTaskProgress | undefined;
      if (data && (data.status === 'SUCCESS' || data.status === 'FAILURE')) {
        return false;
      }
      return 2_000;
    },
    staleTime: 0,
  });
}

export function usePromotionThreshold() {
  return useQuery({
    queryKey: ['promotion-threshold'],
    queryFn: () => filePromotionApi.getThreshold(),
  });
}

export function usePromoteFile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: PromoteFileRequest) => filePromotionApi.promote(req),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: ['promotion-status', variables.file_id] });
      qc.invalidateQueries({ queryKey: ['promotion-recommendation', variables.file_id] });
      qc.invalidateQueries({ queryKey: ['promotions'] });
      qc.invalidateQueries({ queryKey: ['source-tables'] });
    },
  });
}

export function useUpdatePromotionThreshold() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (threshold: number) => filePromotionApi.updateThreshold(threshold),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['promotion-threshold'] });
    },
  });
}
