/**
 * React Query hooks for Crosswalk Mapping.
 *
 * Phase 4 of Reference Data Framework.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { crosswalksApi } from '../lib/crosswalks-api';
import type {
  CrosswalkSetCreate,
  CrosswalkSetUpdate,
  CrosswalkRuleCreate,
  CrosswalkRuleUpdate,
  CrosswalkRuleApprove,
  CrosswalkRuleBulkApprove,
  CrosswalkRuleBulkCreate,
} from '../lib/crosswalks-api';

// ── Query keys ─────────────────────────────────────────────────────────

export const crosswalkKeys = {
  sets: (projectId: string) => ['crosswalkSets', projectId] as const,
  set: (id: string) => ['crosswalkSet', id] as const,
  setStats: (id: string) => ['crosswalkSetStats', id] as const,
  rules: (setId: string) => ['crosswalkRules', setId] as const,
  rule: (id: string) => ['crosswalkRule', id] as const,
};

// ── Set hooks ──────────────────────────────────────────────────────────

export function useCrosswalkSets(
  projectId: string | undefined,
  filters?: { status?: string; object_name?: string; search?: string },
) {
  return useQuery({
    queryKey: [...crosswalkKeys.sets(projectId ?? ''), filters],
    queryFn: () =>
      crosswalksApi.listSets({
        project_id: projectId!,
        ...filters,
      }),
    enabled: !!projectId,
  });
}

export function useCrosswalkSet(setId: string | undefined) {
  return useQuery({
    queryKey: crosswalkKeys.set(setId ?? ''),
    queryFn: () => crosswalksApi.getSet(setId!),
    enabled: !!setId,
  });
}

export function useCrosswalkSetStats(setId: string | undefined) {
  return useQuery({
    queryKey: crosswalkKeys.setStats(setId ?? ''),
    queryFn: () => crosswalksApi.getSetStats(setId!),
    enabled: !!setId,
  });
}

export function useCreateCrosswalkSet() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CrosswalkSetCreate) => crosswalksApi.createSet(data),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.sets(variables.project_id) });
    },
  });
}

export function useUpdateCrosswalkSet() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: CrosswalkSetUpdate }) =>
      crosswalksApi.updateSet(id, data),
    onSuccess: (result) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.sets(result.project_id) });
      qc.invalidateQueries({ queryKey: crosswalkKeys.set(result.id) });
    },
  });
}

export function useDeleteCrosswalkSet() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (params: { id: string; projectId: string }) =>
      crosswalksApi.deleteSet(params.id),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.sets(variables.projectId) });
    },
  });
}

// ── Rule hooks ─────────────────────────────────────────────────────────

export function useCrosswalkRules(
  setId: string | undefined,
  filters?: {
    approval_status?: string;
    unmapped_only?: boolean;
    search?: string;
    skip?: number;
    limit?: number;
  },
) {
  return useQuery({
    queryKey: [...crosswalkKeys.rules(setId ?? ''), filters],
    queryFn: () => crosswalksApi.listRules(setId!, filters),
    enabled: !!setId,
  });
}

export function useCreateCrosswalkRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ setId, data }: { setId: string; data: CrosswalkRuleCreate }) =>
      crosswalksApi.createRule(setId, data),
    onSuccess: (result) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.rules(result.crosswalk_set_id) });
      qc.invalidateQueries({ queryKey: crosswalkKeys.setStats(result.crosswalk_set_id) });
    },
  });
}

export function useBulkCreateCrosswalkRules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ setId, data }: { setId: string; data: CrosswalkRuleBulkCreate }) =>
      crosswalksApi.bulkCreateRules(setId, data),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.rules(variables.setId) });
      qc.invalidateQueries({ queryKey: crosswalkKeys.setStats(variables.setId) });
    },
  });
}

export function useUpdateCrosswalkRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (variables: {
      ruleId: string;
      data: CrosswalkRuleUpdate;
      setId: string;
    }) => crosswalksApi.updateRule(variables.ruleId, variables.data),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.rules(variables.setId) });
      qc.invalidateQueries({ queryKey: crosswalkKeys.setStats(variables.setId) });
    },
  });
}

export function useDeleteCrosswalkRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (variables: { ruleId: string; setId: string }) =>
      crosswalksApi.deleteRule(variables.ruleId),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.rules(variables.setId) });
      qc.invalidateQueries({ queryKey: crosswalkKeys.setStats(variables.setId) });
    },
  });
}

// ── Approval hooks ─────────────────────────────────────────────────────

export function useApproveCrosswalkRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      ruleId,
      data,
    }: {
      ruleId: string;
      data: CrosswalkRuleApprove;
      setId: string;
    }) => crosswalksApi.approveRule(ruleId, data),
    onSuccess: (result) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.rules(result.crosswalk_set_id) });
      qc.invalidateQueries({ queryKey: crosswalkKeys.setStats(result.crosswalk_set_id) });
    },
  });
}

export function useBulkApproveCrosswalkRules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (variables: { data: CrosswalkRuleBulkApprove; setId: string }) =>
      crosswalksApi.bulkApproveRules(variables.data),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: crosswalkKeys.rules(variables.setId) });
      qc.invalidateQueries({ queryKey: crosswalkKeys.setStats(variables.setId) });
    },
  });
}
