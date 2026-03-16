// ============================================================================
// DataForge AI — Source Table Management React Query Hooks
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { sourceTablesApi } from '../lib/source-tables-api';

export function useSourceTableList(params?: { project_id?: string; is_active?: boolean }) {
  return useQuery({
    queryKey: ['source-tables', params],
    queryFn: () => sourceTablesApi.list(params),
    enabled: !!params?.project_id,
  });
}

export function useSourceTableDetail(id: string | undefined) {
  return useQuery({
    queryKey: ['source-table-detail', id],
    queryFn: () => sourceTablesApi.getDetails(id!),
    enabled: !!id,
  });
}

export function useSourceTableData(
  id: string | undefined,
  page: number,
  pageSize: number,
  sortColumn?: string,
  sortDir?: string,
) {
  return useQuery({
    queryKey: ['source-table-data', id, page, pageSize, sortColumn, sortDir],
    queryFn: () => sourceTablesApi.getData(id!, page, pageSize, sortColumn, sortDir),
    enabled: !!id,
  });
}

export function useSourceTableSchema(id: string | undefined) {
  return useQuery({
    queryKey: ['source-table-schema', id],
    queryFn: () => sourceTablesApi.getSchema(id!),
    enabled: !!id,
  });
}

export function useSourceTableStats(id: string | undefined) {
  return useQuery({
    queryKey: ['source-table-stats', id],
    queryFn: () => sourceTablesApi.getStats(id!),
    enabled: !!id,
  });
}

export function useAddColumn() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, col }: { id: string; col: { name: string; data_type: string; nullable?: boolean; default_value?: string } }) =>
      sourceTablesApi.addColumn(id, col),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['source-table-schema'] });
      qc.invalidateQueries({ queryKey: ['source-table-detail'] });
      qc.invalidateQueries({ queryKey: ['source-table-stats'] });
      qc.invalidateQueries({ queryKey: ['source-table-data'] });
    },
  });
}

export function useRenameColumn() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, oldName, newName }: { id: string; oldName: string; newName: string }) =>
      sourceTablesApi.renameColumn(id, oldName, newName),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['source-table-schema'] });
      qc.invalidateQueries({ queryKey: ['source-table-detail'] });
      qc.invalidateQueries({ queryKey: ['source-table-data'] });
    },
  });
}

export function useChangeColumnType() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, colName, newType }: { id: string; colName: string; newType: string }) =>
      sourceTablesApi.changeColumnType(id, colName, newType),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['source-table-schema'] });
      qc.invalidateQueries({ queryKey: ['source-table-detail'] });
      qc.invalidateQueries({ queryKey: ['source-table-data'] });
    },
  });
}

export function useDropColumn() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, colName }: { id: string; colName: string }) =>
      sourceTablesApi.dropColumn(id, colName),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['source-table-schema'] });
      qc.invalidateQueries({ queryKey: ['source-table-detail'] });
      qc.invalidateQueries({ queryKey: ['source-table-stats'] });
      qc.invalidateQueries({ queryKey: ['source-table-data'] });
    },
  });
}

export function useReorderColumns() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, orderedNames }: { id: string; orderedNames: string[] }) =>
      sourceTablesApi.reorderColumns(id, orderedNames),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['source-table-schema'] });
      qc.invalidateQueries({ queryKey: ['source-table-detail'] });
      qc.invalidateQueries({ queryKey: ['source-table-data'] });
    },
  });
}

export function useDropTable() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, force }: { id: string; force?: boolean }) =>
      sourceTablesApi.dropTable(id, force),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['source-tables'] });
    },
  });
}

export function useUpdateRows() {
  return useMutation({
    mutationFn: ({ id, updates }: { id: string; updates: { row_id: string; column: string; value: unknown }[] }) =>
      sourceTablesApi.updateRows(id, updates),
    // No cache invalidation — cell is already updated in grid local state
  });
}

export function useFormatColumn() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, column, operation }: { id: string; column: string; operation: string }) =>
      sourceTablesApi.formatColumn(id, column, operation),
    onSuccess: () => {
      // Refetch data to show server-applied formatting across ALL rows
      qc.invalidateQueries({ queryKey: ['source-table-data'] });
    },
  });
}
