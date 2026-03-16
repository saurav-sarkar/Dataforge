// ============================================================================
// DataForge AI — Project Management Type Definitions
// Derived from live OpenAPI spec (database_schema + live_openapi_spec.json)
// ============================================================================

// ─── Enums ──────────────────────────────────────────────────────────────────

export type ProjectStatus = 'draft' | 'active' | 'on_hold' | 'completed' | 'cancelled';
export type WaveStatus = 'draft' | 'active' | 'on_hold' | 'completed' | 'cancelled';
export type BatchStatus = 'draft' | 'uploaded' | 'processing' | 'completed' | 'failed';
export type VersionStatus = 'draft' | 'active' | 'locked' | 'archived' | 'superseded';

// Status display helpers — maps status values to human-readable labels and colors
export const PROJECT_STATUS_CONFIG: Record<ProjectStatus, { label: string; color: string }> = {
  draft: { label: 'Draft', color: '#9e9e9e' },
  active: { label: 'Active', color: '#4caf50' },
  on_hold: { label: 'On Hold', color: '#ff9800' },
  completed: { label: 'Completed', color: '#2196f3' },
  cancelled: { label: 'Cancelled', color: '#f44336' },
};

export const WAVE_STATUS_CONFIG: Record<WaveStatus, { label: string; color: string }> = {
  draft: { label: 'Draft', color: '#9e9e9e' },
  active: { label: 'Active', color: '#4caf50' },
  on_hold: { label: 'On Hold', color: '#ff9800' },
  completed: { label: 'Completed', color: '#2196f3' },
  cancelled: { label: 'Cancelled', color: '#f44336' },
};

export const BATCH_STATUS_CONFIG: Record<BatchStatus, { label: string; color: string }> = {
  draft: { label: 'Draft', color: '#9e9e9e' },
  uploaded: { label: 'Uploaded', color: '#2196f3' },
  processing: { label: 'Processing', color: '#ff9800' },
  completed: { label: 'Completed', color: '#4caf50' },
  failed: { label: 'Failed', color: '#f44336' },
};

export const VERSION_STATUS_CONFIG: Record<VersionStatus, { label: string; color: string }> = {
  draft: { label: 'Draft', color: '#9e9e9e' },
  active: { label: 'Active', color: '#4caf50' },
  locked: { label: 'Locked', color: '#ff9800' },
  archived: { label: 'Archived', color: '#607d8b' },
  superseded: { label: 'Superseded', color: '#795548' },
};

// ─── Decisions (Governance - Issues & Decisions module) ──────────────────────

export type DecisionStatus = 'draft' | 'pending_approval' | 'approved' | 'rejected' | 'implemented' | 'superseded';
export type DecisionType = 'data_mapping' | 'business_rule' | 'validation_rule' | 'transformation_logic' | 'data_quality' | 'enrichment' | 'deduplication' | 'exception_handling' | 'technical' | 'project_deletion' | 'other';
export type DecisionImpact = 'critical' | 'high' | 'medium' | 'low';

export const DECISION_STATUS_CONFIG: Record<DecisionStatus, { label: string; color: string }> = {
  draft: { label: 'Draft', color: '#9e9e9e' },
  pending_approval: { label: 'Pending Approval', color: '#ff9800' },
  approved: { label: 'Approved', color: '#4caf50' },
  rejected: { label: 'Rejected', color: '#f44336' },
  implemented: { label: 'Implemented', color: '#2196f3' },
  superseded: { label: 'Superseded', color: '#795548' },
};

export interface DecisionCreate {
  project_id: string;
  wave_id?: string | null;
  dataset_id?: string | null;
  issue_id?: string | null;
  title: string;
  description: string;
  decision_type: DecisionType;
  impact: DecisionImpact;
  rationale?: string | null;
  alternatives_considered?: string[];
  requires_client_approval?: boolean;
  requires_technical_approval?: boolean;
  requires_business_approval?: boolean;
  evidence?: Record<string, unknown>;
  tags?: string[];
  metadata?: Record<string, unknown>;
  proposed_by: string;
  status?: DecisionStatus;
}

export interface DecisionResponse {
  id: string;
  decision_number: string;
  project_id: string;
  wave_id?: string | null;
  dataset_id?: string | null;
  issue_id?: string | null;
  title: string;
  description: string;
  decision_type: DecisionType;
  impact: DecisionImpact;
  rationale?: string | null;
  alternatives_considered?: string[];
  requires_client_approval: boolean;
  requires_technical_approval: boolean;
  requires_business_approval: boolean;
  evidence?: Record<string, unknown>;
  tags?: string[];
  metadata?: Record<string, unknown>;
  status: DecisionStatus;
  proposed_by: string;
  proposed_at: string;
  created_at: string;
  created_by: string;
  updated_at: string;
  updated_by?: string | null;
  project_name?: string | null;
  comment_count?: number;
}

export interface DecisionApproval {
  approved: boolean;
  approved_by: string;
  approval_notes?: string | null;
  approval_type?: string;
}

// ─── Issues (Governance - Issues & Decisions module) ─────────────────────────

export type IssueStatus = 'open' | 'in_progress' | 'pending_review' | 'resolved' | 'closed' | 'deferred' | 'reopened';
export type IssueType = 'data_quality' | 'validation' | 'transformation' | 'business_rule' | 'technical' | 'configuration' | 'mapping' | 'reconciliation' | 'other';
export type IssueSeverity = 'critical' | 'high' | 'medium' | 'low' | 'info';
export type IssueSource = 'manual' | 'auto_validation' | 'auto_rule' | 'auto_profiling' | 'auto_reconciliation' | 'api' | 'import';
export type CommentType = 'comment' | 'note' | 'question' | 'resolution';

export const ISSUE_STATUS_CONFIG: Record<IssueStatus, { label: string; color: string; bgClass: string }> = {
  open:           { label: 'Open',           color: '#ef4444', bgClass: 'bg-red-500/15 text-red-400' },
  in_progress:    { label: 'In Progress',    color: '#06b6d4', bgClass: 'bg-cyan-500/15 text-cyan-400' },
  pending_review: { label: 'Pending Review', color: '#f59e0b', bgClass: 'bg-amber-500/15 text-amber-400' },
  resolved:       { label: 'Resolved',       color: '#22c55e', bgClass: 'bg-emerald-500/15 text-emerald-400' },
  closed:         { label: 'Closed',         color: '#6b7280', bgClass: 'bg-slate-500/15 text-slate-400' },
  deferred:       { label: 'Deferred',       color: '#8b5cf6', bgClass: 'bg-purple-500/15 text-purple-400' },
  reopened:       { label: 'Reopened',        color: '#f97316', bgClass: 'bg-orange-500/15 text-orange-400' },
};

export const ISSUE_SEVERITY_CONFIG: Record<IssueSeverity, { label: string; color: string; bgClass: string }> = {
  critical: { label: 'Critical', color: '#dc2626', bgClass: 'bg-rose-500/15 text-rose-400 border-rose-500/20' },
  high:     { label: 'High',     color: '#ef4444', bgClass: 'bg-red-500/15 text-red-400 border-red-500/20' },
  medium:   { label: 'Medium',   color: '#f59e0b', bgClass: 'bg-amber-500/15 text-amber-400 border-amber-500/20' },
  low:      { label: 'Low',      color: '#3b82f6', bgClass: 'bg-blue-500/15 text-blue-400 border-blue-500/20' },
  info:     { label: 'Info',     color: '#6b7280', bgClass: 'bg-slate-500/15 text-slate-400 border-slate-500/20' },
};

export const ISSUE_TYPE_CONFIG: Record<IssueType, { label: string }> = {
  data_quality: { label: 'Data Quality' },
  validation: { label: 'Validation' },
  transformation: { label: 'Transformation' },
  business_rule: { label: 'Business Rule' },
  technical: { label: 'Technical' },
  configuration: { label: 'Configuration' },
  mapping: { label: 'Mapping' },
  reconciliation: { label: 'Reconciliation' },
  other: { label: 'Other' },
};

export interface IssueCreate {
  project_id: string;
  wave_id?: string | null;
  dataset_id?: string | null;
  rule_id?: string | null;
  batch_id?: string | null;
  parent_issue_id?: string | null;
  title: string;
  description: string;
  issue_type: IssueType;
  category?: string | null;
  severity: IssueSeverity;
  priority?: number;
  assigned_to?: string | null;
  affected_records?: number;
  affected_fields?: string[];
  affected_data?: Record<string, unknown> | null;
  sample_data?: Record<string, unknown> | null;
  tags?: string[];
  metadata?: Record<string, unknown>;
  raised_by: string;
  source?: IssueSource;
  is_auto_generated?: boolean;
  status?: IssueStatus;
}

export interface IssueResponse {
  id: string;
  issue_number: string;
  project_id: string;
  wave_id?: string | null;
  dataset_id?: string | null;
  rule_id?: string | null;
  batch_id?: string | null;
  parent_issue_id?: string | null;
  title: string;
  description: string;
  issue_type: IssueType;
  category?: string | null;
  severity: IssueSeverity;
  priority: number;
  assigned_to?: string | null;
  affected_records: number;
  affected_fields: string[];
  affected_data?: Record<string, unknown> | null;
  sample_data?: Record<string, unknown> | null;
  tags: string[];
  metadata?: Record<string, unknown>;
  status: IssueStatus;
  source: IssueSource;
  is_auto_generated: boolean;
  raised_by: string;
  raised_at: string;
  resolved_at?: string | null;
  resolved_by?: string | null;
  resolution_notes?: string | null;
  created_at: string;
  created_by: string;
  updated_at: string;
  updated_by?: string | null;
  // Denormalized names
  project_name?: string | null;
  wave_name?: string | null;
  dataset_name?: string | null;
  rule_name?: string | null;
  batch_name?: string | null;
  // Counters
  comment_count: number;
  sub_issue_count: number;
  linked_decision_count: number;
}

export interface IssueUpdate {
  title?: string | null;
  description?: string | null;
  issue_type?: IssueType | null;
  category?: string | null;
  severity?: IssueSeverity | null;
  priority?: number | null;
  status?: IssueStatus | null;
  assigned_to?: string | null;
  affected_records?: number | null;
  affected_fields?: string[] | null;
  tags?: string[] | null;
  metadata?: Record<string, unknown> | null;
  updated_by?: string;
}

export interface IssueStatistics {
  total_issues: number;
  by_status: Record<string, number>;
  by_severity: Record<string, number>;
  by_type: Record<string, number>;
  by_source: Record<string, number>;
  open_issues: number;
  auto_generated_issues: number;
  manual_issues: number;
  resolved_issues: number;
  average_resolution_time_hours?: number | null;
  critical_open: number;
  high_open: number;
}

// ─── Issue List Params ───────────────────────────────────────────────────────

export interface IssueListParams {
  project_id?: string;
  wave_id?: string;
  dataset_id?: string;
  issue_type?: string;
  severity?: string;
  status?: string;
  source?: string;
  assigned_to?: string;
  is_auto_generated?: boolean;
  raised_by?: string;
  search?: string;
  page?: number;
  page_size?: number;
}

// ─── Issue Comments ──────────────────────────────────────────────────────────

export interface CommentCreate {
  comment: string;
  comment_type?: CommentType;
  parent_comment_id?: string | null;
  mentions?: string[];
  attachments?: Record<string, string>[];
  metadata?: Record<string, unknown>;
}

export interface CommentResponse {
  id: string;
  issue_id: string;
  comment: string;
  comment_type: CommentType;
  parent_comment_id?: string | null;
  mentions: string[];
  attachments: Record<string, string>[];
  metadata?: Record<string, unknown>;
  commented_by: string;
  created_at: string;
  updated_at: string;
}

// Alternate comment interfaces (used by GovernancePage quick-add)
export interface IssueCommentCreate {
  content: string;
  author: string;
  is_internal?: boolean;
}

export interface IssueCommentResponse {
  id: string;
  issue_id: string;
  content: string;
  author: string;
  is_internal: boolean;
  created_at: string;
  updated_at: string;
}

// ─── Issue History ───────────────────────────────────────────────────────────

export interface HistoryEntry {
  id: string;
  issue_id: string;
  field_changed: string;
  old_value?: string | null;
  new_value?: string | null;
  changed_by: string;
  changed_at: string;
  change_type: string;
}

export interface IssueHistoryResponse {
  id: string;
  issue_id: string;
  field_name: string;
  old_value?: string | null;
  new_value?: string | null;
  changed_by: string;
  change_type: string;
  changed_at: string;
}

// ─── Bulk Operations ─────────────────────────────────────────────────────────

export interface BulkStatusUpdate {
  issue_ids: string[];
  new_status: IssueStatus;
  comment?: string | null;
  updated_by: string;
}

export interface BulkAssignment {
  issue_ids: string[];
  assigned_to: string;
  comment?: string | null;
  updated_by: string;
}

export interface BulkOperationResult {
  issue_id: string;
  success: boolean;
  error?: string;
}

// ─── Project ERP System (multi-target junction) ──────────────────────────────

export interface ProjectERPSystemResponse {
  id: string;
  project_id: string;
  erp_system_id: string;
  is_primary: boolean;
  notes?: string | null;
  created_at: string;
  created_by?: string | null;
  system_code?: string | null;
  system_name?: string | null;
  vendor?: string | null;
}

export interface ProjectERPSystemCreate {
  erp_system_id: string;
  is_primary?: boolean;
  notes?: string | null;
}

// ─── ERP System (for Target System dropdown) ────────────────────────────────

export interface ERPSystemResponse {
  id: string;
  system_code: string;
  system_name: string;
  vendor: string;
  version?: string | null;
  description?: string | null;
  supports_fbdi: boolean;
  supports_rest_api: boolean;
  supports_soap_api: boolean;
  is_active: boolean;
  is_supported: boolean;
  documentation_url?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  updated_at?: string | null;
}

// ─── Project ────────────────────────────────────────────────────────────────

export interface ProjectCreate {
  project_code: string;
  project_name: string;
  client_name?: string | null;
  description?: string | null;
  target_system?: string | null;
  go_live_date?: string | null;
  metadata_?: Record<string, unknown> | null;
  status?: ProjectStatus | null;
}

export interface ProjectUpdate {
  project_name?: string | null;
  client_name?: string | null;
  description?: string | null;
  target_system?: string | null;
  go_live_date?: string | null;
  status?: ProjectStatus | null;
  completion_notes?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export interface ProjectResponse {
  id: string;
  project_code: string;
  project_name: string;
  client_name?: string | null;
  description?: string | null;
  target_system?: string | null;
  go_live_date?: string | null;
  metadata_?: Record<string, unknown> | null;
  status: ProjectStatus;
  completion_notes?: string | null;
  wave_count?: number | null;
  opco_count?: number | null;
  batch_count?: number | null;
  dataset_count?: number | null;
  erp_systems?: ProjectERPSystemResponse[];
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  updated_by?: string | null;
}

// ─── Wave ───────────────────────────────────────────────────────────────────

export interface WaveCreate {
  wave_code: string;
  wave_name: string;
  wave_number: number;
  description?: string | null;
  planned_start_date?: string | null;
  planned_end_date?: string | null;
  metadata_?: Record<string, unknown> | null;
  project_id: string;
  status?: WaveStatus | null;
}

export interface WaveUpdate {
  wave_name?: string | null;
  wave_number?: number | null;
  description?: string | null;
  planned_start_date?: string | null;
  planned_end_date?: string | null;
  status?: WaveStatus | null;
  metadata_?: Record<string, unknown> | null;
}

export interface WaveResponse {
  id: string;
  wave_code: string;
  wave_name: string;
  wave_number: number;
  description?: string | null;
  planned_start_date?: string | null;
  planned_end_date?: string | null;
  metadata_?: Record<string, unknown> | null;
  project_id: string;
  status: WaveStatus;
  batch_count?: number | null;
  actual_start_date?: string | null;
  actual_end_date?: string | null;
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  updated_by?: string | null;
  project_name?: string | null;
}

// ─── Batch ──────────────────────────────────────────────────────────────────

export interface BatchCreate {
  batch_name: string;
  received_date?: string | null;
  project_id: string;
  source_system?: string | null;
  extract_date?: string | null;
  uploader_user_id?: string | null;
  notes?: string | null;
  metadata_?: Record<string, unknown> | null;
  wave_id?: string | null;
  operating_company_id?: string | null;
  status?: BatchStatus | null;
}

export interface BatchUpdate {
  batch_name?: string | null;
  source_system?: string | null;
  extract_date?: string | null;
  notes?: string | null;
  wave_id?: string | null;
  operating_company_id?: string | null;
  status?: BatchStatus | null;
  metadata_?: Record<string, unknown> | null;
}

export interface BatchResponse {
  id: string;
  batch_name: string;
  received_date?: string | null;
  source_system?: string | null;
  extract_date?: string | null;
  uploader_user_id?: string | null;
  notes?: string | null;
  metadata_?: Record<string, unknown> | null;
  project_id: string;
  wave_id?: string | null;
  operating_company_id?: string | null;
  status: BatchStatus;
  file_count: number;
  total_record_count: number;
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  updated_by?: string | null;
  project_name?: string | null;
  wave_name?: string | null;
  opco_name?: string | null;
}

// ─── Operating Company ──────────────────────────────────────────────────────

export interface OperatingCompanyCreate {
  opco_code: string;
  opco_name: string;
  project_id: string;
  short_name?: string | null;
  legal_entity_name?: string | null;
  country?: string | null;
  region?: string | null;
  currency?: string | null;
  business_unit?: string | null;
  ledger_name?: string | null;
  is_active?: boolean | null;
  metadata_?: Record<string, unknown> | null;
  parent_opco_id?: string | null;
  level?: number | null;
}

export interface OperatingCompanyUpdate {
  opco_name?: string | null;
  short_name?: string | null;
  legal_entity_name?: string | null;
  country?: string | null;
  region?: string | null;
  currency?: string | null;
  business_unit?: string | null;
  ledger_name?: string | null;
  is_active?: boolean | null;
  metadata_?: Record<string, unknown> | null;
  parent_opco_id?: string | null;
  level?: number | null;
}

export interface OperatingCompanyResponse {
  id: string;
  opco_code: string;
  opco_name: string;
  short_name?: string | null;
  legal_entity_name?: string | null;
  country?: string | null;
  region?: string | null;
  currency?: string | null;
  business_unit?: string | null;
  ledger_name?: string | null;
  is_active?: boolean | null;
  metadata_?: Record<string, unknown> | null;
  project_id: string;
  parent_opco_id?: string | null;
  level: number;
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  updated_by?: string | null;
  child_count?: number | null;
  dataset_count?: number | null;
}

// Simplified tree node for hierarchy display
export interface OperatingCompanyTree {
  id: string;
  opco_code: string;
  opco_name: string;
  country?: string | null;
  level: number;
  is_active: boolean;
  children?: OperatingCompanyTree[];
}

// ─── Dataset ────────────────────────────────────────────────────────────────

export interface DatasetCreate {
  dataset_code: string;
  dataset_name: string;
  project_id: string;
  domain?: string | null;
  entity_type?: string | null;
  description?: string | null;
  metadata_?: Record<string, unknown> | null;
  operating_company_id?: string | null;
  erp_system_id?: string | null;
  erp_module_id?: string | null;
  entity_type_id?: string | null;
  parent_dataset_id?: string | null;
}

export interface DatasetUpdate {
  dataset_name?: string | null;
  domain?: string | null;
  entity_type?: string | null;
  description?: string | null;
  metadata_?: Record<string, unknown> | null;
  operating_company_id?: string | null;
  erp_system_id?: string | null;
  erp_module_id?: string | null;
  entity_type_id?: string | null;
  parent_dataset_id?: string | null;
}

export interface DatasetResponse {
  id: string;
  dataset_code: string;
  dataset_name: string;
  domain?: string | null;
  entity_type?: string | null;
  description?: string | null;
  metadata_?: Record<string, unknown> | null;
  project_id: string;
  operating_company_id?: string | null;
  erp_system_id?: string | null;
  erp_module_id?: string | null;
  entity_type_id?: string | null;
  parent_dataset_id?: string | null;
  is_active: boolean;
  version_count?: number | null;
  active_version_id?: string | null;
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  updated_by?: string | null;
  project_name?: string | null;
  opco_name?: string | null;
  entity_type_name?: string | null;
  erp_module_name?: string | null;
}

// ─── Dataset Version ────────────────────────────────────────────────────────

export interface DatasetVersionCreate {
  dataset_id: string;
  notes?: string | null;
  parent_version_id?: string | null;
  metadata_?: Record<string, unknown> | null;
}

export interface DatasetVersionUpdate {
  notes?: string | null;
  status?: VersionStatus | null;
  metadata_?: Record<string, unknown> | null;
}

export interface DatasetVersionResponse {
  id: string;
  dataset_id: string;
  version_number: number;
  status: VersionStatus;
  notes?: string | null;
  parent_version_id?: string | null;
  is_locked: boolean;
  locked_at?: string | null;
  locked_by?: string | null;
  metadata_?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  updated_by?: string | null;
  dataset_name?: string | null;
  batch_name?: string | null;
  file_name?: string | null;
  parent_version_number?: number | null;
  column_schema_count?: number | null;
}

// ─── Paginated List Response (generic wrapper) ──────────────────────────────

export interface PaginatedProjectResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
}

// ─── Query Params ───────────────────────────────────────────────────────────
// Index signature allows these to be passed to qs() helper

export interface ProjectListParams {
  [key: string]: string | number | boolean | undefined;
  skip?: number;
  limit?: number;
  search?: string;
  status?: string;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

export interface WaveListParams extends ProjectListParams {
  project_id?: string;
}

export interface BatchListParams extends ProjectListParams {
  project_id?: string;
  wave_id?: string;
  operating_company_id?: string;
}

export interface OpCoListParams extends ProjectListParams {
  project_id?: string;
}

export interface DatasetListParams extends ProjectListParams {
  project_id?: string;
  operating_company_id?: string;
}

export interface DatasetVersionListParams extends ProjectListParams {
  dataset_id?: string;
}

// ─── Entity Type ─────────────────────────────────────────────────────────────

export interface EntityTypeResponse {
  id: string;
  entity_code: string;
  entity_name: string;
  category?: string | null;
  domain?: string | null;
  level: number;
  is_standalone: boolean;
  description?: string | null;
  erp_object_name?: string | null;
  fbdi_template_name?: string | null;
  api_endpoint?: string | null;
  expected_row_count_range?: string | null;
  is_active: boolean;
  is_system_defined: boolean;
  erp_module_id?: string | null;
  parent_entity_type_id?: string | null;
  erp_module_name?: string | null;
  parent_entity_name?: string | null;
  child_count?: number | null;
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  updated_by?: string | null;
}

export interface EntityTypeTreeNode {
  id: string;
  entity_code: string;
  entity_name: string;
  category?: string | null;
  domain?: string | null;
  level: number;
  is_active: boolean;
  children?: EntityTypeTreeNode[];
}

export interface EntityTypeListParams extends ProjectListParams {
  erp_module_id?: string;
  category?: string;
  domain?: string;
  level?: number;
}

// ─── File Catalog ────────────────────────────────────────────────────────────

export type FileStatus = 'pending' | 'uploading' | 'uploaded' | 'processing' | 'completed' | 'failed' | 'archived';

export const FILE_STATUS_CONFIG: Record<FileStatus, { label: string; color: string }> = {
  pending: { label: 'Pending', color: '#9e9e9e' },
  uploading: { label: 'Uploading', color: '#2196f3' },
  uploaded: { label: 'Uploaded', color: '#03a9f4' },
  processing: { label: 'Processing', color: '#ff9800' },
  completed: { label: 'Completed', color: '#4caf50' },
  failed: { label: 'Failed', color: '#f44336' },
  archived: { label: 'Archived', color: '#607d8b' },
};

export interface FileCatalogResponse {
  file_id: string;
  original_filename: string;
  display_name?: string | null;
  file_size?: number | null;
  mime_type?: string | null;
  file_extension?: string | null;
  file_purpose?: string | null;
  file_category?: string | null;
  status: FileStatus;
  processing_status?: string | null;
  validation_status?: string | null;
  row_count?: number | null;
  column_count?: number | null;
  project_id?: string | null;
  wave_id?: string | null;
  batch_id?: string | null;
  operating_company_id?: string | null;
  entity_type_id?: string | null;
  erp_module_id?: string | null;
  created_at: string;
  updated_at: string;
  created_by?: string | null;
  project_name?: string | null;
  wave_name?: string | null;
  batch_name?: string | null;
  opco_name?: string | null;
  entity_type_name?: string | null;
}

export interface FileListParams extends ProjectListParams {
  project_id?: string;
  wave_id?: string;
  batch_id?: string;
  operating_company_id?: string;
  entity_type_id?: string;
  status?: string;
}

// ─── Oracle Fusion — Classified Field & Response Capture Types ───────────────

export interface ClassifiedField {
  name: string;
  type: string;
  required: boolean;
  insertable: boolean;
  updatable: boolean;
  readOnly: boolean;
  max_length?: number | null;
  title: string;
  description: string;
}

export interface CaptureFieldConfig {
  response_path: string;
  column_name: string;
  data_type: string;
  is_key: boolean;
}

export interface GetEnrichmentConfig {
  enabled: boolean;
  id_field?: string | null;
  additional_fields: CaptureFieldConfig[];
}

export interface ResponseCaptureConfig {
  capture_from_post: CaptureFieldConfig[];
  enrich_via_get?: GetEnrichmentConfig | null;
  reference_table_name?: string | null;
  key_column?: string | null;
  source_record_link_column: string;
}

export interface ResponseCaptureSuggestResponse {
  endpoint_code: string;
  endpoint_id: string;
  suggested_config: ResponseCaptureConfig;
  post_response_fields: Record<string, unknown>[];
  get_only_fields: Record<string, unknown>[];
  writable_field_count: number;
  read_only_field_count: number;
}

// ─── Oracle Fusion Endpoints ─────────────────────────────────────────────────

export interface OracleFusionEndpointResponse {
  id: string;
  endpoint_code: string;
  endpoint_name: string;
  description?: string | null;
  protocol: string;
  // Project + entity scope
  project_id?: string | null;
  erp_system_id?: string | null;
  erp_module_id?: string | null;
  entity_type_id?: string | null;
  entity_sub_type_id?: string | null;
  // REST configuration
  rest_endpoint_url?: string | null;
  rest_method?: string | null;
  rest_parent_endpoint_id?: string | null;
  rest_parent_id_field?: string | null;
  // SOAP configuration
  soap_service_url?: string | null;
  soap_operation?: string | null;
  soap_namespace?: string | null;
  // Data source
  clientdata_table_name: string;
  clientdata_schema_name?: string | null;
  // Field mappings
  field_mapping_version?: string | null;
  field_mappings: Record<string, unknown>;
  reference_data_joins?: Record<string, unknown> | null;
  // Load configuration
  batch_size?: number | null;
  max_parallel_threads?: number | null;
  retry_count?: number | null;
  retry_delay_seconds?: number | null;
  timeout_seconds?: number | null;
  // Response capture configuration
  response_capture_config?: ResponseCaptureConfig | null;
  // Dependencies
  depends_on_endpoint_id?: string | null;
  dependency_type?: string | null;
  // Load sequence
  load_sequence?: number | null;
  // Status
  is_active: boolean;
  is_test_mode: boolean;
  // Legacy/computed (kept for backward compat)
  base_url?: string | null;
  resource_path?: string | null;
  http_method?: string | null;
  // Audit
  created_at: string;
  updated_at: string;
  created_by?: string | null;
}

// ─── Oracle Fusion Schema (extracted endpoint contract) ───────────────────

export interface OracleFusionSchemaResponse {
  id: string;
  endpoint_code: string;
  endpoint_url: string;
  protocol: string;
  oracle_environment?: string | null;
  oracle_pod_url?: string | null;
  extraction_method?: string | null;
  raw_schema: Record<string, unknown>;
  fields: Record<string, unknown>;
  required_fields?: Record<string, unknown> | null;
  optional_fields?: Record<string, unknown> | null;
  nested_structures?: Record<string, unknown> | null;
  // Phase 1: Classified field subsets
  writable_fields?: ClassifiedField[] | null;
  updatable_fields?: ClassifiedField[] | null;
  read_only_fields?: ClassifiedField[] | null;
  sample_request_payload?: Record<string, unknown> | null;
  sample_response_payload?: Record<string, unknown> | null;
  schema_version?: string | null;
  extraction_timestamp: string;
  extraction_success: boolean;
  extraction_error?: string | null;
  is_latest: boolean;
  created_at: string;
  updated_at: string;
}

// ─── Oracle Fusion Endpoint Create/Update ────────────────────────────────────

export interface OracleFusionEndpointCreate {
  endpoint_code: string;
  endpoint_name: string;
  description?: string | null;
  project_id?: string | null;
  erp_system_id?: string | null;
  erp_module_id?: string | null;
  entity_type_id?: string | null;
  entity_sub_type_id?: string | null;
  protocol: 'REST' | 'SOAP';
  // REST configuration
  rest_endpoint_url?: string | null;
  rest_method?: string | null;
  rest_parent_endpoint_id?: string | null;
  rest_parent_id_field?: string | null;
  // SOAP configuration
  soap_service_url?: string | null;
  soap_operation?: string | null;
  soap_namespace?: string | null;
  // Data source
  clientdata_table_name: string;
  clientdata_schema_name?: string;
  // Field mappings
  field_mapping_version?: string;
  field_mappings: Record<string, unknown>;
  reference_data_joins?: Record<string, unknown> | null;
  // Load configuration
  batch_size?: number;
  max_parallel_threads?: number;
  retry_count?: number;
  retry_delay_seconds?: number;
  timeout_seconds?: number;
  // Response capture configuration
  response_capture_config?: ResponseCaptureConfig | null;
  // Dependencies
  depends_on_endpoint_id?: string | null;
  dependency_type?: string | null;
  dependency_field_mapping?: Record<string, unknown> | null;
  // Load sequence
  load_sequence?: number | null;
  // Status
  is_active?: boolean;
  is_test_mode?: boolean;
}

export type OracleFusionEndpointUpdate = Partial<OracleFusionEndpointCreate>;

// ─── Oracle API Configs (Credentials) ────────────────────────────────────────

export type OracleEnvironment = string;
export type OracleAuthType = 'OAUTH' | 'BASIC' | 'TOKEN';
export type OracleEntityType = 'SUPPLIER' | 'CUSTOMER' | 'ITEM' | 'INVOICE' | 'PURCHASE_ORDER' | 'SALES_ORDER' | 'PAYMENT' | 'RECEIPT' | 'JOURNAL';

export interface OracleAPIConfigCreate {
  config_name: string;
  project_id?: string | null;
  oracle_cloud_version: string;
  rest_api_version?: string | null;
  instance_url: string;
  environment: OracleEnvironment;
  pod_name?: string | null;
  auth_type: OracleAuthType;
  auth_url?: string | null;
  client_id?: string | null;
  client_secret?: string | null;
  username?: string | null;
  password?: string | null;
  scope?: string | null;
  token_expiry_seconds?: number | null;
  entity_type?: OracleEntityType | null;
  sub_entity_type?: string | null;
  api_base_path?: string | null;
  api_version_path?: string | null;
  api_entity_path?: string | null;
  http_method?: string | null;
  content_type?: string | null;
  accept_header?: string | null;
  supports_batch?: boolean | null;
  max_batch_size?: number | null;
  supports_pagination?: boolean | null;
  page_size?: number | null;
  max_retries?: number | null;
  retry_delay_seconds?: number | null;
  timeout_seconds?: number | null;
}

export type OracleAPIConfigUpdate = Partial<OracleAPIConfigCreate> & { is_active?: boolean };

export interface OracleAPIConfigResponse {
  id: string;
  config_name: string;
  project_id?: string | null;
  // Oracle versioning
  oracle_cloud_version: string;
  rest_api_version?: string | null;
  // Instance
  instance_url: string;
  environment: string;
  pod_name?: string | null;
  // Auth
  auth_type: string;
  auth_url?: string | null;
  client_id?: string | null;
  username?: string | null;
  scope?: string | null;
  token_expiry_seconds?: number | null;
  // Entity & API
  entity_type?: string | null;
  sub_entity_type?: string | null;
  api_base_path?: string | null;
  api_version_path?: string | null;
  api_entity_path?: string | null;
  http_method?: string | null;
  content_type?: string | null;
  accept_header?: string | null;
  // Batch & pagination
  supports_batch?: boolean | null;
  max_batch_size?: number | null;
  supports_pagination?: boolean | null;
  page_size?: number | null;
  // Error handling
  max_retries?: number | null;
  retry_delay_seconds?: number | null;
  timeout_seconds?: number | null;
  // Computed
  full_api_url?: string | null;
  // Test status
  last_tested_at?: string | null;
  last_test_status?: string | null;
  last_test_message?: string | null;
  // Audit
  is_active: boolean;
  created_at: string;
  created_by?: string | null;
  updated_at: string;
  updated_by?: string | null;
}

export interface OracleAPIConfigListResponse {
  configs: OracleAPIConfigResponse[];
  total: number;
  skip: number;
  limit: number;
}

export interface TestConnectionResponse {
  success: boolean;
  message: string;
  response_time_ms?: number | null;
  details?: Record<string, unknown> | null;
}

// ─── Endpoint Summary (Project Settings → Connections) ───────────────────────

export interface EndpointEntitySummary {
  entity_type_id: string;
  entity_name: string;
  entity_code: string;
  level: number;
  endpoint_count: number;
  endpoints: OracleFusionEndpointResponse[];
  sub_entities: EndpointEntitySummary[];
}

export interface EndpointModuleSummary {
  module_id: string;
  module_name: string;
  module_code: string;
  total_endpoints: number;
  entities: EndpointEntitySummary[];
}

export interface EndpointSummaryResponse {
  project_id: string;
  erp_system: { id: string; name: string; system_code: string } | null;
  modules: EndpointModuleSummary[];
  total_endpoints: number;
}

// ─── Project Rules ───────────────────────────────────────────────────────────

export interface ProjectRuleResponse {
  id: string;
  project_id: string;
  rule_id: string;
  execution_order?: number | null;
  is_mandatory: boolean;
  is_active: boolean;
  configuration?: Record<string, unknown> | null;
  added_by?: string | null;
  created_at: string;
  updated_at: string;
  // Expanded rule info (from join)
  rule_name?: string | null;
  rule_code?: string | null;
  rule_description?: string | null;
  rule_category?: string | null;
  rule_scope?: string | null;
}

export interface ProjectRuleCreate {
  project_id: string;
  rule_id: string;
  execution_order?: number | null;
  is_mandatory?: boolean;
  configuration?: Record<string, unknown> | null;
}

export interface BulkProjectRuleCreate {
  project_id: string;
  rule_ids: string[];
  is_mandatory?: boolean;
  start_order?: number;
  added_by?: string;
}

// ─── Mapping Approval Rules ──────────────────────────────────────────────────

export interface MappingApprovalRuleResponse {
  id: string;
  rule_name: string;
  rule_code: string;
  description?: string | null;
  category?: string | null;
  is_active: boolean;
  is_global: boolean;
  project_id?: string | null;
  created_at: string;
  updated_at: string;
}

// ─── Role Assignments ────────────────────────────────────────────────────────

export interface RoleAssignmentResponse {
  id: string;
  user_id: string;
  role_id: string;
  project_id?: string | null;
  wave_id?: string | null;
  is_active: boolean;
  valid_from?: string | null;
  valid_until?: string | null;
  created_at: string;
  // Expanded
  username?: string | null;
  full_name?: string | null;
  role_name?: string | null;
  role_code?: string | null;
}

// ─── System Settings ─────────────────────────────────────────────────────────

export interface SystemSettingResponse {
  id: string;
  setting_key: string;
  setting_value: string;
  category: string;
  value_type: string;
  display_name?: string | null;
  description?: string | null;
  is_secret: boolean;
  is_editable: boolean;
  display_order?: number | null;
  validation_regex?: string | null;
  select_options?: string | null;
  created_at: string;
  updated_at: string;
}

export interface CategorySettingsResponse {
  category: string;
  settings: SystemSettingResponse[];
  total: number;
}

export interface SettingsCategoryInfo {
  category: string;
  count: number;
}

export interface BulkSettingUpdate {
  settings: Record<string, string>;
}

// ─── Schema Extraction (Oracle Fusion) ───────────────────────────────────────

export interface SchemaExtractionRequest {
  endpoint_url: string;
  protocol: string;
  endpoint_code: string;
  project_id?: string | null;
  oracle_environment?: string | null;
  oracle_pod_url?: string | null;
}

export interface SchemaExtractionResponse {
  schema_id?: string | null;
  endpoint_code: string;
  status: string;
  message: string;
  extraction_success: boolean;
  extraction_error?: string | null;
  celery_task_id?: string | null;
  fields_count?: number | null;
  required_fields_count?: number | null;
  optional_fields_count?: number | null;
}

// ─── Oracle Data Fetch ────────────────────────────────────────────────────────

export interface OracleDataFetchRequest {
  endpoint_url: string;
  endpoint_code: string;
  project_id?: string | null;
  oracle_environment?: string | null;
  oracle_pod_url?: string | null;
  limit?: number;
  offset?: number;
  only_count?: boolean;
}

export interface OracleDataFetchResponse {
  endpoint_code: string;
  total_results?: number | null;
  count?: number | null;
  has_more?: boolean | null;
  items: Record<string, unknown>[];
  fetched_at?: string | null;
  error?: string | null;
}

// ─── Load Table Generation (Client Data DB) ──────────────────────────────────

export interface GenerateLoadTableRequest {
  endpoint_id: string;
  project_id: string;
  table_name_override?: string | null;
  include_standard_columns?: boolean;
}

export interface GenerateLoadTableResponse {
  success: boolean;
  load_table_id?: string | null;
  table_name?: string | null;
  schema_name?: string | null;
  column_count: number;
  required_column_count?: number;
  generated_ddl?: string | null;
  row_count?: number;
  version?: string | null;
  error_message?: string | null;
}

export interface LoadTablePreviewResponse {
  success: boolean;
  table_name: string;
  ddl: string;
  indexes: string[];
  column_count: number;
  error_message?: string | null;
}

export interface LoadTableDefinitionResponse {
  id: string;
  endpoint_id?: string | null;
  project_id?: string | null;
  table_name: string;
  schema_name: string;
  columns: Record<string, unknown>;
  column_count: number;
  is_active: boolean;
  created_by?: string | null;
  created_at: string;
  updated_at: string;
}

// ─── Reference Table Definitions ──────────────────────────────────────────────

export interface ReferenceTableDefinitionResponse {
  id: string;
  table_name: string;
  display_name?: string | null;
  description?: string | null;
  source_object_name?: string | null;
  oracle_api_config_id?: string | null;
  config_id?: string | null;
  project_id?: string | null;
  reference_type: string;
  extraction_query?: string | null;
  extraction_filters?: Record<string, unknown> | null;
  extraction_fields?: string[] | null;
  column_definitions?: Record<string, unknown>[] | null;
  key_columns?: string[] | null;
  column_count: number;
  row_count: number;
  extraction_status: string;
  extraction_error?: string | null;
  last_extracted_at?: string | null;
  table_version: string;
  is_active: boolean;
  is_system?: boolean;
  created_by?: string | null;
  created_at: string;
  updated_at?: string | null;
}

export interface ReferenceTableDataResponse {
  success: boolean;
  table_name?: string | null;
  rows?: Record<string, unknown>[] | null;
  row_count?: number | null;
  total_rows?: number | null;
  columns?: string[] | null;
  error_message?: string | null;
}

export interface PromoteToReferenceRequest {
  endpoint_code: string;
  endpoint_url: string;
  project_id?: string | null;
  oracle_environment?: string | null;
  oracle_pod_url?: string | null;
  table_name_override?: string | null;
  display_name?: string | null;
  description?: string | null;
  items: Record<string, unknown>[];
  column_names: string[];
}

export interface PromoteToReferenceResponse {
  success: boolean;
  reference_table_id?: string | null;
  table_name: string;
  row_count: number;
  column_count: number;
  error_message?: string | null;
}

// ─── Oracle Data Viewer State (cross-page data passing) ─────────────────────

export interface OracleDataViewerState {
  endpoint: OracleFusionEndpointResponse & {
    _projectName?: string;
    _env?: string;
    _instanceUrl?: string;
    _resolvedUrl?: string;
    _moduleName?: string;
    _entityName?: string;
  };
  effectiveEnv?: string;
  /** Schema metadata for total record count hint in fetch confirmation */
  knownTotal?: number | null;
}
