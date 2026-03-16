/**
 * Transformation React Query Hooks
 * ─────────────────────────────────────────────────────────────────────────────
 * TanStack Query hooks for transformation operations:
 *
 * Legacy (file-based):  apply, poll status, download, history
 * Iteration (source-table-based): apply, poll, list iterations, preview data
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useToast } from './use-toast';
import {
  applyTransformation,
  getTransformationStatus,
  getTransformationDownload,
  getTransformationResults,
  applySourceTableTransformation,
  getTransformationTaskStatus,
  listIterations,
  getIterationData,
  ensureStaging,
  updateTransformationRows,
  formatTransformationColumn,
} from '@/lib/transformation-api';
import type {
  ApplyTransformationRequest,
  ApplySourceTableTransformationRequest,
} from '@/lib/transformation-types';

// ═══════════════════════════════════════════════════════════════════════════════
// Query Keys
// ═══════════════════════════════════════════════════════════════════════════════

export const transformationKeys = {
  all: ['transformations'] as const,
  // Legacy file-based
  status: (taskId: string) => ['transformations', 'status', taskId] as const,
  download: (fileId: string) => ['transformations', 'download', fileId] as const,
  results: (fileId: string) => ['transformations', 'results', fileId] as const,
  // Iteration-based
  iterations: (sourceTableId: string) => ['transformations', 'iterations', sourceTableId] as const,
  iterationData: (iterationId: string, skip: number, limit: number) =>
    ['transformations', 'iteration-data', iterationId, skip, limit] as const,
  taskStatus: (taskId: string) => ['transformations', 'task-status', taskId] as const,
};

// ═══════════════════════════════════════════════════════════════════════════════
// Legacy File-Based Queries
// ═══════════════════════════════════════════════════════════════════════════════

export function useTransformationStatus(taskId: string | null) {
  return useQuery({
    queryKey: transformationKeys.status(taskId ?? ''),
    queryFn: () => getTransformationStatus(taskId!),
    enabled: !!taskId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === 'completed' || status === 'failed') return false;
      return 2000;
    },
  });
}

export function useTransformationDownload(fileId: string | null) {
  return useQuery({
    queryKey: transformationKeys.download(fileId ?? ''),
    queryFn: () => getTransformationDownload(fileId!),
    enabled: !!fileId,
  });
}

export function useTransformationResults(fileId: string | null) {
  return useQuery({
    queryKey: transformationKeys.results(fileId ?? ''),
    queryFn: () => getTransformationResults(fileId!),
    enabled: !!fileId,
  });
}

export function useApplyTransformation() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (req: ApplyTransformationRequest) => applyTransformation(req),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: transformationKeys.all });
      toast({
        title: 'Transformation Queued',
        description: `Task ${result.task_id.slice(0, 8)}… queued. Estimated ${result.estimated_duration_seconds ?? '?'}s.`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Transformation Failed',
        description: error.message || 'Failed to queue transformation task.',
        variant: 'destructive',
      });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════════
// Iteration-Based Hooks (Source Table → Transformation Table)
// ═══════════════════════════════════════════════════════════════════════════════

/** List all transformation iterations for a source table. */
export function useTransformationIterations(sourceTableId: string | null) {
  return useQuery({
    queryKey: transformationKeys.iterations(sourceTableId ?? ''),
    queryFn: () => listIterations(sourceTableId!),
    enabled: !!sourceTableId,
  });
}

/** Paginated data preview from a trn_* physical table. */
export function useIterationData(
  iterationId: string | null,
  skip = 0,
  limit = 100,
) {
  return useQuery({
    queryKey: transformationKeys.iterationData(iterationId ?? '', skip, limit),
    queryFn: () => getIterationData(iterationId!, skip, limit),
    enabled: !!iterationId,
  });
}

/** Poll Celery task status for a transformation (auto-refetch while running). */
export function useTransformationTaskStatus(taskId: string | null) {
  return useQuery({
    queryKey: transformationKeys.taskStatus(taskId ?? ''),
    queryFn: () => getTransformationTaskStatus(taskId!),
    enabled: !!taskId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === 'completed' || status === 'failed') return false;
      return 2000;
    },
  });
}

/** Queue a transformation iteration for a source table. */
export function useApplySourceTableTransformation() {
  const queryClient = useQueryClient();
  const { toast } = useToast();
  return useMutation({
    mutationFn: (req: ApplySourceTableTransformationRequest) =>
      applySourceTableTransformation(req),
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: transformationKeys.all });
      toast({
        title: 'Transformation Queued',
        description: result.message,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Transformation Failed',
        description: error.message || 'Failed to queue transformation.',
        variant: 'destructive',
      });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════════
// Ensure Staging + Data Modification
// ═══════════════════════════════════════════════════════════════════════════════

/** Ensure a staging (trn_*) table exists for a source table. */
export function useEnsureStaging() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ sourceTableId, projectId }: { sourceTableId: string; projectId: string }) =>
      ensureStaging(sourceTableId, projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: transformationKeys.all });
    },
  });
}

/** Update individual cells in a transformation table. */
export function useUpdateTransformationRows() {
  return useMutation({
    mutationFn: ({ iterationId, updates }: {
      iterationId: string;
      updates: { row_id: string; column: string; value: unknown }[];
    }) => updateTransformationRows(iterationId, updates),
  });
}

/** Format a column across all rows in a transformation table. */
export function useFormatTransformationColumn() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ iterationId, column, operation }: {
      iterationId: string;
      column: string;
      operation: string;
    }) => formatTransformationColumn(iterationId, column, operation),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: transformationKeys.all });
    },
  });
}
