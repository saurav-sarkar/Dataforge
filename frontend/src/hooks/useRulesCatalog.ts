// ============================================================================
// DataForge AI — React Query Hooks for Rules Catalog
// Global rules, categories, scopes + project rule associations
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  rulesCatalogApi, ruleCategoriesApi, ruleScopesApi, projectRulesExtApi,
} from '../lib/rules-api';
import type {
  RuleCreate, RuleUpdate, RuleListParams,
  RuleCategoryCreate, RuleCategoryUpdate, RuleCategoryListParams,
  RuleScopeCreate, RuleScopeUpdate, RuleScopeListParams,
  ProjectRuleListParams,
} from '../lib/rules-types';
import type { ProjectRuleCreate, BulkProjectRuleCreate } from '../lib/project-types';

// ─── Query Keys ─────────────────────────────────────────────────────────────

export const ruleKeys = {
  all: ['rules'] as const,
  list: (params?: RuleListParams) => ['rules', 'list', params] as const,
  detail: (id: string) => ['rules', 'detail', id] as const,
  statistics: ['rules', 'statistics'] as const,
  handlerCoverage: ['rules', 'handlerCoverage'] as const,
};

export const categoryKeys = {
  all: ['ruleCategories'] as const,
  list: (params?: RuleCategoryListParams) => ['ruleCategories', 'list', params] as const,
  detail: (id: string) => ['ruleCategories', 'detail', id] as const,
  statistics: ['ruleCategories', 'statistics'] as const,
};

export const scopeKeys = {
  all: ['ruleScopes'] as const,
  list: (params?: RuleScopeListParams) => ['ruleScopes', 'list', params] as const,
  detail: (id: string) => ['ruleScopes', 'detail', id] as const,
};

export const projectRuleKeys = {
  byProject: (projectId: string) => ['projectRulesExt', projectId] as const,
  summary: (projectId: string) => ['projectRulesExt', projectId, 'summary'] as const,
};

// ═══════════════════════════════════════════════════════════════════════════
// RULES — Queries
// ═══════════════════════════════════════════════════════════════════════════

export function useRules(params: RuleListParams = {}) {
  return useQuery({
    queryKey: ruleKeys.list(params),
    queryFn: () => rulesCatalogApi.list(params),
  });
}

export function useRule(id: string | undefined) {
  return useQuery({
    queryKey: ruleKeys.detail(id ?? ''),
    queryFn: () => rulesCatalogApi.get(id!),
    enabled: !!id,
  });
}

export function useHandlerCoverage() {
  return useQuery({
    queryKey: ruleKeys.handlerCoverage,
    queryFn: () => rulesCatalogApi.handlerCoverage(),
    staleTime: 5 * 60 * 1000, // stable data — refresh every 5 min
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// RULES — Mutations
// ═══════════════════════════════════════════════════════════════════════════

export function useCreateRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: RuleCreate) => rulesCatalogApi.create(data),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ruleKeys.all }); },
  });
}

export function useUpdateRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RuleUpdate }) => rulesCatalogApi.update(id, data),
    onSuccess: (_, { id }) => {
      void qc.invalidateQueries({ queryKey: ruleKeys.all });
      void qc.invalidateQueries({ queryKey: ruleKeys.detail(id) });
    },
  });
}

export function useDeleteRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => rulesCatalogApi.delete(id),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ruleKeys.all }); },
  });
}

export function useCloneRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => rulesCatalogApi.clone(id),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ruleKeys.all }); },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// CATEGORIES — Queries
// ═══════════════════════════════════════════════════════════════════════════

export function useRuleCategories(params: RuleCategoryListParams = {}) {
  return useQuery({
    queryKey: categoryKeys.list(params),
    queryFn: () => ruleCategoriesApi.list(params),
  });
}

export function useCategoryStatistics() {
  return useQuery({
    queryKey: categoryKeys.statistics,
    queryFn: () => ruleCategoriesApi.statistics(),
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// CATEGORIES — Mutations
// ═══════════════════════════════════════════════════════════════════════════

export function useCreateCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: RuleCategoryCreate) => ruleCategoriesApi.create(data),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: categoryKeys.all }); },
  });
}

export function useUpdateCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RuleCategoryUpdate }) => ruleCategoriesApi.update(id, data),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: categoryKeys.all }); },
  });
}

export function useDeleteCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => ruleCategoriesApi.delete(id),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: categoryKeys.all }); },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// SCOPES — Queries
// ═══════════════════════════════════════════════════════════════════════════

export function useRuleScopes(params: RuleScopeListParams = {}) {
  return useQuery({
    queryKey: scopeKeys.list(params),
    queryFn: () => ruleScopesApi.list(params),
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// SCOPES — Mutations
// ═══════════════════════════════════════════════════════════════════════════

export function useCreateScope() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: RuleScopeCreate) => ruleScopesApi.create(data),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: scopeKeys.all }); },
  });
}

export function useUpdateScope() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RuleScopeUpdate }) => ruleScopesApi.update(id, data),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: scopeKeys.all }); },
  });
}

export function useDeleteScope() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => ruleScopesApi.delete(id),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: scopeKeys.all }); },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// PROJECT RULES (extended) — Queries
// ═══════════════════════════════════════════════════════════════════════════

export function useProjectRulesExt(projectId: string | undefined, params: ProjectRuleListParams = {}) {
  return useQuery({
    queryKey: projectRuleKeys.byProject(projectId ?? ''),
    queryFn: () => projectRulesExtApi.listByProject(projectId!, params),
    enabled: !!projectId,
  });
}

export function useProjectRulesSummary(projectId: string | undefined) {
  return useQuery({
    queryKey: projectRuleKeys.summary(projectId ?? ''),
    queryFn: () => projectRulesExtApi.summary(projectId!),
    enabled: !!projectId,
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// PROJECT RULES (extended) — Mutations
// ═══════════════════════════════════════════════════════════════════════════

export function useAddProjectRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ProjectRuleCreate) => projectRulesExtApi.create(data),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: projectRuleKeys.byProject(vars.project_id) });
      void qc.invalidateQueries({ queryKey: ['projectRules', vars.project_id] });
    },
  });
}

export function useBulkAddProjectRules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: BulkProjectRuleCreate) => projectRulesExtApi.bulkCreate(data),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: projectRuleKeys.byProject(vars.project_id) });
      void qc.invalidateQueries({ queryKey: ['projectRules', vars.project_id] });
    },
  });
}

export function useUpdateProjectRuleExt() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ProjectRuleCreate> }) =>
      projectRulesExtApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['projectRulesExt'] });
      void qc.invalidateQueries({ queryKey: ['projectRules'] });
    },
  });
}

export function useRemoveProjectRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => projectRulesExtApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['projectRulesExt'] });
      void qc.invalidateQueries({ queryKey: ['projectRules'] });
    },
  });
}
