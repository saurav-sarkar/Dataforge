// ============================================================================
// DataForge AI — Teams Integration TypeScript Types
// Matches backend Pydantic schemas in schemas/teams_schemas.py,
// schemas/mention_schemas.py, schemas/shoutout_schemas.py
// ============================================================================

// ─── Teams Config ────────────────────────────────────────────────────────────

export interface TeamsConfigCreate {
  tenant_id: string;
  client_id: string;
  client_secret: string;
  bot_id?: string | null;
  bot_secret?: string | null;
  sync_scope?: 'all' | 'security_groups' | 'attribute_filter';
  sync_filter?: string | null;
  auto_provision?: boolean;
  deactivation_policy?: 'auto_deactivate' | 'flag_for_review';
  default_role_code?: string;
  mention_handle_strategy?: 'upn_prefix' | 'display_name' | 'custom_field';
  sync_schedule?: string;
}

export interface TeamsConfigResponse {
  id: string;
  tenant_id: string;
  client_id: string;
  bot_id: string | null;
  sync_scope: string;
  sync_filter: string | null;
  auto_provision: boolean;
  deactivation_policy: string;
  default_role_code: string;
  mention_handle_strategy: string;
  sync_schedule: string;
  is_active: boolean;
  is_configured: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export interface TeamsConfigTestResponse {
  success: boolean;
  message: string;
  tenant_name: string | null;
  user_count: number | null;
}

// ─── Sync Status ─────────────────────────────────────────────────────────────

export interface TeamsSyncStatusResponse {
  last_full_sync_at: string | null;
  last_delta_sync_at: string | null;
  last_sync_status: string | null;
  last_sync_error: string | null;
  last_sync_user_count: number | null;
  sync_enabled: boolean;
}

export interface TeamsSyncTriggerResponse {
  status: string;
  task_id: string;
  message: string;
}

// ─── Role Mappings ───────────────────────────────────────────────────────────

export interface TeamsRoleMappingCreate {
  entra_group_id: string;
  entra_group_name: string;
  dataforge_role_id: string;
  project_scope?: string | null;
  wave_scope?: string | null;
  priority?: number;
  auto_revoke?: boolean;
}

export interface TeamsRoleMappingUpdate {
  entra_group_name?: string;
  dataforge_role_id?: string;
  project_scope?: string | null;
  wave_scope?: string | null;
  priority?: number;
  is_active?: boolean;
  auto_revoke?: boolean;
}

export interface TeamsRoleMappingResponse {
  id: string;
  entra_group_id: string;
  entra_group_name: string;
  dataforge_role_id: string;
  project_scope: string | null;
  wave_scope: string | null;
  priority: number;
  is_active: boolean;
  auto_revoke: boolean;
  created_at: string;
  updated_at: string;
}

export interface TeamsRoleMappingListResponse {
  items: TeamsRoleMappingResponse[];
  total: number;
}

// ─── Channel Mappings ────────────────────────────────────────────────────────

export interface TeamsChannelMappingCreate {
  project_id: string;
  channel_type?: 'project' | 'alert';
  teams_team_id: string;
  teams_channel_id: string;
  teams_channel_name?: string | null;
}

export interface TeamsChannelMappingResponse {
  id: string;
  project_id: string;
  channel_type: string;
  teams_team_id: string;
  teams_channel_id: string;
  teams_channel_name: string | null;
  is_active: boolean;
  created_at: string;
}
