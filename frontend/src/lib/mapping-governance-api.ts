// ═══════════════════════════════════════════════════════════
// Mapping Governance API Client
// Wraps existing backend endpoints for versions, approvals,
// tags, and deployments.
// ═══════════════════════════════════════════════════════════

import { apiFetch } from './api'
import type {
  MappingVersionInfo,
  VersionCompareResult,
  ApprovalStatusInfo,
  ApprovalStepInfo,
  MappingTagInfo,
} from './schema-mapping-types'

// ─── Version Types (from backend schemas) ──────────────────

interface MappingVersionDetail extends MappingVersionInfo {
  field_mappings_snapshot: Record<string, unknown> | null
  transform_rules_snapshot: Record<string, unknown> | null
  validation_rules_snapshot: Record<string, unknown> | null
  mapping_config_snapshot: Record<string, unknown> | null
}

interface BaselineRequest {
  reason?: string
  force?: boolean
}

interface RollbackRequest {
  target_version_id: string
  reason?: string
}

// ─── Approval Types ────────────────────────────────────────

interface InitiateApprovalRequest {
  version_id: string
  notes?: string
}

interface InitiateApprovalResponse {
  success: boolean
  approvals_created: number
  rule_applied: string
  message: string
}

interface ApprovalActionRequest {
  notes?: string
}

interface RejectActionRequest {
  reason: string
  notes?: string
}

interface PendingApprovalItem {
  id: string
  mapping_id: string
  version_id: string
  step_number: number
  approval_type: string
  required_role_code: string
  mapping_name?: string
  version_number?: number
  due_at: string | null
}

// ─── Deployment Types ──────────────────────────────────────

interface DeploymentInfo {
  id: string
  mapping_id: string
  version_id: string
  environment_id: string
  environment_name?: string
  environment_code?: string
  deployment_status: 'pending' | 'active' | 'rolled_back'
  is_active: boolean
  deployed_at: string | null
  deployed_by: string | null
  deployment_notes: string | null
}

interface DeployToEnvironmentRequest {
  mapping_id: string
  version_id: string
  environment_id: string
  deployment_notes?: string
}

interface DeploymentMatrix {
  environments: { id: string; code: string; name: string; is_production: boolean }[]
  mappings: {
    mapping_id: string
    mapping_name: string
    deployments: Record<string, { version_number: number; status: string; deployed_at: string } | null>
  }[]
}

// ═══════════════════════════════════════════════════════════
// API Client
// ═══════════════════════════════════════════════════════════

export const governanceApi = {
  // ── Versions ─────────────────────────────────────────────

  listVersions(mappingId: string): Promise<MappingVersionInfo[]> {
    return apiFetch(`/mapping-versions/mapping/${mappingId}`)
  },

  getVersion(versionId: string): Promise<MappingVersionDetail> {
    return apiFetch(`/mapping-versions/${versionId}`)
  },

  createVersion(
    mappingId: string,
    label?: string,
    description?: string,
  ): Promise<MappingVersionInfo> {
    return apiFetch('/mapping-versions', {
      method: 'POST',
      params: {
        mapping_id: mappingId,
        ...(label ? { version_label: label } : {}),
        ...(description ? { version_description: description } : {}),
      },
    })
  },

  compareVersions(v1: string, v2: string): Promise<VersionCompareResult> {
    return apiFetch('/mapping-versions/compare', {
      params: { version_id_1: v1, version_id_2: v2 },
    })
  },

  baselineVersion(versionId: string, req?: BaselineRequest): Promise<MappingVersionInfo> {
    return apiFetch(`/mapping-versions/${versionId}/baseline`, {
      method: 'POST',
      body: req ?? {},
    })
  },

  rollbackMapping(mappingId: string, targetVersionId: string, reason?: string): Promise<MappingVersionInfo> {
    return apiFetch(`/mapping-versions/mapping/${mappingId}/rollback`, {
      method: 'POST',
      body: { target_version_id: targetVersionId, reason } as RollbackRequest,
    })
  },

  // ── Approvals ────────────────────────────────────────────

  initiateApproval(versionId: string, notes?: string): Promise<InitiateApprovalResponse> {
    return apiFetch('/mapping-approvals/initiate', {
      method: 'POST',
      body: { version_id: versionId, notes } as InitiateApprovalRequest,
    })
  },

  approveStep(approvalId: string, notes?: string): Promise<ApprovalStepInfo> {
    return apiFetch(`/mapping-approvals/${approvalId}/approve`, {
      method: 'POST',
      body: { notes } as ApprovalActionRequest,
    })
  },

  rejectStep(approvalId: string, reason: string, notes?: string): Promise<ApprovalStepInfo> {
    return apiFetch(`/mapping-approvals/${approvalId}/reject`, {
      method: 'POST',
      body: { reason, notes } as RejectActionRequest,
    })
  },

  getApprovalStatus(versionId: string): Promise<ApprovalStatusInfo> {
    return apiFetch(`/mapping-approvals/version/${versionId}/status`)
  },

  getPendingApprovals(projectId?: string): Promise<PendingApprovalItem[]> {
    return apiFetch('/mapping-approvals/pending', {
      params: projectId ? { project_id: projectId } : {},
    })
  },

  // ── Tags ─────────────────────────────────────────────────

  getTags(mappingId: string): Promise<MappingTagInfo[]> {
    return apiFetch(`/mapping-tags/mapping/${mappingId}`)
  },

  addTag(mappingId: string, key: string, value: string, tagType?: string): Promise<MappingTagInfo> {
    return apiFetch('/mapping-tags', {
      method: 'POST',
      body: { mapping_id: mappingId, tag_key: key, tag_value: value, tag_type: tagType ?? 'custom' },
    })
  },

  removeTag(tagId: string): Promise<void> {
    return apiFetch(`/mapping-tags/${tagId}`, { method: 'DELETE' })
  },

  // ── Deployments ──────────────────────────────────────────

  getDeploymentMatrix(projectId: string): Promise<DeploymentMatrix> {
    return apiFetch(`/mapping-deployments/project/${projectId}/matrix`)
  },

  deployToEnvironment(req: DeployToEnvironmentRequest): Promise<DeploymentInfo> {
    return apiFetch('/mapping-deployments', {
      method: 'POST',
      body: req,
    })
  },

  listDeployments(mappingId: string, activeOnly?: boolean): Promise<DeploymentInfo[]> {
    return apiFetch(`/mapping-deployments/mapping/${mappingId}`, {
      params: activeOnly ? { active_only: true } : {},
    })
  },
}

// Re-export types for hooks
export type {
  MappingVersionDetail,
  InitiateApprovalResponse,
  PendingApprovalItem,
  DeploymentInfo,
  DeploymentMatrix,
  DeployToEnvironmentRequest,
}
