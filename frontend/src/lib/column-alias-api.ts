/**
 * API client for Column Alias Groups.
 * Uses the shared `api` Axios-like instance.
 */
import { api } from './api';
import type {
  ColumnAliasGroup,
  ColumnAliasGroupCreate,
  ColumnAliasGroupUpdate,
  ColumnAliasEntry,
  AutoMapRequest,
  AutoMapResponse,
} from './column-alias-types';

const BASE = '/api/v1/column-aliases';

export async function listGroups(): Promise<ColumnAliasGroup[]> {
  const { data } = await api.get<ColumnAliasGroup[]>(BASE);
  return data;
}

export async function getGroup(groupId: string): Promise<ColumnAliasGroup> {
  const { data } = await api.get<ColumnAliasGroup>(`${BASE}/${groupId}`);
  return data;
}

export async function createGroup(payload: ColumnAliasGroupCreate): Promise<ColumnAliasGroup> {
  const { data } = await api.post<ColumnAliasGroup>(BASE, payload);
  return data;
}

export async function updateGroup(
  groupId: string,
  payload: ColumnAliasGroupUpdate,
): Promise<ColumnAliasGroup> {
  const { data } = await api.put<ColumnAliasGroup>(`${BASE}/${groupId}`, payload);
  return data;
}

export async function deleteGroup(groupId: string): Promise<void> {
  await api.delete(`${BASE}/${groupId}`);
}

export async function addEntry(
  groupId: string,
  colName: string,
): Promise<ColumnAliasEntry> {
  const { data } = await api.post<ColumnAliasEntry>(
    `${BASE}/${groupId}/entries`,
    { col_name: colName },
  );
  return data;
}

export async function removeEntry(
  groupId: string,
  entryId: string,
): Promise<void> {
  await api.delete(`${BASE}/${groupId}/entries/${entryId}`);
}

export async function autoMapColumns(req: AutoMapRequest): Promise<AutoMapResponse> {
  const { data } = await api.post<AutoMapResponse>(`${BASE}/auto-map`, req);
  return data;
}
