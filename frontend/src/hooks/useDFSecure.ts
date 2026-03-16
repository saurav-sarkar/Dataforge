/**
 * DFSecure — React Query Hooks
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  getHealth,
  listConnections,
  testConnection,
  listUsers,
  listRoles,
  listRequirements,
  requirementsSummary,
  requirementsModules,
  seedRequirements,
  discoverUsers,
  discoverRoles,
  createRequirement,
  updateRequirement,
  deleteRequirement,
  createScan,
  listScans,
  getScan,
  getScanResults,
  getScanDashboard,
  quickCheck,
  listRailguardPolicies,
  seedRailguardPolicies,
  updateRailguardPolicy,
  listApprovals,
  getApproval,
  approveRequest,
  rejectRequest,
  cancelApproval,
  getApprovalDashboard,
  getApprovalComments,
  addApprovalComment,
  listRoleAssignments,
  assignRole,
  removeRole,
  provisionForEntity,
  copyRolesFromUser,
  listDataAccess,
  assignDataAccess,
  fetchSecurityContexts,
  listESSJobs,
  submitESSJob,
  refreshESSJob,
  getESSJobTemplates,
  listRoleProfiles,
  createRoleProfile,
  updateRoleProfile,
  deleteRoleProfile,
  applyRoleProfile,
  seedRoleProfiles,
  listSoDRules,
  createSoDRule,
  updateSoDRule,
  deleteSoDRule,
  seedSoDRules,
  checkUserSoD,
  listSoDViolations,
  acknowledgeSoDViolation,
  mitigateSoDViolation,
  listBulkOperations,
  getBulkOperation,
  previewBulkUpload,
  confirmBulkUpload,
  compareEnvironments,
  listAccessReviews,
  createAccessReview,
  importReviewSignoff,
  listDataSecurityTemplates,
  listAuditLogs,
  getDistinctAuditActions,
  type HealthResponse,
  type ConnectionListResponse,
  type FusionUserListResponse,
  type RoleCatalogListResponse,
  type RequirementListResponse,
  type ScanListResponse,
  type ScanResponse,
  type ScanResultListResponse,
  type ScanDashboardResponse,
  type RailguardPolicyListResponse,
  type ApprovalRequestListResponse,
  type ApprovalRequestResponse,
  type ApprovalDashboardResponse,
  type RoleAssignmentListResponse,
  type DataAccessAssignmentListResponse,
  type ESSJobListResponse,
  type ESSJobResponse,
  type AuditLogListResponse,
  type RequirementCreateInput,
  type RequirementUpdateInput,
  type RoleProfileListResponse,
  type RoleProfileCreateInput,
  type ApplyProfileInput,
  type SoDRuleListResponse,
  type SoDRuleCreateInput,
  type SoDViolationListResponse,
  type BulkOperationListResponse,
  type BulkOperationDetailResponse,
  type CompareRequest,
  type AccessReviewListResponse,
  type AccessReviewCreateInput,
  type DataSecurityTemplate,
  type DFSecureNotification,
  type NotificationListResponse,
  type NotificationPreferences,
  listNotifications,
  getUnreadCount,
  markNotificationRead,
  markAllNotificationsRead,
  getNotificationPreferences,
  updateNotificationPreferences,
  type MitigatingControl,
  type MonitoringEvent,
  listMitigatingControls,
  createMitigatingControl,
  updateMitigatingControl,
  deleteMitigatingControl,
  seedMitigatingControls,
  assignRemediation,
  updateRemediationStatus,
  listMonitoringEvents,
  acknowledgeMonitoringEvent,
  getMonitoringDashboard,
  type LeaverUser,
  type LeaverStats,
  type GovernanceIssue,
  type GovernanceStats,
  listLeavers,
  getLeaverStats,
  revokeLeaver,
  retainLeaver,
  archiveLeaver,
  acknowledgeMover,
  listGovernanceIssues,
  getGovernanceStats,
  type ComplianceTagResponse,
  type ComplianceTagListResponse,
  type ComplianceTagCreateInput,
  listComplianceTags,
  getTagsForResource,
  createComplianceTag,
  updateComplianceTag,
  deleteComplianceTag,
  seedComplianceTags,
  type SoDSimulateResponse,
  simulateSoD,
  type RoleHierarchyNode,
  getRoleHierarchy,
  type DormantAssignmentListResponse,
  listDormantAssignments,
  getDormantCount,
  bulkRemoveDormant,
  type ApprovalStageResponse,
  type ApprovalStageListResponse,
  type ApprovalStageCreateInput,
  type ApprovalStageDecisionListResponse,
  listApprovalStages,
  createApprovalStage,
  updateApprovalStage,
  deleteApprovalStage,
  reorderApprovalStages,
  listStageDecisions,
  type AccessRequestSubmitInput,
  type AccessRequestSubmitResponse,
  type MyRequestsResponse,
  type CatalogResponse,
  submitAccessRequest,
  listMyRequests,
  browseRoleCatalog,
  withdrawAccessRequest,
  type ElevatedAccessSession,
  type ElevatedAccessRequestInput,
  requestElevatedAccess,
  listActiveElevatedSessions,
  getActiveElevatedCount,
  listElevatedHistory,
  revokeElevatedSession,
  type RiskAssessmentResult,
  type RiskStats,
  type RiskFinding,
  assessUserRisk,
  batchAssessRisk,
  getRiskStats,
  type ComplianceTrendPoint,
  type AssignmentTrendPoint,
  type SoDTrendPoint,
  type TopRole,
  type RiskDistribution,
  getComplianceTrend,
  getAssignmentTrend,
  getSoDTrend,
  getTopRoles,
  getRiskDistribution,
  type WebhookConfig,
  type WebhookCreateInput,
  type WebhookUpdateInput,
  listWebhooks,
  createWebhook,
  updateWebhook,
  deleteWebhook,
  testWebhook,
  listWebhookEventTypes,
  type ITSMIntegration,
  type ITSMCreateInput,
  listITSMIntegrations,
  createITSMIntegration,
  deleteITSMIntegration,
  testITSMIntegration,
  type EBSRoleMapping,
  listEBSMappings,
  createEBSMapping,
  seedEBSMappings,
  aiSuggestEBSMapping,
} from '../lib/dfsecure-api'

export function useDFSecureHealth() {
  return useQuery<HealthResponse>({
    queryKey: ['dfsecure', 'health'],
    queryFn: getHealth,
    refetchInterval: 30_000,
    retry: 1,
    staleTime: 10_000,
  })
}

export function useDFSecureConnections(project_id?: string) {
  return useQuery<ConnectionListResponse>({
    queryKey: ['dfsecure', 'connections', project_id],
    queryFn: () => listConnections(project_id),
    staleTime: 30_000,
  })
}

export function useDFSecureTestConnection() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => testConnection(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'connections'] })
    },
  })
}

export function useDFSecureUsers(connection_id: string | undefined, opts?: { search?: string; skip?: number; limit?: number }) {
  return useQuery<FusionUserListResponse>({
    queryKey: ['dfsecure', 'users', connection_id, opts],
    queryFn: () => listUsers(connection_id!, opts),
    enabled: !!connection_id,
    staleTime: 30_000,
  })
}

export function useDFSecureDiscoverUsers() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { connection_id: string; limit?: number; username_filter?: string }) => discoverUsers(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'users'] })
    },
  })
}

export function useDFSecureRoles(opts?: { module?: string; search?: string; is_seeded?: boolean }) {
  return useQuery<RoleCatalogListResponse>({
    queryKey: ['dfsecure', 'roles', opts],
    queryFn: () => listRoles(opts),
    staleTime: 60_000,
  })
}

export function useDFSecureDiscoverRoles() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (connection_id: string) => discoverRoles(connection_id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'roles'] })
    },
  })
}

export function useDFSecureRequirements(opts?: { module?: string; entity_code?: string; operation_type?: string }) {
  return useQuery<RequirementListResponse>({
    queryKey: ['dfsecure', 'requirements', opts],
    queryFn: () => listRequirements(opts),
    staleTime: 120_000,
  })
}

export function useDFSecureRequirementsSummary() {
  return useQuery({
    queryKey: ['dfsecure', 'requirements', 'summary'],
    queryFn: requirementsSummary,
    staleTime: 120_000,
  })
}

export function useDFSecureRequirementsModules() {
  return useQuery({
    queryKey: ['dfsecure', 'requirements', 'modules'],
    queryFn: requirementsModules,
    staleTime: 120_000,
  })
}

export function useDFSecureSeedRequirements() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => seedRequirements(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'requirements'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'roles'] })
    },
  })
}

export function useDFSecureCreateRequirement() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: RequirementCreateInput) => createRequirement(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'requirements'] })
    },
  })
}

export function useDFSecureUpdateRequirement() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RequirementUpdateInput }) => updateRequirement(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'requirements'] })
    },
  })
}

export function useDFSecureDeleteRequirement() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteRequirement(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'requirements'] })
    },
  })
}

// ── Scans ─────────────────────────────────────────
export function useDFSecureScans(opts?: { connection_id?: string; skip?: number; limit?: number }) {
  return useQuery<ScanListResponse>({
    queryKey: ['dfsecure', 'scans', opts],
    queryFn: () => listScans(opts),
    staleTime: 15_000,
  })
}

export function useDFSecureScan(scanId: string | undefined) {
  return useQuery<ScanResponse>({
    queryKey: ['dfsecure', 'scans', scanId],
    queryFn: () => getScan(scanId!),
    enabled: !!scanId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'RUNNING' || status === 'PENDING' ? 5_000 : false
    },
    staleTime: 5_000,
  })
}

export function useDFSecureScanResults(scanId: string | undefined, opts?: {
  entity_code?: string
  fusion_user_id?: string
  compliance_status?: string
  skip?: number
  limit?: number
}) {
  return useQuery<ScanResultListResponse>({
    queryKey: ['dfsecure', 'scan-results', scanId, opts],
    queryFn: () => getScanResults(scanId!, opts),
    enabled: !!scanId,
    staleTime: 15_000,
  })
}

export function useDFSecureScanDashboard(connection_id?: string) {
  return useQuery<ScanDashboardResponse>({
    queryKey: ['dfsecure', 'scan-dashboard', connection_id],
    queryFn: () => getScanDashboard(connection_id),
    staleTime: 30_000,
  })
}

export function useDFSecureCreateScan() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: {
      connection_id: string
      project_id?: string
      scan_type?: string
      target_entity_codes?: string[]
      target_user_ids?: string[]
    }) => createScan(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'scans'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'scan-dashboard'] })
    },
  })
}

export function useDFSecureQuickCheck() {
  return useMutation({
    mutationFn: (data: { connection_id: string; fusion_user_id: string; entity_code: string }) => quickCheck(data),
  })
}

// ── Railguard Policies ────────────────────────────

export function useDFSecureRailguardPolicies(connection_id: string | undefined) {
  return useQuery<RailguardPolicyListResponse>({
    queryKey: ['dfsecure', 'railguard-policies', connection_id],
    queryFn: () => listRailguardPolicies(connection_id!),
    enabled: !!connection_id,
    staleTime: 60_000,
  })
}

export function useDFSecureSeedRailguardPolicies() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (connection_id: string) => seedRailguardPolicies(connection_id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'railguard-policies'] })
    },
  })
}

export function useDFSecureUpdateRailguardPolicy() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<{ policy: string; approver_user_ids: string[]; is_active: boolean }> }) =>
      updateRailguardPolicy(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'railguard-policies'] })
    },
  })
}

// ── Approvals ─────────────────────────────────────

export function useDFSecureApprovals(opts?: { connection_id?: string; status?: string; filter?: string }) {
  return useQuery<ApprovalRequestListResponse>({
    queryKey: ['dfsecure', 'approvals', opts],
    queryFn: () => listApprovals(opts),
    staleTime: 15_000,
  })
}

export function useDFSecureApproval(id: string | undefined) {
  return useQuery<ApprovalRequestResponse>({
    queryKey: ['dfsecure', 'approval', id],
    queryFn: () => getApproval(id!),
    enabled: !!id,
    staleTime: 10_000,
  })
}

export function useDFSecureApprovalDashboard(connection_id?: string) {
  return useQuery<ApprovalDashboardResponse>({
    queryKey: ['dfsecure', 'approval-dashboard', connection_id],
    queryFn: () => getApprovalDashboard(connection_id),
    staleTime: 15_000,
  })
}

export function useDFSecureApproveRequest() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, comment }: { id: string; comment?: string }) => approveRequest(id, comment),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approval-dashboard'] })
    },
  })
}

export function useDFSecureRejectRequest() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, reason, comment }: { id: string; reason: string; comment?: string }) => rejectRequest(id, reason, comment),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approval-dashboard'] })
    },
  })
}

export function useDFSecureCancelApproval() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => cancelApproval(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

export function useDFSecureApprovalComments(requestId: string | undefined) {
  return useQuery({
    queryKey: ['dfsecure', 'approval-comments', requestId],
    queryFn: () => getApprovalComments(requestId!),
    enabled: !!requestId,
  })
}

export function useDFSecureAddComment() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, comment }: { id: string; comment: string }) => addApprovalComment(id, comment),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approval-comments', variables.id] })
    },
  })
}

// ── Role Assignments ──────────────────────────────

export function useDFSecureRoleAssignments(opts?: { connection_id?: string; fusion_user_id?: string; status?: string }) {
  return useQuery<RoleAssignmentListResponse>({
    queryKey: ['dfsecure', 'role-assignments', opts],
    queryFn: () => listRoleAssignments(opts),
    staleTime: 15_000,
  })
}

export function useDFSecureAssignRole() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { connection_id: string; fusion_user_id: string; role_code: string; justification?: string; expires_at?: string; expiry_action?: string }) => assignRole(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-assignments'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

export function useDFSecureRemoveRole() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, justification }: { id: string; justification?: string }) => removeRole(id, justification),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-assignments'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

export function useDFSecureProvisionForEntity() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { connection_id: string; fusion_user_id: string; entity_code: string; justification?: string; expires_at?: string; expiry_action?: string }) => provisionForEntity(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-assignments'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

export function useDFSecureCopyRolesFromUser() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { connection_id: string; source_fusion_user_id: string; target_fusion_user_id: string; justification?: string; expires_at?: string; expiry_action?: string }) =>
      copyRolesFromUser(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-assignments'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

// ── Data Access ───────────────────────────────────

export function useDFSecureDataAccess(opts?: { connection_id?: string; fusion_user_id?: string }) {
  return useQuery<DataAccessAssignmentListResponse>({
    queryKey: ['dfsecure', 'data-access', opts],
    queryFn: () => listDataAccess(opts),
    staleTime: 15_000,
  })
}

export function useDFSecureAssignDataAccess() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { connection_id: string; fusion_user_id: string; security_context: string; security_value: string; justification?: string }) => assignDataAccess(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'data-access'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

export function useDFSecureSecurityContexts(connection_id: string | undefined, context_type: string) {
  return useQuery({
    queryKey: ['dfsecure', 'security-contexts', connection_id, context_type],
    queryFn: () => fetchSecurityContexts(connection_id!, context_type),
    enabled: !!connection_id && !!context_type,
    staleTime: 300_000,
  })
}

// ── ESS Jobs ──────────────────────────────────────

export function useDFSecureESSJobs(opts?: { connection_id?: string; status?: string }) {
  return useQuery<ESSJobListResponse>({
    queryKey: ['dfsecure', 'ess-jobs', opts],
    queryFn: () => listESSJobs(opts),
    staleTime: 15_000,
  })
}

export function useDFSecureESSJob(id: string | undefined) {
  return useQuery<ESSJobResponse>({
    queryKey: ['dfsecure', 'ess-job', id],
    queryFn: () => refreshESSJob(id!),
    enabled: !!id,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'RUNNING' || status === 'SUBMITTED' ? 10_000 : false
    },
  })
}

export function useDFSecureSubmitESSJob() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { connection_id: string; job_type: string; parameters?: Record<string, unknown> }) => submitESSJob(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'ess-jobs'] })
    },
  })
}

export function useDFSecureESSJobTemplates() {
  return useQuery({
    queryKey: ['dfsecure', 'ess-job-templates'],
    queryFn: getESSJobTemplates,
    staleTime: 600_000,
  })
}

export function useDFSecureRefreshESSJob() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => refreshESSJob(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'ess-jobs'] })
    },
  })
}

// ── Audit Logs ────────────────────────────────────

export function useDFSecureAuditLogs(opts?: { connection_id?: string; action?: string; resource_type?: string; skip?: number; limit?: number }) {
  return useQuery<AuditLogListResponse>({
    queryKey: ['dfsecure', 'audit-logs', opts],
    queryFn: () => listAuditLogs(opts),
    staleTime: 10_000,
  })
}

export function useDFSecureAuditActions() {
  return useQuery({
    queryKey: ['dfsecure', 'audit-actions'],
    queryFn: getDistinctAuditActions,
    staleTime: 120_000,
  })
}

// ── Role Profiles ────────────────────────────────

export function useDFSecureRoleProfiles(opts?: { module?: string; is_active?: boolean }) {
  return useQuery<RoleProfileListResponse>({
    queryKey: ['dfsecure', 'role-profiles', opts],
    queryFn: () => listRoleProfiles(opts),
    staleTime: 60_000,
  })
}

export function useDFSecureCreateRoleProfile() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: RoleProfileCreateInput) => createRoleProfile(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-profiles'] })
    },
  })
}

export function useDFSecureUpdateRoleProfile() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<RoleProfileCreateInput> & { is_active?: boolean } }) =>
      updateRoleProfile(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-profiles'] })
    },
  })
}

export function useDFSecureDeleteRoleProfile() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteRoleProfile(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-profiles'] })
    },
  })
}

export function useDFSecureApplyProfile() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: ApplyProfileInput) => applyRoleProfile(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-assignments'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

export function useDFSecureSeedRoleProfiles() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => seedRoleProfiles(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-profiles'] })
    },
  })
}

// ── SoD (Segregation of Duties) ──────────────────

export function useDFSecureSoDRules(opts?: { category?: string; severity?: string; is_active?: boolean }) {
  return useQuery<SoDRuleListResponse>({
    queryKey: ['dfsecure', 'sod-rules', opts],
    queryFn: () => listSoDRules(opts),
    staleTime: 60_000,
  })
}

export function useDFSecureCreateSoDRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: SoDRuleCreateInput) => createSoDRule(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'sod-rules'] })
    },
  })
}

export function useDFSecureUpdateSoDRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<SoDRuleCreateInput> & { is_active?: boolean } }) =>
      updateSoDRule(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'sod-rules'] })
    },
  })
}

export function useDFSecureDeleteSoDRule() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteSoDRule(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'sod-rules'] })
    },
  })
}

export function useDFSecureSeedSoDRules() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => seedSoDRules(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'sod-rules'] })
    },
  })
}

export function useDFSecureCheckUserSoD(fusionUserId: string | undefined, connectionId?: string) {
  return useQuery({
    queryKey: ['dfsecure', 'sod-check', fusionUserId, connectionId],
    queryFn: () => checkUserSoD(fusionUserId!, connectionId),
    enabled: !!fusionUserId,
    staleTime: 30_000,
  })
}

export function useDFSecureSoDViolations(opts?: { scan_id?: string; fusion_user_id?: string; severity?: string; status?: string }) {
  return useQuery<SoDViolationListResponse>({
    queryKey: ['dfsecure', 'sod-violations', opts],
    queryFn: () => listSoDViolations(opts),
    staleTime: 15_000,
  })
}

export function useDFSecureAcknowledgeSoDViolation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, notes }: { id: string; notes?: string }) => acknowledgeSoDViolation(id, notes),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'sod-violations'] })
    },
  })
}

export function useDFSecureMitigateSoDViolation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, notes }: { id: string; notes: string }) => mitigateSoDViolation(id, notes),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'sod-violations'] })
    },
  })
}

// ── Bulk Operations ──────────────────────────────

export function useDFSecureBulkOperations(opts?: { connection_id?: string; status?: string }) {
  return useQuery<BulkOperationListResponse>({
    queryKey: ['dfsecure', 'bulk-operations', opts],
    queryFn: () => listBulkOperations(opts),
  })
}

export function useDFSecureBulkOperation(id: string | undefined) {
  return useQuery<BulkOperationDetailResponse>({
    queryKey: ['dfsecure', 'bulk-operations', id],
    queryFn: () => getBulkOperation(id!),
    enabled: !!id,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'IN_PROGRESS' || status === 'PENDING' ? 3000 : false
    },
  })
}

export function useDFSecurePreviewBulkUpload() {
  return useMutation({
    mutationFn: ({ connectionId, file }: { connectionId: string; file: File }) =>
      previewBulkUpload(connectionId, file),
  })
}

export function useDFSecureConfirmBulkUpload() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { connection_id: string; file_name: string; rows: Record<string, unknown>[]; justification?: string }) =>
      confirmBulkUpload(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'bulk-operations'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role-assignments'] })
    },
  })
}

// ── Environment Comparison ───────────────────────

export function useDFSecureCompareEnvironments() {
  return useMutation({
    mutationFn: (data: CompareRequest) => compareEnvironments(data),
  })
}

// ── Access Reviews ───────────────────────────────

export function useDFSecureAccessReviews(opts?: { connection_id?: string; status?: string }) {
  return useQuery<AccessReviewListResponse>({
    queryKey: ['dfsecure', 'access-reviews', opts],
    queryFn: () => listAccessReviews(opts),
  })
}

export function useDFSecureCreateAccessReview() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: AccessReviewCreateInput) => createAccessReview(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'access-reviews'] })
    },
  })
}

export function useDFSecureImportReviewSignoff() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ reviewId, file }: { reviewId: string; file: File }) =>
      importReviewSignoff(reviewId, file),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'access-reviews'] })
    },
  })
}

// ── Data Security Templates ─────────────────────

export function useDFSecureDataSecurityTemplates(opts?: { module?: string; security_context?: string }) {
  return useQuery<{ items: DataSecurityTemplate[]; total: number }>({
    queryKey: ['dfsecure', 'data-security-templates', opts],
    queryFn: () => listDataSecurityTemplates(opts),
  })
}

// ── Notifications ─────────────────────────────────

export function useDFSecureNotificationsList(opts?: { unread_only?: boolean; skip?: number; limit?: number }) {
  return useQuery<NotificationListResponse>({
    queryKey: ['dfsecure', 'notifications', opts],
    queryFn: () => listNotifications(opts),
  })
}

export function useDFSecureUnreadCount() {
  return useQuery<{ count: number }>({
    queryKey: ['dfsecure', 'notifications', 'unread-count'],
    queryFn: getUnreadCount,
    refetchInterval: 30_000,
  })
}

export function useDFSecureMarkNotificationRead() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => markNotificationRead(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'notifications'] })
    },
  })
}

export function useDFSecureMarkAllRead() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => markAllNotificationsRead(),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'notifications'] })
    },
  })
}

export function useDFSecureNotificationPreferences() {
  return useQuery<NotificationPreferences>({
    queryKey: ['dfsecure', 'notification-preferences'],
    queryFn: getNotificationPreferences,
  })
}

export function useDFSecureUpdateNotificationPreferences() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (prefs: Partial<NotificationPreferences>) => updateNotificationPreferences(prefs),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'notification-preferences'] })
    },
  })
}

// ── Remediation ───────────────────────────────────

export function useDFSecureMitigatingControls(opts?: { is_active?: boolean }) {
  return useQuery<{ items: MitigatingControl[]; total: number }>({
    queryKey: ['dfsecure', 'mitigating-controls', opts],
    queryFn: () => listMitigatingControls(opts),
  })
}

export function useDFSecureCreateMitigatingControl() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: Partial<MitigatingControl>) => createMitigatingControl(data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'mitigating-controls'] }) },
  })
}

export function useDFSecureUpdateMitigatingControl() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<MitigatingControl> }) => updateMitigatingControl(id, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'mitigating-controls'] }) },
  })
}

export function useDFSecureDeleteMitigatingControl() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteMitigatingControl(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'mitigating-controls'] }) },
  })
}

export function useDFSecureSeedMitigatingControls() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => seedMitigatingControls(),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'mitigating-controls'] }) },
  })
}

export function useDFSecureAssignRemediation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ violationId, data }: { violationId: string; data: { action: string; deadline?: string; assigned_to?: string; justification?: string; mitigating_control_id?: string } }) =>
      assignRemediation(violationId, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'sod'] }) },
  })
}

export function useDFSecureUpdateRemediationStatus() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ violationId, status }: { violationId: string; status: string }) => updateRemediationStatus(violationId, status),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'sod'] }) },
  })
}

// ── Monitoring ────────────────────────────────────

export function useDFSecureMonitoringEvents(opts?: { connection_id?: string; event_type?: string; is_authorized?: boolean; unacknowledged_only?: boolean }) {
  return useQuery<{ items: MonitoringEvent[]; total: number }>({
    queryKey: ['dfsecure', 'monitoring', 'events', opts],
    queryFn: () => listMonitoringEvents(opts),
  })
}

export function useDFSecureAcknowledgeMonitoringEvent() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => acknowledgeMonitoringEvent(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'monitoring'] }) },
  })
}

export function useDFSecureMonitoringDashboard(connectionId?: string) {
  return useQuery<{ total_events_24h: number; unauthorized_24h: number; unacknowledged_24h: number }>({
    queryKey: ['dfsecure', 'monitoring', 'dashboard', connectionId],
    queryFn: () => getMonitoringDashboard(connectionId),
  })
}

// ── Lifecycle (JML Leaver) ─────────────────────────

export function useDFSecureLeavers(opts?: { connection_id?: string; lifecycle_status?: string }) {
  return useQuery<{ items: LeaverUser[]; total: number }>({
    queryKey: ['dfsecure', 'lifecycle', 'leavers', opts],
    queryFn: () => listLeavers(opts),
  })
}

export function useDFSecureLeaverStats(connectionId?: string) {
  return useQuery<LeaverStats>({
    queryKey: ['dfsecure', 'lifecycle', 'stats', connectionId],
    queryFn: () => getLeaverStats(connectionId),
  })
}

export function useDFSecureRevokeLeaver() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (userId: string) => revokeLeaver(userId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'lifecycle'] }) },
  })
}

export function useDFSecureRetainLeaver() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (userId: string) => retainLeaver(userId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'lifecycle'] }) },
  })
}

export function useDFSecureArchiveLeaver() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (userId: string) => archiveLeaver(userId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'lifecycle'] }) },
  })
}

export function useDFSecureAcknowledgeMover() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (userId: string) => acknowledgeMover(userId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['dfsecure', 'lifecycle'] }) },
  })
}

// ── Governance Bridge ─────────────────────────────

export function useDFSecureGovernanceIssues(projectId: string) {
  return useQuery<{ items: GovernanceIssue[]; total: number }>({
    queryKey: ['dfsecure', 'governance', 'issues', projectId],
    queryFn: () => listGovernanceIssues(projectId),
    enabled: !!projectId,
  })
}

export function useDFSecureGovernanceStats(projectId: string) {
  return useQuery<GovernanceStats>({
    queryKey: ['dfsecure', 'governance', 'stats', projectId],
    queryFn: () => getGovernanceStats(projectId),
    enabled: !!projectId,
  })
}

// ── Compliance Tags (v2 Phase 2) ─────────────────

export function useDFSecureComplianceTags(opts?: { framework?: string; resource_type?: string; resource_id?: string; is_active?: boolean }) {
  return useQuery<ComplianceTagListResponse>({
    queryKey: ['dfsecure', 'compliance-tags', opts],
    queryFn: () => listComplianceTags(opts),
  })
}

export function useDFSecureTagsForResource(resourceType: string, resourceId: string) {
  return useQuery<ComplianceTagListResponse>({
    queryKey: ['dfsecure', 'compliance-tags', 'resource', resourceType, resourceId],
    queryFn: () => getTagsForResource(resourceType, resourceId),
    enabled: !!resourceType && !!resourceId,
  })
}

export function useDFSecureCreateComplianceTag() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: ComplianceTagCreateInput) => createComplianceTag(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'compliance-tags'] }),
  })
}

export function useDFSecureUpdateComplianceTag() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ComplianceTagCreateInput> & { is_active?: boolean } }) => updateComplianceTag(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'compliance-tags'] }),
  })
}

export function useDFSecureDeleteComplianceTag() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteComplianceTag(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'compliance-tags'] }),
  })
}

export function useDFSecureSeedComplianceTags() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => seedComplianceTags(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'compliance-tags'] }),
  })
}

// ── SoD Simulation (v2 Phase 2) ──────────────────

export function useDFSecureSimulateSoD() {
  return useMutation({
    mutationFn: ({ fusionUserId, proposedRoleCodes, connectionId }: {
      fusionUserId: string
      proposedRoleCodes: string[]
      connectionId?: string
    }) => simulateSoD(fusionUserId, proposedRoleCodes, connectionId),
  })
}

// ── Role Hierarchy (Phase 2 Break 2) ──────────────────────

export function useDFSecureRoleHierarchy(roleId: string | undefined, connectionId: string | undefined) {
  return useQuery({
    queryKey: ['dfsecure', 'role_hierarchy', roleId, connectionId],
    queryFn: () => getRoleHierarchy(roleId!, connectionId!),
    enabled: !!roleId && !!connectionId,
  })
}

// ── Dormant Role Detection (Phase 2 Break 2) ─────────────

export function useDFSecureDormantAssignments(opts?: { connection_id?: string; skip?: number; limit?: number }) {
  return useQuery({
    queryKey: ['dfsecure', 'dormant_assignments', opts],
    queryFn: () => listDormantAssignments(opts),
  })
}

export function useDFSecureDormantCount(connectionId?: string) {
  return useQuery({
    queryKey: ['dfsecure', 'dormant_count', connectionId],
    queryFn: () => getDormantCount(connectionId),
  })
}

export function useDFSecureBulkRemoveDormant() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (assignmentIds: string[]) => bulkRemoveDormant(assignmentIds),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'dormant_assignments'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'dormant_count'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'role_assignments'] })
    },
  })
}

// ── Approval Stages (Phase 2 Break 3) ─────────────────

export function useDFSecureApprovalStages(policyId: string | undefined) {
  return useQuery<ApprovalStageListResponse>({
    queryKey: ['dfsecure', 'approval-stages', policyId],
    queryFn: () => listApprovalStages(policyId!),
    enabled: !!policyId,
  })
}

export function useDFSecureCreateApprovalStage() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ policyId, data }: { policyId: string; data: ApprovalStageCreateInput }) =>
      createApprovalStage(policyId, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'approval-stages'] }),
  })
}

export function useDFSecureUpdateApprovalStage() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ stageId, data }: { stageId: string; data: Partial<ApprovalStageCreateInput> }) =>
      updateApprovalStage(stageId, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'approval-stages'] }),
  })
}

export function useDFSecureDeleteApprovalStage() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (stageId: string) => deleteApprovalStage(stageId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'approval-stages'] }),
  })
}

export function useDFSecureReorderApprovalStages() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ policyId, stageIds }: { policyId: string; stageIds: string[] }) =>
      reorderApprovalStages(policyId, stageIds),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'approval-stages'] }),
  })
}

export function useDFSecureStageDecisions(requestId: string | undefined) {
  return useQuery<ApprovalStageDecisionListResponse>({
    queryKey: ['dfsecure', 'stage-decisions', requestId],
    queryFn: () => listStageDecisions(requestId!),
    enabled: !!requestId,
  })
}

// ── Self-Service Access Requests (Phase 3) ─────────

export function useDFSecureSubmitAccessRequest() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: AccessRequestSubmitInput) => submitAccessRequest(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'my-requests'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

export function useDFSecureMyRequests(opts?: { connection_id?: string; status?: string; skip?: number; limit?: number }) {
  return useQuery<MyRequestsResponse>({
    queryKey: ['dfsecure', 'my-requests', opts],
    queryFn: () => listMyRequests(opts),
    staleTime: 15_000,
  })
}

export function useDFSecureRoleCatalog(opts?: { module?: string; search?: string; skip?: number; limit?: number }) {
  return useQuery<CatalogResponse>({
    queryKey: ['dfsecure', 'role-catalog', opts],
    queryFn: () => browseRoleCatalog(opts),
    staleTime: 60_000,
  })
}

export function useDFSecureWithdrawRequest() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (requestId: string) => withdrawAccessRequest(requestId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'my-requests'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

// ── Elevated/Firefighter Access (Phase 3) ───────────

export function useDFSecureRequestElevatedAccess() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: ElevatedAccessRequestInput) => requestElevatedAccess(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'elevated-access'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'approvals'] })
    },
  })
}

export function useDFSecureActiveElevatedSessions(connectionId?: string) {
  return useQuery<{ items: ElevatedAccessSession[]; total: number }>({
    queryKey: ['dfsecure', 'elevated-access', 'active', connectionId],
    queryFn: () => listActiveElevatedSessions(connectionId),
    refetchInterval: 30_000,
  })
}

export function useDFSecureActiveElevatedCount(connectionId?: string) {
  return useQuery<{ count: number }>({
    queryKey: ['dfsecure', 'elevated-access', 'count', connectionId],
    queryFn: () => getActiveElevatedCount(connectionId),
    refetchInterval: 30_000,
  })
}

export function useDFSecureElevatedHistory(opts?: { connection_id?: string; fusion_user_id?: string; skip?: number; limit?: number }) {
  return useQuery<{ items: ElevatedAccessSession[]; total: number }>({
    queryKey: ['dfsecure', 'elevated-access', 'history', opts],
    queryFn: () => listElevatedHistory(opts),
  })
}

export function useDFSecureRevokeElevatedSession() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (sessionId: string) => revokeElevatedSession(sessionId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'elevated-access'] })
    },
  })
}

// ── AI Risk Assessment (v2 Phase 4) ─────────────────

export function useDFSecureAssessUserRisk() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (userId: string) => assessUserRisk(userId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['dfsecure', 'users'] })
      qc.invalidateQueries({ queryKey: ['dfsecure', 'risk-stats'] })
    },
  })
}

export function useDFSecureBatchAssessRisk() {
  return useMutation({
    mutationFn: (connectionId: string) => batchAssessRisk(connectionId),
  })
}

export function useDFSecureRiskStats(connectionId?: string) {
  return useQuery<RiskStats>({
    queryKey: ['dfsecure', 'risk-stats', connectionId],
    queryFn: () => getRiskStats(connectionId),
    staleTime: 60_000,
  })
}

// ── Analytics (v2 Phase 4) ─────────────────

export function useDFSecureComplianceTrend(days = 30, connectionId?: string) {
  return useQuery<ComplianceTrendPoint[]>({
    queryKey: ['dfsecure', 'analytics', 'compliance-trend', days, connectionId],
    queryFn: () => getComplianceTrend(days, connectionId),
    staleTime: 120_000,
  })
}

export function useDFSecureAssignmentTrend(days = 30, connectionId?: string) {
  return useQuery<AssignmentTrendPoint[]>({
    queryKey: ['dfsecure', 'analytics', 'assignment-trend', days, connectionId],
    queryFn: () => getAssignmentTrend(days, connectionId),
    staleTime: 120_000,
  })
}

export function useDFSecureSoDTrend(days = 30, connectionId?: string) {
  return useQuery<SoDTrendPoint[]>({
    queryKey: ['dfsecure', 'analytics', 'sod-trend', days, connectionId],
    queryFn: () => getSoDTrend(days, connectionId),
    staleTime: 120_000,
  })
}

export function useDFSecureTopRoles(limit = 10, connectionId?: string) {
  return useQuery<TopRole[]>({
    queryKey: ['dfsecure', 'analytics', 'top-roles', limit, connectionId],
    queryFn: () => getTopRoles(limit, connectionId),
    staleTime: 120_000,
  })
}

export function useDFSecureRiskDistribution(connectionId?: string) {
  return useQuery<RiskDistribution>({
    queryKey: ['dfsecure', 'analytics', 'risk-distribution', connectionId],
    queryFn: () => getRiskDistribution(connectionId),
    staleTime: 120_000,
  })
}

// ── Webhooks (v2 Phase 4) ─────────────────

export function useDFSecureWebhooks() {
  return useQuery<{ items: WebhookConfig[]; total: number }>({
    queryKey: ['dfsecure', 'webhooks'],
    queryFn: listWebhooks,
  })
}

export function useDFSecureCreateWebhook() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: WebhookCreateInput) => createWebhook(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'webhooks'] }),
  })
}

export function useDFSecureUpdateWebhook() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: WebhookUpdateInput }) => updateWebhook(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'webhooks'] }),
  })
}

export function useDFSecureDeleteWebhook() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteWebhook(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'webhooks'] }),
  })
}

export function useDFSecureTestWebhook() {
  return useMutation({
    mutationFn: (id: string) => testWebhook(id),
  })
}

export function useDFSecureWebhookEventTypes() {
  return useQuery<{ event_types: string[] }>({
    queryKey: ['dfsecure', 'webhook-event-types'],
    queryFn: listWebhookEventTypes,
    staleTime: 300_000,
  })
}

// ── ITSM (v2 Phase 4) ──────────────────────

export function useDFSecureITSMIntegrations(connectionId?: string) {
  return useQuery<{ items: ITSMIntegration[]; total: number }>({
    queryKey: ['dfsecure', 'itsm', connectionId],
    queryFn: () => listITSMIntegrations(connectionId),
  })
}

export function useDFSecureCreateITSM() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: ITSMCreateInput) => createITSMIntegration(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'itsm'] }),
  })
}

export function useDFSecureDeleteITSM() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => deleteITSMIntegration(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'itsm'] }),
  })
}

export function useDFSecureTestITSM() {
  return useMutation({
    mutationFn: (id: string) => testITSMIntegration(id),
  })
}

// ── EBS Import (v2 Phase 4) ─────────────────

export function useDFSecureEBSMappings(skip = 0, limit = 100) {
  return useQuery<{ items: EBSRoleMapping[]; total: number }>({
    queryKey: ['dfsecure', 'ebs-mappings', skip, limit],
    queryFn: () => listEBSMappings(skip, limit),
  })
}

export function useDFSecureCreateEBSMapping() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: { ebs_responsibility_name: string; ebs_responsibility_key?: string; fusion_role_code?: string; mapping_status?: string; notes?: string }) => createEBSMapping(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'ebs-mappings'] }),
  })
}

export function useDFSecureSeedEBSMappings() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: () => seedEBSMappings(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['dfsecure', 'ebs-mappings'] }),
  })
}

export function useDFSecureAISuggestEBSMapping() {
  return useMutation({
    mutationFn: (name: string) => aiSuggestEBSMapping(name),
  })
}

// Re-export types for convenience
export type {
  DFSecureNotification, NotificationPreferences, MitigatingControl, MonitoringEvent,
  LeaverUser, LeaverStats, GovernanceIssue, GovernanceStats,
  ComplianceTagResponse, ComplianceTagListResponse, ComplianceTagCreateInput,
  SoDSimulateResponse, RoleHierarchyNode, DormantAssignmentListResponse,
  ApprovalStageResponse, ApprovalStageListResponse, ApprovalStageCreateInput,
  ApprovalStageDecisionListResponse,
  AccessRequestSubmitInput, AccessRequestSubmitResponse, MyRequestsResponse, CatalogResponse,
  ElevatedAccessSession, ElevatedAccessRequestInput,
  RiskAssessmentResult, RiskStats, RiskFinding,
  ComplianceTrendPoint, AssignmentTrendPoint, SoDTrendPoint, TopRole, RiskDistribution,
  WebhookConfig, WebhookCreateInput, WebhookUpdateInput,
  ITSMIntegration, ITSMCreateInput, EBSRoleMapping,
}
