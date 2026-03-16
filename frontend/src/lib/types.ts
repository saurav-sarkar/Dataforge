// ═══════════════════════════════════════════════════════════
// DataForgeAI — TypeScript types matching backend schemas
// Generated from /api/v1 OpenAPI spec (live_openapi_spec.json)
// ═══════════════════════════════════════════════════════════

// ─── Auth & Users ────────────────────────────────────────

export interface LoginRequest {
  username: string   // minLength: 1
  password: string   // minLength: 1
}

export interface Token {
  access_token: string
  token_type: string   // default: "bearer"
  expires_in: number   // default: 3600
}

export interface LoginResponse {
  user: UserResponse
  token: Token
}

export interface UserResponse {
  id: string           // uuid
  username: string
  email: string
  full_name: string
  department: string | null
  phone: string | null
  location: string | null
  timezone: string
  avatar_url: string | null
  is_active: boolean
  is_superuser: boolean
  preferences: Record<string, unknown> | null
  created_at: string   // datetime
  updated_at: string | null
}

export interface RoleResponse {
  id: string
  role_code: string
  role_name: string
  description: string | null
  permissions: Record<string, string[]>
  can_sign_off: boolean
  sign_off_scopes: string[] | null
  is_active: boolean
  is_system_role: boolean
  created_at: string
  updated_at: string | null
}

export interface UserRoleResponse {
  id: string
  user_id: string
  role_id: string
  project_id: string | null
  wave_id: string | null
  notes: string | null
  is_primary: boolean
  valid_from: string | null
  valid_until: string | null
  assigned_by: string | null
  assigned_at: string
  role?: RoleResponse
}

export interface UserWithRoles extends UserResponse {
  roles: RoleResponse[]
  role_count: number
  active_roles: UserRoleResponse[]
  all_permissions: Record<string, string[]>
  sign_off_scopes: string[]
}

export interface UserCreate {
  username: string
  email: string
  full_name: string
  department?: string | null
  phone?: string | null
  location?: string | null
  timezone?: string
  password: string
  is_active?: boolean
  is_superuser?: boolean
}

export interface UserUpdate {
  full_name?: string | null
  department?: string | null
  phone?: string | null
  location?: string | null
  timezone?: string | null
  avatar_url?: string | null
  is_active?: boolean | null
  preferences?: Record<string, unknown> | null
}

export interface UserPasswordChange {
  current_password: string
  new_password: string   // minLength: 8
}

export interface UserStatistics {
  total_users: number
  active_users: number
  inactive_users: number
  superusers: number
  users_with_roles: number
  recent_logins: number
}

// ─── Paginated Responses ──────────────────────────────────

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

export type UserListResponse = PaginatedResponse<UserResponse>
export type RoleListResponse = PaginatedResponse<RoleResponse>

// ─── Projects & Waves ─────────────────────────────────────

export interface ProjectResponse {
  id: string
  project_name: string
  project_code: string
  description: string | null
  client_name: string | null
  erp_platform: string | null
  status: string
  start_date: string | null
  target_end_date: string | null
  created_by: string | null
  created_at: string
  updated_at: string | null
  // Cancellation fields
  cancelled_at?: string | null
  cancelled_by?: string | null
  cancellation_reason?: string | null
  deletion_decision_id?: string | null
  delete_eligible_at?: string | null
  can_be_deleted?: boolean | null
}

export interface WaveResponse {
  id: string
  project_id: string
  wave_name: string
  wave_number: number
  description: string | null
  status: string
  start_date: string | null
  end_date: string | null
  created_at: string
  updated_at: string | null
}

export type ProjectListResponse = PaginatedResponse<ProjectResponse>
export type WaveListResponse = PaginatedResponse<WaveResponse>

// ─── Files & Datasets ─────────────────────────────────────

export interface FileResponse {
  id: string
  original_filename: string
  stored_filename: string
  file_type: string
  file_size: number
  mime_type: string | null
  row_count: number | null
  column_count: number | null
  status: string
  project_id: string | null
  wave_id: string | null
  dataset_id: string | null
  uploaded_by: string | null
  created_at: string
  updated_at: string | null
}

export interface DatasetResponse {
  id: string
  dataset_name: string
  project_id: string
  wave_id: string | null
  entity_type: string | null
  status: string
  record_count: number
  column_count: number
  created_at: string
  updated_at: string | null
}

// ─── Governance ───────────────────────────────────────────

export interface IssueResponse {
  id: string
  project_id: string
  wave_id: string | null
  dataset_id: string | null
  title: string
  description: string
  issue_type: string
  severity: string
  status: string
  assigned_to: string | null
  assigned_to_user_id: string | null
  resolution: string | null
  created_by: string | null
  created_at: string
  updated_at: string | null
}

export interface DecisionResponse {
  id: string
  project_id: string
  wave_id: string | null
  dataset_id: string | null
  issue_id: string | null
  title: string
  description: string
  decision_type: string
  impact: string
  rationale: string | null
  status: string
  decided_by: string | null
  decided_at: string | null
  created_by: string | null
  created_at: string
  updated_at: string | null
}

// ─── Notifications ────────────────────────────────────────

export interface Notification {
  id: string
  notification_type: string
  event_type: string
  title: string | null
  subject: string | null
  message: string
  priority: 'low' | 'normal' | 'high' | 'urgent'
  icon: string
  action_url: string | null
  is_read: boolean
  read_at: string | null
  project_id: string | null
  decision_id: string | null
  created_at: string
  created_by: string
}

export interface NotificationListResponse {
  items: Notification[]
  total: number
  unread_count: number
  skip: number
  limit: number
}

export interface UnreadCountResponse {
  count: number
}

export interface MarkReadResponse {
  success: boolean
  marked_count: number
}

// ─── Project Cancellation ─────────────────────────────────

export interface ProjectCancelRequest {
  reason: string
  cancelled_by: string
}

export interface ProjectCancelResponse {
  project_id: string
  project_name: string
  project_code: string
  status: string
  cancelled_at: string
  cancelled_by: string
  cancellation_reason: string
  decision_id: string
  delete_eligible_at: string
  notification_sent: boolean
}

export interface ProjectDeleteCheckResponse {
  project_id: string
  can_delete: boolean
  cancelled_at: string | null
  delete_eligible_at: string | null
  time_remaining_seconds: number | null
  decision_status: string | null
  decision_id: string | null
  reasons: string[]
}

// ─── Mappings ─────────────────────────────────────────────

export interface FieldMappingResponse {
  id: string
  mapping_id: string
  source_column: string
  target_column: string
  mapping_type: string
  confidence_score: number | null
  transformation_rule: string | null
  is_approved: boolean
  status: string
  created_at: string
}

// ─── Oracle Fusion ────────────────────────────────────────

export interface OracleAPIConfigResponse {
  id: string
  config_name: string
  oracle_cloud_version: string
  rest_api_version: string
  instance_url: string
  environment: string
  pod_name: string | null
  auth_type: string
  entity_type: string
  is_active: boolean
  last_connected_at: string | null
  created_at: string
  updated_at: string | null
}

// ─── Rules ────────────────────────────────────────────────

export interface RuleEngineResponse {
  id: string
  rule_code: string
  rule_name: string
  description: string | null
  rule_type: string
  category_id: string | null
  scope: string | null
  is_active: boolean
  execution_order: number | null
  created_at: string
  updated_at: string | null
}

// ─── Reports ──────────────────────────────────────────────

export interface ReportResponse {
  id: string
  report_name: string
  report_type: string
  project_id: string
  wave_id: string | null
  status: string
  generated_at: string | null
  file_url: string | null
  created_at: string
}

// ─── Role CRUD ────────────────────────────────────────────

export interface RoleCreate {
  role_code: string
  role_name: string
  description?: string | null
  permissions?: Record<string, string[]>
  can_sign_off?: boolean
  sign_off_scopes?: string[] | null
  raci_responsibilities?: Record<string, string[]> | null
  parent_role_id?: string | null
  is_active?: boolean
  is_system_role?: boolean
}

export interface RoleUpdate {
  role_name?: string | null
  description?: string | null
  permissions?: Record<string, string[]> | null
  can_sign_off?: boolean | null
  sign_off_scopes?: string[] | null
  raci_responsibilities?: Record<string, string[]> | null
  is_active?: boolean | null
}

// ─── Role Assignments ─────────────────────────────────────

export interface RoleAssignmentCreate {
  user_id: string
  role_id: string
  project_id?: string | null
  wave_id?: string | null
  notes?: string | null
  is_primary?: boolean
}

export interface BulkRoleAssign {
  role_id: string
  user_ids: string[]
}

export interface BulkRoleRevoke {
  role_id: string
  user_ids: string[]
}

export interface RoleAssignmentResponse {
  id: string
  user_id: string
  role_id: string
  project_id: string | null
  wave_id: string | null
  notes: string | null
  is_primary: boolean
  valid_from: string | null
  valid_until: string | null
  assigned_by: string | null
  assigned_at: string
  user?: UserResponse
  role?: RoleResponse
}

export type RoleAssignmentListResponse = PaginatedResponse<RoleAssignmentResponse>

// ─── RACI & Activities ────────────────────────────────────

export interface RACIActivity {
  activity_id: string
  activity_name: string
  raci_type: string
}

export interface RoleActivities {
  role_id: string
  role_name: string
  activities: {
    responsible: RACIActivity[]
    accountable: RACIActivity[]
    consulted: RACIActivity[]
    informed: RACIActivity[]
    signoff: RACIActivity[]
  }
}

// ─── Role & Sign-off Statistics ───────────────────────────

export interface RoleStatistics {
  total_roles: number
  active_roles: number
  system_roles: number
  roles_with_sign_off: number
  most_assigned_roles: { role_name: string; user_count: number }[]
}

export type SignOffScope =
  | 'project_governance' | 'dcv_cycles' | 'domain'
  | 'technical' | 'environment' | 'test_readiness'
  | 'volume_acceptance' | 'cutover' | 'financial' | 'hypercare_exit'

// ─── Auth Config (SSO) ───────────────────────────────────

export interface AuthConfig {
  auth0_enabled: boolean
  auth0_domain: string
  auth0_client_id: string
  auth0_audience: string
  local_login_enabled: boolean
}

// ─── Session Timeout Config ──────────────────────────────

export interface SessionConfig {
  token_ttl_minutes: number
  idle_timeout_minutes: number
  warning_buffer_minutes: number
}

// ─── API Error ────────────────────────────────────────────

export interface APIError {
  detail: string | { msg: string; type: string }[]
}

// ─── Global Search ───────────────────────────────────────

export interface SearchResultItem {
  id: string
  category: string   // page | action | project | wave | file | user | role | rule | issue | decision | oracle_config
  title: string
  subtitle?: string | null
  icon?: string | null
  page?: string | null
  meta?: Record<string, unknown> | null
}

export interface GlobalSearchResponse {
  query: string
  total: number
  results: SearchResultItem[]
}

// ─── System Settings ─────────────────────────────────────

export interface SystemSettingItem {
  id: string
  category: string
  setting_key: string
  setting_value: string | null
  value_type: string
  display_name: string | null
  description: string | null
  is_secret: boolean
  is_readonly: boolean
  select_options: string | null
  display_order: number
  updated_at: string | null
  updated_by: string | null
}

export interface CategorySettingsResponse {
  category: string
  display_name: string
  icon: string
  description: string
  settings: SystemSettingItem[]
}

export interface SettingsCategorySummary {
  category: string
  display_name: string
  icon: string
  setting_count: number
}

// ─── Re-exports from files-types.ts ──────────────────────
export type {
  FileDetail,
  FileListItem,
  FileUploadRequest,
  FileUploadResponse,
  FileSearchRequest,
  FileSearchResponse,
  FileStatistics,
  FileContentResponse,
  ProcessingStatus,
} from './files-types'
