// ─── ERP Modules TanStack Query Hooks ─────────────────────────────────
// frontend/src/hooks/useERPModules.ts
// Provides reactive queries + mutations for ERP Module CRUD
// ────────────────────────────────────────────────────────────────────────

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useToast } from './use-toast';
import {
  listERPModules,
  createERPModule,
  updateERPModule,
  deleteERPModule,
  type ERPModuleListParams,
  type ERPModuleCreate,
  type ERPModuleUpdate,
} from '../lib/erp-modules-api';

// ─── Query Keys ────────────────────────────────────────────────────────

export const erpModuleKeys = {
  all: ['erp-modules'] as const,
  lists: () => [...erpModuleKeys.all, 'list'] as const,
  list: (params: ERPModuleListParams) => [...erpModuleKeys.lists(), params] as const,
  details: () => [...erpModuleKeys.all, 'detail'] as const,
  detail: (id: string) => [...erpModuleKeys.details(), id] as const,
};

// ─── List Query ────────────────────────────────────────────────────────

export function useERPModuleList(params: ERPModuleListParams = {}, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: erpModuleKeys.list(params),
    queryFn: () => listERPModules(params),
    ...(options?.enabled !== undefined ? { enabled: options.enabled } : {}),
  });
}

// ─── Create Mutation ───────────────────────────────────────────────────

export function useCreateERPModule() {
  const qc = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (payload: ERPModuleCreate) => createERPModule(payload),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: erpModuleKeys.all });
      toast({
        title: 'Module created',
        description: `${data.module_name} (${data.module_code}) added.`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Failed to create module',
        description: error.message,
        variant: 'destructive',
      });
    },
  });
}

// ─── Update Mutation ───────────────────────────────────────────────────

export function useUpdateERPModule() {
  const qc = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: ERPModuleUpdate }) =>
      updateERPModule(id, payload),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: erpModuleKeys.all });
      toast({
        title: 'Module updated',
        description: `${data.module_name} saved successfully.`,
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Failed to update module',
        description: error.message,
        variant: 'destructive',
      });
    },
  });
}

// ─── Delete Mutation ───────────────────────────────────────────────────

export function useDeleteERPModule() {
  const qc = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (id: string) => deleteERPModule(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: erpModuleKeys.all });
      toast({
        title: 'Module deleted',
        description: 'ERP module removed.',
      });
    },
    onError: (error: Error) => {
      toast({
        title: 'Failed to delete module',
        description: error.message,
        variant: 'destructive',
      });
    },
  });
}
