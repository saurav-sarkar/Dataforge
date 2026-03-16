/**
 * React Query hooks for Column Alias Groups.
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import * as aliasApi from '@/lib/column-alias-api';
import type { ColumnAliasGroupCreate, ColumnAliasGroupUpdate, AutoMapRequest } from '@/lib/column-alias-types';

export const aliasKeys = {
  groups: ['column-alias-groups'] as const,
  group: (id: string) => ['column-alias-group', id] as const,
};

export function useColumnAliasGroups() {
  return useQuery({
    queryKey: aliasKeys.groups,
    queryFn: aliasApi.listGroups,
    staleTime: 5 * 60_000,
  });
}

export function useColumnAliasGroup(groupId: string | undefined) {
  return useQuery({
    queryKey: aliasKeys.group(groupId ?? ''),
    queryFn: () => aliasApi.getGroup(groupId!),
    enabled: !!groupId,
    staleTime: 5 * 60_000,
  });
}

export function useCreateAliasGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ColumnAliasGroupCreate) => aliasApi.createGroup(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aliasKeys.groups });
    },
  });
}

export function useUpdateAliasGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: ColumnAliasGroupUpdate }) =>
      aliasApi.updateGroup(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aliasKeys.groups });
    },
  });
}

export function useDeleteAliasGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => aliasApi.deleteGroup(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aliasKeys.groups });
    },
  });
}

export function useAddAliasEntry() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ groupId, colName }: { groupId: string; colName: string }) =>
      aliasApi.addEntry(groupId, colName),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aliasKeys.groups });
    },
  });
}

export function useRemoveAliasEntry() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ groupId, entryId }: { groupId: string; entryId: string }) =>
      aliasApi.removeEntry(groupId, entryId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aliasKeys.groups });
    },
  });
}

export function useAutoMapColumns() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (req: AutoMapRequest) => aliasApi.autoMapColumns(req),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: aliasKeys.groups });
    },
  });
}
