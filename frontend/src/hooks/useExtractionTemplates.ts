/**
 * React Query hooks for Fusion Extraction Templates.
 *
 * Phase 6 of Reference Data Framework.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { extractionTemplatesApi } from '../lib/extraction-templates-api';
import type { FusionExtractionTemplateUpdate } from '../lib/extraction-templates-api';

// ── Query keys ─────────────────────────────────────────────────────────

export const templateKeys = {
  list: (filters?: { category?: string; bip_service?: string }) =>
    ['extractionTemplates', filters] as const,
  categories: () => ['extractionTemplateCategories'] as const,
  detail: (id: string) => ['extractionTemplate', id] as const,
};

// ── Hooks ──────────────────────────────────────────────────────────────

export function useExtractionTemplates(filters?: {
  category?: string;
  active_only?: boolean;
  bip_service?: string;
  include_sql?: boolean;
}) {
  return useQuery({
    queryKey: templateKeys.list(filters),
    queryFn: () => extractionTemplatesApi.listTemplates(filters),
    staleTime: 1000 * 60 * 10, // 10 min — seed data, rarely changes
  });
}

export function useExtractionTemplateCategories() {
  return useQuery({
    queryKey: templateKeys.categories(),
    queryFn: () => extractionTemplatesApi.getCategories(),
    staleTime: 1000 * 60 * 30, // 30 min
  });
}

export function useExtractionTemplate(id: string | undefined) {
  return useQuery({
    queryKey: templateKeys.detail(id ?? ''),
    queryFn: () => extractionTemplatesApi.getTemplate(id!),
    enabled: !!id,
  });
}

export function useUpdateExtractionTemplate() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: FusionExtractionTemplateUpdate }) =>
      extractionTemplatesApi.updateTemplate(id, data),
    onSuccess: (result) => {
      qc.invalidateQueries({ queryKey: templateKeys.detail(result.id) });
      qc.invalidateQueries({ queryKey: ['extractionTemplates'] });
    },
  });
}
