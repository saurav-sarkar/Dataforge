import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import fs from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const API_URL = process.env.API_URL ?? 'http://localhost:8000';

/** Read the auth token from saved storage state. */
function getAuthToken(): string | null {
  const authFile = join(__dirname, '..', '.auth', 'user.json');
  if (!fs.existsSync(authFile)) return null;
  const state = JSON.parse(fs.readFileSync(authFile, 'utf-8'));
  return (
    state.origins?.[0]?.localStorage?.find(
      (item: { name: string }) => item.name === 'auth_token',
    )?.value ?? null
  );
}

/** Read the test project ID created during global setup. */
export function getTestProjectId(): string | null {
  const projectFile = join(__dirname, '..', '.auth', 'test-project.json');
  if (!fs.existsSync(projectFile)) return null;
  return JSON.parse(fs.readFileSync(projectFile, 'utf-8')).id;
}

async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getAuthToken();
  const res = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers as Record<string, string> | undefined),
    },
  });
  if (!res.ok) {
    throw new Error(`API ${options.method ?? 'GET'} ${endpoint} → ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

// ── Issue helpers ──────────────────────────────────────────────────────────

export async function createIssue(projectId: string, overrides: Record<string, unknown> = {}) {
  return apiRequest<{ id: string; issue_number: string }>('/api/v1/issues', {
    method: 'POST',
    body: JSON.stringify({
      project_id: projectId,
      title: `E2E Test Issue ${Date.now()}`,
      description: 'Created by Playwright test factory',
      issue_type: 'data_quality',
      severity: 'medium',
      priority: 3,
      raised_by: 'e2e-test',
      source: 'manual',
      ...overrides,
    }),
  });
}

export async function deleteIssue(issueId: string) {
  return apiRequest<void>(`/api/v1/issues/${issueId}`, { method: 'DELETE' });
}

// ── Decision helpers ───────────────────────────────────────────────────────

export async function createDecision(projectId: string, overrides: Record<string, unknown> = {}) {
  return apiRequest<{ id: string; decision_number: string }>('/api/v1/decisions', {
    method: 'POST',
    body: JSON.stringify({
      project_id: projectId,
      title: `E2E Test Decision ${Date.now()}`,
      description: 'Created by Playwright test factory',
      decision_type: 'business_rule',
      impact: 'medium',
      proposed_by: 'e2e-test',
      ...overrides,
    }),
  });
}

export async function deleteDecision(decisionId: string) {
  return apiRequest<void>(`/api/v1/decisions/${decisionId}?deleted_by=e2e-test`, {
    method: 'DELETE',
  });
}

// ── Task helpers ───────────────────────────────────────────────────────────

export async function createTask(projectId: string, overrides: Record<string, unknown> = {}) {
  return apiRequest<{ id: string; task_number: string }>('/api/v1/governance-tasks', {
    method: 'POST',
    body: JSON.stringify({
      project_id: projectId,
      title: `E2E Test Task ${Date.now()}`,
      description: 'Created by Playwright test factory',
      task_type: 'data_mapping',
      priority: 3,
      created_by: 'e2e-test',
      ...overrides,
    }),
  });
}

export async function deleteTask(taskId: string) {
  return apiRequest<void>(`/api/v1/governance-tasks/${taskId}?deleted_by=e2e-test`, {
    method: 'DELETE',
  });
}

// ── Project helpers ────────────────────────────────────────────────────────

export async function listProjects() {
  return apiRequest<{ items: Array<{ id: string; project_code: string; project_name: string }> }>(
    '/api/v1/projects?limit=10',
  );
}
