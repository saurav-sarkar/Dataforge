// ============================================================================
// DataForge AI — React Query Hooks for Project Management
// Provides data fetching, caching, and mutation hooks for all project entities
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  projectsApi, wavesApi, batchesApi, opCoApi, datasetsApi, datasetVersionsApi, erpSystemsApi,
  projectERPSystemsApi,
  entityTypesApi, filesApi,
  oracleFusionApi, oracleConfigsApi, loadTablesApi, referenceTablesApi,
  projectRulesApi, mappingApprovalRulesApi,
  roleAssignmentsApi, systemSettingsApi, rulesCatalogApi,
  issuesApi, decisionsApi,
} from '../lib/project-api';
import type {
  ProjectCreate, ProjectUpdate, ProjectResponse,
  WaveCreate, WaveUpdate, WaveResponse,
  BatchCreate, BatchUpdate, BatchResponse,
  OperatingCompanyCreate, OperatingCompanyUpdate, OperatingCompanyResponse,
  DatasetCreate, DatasetUpdate, DatasetResponse,
  DatasetVersionCreate, DatasetVersionUpdate, DatasetVersionResponse,
  ProjectListParams, WaveListParams, BatchListParams, OpCoListParams, DatasetListParams,
  PaginatedProjectResponse, ERPSystemResponse,
  ProjectERPSystemCreate,
  EntityTypeListParams, FileListParams,
  OracleAPIConfigCreate, OracleAPIConfigUpdate,
  OracleFusionEndpointCreate, OracleFusionEndpointUpdate,
  SchemaExtractionRequest, GenerateLoadTableRequest,
  PromoteToReferenceRequest,
  ProjectRuleCreate, BulkProjectRuleCreate, BulkSettingUpdate,
  IssueCreate, IssueUpdate, IssueListParams,
  CommentCreate,
  DecisionCreate, DecisionResponse,
} from '../lib/project-types';

// ─── Query Keys ─────────────────────────────────────────────────────────────
// Centralized query keys for cache invalidation

export const queryKeys = {
  erpSystems: ['erpSystems'] as const,
  erpSystem: (id: string) => ['erpSystem', id] as const,
  projectERPSystems: (projectId: string) => ['projectERPSystems', projectId] as const,
  projects: ['projects'] as const,
  project: (id: string) => ['project', id] as const,
  projectStats: (id: string) => ['project', id, 'stats'] as const,
  waves: (params?: WaveListParams) => ['waves', params] as const,
  wave: (id: string) => ['wave', id] as const,
  batches: (params?: BatchListParams) => ['batches', params] as const,
  batch: (id: string) => ['batch', id] as const,
  opcos: (params?: OpCoListParams) => ['opcos', params] as const,
  opcoHierarchy: (projectId?: string) => ['opcos', 'hierarchy', projectId] as const,
  opco: (id: string) => ['opco', id] as const,
  datasets: (params?: DatasetListParams) => ['datasets', params] as const,
  dataset: (id: string) => ['dataset', id] as const,
  datasetVersions: (datasetId: string) => ['datasetVersions', datasetId] as const,
  datasetVersion: (id: string) => ['datasetVersion', id] as const,
  entityTypes: (params?: EntityTypeListParams) => ['entityTypes', params] as const,
  entityType: (id: string) => ['entityType', id] as const,
  entityTypeHierarchy: (params?: { erp_module_id?: string; erp_system_id?: string }) => ['entityTypes', 'hierarchy', params] as const,
  files: (params?: FileListParams) => ['files', params] as const,
  file: (id: string) => ['file', id] as const,
  // Project Settings
  oracleEndpoints: (params?: ProjectListParams) => ['oracleEndpoints', params] as const,
  oracleConfigs: (params?: ProjectListParams) => ['oracleConfigs', params] as const,
  projectRules: (projectId: string) => ['projectRules', projectId] as const,
  approvalRules: (params?: Record<string, unknown>) => ['approvalRules', params] as const,
  roleAssignments: (params?: ProjectListParams) => ['roleAssignments', params] as const,
  // Global Settings
  settingsCategories: ['settingsCategories'] as const,
  settingsCategory: (cat: string) => ['settingsCategory', cat] as const,
  rulesCatalog: (params?: ProjectListParams) => ['rulesCatalog', params] as const,
  rulesCategories: ['rulesCategories'] as const,
  // Governance — Issues
  issues: (params?: IssueListParams) => ['issues', params] as const,
  issue: (id: string) => ['issue', id] as const,
  issueStatistics: (params?: { project_id?: string; wave_id?: string; days?: number }) =>
    ['issue-statistics', params] as const,
  issueComments: (issueId: string) => ['issue-comments', issueId] as const,
  issueHistory: (issueId: string) => ['issue-history', issueId] as const,
};

// ═══════════════════════════════════════════════════════════════════════════
// ERP SYSTEMS (for Target System dropdown)
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch list of ERP systems for dropdown */
export function useERPSystems(params: ProjectListParams = {}) {
  return useQuery({
    queryKey: [...queryKeys.erpSystems, params],
    queryFn: () => erpSystemsApi.list({ ...params, limit: 100 }), // Get all for dropdown
    staleTime: 1000 * 60 * 30, // Cache for 30 minutes (rarely changes)
  });
}

/** Fetch a single ERP system */
export function useERPSystem(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.erpSystem(id ?? ''),
    queryFn: () => erpSystemsApi.get(id!),
    enabled: !!id,
  });
}

/** Create ERP system (admin only) */
export function useCreateERPSystem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<ERPSystemResponse>) => erpSystemsApi.create(data),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.erpSystems });
    },
  });
}

/** Update ERP system (admin only) */
export function useUpdateERPSystem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ERPSystemResponse> }) =>
      erpSystemsApi.update(id, data),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.erpSystems });
    },
  });
}

/** Delete ERP system (admin only) */
export function useDeleteERPSystem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => erpSystemsApi.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.erpSystems });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// PROJECT ERP SYSTEMS (Multi-Target-System)
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch ERP systems assigned to a project */
export function useProjectERPSystems(projectId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.projectERPSystems(projectId ?? ''),
    queryFn: () => projectERPSystemsApi.list(projectId!),
    enabled: !!projectId,
  });
}

/** Add an ERP system to a project */
export function useAddProjectERPSystem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, data }: { projectId: string; data: ProjectERPSystemCreate }) =>
      projectERPSystemsApi.add(projectId, data),
    onSuccess: (_res, variables) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.projectERPSystems(variables.projectId) });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
      void queryClient.invalidateQueries({ queryKey: queryKeys.project(variables.projectId) });
    },
  });
}

/** Remove an ERP system from a project */
export function useRemoveProjectERPSystem() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, erpSystemId }: { projectId: string; erpSystemId: string }) =>
      projectERPSystemsApi.remove(projectId, erpSystemId),
    onSuccess: (_res, variables) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.projectERPSystems(variables.projectId) });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
      void queryClient.invalidateQueries({ queryKey: queryKeys.project(variables.projectId) });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// PROJECTS
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch paginated list of projects */
export function useProjects(params: ProjectListParams = {}) {
  return useQuery({
    queryKey: [...queryKeys.projects, params],
    queryFn: () => projectsApi.list(params),
  });
}

/** Fetch a single project by ID */
export function useProject(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.project(id ?? ''),
    queryFn: () => projectsApi.get(id!),
    enabled: !!id,
  });
}

/** Fetch project statistics */
export function useProjectStats(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.projectStats(id ?? ''),
    queryFn: () => projectsApi.statistics(id!),
    enabled: !!id,
  });
}

/** Create a new project */
export function useCreateProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: ProjectCreate) => projectsApi.create(data),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}

/** Update an existing project */
export function useUpdateProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: ProjectUpdate }) => projectsApi.update(id, data),
    onSuccess: (_res: ProjectResponse, variables: { id: string; data: ProjectUpdate }) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
      void queryClient.invalidateQueries({ queryKey: queryKeys.project(variables.id) });
    },
  });
}

/** Delete a project */
export function useDeleteProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => projectsApi.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// WAVES
// ═══════════════════════════════════════════════════════════════════════════

export function useWaves(params: WaveListParams = {}) {
  return useQuery({
    queryKey: queryKeys.waves(params),
    queryFn: () => wavesApi.list(params),
    enabled: !!params.project_id,
  });
}

export function useWave(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.wave(id ?? ''),
    queryFn: () => wavesApi.get(id!),
    enabled: !!id,
  });
}

/** Fetch wave statistics (batch count, file count, records, etc.) */
export function useWaveStats(waveId: string | undefined) {
  return useQuery({
    queryKey: ['wave', waveId, 'statistics'],
    queryFn: () => wavesApi.statistics(waveId!),
    enabled: !!waveId,
  });
}

export function useCreateWave() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: WaveCreate) => wavesApi.create(data),
    onSuccess: (_res: WaveResponse) => {
      void queryClient.invalidateQueries({ queryKey: ['waves'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}

export function useUpdateWave() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: WaveUpdate }) => wavesApi.update(id, data),
    onSuccess: (_res: WaveResponse, variables: { id: string; data: WaveUpdate }) => {
      void queryClient.invalidateQueries({ queryKey: ['waves'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.wave(variables.id) });
    },
  });
}

export function useDeleteWave() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => wavesApi.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['waves'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// BATCHES
// ═══════════════════════════════════════════════════════════════════════════

export function useBatches(params: BatchListParams = {}) {
  return useQuery({
    queryKey: queryKeys.batches(params),
    queryFn: () => batchesApi.list(params),
    enabled: !!params.project_id,
  });
}

export function useBatch(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.batch(id ?? ''),
    queryFn: () => batchesApi.get(id!),
    enabled: !!id,
  });
}

export function useCreateBatch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: BatchCreate) => batchesApi.create(data),
    onSuccess: (_res: BatchResponse) => {
      void queryClient.invalidateQueries({ queryKey: ['batches'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}

export function useUpdateBatch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: BatchUpdate }) => batchesApi.update(id, data),
    onSuccess: (_res: BatchResponse, variables: { id: string; data: BatchUpdate }) => {
      void queryClient.invalidateQueries({ queryKey: ['batches'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.batch(variables.id) });
    },
  });
}

export function useDeleteBatch() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => batchesApi.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['batches'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// OPERATING COMPANIES
// ═══════════════════════════════════════════════════════════════════════════

export function useOpCos(params: OpCoListParams = {}) {
  return useQuery({
    queryKey: queryKeys.opcos(params),
    queryFn: () => opCoApi.list(params),
    enabled: !!params.project_id,
  });
}

/** Fetch hierarchical tree of operating companies */
export function useOpCoHierarchy(projectId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.opcoHierarchy(projectId),
    queryFn: () => opCoApi.hierarchy(projectId),
    enabled: !!projectId,
  });
}

export function useOpCo(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.opco(id ?? ''),
    queryFn: () => opCoApi.get(id!),
    enabled: !!id,
  });
}

export function useCreateOpCo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: OperatingCompanyCreate) => opCoApi.create(data),
    onSuccess: (_res: OperatingCompanyResponse) => {
      void queryClient.invalidateQueries({ queryKey: ['opcos'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
      void queryClient.invalidateQueries({ predicate: (q) => q.queryKey[0] === 'wave-opcos-available' });
    },
  });
}

export function useUpdateOpCo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: OperatingCompanyUpdate }) => opCoApi.update(id, data),
    onSuccess: (_res: OperatingCompanyResponse, variables: { id: string; data: OperatingCompanyUpdate }) => {
      void queryClient.invalidateQueries({ queryKey: ['opcos'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.opco(variables.id) });
      void queryClient.invalidateQueries({ predicate: (q) => q.queryKey[0] === 'wave-opcos-available' });
    },
  });
}

export function useDeleteOpCo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => opCoApi.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['opcos'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
      void queryClient.invalidateQueries({ predicate: (q) => q.queryKey[0] === 'wave-opcos-available' });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// DATASETS
// ═══════════════════════════════════════════════════════════════════════════

export function useDatasets(params: DatasetListParams = {}) {
  return useQuery({
    queryKey: queryKeys.datasets(params),
    queryFn: () => datasetsApi.list(params),
    enabled: !!params.project_id,
  });
}

export function useDataset(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.dataset(id ?? ''),
    queryFn: () => datasetsApi.get(id!),
    enabled: !!id,
  });
}

export function useCreateDataset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: DatasetCreate) => datasetsApi.create(data),
    onSuccess: (_res: DatasetResponse) => {
      void queryClient.invalidateQueries({ queryKey: ['datasets'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}

export function useUpdateDataset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: DatasetUpdate }) => datasetsApi.update(id, data),
    onSuccess: (_res: DatasetResponse, variables: { id: string; data: DatasetUpdate }) => {
      void queryClient.invalidateQueries({ queryKey: ['datasets'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.dataset(variables.id) });
    },
  });
}

export function useDeleteDataset() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => datasetsApi.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['datasets'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// DATASET VERSIONS
// ═══════════════════════════════════════════════════════════════════════════

export function useDatasetVersions(datasetId: string | undefined) {
  return useQuery<PaginatedProjectResponse<DatasetVersionResponse>>({
    queryKey: queryKeys.datasetVersions(datasetId ?? ''),
    queryFn: () => datasetVersionsApi.listByDataset(datasetId!),
    enabled: !!datasetId,
  });
}

export function useDatasetVersion(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.datasetVersion(id ?? ''),
    queryFn: () => datasetVersionsApi.get(id!),
    enabled: !!id,
  });
}

export function useCreateDatasetVersion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: DatasetVersionCreate) => datasetVersionsApi.create(data),
    onSuccess: (_res: DatasetVersionResponse) => {
      void queryClient.invalidateQueries({ queryKey: ['datasetVersions'] });
      void queryClient.invalidateQueries({ queryKey: ['datasets'] });
    },
  });
}

export function useUpdateDatasetVersion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: DatasetVersionUpdate }) =>
      datasetVersionsApi.update(id, data),
    onSuccess: (_res: DatasetVersionResponse, variables: { id: string; data: DatasetVersionUpdate }) => {
      void queryClient.invalidateQueries({ queryKey: ['datasetVersions'] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.datasetVersion(variables.id) });
    },
  });
}

export function useDeleteDatasetVersion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => datasetVersionsApi.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['datasetVersions'] });
      void queryClient.invalidateQueries({ queryKey: ['datasets'] });
    },
  });
}

export function useLockDatasetVersion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => datasetVersionsApi.lock(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['datasetVersions'] });
    },
  });
}

export function useArchiveDatasetVersion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => datasetVersionsApi.archive(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['datasetVersions'] });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// ENTITY TYPES
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch list of entity types */
export function useEntityTypes(params: EntityTypeListParams = {}, enabled = true) {
  return useQuery({
    queryKey: queryKeys.entityTypes(params),
    queryFn: () => entityTypesApi.list(params),
    enabled,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

/** Fetch single entity type by ID */
export function useEntityType(id: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.entityType(id),
    queryFn: () => entityTypesApi.get(id),
    enabled: enabled && !!id,
  });
}

/** Fetch entity type hierarchy */
export function useEntityTypeHierarchy(
  params?: { erp_module_id?: string; erp_system_id?: string },
  enabled = true
) {
  return useQuery({
    queryKey: queryKeys.entityTypeHierarchy(params),
    queryFn: () => entityTypesApi.hierarchy(params),
    enabled,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// FILES (File Catalog)
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch list of files */
export function useFiles(params: FileListParams = {}, enabled = true) {
  return useQuery({
    queryKey: queryKeys.files(params),
    queryFn: () => filesApi.list(params),
    enabled,
    staleTime: 30 * 1000, // 30 seconds (files change more frequently)
  });
}

/** Fetch single file by ID */
export function useFile(id: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.file(id),
    queryFn: () => filesApi.get(id),
    enabled: enabled && !!id,
  });
}

/** Delete file mutation */
export function useDeleteFile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => filesApi.delete(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['files'] });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// ORACLE FUSION ENDPOINTS (Project Settings → Connections)
// ═══════════════════════════════════════════════════════════════════════════

export function useOracleEndpoints(params: ProjectListParams = {}) {
  return useQuery({
    queryKey: queryKeys.oracleEndpoints(params),
    queryFn: () => oracleFusionApi.listEndpoints(params),
    enabled: !!params.project_id || Object.keys(params).length > 0,
  });
}

/** Fetch hierarchical endpoint summary (module → entity → sub-entity with counts) */
export function useEndpointSummary(projectId: string | undefined, erpSystemId?: string, waveId?: string) {
  return useQuery({
    queryKey: ['endpointSummary', projectId, erpSystemId, waveId] as const,
    queryFn: () => oracleFusionApi.getEndpointSummary(projectId!, erpSystemId, waveId),
    enabled: !!projectId,
  });
}

/** Fetch the latest schema for an endpoint by code */
export function useEndpointSchema(endpointCode: string | undefined) {
  return useQuery({
    queryKey: ['endpointSchema', endpointCode] as const,
    queryFn: () => oracleFusionApi.getSchema(endpointCode!),
    enabled: !!endpointCode,
    staleTime: 5 * 60 * 1000,
    retry: false,
  });
}

export function useTestOracleEndpoint() {
  return useMutation({
    mutationFn: ({ endpointId, payload }: { endpointId: string; payload?: Record<string, unknown> }) =>
      oracleFusionApi.testEndpoint(endpointId, payload),
  });
}

/** Bulk-configure endpoints from templates */
export function useBulkConfigureEndpoints() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: { endpoints: Record<string, unknown>[] }) =>
      oracleFusionApi.bulkConfigureEndpoints(payload),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['oracleEndpoints'] });
      void qc.invalidateQueries({ queryKey: ['endpointSummary'] });
    },
  });
}

/** Create a new Oracle Fusion endpoint */
export function useCreateOracleEndpoint() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: OracleFusionEndpointCreate) => oracleFusionApi.createEndpoint(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['oracleEndpoints'] });
      void qc.invalidateQueries({ queryKey: ['endpointSummary'] });
    },
  });
}

/** Update an Oracle Fusion endpoint */
export function useUpdateOracleEndpoint() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: OracleFusionEndpointUpdate }) =>
      oracleFusionApi.updateEndpoint(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['oracleEndpoints'] });
      void qc.invalidateQueries({ queryKey: ['endpointSummary'] });
    },
  });
}

/** Delete an Oracle Fusion endpoint */
export function useDeleteOracleEndpoint() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => oracleFusionApi.deleteEndpoint(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['oracleEndpoints'] });
      void qc.invalidateQueries({ queryKey: ['endpointSummary'] });
    },
  });
}

/** Extract schema from Oracle Fusion endpoint (async) */
export function useExtractSchema() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: SchemaExtractionRequest) => oracleFusionApi.extractSchema(data),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: ['endpointSchema', vars.endpoint_code] });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// LOAD TABLES (Client Data DB)
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch load tables list */
export function useLoadTables(params: ProjectListParams = {}) {
  return useQuery({
    queryKey: ['loadTables', params] as const,
    queryFn: () => loadTablesApi.list(params),
    enabled: !!params.project_id || !!params.endpoint_id,
  });
}

/** Generate load table from endpoint schema */
export function useGenerateLoadTable() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: GenerateLoadTableRequest) => loadTablesApi.generate(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['loadTables'] });
    },
  });
}

/** Preview load table DDL without creating */
export function usePreviewLoadTable(endpointId: string | undefined, hasSchema = true) {
  return useQuery({
    queryKey: ['loadTablePreview', endpointId] as const,
    queryFn: () => loadTablesApi.preview(endpointId!),
    enabled: !!endpointId && hasSchema,
    staleTime: 5 * 60 * 1000,
    retry: false,
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// REFERENCE TABLES (Client Data DB)
// ═══════════════════════════════════════════════════════════════════════════

/** List reference tables */
export function useReferenceTables(params: ProjectListParams = {}) {
  return useQuery({
    queryKey: ['referenceTables', params] as const,
    queryFn: () => referenceTablesApi.list(params),
  });
}

/** Get reference table data */
export function useReferenceTableData(id: string | undefined, params: ProjectListParams = {}) {
  return useQuery({
    queryKey: ['referenceTableData', id, params] as const,
    queryFn: () => referenceTablesApi.getData(id!, params),
    enabled: !!id,
  });
}

/** Promote oracle data to reference table */
export function usePromoteToReference() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: PromoteToReferenceRequest) => oracleFusionApi.promoteToReference(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['referenceTables'] });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// ORACLE API CONFIGS (Project Settings → Connections → Credentials)
// ═══════════════════════════════════════════════════════════════════════════

export function useOracleConfigs(params: ProjectListParams = {}) {
  return useQuery({
    queryKey: queryKeys.oracleConfigs(params),
    queryFn: () => oracleConfigsApi.list(params),
    enabled: !!params.project_id,
  });
}

export function useTestOracleConnection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (configId: string) => oracleConfigsApi.testConnection(configId),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['oracleConfigs'] });
    },
  });
}

/** Create a new Oracle API config */
export function useCreateOracleConfig() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: OracleAPIConfigCreate) => oracleConfigsApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['oracleConfigs'] });
    },
  });
}

/** Update an Oracle API config */
export function useUpdateOracleConfig() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: OracleAPIConfigUpdate }) =>
      oracleConfigsApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['oracleConfigs'] });
    },
  });
}

/** Delete an Oracle API config */
export function useDeleteOracleConfig() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => oracleConfigsApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['oracleConfigs'] });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// PROJECT RULES (Project Settings → Rules)
// ═══════════════════════════════════════════════════════════════════════════

export function useProjectRules(projectId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.projectRules(projectId ?? ''),
    queryFn: () => projectRulesApi.listByProject(projectId!),
    enabled: !!projectId,
  });
}

export function useCreateProjectRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ProjectRuleCreate) => projectRulesApi.create(data),
    onSuccess: (_, vars) => { void qc.invalidateQueries({ queryKey: ['projectRules', vars.project_id] }); },
  });
}

export function useBulkCreateProjectRules() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: BulkProjectRuleCreate) => projectRulesApi.bulkCreate(data),
    onSuccess: (_, vars) => { void qc.invalidateQueries({ queryKey: ['projectRules', vars.project_id] }); },
  });
}

export function useUpdateProjectRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ProjectRuleCreate> }) => projectRulesApi.update(id, data),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ['projectRules'] }); },
  });
}

export function useDeleteProjectRule() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => projectRulesApi.delete(id),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ['projectRules'] }); },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// MAPPING APPROVAL RULES
// ═══════════════════════════════════════════════════════════════════════════

export function useApprovalRules(params: { project_id?: string; include_global?: boolean } = {}) {
  return useQuery({
    queryKey: queryKeys.approvalRules(params),
    queryFn: () => mappingApprovalRulesApi.list(params),
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// ROLE ASSIGNMENTS (Project Settings → Team)
// ═══════════════════════════════════════════════════════════════════════════

export function useRoleAssignments(params: ProjectListParams = {}) {
  return useQuery({
    queryKey: queryKeys.roleAssignments(params),
    queryFn: () => roleAssignmentsApi.list(params),
    enabled: !!params.project_id,
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// SYSTEM SETTINGS (Global Settings page)
// ═══════════════════════════════════════════════════════════════════════════

export function useSettingsCategories() {
  return useQuery({
    queryKey: queryKeys.settingsCategories,
    queryFn: () => systemSettingsApi.listCategories(),
    staleTime: 1000 * 60 * 10,
  });
}

export function useSettingsCategory(category: string | undefined) {
  return useQuery({
    queryKey: queryKeys.settingsCategory(category ?? ''),
    queryFn: () => systemSettingsApi.getCategory(category!),
    enabled: !!category,
  });
}

export function useUpdateSettingsCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ category, data }: { category: string; data: BulkSettingUpdate }) =>
      systemSettingsApi.updateCategory(category, data),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: queryKeys.settingsCategory(vars.category) });
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// GLOBAL RULES CATALOG (Global Settings → Rules)
// ═══════════════════════════════════════════════════════════════════════════

export function useRulesCatalog(params: ProjectListParams = {}) {
  return useQuery({
    queryKey: queryKeys.rulesCatalog(params),
    queryFn: () => rulesCatalogApi.list({ ...params, limit: 200 }),
  });
}

export function useRulesCategories() {
  return useQuery({
    queryKey: queryKeys.rulesCategories,
    queryFn: () => rulesCatalogApi.listCategories(),
    staleTime: 1000 * 60 * 30,
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// ISSUES (Governance module)
// ═══════════════════════════════════════════════════════════════════════════

// ─── Issues Queries ──────────────────────────────────────────────────────────

/** Fetch paginated issues list with filters */
export function useIssues(params: {
  project_id?: string; wave_id?: string; dataset_id?: string;
  issue_type?: string; severity?: string; status?: string;
  source?: string; assigned_to?: string; raised_by?: string;
  page?: number; page_size?: number;
} = {}) {
  return useQuery({
    queryKey: ['issues', params],
    queryFn: () => issuesApi.list(params),
    staleTime: 1000 * 30,
  });
}

/** Fetch a single issue by ID */
export function useIssue(issueId: string | undefined) {
  return useQuery({
    queryKey: ['issues', 'detail', issueId],
    queryFn: () => issuesApi.get(issueId!),
    enabled: !!issueId,
  });
}

/** Fetch issue statistics for summary cards */
export function useIssueStatistics(params: { project_id?: string; wave_id?: string; days?: number } = {}) {
  return useQuery({
    queryKey: ['issues', 'statistics', params],
    queryFn: () => issuesApi.statistics(params),
    staleTime: 1000 * 60,
  });
}

/** Fetch comments for an issue */
export function useIssueComments(issueId: string | undefined) {
  return useQuery({
    queryKey: ['issues', 'comments', issueId],
    queryFn: () => issuesApi.listComments(issueId!),
    enabled: !!issueId,
  });
}

/** Fetch history for an issue */
export function useIssueHistory(issueId: string | undefined) {
  return useQuery({
    queryKey: ['issues', 'history', issueId],
    queryFn: () => issuesApi.getHistory(issueId!),
    enabled: !!issueId,
  });
}

// ─── Issues Mutations ────────────────────────────────────────────────────────

/** Create a new issue */
export function useCreateIssue() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: IssueCreate) => issuesApi.create(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['issues'] });
      qc.invalidateQueries({ queryKey: ['issue-statistics'] });
    },
  });
}

/** Update an issue */
export function useUpdateIssue() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: IssueUpdate }) => issuesApi.update(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['issues'] });
      qc.invalidateQueries({ queryKey: ['issue-statistics'] });
    },
  });
}

/**
 * Resolve an issue.
 * Matches backend: POST /issues/{id}/resolve?resolution=...&resolved_by=...
 */
export function useResolveIssue() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, resolvedBy, notes }: { id: string; resolvedBy: string; notes?: string }) =>
      issuesApi.resolve(id, resolvedBy, notes),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['issues'] });
      qc.invalidateQueries({ queryKey: ['issue-statistics'] });
    },
  });
}

/**
 * Reopen an issue.
 * Matches backend: POST /issues/{id}/reopen?reopened_by=...&reason=...
 */
export function useReopenIssue() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reopenedBy, reason }: { id: string; reopenedBy: string; reason: string }) =>
      issuesApi.reopen(id, reopenedBy, reason),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['issues'] });
      qc.invalidateQueries({ queryKey: ['issue-statistics'] });
    },
  });
}

/** Delete an issue */
export function useDeleteIssue() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => issuesApi.delete(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['issues'] });
      qc.invalidateQueries({ queryKey: ['issue-statistics'] });
    },
  });
}

// ─── Bulk Operations ─────────────────────────────────────────────────────────

/** Bulk status update for issues */
export function useBulkStatusUpdate() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { issue_ids: string[]; new_status: string; updated_by: string; comment?: string }) =>
      issuesApi.bulkStatus(data as Parameters<typeof issuesApi.bulkStatus>[0]),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['issues'] });
      qc.invalidateQueries({ queryKey: ['issue-statistics'] });
    },
  });
}

/** Bulk assignment */
export function useBulkAssign() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { issue_ids: string[]; assigned_to: string; updated_by: string; comment?: string }) =>
      issuesApi.bulkAssign(data as Parameters<typeof issuesApi.bulkAssign>[0]),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['issues'] });
      qc.invalidateQueries({ queryKey: ['issue-statistics'] });
    },
  });
}

// Aliases for new-style naming (GovernancePage compatibility)
export const useBulkAssignIssues = useBulkAssign;
export const useBulkStatusUpdateIssues = useBulkStatusUpdate;

// ─── Issue Comments ──────────────────────────────────────────────────────────

/**
 * Add a comment to an issue.
 * Matches backend: POST /issues/{id}/comments?commented_by=... with body CommentCreate
 */
export function useAddComment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ issueId, commentedBy, data }: { issueId: string; commentedBy: string; data: CommentCreate }) =>
      issuesApi.addComment(issueId, commentedBy, data),
    onSuccess: (_d: unknown, vars: { issueId: string; commentedBy: string; data: CommentCreate }) => {
      qc.invalidateQueries({ queryKey: ['issues', 'comments', vars.issueId] });
      qc.invalidateQueries({ queryKey: ['issues'] }); // update comment_count
    },
  });
}

// Alias for GovernancePage compatibility
export const useAddIssueComment = useAddComment;

// ═══════════════════════════════════════════════════════════════════════════
// DECISIONS (Governance module)
// ═══════════════════════════════════════════════════════════════════════════

/** Fetch paginated decisions list with filters */
export function useDecisions(params: {
  project_id?: string; status?: string; decision_type?: string;
  impact?: string; proposed_by?: string;
  page?: number; page_size?: number;
} = {}) {
  return useQuery({
    queryKey: ['decisions', params],
    queryFn: () => decisionsApi.list(params),
    staleTime: 1000 * 30,
  });
}

/** Fetch a single decision */
export function useDecision(decisionId: string | undefined) {
  return useQuery({
    queryKey: ['decisions', 'detail', decisionId],
    queryFn: () => decisionsApi.get(decisionId!),
    enabled: !!decisionId,
  });
}

/** Submit a decision for approval */
export function useSubmitDecision() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ decisionId, submittedBy }: { decisionId: string; submittedBy: string }) =>
      decisionsApi.submitForApproval(decisionId, submittedBy),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['decisions'] });
    },
  });
}

/**
 * Fetch deletion decisions for a project.
 * Looks for decisions tagged 'project_deletion' with project_deletion type.
 */
export function useDeletionDecision(projectId: string | undefined) {
  return useQuery({
    queryKey: ['decisions', 'deletion', projectId],
    queryFn: async () => {
      if (!projectId) return null;
      const resp = await decisionsApi.list({
        project_id: projectId,
        decision_type: 'project_deletion',
        page_size: 50,
      });
      // Find the most recent deletion decision (tagged 'project_deletion')
      const deletionDecisions = (resp.items ?? []).filter(
        (d: DecisionResponse) => d.tags?.includes('project_deletion')
      );
      // Return the most recent non-superseded one
      return deletionDecisions.find(
        (d: DecisionResponse) => d.status !== 'superseded' && d.status !== 'rejected'
      ) ?? null;
    },
    enabled: !!projectId,
    staleTime: 1000 * 30, // 30s — check frequently for status changes
  });
}

/** Create a new decision (used for project deletion requests) */
export function useCreateDecision() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (data: DecisionCreate) => {
      // Step 1: Create the decision in draft
      const decision = await decisionsApi.create(data);
      // Step 2: Immediately submit for approval
      const submitted = await decisionsApi.submitForApproval(decision.id, data.proposed_by);
      return submitted;
    },
    onSuccess: (_data: unknown, variables: DecisionCreate) => {
      qc.invalidateQueries({ queryKey: ['decisions', 'deletion', variables.project_id] });
    },
  });
}

/** Super User: approve a decision */
export function useApproveDecision() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ decisionId, data }: { decisionId: string; data: { approved: boolean; approved_by: string; approval_notes?: string; approval_type?: string } }) =>
      decisionsApi.approve(decisionId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['decisions'] });
    },
  });
}

/** Super User: implement decision (i.e. execute the project deletion) */
export function useImplementDeletionDecision() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ decisionId, projectId, implementedBy }: { decisionId: string; projectId: string; implementedBy: string }) => {
      // Step 1: Delete the project
      await decisionsApi.deleteProject(projectId);
      // Step 2: Mark decision as implemented
      const implemented = await decisionsApi.implement(decisionId, implementedBy);
      return implemented;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['decisions'] });
      qc.invalidateQueries({ queryKey: queryKeys.projects });
    },
  });
}
