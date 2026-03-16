/**
 * DFSecure — TypeScript Types
 */

export type DFSecureTab =
  | 'dashboard'
  | 'users'
  | 'role-matrix'
  | 'assignments'
  | 'data-access'
  | 'scans'
  | 'ess-jobs'
  | 'approvals'
  | 'audit-trail'
  | 'request-access'
  | 'settings'

export interface DFSecureConnection {
  id: string
  name: string
  dfminer_connection_id?: string
  pod_url?: string
  environment?: string
  username?: string
  auth_type: string
  project_id?: string
  is_active: boolean
  last_tested_at?: string
  last_test_status?: string
  created_at: string
  updated_at: string
}

export interface FusionUser {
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

export interface RoleCatalog {
  id: string
  role_code: string
  role_name: string
  role_type?: string
  module?: string
  description?: string
  is_seeded: boolean
  requires_data_access: boolean
  created_at: string
}

export interface EntityRoleRequirement {
  id: string
  entity_code: string
  entity_name: string
  module: string
  operation_type: string
  operation_name: string
  fbdi_template?: string
  rest_endpoint?: string
  role_code: string
  role_requirement: string
  data_access_needed: string
  is_active: boolean
}

export interface ApprovalRequest {
  id: string
  connection_id: string
  request_type: string
  risk_level: string
  status: string
  requester_id: string
  target_summary?: string
  justification?: string
  approved_by?: string
  rejected_by?: string
  rejection_reason?: string
  created_at: string
}
