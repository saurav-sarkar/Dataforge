/**
 * API client for Qualification & Profiling endpoints.
 * Uses the shared `api` Axios-like instance from './api'.
 */
import { api } from './api';
import type {
  QualificationRule,
  QualificationRuleCreate,
  QualificationRuleUpdate,
  QualificationProfile,
  QualificationScore,
  QualifyFileRequest,
  QualifyFileResponse,
  TaskStatusResponse,
  QualificationSummary,
  ScoreListResponse,
  CloneRulesRequest,
  WeightValidation,
  DecisionOverrideRequest,
} from './qualification-types';

const BASE = '/api/v1/qualification';

// ── Qualify (trigger profiling + scoring) ─────────────────────

export async function qualifyFile(req: QualifyFileRequest): Promise<QualifyFileResponse> {
  const { data } = await api.post<QualifyFileResponse>(`${BASE}/qualify`, req);
  return data;
}

export async function qualifyBatch(
  file_ids: string[],
  entity_type_id?: string,
  project_id?: string,
  load_method?: string,
) {
  const { data } = await api.post(`${BASE}/qualify-batch`, {
    file_ids, entity_type_id, project_id, load_method,
  });
  return data;
}

// ── Task Status Polling ───────────────────────────────────────

export async function getTaskStatus(taskId: string): Promise<TaskStatusResponse> {
  const { data } = await api.get<TaskStatusResponse>(`${BASE}/status/${taskId}`);
  return data;
}

// ── Profile & Score Retrieval ─────────────────────────────────

export async function getProfile(fileId: string): Promise<QualificationProfile> {
  const { data } = await api.get<QualificationProfile>(`${BASE}/profile/${fileId}`);
  return data;
}

export async function getScore(fileId: string): Promise<QualificationScore> {
  const { data } = await api.get<QualificationScore>(`${BASE}/score/${fileId}`);
  return data;
}

export async function listScores(params: {
  project_id?: string;
  decision?: string;
  entity_type_id?: string;
  skip?: number;
  limit?: number;
} = {}): Promise<ScoreListResponse> {
  const sp = new URLSearchParams();
  if (params.project_id) sp.set('project_id', params.project_id);
  if (params.decision) sp.set('decision', params.decision);
  if (params.entity_type_id) sp.set('entity_type_id', params.entity_type_id);
  if (params.skip !== undefined) sp.set('skip', String(params.skip));
  if (params.limit !== undefined) sp.set('limit', String(params.limit));
  const qs = sp.toString();
  const { data } = await api.get<ScoreListResponse>(`${BASE}/scores${qs ? `?${qs}` : ''}`);
  return data;
}

// ── Rules CRUD ────────────────────────────────────────────────

export async function listRules(params: {
  entity_type_id?: string;
  load_method?: string;
  is_active?: boolean;
} = {}): Promise<QualificationRule[]> {
  const sp = new URLSearchParams();
  if (params.entity_type_id) sp.set('entity_type_id', params.entity_type_id);
  if (params.load_method) sp.set('load_method', params.load_method);
  if (params.is_active !== undefined) sp.set('is_active', String(params.is_active));
  const qs = sp.toString();
  const { data } = await api.get<QualificationRule[]>(`${BASE}/rules${qs ? `?${qs}` : ''}`);
  return data;
}

export async function getRule(ruleId: string): Promise<QualificationRule> {
  const { data } = await api.get<QualificationRule>(`${BASE}/rules/${ruleId}`);
  return data;
}

export async function createRule(payload: QualificationRuleCreate): Promise<QualificationRule> {
  const { data } = await api.post<QualificationRule>(`${BASE}/rules`, payload);
  return data;
}

export async function updateRule(
  ruleId: string, payload: QualificationRuleUpdate,
): Promise<QualificationRule> {
  const { data } = await api.put<QualificationRule>(`${BASE}/rules/${ruleId}`, payload);
  return data;
}

export async function deleteRule(ruleId: string): Promise<void> {
  await api.delete(`${BASE}/rules/${ruleId}`);
}

export async function cloneRules(req: CloneRulesRequest): Promise<QualificationRule[]> {
  const { data } = await api.post<QualificationRule[]>(`${BASE}/rules/clone`, req);
  return data;
}

export async function validateWeights(
  entityTypeId: string, loadMethod?: string,
): Promise<WeightValidation> {
  const sp = new URLSearchParams({ entity_type_id: entityTypeId });
  if (loadMethod) sp.set('load_method', loadMethod);
  const { data } = await api.get<WeightValidation>(
    `${BASE}/rules/validate-weights?${sp.toString()}`,
  );
  return data;
}

// ── Decision Override ─────────────────────────────────────────

export async function overrideDecision(
  fileId: string,
  req: DecisionOverrideRequest,
): Promise<QualificationScore> {
  const { data } = await api.put<QualificationScore>(
    `${BASE}/score/${fileId}/decision`,
    req,
  );
  return data;
}

// ── Summary / Dashboard ───────────────────────────────────────

export async function getSummary(projectId: string): Promise<QualificationSummary> {
  const { data } = await api.get<QualificationSummary>(`${BASE}/summary/${projectId}`);
  return data;
}
