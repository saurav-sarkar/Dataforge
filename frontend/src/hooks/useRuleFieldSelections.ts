// ============================================================================
// DataForge AI — Rule Field Selection React Query Hooks
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  getRequiredFields,
  getSuggestions,
  listSelections,
  upsertSelection,
  getSourceColumns,
  type RuleFieldSelectionCreate,
} from '../lib/rule-field-selection-api';

// ─── Query Key Factory ──────────────────────────────────────────────────────

export const fieldSelectionKeys = {
  all: ['rule-field-selections'] as const,
  requiredFields: (ruleId: string) =>
    [...fieldSelectionKeys.all, 'required-fields', ruleId] as const,
  suggestions: (ruleId: string, sourceTableId: string) =>
    [...fieldSelectionKeys.all, 'suggestions', ruleId, sourceTableId] as const,
  selections: (projectId: string, sourceTableId: string) =>
    [...fieldSelectionKeys.all, 'selections', projectId, sourceTableId] as const,
  sourceColumns: (sourceTableId: string) =>
    [...fieldSelectionKeys.all, 'source-columns', sourceTableId] as const,
};

// ─── Required Fields for a Rule ──────────────────────────────────────────────

export function useRequiredFields(ruleId: string | null | undefined) {
  return useQuery({
    queryKey: fieldSelectionKeys.requiredFields(ruleId ?? ''),
    queryFn: () => getRequiredFields(ruleId!),
    enabled: !!ruleId,
    staleTime: 120_000,
  });
}

// ─── Auto-Suggestions (thesaurus) ────────────────────────────────────────────

export function useFieldSuggestions(
  ruleId: string | null | undefined,
  sourceTableId: string | null | undefined,
) {
  return useQuery({
    queryKey: fieldSelectionKeys.suggestions(ruleId ?? '', sourceTableId ?? ''),
    queryFn: () => getSuggestions(ruleId!, sourceTableId!),
    enabled: !!ruleId && !!sourceTableId,
    staleTime: 120_000,
  });
}

// ─── List All Selections for Project + Source Table ──────────────────────────

export function useFieldSelections(
  projectId: string | null | undefined,
  sourceTableId: string | null | undefined,
) {
  return useQuery({
    queryKey: fieldSelectionKeys.selections(projectId ?? '', sourceTableId ?? ''),
    queryFn: () => listSelections(projectId!, sourceTableId!),
    enabled: !!projectId && !!sourceTableId,
    staleTime: 30_000,
  });
}

// ─── Source Table Columns ────────────────────────────────────────────────────

export function useSourceColumns(sourceTableId: string | null | undefined) {
  return useQuery({
    queryKey: fieldSelectionKeys.sourceColumns(sourceTableId ?? ''),
    queryFn: () => getSourceColumns(sourceTableId!),
    enabled: !!sourceTableId,
    staleTime: 120_000,
  });
}

// ─── Upsert (Create/Update) Mutation ─────────────────────────────────────────

export function useUpsertFieldSelection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: RuleFieldSelectionCreate) => upsertSelection(body),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({
        queryKey: fieldSelectionKeys.selections(variables.project_id, variables.source_table_id),
      });
    },
  });
}
