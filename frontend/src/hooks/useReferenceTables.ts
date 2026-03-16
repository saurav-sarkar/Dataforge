// ═══════════════════════════════════════════════════════════
// Reference Tables — React Query Hook
// Fetches reference table definitions from the table registry
// ═══════════════════════════════════════════════════════════

import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '@/lib/api'
import type { ReferenceTableInfo } from '@/lib/schema-mapping-types'

const PREFIX = '/oracle-fusion/table-registry'

export const referenceTableKeys = {
  all: ['reference-tables'] as const,
  list: (projectId: string) => ['reference-tables', 'list', projectId] as const,
  detail: (id: string) => ['reference-tables', 'detail', id] as const,
  columns: (id: string) => ['reference-tables', 'columns', id] as const,
}

interface ReferenceTableListItem {
  id: string
  table_name: string
  display_name: string | null
  reference_type: string
  row_count?: number
  column_count?: number
  is_active: boolean
}

/** List all reference tables for a project */
export function useReferenceTables(projectId: string | null) {
  return useQuery({
    queryKey: referenceTableKeys.list(projectId ?? ''),
    queryFn: () =>
      apiFetch<ReferenceTableListItem[]>(`${PREFIX}/reference-data/tables`, {
        params: { project_id: projectId! },
      }),
    enabled: !!projectId,
    staleTime: 60_000,
  })
}

/** Get a single reference table with its columns */
export function useReferenceTableDetail(tableId: string | null) {
  return useQuery({
    queryKey: referenceTableKeys.detail(tableId ?? ''),
    queryFn: () =>
      apiFetch<ReferenceTableInfo>(`${PREFIX}/reference-data/tables/${tableId}`),
    enabled: !!tableId,
    staleTime: 60_000,
  })
}

/** Get columns for a reference table */
export function useReferenceTableColumns(tableId: string | null) {
  return useQuery({
    queryKey: referenceTableKeys.columns(tableId ?? ''),
    queryFn: async () => {
      const detail = await apiFetch<{ columns: { name: string; type?: string }[] }>(
        `${PREFIX}/reference-data/tables/${tableId}`
      )
      return detail.columns ?? []
    },
    enabled: !!tableId,
    staleTime: 60_000,
  })
}
