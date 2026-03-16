// ═══════════════════════════════════════════════════════════
// Mapping Governance — React Query Hooks
// Versions, Approvals, Tags, Deployments
// ═══════════════════════════════════════════════════════════

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { governanceApi } from '@/lib/mapping-governance-api'

// ─── Query Keys ──────────────────────────────────────────

export const governanceKeys = {
  all: ['mapping-governance'] as const,
  versions: (mappingId: string) => ['mapping-governance', 'versions', mappingId] as const,
  version: (versionId: string) => ['mapping-governance', 'version', versionId] as const,
  approvalStatus: (versionId: string) => ['mapping-governance', 'approval-status', versionId] as const,
  pendingApprovals: (projectId?: string) => ['mapping-governance', 'pending', projectId] as const,
  tags: (mappingId: string) => ['mapping-governance', 'tags', mappingId] as const,
  deployments: (mappingId: string) => ['mapping-governance', 'deployments', mappingId] as const,
  deploymentMatrix: (projectId: string) => ['mapping-governance', 'deployment-matrix', projectId] as const,
}

// ─── Version Queries ─────────────────────────────────────

export function useMappingVersions(mappingId: string | null) {
  return useQuery({
    queryKey: governanceKeys.versions(mappingId ?? ''),
    queryFn: () => governanceApi.listVersions(mappingId!),
    enabled: !!mappingId,
    staleTime: 30_000,
  })
}

export function useMappingVersion(versionId: string | null) {
  return useQuery({
    queryKey: governanceKeys.version(versionId ?? ''),
    queryFn: () => governanceApi.getVersion(versionId!),
    enabled: !!versionId,
  })
}

// ─── Approval Queries ────────────────────────────────────

export function useApprovalStatus(versionId: string | null) {
  return useQuery({
    queryKey: governanceKeys.approvalStatus(versionId ?? ''),
    queryFn: () => governanceApi.getApprovalStatus(versionId!),
    enabled: !!versionId,
    staleTime: 15_000,
  })
}

export function usePendingApprovals(projectId?: string) {
  return useQuery({
    queryKey: governanceKeys.pendingApprovals(projectId),
    queryFn: () => governanceApi.getPendingApprovals(projectId),
    staleTime: 30_000,
  })
}

// ─── Tag Queries ─────────────────────────────────────────

export function useMappingTags(mappingId: string | null) {
  return useQuery({
    queryKey: governanceKeys.tags(mappingId ?? ''),
    queryFn: () => governanceApi.getTags(mappingId!),
    enabled: !!mappingId,
    staleTime: 60_000,
  })
}

// ─── Deployment Queries ──────────────────────────────────

export function useMappingDeployments(mappingId: string | null) {
  return useQuery({
    queryKey: governanceKeys.deployments(mappingId ?? ''),
    queryFn: () => governanceApi.listDeployments(mappingId!),
    enabled: !!mappingId,
  })
}

export function useDeploymentMatrix(projectId: string | null) {
  return useQuery({
    queryKey: governanceKeys.deploymentMatrix(projectId ?? ''),
    queryFn: () => governanceApi.getDeploymentMatrix(projectId!),
    enabled: !!projectId,
  })
}

// ─── Version Mutations ───────────────────────────────────

export function useCreateVersion(mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (args?: { label?: string; description?: string }) =>
      governanceApi.createVersion(mappingId, args?.label, args?.description),
    onSuccess: (data) => {
      toast.success(`Version v${data.version_number} created`)
      void qc.invalidateQueries({ queryKey: governanceKeys.versions(mappingId) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useBaselineVersion(mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (args: { versionId: string; reason?: string; force?: boolean }) =>
      governanceApi.baselineVersion(args.versionId, { reason: args.reason, force: args.force }),
    onSuccess: () => {
      toast.success('Version baselined successfully')
      void qc.invalidateQueries({ queryKey: governanceKeys.versions(mappingId) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useRollbackMapping(mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (args: { targetVersionId: string; reason?: string }) =>
      governanceApi.rollbackMapping(mappingId, args.targetVersionId, args.reason),
    onSuccess: () => {
      toast.success('Mapping rolled back — new draft version created')
      void qc.invalidateQueries({ queryKey: governanceKeys.versions(mappingId) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useCompareVersions() {
  return useMutation({
    mutationFn: (args: { v1: string; v2: string }) =>
      governanceApi.compareVersions(args.v1, args.v2),
    onError: (e: Error) => toast.error(e.message),
  })
}

// ─── Approval Mutations ──────────────────────────────────

export function useInitiateApproval(_mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (args: { versionId: string; notes?: string }) =>
      governanceApi.initiateApproval(args.versionId, args.notes),
    onSuccess: (data) => {
      toast.success(data.message || 'Approval workflow initiated')
      void qc.invalidateQueries({ queryKey: governanceKeys.all })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useApproveStep(_mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (args: { approvalId: string; notes?: string }) =>
      governanceApi.approveStep(args.approvalId, args.notes),
    onSuccess: () => {
      toast.success('Step approved')
      void qc.invalidateQueries({ queryKey: governanceKeys.all })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useRejectStep(_mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (args: { approvalId: string; reason: string; notes?: string }) =>
      governanceApi.rejectStep(args.approvalId, args.reason, args.notes),
    onSuccess: () => {
      toast.success('Step rejected')
      void qc.invalidateQueries({ queryKey: governanceKeys.all })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

// ─── Tag Mutations ───────────────────────────────────────

export function useAddTag(mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (args: { key: string; value: string; tagType?: string }) =>
      governanceApi.addTag(mappingId, args.key, args.value, args.tagType),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: governanceKeys.tags(mappingId) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useRemoveTag(mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (tagId: string) => governanceApi.removeTag(tagId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: governanceKeys.tags(mappingId) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

// ─── Deployment Mutations ────────────────────────────────

export function useDeployToEnvironment(mappingId: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: governanceApi.deployToEnvironment,
    onSuccess: () => {
      toast.success('Deployed to environment')
      void qc.invalidateQueries({ queryKey: governanceKeys.deployments(mappingId) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}
