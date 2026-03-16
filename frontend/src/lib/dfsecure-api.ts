/**
 * DFSecure — API Client
 * Fetch-based client for DFSecure REST endpoints.
 */

const BASE_URL = '/api/dfsecure'

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem('df_access_token')
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const url = `${BASE_URL}${path}`
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeaders(),
      ...options.headers,
    },
  })

  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `DFSecure API error: ${res.status}`)
  }

  if (res.status === 204) return null as T
  return res.json()
}

// ── Health ──────────────────────────────────────────
export interface HealthResponse {
  status: string
  service: string
  version: string
}

export interface HealthDetailedResponse extends HealthResponse {
  database: string
  celery_worker?: string
  celery_broker?: string
}

export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>('/health')
}

export function getHealthDetailed(): Promise<HealthDetailedResponse> {
  return request<HealthDetailedResponse>('/health/detailed')
}

// ── Connections ────────────────────────────────────
export interface ConnectionResponse {
  id: string
  name: string
  dfminer_connection_id?: string
  pod_url?: string
  environment?: string
  username?: string
  auth_type: string
  has_password: boolean
  has_oauth: boolean
  proxy_url?: string
  project_id?: string
  is_active: boolean
  monitoring_enabled: boolean
  monitoring_interval_minutes: number
  last_monitored_at?: string
  last_tested_at?: string
  last_test_status?: string
  created_at: string
  updated_at: string
  created_by?: string
}

export interface ConnectionListResponse {
  items: ConnectionResponse[]
  total: number
}

export interface ConnectionCreateInput {
  name: string
  pod_url: string
  environment?: string
  username?: string
  password?: string
  auth_type?: string
  oauth_client_id?: string
  oauth_client_secret?: string
  oauth_token_url?: string
  proxy_url?: string
  project_id?: string
}

export interface ConnectionTestResponse {
  success: boolean
  message: string
  duration_ms?: number
  server_info?: string
}

export function listConnections(project_id?: string): Promise<ConnectionListResponse> {
  const qs = project_id ? `?project_id=${project_id}` : ''
  return request<ConnectionListResponse>(`/connections${qs}`)
}

export function getConnection(id: string): Promise<ConnectionResponse> {
  return request<ConnectionResponse>(`/connections/${id}`)
}

export function createConnection(data: ConnectionCreateInput): Promise<ConnectionResponse> {
  return request<ConnectionResponse>('/connections', { method: 'POST', body: JSON.stringify(data) })
}

export function createConnectionFromDFMiner(data: { dfminer_connection_id: string; name?: string; environment?: string; project_id?: string }): Promise<ConnectionResponse> {
  return request<ConnectionResponse>('/connections/from-dfminer', { method: 'POST', body: JSON.stringify(data) })
}

export function updateConnection(id: string, data: Partial<ConnectionCreateInput>): Promise<ConnectionResponse> {
  return request<ConnectionResponse>(`/connections/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
}

export function deleteConnection(id: string): Promise<null> {
  return request<null>(`/connections/${id}`, { method: 'DELETE' })
}

export function testConnection(id: string): Promise<ConnectionTestResponse> {
  return request<ConnectionTestResponse>(`/connections/${id}/test`, { method: 'POST' })
}

/** Fetch DFMiner connections from the DFMiner API (same platform). */
export interface DFMinerConnectionBrief {
  id: string
  name: string
  pod_url?: string
  environment?: string
  auth_type?: string
}

export async function listDFMinerConnections(): Promise<DFMinerConnectionBrief[]> {
  const token = localStorage.getItem('df_access_token')
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch('/api/dfminer/connections', { headers })
  if (!res.ok) return []
  return res.json()
}

// ── Users ──────────────────────────────────────────
export interface FusionUserResponse {
  id: string
  connection_id: string
  fusion_user_id?: number
  username: string
  display_name?: string
  email?: string
  person_number?: string
  business_unit?: string
  user_category?: string
  account_status?: string
  last_synced_at?: string
  created_at: string
}

export interface FusionUserListResponse {
  items: FusionUserResponse[]
  total: number
}

export function listUsers(connection_id: string, opts?: { search?: string; skip?: number; limit?: number }): Promise<FusionUserListResponse> {
  const params = new URLSearchParams({ connection_id })
  if (opts?.search) params.set('search', opts.search)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  return request<FusionUserListResponse>(`/users?${params}`)
}

export function discoverUsers(data: { connection_id: string; limit?: number; username_filter?: string }): Promise<{ task_id: string; message: string }> {
  return request(`/users/discover`, { method: 'POST', body: JSON.stringify(data) })
}

export function getUser(id: string): Promise<FusionUserResponse> {
  return request<FusionUserResponse>(`/users/${id}`)
}

export function syncUser(id: string): Promise<FusionUserResponse> {
  return request<FusionUserResponse>(`/users/${id}/sync`, { method: 'POST' })
}

export function getUserRoles(id: string): Promise<{ items: Record<string, unknown>[]; total: number }> {
  return request(`/users/${id}/roles`)
}

export function getUserDataAccess(id: string): Promise<{ items: Record<string, unknown>[]; total: number }> {
  return request(`/users/${id}/data-access`)
}

// ── Roles ──────────────────────────────────────────
export interface RoleCatalogResponse {
  id: string
  role_code: string
  role_name: string
  role_type?: string
  module?: string
  description?: string
  is_seeded: boolean
  requires_data_access: boolean
  oracle_role_id?: number
  created_at: string
}

export interface RoleCatalogListResponse {
  items: RoleCatalogResponse[]
  total: number
}

export function listRoles(opts?: { module?: string; search?: string; is_seeded?: boolean; skip?: number; limit?: number }): Promise<RoleCatalogListResponse> {
  const params = new URLSearchParams()
  if (opts?.module) params.set('module', opts.module)
  if (opts?.search) params.set('search', opts.search)
  if (opts?.is_seeded !== undefined) params.set('is_seeded', String(opts.is_seeded))
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<RoleCatalogListResponse>(`/roles${qs ? `?${qs}` : ''}`)
}

export function discoverRoles(connection_id: string): Promise<{ task_id: string; message: string }> {
  return request(`/roles/discover`, { method: 'POST', body: JSON.stringify({ connection_id }) })
}

export function seedRoles(): Promise<{ created: number; updated: number; total: number }> {
  return request(`/roles/seed`, { method: 'POST' })
}

export function getRole(id: string): Promise<RoleCatalogResponse> {
  return request<RoleCatalogResponse>(`/roles/${id}`)
}

// ── Requirements ───────────────────────────────────
export interface RequirementResponse {
  id: string
  entity_code: string
  entity_name: string
  module: string
  operation_type: string
  operation_name: string
  fbdi_template?: string
  ess_job_definition?: string
  rest_endpoint?: string
  role_code: string
  role_requirement: string
  data_access_needed: string
  notes?: string
  display_order: number
  is_active: boolean
}

export interface RequirementListResponse {
  items: RequirementResponse[]
  total: number
}

export interface RequirementSummary {
  entity_code: string
  entity_name: string
  module: string
  role_count: number
  operations: string[]
}

export interface ModuleSummary {
  module: string
  entity_count: number
  role_count: number
}

export function listRequirements(opts?: { module?: string; entity_code?: string; operation_type?: string }): Promise<RequirementListResponse> {
  const params = new URLSearchParams()
  if (opts?.module) params.set('module', opts.module)
  if (opts?.entity_code) params.set('entity_code', opts.entity_code)
  if (opts?.operation_type) params.set('operation_type', opts.operation_type)
  const qs = params.toString()
  return request<RequirementListResponse>(`/requirements${qs ? `?${qs}` : ''}`)
}

export function requirementsSummary(): Promise<{ items: RequirementSummary[]; total: number }> {
  return request(`/requirements/summary`)
}

export function requirementsModules(): Promise<{ items: ModuleSummary[] }> {
  return request(`/requirements/modules`)
}

export function seedRequirements(): Promise<{ roles_created: number; roles_updated: number; requirements_created: number; requirements_updated: number }> {
  return request(`/requirements/seed`, { method: 'POST' })
}

export function getEntityRoles(entity_code: string): Promise<RequirementListResponse> {
  return request<RequirementListResponse>(`/requirements/${entity_code}/roles`)
}

export interface RequirementCreateInput {
  entity_code: string
  entity_name: string
  module: string
  operation_type: string
  operation_name: string
  fbdi_template?: string
  ess_job_definition?: string
  rest_endpoint?: string
  role_code: string
  role_requirement?: string
  data_access_needed?: string
  notes?: string
  display_order?: number
}

export interface RequirementUpdateInput {
  entity_code?: string
  entity_name?: string
  module?: string
  operation_type?: string
  operation_name?: string
  fbdi_template?: string
  ess_job_definition?: string
  rest_endpoint?: string
  role_code?: string
  role_requirement?: string
  data_access_needed?: string
  notes?: string
  display_order?: number
  is_active?: boolean
}

export function createRequirement(data: RequirementCreateInput): Promise<RequirementResponse> {
  return request<RequirementResponse>('/requirements', { method: 'POST', body: JSON.stringify(data) })
}

export function updateRequirement(id: string, data: RequirementUpdateInput): Promise<RequirementResponse> {
  return request<RequirementResponse>(`/requirements/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
}

export function deleteRequirement(id: string): Promise<null> {
  return request<null>(`/requirements/${id}`, { method: 'DELETE' })
}

// ── Scans ─────────────────────────────────────────
export interface ScanResponse {
  id: string
  connection_id: string
  project_id?: string
  scan_type: string
  target_entity_codes?: string[]
  target_user_ids?: string[]
  status: string
  total_users?: number
  users_compliant?: number
  users_non_compliant?: number
  started_at?: string
  completed_at?: string
  error_message?: string
  created_by?: string
  created_at: string
  updated_at: string
}

export interface ScanListResponse {
  items: ScanResponse[]
  total: number
}

export interface ScanStartResponse {
  scan_id: string
  task_id: string
  message: string
}

export interface ScanResultResponse {
  id: string
  scan_id: string
  fusion_user_id: string
  entity_code: string
  operation_type?: string
  required_role_code: string
  has_role: boolean
  has_data_access: boolean
  data_access_details?: Record<string, unknown>
  compliance_status: string
  recommendation?: string
  created_at: string
}

export interface ScanResultListResponse {
  items: ScanResultResponse[]
  total: number
}

export interface ScanDashboardResponse {
  total_scans: number
  last_scan_at?: string
  last_scan_status?: string
  total_users_scanned: number
  users_compliant: number
  users_non_compliant: number
  compliance_rate: number
  top_missing_roles: Record<string, unknown>[]
  entity_compliance: Record<string, unknown>[]
}

export interface QuickCheckResponse {
  fusion_user_id: string
  entity_code: string
  entity_name: string
  is_compliant: boolean
  missing_roles: string[]
  has_data_access: boolean
  details: ScanResultResponse[]
}

export function createScan(data: {
  connection_id: string
  project_id?: string
  scan_type?: string
  target_entity_codes?: string[]
  target_user_ids?: string[]
}): Promise<ScanStartResponse> {
  return request<ScanStartResponse>('/scans', { method: 'POST', body: JSON.stringify(data) })
}

export function listScans(opts?: { connection_id?: string; skip?: number; limit?: number }): Promise<ScanListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<ScanListResponse>(`/scans${qs ? `?${qs}` : ''}`)
}

export function getScan(id: string): Promise<ScanResponse> {
  return request<ScanResponse>(`/scans/${id}`)
}

export function getScanResults(scanId: string, opts?: {
  entity_code?: string
  fusion_user_id?: string
  compliance_status?: string
  skip?: number
  limit?: number
}): Promise<ScanResultListResponse> {
  const params = new URLSearchParams()
  if (opts?.entity_code) params.set('entity_code', opts.entity_code)
  if (opts?.fusion_user_id) params.set('fusion_user_id', opts.fusion_user_id)
  if (opts?.compliance_status) params.set('compliance_status', opts.compliance_status)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<ScanResultListResponse>(`/scans/${scanId}/results${qs ? `?${qs}` : ''}`)
}

export function getScanDashboard(connection_id?: string): Promise<ScanDashboardResponse> {
  const qs = connection_id ? `?connection_id=${connection_id}` : ''
  return request<ScanDashboardResponse>(`/scans/dashboard${qs}`)
}

export function quickCheck(data: {
  connection_id: string
  fusion_user_id: string
  entity_code: string
}): Promise<QuickCheckResponse> {
  return request<QuickCheckResponse>('/scans/quick-check', { method: 'POST', body: JSON.stringify(data) })
}

// ── Railguard Policies ────────────────────────────
export interface RailguardPolicyResponse {
  id: string
  connection_id: string
  operation_type: string
  policy: string
  approver_user_ids?: string[]
  notify_on_auto_approve: boolean
  max_auto_approve_count?: number
  is_active: boolean
  sod_enforcement_mode?: string
  created_at: string
  updated_at: string
}

export interface RailguardPolicyListResponse {
  items: RailguardPolicyResponse[]
  total: number
}

export interface RailguardDefaultPolicy {
  operation_type: string
  default_policy: string
  risk_level: string
  description: string
}

export function listRailguardPolicies(connection_id: string): Promise<RailguardPolicyListResponse> {
  return request<RailguardPolicyListResponse>(`/railguard/policies?connection_id=${connection_id}`)
}

export function createRailguardPolicy(data: {
  connection_id: string
  operation_type: string
  policy: string
  approver_user_ids?: string[]
}): Promise<RailguardPolicyResponse> {
  return request<RailguardPolicyResponse>('/railguard/policies', { method: 'POST', body: JSON.stringify(data) })
}

export function updateRailguardPolicy(id: string, data: Partial<{
  policy: string
  approver_user_ids: string[]
  is_active: boolean
}>): Promise<RailguardPolicyResponse> {
  return request<RailguardPolicyResponse>(`/railguard/policies/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
}

export function getRailguardDefaults(): Promise<{ items: RailguardDefaultPolicy[] }> {
  return request('/railguard/policies/defaults')
}

export function seedRailguardPolicies(connection_id: string): Promise<{ created: number; message: string }> {
  return request(`/railguard/policies/seed?connection_id=${connection_id}`, { method: 'POST' })
}

// ── Approval Requests ─────────────────────────────
export interface ApprovalRequestResponse {
  id: string
  connection_id: string
  policy_id?: string
  request_type: string
  risk_level: string
  status: string
  requester_id: string
  target_fusion_user_id?: string
  target_summary?: string
  operation_payload?: Record<string, unknown>
  justification?: string
  approver_user_ids?: string[]
  approved_by?: string
  approved_at?: string
  rejected_by?: string
  rejected_at?: string
  rejection_reason?: string
  execution_result?: Record<string, unknown>
  execution_error?: string
  // v2 — Multi-Stage Approval
  current_stage: number
  total_stages: number
  // v2 — SoD Pre-Check
  sod_conflicts?: Record<string, unknown>
  sod_override_justification?: string
  // v2 — Governance Bridge
  governance_issue_id?: string
  governance_issue_number?: string
  created_at: string
  updated_at: string
}

export interface ApprovalRequestListResponse {
  items: ApprovalRequestResponse[]
  total: number
}

export interface ApprovalCommentResponse {
  id: string
  request_id: string
  user_id: string
  comment: string
  action: string
  created_at: string
}

export interface ApprovalDashboardResponse {
  pending_count: number
  approved_today: number
  rejected_today: number
  my_pending_approvals: number
  my_pending_requests: number
  recent_requests: ApprovalRequestResponse[]
}

export function listApprovals(opts?: {
  connection_id?: string
  status?: string
  filter?: string
  skip?: number
  limit?: number
}): Promise<ApprovalRequestListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.status) params.set('status', opts.status)
  if (opts?.filter) params.set('filter', opts.filter)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<ApprovalRequestListResponse>(`/approvals${qs ? `?${qs}` : ''}`)
}

export function getApproval(id: string): Promise<ApprovalRequestResponse> {
  return request<ApprovalRequestResponse>(`/approvals/${id}`)
}

export function approveRequest(id: string, comment?: string): Promise<ApprovalRequestResponse> {
  return request<ApprovalRequestResponse>(`/approvals/${id}/approve`, { method: 'POST', body: JSON.stringify({ comment }) })
}

export function rejectRequest(id: string, reason: string, comment?: string): Promise<ApprovalRequestResponse> {
  return request<ApprovalRequestResponse>(`/approvals/${id}/reject`, { method: 'POST', body: JSON.stringify({ reason, comment }) })
}

export function cancelApproval(id: string): Promise<ApprovalRequestResponse> {
  return request<ApprovalRequestResponse>(`/approvals/${id}/cancel`, { method: 'POST' })
}

export function getApprovalComments(id: string): Promise<{ items: ApprovalCommentResponse[] }> {
  return request(`/approvals/${id}/comments`)
}

export function addApprovalComment(id: string, comment: string): Promise<ApprovalCommentResponse> {
  return request<ApprovalCommentResponse>(`/approvals/${id}/comments`, { method: 'POST', body: JSON.stringify({ comment }) })
}

export function getApprovalDashboard(connection_id?: string): Promise<ApprovalDashboardResponse> {
  const qs = connection_id ? `?connection_id=${connection_id}` : ''
  return request<ApprovalDashboardResponse>(`/approvals/dashboard${qs}`)
}

// ── Role Assignments ──────────────────────────────
export interface RoleAssignmentResponse {
  id: string
  connection_id: string
  fusion_user_id: string
  role_id?: string
  role_code: string
  assignment_status: string
  assigned_by?: string
  assigned_at?: string
  removed_at?: string
  oracle_assignment_id?: number
  error_message?: string
  // v2 — Time-Bound
  expires_at?: string
  expiry_action?: string
  expiry_notified_at?: string
  expired_by_system?: boolean
  created_at: string
  updated_at: string
}

export interface RoleAssignmentListResponse {
  items: RoleAssignmentResponse[]
  total: number
}

export function listRoleAssignments(opts?: {
  connection_id?: string
  fusion_user_id?: string
  status?: string
  skip?: number
  limit?: number
}): Promise<RoleAssignmentListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.fusion_user_id) params.set('fusion_user_id', opts.fusion_user_id)
  if (opts?.status) params.set('status', opts.status)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<RoleAssignmentListResponse>(`/role-assignments${qs ? `?${qs}` : ''}`)
}

export function assignRole(data: {
  connection_id: string
  fusion_user_id: string
  role_code: string
  justification?: string
  expires_at?: string
  expiry_action?: string
}): Promise<Record<string, unknown>> {
  return request('/role-assignments', { method: 'POST', body: JSON.stringify(data) })
}

export function removeRole(id: string, justification?: string): Promise<Record<string, unknown>> {
  const qs = justification ? `?justification=${encodeURIComponent(justification)}` : ''
  return request(`/role-assignments/${id}${qs}`, { method: 'DELETE' })
}

export function provisionForEntity(data: {
  connection_id: string
  fusion_user_id: string
  entity_code: string
  justification?: string
  expires_at?: string
  expiry_action?: string
}): Promise<Record<string, unknown>> {
  return request('/role-assignments/provision-for-entity', { method: 'POST', body: JSON.stringify(data) })
}

export function copyRolesFromUser(data: {
  connection_id: string
  source_fusion_user_id: string
  target_fusion_user_id: string
  justification?: string
  expires_at?: string
  expiry_action?: string
}): Promise<{ source_user_id: string; target_user_id: string; roles_copied: number; results: Record<string, unknown>[] }> {
  return request('/role-assignments/copy-from-user', { method: 'POST', body: JSON.stringify(data) })
}

// ── Data Access ───────────────────────────────────
export interface DataAccessAssignmentResponse {
  id: string
  connection_id: string
  fusion_user_id: string
  security_context: string
  security_value: string
  assignment_status: string
  created_at: string
  updated_at: string
}

export interface DataAccessAssignmentListResponse {
  items: DataAccessAssignmentResponse[]
  total: number
}

export function listDataAccess(opts?: {
  connection_id?: string
  fusion_user_id?: string
}): Promise<DataAccessAssignmentListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.fusion_user_id) params.set('fusion_user_id', opts.fusion_user_id)
  const qs = params.toString()
  return request<DataAccessAssignmentListResponse>(`/data-access${qs ? `?${qs}` : ''}`)
}

export function assignDataAccess(data: {
  connection_id: string
  fusion_user_id: string
  security_context: string
  security_value: string
  justification?: string
}): Promise<Record<string, unknown>> {
  return request('/data-access', { method: 'POST', body: JSON.stringify(data) })
}

export function fetchSecurityContexts(connection_id: string, context_type: string): Promise<{ context_type: string; items: Record<string, unknown>[]; total: number }> {
  return request(`/data-access/contexts/${context_type}?connection_id=${connection_id}`)
}

// ── ESS Jobs ──────────────────────────────────────
export interface ESSJobResponse {
  id: string
  connection_id: string
  job_type: string
  job_definition_name: string
  ess_request_id?: number
  status: string
  submitted_by?: string
  submitted_at?: string
  completed_at?: string
  result_message?: string
  created_at: string
  updated_at: string
}

export interface ESSJobListResponse {
  items: ESSJobResponse[]
  total: number
}

export interface ESSJobTemplate {
  job_type: string
  job_definition_name: string
  description: string
  category: string
}

export function listESSJobs(opts?: {
  connection_id?: string
  status?: string
  skip?: number
  limit?: number
}): Promise<ESSJobListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.status) params.set('status', opts.status)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<ESSJobListResponse>(`/ess-jobs${qs ? `?${qs}` : ''}`)
}

export function submitESSJob(data: {
  connection_id: string
  job_type: string
  parameters?: Record<string, unknown>
}): Promise<Record<string, unknown>> {
  return request('/ess-jobs', { method: 'POST', body: JSON.stringify(data) })
}

export function getESSJob(id: string): Promise<ESSJobResponse> {
  return request<ESSJobResponse>(`/ess-jobs/${id}`)
}

export function refreshESSJob(id: string): Promise<ESSJobResponse> {
  return request<ESSJobResponse>(`/ess-jobs/${id}/refresh`, { method: 'POST' })
}

export function getESSJobTemplates(): Promise<{ items: ESSJobTemplate[] }> {
  return request('/ess-jobs/templates')
}

// ── Audit Logs ────────────────────────────────────
export interface AuditLogResponse {
  id: string
  user_id?: string
  action: string
  resource_type?: string
  resource_id?: string
  connection_id?: string
  detail?: Record<string, unknown>
  ip_address?: string
  created_at: string
}

export interface AuditLogListResponse {
  items: AuditLogResponse[]
  total: number
}

export function listAuditLogs(opts?: {
  connection_id?: string
  action?: string
  user_id_filter?: string
  resource_type?: string
  skip?: number
  limit?: number
}): Promise<AuditLogListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.action) params.set('action', opts.action)
  if (opts?.user_id_filter) params.set('user_id_filter', opts.user_id_filter)
  if (opts?.resource_type) params.set('resource_type', opts.resource_type)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<AuditLogListResponse>(`/audit${qs ? `?${qs}` : ''}`)
}

export function getDistinctAuditActions(): Promise<{ actions: string[] }> {
  return request('/audit/actions')
}

// ── Role Profiles ─────────────────────────────────
export interface RoleProfileItemResponse {
  id: string
  profile_id: string
  role_code: string
  role_id?: string
  is_required: boolean
  display_order: number
}

export interface RoleProfileDataAccessResponse {
  id: string
  profile_id: string
  security_context: string
  description?: string
  is_required: boolean
  display_order: number
}

export interface RoleProfileResponse {
  id: string
  name: string
  description?: string
  module: string
  is_seeded: boolean
  is_active: boolean
  created_by?: string
  items: RoleProfileItemResponse[]
  data_access: RoleProfileDataAccessResponse[]
}

export interface RoleProfileListResponse {
  items: RoleProfileResponse[]
  total: number
}

export interface RoleProfileCreateInput {
  name: string
  description?: string
  module: string
  items: { role_code: string; is_required?: boolean; display_order?: number }[]
  data_access?: { security_context: string; description?: string; is_required?: boolean; display_order?: number }[]
}

export interface ApplyProfileInput {
  connection_id: string
  fusion_user_id: string
  profile_id: string
  security_values?: Record<string, string>
  justification?: string
}

export interface ApplyProfileResponse {
  profile_name: string
  roles_submitted: number
  data_access_submitted: number
  results: Record<string, unknown>[]
}

export function listRoleProfiles(opts?: { module?: string; is_active?: boolean }): Promise<RoleProfileListResponse> {
  const params = new URLSearchParams()
  if (opts?.module) params.set('module', opts.module)
  if (opts?.is_active !== undefined) params.set('is_active', String(opts.is_active))
  const qs = params.toString()
  return request<RoleProfileListResponse>(`/role-profiles${qs ? `?${qs}` : ''}`)
}

export function getRoleProfile(id: string): Promise<RoleProfileResponse> {
  return request<RoleProfileResponse>(`/role-profiles/${id}`)
}

export function createRoleProfile(data: RoleProfileCreateInput): Promise<RoleProfileResponse> {
  return request<RoleProfileResponse>('/role-profiles', { method: 'POST', body: JSON.stringify(data) })
}

export function updateRoleProfile(id: string, data: Partial<RoleProfileCreateInput> & { is_active?: boolean }): Promise<RoleProfileResponse> {
  return request<RoleProfileResponse>(`/role-profiles/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
}

export function deleteRoleProfile(id: string): Promise<null> {
  return request<null>(`/role-profiles/${id}`, { method: 'DELETE' })
}

export function applyRoleProfile(data: ApplyProfileInput): Promise<ApplyProfileResponse> {
  return request<ApplyProfileResponse>('/role-profiles/apply', { method: 'POST', body: JSON.stringify(data) })
}

export function seedRoleProfiles(): Promise<{ created: number; updated: number }> {
  return request('/role-profiles/seed', { method: 'POST' })
}

// ── SoD (Segregation of Duties) ──────────────────
export interface SoDRuleResponse {
  id: string
  name: string
  description?: string
  role_code_a: string
  role_code_b: string
  severity: string
  category?: string
  is_seeded: boolean
  is_active: boolean
}

export interface SoDRuleListResponse {
  items: SoDRuleResponse[]
  total: number
}

export interface SoDRuleCreateInput {
  name: string
  description?: string
  role_code_a: string
  role_code_b: string
  severity?: string
  category?: string
}

export interface SoDViolationResponse {
  id: string
  scan_id: string
  fusion_user_id: string
  sod_rule_id: string
  role_code_a: string
  role_code_b: string
  severity: string
  status: string
  acknowledged_by?: string
  mitigation_notes?: string
  // v2 — Remediation
  remediation_action?: string
  remediation_status: string
  remediation_deadline?: string
  remediation_assigned_to?: string
  remediation_completed_at?: string
  mitigating_control_id?: string
  risk_acceptance_justification?: string
  risk_accepted_by?: string
  // v2 — Governance Bridge
  governance_issue_id?: string
  governance_issue_number?: string
}

export interface SoDViolationListResponse {
  items: SoDViolationResponse[]
  total: number
}

export interface SoDCheckResponse {
  fusion_user_id: string
  violations: Record<string, unknown>[]
  total: number
}

export function listSoDRules(opts?: { category?: string; severity?: string; is_active?: boolean }): Promise<SoDRuleListResponse> {
  const params = new URLSearchParams()
  if (opts?.category) params.set('category', opts.category)
  if (opts?.severity) params.set('severity', opts.severity)
  if (opts?.is_active !== undefined) params.set('is_active', String(opts.is_active))
  const qs = params.toString()
  return request<SoDRuleListResponse>(`/sod/rules${qs ? `?${qs}` : ''}`)
}

export function createSoDRule(data: SoDRuleCreateInput): Promise<SoDRuleResponse> {
  return request<SoDRuleResponse>('/sod/rules', { method: 'POST', body: JSON.stringify(data) })
}

export function updateSoDRule(id: string, data: Partial<SoDRuleCreateInput> & { is_active?: boolean }): Promise<SoDRuleResponse> {
  return request<SoDRuleResponse>(`/sod/rules/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
}

export function deleteSoDRule(id: string): Promise<null> {
  return request<null>(`/sod/rules/${id}`, { method: 'DELETE' })
}

export function seedSoDRules(): Promise<{ created: number; updated: number }> {
  return request('/sod/rules/seed', { method: 'POST' })
}

export interface SoDPreCheckResponse {
  fusion_user_id: string
  role_code: string
  conflicts: { rule_id: string; rule_name: string; role_code_a: string; role_code_b: string; severity: string; category?: string }[]
  would_violate: boolean
}

export function preCheckSoD(fusionUserId: string, roleCode: string, connectionId?: string): Promise<SoDPreCheckResponse> {
  const params = new URLSearchParams({ role_code: roleCode })
  if (connectionId) params.set('connection_id', connectionId)
  return request<SoDPreCheckResponse>(`/sod/pre-check/${fusionUserId}?${params}`)
}

export function checkUserSoD(fusionUserId: string, connectionId?: string): Promise<SoDCheckResponse> {
  const qs = connectionId ? `?connection_id=${connectionId}` : ''
  return request<SoDCheckResponse>(`/sod/check/${fusionUserId}${qs}`)
}

export function listSoDViolations(opts?: {
  scan_id?: string
  fusion_user_id?: string
  severity?: string
  status?: string
  skip?: number
  limit?: number
}): Promise<SoDViolationListResponse> {
  const params = new URLSearchParams()
  if (opts?.scan_id) params.set('scan_id', opts.scan_id)
  if (opts?.fusion_user_id) params.set('fusion_user_id', opts.fusion_user_id)
  if (opts?.severity) params.set('severity', opts.severity)
  if (opts?.status) params.set('status', opts.status)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<SoDViolationListResponse>(`/sod/violations${qs ? `?${qs}` : ''}`)
}

export function acknowledgeSoDViolation(id: string, notes?: string): Promise<SoDViolationResponse> {
  const qs = notes ? `?notes=${encodeURIComponent(notes)}` : ''
  return request<SoDViolationResponse>(`/sod/violations/${id}/acknowledge${qs}`, { method: 'POST' })
}

export function mitigateSoDViolation(id: string, notes: string): Promise<SoDViolationResponse> {
  return request<SoDViolationResponse>(`/sod/violations/${id}/mitigate?notes=${encodeURIComponent(notes)}`, { method: 'POST' })
}

// ── Bulk Operations ───────────────────────────────
export interface BulkOperationItemResponse {
  id: string
  bulk_operation_id: string
  fusion_user_id?: string
  username: string
  role_code: string
  action: string
  status: string
  approval_request_id?: string
  error_message?: string
  processed_at?: string
}

export interface BulkOperationResponse {
  id: string
  connection_id: string
  operation_type: string
  status: string
  total_items: number
  items_processed: number
  items_succeeded: number
  items_failed: number
  source_file_name?: string
  result_summary?: Record<string, unknown>
  started_at?: string
  completed_at?: string
  created_by: string
  created_at: string
}

export interface BulkOperationListResponse {
  items: BulkOperationResponse[]
  total: number
}

export interface BulkOperationDetailResponse extends BulkOperationResponse {
  items: BulkOperationItemResponse[]
}

export interface BulkUploadPreviewRow {
  row_number: number
  username: string
  role_code: string
  action: string
  valid: boolean
  error?: string
}

export interface BulkUploadPreviewResponse {
  file_name: string
  total_rows: number
  valid_rows: number
  invalid_rows: number
  rows: BulkUploadPreviewRow[]
}

export function listBulkOperations(opts?: { connection_id?: string; status?: string }): Promise<BulkOperationListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.status) params.set('status', opts.status)
  const qs = params.toString()
  return request<BulkOperationListResponse>(`/bulk-operations${qs ? `?${qs}` : ''}`)
}

export function getBulkOperation(id: string): Promise<BulkOperationDetailResponse> {
  return request<BulkOperationDetailResponse>(`/bulk-operations/${id}`)
}

export async function previewBulkUpload(connectionId: string, file: File): Promise<BulkUploadPreviewResponse> {
  const formData = new FormData()
  formData.append('file', file)
  const resp = await fetch(`${BASE_URL}/bulk-operations/preview?connection_id=${connectionId}`, {
    method: 'POST',
    body: formData,
  })
  if (!resp.ok) throw new Error(`Preview failed: ${resp.statusText}`)
  return resp.json()
}

export function confirmBulkUpload(data: {
  connection_id: string
  file_name: string
  rows: Record<string, unknown>[]
  justification?: string
}): Promise<BulkOperationResponse> {
  return request<BulkOperationResponse>('/bulk-operations/confirm', { method: 'POST', body: JSON.stringify(data) })
}

export function bulkTemplateUrl(): string {
  return `${BASE_URL}/bulk-operations/template`
}

/** 7.12 — SSE progress stream URL for a bulk operation */
export function bulkProgressUrl(operationId: string): string {
  return `${BASE_URL}/bulk-operations/${operationId}/progress`
}

// ── Environment Comparison ────────────────────────
export interface ComparisonDiff {
  username: string
  only_in_source: string[]
  only_in_target: string[]
  common_roles: string[]
  source_role_count: number
  target_role_count: number
}

export interface ComparisonSummary {
  users_compared: number
  users_matching: number
  users_different: number
  only_in_source: number
  only_in_target: number
}

export interface ComparisonResponse {
  source_connection_id: string
  target_connection_id: string
  compared_at: string
  summary: ComparisonSummary
  differences: ComparisonDiff[]
}

export interface CompareRequest {
  source_connection_id: string
  target_connection_id: string
  username_filter?: string
  live?: boolean
}

export function compareEnvironments(data: CompareRequest): Promise<ComparisonResponse> {
  return request<ComparisonResponse>('/environment-comparison', { method: 'POST', body: JSON.stringify(data) })
}

// ── Access Reviews ────────────────────────────────
export interface AccessReviewResponse {
  id: string
  connection_id: string
  name: string
  status: string
  review_type: string
  target_modules?: string[]
  target_user_ids?: string[]
  due_date?: string
  total_items: number
  items_certified: number
  items_revoked: number
  items_pending: number
  completed_at?: string
  created_by: string
  notes?: string
  created_at: string
}

export interface AccessReviewListResponse {
  items: AccessReviewResponse[]
  total: number
}

export interface AccessReviewCreateInput {
  connection_id: string
  name: string
  review_type?: string
  target_modules?: string[]
  target_user_ids?: string[]
  due_date?: string
  notes?: string
}

export interface ImportSignoffResponse {
  review_id: string
  certified: number
  revoked: number
  errors: Record<string, unknown>[]
  status: string
}

export function listAccessReviews(opts?: { connection_id?: string; status?: string }): Promise<AccessReviewListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.status) params.set('status', opts.status)
  const qs = params.toString()
  return request<AccessReviewListResponse>(`/access-reviews${qs ? `?${qs}` : ''}`)
}

export function getAccessReview(id: string): Promise<AccessReviewResponse> {
  return request<AccessReviewResponse>(`/access-reviews/${id}`)
}

export function createAccessReview(data: AccessReviewCreateInput): Promise<AccessReviewResponse> {
  return request<AccessReviewResponse>('/access-reviews', { method: 'POST', body: JSON.stringify(data) })
}

export function exportReviewWorksheet(reviewId: string): string {
  return `${BASE_URL}/access-reviews/${reviewId}/export`
}

export async function importReviewSignoff(reviewId: string, file: File): Promise<ImportSignoffResponse> {
  const formData = new FormData()
  formData.append('file', file)
  const resp = await fetch(`${BASE_URL}/access-reviews/${reviewId}/import`, {
    method: 'POST',
    body: formData,
  })
  if (!resp.ok) throw new Error(`Import failed: ${resp.statusText}`)
  return resp.json()
}

// ── Data Security Templates ───────────────────────
export interface DataSecurityTemplate {
  name: string
  module: string
  security_context: string
  description: string
  oracle_policy: string
  applicable_roles: string[]
  required_parameters: string[]
}

export function listDataSecurityTemplates(opts?: { module?: string; security_context?: string }): Promise<{ items: DataSecurityTemplate[]; total: number }> {
  const params = new URLSearchParams()
  if (opts?.module) params.set('module', opts.module)
  if (opts?.security_context) params.set('security_context', opts.security_context)
  const qs = params.toString()
  return request(`/data-security-templates${qs ? `?${qs}` : ''}`)
}

export function listSecurityContextTypes(): Promise<{ items: string[] }> {
  return request('/data-security-templates/contexts')
}

export function getTemplatesForRole(roleCode: string): Promise<{ items: DataSecurityTemplate[]; total: number }> {
  return request(`/data-security-templates/for-role/${roleCode}`)
}

// ── Report Exports ────────────────────────────────
export function exportScanCSV(scanId: string): string {
  return `${BASE_URL}/scans/${scanId}/export/csv`
}

export function exportScanPDF(scanId: string): string {
  return `${BASE_URL}/scans/${scanId}/export/pdf`
}

export function exportScanXLSX(scanId: string): string {
  return `${BASE_URL}/scans/${scanId}/export/xlsx`
}

// ── Notifications ────────────────────────────────

export interface DFSecureNotification {
  id: string
  notification_type: string
  title: string
  message: string
  resource_type?: string
  resource_id?: string
  is_read: boolean
  read_at?: string
  created_at: string
}

export interface NotificationListResponse {
  items: DFSecureNotification[]
  total: number
  skip: number
  limit: number
}

export interface NotificationPreferences {
  email_enabled: boolean
  email_on_approval_pending: boolean
  email_on_approval_decided: boolean
  email_on_expiry_warning: boolean
  email_on_sod_violation: boolean
  email_on_scan_complete: boolean
  email_on_monitoring_alert: boolean
  in_app_enabled: boolean
}

export function listNotifications(params?: {
  unread_only?: boolean; skip?: number; limit?: number
}): Promise<NotificationListResponse> {
  const qs = new URLSearchParams()
  if (params?.unread_only) qs.set('unread_only', 'true')
  if (params?.skip) qs.set('skip', String(params.skip))
  if (params?.limit) qs.set('limit', String(params.limit))
  const q = qs.toString()
  return request(`/notifications${q ? `?${q}` : ''}`)
}

export function getUnreadCount(): Promise<{ count: number }> {
  return request('/notifications/unread-count')
}

export function markNotificationRead(id: string): Promise<{ status: string }> {
  return request(`/notifications/${id}/read`, { method: 'POST' })
}

export function markAllNotificationsRead(): Promise<{ marked: number }> {
  return request('/notifications/mark-all-read', { method: 'POST' })
}

export function getNotificationPreferences(): Promise<NotificationPreferences> {
  return request('/notifications/preferences')
}

export function updateNotificationPreferences(prefs: Partial<NotificationPreferences>): Promise<NotificationPreferences> {
  return request('/notifications/preferences', { method: 'PUT', body: JSON.stringify(prefs) })
}

export function getSSEStreamUrl(): string {
  return `${BASE_URL}/events/stream`
}

// ── Remediation ──────────────────────────────────

export interface MitigatingControl {
  id: string
  name: string
  description?: string
  control_type: string
  frequency: string
  owner_user_id?: string
  sox_control_id?: string
  is_active: boolean
  created_at: string
}

export function listMitigatingControls(params?: { is_active?: boolean }): Promise<{ items: MitigatingControl[]; total: number }> {
  const qs = new URLSearchParams()
  if (params?.is_active !== undefined) qs.set('is_active', String(params.is_active))
  const q = qs.toString()
  return request(`/remediation/controls${q ? `?${q}` : ''}`)
}

export function createMitigatingControl(data: Partial<MitigatingControl>): Promise<{ id: string; name: string }> {
  return request('/remediation/controls', { method: 'POST', body: JSON.stringify(data) })
}

export function updateMitigatingControl(id: string, data: Partial<MitigatingControl>): Promise<{ id: string; name: string }> {
  return request(`/remediation/controls/${id}`, { method: 'PUT', body: JSON.stringify(data) })
}

export function deleteMitigatingControl(id: string): Promise<{ status: string }> {
  return request(`/remediation/controls/${id}`, { method: 'DELETE' })
}

export function seedMitigatingControls(): Promise<{ created: number }> {
  return request('/remediation/controls/seed', { method: 'POST' })
}

export function assignRemediation(violationId: string, data: {
  action: string
  deadline?: string
  assigned_to?: string
  justification?: string
  mitigating_control_id?: string
}): Promise<{ id: string; remediation_action: string; remediation_status: string }> {
  return request(`/remediation/violations/${violationId}/remediate`, { method: 'POST', body: JSON.stringify(data) })
}

export function updateRemediationStatus(violationId: string, status: string): Promise<{ id: string; remediation_status: string }> {
  return request(`/remediation/violations/${violationId}/remediation-status`, { method: 'PATCH', body: JSON.stringify({ status }) })
}

// ── Monitoring ───────────────────────────────────

export interface MonitoringEvent {
  id: string
  connection_id: string
  event_type: string
  fusion_user_id?: string
  username: string
  detail?: Record<string, unknown>
  detected_at: string
  is_authorized: boolean | null
  acknowledged_by?: string
  acknowledged_at?: string
  created_at: string
  governance_issue_id?: string
  governance_issue_number?: string
}

export function listMonitoringEvents(params?: {
  connection_id?: string; event_type?: string; is_authorized?: boolean; unacknowledged_only?: boolean; skip?: number; limit?: number
}): Promise<{ items: MonitoringEvent[]; total: number }> {
  const qs = new URLSearchParams()
  if (params?.connection_id) qs.set('connection_id', params.connection_id)
  if (params?.event_type) qs.set('event_type', params.event_type)
  if (params?.is_authorized !== undefined) qs.set('is_authorized', String(params.is_authorized))
  if (params?.unacknowledged_only) qs.set('unacknowledged_only', 'true')
  if (params?.skip) qs.set('skip', String(params.skip))
  if (params?.limit) qs.set('limit', String(params.limit))
  const q = qs.toString()
  return request(`/monitoring/events${q ? `?${q}` : ''}`)
}

export function acknowledgeMonitoringEvent(id: string): Promise<{ id: string; acknowledged_at: string }> {
  return request(`/monitoring/events/${id}/acknowledge`, { method: 'POST' })
}

export function getMonitoringDashboard(connectionId?: string): Promise<{ total_events_24h: number; unauthorized_24h: number; unacknowledged_24h: number }> {
  const q = connectionId ? `?connection_id=${connectionId}` : ''
  return request(`/monitoring/dashboard${q}`)
}

// ── Lifecycle (JML Leaver) ────────────────────────

export interface LeaverUser {
  id: string
  connection_id: string
  username: string
  display_name?: string
  email?: string
  account_status?: string
  lifecycle_status: string
  leaver_detected_at?: string
  mover_detected_at?: string
  roles_revocation_mode?: string
  active_role_count: number
}

export interface LeaverStats {
  active: number
  leaver_detected: number
  mover: number
  roles_revoked: number
  archived: number
  total_pending_review: number
}

export function listLeavers(params?: {
  connection_id?: string; lifecycle_status?: string; skip?: number; limit?: number
}): Promise<{ items: LeaverUser[]; total: number }> {
  const qs = new URLSearchParams()
  if (params?.connection_id) qs.set('connection_id', params.connection_id)
  if (params?.lifecycle_status) qs.set('lifecycle_status', params.lifecycle_status)
  if (params?.skip) qs.set('skip', String(params.skip))
  if (params?.limit) qs.set('limit', String(params.limit))
  const q = qs.toString()
  return request(`/lifecycle/leavers${q ? `?${q}` : ''}`)
}

export function getLeaverStats(connectionId?: string): Promise<LeaverStats> {
  const q = connectionId ? `?connection_id=${connectionId}` : ''
  return request(`/lifecycle/leavers/stats${q}`)
}

export function revokeLeaver(userId: string): Promise<{ revoked: number; total_assignments: number }> {
  return request(`/lifecycle/leavers/${userId}/revoke`, { method: 'POST' })
}

export function retainLeaver(userId: string): Promise<{ status: string }> {
  return request(`/lifecycle/leavers/${userId}/retain`, { method: 'POST' })
}

export function archiveLeaver(userId: string): Promise<{ status: string }> {
  return request(`/lifecycle/leavers/${userId}/archive`, { method: 'POST' })
}

export function acknowledgeMover(userId: string): Promise<{ status: string; username: string }> {
  return request(`/lifecycle/movers/${userId}/acknowledge`, { method: 'POST' })
}

// ── Governance Bridge ─────────────────────────────

export interface GovernanceIssue {
  id: string
  issue_number: string
  title: string
  description: string
  severity: string
  status: string
  source: string
  affected_records?: number
  affected_data?: Record<string, unknown>
  created_at?: string
  resolved_at?: string
}

export interface GovernanceStats {
  total: number
  open: number
  resolved: number
  critical: number
}

export function listGovernanceIssues(projectId: string, skip = 0, limit = 50): Promise<{ items: GovernanceIssue[]; total: number }> {
  return request(`/governance/issues?project_id=${projectId}&skip=${skip}&limit=${limit}`)
}

export function getGovernanceStats(projectId: string): Promise<GovernanceStats> {
  return request(`/governance/stats?project_id=${projectId}`)
}

// ── Compliance Tags (v2 Phase 2) ─────────────────

export interface ComplianceTagResponse {
  id: string
  framework: string
  control_id: string
  control_name: string
  description?: string
  resource_type?: string
  resource_id?: string
  is_active: boolean
  created_by?: string
  created_at?: string
  updated_at?: string
}

export interface ComplianceTagListResponse {
  items: ComplianceTagResponse[]
  total: number
}

export interface ComplianceTagCreateInput {
  framework: string
  control_id: string
  control_name: string
  description?: string
  resource_type?: string
  resource_id?: string
}

export function listComplianceTags(opts?: {
  framework?: string; resource_type?: string; resource_id?: string; is_active?: boolean; skip?: number; limit?: number
}): Promise<ComplianceTagListResponse> {
  const params = new URLSearchParams()
  if (opts?.framework) params.set('framework', opts.framework)
  if (opts?.resource_type) params.set('resource_type', opts.resource_type)
  if (opts?.resource_id) params.set('resource_id', opts.resource_id)
  if (opts?.is_active !== undefined) params.set('is_active', String(opts.is_active))
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<ComplianceTagListResponse>(`/compliance-tags${qs ? `?${qs}` : ''}`)
}

export function getTagsForResource(resourceType: string, resourceId: string): Promise<ComplianceTagListResponse> {
  return request<ComplianceTagListResponse>(`/compliance-tags/resource/${resourceType}/${resourceId}`)
}

export function createComplianceTag(data: ComplianceTagCreateInput): Promise<ComplianceTagResponse> {
  return request<ComplianceTagResponse>('/compliance-tags', { method: 'POST', body: JSON.stringify(data) })
}

export function updateComplianceTag(id: string, data: Partial<ComplianceTagCreateInput> & { is_active?: boolean }): Promise<ComplianceTagResponse> {
  return request<ComplianceTagResponse>(`/compliance-tags/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
}

export function deleteComplianceTag(id: string): Promise<null> {
  return request<null>(`/compliance-tags/${id}`, { method: 'DELETE' })
}

export function bulkTagResource(resourceType: string, resourceId: string, tagIds: string[]): Promise<ComplianceTagListResponse> {
  return request<ComplianceTagListResponse>('/compliance-tags/bulk', {
    method: 'POST',
    body: JSON.stringify({ resource_type: resourceType, resource_id: resourceId, tag_ids: tagIds }),
  })
}

export function seedComplianceTags(): Promise<{ created: number; skipped: number }> {
  return request('/compliance-tags/seed', { method: 'POST' })
}

// ── SoD Simulation (v2 Phase 2) ──────────────────

export interface SoDSimulateResponse {
  fusion_user_id: string
  existing_roles: string[]
  proposed_roles: string[]
  combined_roles: string[]
  conflicts: { rule_id: string; rule_name: string; role_code_a: string; role_code_b: string; severity: string; category?: string; description?: string }[]
  new_conflicts: { rule_id: string; rule_name: string; role_code_a: string; role_code_b: string; severity: string; category?: string; description?: string }[]
  would_violate: boolean
  total_conflicts: number
  new_conflict_count: number
}

export function simulateSoD(fusionUserId: string, proposedRoleCodes: string[], connectionId?: string): Promise<SoDSimulateResponse> {
  return request<SoDSimulateResponse>('/sod/simulate', {
    method: 'POST',
    body: JSON.stringify({
      fusion_user_id: fusionUserId,
      proposed_role_codes: proposedRoleCodes,
      connection_id: connectionId || undefined,
    }),
  })
}

// ── Role Hierarchy (Phase 2 Break 2) ──────────────────────

export interface RoleHierarchyNode {
  role_code: string
  role_name: string
  role_type: string
  depth: number
  children: RoleHierarchyNode[]
}

export function getRoleHierarchy(roleId: string, connectionId: string): Promise<RoleHierarchyNode> {
  return request<RoleHierarchyNode>(`/roles/${roleId}/hierarchy?connection_id=${encodeURIComponent(connectionId)}`)
}

// ── Dormant Role Detection (Phase 2 Break 2) ─────────────

export interface DormantAssignmentResponse {
  id: string
  connection_id: string
  fusion_user_id: string
  role_code: string
  assignment_status: string
  assigned_at?: string
  assigned_by?: string
  is_dormant: boolean
  dormant_since?: string
  expires_at?: string
}

export interface DormantAssignmentListResponse {
  items: DormantAssignmentResponse[]
  total: number
}

export interface DormantBulkRemoveResponse {
  submitted: number
  skipped: number
  errors: { assignment_id: string; reason: string }[]
}

export function listDormantAssignments(opts?: {
  connection_id?: string
  skip?: number
  limit?: number
}): Promise<DormantAssignmentListResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<DormantAssignmentListResponse>(`/role-assignments/dormant${qs ? `?${qs}` : ''}`)
}

export function getDormantCount(connectionId?: string): Promise<{ count: number }> {
  const qs = connectionId ? `?connection_id=${encodeURIComponent(connectionId)}` : ''
  return request<{ count: number }>(`/role-assignments/dormant/count${qs}`)
}

export function bulkRemoveDormant(assignmentIds: string[]): Promise<DormantBulkRemoveResponse> {
  return request<DormantBulkRemoveResponse>('/role-assignments/dormant/bulk-remove', {
    method: 'POST',
    body: JSON.stringify({ assignment_ids: assignmentIds }),
  })
}

// ── Approval Stages ──────────────────────────────────

export interface ApprovalStageResponse {
  id: string
  policy_id: string
  stage_order: number
  stage_name: string
  approver_user_ids: string[]
  approval_mode: string
  auto_approve_after_hours: number | null
  created_at: string
  updated_at: string | null
}

export interface ApprovalStageListResponse {
  items: ApprovalStageResponse[]
  total: number
}

export interface ApprovalStageCreateInput {
  stage_order: number
  stage_name: string
  approver_user_ids: string[]
  approval_mode?: string
  auto_approve_after_hours?: number | null
}

export interface ApprovalStageDecisionResponse {
  id: string
  request_id: string
  stage_id: string | null
  stage_order: number
  stage_name: string
  decision: string
  decided_by: string | null
  decided_at: string
  comment: string | null
  created_at: string
}

export interface ApprovalStageDecisionListResponse {
  items: ApprovalStageDecisionResponse[]
}

export function listApprovalStages(policyId: string): Promise<ApprovalStageListResponse> {
  return request<ApprovalStageListResponse>(`/approval-stages/policy/${policyId}`)
}

export function createApprovalStage(policyId: string, data: ApprovalStageCreateInput): Promise<ApprovalStageResponse> {
  return request<ApprovalStageResponse>(`/approval-stages/policy/${policyId}`, {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function updateApprovalStage(stageId: string, data: Partial<ApprovalStageCreateInput>): Promise<ApprovalStageResponse> {
  return request<ApprovalStageResponse>(`/approval-stages/${stageId}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  })
}

export function deleteApprovalStage(stageId: string): Promise<null> {
  return request<null>(`/approval-stages/${stageId}`, { method: 'DELETE' })
}

export function reorderApprovalStages(policyId: string, stageIds: string[]): Promise<ApprovalStageListResponse> {
  return request<ApprovalStageListResponse>(`/approval-stages/policy/${policyId}/reorder`, {
    method: 'PUT',
    body: JSON.stringify({ stage_ids: stageIds }),
  })
}

export function listStageDecisions(requestId: string): Promise<ApprovalStageDecisionListResponse> {
  return request<ApprovalStageDecisionListResponse>(`/approval-stages/decisions/${requestId}`)
}

// ── Self-Service Access Requests (Phase 3) ──────────

export interface AccessRequestSubmitInput {
  connection_id: string
  fusion_user_id: string
  role_codes: string[]
  justification: string
  expires_at?: string | null
  expiry_action?: string | null
}

export interface AccessRequestResult {
  role_code: string
  status: string
  assignment_id?: string | null
  approval_request_id?: string | null
  sod_conflicts?: unknown[] | null
  message?: string | null
}

export interface AccessRequestSubmitResponse {
  submitted: number
  results: AccessRequestResult[]
}

export interface MyRequestItem {
  id: string
  request_type: string
  status: string
  risk_level: string
  target_summary?: string | null
  justification?: string | null
  current_stage: number
  total_stages: number
  sod_conflicts?: Record<string, unknown> | null
  created_at: string
  updated_at: string
}

export interface MyRequestsResponse {
  items: MyRequestItem[]
  total: number
}

export interface CatalogRoleItem {
  id: string
  role_code: string
  role_name: string
  role_type?: string | null
  module?: string | null
  description?: string | null
  entity_codes: string[]
}

export interface CatalogResponse {
  items: CatalogRoleItem[]
  total: number
}

export function submitAccessRequest(data: AccessRequestSubmitInput): Promise<AccessRequestSubmitResponse> {
  return request<AccessRequestSubmitResponse>('/access-requests', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function listMyRequests(opts?: {
  connection_id?: string
  status?: string
  skip?: number
  limit?: number
}): Promise<MyRequestsResponse> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.status) params.set('status', opts.status)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<MyRequestsResponse>(`/access-requests/my-requests${qs ? `?${qs}` : ''}`)
}

export function browseRoleCatalog(opts?: {
  module?: string
  search?: string
  skip?: number
  limit?: number
}): Promise<CatalogResponse> {
  const params = new URLSearchParams()
  if (opts?.module) params.set('module', opts.module)
  if (opts?.search) params.set('search', opts.search)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request<CatalogResponse>(`/access-requests/catalog${qs ? `?${qs}` : ''}`)
}

export function withdrawAccessRequest(requestId: string): Promise<{ status: string; request_id: string }> {
  return request<{ status: string; request_id: string }>(`/access-requests/${requestId}/withdraw`, { method: 'POST' })
}

// ── Elevated/Firefighter Access (Phase 3) ───────────

export interface ElevatedAccessSession {
  id: string
  connection_id: string
  fusion_user_id: string
  role_codes: string[]
  justification: string
  ticket_reference?: string | null
  duration_hours: number
  status: string
  requested_by: string
  approved_by?: string | null
  approval_request_id?: string | null
  started_at?: string | null
  expires_at?: string | null
  ended_at?: string | null
  ended_reason?: string | null
  created_at: string
  updated_at?: string | null
}

export interface ElevatedAccessRequestInput {
  connection_id: string
  fusion_user_id: string
  role_codes: string[]
  justification: string
  duration_hours: number
  ticket_reference?: string | null
}

export function requestElevatedAccess(data: ElevatedAccessRequestInput): Promise<ElevatedAccessSession> {
  return request<ElevatedAccessSession>('/elevated-access', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function listActiveElevatedSessions(connectionId?: string): Promise<{ items: ElevatedAccessSession[]; total: number }> {
  const qs = connectionId ? `?connection_id=${encodeURIComponent(connectionId)}` : ''
  return request(`/elevated-access/active${qs}`)
}

export function getActiveElevatedCount(connectionId?: string): Promise<{ count: number }> {
  const qs = connectionId ? `?connection_id=${encodeURIComponent(connectionId)}` : ''
  return request(`/elevated-access/active/count${qs}`)
}

export function listElevatedHistory(opts?: {
  connection_id?: string
  fusion_user_id?: string
  skip?: number
  limit?: number
}): Promise<{ items: ElevatedAccessSession[]; total: number }> {
  const params = new URLSearchParams()
  if (opts?.connection_id) params.set('connection_id', opts.connection_id)
  if (opts?.fusion_user_id) params.set('fusion_user_id', opts.fusion_user_id)
  if (opts?.skip) params.set('skip', String(opts.skip))
  if (opts?.limit) params.set('limit', String(opts.limit))
  const qs = params.toString()
  return request(`/elevated-access/history${qs ? `?${qs}` : ''}`)
}

export function activateElevatedSession(sessionId: string): Promise<ElevatedAccessSession> {
  return request<ElevatedAccessSession>(`/elevated-access/${sessionId}/activate`, { method: 'POST' })
}

export function revokeElevatedSession(sessionId: string): Promise<ElevatedAccessSession> {
  return request<ElevatedAccessSession>(`/elevated-access/${sessionId}/revoke`, { method: 'POST' })
}

// ── AI Risk Assessment (v2 Phase 4) ─────────────────

export interface RiskFinding {
  category: string
  severity: string
  description: string
  recommendation: string
}

export interface RiskAssessmentResult {
  user_id: string
  username: string
  risk_score: number
  risk_level: string
  summary: string
  findings: RiskFinding[]
  recommended_actions: string[]
  assessed_at: string
}

export interface RiskStats {
  total_assessed: number
  average_score: number | null
  high_risk_count: number
  critical_count: number
  distribution: {
    low: number
    moderate: number
    elevated: number
    high: number
    critical: number
  }
}

export function assessUserRisk(userId: string): Promise<RiskAssessmentResult> {
  return request<RiskAssessmentResult>('/ai/risk-assessment', {
    method: 'POST',
    body: JSON.stringify({ user_id: userId }),
  })
}

export function batchAssessRisk(connectionId: string): Promise<{ task_id: string; status: string }> {
  return request('/ai/batch-risk-assessment', {
    method: 'POST',
    body: JSON.stringify({ connection_id: connectionId }),
  })
}

export function getRiskStats(connectionId?: string): Promise<RiskStats> {
  const qs = connectionId ? `?connection_id=${connectionId}` : ''
  return request<RiskStats>(`/ai/risk-stats${qs}`)
}

// ── Analytics (v2 Phase 4) ──────────────────────────

export interface ComplianceTrendPoint {
  date: string
  compliance_rate: number
  total_users: number
  compliant: number
  non_compliant: number
}

export interface AssignmentTrendPoint {
  date: string
  assignments: number
}

export interface SoDTrendPoint {
  date: string
  violations: number
}

export interface TopRole {
  role_code: string
  count: number
}

export interface RiskDistribution {
  total: number
  buckets: { range: string; count: number }[]
}

export function getComplianceTrend(days = 30, connectionId?: string): Promise<ComplianceTrendPoint[]> {
  const params = new URLSearchParams({ days: String(days) })
  if (connectionId) params.set('connection_id', connectionId)
  return request(`/analytics/compliance-trend?${params}`)
}

export function getAssignmentTrend(days = 30, connectionId?: string): Promise<AssignmentTrendPoint[]> {
  const params = new URLSearchParams({ days: String(days) })
  if (connectionId) params.set('connection_id', connectionId)
  return request(`/analytics/assignment-trend?${params}`)
}

export function getSoDTrend(days = 30, connectionId?: string): Promise<SoDTrendPoint[]> {
  const params = new URLSearchParams({ days: String(days) })
  if (connectionId) params.set('connection_id', connectionId)
  return request(`/analytics/sod-trend?${params}`)
}

export function getTopRoles(limit = 10, connectionId?: string): Promise<TopRole[]> {
  const params = new URLSearchParams({ limit: String(limit) })
  if (connectionId) params.set('connection_id', connectionId)
  return request(`/analytics/top-roles?${params}`)
}

export function getRiskDistribution(connectionId?: string): Promise<RiskDistribution> {
  const qs = connectionId ? `?connection_id=${connectionId}` : ''
  return request(`/analytics/risk-distribution${qs}`)
}

// ── Webhooks (v2 Phase 4) ───────────────────────────

export interface WebhookConfig {
  id: string
  name: string
  url: string
  event_types: string[]
  headers?: Record<string, string> | null
  is_active: boolean
  last_triggered_at?: string | null
  last_status_code?: number | null
  failure_count: number
  created_at?: string
}

export interface WebhookCreateInput {
  name: string
  url: string
  secret?: string
  event_types: string[]
  headers?: Record<string, string>
  is_active?: boolean
}

export interface WebhookUpdateInput {
  name?: string
  url?: string
  secret?: string
  event_types?: string[]
  headers?: Record<string, string>
  is_active?: boolean
}

export function listWebhooks(): Promise<{ items: WebhookConfig[]; total: number }> {
  return request('/webhooks')
}

export function createWebhook(data: WebhookCreateInput): Promise<WebhookConfig> {
  return request('/webhooks', { method: 'POST', body: JSON.stringify(data) })
}

export function updateWebhook(id: string, data: WebhookUpdateInput): Promise<WebhookConfig> {
  return request(`/webhooks/${id}`, { method: 'PATCH', body: JSON.stringify(data) })
}

export function deleteWebhook(id: string): Promise<{ status: string }> {
  return request(`/webhooks/${id}`, { method: 'DELETE' })
}

export function testWebhook(id: string): Promise<{ success: boolean; status_code?: number; error?: string }> {
  return request(`/webhooks/${id}/test`, { method: 'POST' })
}

export function listWebhookEventTypes(): Promise<{ event_types: string[] }> {
  return request('/webhooks/event-types')
}

// ── ITSM Integrations (v2 Phase 4) ──────────────────

export interface ITSMIntegration {
  id: string
  connection_id: string
  itsm_type: string
  base_url: string
  project_key?: string | null
  create_ticket_on_approval: boolean
  sync_ticket_status: boolean
  is_active: boolean
  created_at?: string
}

export interface ITSMCreateInput {
  connection_id: string
  itsm_type: string
  base_url: string
  api_key?: string
  project_key?: string
  create_ticket_on_approval?: boolean
  sync_ticket_status?: boolean
}

export function listITSMIntegrations(connectionId?: string): Promise<{ items: ITSMIntegration[]; total: number }> {
  const qs = connectionId ? `?connection_id=${connectionId}` : ''
  return request(`/itsm/integrations${qs}`)
}

export function createITSMIntegration(data: ITSMCreateInput): Promise<ITSMIntegration> {
  return request('/itsm/integrations', { method: 'POST', body: JSON.stringify(data) })
}

export function deleteITSMIntegration(id: string): Promise<{ status: string }> {
  return request(`/itsm/integrations/${id}`, { method: 'DELETE' })
}

export function testITSMIntegration(id: string): Promise<{ success: boolean; error?: string }> {
  return request(`/itsm/integrations/${id}/test`, { method: 'POST' })
}

// ── EBS Import (v2 Phase 4) ─────────────────────────

export interface EBSRoleMapping {
  id: string
  ebs_responsibility_name: string
  ebs_responsibility_key?: string | null
  fusion_role_code?: string | null
  mapping_status: string
  confidence?: number | null
  notes?: string | null
  created_at?: string
}

export function listEBSMappings(skip = 0, limit = 100): Promise<{ items: EBSRoleMapping[]; total: number }> {
  return request(`/ebs/mappings?skip=${skip}&limit=${limit}`)
}

export function createEBSMapping(data: { ebs_responsibility_name: string; ebs_responsibility_key?: string; fusion_role_code?: string; mapping_status?: string; notes?: string }): Promise<EBSRoleMapping> {
  return request('/ebs/mappings', { method: 'POST', body: JSON.stringify(data) })
}

export function seedEBSMappings(): Promise<{ created: number; skipped: number }> {
  return request('/ebs/mappings/seed', { method: 'POST' })
}

export function aiSuggestEBSMapping(ebsResponsibilityName: string): Promise<{ suggested_fusion_role_code?: string; confidence?: number; reasoning?: string }> {
  return request(`/ebs/ai-suggest?ebs_responsibility_name=${encodeURIComponent(ebsResponsibilityName)}`, { method: 'POST' })
}
