/**
 * React Query hooks for Qualification & Profiling.
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import * as qualApi from '@/lib/qualification-api';
import type {
  QualifyFileRequest,
  QualificationRuleCreate,
  QualificationRuleUpdate,
  CloneRulesRequest,
  DecisionOverrideRequest,
} from '@/lib/qualification-types';

// ── Query Keys ────────────────────────────────────────────────

export const qualificationKeys = {
  profiles: ['qualification-profiles'] as const,
  profile: (fileId: string) => ['qualification-profile', fileId] as const,
  scores: (params?: Record<string, any>) => ['qualification-scores', params] as const,
  score: (fileId: string) => ['qualification-score', fileId] as const,
  rules: (entityTypeId?: string, loadMethod?: string) => ['qualification-rules', entityTypeId, loadMethod] as const,
  summary: (projectId: string) => ['qualification-summary', projectId] as const,
  taskStatus: (taskId: string) => ['qualification-task', taskId] as const,
  weightValidation: (entityTypeId: string, loadMethod?: string) => ['qualification-weights', entityTypeId, loadMethod] as const,
};

// ── Profile Hooks ─────────────────────────────────────────────

export function useQualificationProfile(fileId: string | undefined) {
  return useQuery({
    queryKey: qualificationKeys.profile(fileId ?? ''),
    queryFn: () => qualApi.getProfile(fileId!),
    enabled: !!fileId,
    staleTime: 30_000,
  });
}

// ── Score Hooks ───────────────────────────────────────────────

export function useQualificationScore(fileId: string | undefined) {
  return useQuery({
    queryKey: qualificationKeys.score(fileId ?? ''),
    queryFn: () => qualApi.getScore(fileId!),
    enabled: !!fileId,
    staleTime: 30_000,
  });
}

export function useQualificationScores(params: {
  project_id?: string;
  decision?: string;
  entity_type_id?: string;
  skip?: number;
  limit?: number;
} = {}) {
  return useQuery({
    queryKey: qualificationKeys.scores(params),
    queryFn: () => qualApi.listScores(params),
    enabled: !!params.project_id,
    staleTime: 30_000,
  });
}

// ── Rules Hooks ───────────────────────────────────────────────

export function useQualificationRules(entityTypeId?: string, loadMethod?: string) {
  return useQuery({
    queryKey: qualificationKeys.rules(entityTypeId, loadMethod),
    queryFn: () => qualApi.listRules({ entity_type_id: entityTypeId, load_method: loadMethod }),
    staleTime: 5 * 60_000,
  });
}

export function useWeightValidation(entityTypeId: string | undefined, loadMethod?: string) {
  return useQuery({
    queryKey: qualificationKeys.weightValidation(entityTypeId ?? '', loadMethod),
    queryFn: () => qualApi.validateWeights(entityTypeId!, loadMethod),
    enabled: !!entityTypeId,
    staleTime: 5 * 60_000,
  });
}

// ── Summary Hook ──────────────────────────────────────────────

export function useQualificationSummary(projectId: string | undefined) {
  return useQuery({
    queryKey: qualificationKeys.summary(projectId ?? ''),
    queryFn: () => qualApi.getSummary(projectId!),
    enabled: !!projectId,
    staleTime: 30_000,
  });
}

// ── Mutation Hooks ────────────────────────────────────────────

export function useQualifyFile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: QualifyFileRequest) => qualApi.qualifyFile(req),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: qualificationKeys.score(variables.file_id) });
      void qc.invalidateQueries({ queryKey: qualificationKeys.profile(variables.file_id) });
    },
  });
}

export function useQualifyBatch() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (args: { file_ids: string[]; entity_type_id?: string; project_id?: string; load_method?: string }) =>
      qualApi.qualifyBatch(args.file_ids, args.entity_type_id, args.project_id, args.load_method),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['qualification-scores'] });
    },
  });
}

export function useCreateRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: QualificationRuleCreate) => qualApi.createRule(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['qualification-rules'] });
    },
  });
}

export function useUpdateRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: QualificationRuleUpdate }) =>
      qualApi.updateRule(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['qualification-rules'] });
    },
  });
}

export function useDeleteRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => qualApi.deleteRule(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['qualification-rules'] });
    },
  });
}

export function useCloneRules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: CloneRulesRequest) => qualApi.cloneRules(req),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['qualification-rules'] });
    },
  });
}

export function useOverrideDecision() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ fileId, data }: { fileId: string; data: DecisionOverrideRequest }) =>
      qualApi.overrideDecision(fileId, data),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: qualificationKeys.score(variables.fileId) });
      void qc.invalidateQueries({ queryKey: ['qualification-scores'] });
    },
  });
}

// ── Task Polling Hook ─────────────────────────────────────────

export function useQualificationTaskStatus(taskId: string | undefined) {
  return useQuery({
    queryKey: qualificationKeys.taskStatus(taskId ?? ''),
    queryFn: () => qualApi.getTaskStatus(taskId!),
    enabled: !!taskId,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data && (data.status === 'SUCCESS' || data.status === 'FAILURE')) {
        return false; // Stop polling
      }
      return 2000; // Poll every 2s
    },
    staleTime: 0,
  });
}
