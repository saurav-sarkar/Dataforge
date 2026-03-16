/**
 * React Query hooks for Fusion Instance & Snapshot management.
 *
 * Phase 2 of Reference Data Framework.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { fusionReferencesApi } from '../lib/fusion-references-api';
import type {
  FusionInstanceCreate,
  FusionInstanceUpdate,
  RefSnapshotCreate,
  RefSnapshotObjectCreate,
  RefSnapshotObjectUpdate,
  SnapshotExtractionRequest,
} from '../lib/fusion-references-api';

// ── Query keys ─────────────────────────────────────────────────────────

export const fusionRefKeys = {
  instances: (projectId: string) => ['fusionInstances', projectId] as const,
  instance: (id: string) => ['fusionInstance', id] as const,
  snapshots: (instanceId: string) => ['fusionSnapshots', instanceId] as const,
  snapshot: (id: string) => ['fusionSnapshot', id] as const,
  snapshotObjects: (snapshotId: string) =>
    ['fusionSnapshotObjects', snapshotId] as const,
  projectSummary: (projectId: string) =>
    ['fusionProjectSummary', projectId] as const,
  extractionStatus: (snapshotId: string) =>
    ['fusionExtractionStatus', snapshotId] as const,
};

// ── Instance hooks ─────────────────────────────────────────────────────

export function useFusionInstances(
  projectId: string | undefined,
  environmentType?: string,
  activeOnly = true,
) {
  return useQuery({
    queryKey: fusionRefKeys.instances(projectId ?? ''),
    queryFn: () =>
      fusionReferencesApi.listInstances({
        project_id: projectId!,
        environment_type: environmentType,
        active_only: activeOnly,
      }),
    enabled: !!projectId,
  });
}

export function useFusionInstance(id: string | undefined) {
  return useQuery({
    queryKey: fusionRefKeys.instance(id ?? ''),
    queryFn: () => fusionReferencesApi.getInstance(id!),
    enabled: !!id,
  });
}

export function useCreateFusionInstance() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: FusionInstanceCreate) =>
      fusionReferencesApi.createInstance(data),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.instances(variables.project_id),
      });
    },
  });
}

export function useUpdateFusionInstance() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: FusionInstanceUpdate }) =>
      fusionReferencesApi.updateInstance(id, data),
    onSuccess: (result) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.instances(result.project_id),
      });
      qc.invalidateQueries({
        queryKey: fusionRefKeys.instance(result.id),
      });
    },
  });
}

export function useDeactivateFusionInstance() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (params: { id: string; projectId: string }) =>
      fusionReferencesApi.deactivateInstance(params.id),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.instances(variables.projectId),
      });
    },
  });
}

// ── Snapshot hooks ─────────────────────────────────────────────────────

export function useFusionSnapshots(
  instanceId: string | undefined,
  status?: string,
) {
  return useQuery({
    queryKey: fusionRefKeys.snapshots(instanceId ?? ''),
    queryFn: () =>
      fusionReferencesApi.listSnapshots({
        instance_id: instanceId!,
        status,
      }),
    enabled: !!instanceId,
  });
}

export function useFusionSnapshot(id: string | undefined) {
  return useQuery({
    queryKey: fusionRefKeys.snapshot(id ?? ''),
    queryFn: () => fusionReferencesApi.getSnapshot(id!),
    enabled: !!id,
  });
}

export function useCreateFusionSnapshot() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: RefSnapshotCreate) =>
      fusionReferencesApi.createSnapshot(data),
    onSuccess: (result) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.snapshots(result.instance_id),
      });
    },
  });
}

export function useDeleteFusionSnapshot() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (params: { id: string; instanceId: string }) =>
      fusionReferencesApi.deleteSnapshot(params.id),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.snapshots(variables.instanceId),
      });
    },
  });
}

// ── Snapshot Object hooks ──────────────────────────────────────────────

export function useFusionSnapshotObjects(snapshotId: string | undefined) {
  return useQuery({
    queryKey: fusionRefKeys.snapshotObjects(snapshotId ?? ''),
    queryFn: () => fusionReferencesApi.listSnapshotObjects(snapshotId!),
    enabled: !!snapshotId,
  });
}

export function useRegisterSnapshotObject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      snapshotId,
      data,
    }: {
      snapshotId: string;
      data: RefSnapshotObjectCreate;
    }) => fusionReferencesApi.registerObject(snapshotId, data),
    onSuccess: (result) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.snapshotObjects(result.snapshot_id),
      });
      qc.invalidateQueries({
        queryKey: fusionRefKeys.snapshot(result.snapshot_id),
      });
    },
  });
}

export function useUpdateSnapshotObject() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      snapshotId,
      objectId,
      data,
    }: {
      snapshotId: string;
      objectId: string;
      data: RefSnapshotObjectUpdate;
    }) => fusionReferencesApi.updateObject(snapshotId, objectId, data),
    onSuccess: (result) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.snapshotObjects(result.snapshot_id),
      });
      qc.invalidateQueries({
        queryKey: fusionRefKeys.snapshot(result.snapshot_id),
      });
    },
  });
}

// ── Project Summary hook ───────────────────────────────────────────────

export function useFusionProjectSummary(projectId: string | undefined) {
  return useQuery({
    queryKey: fusionRefKeys.projectSummary(projectId ?? ''),
    queryFn: () => fusionReferencesApi.getProjectSummary(projectId!),
    enabled: !!projectId,
    staleTime: 1000 * 60 * 5, // 5 min
  });
}

// ── Extraction hooks (Phase 7) ───────────────────────────────────────

export function useTriggerExtraction() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      snapshotId,
      data,
    }: {
      snapshotId: string;
      data?: SnapshotExtractionRequest;
    }) => fusionReferencesApi.triggerExtraction(snapshotId, data),
    onSuccess: (result) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.snapshot(result.snapshot_id),
      });
    },
  });
}

export function useExtractionStatus(
  snapshotId: string | undefined,
  enabled = false,
) {
  return useQuery({
    queryKey: fusionRefKeys.extractionStatus(snapshotId ?? ''),
    queryFn: () => fusionReferencesApi.getExtractionStatus(snapshotId!),
    enabled: !!snapshotId && enabled,
    refetchInterval: 2000, // poll every 2s while enabled
  });
}

export function useCancelExtraction() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (snapshotId: string) =>
      fusionReferencesApi.cancelExtraction(snapshotId),
    onSuccess: (_data, snapshotId) => {
      qc.invalidateQueries({
        queryKey: fusionRefKeys.snapshot(snapshotId),
      });
      qc.invalidateQueries({
        queryKey: fusionRefKeys.extractionStatus(snapshotId),
      });
    },
  });
}

// ── Diff hooks (Phase 7) ─────────────────────────────────────────────

export function useDiffSnapshots() {
  return useMutation({
    mutationFn: ({
      baseSnapshotId,
      compareSnapshotId,
    }: {
      baseSnapshotId: string;
      compareSnapshotId: string;
    }) => fusionReferencesApi.diffSnapshots(baseSnapshotId, compareSnapshotId),
  });
}
