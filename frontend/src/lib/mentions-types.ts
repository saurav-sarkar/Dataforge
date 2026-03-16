// ============================================================================
// DataForge AI — Mentions TypeScript Types
// Matches backend schemas/mention_schemas.py
// ============================================================================

// ─── Autocomplete ────────────────────────────────────────────────────────────

export interface MentionAutocompleteResult {
  user_id: string;
  username: string;
  full_name: string;
  mention_handle: string | null;
  avatar_url: string | null;
  department: string | null;
  ms_presence_status: string | null;
  is_project_member: boolean;
}

export interface MentionAutocompleteResponse {
  items: MentionAutocompleteResult[];
  total: number;
}

// ─── Parse ───────────────────────────────────────────────────────────────────

export interface MentionParseRequest {
  text: string;
  source_module: string;
  source_entity_type: string;
  source_entity_id?: string | null;
  source_field?: string | null;
  project_id?: string | null;
}

export interface MentionParsedToken {
  raw_token: string;
  user_id: string | null;
  username: string | null;
  full_name: string | null;
  resolved: boolean;
  is_group: boolean;
  expanded_user_ids?: string[] | null;
}

export interface MentionParseResponse {
  tokens: MentionParsedToken[];
  resolved_count: number;
  unresolved_count: number;
}

// ─── Mention Records ─────────────────────────────────────────────────────────

export interface MentionResponse {
  id: string;
  mentioner_id: string;
  mentioner_username: string | null;
  mentioner_full_name: string | null;
  mentioner_avatar_url: string | null;
  mentioned_user_id: string;
  source_module: string;
  source_entity_type: string;
  source_entity_id: string | null;
  source_field: string | null;
  text_excerpt: string | null;
  deep_link_url: string | null;
  is_read: boolean;
  read_at: string | null;
  created_at: string;
}

export interface MentionListResponse {
  items: MentionResponse[];
  total: number;
  skip: number;
  limit: number;
}

// ─── Read Tracking ───────────────────────────────────────────────────────────

export interface MentionMarkAllReadResponse {
  updated_count: number;
}

export interface MentionUnreadCountResponse {
  unread_count: number;
}

// ─── Stats ───────────────────────────────────────────────────────────────────

export interface MentionStatsResponse {
  total_received: number;
  total_sent: number;
  unread_count: number;
  top_mentioners: Array<{ user_id: string; username: string; count: number }>;
}
