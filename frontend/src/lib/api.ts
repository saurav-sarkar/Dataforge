// ═══════════════════════════════════════════════════════════
// DataForgeAI — HTTP API Client
// Base URL resolved from: window.__DATAFORGE_API_URL__ or env
// ═══════════════════════════════════════════════════════════

import type {
  LoginRequest, LoginResponse, UserWithRoles, UserResponse, UserCreate,
  UserUpdate, UserPasswordChange, UserStatistics, UserListResponse,
  RoleListResponse, RoleResponse, RoleCreate, RoleUpdate, RoleStatistics,
  RoleAssignmentCreate, RoleAssignmentResponse, RoleAssignmentListResponse,
  BulkRoleAssign, BulkRoleRevoke, RoleActivities,
  ProjectListResponse, ProjectResponse,
  WaveListResponse, WaveResponse, FileResponse, PaginatedResponse, IssueResponse,
  DecisionResponse, OracleAPIConfigResponse, DatasetResponse,
  NotificationListResponse, UnreadCountResponse, MarkReadResponse,
  ProjectCancelResponse, ProjectDeleteCheckResponse,
  AuthConfig, SessionConfig,
} from './types'

// ─── Configuration ────────────────────────────────────────

function getBaseUrl(): string {
  // 1. Runtime injection (via docker nginx sub_filter or index.html script tag)
  if (typeof window !== 'undefined' && (window as any).__DATAFORGE_API_URL__) {
    return (window as any).__DATAFORGE_API_URL__
  }
  // 2. Vite env var (build-time)
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL
  }
  // 3. Same-origin default (works behind nginx reverse proxy)
  return ''
}

const API_PREFIX = '/api/v1'

// ─── Token Storage ────────────────────────────────────────

const TOKEN_KEY = 'df_access_token'
const REFRESH_KEY = 'df_refresh_token'
const USER_KEY = 'df_user'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearAuth(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_KEY)
  localStorage.removeItem(USER_KEY)
}

export function getStoredUser(): UserResponse | null {
  const raw = localStorage.getItem(USER_KEY)
  if (!raw) return null
  try { return JSON.parse(raw) } catch { return null }
}

export function setStoredUser(user: UserResponse): void {
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

// ─── Core Fetch Wrapper ───────────────────────────────────

type FetchOptions = {
  method?: string
  body?: unknown
  params?: Record<string, string | number | boolean | undefined>
  headers?: Record<string, string>
  noAuth?: boolean
}

export async function apiFetch<T>(path: string, opts: FetchOptions = {}): Promise<T> {
  const { method = 'GET', body, params, headers = {}, noAuth = false } = opts
  const base = getBaseUrl()
  
  // Build URL with query params
  const url = new URL(`${base}${API_PREFIX}${path}`, window.location.origin)
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null) url.searchParams.set(k, String(v))
    })
  }

  // Build headers
  const finalHeaders: Record<string, string> = {
    'Content-Type': 'application/json',
    ...headers,
  }
  
  if (!noAuth) {
    const token = getStoredToken()
    if (token) {
      finalHeaders['Authorization'] = `Bearer ${token}`
    }
  }

  const response = await fetch(url.toString(), {
    method,
    headers: finalHeaders,
    body: body ? JSON.stringify(body) : undefined,
  })

  // Handle 401 — token expired
  if (response.status === 401) {
    clearAuth()
    window.dispatchEvent(new CustomEvent('df:auth:expired'))
    throw new ApiError('Session expired. Please log in again.', 401)
  }

  // Handle errors
  if (!response.ok) {
    let detail = `Request failed: ${response.status}`
    try {
      const err = await response.json()
      if (typeof err.detail === 'string') detail = err.detail
      else if (Array.isArray(err.detail)) detail = err.detail.map((d: any) => d.msg).join('; ')
    } catch {}
    throw new ApiError(detail, response.status)
  }

  // 204 No Content
  if (response.status === 204) return {} as T

  return response.json()
}

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// ═══════════════════════════════════════════════════════════
// API Methods — organized by domain
// ═══════════════════════════════════════════════════════════

// ─── Auth ─────────────────────────────────────────────────

export const authApi = {
  login(data: LoginRequest): Promise<LoginResponse> {
    return apiFetch('/users/login', { method: 'POST', body: data, noAuth: true })
  },

  logout(): Promise<void> {
    return apiFetch('/users/logout', { method: 'POST' })
  },

  me(): Promise<UserWithRoles> {
    return apiFetch('/users/me')
  },

  ssoCallback(auth0Token: string): Promise<LoginResponse> {
    return apiFetch('/users/sso/callback', {
      method: 'POST',
      body: { auth0_token: auth0Token },
      noAuth: true,
    })
  },

  authConfig(): Promise<AuthConfig> {
    return apiFetch('/auth/config', { noAuth: true })
  },

  refresh(): Promise<{ access_token: string; token_type: string; expires_in: number }> {
    return apiFetch('/users/refresh', { method: 'POST' })
  },

  sessionConfig(): Promise<SessionConfig> {
    return apiFetch('/auth/session-config', { noAuth: true })
  },
}

// ─── Users ────────────────────────────────────────────────

export const usersApi = {
  list(params?: { page?: number; page_size?: number; search?: string }): Promise<UserListResponse> {
    return apiFetch('/users', { params: params as any })
  },

  get(userId: string): Promise<UserWithRoles> {
    return apiFetch(`/users/${userId}`)
  },

  create(data: UserCreate): Promise<UserResponse> {
    return apiFetch('/users', { method: 'POST', body: data })
  },

  update(userId: string, data: UserUpdate): Promise<UserResponse> {
    return apiFetch(`/users/${userId}`, { method: 'PUT', body: data })
  },

  changePassword(userId: string, data: UserPasswordChange): Promise<void> {
    return apiFetch(`/users/${userId}/change-password`, { method: 'POST', body: data })
  },

  activate(userId: string): Promise<void> {
    return apiFetch(`/users/${userId}/activate`, { method: 'POST' })
  },

  deactivate(userId: string): Promise<void> {
    return apiFetch(`/users/${userId}/deactivate`, { method: 'POST' })
  },

  delete(userId: string): Promise<void> {
    return apiFetch(`/users/${userId}`, { method: 'DELETE' })
  },

  profile(userId: string): Promise<UserWithRoles> {
    return apiFetch(`/users/${userId}/profile`)
  },

  statistics(): Promise<UserStatistics> {
    return apiFetch('/users/statistics/overview')
  },
}

// ─── Roles ────────────────────────────────────────────────

export const rolesApi = {
  list(params?: { page?: number; page_size?: number; is_active?: boolean }): Promise<RoleListResponse> {
    return apiFetch('/roles', { params: params as any })
  },

  get(roleId: string): Promise<RoleResponse> {
    return apiFetch(`/roles/${roleId}`)
  },

  getByCode(roleCode: string): Promise<RoleResponse> {
    return apiFetch(`/roles/code/${roleCode}`)
  },

  create(data: RoleCreate): Promise<RoleResponse> {
    return apiFetch('/roles', { method: 'POST', body: data })
  },

  update(roleId: string, data: RoleUpdate): Promise<RoleResponse> {
    return apiFetch(`/roles/${roleId}`, { method: 'PUT', body: data })
  },

  delete(roleId: string): Promise<void> {
    return apiFetch(`/roles/${roleId}`, { method: 'DELETE' })
  },

  statistics(): Promise<RoleStatistics> {
    return apiFetch('/roles/statistics/overview')
  },

  // ─── Assignments ────────────────────────────────────
  listAssignments(params?: { user_id?: string; role_id?: string; page?: number; page_size?: number }): Promise<RoleAssignmentListResponse> {
    return apiFetch('/roles/assignments', { params: params as any })
  },

  getAssignment(assignmentId: string): Promise<RoleAssignmentResponse> {
    return apiFetch(`/roles/assignments/${assignmentId}`)
  },

  assignRole(data: RoleAssignmentCreate): Promise<RoleAssignmentResponse> {
    return apiFetch('/roles/assignments', { method: 'POST', body: data })
  },

  revokeAssignment(assignmentId: string): Promise<void> {
    return apiFetch(`/roles/assignments/${assignmentId}`, { method: 'DELETE' })
  },

  bulkAssign(data: BulkRoleAssign): Promise<{ assigned: number }> {
    return apiFetch('/roles/assignments/bulk/assign', { method: 'POST', body: data })
  },

  bulkRevoke(data: BulkRoleRevoke): Promise<{ revoked: number }> {
    return apiFetch('/roles/assignments/bulk/revoke', { method: 'POST', body: data })
  },

  // ─── RACI & Sign-off ───────────────────────────────
  getActivities(roleId: string): Promise<RoleActivities> {
    return apiFetch(`/roles/${roleId}/activities`)
  },

  getRACIForActivity(activityId: string): Promise<any> {
    return apiFetch(`/roles/raci/activity/${activityId}`)
  },

  getSignOffAuthority(scope: string): Promise<RoleResponse[]> {
    return apiFetch(`/roles/sign-off-authority/${scope}`)
  },
}

// ─── Projects ─────────────────────────────────────────────

export const projectsApi = {
  list(params?: { page?: number; page_size?: number; status?: string }): Promise<ProjectListResponse> {
    return apiFetch('/projects', { params: params as any })
  },

  get(projectId: string): Promise<ProjectResponse> {
    return apiFetch(`/projects/${projectId}`)
  },

  create(data: Partial<ProjectResponse>): Promise<ProjectResponse> {
    return apiFetch('/projects', { method: 'POST', body: data })
  },

  update(projectId: string, data: Partial<ProjectResponse>): Promise<ProjectResponse> {
    return apiFetch(`/projects/${projectId}`, { method: 'PUT', body: data })
  },
}

// ─── Waves ────────────────────────────────────────────────

export const wavesApi = {
  list(params?: { project_id?: string; page?: number; page_size?: number }): Promise<WaveListResponse> {
    return apiFetch('/waves', { params: params as any })
  },

  get(waveId: string): Promise<WaveResponse> {
    return apiFetch(`/waves/${waveId}`)
  },
}

// ─── Files ────────────────────────────────────────────────

export const filesApi = {
  list(params?: { project_id?: string; wave_id?: string; page?: number }): Promise<PaginatedResponse<FileResponse>> {
    return apiFetch('/files', { params: params as any })
  },

  get(fileId: string): Promise<FileResponse> {
    return apiFetch(`/files/${fileId}`)
  },

  getContent(fileId: string, params?: { version?: string; offset?: number; limit?: number }): Promise<any> {
    return apiFetch(`/files/${fileId}/content`, { params: params as any })
  },

  async upload(file: File, projectId: string, waveId?: string): Promise<FileResponse> {
    const base = getBaseUrl()
    const url = new URL(`${base}${API_PREFIX}/files/upload`, window.location.origin)
    
    const formData = new FormData()
    formData.append('file', file)
    formData.append('project_id', projectId)
    if (waveId) formData.append('wave_id', waveId)

    const token = getStoredToken()
    const response = await fetch(url.toString(), {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    })

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Upload failed' }))
      throw new ApiError(typeof err.detail === 'string' ? err.detail : 'Upload failed', response.status)
    }

    return response.json()
  },
}

// ─── Datasets ─────────────────────────────────────────────

export const datasetsApi = {
  list(params?: { project_id?: string; wave_id?: string; page?: number }): Promise<PaginatedResponse<DatasetResponse>> {
    return apiFetch('/datasets', { params: params as any })
  },

  get(datasetId: string): Promise<DatasetResponse> {
    return apiFetch(`/datasets/${datasetId}`)
  },
}

// ─── Governance ───────────────────────────────────────────

export const governanceApi = {
  listIssues(params?: { project_id?: string; status?: string; severity?: string; page?: number }): Promise<PaginatedResponse<IssueResponse>> {
    return apiFetch('/issues', { params: params as any })
  },

  getIssue(issueId: string): Promise<IssueResponse> {
    return apiFetch(`/issues/${issueId}`)
  },

  createIssue(data: Partial<IssueResponse>): Promise<IssueResponse> {
    return apiFetch('/issues', { method: 'POST', body: data })
  },

  listDecisions(params?: { project_id?: string; status?: string; page?: number }): Promise<PaginatedResponse<DecisionResponse>> {
    return apiFetch('/decisions', { params: params as any })
  },

  getDecision(decisionId: string): Promise<DecisionResponse> {
    return apiFetch(`/decisions/${decisionId}`)
  },

  deleteDecision(decisionId: string): Promise<void> {
    return apiFetch(`/decisions/decisions/${decisionId}`, { method: 'DELETE' })
  },
}

// ─── Notifications ────────────────────────────────────────

export const notificationApi = {
  list(username: string, params?: {
    is_read?: boolean
    priority?: string
    event_type?: string
    project_id?: string
    skip?: number
    limit?: number
  }): Promise<NotificationListResponse> {
    const searchParams: Record<string, string | number | boolean | undefined> = { username }
    if (params?.is_read !== undefined) searchParams.is_read = params.is_read
    if (params?.priority) searchParams.priority = params.priority
    if (params?.event_type) searchParams.event_type = params.event_type
    if (params?.project_id) searchParams.project_id = params.project_id
    if (params?.skip) searchParams.skip = params.skip
    if (params?.limit) searchParams.limit = params.limit
    return apiFetch('/notifications', { params: searchParams })
  },

  unreadCount(username: string): Promise<UnreadCountResponse> {
    return apiFetch('/notifications/unread-count', { params: { username } })
  },

  markRead(notificationId: string, username: string): Promise<MarkReadResponse> {
    return apiFetch(`/notifications/${notificationId}/read`, {
      method: 'PUT',
      body: { username },
    })
  },

  markAllRead(username: string): Promise<MarkReadResponse> {
    return apiFetch('/notifications/read-all', {
      method: 'PUT',
      body: { username },
    })
  },

  delete(notificationId: string, username: string): Promise<void> {
    return apiFetch(`/notifications/${notificationId}`, {
      method: 'DELETE',
      params: { username },
    })
  },
}

// ─── Project Cancellation ─────────────────────────────────

export const projectCancelApi = {
  cancel(projectId: string, data: { reason: string; cancelled_by: string }): Promise<ProjectCancelResponse> {
    return apiFetch(`/projects/${projectId}/cancel`, { method: 'POST', body: data })
  },

  checkDeleteEligibility(projectId: string): Promise<ProjectDeleteCheckResponse> {
    return apiFetch(`/projects/${projectId}/delete-check`)
  },
}

// ─── Oracle Fusion ────────────────────────────────────────

export const oracleApi = {
  listConfigs(): Promise<PaginatedResponse<OracleAPIConfigResponse>> {
    return apiFetch('/oracle-configs')
  },

  testConnection(configId: string): Promise<{ success: boolean; message: string }> {
    return apiFetch(`/oracle-configs/${configId}/test-connection`, { method: 'POST' })
  },

  authenticate(configId: string, forceRefresh = false): Promise<{ access_token: string; expires_in: number }> {
    return apiFetch(`/oracle-configs/${configId}/authenticate`, { method: 'POST', body: { force_refresh: forceRefresh } })
  },
}

// ─── Rules ────────────────────────────────────────────────

export const rulesApi = {
  list(params?: { category_id?: string; is_active?: boolean; page?: number }): Promise<PaginatedResponse<any>> {
    return apiFetch('/rules', { params: params as any })
  },

  execute(data: { rule_id: string; dataset_id: string }): Promise<any> {
    return apiFetch('/rule-executions', { method: 'POST', body: data })
  },
}

// ─── Reports ──────────────────────────────────────────────

export const reportsApi = {
  list(params?: { project_id?: string; page?: number }): Promise<PaginatedResponse<any>> {
    return apiFetch('/reports', { params: params as any })
  },

  generate(data: { report_type: string; project_id: string; wave_id?: string }): Promise<any> {
    return apiFetch('/reports/generate', { method: 'POST', body: data })
  },
}

// ─── Analytics ────────────────────────────────────────────

export const analyticsApi = {
  dashboard(projectId?: string): Promise<any> {
    return apiFetch('/analytics/dashboard', { params: projectId ? { project_id: projectId } : undefined })
  },

  dataQuality(datasetId: string): Promise<any> {
    return apiFetch(`/analytics/data-quality/${datasetId}`)
  },
}

// ─── Health ───────────────────────────────────────────────

export const healthApi = {
  check(): Promise<{ status: string }> {
    const base = getBaseUrl()
    return fetch(`${base}/health`).then(r => r.json())
  },
}

// ─── Global Search ───────────────────────────────────────

export const searchApi = {
  global(q: string, limit = 20): Promise<import('./types').GlobalSearchResponse> {
    return apiFetch('/search/global', { params: { q, limit } })
  },
}

// ═══════════════════════════════════════════════════════════
// Axios-compatible adapter
// Used by: entity-types-api.ts, wave-scope-api.ts
// Wraps apiFetch() so these files can use api.get<T>() pattern
// while reusing all auth, token, and error handling above.
// ═══════════════════════════════════════════════════════════

interface AxiosLikeResponse<T> {
  data: T
}

interface AxiosLikeRequestConfig {
  params?: Record<string, string | number | boolean | undefined>
}

export const api = {
  async get<T>(url: string, config?: AxiosLikeRequestConfig): Promise<AxiosLikeResponse<T>> {
    const path = url.startsWith(API_PREFIX) ? url.slice(API_PREFIX.length) : url
    const data = await apiFetch<T>(path, { params: config?.params as any })
    return { data }
  },

  async post<T>(url: string, body?: unknown): Promise<AxiosLikeResponse<T>> {
    const path = url.startsWith(API_PREFIX) ? url.slice(API_PREFIX.length) : url
    const data = await apiFetch<T>(path, { method: 'POST', body })
    return { data }
  },

  async put<T>(url: string, body?: unknown): Promise<AxiosLikeResponse<T>> {
    const path = url.startsWith(API_PREFIX) ? url.slice(API_PREFIX.length) : url
    const data = await apiFetch<T>(path, { method: 'PUT', body })
    return { data }
  },

  async delete<T = void>(url: string): Promise<AxiosLikeResponse<T>> {
    const path = url.startsWith(API_PREFIX) ? url.slice(API_PREFIX.length) : url
    const data = await apiFetch<T>(path, { method: 'DELETE' })
    return { data }
  },
}
