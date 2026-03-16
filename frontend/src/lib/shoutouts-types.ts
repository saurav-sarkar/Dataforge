// ============================================================================
// DataForge AI — Shoutouts TypeScript Types
// Matches backend schemas/shoutout_schemas.py
// ============================================================================

// ─── Create ──────────────────────────────────────────────────────────────────

export interface ShoutoutCreate {
  recipient_id: string;
  message: string;
  category?: 'teamwork' | 'innovation' | 'quality' | 'delivery' | 'mentorship';
  project_id?: string | null;
  wave_id?: string | null;
  visibility?: 'public' | 'private' | 'team';
}

// ─── Responses ───────────────────────────────────────────────────────────────

export interface ShoutoutResponse {
  id: string;
  sender_id: string;
  sender_username: string | null;
  sender_full_name: string | null;
  sender_avatar_url: string | null;
  recipient_id: string;
  recipient_username: string | null;
  recipient_full_name: string | null;
  recipient_avatar_url: string | null;
  message: string;
  message_mentions: Record<string, unknown> | null;
  category: string;
  project_id: string | null;
  wave_id: string | null;
  visibility: string;
  source: string;
  reaction_count: number;
  is_pinned: boolean;
  created_at: string;
  user_has_reacted: boolean;
}

export interface ShoutoutListResponse {
  items: ShoutoutResponse[];
  total: number;
  skip: number;
  limit: number;
}

// ─── Reactions ───────────────────────────────────────────────────────────────

export interface ShoutoutReactionCreate {
  reaction_type?: string;
}

export interface ShoutoutReactionResponse {
  action: 'added' | 'removed';
  reaction_count: number;
}

// ─── Leaderboard ─────────────────────────────────────────────────────────────

export interface ShoutoutLeaderboardEntry {
  user_id: string;
  username: string;
  full_name: string;
  avatar_url: string | null;
  shoutout_count: number;
  reaction_count: number;
}

export interface ShoutoutLeaderboardResponse {
  period: string;
  entries: ShoutoutLeaderboardEntry[];
}

// ─── List Params ─────────────────────────────────────────────────────────────

export interface ShoutoutListParams {
  project_id?: string;
  sender_id?: string;
  recipient_id?: string;
  category?: string;
  visibility?: string;
  skip?: number;
  limit?: number;
}
