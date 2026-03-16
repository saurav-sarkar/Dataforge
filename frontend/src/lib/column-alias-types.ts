/**
 * TypeScript types for Column Alias Groups (thesaurus).
 */

export interface ColumnAliasEntry {
  id: string;
  group_id: string;
  col_name: string;
  created_at: string;
  updated_at: string;
}

export interface ColumnAliasGroup {
  id: string;
  group_name: string;
  description: string | null;
  entries: ColumnAliasEntry[];
  created_at: string;
  updated_at: string;
}

export interface ColumnAliasGroupCreate {
  group_name: string;
  description?: string;
  entries?: string[];
}

export interface ColumnAliasGroupUpdate {
  group_name?: string;
  description?: string;
}

export interface AutoMapRequest {
  file_id: string;
  entity_label?: string;
}

export interface AutoMapCreatedGroup {
  group_name: string;
  col_name: string;
}

export interface AutoMapResponse {
  created_count: number;
  skipped_count: number;
  created_groups: AutoMapCreatedGroup[];
  skipped_columns: string[];
}
