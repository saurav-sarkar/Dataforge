// ============================================================================
// DataForge AI — Teams Integration React Query Hooks
// Provides: config, sync status, role mappings, channel mappings
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  teamsConfigApi,
  teamsSyncApi,
  teamsRoleMappingApi,
  teamsChannelMappingApi,
} from '../lib/teams-api';
import type {
  TeamsConfigCreate,
  TeamsConfigResponse,
  TeamsConfigTestResponse,
  TeamsSyncStatusResponse,
  TeamsSyncTriggerResponse,
  TeamsRoleMappingCreate,
  TeamsRoleMappingUpdate,
  TeamsRoleMappingResponse,
  TeamsRoleMappingListResponse,
  TeamsChannelMappingCreate,
  TeamsChannelMappingResponse,
} from '../lib/teams-types';

// ─── Query Keys ──────────────────────────────────────────────────────────────

export const teamsKeys = {
  all: ['teams'] as const,
  config: ['teams', 'config'] as const,
  syncStatus: ['teams', 'sync-status'] as const,
  roleMappings: (includeInactive?: boolean) =>
    ['teams', 'role-mappings', { includeInactive }] as const,
  channelMappings: (projectId?: string) =>
    ['teams', 'channel-mappings', { projectId }] as const,
};

// ═══════════════════════════════════════════════════════════════════════════
// CONFIG
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch the active Teams configuration */
export function useTeamsConfig() {
  return useQuery<TeamsConfigResponse>({
    queryKey: teamsKeys.config,
    queryFn: () => teamsConfigApi.get(),
    retry: false,
  });
}

/** Create or update Teams configuration */
export function useSaveTeamsConfig() {
  const qc = useQueryClient();
  return useMutation<TeamsConfigResponse, Error, TeamsConfigCreate>({
    mutationFn: (data) => teamsConfigApi.createOrUpdate(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: teamsKeys.config });
    },
  });
}

/** Test Graph API connectivity */
export function useTestTeamsConnection() {
  return useMutation<TeamsConfigTestResponse, Error, void>({
    mutationFn: () => teamsConfigApi.testConnection(),
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// SYNC
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch current sync status (poll every 10s when active) */
export function useTeamsSyncStatus(pollInterval?: number) {
  return useQuery<TeamsSyncStatusResponse>({
    queryKey: teamsKeys.syncStatus,
    queryFn: () => teamsSyncApi.getStatus(),
    refetchInterval: pollInterval,
    retry: false,
  });
}

/** Trigger full Entra ID user sync */
export function useTriggerFullSync() {
  const qc = useQueryClient();
  return useMutation<TeamsSyncTriggerResponse, Error, void>({
    mutationFn: () => teamsSyncApi.triggerFull(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: teamsKeys.syncStatus });
    },
  });
}

/** Trigger delta sync */
export function useTriggerDeltaSync() {
  const qc = useQueryClient();
  return useMutation<TeamsSyncTriggerResponse, Error, void>({
    mutationFn: () => teamsSyncApi.triggerDelta(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: teamsKeys.syncStatus });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// ROLE MAPPINGS
// ═══════════════════════════════════════════════════════════════════════════

/** List Entra group → DataForge role mappings */
export function useTeamsRoleMappings(includeInactive = false) {
  return useQuery<TeamsRoleMappingListResponse>({
    queryKey: teamsKeys.roleMappings(includeInactive),
    queryFn: () => teamsRoleMappingApi.list(includeInactive),
  });
}

/** Create a new role mapping */
export function useCreateRoleMapping() {
  const qc = useQueryClient();
  return useMutation<TeamsRoleMappingResponse, Error, TeamsRoleMappingCreate>({
    mutationFn: (data) => teamsRoleMappingApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['teams', 'role-mappings'] });
    },
  });
}

/** Update a role mapping */
export function useUpdateRoleMapping() {
  const qc = useQueryClient();
  return useMutation<
    TeamsRoleMappingResponse,
    Error,
    { id: string; data: TeamsRoleMappingUpdate }
  >({
    mutationFn: ({ id, data }) => teamsRoleMappingApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['teams', 'role-mappings'] });
    },
  });
}

/** Delete (soft) a role mapping */
export function useDeleteRoleMapping() {
  const qc = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => teamsRoleMappingApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['teams', 'role-mappings'] });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// CHANNEL MAPPINGS
// ═══════════════════════════════════════════════════════════════════════════

/** List project → Teams channel mappings */
export function useTeamsChannelMappings(projectId?: string) {
  return useQuery<TeamsChannelMappingResponse[]>({
    queryKey: teamsKeys.channelMappings(projectId),
    queryFn: () => teamsChannelMappingApi.list(projectId),
  });
}

/** Link project to a Teams channel */
export function useCreateChannelMapping() {
  const qc = useQueryClient();
  return useMutation<TeamsChannelMappingResponse, Error, TeamsChannelMappingCreate>({
    mutationFn: (data) => teamsChannelMappingApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['teams', 'channel-mappings'] });
    },
  });
}

/** Unlink project from a Teams channel */
export function useDeleteChannelMapping() {
  const qc = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => teamsChannelMappingApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['teams', 'channel-mappings'] });
    },
  });
}
