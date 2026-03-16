// ============================================================================
// DataForge AI — Source Table Rule Execution React Query Hooks
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  sourceTableRulesApi,
  type RuleExecutionRequest,
} from '../lib/source-table-rules-api';
import { rulesCatalogApi } from '../lib/rules-api';

// ─── Query Key Factory ──────────────────────────────────────────────────────

export const ruleExecKeys = {
  all: ['source-table-rules'] as const,
  applicable: (entityType: string) => [...ruleExecKeys.all, 'applicable', entityType] as const,
  status: (taskId: string) => [...ruleExecKeys.all, 'status', taskId] as const,
  queue: () => [...ruleExecKeys.all, 'queue'] as const,
  runs: (sourceTableId: string) => [...ruleExecKeys.all, 'runs', sourceTableId] as const,
  runDetail: (runId: string) => [...ruleExecKeys.all, 'run-detail', runId] as const,
  columnSummary: (runId: string) => [...ruleExecKeys.all, 'column-summary', runId] as const,
  columnRules: (runId: string, fieldName: string) =>
    [...ruleExecKeys.all, 'column-rules', runId, fieldName] as const,
  executionDetails: (executionId: string) =>
    [...ruleExecKeys.all, 'execution-details', executionId] as const,
};

// ─── Applicable Rules for Entity Type ────────────────────────────────────────

export function useApplicableRules(
  entityType: string | null | undefined,
  pipelineStage?: 'CLEANSING' | 'TRANSFORMATION',
  projectId?: string | null,
) {
  const stage = pipelineStage ?? 'CLEANSING';
  return useQuery({
    queryKey: [...ruleExecKeys.applicable(entityType ?? ''), stage, projectId ?? ''],
    queryFn: () => rulesCatalogApi.list({
      entity_type: entityType!,
      status: 'ACTIVE',
      limit: 200,
      pipeline_stage: stage,
      project_id: projectId ?? undefined,
    }),
    enabled: !!entityType,
    staleTime: 60_000,
  });
}

// ─── Poll Celery Task Progress (1.5s until terminal) ────────────────────────

export function useRuleExecutionStatus(taskId: string | null | undefined) {
  return useQuery({
    queryKey: ruleExecKeys.status(taskId ?? ''),
    queryFn: () => sourceTableRulesApi.getStatus(taskId!),
    enabled: !!taskId,
    refetchInterval: (query) => {
      const state = query.state.data?.state;
      if (state === 'SUCCESS' || state === 'FAILURE') return false;
      return 1500;
    },
  });
}

// ─── Queue Status ───────────────────────────────────────────────────────────

export function useRuleQueueStatus() {
  return useQuery({
    queryKey: ruleExecKeys.queue(),
    queryFn: () => sourceTableRulesApi.getQueueStatus(),
    staleTime: 10_000,
  });
}

// ─── List Runs for Source Table ─────────────────────────────────────────────

export function useRuleExecutionRuns(sourceTableId: string | null | undefined) {
  return useQuery({
    queryKey: ruleExecKeys.runs(sourceTableId ?? ''),
    queryFn: () => sourceTableRulesApi.getRuns(sourceTableId!),
    enabled: !!sourceTableId,
  });
}

// ─── Single Run Detail ─────────────────────────────────────────────────────

export function useRuleRunDetail(runId: string | null | undefined) {
  return useQuery({
    queryKey: ruleExecKeys.runDetail(runId ?? ''),
    queryFn: () => sourceTableRulesApi.getRunDetail(runId!),
    enabled: !!runId,
  });
}

// ─── Column-level Summary ──────────────────────────────────────────────────

export function useColumnSummary(runId: string | null | undefined) {
  return useQuery({
    queryKey: ruleExecKeys.columnSummary(runId ?? ''),
    queryFn: () => sourceTableRulesApi.getColumnSummary(runId!),
    enabled: !!runId,
  });
}

// ─── Per-Column Rule Detail ────────────────────────────────────────────────

export function useColumnRules(
  runId: string | null | undefined,
  fieldName: string | null | undefined,
) {
  return useQuery({
    queryKey: ruleExecKeys.columnRules(runId ?? '', fieldName ?? ''),
    queryFn: () => sourceTableRulesApi.getColumnRules(runId!, fieldName!),
    enabled: !!runId && !!fieldName,
  });
}

// ─── Execution Details (per-row before/after) ─────────────────────────────

export function useExecutionDetails(executionId: string | null | undefined) {
  return useQuery({
    queryKey: ruleExecKeys.executionDetails(executionId ?? ''),
    queryFn: () => sourceTableRulesApi.getExecutionDetails(executionId!),
    enabled: !!executionId,
  });
}

// ─── Execute Rules Mutation ────────────────────────────────────────────────

export function useExecuteRules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: RuleExecutionRequest) => sourceTableRulesApi.execute(req),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: ruleExecKeys.runs(variables.source_table_id) });
      qc.invalidateQueries({ queryKey: ruleExecKeys.queue() });
    },
  });
}

// ─── Retry Run Mutation ────────────────────────────────────────────────────

export function useRetryRun() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (runId: string) => sourceTableRulesApi.retry(runId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ruleExecKeys.all });
    },
  });
}

// ─── Create Issues from Run Mutation ─────────────────────────────────────

export function useCreateIssuesFromRun() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, createdBy }: { runId: string; createdBy: string }) =>
      sourceTableRulesApi.createIssuesFromRun(runId, createdBy),
    onSuccess: () => {
      // Invalidate issues queries so GovernancePage picks up new issues
      qc.invalidateQueries({ queryKey: ['governance', 'issues'] });
    },
  });
}
