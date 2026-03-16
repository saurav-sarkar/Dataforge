// ============================================================================
// DataForge AI — Governance Type Definitions
// Auto-derived from live_openapi_spec.json (Feb 2026)
// Covers: Issues, Comments, History, Decisions, Bulk Operations
// ============================================================================

// ─── Issue Enums ────────────────────────────────────────────────────────────

export type IssueType =
  | 'data_quality' | 'validation' | 'transformation' | 'business_rule'
  | 'technical' | 'configuration' | 'mapping' | 'reconciliation' | 'other';

export type IssueSeverity = 'critical' | 'high' | 'medium' | 'low' | 'info';

export type IssueStatus =
  | 'open' | 'in_progress' | 'pending_review' | 'resolved'
  | 'closed' | 'deferred' | 'reopened';

export type IssueSource =
  | 'manual' | 'auto_validation' | 'auto_rule' | 'auto_profiling'
  | 'auto_reconciliation' | 'api' | 'import';

export type CommentType =
  | 'comment' | 'resolution' | 'status_change' | 'assignment' | 'system';

// ─── Decision Enums ─────────────────────────────────────────────────────────

export type DecisionStatus =
  | 'draft' | 'pending_approval' | 'approved' | 'rejected'
  | 'implemented' | 'superseded';

export type DecisionType =
  | 'data_mapping' | 'business_rule' | 'validation_rule' | 'transformation_logic'
  | 'data_quality' | 'enrichment' | 'deduplication' | 'exception_handling'
  | 'technical' | 'project_deletion' | 'other';

export type DecisionImpact = 'critical' | 'high' | 'medium' | 'low';

// ─── Display Config ─────────────────────────────────────────────────────────

export const SEVERITY_CONFIG: Record<IssueSeverity, { label: string; color: string; bg: string }> = {
  critical: { label: 'Critical', color: 'text-red-400',    bg: 'bg-red-500/15 border-red-500/20' },
  high:     { label: 'High',     color: 'text-orange-400', bg: 'bg-orange-500/15 border-orange-500/20' },
  medium:   { label: 'Medium',   color: 'text-amber-400',  bg: 'bg-amber-500/15 border-amber-500/20' },
  low:      { label: 'Low',      color: 'text-blue-400',   bg: 'bg-blue-500/15 border-blue-500/20' },
  info:     { label: 'Info',     color: 'text-slate-400',  bg: 'bg-slate-500/15 border-slate-500/20' },
};

export const ISSUE_STATUS_CONFIG: Record<IssueStatus, { label: string; color: string; bg: string }> = {
  open:           { label: 'Open',           color: 'text-red-400',    bg: 'bg-red-500/15' },
  in_progress:    { label: 'In Progress',    color: 'text-cyan-400',   bg: 'bg-cyan-500/15' },
  pending_review: { label: 'Pending Review', color: 'text-amber-400',  bg: 'bg-amber-500/15' },
  resolved:       { label: 'Resolved',       color: 'text-emerald-400', bg: 'bg-emerald-500/15' },
  closed:         { label: 'Closed',         color: 'text-slate-400',  bg: 'bg-slate-500/15' },
  deferred:       { label: 'Deferred',       color: 'text-purple-400', bg: 'bg-purple-500/15' },
  reopened:       { label: 'Reopened',       color: 'text-rose-400',   bg: 'bg-rose-500/15' },
};

export const DECISION_STATUS_CONFIG: Record<DecisionStatus, { label: string; color: string; bg: string }> = {
  draft:            { label: 'Draft',            color: 'text-slate-400',   bg: 'bg-slate-500/15' },
  pending_approval: { label: 'Pending Approval', color: 'text-amber-400',   bg: 'bg-amber-500/15' },
  approved:         { label: 'Approved',         color: 'text-emerald-400', bg: 'bg-emerald-500/15' },
  rejected:         { label: 'Rejected',         color: 'text-red-400',     bg: 'bg-red-500/15' },
  implemented:      { label: 'Implemented',      color: 'text-blue-400',    bg: 'bg-blue-500/15' },
  superseded:       { label: 'Superseded',       color: 'text-purple-400',  bg: 'bg-purple-500/15' },
};

export const IMPACT_CONFIG: Record<DecisionImpact, { label: string; color: string; bg: string }> = {
  critical: { label: 'Critical', color: 'text-red-400',    bg: 'bg-red-500/15 border-red-500/20' },
  high:     { label: 'High',     color: 'text-orange-400', bg: 'bg-orange-500/15 border-orange-500/20' },
  medium:   { label: 'Medium',   color: 'text-amber-400',  bg: 'bg-amber-500/15 border-amber-500/20' },
  low:      { label: 'Low',      color: 'text-blue-400',   bg: 'bg-blue-500/15 border-blue-500/20' },
};

export const ISSUE_TYPE_CONFIG: Record<IssueType, { label: string; icon: string }> = {
  data_quality:    { label: 'Data Quality',    icon: '📊' },
  validation:      { label: 'Validation',      icon: '✅' },
  transformation:  { label: 'Transformation',  icon: '🔄' },
  business_rule:   { label: 'Business Rule',   icon: '📋' },
  technical:       { label: 'Technical',       icon: '⚙️' },
  configuration:   { label: 'Configuration',   icon: '🔧' },
  mapping:         { label: 'Mapping',         icon: '🗺️' },
  reconciliation:  { label: 'Reconciliation',  icon: '⚖️' },
  other:           { label: 'Other',           icon: '📌' },
};

// ─── Affected Data (fine-grained tracking) ──────────────────────────────────

export interface AffectedCell {
  column_name: string;
  original_value?: string | null;
  expected_value?: string | null;
  issue_description?: string | null;
}

export interface AffectedRow {
  row_index: number;
  row_identifier?: string | null;
  cells: AffectedCell[];
}

export interface AffectedData {
  table_name?: string | null;
  file_id?: string | null;
  total_affected_rows: number;
  sample_rows: AffectedRow[];
}

// ─── Issue Types ────────────────────────────────────────────────────────────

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
  affected_data?: AffectedData | null;
  validation_context?: Record<string, unknown>;
  evidence?: Record<string, unknown>;
  attachments?: Record<string, string>[];
  tags?: string[];
  due_date?: string | null;
  estimated_hours?: number | null;
  metadata?: Record<string, unknown>;
  raised_by: string;
  source?: IssueSource;
  is_auto_generated?: boolean;
  status?: IssueStatus;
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
  affected_data?: AffectedData | null;
  resolution?: string | null;
  resolved_by?: string | null;
  validation_context?: Record<string, unknown> | null;
  evidence?: Record<string, unknown> | null;
  attachments?: Record<string, string>[] | null;
  tags?: string[] | null;
  due_date?: string | null;
  estimated_hours?: number | null;
  actual_hours?: number | null;
  watchers?: string[] | null;
  metadata?: Record<string, unknown> | null;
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
  priority?: number;
  status: IssueStatus;
  source: IssueSource;
  is_auto_generated: boolean;
  assigned_to?: string | null;
  affected_records?: number;
  affected_fields?: string[];
  affected_data?: AffectedData | null;
  validation_context?: Record<string, unknown>;
  evidence?: Record<string, unknown>;
  attachments?: Record<string, string>[];
  tags?: string[];
  due_date?: string | null;
  estimated_hours?: number | null;
  actual_hours?: number | null;
  watchers?: string[];
  metadata?: Record<string, unknown>;
  raised_by: string;
  raised_at: string;
  resolution?: string | null;
  resolved_by?: string | null;
  resolved_at?: string | null;
  created_at: string;
  created_by: string;
  updated_at: string;
  updated_by?: string | null;
  // Joined names
  project_name?: string | null;
  wave_name?: string | null;
  dataset_name?: string | null;
  rule_name?: string | null;
  batch_name?: string | null;
  // Counts
  comment_count?: number;
  sub_issue_count?: number;
  linked_decision_count?: number;
}

export interface IssueListResponse {
  items: IssueResponse[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface IssueStatistics {
  total_issues: number;
  by_status?: Record<string, number>;
  by_severity?: Record<string, number>;
  by_type?: Record<string, number>;
  by_source?: Record<string, number>;
  open_issues: number;
  auto_generated_issues: number;
  manual_issues: number;
  resolved_issues: number;
  average_resolution_time_hours?: number | null;
  critical_open?: number;
  high_open?: number;
}

// ─── Comment Types ──────────────────────────────────────────────────────────

export interface CommentCreate {
  comment: string;
  comment_type?: CommentType;
  parent_comment_id?: string | null;
  mentions?: string[];
  attachments?: Record<string, string>[];
  metadata?: Record<string, unknown>;
}

export interface CommentUpdate {
  comment: string;
  attachments?: Record<string, string>[] | null;
}

export interface CommentResponse {
  id: string;
  issue_id: string;
  comment_type: CommentType;
  comment: string;
  commented_by: string;
  mentions: string[];
  attachments: Record<string, string>[];
  parent_comment_id?: string | null;
  old_status?: string | null;
  new_status?: string | null;
  created_at: string;
  updated_at: string;
  is_edited: boolean;
  reply_count?: number;
}

export interface CommentListResponse {
  items: CommentResponse[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

// ─── History Types ──────────────────────────────────────────────────────────

export interface HistoryResponse {
  id: string;
  issue_id: string;
  field_name: string;
  old_value?: string | null;
  new_value?: string | null;
  old_value_json?: Record<string, unknown> | null;
  new_value_json?: Record<string, unknown> | null;
  change_type: string;
  change_description?: string | null;
  changed_by: string;
  changed_at: string;
}

export interface HistoryListResponse {
  items: HistoryResponse[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

// ─── Bulk Operations ────────────────────────────────────────────────────────

export interface BulkStatusUpdate {
  issue_ids: string[];
  new_status: IssueStatus;
  comment?: string;
  updated_by: string;
}

export interface BulkAssignment {
  issue_ids: string[];
  assigned_to: string;
  comment?: string;
  updated_by: string;
}

// ─── Decision Types ─────────────────────────────────────────────────────────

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
  attachments?: Record<string, string>[];
  tags?: string[];
  metadata?: Record<string, unknown>;
  proposed_by: string;
  status?: DecisionStatus;
}

export interface DecisionUpdate {
  title?: string | null;
  description?: string | null;
  decision_type?: DecisionType | null;
  impact?: DecisionImpact | null;
  status?: DecisionStatus | null;
  rationale?: string | null;
  alternatives_considered?: string[] | null;
  requires_client_approval?: boolean | null;
  requires_technical_approval?: boolean | null;
  requires_business_approval?: boolean | null;
  evidence?: Record<string, unknown> | null;
  attachments?: Record<string, string>[] | null;
  tags?: string[] | null;
  metadata?: Record<string, unknown> | null;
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
  status: DecisionStatus;
  rationale?: string | null;
  alternatives_considered?: string[];
  requires_client_approval?: boolean;
  requires_technical_approval?: boolean;
  requires_business_approval?: boolean;
  evidence?: Record<string, unknown>;
  attachments?: Record<string, string>[];
  tags?: string[];
  metadata?: Record<string, unknown>;
  proposed_by: string;
  proposed_at: string;
  approved_by?: string | null;
  approved_at?: string | null;
  approval_notes?: string | null;
  client_approved_by?: string | null;
  client_approved_at?: string | null;
  client_approval_notes?: string | null;
  implemented_by?: string | null;
  implemented_at?: string | null;
  implementation_notes?: string | null;
  superseded_by_id?: string | null;
  supersedes_id?: string | null;
  created_at: string;
  created_by: string;
  updated_at: string;
  updated_by?: string | null;
  // Joined names
  project_name?: string | null;
  wave_name?: string | null;
  dataset_name?: string | null;
  issue_number?: string | null;
  issue_title?: string | null;
  comment_count?: number;
}

export interface DecisionListResponse {
  items: DecisionResponse[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface DecisionStatistics {
  total_decisions: number;
  by_status?: Record<string, number>;
  by_type?: Record<string, number>;
  by_impact?: Record<string, number>;
  pending_approval: number;
  approved_decisions: number;
  implemented_decisions: number;
  requiring_client_approval: number;
  average_approval_time_hours?: number | null;
}

export interface DecisionApproval {
  approved: boolean;
  approved_by: string;
  approval_notes?: string | null;
  approval_type?: string;
}

// ─── List Params ────────────────────────────────────────────────────────────

export interface IssueListParams {
  [key: string]: string | number | boolean | undefined;
  skip?: number;
  limit?: number;
  project_id?: string;
  wave_id?: string;
  dataset_id?: string;
  rule_id?: string;
  batch_id?: string;
  parent_issue_id?: string;
  issue_type?: string;
  category?: string;
  severity?: string;
  status?: string;
  source?: string;
  is_auto_generated?: boolean;
  raised_by?: string;
  assigned_to?: string;
  priority?: number;
  tags?: string;
}

export interface DecisionListParams {
  [key: string]: string | number | boolean | undefined;
  skip?: number;
  limit?: number;
  project_id?: string;
  wave_id?: string;
  dataset_id?: string;
  issue_id?: string;
  decision_type?: string;
  impact?: string;
  status?: string;
  proposed_by?: string;
  requires_client_approval?: boolean;
}

// ============================================================================
// TASK ENUMS & DISPLAY CONFIGS (Governance Tracker v2)
// ============================================================================

export type TaskStatus =
  | 'todo' | 'in_progress' | 'on_hold' | 'blocked'
  | 'in_review' | 'done' | 'cancelled';

export type TaskType =
  | 'data_mapping' | 'data_validation' | 'data_cleansing' | 'configuration'
  | 'testing' | 'documentation' | 'review' | 'approval' | 'deployment' | 'other';

export type GovernanceItemType = 'issue' | 'decision' | 'task';

export type LinkType =
  | 'related' | 'blocks' | 'caused_by' | 'implements'
  | 'derived_from' | 'duplicate' | 'transferred';

export type LabelCategory = 'priority' | 'status' | 'area' | 'workflow' | 'custom';

export const TASK_STATUS_CONFIG: Record<TaskStatus, { label: string; color: string; bg: string }> = {
  todo:        { label: 'To Do',       color: 'text-slate-400',   bg: 'bg-slate-500/15' },
  in_progress: { label: 'In Progress', color: 'text-cyan-400',    bg: 'bg-cyan-500/15' },
  on_hold:     { label: 'On Hold',     color: 'text-amber-400',   bg: 'bg-amber-500/15' },
  blocked:     { label: 'Blocked',     color: 'text-red-400',     bg: 'bg-red-500/15' },
  in_review:   { label: 'In Review',   color: 'text-purple-400',  bg: 'bg-purple-500/15' },
  done:        { label: 'Done',        color: 'text-emerald-400', bg: 'bg-emerald-500/15' },
  cancelled:   { label: 'Cancelled',   color: 'text-gray-400',    bg: 'bg-gray-500/15' },
};

export const TASK_TYPE_CONFIG: Record<TaskType, { label: string; icon: string }> = {
  data_mapping:    { label: 'Data Mapping',    icon: '🗺️' },
  data_validation: { label: 'Data Validation', icon: '✅' },
  data_cleansing:  { label: 'Data Cleansing',  icon: '🧹' },
  configuration:   { label: 'Configuration',   icon: '⚙️' },
  testing:         { label: 'Testing',         icon: '🧪' },
  documentation:   { label: 'Documentation',   icon: '📄' },
  review:          { label: 'Review',          icon: '👁️' },
  approval:        { label: 'Approval',        icon: '✍️' },
  deployment:      { label: 'Deployment',      icon: '🚀' },
  other:           { label: 'Other',           icon: '📌' },
};

export const LINK_TYPE_CONFIG: Record<LinkType, { label: string; color: string }> = {
  related:      { label: 'Related',      color: 'text-blue-400' },
  blocks:       { label: 'Blocks',       color: 'text-red-400' },
  caused_by:    { label: 'Caused By',    color: 'text-orange-400' },
  implements:   { label: 'Implements',   color: 'text-emerald-400' },
  derived_from: { label: 'Derived From', color: 'text-purple-400' },
  duplicate:    { label: 'Duplicate',    color: 'text-amber-400' },
  transferred:  { label: 'Transferred',  color: 'text-cyan-400' },
};

// ─── Task Types ────────────────────────────────────────────────────────────

export interface TaskCreate {
  project_id: string;
  wave_id?: string | null;
  parent_task_id?: string | null;
  operating_company_id?: string | null;
  erp_system_id?: string | null;
  erp_module_id?: string | null;
  entity_type_id?: string | null;
  sub_entity_type_id?: string | null;
  title: string;
  description: string;
  task_type: TaskType;
  priority?: number;
  assigned_to?: string | null;
  due_date?: string | null;
  estimated_hours?: number | null;
  tags?: string[];
  created_by: string;
}

export interface TaskUpdate {
  title?: string | null;
  description?: string | null;
  task_type?: TaskType | null;
  priority?: number | null;
  status?: TaskStatus | null;
  assigned_to?: string | null;
  due_date?: string | null;
  estimated_hours?: number | null;
  actual_hours?: number | null;
  completion_percentage?: number | null;
  tags?: string[] | null;
  watchers?: string[] | null;
  attachments?: Record<string, string>[] | null;
}

export interface TaskResponse {
  id: string;
  task_number: string;
  project_id: string;
  wave_id?: string | null;
  parent_task_id?: string | null;
  operating_company_id?: string | null;
  erp_system_id?: string | null;
  erp_module_id?: string | null;
  entity_type_id?: string | null;
  sub_entity_type_id?: string | null;
  title: string;
  description: string;
  task_type: TaskType;
  status: TaskStatus;
  priority: number;
  assigned_to?: string | null;
  due_date?: string | null;
  estimated_hours?: number | null;
  actual_hours?: number | null;
  completion_percentage: number;
  tags?: string[];
  watchers?: string[];
  attachments?: Record<string, string>[];
  created_by: string;
  created_at: string;
  updated_at: string;
  // Joined names
  project_name?: string | null;
  wave_name?: string | null;
  // Counts
  comment_count?: number;
  sub_task_count?: number;
  dependency_count?: number;
}

export interface TaskListResponse {
  items: TaskResponse[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface TaskStatistics {
  total_tasks: number;
  by_status?: Record<string, number>;
  by_type?: Record<string, number>;
  open_tasks: number;
  blocked_tasks: number;
  overdue_tasks: number;
  completed_tasks: number;
  average_completion_time_hours?: number | null;
}

export interface TaskListParams {
  [key: string]: string | number | boolean | undefined;
  skip?: number;
  limit?: number;
  project_id?: string;
  wave_id?: string;
  parent_task_id?: string;
  task_type?: string;
  status?: string;
  priority?: number;
  assigned_to?: string;
  operating_company_id?: string;
  erp_system_id?: string;
  erp_module_id?: string;
  entity_type_id?: string;
}

export interface TaskBulkStatusUpdate {
  task_ids: string[];
  new_status: TaskStatus;
  comment?: string;
  updated_by: string;
}

export interface TaskBulkAssignment {
  task_ids: string[];
  assigned_to: string;
  comment?: string;
  updated_by: string;
}

export interface TaskDependencyCreate {
  depends_on_task_id: string;
  dependency_type?: string;
  notes?: string;
  created_by: string;
}

export interface TaskDependencyResponse {
  id: string;
  task_id: string;
  depends_on_task_id: string;
  dependency_type: string;
  notes?: string | null;
  created_by: string;
  created_at: string;
}

// ─── Task Comment Types (reuse CommentCreate pattern) ──────────────────────

export interface TaskCommentCreate {
  comment: string;
  comment_type?: CommentType;
  parent_comment_id?: string | null;
  mentions?: string[];
}

export interface TaskCommentResponse {
  id: string;
  task_id: string;
  comment_type: CommentType;
  comment: string;
  commented_by: string;
  mentions: string[];
  parent_comment_id?: string | null;
  old_status?: string | null;
  new_status?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TaskCommentListResponse {
  items: TaskCommentResponse[];
  total: number;
}

// ─── Governance Labels ─────────────────────────────────────────────────────

export interface LabelCreate {
  project_id: string;
  name: string;
  color_hex: string;
  category?: LabelCategory;
  icon?: string | null;
  description?: string | null;
  sort_order?: number;
  created_by: string;
}

export interface LabelUpdate {
  name?: string | null;
  color_hex?: string | null;
  category?: LabelCategory | null;
  icon?: string | null;
  description?: string | null;
  is_active?: boolean | null;
  sort_order?: number | null;
}

export interface LabelResponse {
  id: string;
  project_id: string;
  name: string;
  color_hex: string;
  category: LabelCategory;
  icon?: string | null;
  description?: string | null;
  is_active: boolean;
  sort_order: number;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface LabelListResponse {
  items: LabelResponse[];
  total: number;
}

export interface ItemLabelAssign {
  item_type: GovernanceItemType;
  item_id: string;
  label_id: string;
  assigned_by: string;
}

// ─── Governance Links ──────────────────────────────────────────────────────

export interface LinkCreate {
  source_type: GovernanceItemType;
  source_id: string;
  target_type: GovernanceItemType;
  target_id: string;
  link_type: LinkType;
  notes?: string | null;
  created_by: string;
}

export interface LinkResponse {
  id: string;
  source_type: GovernanceItemType;
  source_id: string;
  target_type: GovernanceItemType;
  target_id: string;
  link_type: LinkType;
  notes?: string | null;
  created_by: string;
  created_at: string;
  source_title?: string | null;
  source_number?: string | null;
  target_title?: string | null;
  target_number?: string | null;
}

export interface LinkListResponse {
  items: LinkResponse[];
  total: number;
}

// ─── SLA Configuration ─────────────────────────────────────────────────────

export interface SLAConfigCreate {
  project_id: string;
  item_type: GovernanceItemType;
  severity?: string | null;
  priority?: number | null;
  response_time_hours?: number;
  resolution_time_hours?: number;
}

export interface SLAConfigUpdate {
  severity?: string | null;
  priority?: number | null;
  response_time_hours?: number | null;
  resolution_time_hours?: number | null;
  is_active?: boolean | null;
}

export interface SLAConfigResponse {
  id: string;
  project_id: string;
  item_type: GovernanceItemType;
  severity?: string | null;
  priority?: number | null;
  response_time_hours: number;
  resolution_time_hours: number;
  is_active: boolean;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface SLAConfigListResponse {
  items: SLAConfigResponse[];
  total: number;
}

export interface AgingItem {
  item_type: GovernanceItemType;
  item_id: string;
  item_number: string;
  title: string;
  status: string;
  priority: number;
  created_at: string;
  due_date?: string | null;
  age_hours: number;
  sla_response_hours?: number | null;
  sla_resolution_hours?: number | null;
  response_breached: boolean;
  resolution_breached: boolean;
}

export interface AgingReport {
  items: AgingItem[];
  total: number;
  total_breached: number;
}

// ============================================================================
// GOVERNANCE DASHBOARD (SESSION 7)
// ============================================================================

export interface CombinedStatistics {
  issues: IssueStatistics;
  decisions: DecisionStatistics;
  tasks: TaskStatistics;
  combined: {
    total_items: number;
    open_items: number;
    overdue_items: number;
    resolved_items: number;
    resolution_rate: number;
  };
}

export interface AgingSummary {
  buckets: Record<string, number>;
  by_type: Record<string, { total: number; breached: number }>;
  total_open: number;
  total_breached: number;
}

export interface AssigneeWorkload {
  assignee: string;
  issue_count: number;
  decision_count: number;
  task_count: number;
  overdue_count: number;
  total_estimated_hours: number;
  total_actual_hours: number;
}

export interface UnifiedSearchResult {
  item_type: GovernanceItemType;
  item_id: string;
  item_number: string;
  title: string;
  status: string;
  priority: number;
  assigned_to?: string | null;
  created_at?: string | null;
}

export interface UnifiedSearchResponse {
  items: UnifiedSearchResult[];
  total: number;
}

// ============================================================================
// SAVED FILTER TYPES (SESSION 9)
// ============================================================================

export interface SavedFilterCreate {
  project_id: string;
  user_id: string;
  filter_name: string;
  item_type: GovernanceItemType;
  filter_config: Record<string, unknown>;
  is_default?: boolean;
}

export interface SavedFilterUpdate {
  filter_name?: string;
  filter_config?: Record<string, unknown>;
  is_default?: boolean;
}

export interface SavedFilterResponse {
  id: string;
  project_id: string;
  user_id: string;
  filter_name: string;
  item_type: GovernanceItemType;
  filter_config: Record<string, unknown>;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface SavedFilterListResponse {
  items: SavedFilterResponse[];
  total: number;
}
