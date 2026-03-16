/**
 * Wave Scope Hooks
 * ─────────────────────────────────────────────────────────────────────────────
 * TanStack Query hooks for Wave-OpCo and Wave-Entity assignment management.
 * Provides queries and mutations with automatic cache invalidation.
 *
 * File: frontend/src/hooks/useWaveScope.ts
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useToast } from './use-toast';
import {
  waveOpCoApi,
  waveEntityApi,
  type WaveOpCoAssignmentCreate,
  type WaveOpCoAssignmentBulkCreate,
  type WaveOpCoAssignmentUpdate,
  type WaveEntityAssignmentCreate,
  type WaveEntityAssignmentBulkCreate,
  type WaveEntityAssignmentUpdate,
} from '@/lib/wave-scope-api';

// ═══════════════════════════════════════════════════════════════════════════════
// QUERY KEYS
// ═══════════════════════════════════════════════════════════════════════════════

export const waveScopeKeys = {
  // OpCo assignment keys
  opcos: (waveId: string) => ['wave-opcos', waveId] as const,
  opcosAvailable: (waveId: string) => ['wave-opcos-available', waveId] as const,

  // Entity assignment keys
  entities: (waveId: string) => ['wave-entities', waveId] as const,
  entitiesAvailable: (waveId: string) => ['wave-entities-available', waveId] as const,
  entityTree: (waveId: string) => ['wave-entity-tree', waveId] as const,

  // Scope summary
  scopeSummary: (waveId: string) => ['wave-scope-summary', waveId] as const,
};

// Helper to invalidate all scope-related queries for a wave
function invalidateWaveScope(queryClient: ReturnType<typeof useQueryClient>, waveId: string) {
  queryClient.invalidateQueries({ queryKey: waveScopeKeys.opcos(waveId) });
  queryClient.invalidateQueries({ queryKey: waveScopeKeys.opcosAvailable(waveId) });
  queryClient.invalidateQueries({ queryKey: waveScopeKeys.entities(waveId) });
  queryClient.invalidateQueries({ queryKey: waveScopeKeys.entitiesAvailable(waveId) });
  queryClient.invalidateQueries({ queryKey: waveScopeKeys.entityTree(waveId) });
  queryClient.invalidateQueries({ queryKey: waveScopeKeys.scopeSummary(waveId) });
}

// ═══════════════════════════════════════════════════════════════════════════════
// QUERIES: Wave-OpCo
// ═══════════════════════════════════════════════════════════════════════════════

/** Fetch all OpCos assigned to a wave */
export function useWaveOpCos(waveId: string, activeOnly = false) {
  return useQuery({
    queryKey: [...waveScopeKeys.opcos(waveId), { activeOnly }],
    queryFn: () => waveOpCoApi.list(waveId, { active_only: activeOnly }),
    enabled: !!waveId,
    retry: (count, error) => count < 1 && !String(error).includes('404'),
  });
}

/** Fetch available (unassigned) OpCos for a wave */
export function useAvailableOpCos(waveId: string, enabled = true) {
  return useQuery({
    queryKey: waveScopeKeys.opcosAvailable(waveId),
    queryFn: () => waveOpCoApi.listAvailable(waveId),
    enabled: !!waveId && enabled,
  });
}

// ═══════════════════════════════════════════════════════════════════════════════
// MUTATIONS: Wave-OpCo
// ═══════════════════════════════════════════════════════════════════════════════

/** Assign a single OpCo to a wave */
export function useAssignOpCo(waveId: string) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: WaveOpCoAssignmentCreate) => waveOpCoApi.assign(waveId, data),
    onSuccess: (result) => {
      invalidateWaveScope(queryClient, waveId);
      toast({
        title: 'BU Assigned',
        description: `${result.opco_name || 'Business Unit'} assigned to wave.`,
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Assignment Failed',
        description: error?.response?.data?.detail || 'Failed to assign BU.',
        variant: 'destructive',
      });
    },
  });
}

/** Bulk assign OpCos to a wave */
export function useBulkAssignOpCos(waveId: string) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: WaveOpCoAssignmentBulkCreate) => waveOpCoApi.bulkAssign(waveId, data),
    onSuccess: (results) => {
      invalidateWaveScope(queryClient, waveId);
      toast({
        title: 'BU\'s Assigned',
        description: `${results.length} business ${results.length === 1 ? 'unit' : 'units'} assigned.`,
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Bulk Assignment Failed',
        description: error?.response?.data?.detail || 'Failed to assign BU\'s.',
        variant: 'destructive',
      });
    },
  });
}

/** Update a wave-opco assignment (toggle active, notes) */
export function useUpdateOpCoAssignment(waveId: string) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ opcoId, data }: { opcoId: string; data: WaveOpCoAssignmentUpdate }) =>
      waveOpCoApi.update(waveId, opcoId, data),
    onSuccess: () => {
      invalidateWaveScope(queryClient, waveId);
    },
    onError: (error: any) => {
      toast({
        title: 'Update Failed',
        description: error?.response?.data?.detail || 'Failed to update assignment.',
        variant: 'destructive',
      });
    },
  });
}

/** Remove an OpCo from a wave */
export function useRemoveOpCo(waveId: string) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (opcoId: string) => waveOpCoApi.remove(waveId, opcoId),
    onSuccess: () => {
      invalidateWaveScope(queryClient, waveId);
      toast({ title: 'BU Removed', description: 'Business unit removed from wave.' });
    },
    onError: (error: any) => {
      toast({
        title: 'Remove Failed',
        description: error?.response?.data?.detail || 'Cannot remove — batches may exist for this BU.',
        variant: 'destructive',
      });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════════
// QUERIES: Wave-Entity
// ═══════════════════════════════════════════════════════════════════════════════

/** Fetch entities assigned to a wave */
export function useWaveEntities(waveId: string, statusFilter?: string) {
  return useQuery({
    queryKey: [...waveScopeKeys.entities(waveId), { statusFilter }],
    queryFn: () => waveEntityApi.list(waveId, { status: statusFilter }),
    enabled: !!waveId,
    retry: (count, error) => count < 1 && !String(error).includes('404'),
  });
}

/** Fetch available (unassigned) entity types for a wave */
export function useAvailableEntities(waveId: string, enabled = true, erpSystemIds?: string[]) {
  return useQuery({
    queryKey: [...waveScopeKeys.entitiesAvailable(waveId), erpSystemIds],
    queryFn: () => waveEntityApi.listAvailable(waveId, erpSystemIds),
    enabled: !!waveId && enabled,
  });
}

/** Fetch hierarchical entity tree for a wave */
export function useWaveEntityTree(waveId: string) {
  return useQuery({
    queryKey: waveScopeKeys.entityTree(waveId),
    queryFn: () => waveEntityApi.getTree(waveId),
    enabled: !!waveId,
    retry: (count, error) => count < 1 && !String(error).includes('404'),
  });
}

/** Fetch wave scope summary (OpCo count, entity count, etc.) */
export function useWaveScopeSummary(waveId: string) {
  return useQuery({
    queryKey: waveScopeKeys.scopeSummary(waveId),
    queryFn: () => waveEntityApi.getScopeSummary(waveId),
    enabled: !!waveId,
  });
}

// ═══════════════════════════════════════════════════════════════════════════════
// MUTATIONS: Wave-Entity
// ═══════════════════════════════════════════════════════════════════════════════

/** Assign a single entity to a wave */
export function useAssignEntity(waveId: string) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: WaveEntityAssignmentCreate) => waveEntityApi.assign(waveId, data),
    onSuccess: (result) => {
      invalidateWaveScope(queryClient, waveId);
      toast({
        title: 'Entity Assigned',
        description: `${result.entity_name || 'Entity'} assigned to wave. Sub-entities auto-included.`,
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Assignment Failed',
        description: error?.response?.data?.detail || 'Failed to assign entity.',
        variant: 'destructive',
      });
    },
  });
}

/** Bulk assign entities to a wave */
export function useBulkAssignEntities(waveId: string) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (data: WaveEntityAssignmentBulkCreate) => waveEntityApi.bulkAssign(waveId, data),
    onSuccess: (results) => {
      invalidateWaveScope(queryClient, waveId);
      toast({
        title: 'Entities Assigned',
        description: `${results.length} ${results.length === 1 ? 'entity' : 'entities'} assigned. Sub-entities auto-included.`,
      });
    },
    onError: (error: any) => {
      toast({
        title: 'Bulk Assignment Failed',
        description: error?.response?.data?.detail || 'Failed to assign entities.',
        variant: 'destructive',
      });
    },
  });
}

/** Update a wave-entity assignment (status, priority, notes, target count) */
export function useUpdateEntityAssignment(waveId: string) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: ({ entityTypeId, data }: { entityTypeId: string; data: WaveEntityAssignmentUpdate }) =>
      waveEntityApi.update(waveId, entityTypeId, data),
    onSuccess: () => {
      invalidateWaveScope(queryClient, waveId);
    },
    onError: (error: any) => {
      toast({
        title: 'Update Failed',
        description: error?.response?.data?.detail || 'Failed to update entity assignment.',
        variant: 'destructive',
      });
    },
  });
}

/** Remove an entity from a wave */
export function useRemoveEntity(waveId: string) {
  const queryClient = useQueryClient();
  const { toast } = useToast();

  return useMutation({
    mutationFn: (entityTypeId: string) => waveEntityApi.remove(waveId, entityTypeId),
    onSuccess: () => {
      invalidateWaveScope(queryClient, waveId);
      toast({ title: 'Entity Removed', description: 'Entity removed from wave scope.' });
    },
    onError: (error: any) => {
      toast({
        title: 'Remove Failed',
        description: error?.response?.data?.detail || 'Cannot remove — batches may exist for this entity.',
        variant: 'destructive',
      });
    },
  });
}
