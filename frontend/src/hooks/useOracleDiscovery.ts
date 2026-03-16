// ============================================================================
// DataForge AI — React Query Hooks for Oracle Discovery
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  discoveryApi,
  type StartDiscoveryRequest,
  type ReviewResultRequest,
  type BulkReviewRequest,
  type CommitDiscoveryRequest,
} from '../lib/oracle-discovery-api';

// ─── Query Keys ─────────────────────────────────────────────────────────────

export const discoveryKeys = {
  runs: (params?: { project_id?: string; status?: string }) =>
    ['discovery-runs', params] as const,
  run: (id: string) => ['discovery-run', id] as const,
  results: (runId: string, params?: { action?: string; review_status?: string }) =>
    ['discovery-results', runId, params] as const,
  summary: (runId: string) => ['discovery-summary', runId] as const,
  diffReport: (runId: string) => ['discovery-diff', runId] as const,
};

// ═══════════════════════════════════════════════════════════════════════════
// DISCOVERY RUNS
// ═══════════════════════════════════════════════════════════════════════════

/** List discovery runs with optional project/status filter */
export function useDiscoveryRuns(params?: {
  project_id?: string;
  status?: string;
  skip?: number;
  limit?: number;
}) {
  return useQuery({
    queryKey: discoveryKeys.runs(params),
    queryFn: () => discoveryApi.listRuns(params),
    enabled: !!params?.project_id,
  });
}

/** Get a single discovery run by ID */
export function useDiscoveryRun(runId: string | undefined) {
  return useQuery({
    queryKey: discoveryKeys.run(runId ?? ''),
    queryFn: () => discoveryApi.getRun(runId!),
    enabled: !!runId,
  });
}

/** Poll a discovery run while it's in progress */
export function useDiscoveryRunPolling(runId: string | undefined, isActive: boolean) {
  return useQuery({
    queryKey: discoveryKeys.run(runId ?? ''),
    queryFn: () => discoveryApi.getRun(runId!),
    enabled: !!runId && isActive,
    refetchInterval: isActive ? 3000 : false,
  });
}

/** Start a new discovery run */
export function useStartDiscovery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: StartDiscoveryRequest) => discoveryApi.startRun(data),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['discovery-runs'] });
    },
  });
}

/** Cancel a discovery run */
export function useCancelDiscovery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (runId: string) => discoveryApi.cancelRun(runId),
    onSuccess: (_res, runId) => {
      void queryClient.invalidateQueries({ queryKey: discoveryKeys.run(runId) });
      void queryClient.invalidateQueries({ queryKey: ['discovery-runs'] });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// DISCOVERY RESULTS
// ═══════════════════════════════════════════════════════════════════════════

/** Get results for a discovery run */
export function useDiscoveryResults(
  runId: string | undefined,
  params?: { action?: string; review_status?: string; skip?: number; limit?: number },
) {
  return useQuery({
    queryKey: discoveryKeys.results(runId ?? '', params),
    queryFn: () => discoveryApi.getResults(runId!, params),
    enabled: !!runId,
  });
}

/** Get summary stats for a discovery run */
export function useDiscoverySummary(runId: string | undefined) {
  return useQuery({
    queryKey: discoveryKeys.summary(runId ?? ''),
    queryFn: () => discoveryApi.getSummary(runId!),
    enabled: !!runId,
  });
}

/** Review a single discovery result */
export function useReviewResult() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      runId,
      resultId,
      data,
    }: {
      runId: string;
      resultId: string;
      data: ReviewResultRequest;
    }) => discoveryApi.reviewResult(runId, resultId, data),
    onSuccess: (_res, variables) => {
      void queryClient.invalidateQueries({
        queryKey: ['discovery-results', variables.runId],
      });
      void queryClient.invalidateQueries({
        queryKey: discoveryKeys.summary(variables.runId),
      });
    },
  });
}

/** Bulk review multiple results */
export function useBulkReview() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, data }: { runId: string; data: BulkReviewRequest }) =>
      discoveryApi.bulkReview(runId, data),
    onSuccess: (_res, variables) => {
      void queryClient.invalidateQueries({
        queryKey: ['discovery-results', variables.runId],
      });
      void queryClient.invalidateQueries({
        queryKey: discoveryKeys.summary(variables.runId),
      });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// COMMIT & DIFF
// ═══════════════════════════════════════════════════════════════════════════

/** Commit approved discovery results */
export function useCommitDiscovery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, data }: { runId: string; data: CommitDiscoveryRequest }) =>
      discoveryApi.commitRun(runId, data),
    onSuccess: (_res, variables) => {
      void queryClient.invalidateQueries({
        queryKey: discoveryKeys.run(variables.runId),
      });
      void queryClient.invalidateQueries({
        queryKey: ['discovery-results', variables.runId],
      });
      void queryClient.invalidateQueries({
        queryKey: discoveryKeys.summary(variables.runId),
      });
    },
  });
}

/** Get diff report for a discovery run */
export function useDiscoveryDiffReport(runId: string | undefined) {
  return useQuery({
    queryKey: discoveryKeys.diffReport(runId ?? ''),
    queryFn: () => discoveryApi.getDiffReport(runId!),
    enabled: !!runId,
  });
}

/** Preview (dry-run) discovery */
export function useDiscoveryPreview() {
  return useMutation({
    mutationFn: discoveryApi.preview,
  });
}
