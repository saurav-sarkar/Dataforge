// ─── Entity Types TanStack Query Hook ──────────────────────────────────
// frontend/src/hooks/useEntityTypes.ts
// Provides reactive queries + mutations for entity type CRUD
// ────────────────────────────────────────────────────────────────────────

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useToast } from './use-toast';
import {
  listEntityTypes,
  getEntityType,
  createEntityType,
  updateEntityType,
  deleteEntityType,
  getEntityTypeTree,
  getEntityTypeChildren,
  type EntityTypeListParams,
  type EntityTypeCreate,
  type EntityTypeUpdate,
} from '../lib/entity-types-api';

// ─── Query Keys ────────────────────────────────────────────────────────

export const entityTypeKeys = {
  all: ['entity-types'] as const,
  lists: () => [...entityTypeKeys.all, 'list'] as const,
  list: (params: EntityTypeListParams) => [...entityTypeKeys.lists(), params] as const,
  details: () => [...entityTypeKeys.all, 'detail'] as const,
  detail: (id: string) => [...entityTypeKeys.details(), id] as const,
  tree: (params?: { erp_module_id?: string; erp_system_id?: string }) => [...entityTypeKeys.all, 'tree', params] as const,
  children: (id: string) => [...entityTypeKeys.all, 'children', id] as const,
};

// ─── List Query ────────────────────────────────────────────────────────

export function useEntityTypeList(params: EntityTypeListParams = {}, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: entityTypeKeys.list(params),
    queryFn: () => listEntityTypes(params),
    ...(options?.enabled !== undefined ? { enabled: options.enabled } : {}),
  });
}

// ─── Detail Query ──────────────────────────────────────────────────────

export function useEntityTypeDetail(id: string | null) {
  return useQuery({
    queryKey: entityTypeKeys.detail(id ?? ''),
    queryFn: () => getEntityType(id!),
    enabled: !!id,
  });
}

// ─── Tree Query ────────────────────────────────────────────────────────

export function useEntityTypeTree(params?: { erp_module_id?: string; erp_system_id?: string }) {
  return useQuery({
    queryKey: entityTypeKeys.tree(params),
    queryFn: () => getEntityTypeTree(params),
  });
}

// ─── Children Query ────────────────────────────────────────────────────

export function useEntityTypeChildren(id: string | null) {
  return useQuery({
    queryKey: entityTypeKeys.children(id ?? ''),
    queryFn: () => getEntityTypeChildren(id!),
    enabled: !!id,
  });
}

// ─── Create Mutation ───────────────────────────────────────────────────

export function useCreateEntityType() {
  const qc = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (payload: EntityTypeCreate) => createEntityType(payload),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: entityTypeKeys.all });
      toast({
        title: 'Entity type created',
        description: `${data.entity_name} (${data.entity_code}) added to catalog.`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Failed to create entity type',
        description: error.message,
        variant: 'destructive',
      });
    },
  });
}

// ─── Update Mutation ───────────────────────────────────────────────────

export function useUpdateEntityType() {
  const qc = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: EntityTypeUpdate }) =>
      updateEntityType(id, payload),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: entityTypeKeys.all });
      toast({
        title: 'Entity type updated',
        description: `${data.entity_name} saved successfully.`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Failed to update entity type',
        description: error.message,
        variant: 'destructive',
      });
    },
  });
}

// ─── Delete Mutation ───────────────────────────────────────────────────

export function useDeleteEntityType() {
  const qc = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => deleteEntityType(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: entityTypeKeys.all });
      toast({
        title: 'Entity type deleted',
        description: 'Entity type removed from catalog.',
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Failed to delete entity type',
        description: error.message,
        variant: 'destructive',
      });
    },
  });
}
