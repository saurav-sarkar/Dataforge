// ============================================================================
// DataForge AI — Governance React Query Hooks
// Provides: useIssues, useCreateIssue, useChangeIssueStatus, useAddComment,
//           useBulkAssign, useBulkStatus, useDecisions, useCreateDecision, etc.
// ============================================================================

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { issuesApi, decisionsApi, tasksApi, labelsApi, linksApi, slaApi, dashboardApi, savedFiltersApi } from '../lib/governance-api';
import type {
  IssueCreate, IssueUpdate, IssueResponse,
  CommentCreate, CommentUpdate, CommentResponse,
  BulkStatusUpdate, BulkAssignment,
  DecisionCreate, DecisionUpdate, DecisionResponse, DecisionApproval,
  IssueListParams, DecisionListParams, IssueStatus,
  // Governance Tracker v2
  TaskCreate, TaskUpdate, TaskResponse, TaskStatus,
  TaskListParams, TaskBulkStatusUpdate, TaskBulkAssignment,
  TaskCommentCreate, TaskCommentResponse,
  TaskDependencyCreate,
  LabelCreate, LabelUpdate, LabelResponse, ItemLabelAssign,
  LinkCreate, LinkResponse,
  SLAConfigCreate, SLAConfigUpdate, SLAConfigResponse,
  GovernanceItemType,
  CombinedStatistics, AgingSummary, AssigneeWorkload, UnifiedSearchResponse,
  // Saved Filters (SESSION 9)
  SavedFilterCreate, SavedFilterUpdate,
} from '../lib/governance-types';

// ─── Query Keys ─────────────────────────────────────────────────────────────

const govKeys = {
  issues: {
    all: ['issues'] as const,
    list: (params: IssueListParams) => ['issues', 'list', params] as const,
    detail: (id: string) => ['issues', 'detail', id] as const,
    byNumber: (num: string) => ['issues', 'number', num] as const,
    comments: (id: string) => ['issues', 'comments', id] as const,
    history: (id: string) => ['issues', 'history', id] as const,
    stats: (params?: { project_id?: string; wave_id?: string; days?: number }) =>
      ['issues', 'stats', params ?? {}] as const,
  },
  decisions: {
    all: ['decisions'] as const,
    list: (params: DecisionListParams) => ['decisions', 'list', params] as const,
    detail: (id: string) => ['decisions', 'detail', id] as const,
    stats: (params?: { project_id?: string; wave_id?: string; days?: number }) =>
      ['decisions', 'stats', params ?? {}] as const,
  },
  tasks: {
    all: ['tasks'] as const,
    list: (params: TaskListParams) => ['tasks', 'list', params] as const,
    detail: (id: string) => ['tasks', 'detail', id] as const,
    comments: (id: string) => ['tasks', 'comments', id] as const,
    history: (id: string) => ['tasks', 'history', id] as const,
    dependencies: (id: string) => ['tasks', 'dependencies', id] as const,
    subTasks: (id: string) => ['tasks', 'sub-tasks', id] as const,
    stats: (params?: { project_id?: string; wave_id?: string; days?: number }) =>
      ['tasks', 'stats', params ?? {}] as const,
  },
  labels: {
    all: ['gov-labels'] as const,
    list: (projectId: string) => ['gov-labels', 'list', projectId] as const,
    forItem: (type: string, id: string) => ['gov-labels', 'item', type, id] as const,
  },
  links: {
    all: ['gov-links'] as const,
    forItem: (type: string, id: string) => ['gov-links', 'item', type, id] as const,
  },
  sla: {
    all: ['sla-configs'] as const,
    list: (projectId: string) => ['sla-configs', 'list', projectId] as const,
    aging: (projectId: string) => ['sla-configs', 'aging', projectId] as const,
  },
  dashboard: {
    stats: (projectId: string, waveId?: string, days?: number) =>
      ['gov-dashboard', 'stats', projectId, waveId ?? '', days ?? 30] as const,
    aging: (projectId: string) => ['gov-dashboard', 'aging', projectId] as const,
    workload: (projectId: string) => ['gov-dashboard', 'workload', projectId] as const,
    search: (projectId: string, query: string) => ['gov-dashboard', 'search', projectId, query] as const,
  },
  savedFilters: {
    list: (projectId: string, userId?: string, itemType?: string) =>
      ['gov-saved-filters', projectId, userId ?? '', itemType ?? ''] as const,
  },
};

// ============================================================================
// ISSUE QUERIES
// ============================================================================

/** List issues with filters */
export function useIssues(params: IssueListParams = {}) {
  return useQuery({
    queryKey: govKeys.issues.list(params),
    queryFn: () => issuesApi.list(params),
  });
}

/** Get single issue by ID */
export function useIssue(id: string | undefined) {
  return useQuery({
    queryKey: govKeys.issues.detail(id!),
    queryFn: () => issuesApi.get(id!),
    enabled: !!id,
  });
}

/** Get issue by human-readable number (e.g., ISS-042) */
export function useIssueByNumber(issueNumber: string | undefined) {
  return useQuery({
    queryKey: govKeys.issues.byNumber(issueNumber!),
    queryFn: () => issuesApi.getByNumber(issueNumber!),
    enabled: !!issueNumber,
  });
}

/** Issue statistics */
export function useIssueStatistics(params?: { project_id?: string; wave_id?: string; days?: number }) {
  return useQuery({
    queryKey: govKeys.issues.stats(params),
    queryFn: () => issuesApi.statistics(params),
  });
}

/** List comments for an issue */
export function useIssueComments(issueId: string | undefined) {
  return useQuery({
    queryKey: govKeys.issues.comments(issueId!),
    queryFn: () => issuesApi.listComments(issueId!),
    enabled: !!issueId,
  });
}

/** Issue history / audit trail */
export function useIssueHistory(issueId: string | undefined) {
  return useQuery({
    queryKey: govKeys.issues.history(issueId!),
    queryFn: () => issuesApi.listHistory(issueId!),
    enabled: !!issueId,
  });
}

// ============================================================================
// ISSUE MUTATIONS
// ============================================================================

/** Create a new issue */
export function useCreateIssue() {
  const qc = useQueryClient();
  return useMutation<IssueResponse, Error, IssueCreate>({
    mutationFn: (data) => issuesApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
    },
  });
}

/** Update an existing issue */
export function useUpdateIssue() {
  const qc = useQueryClient();
  return useMutation<IssueResponse, Error, { id: string; updatedBy: string; data: IssueUpdate }>({
    mutationFn: ({ id, updatedBy, data }) => issuesApi.update(id, updatedBy, data),
    onSuccess: (_res: IssueResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
      void qc.invalidateQueries({ queryKey: govKeys.issues.detail(variables.id) });
    },
  });
}

/** Delete an issue */
export function useDeleteIssue() {
  const qc = useQueryClient();
  return useMutation<void, Error, { id: string; deletedBy: string }>({
    mutationFn: ({ id, deletedBy }) => issuesApi.delete(id, deletedBy),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
    },
  });
}

/** Change issue status */
export function useChangeIssueStatus() {
  const qc = useQueryClient();
  return useMutation<IssueResponse, Error, {
    issueId: string;
    newStatus: IssueStatus;
    changedBy: string;
    comment?: string;
  }>({
    mutationFn: ({ issueId, newStatus, changedBy, comment }) =>
      issuesApi.changeStatus(issueId, newStatus, changedBy, comment),
    onSuccess: (_res: IssueResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
      void qc.invalidateQueries({ queryKey: govKeys.issues.detail(variables.issueId) });
      void qc.invalidateQueries({ queryKey: govKeys.issues.history(variables.issueId) });
    },
  });
}

/** Assign issue to a user */
export function useAssignIssue() {
  const qc = useQueryClient();
  return useMutation<IssueResponse, Error, {
    issueId: string;
    assignedTo: string;
    assignedBy: string;
    comment?: string;
  }>({
    mutationFn: ({ issueId, assignedTo, assignedBy, comment }) =>
      issuesApi.assign(issueId, assignedTo, assignedBy, comment),
    onSuccess: (_res: IssueResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
      void qc.invalidateQueries({ queryKey: govKeys.issues.detail(variables.issueId) });
    },
  });
}

/** Resolve an issue */
export function useResolveIssue() {
  const qc = useQueryClient();
  return useMutation<IssueResponse, Error, {
    issueId: string;
    resolution: string;
    resolvedBy: string;
  }>({
    mutationFn: ({ issueId, resolution, resolvedBy }) =>
      issuesApi.resolve(issueId, resolution, resolvedBy),
    onSuccess: (_res: IssueResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
      void qc.invalidateQueries({ queryKey: govKeys.issues.detail(variables.issueId) });
    },
  });
}

/** Reopen an issue */
export function useReopenIssue() {
  const qc = useQueryClient();
  return useMutation<IssueResponse, Error, {
    issueId: string;
    reason: string;
    reopenedBy: string;
  }>({
    mutationFn: ({ issueId, reason, reopenedBy }) =>
      issuesApi.reopen(issueId, reason, reopenedBy),
    onSuccess: (_res: IssueResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
      void qc.invalidateQueries({ queryKey: govKeys.issues.detail(variables.issueId) });
    },
  });
}

// ── Bulk Operations ─────────────────────────────────────────────────────────

/** Bulk update status for multiple issues */
export function useBulkStatusUpdate() {
  const qc = useQueryClient();
  return useMutation<unknown, Error, BulkStatusUpdate>({
    mutationFn: (data) => issuesApi.bulkStatus(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
    },
  });
}

/** Bulk assign multiple issues to a user */
export function useBulkAssignment() {
  const qc = useQueryClient();
  return useMutation<unknown, Error, BulkAssignment>({
    mutationFn: (data) => issuesApi.bulkAssign(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.all });
    },
  });
}

// ── Comments ────────────────────────────────────────────────────────────────

/** Add a comment to an issue */
export function useAddComment() {
  const qc = useQueryClient();
  return useMutation<CommentResponse, Error, {
    issueId: string;
    commentedBy: string;
    data: CommentCreate;
  }>({
    mutationFn: ({ issueId, commentedBy, data }) =>
      issuesApi.addComment(issueId, commentedBy, data),
    onSuccess: (_res: CommentResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.comments(variables.issueId) });
      void qc.invalidateQueries({ queryKey: govKeys.issues.detail(variables.issueId) });
    },
  });
}

/** Update a comment */
export function useUpdateComment() {
  const qc = useQueryClient();
  return useMutation<CommentResponse, Error, {
    issueId: string;
    commentId: string;
    data: CommentUpdate;
  }>({
    mutationFn: ({ issueId, commentId, data }) =>
      issuesApi.updateComment(issueId, commentId, data),
    onSuccess: (_res: CommentResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.comments(variables.issueId) });
    },
  });
}

/** Delete a comment */
export function useDeleteComment() {
  const qc = useQueryClient();
  return useMutation<void, Error, { issueId: string; commentId: string }>({
    mutationFn: ({ issueId, commentId }) =>
      issuesApi.deleteComment(issueId, commentId),
    onSuccess: (_res: void, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.issues.comments(variables.issueId) });
      void qc.invalidateQueries({ queryKey: govKeys.issues.detail(variables.issueId) });
    },
  });
}

// ============================================================================
// DECISION QUERIES
// ============================================================================

/** List decisions with filters */
export function useDecisions(params: DecisionListParams = {}) {
  return useQuery({
    queryKey: govKeys.decisions.list(params),
    queryFn: () => decisionsApi.list(params),
  });
}

/** Get single decision by ID */
export function useDecision(id: string | undefined) {
  return useQuery({
    queryKey: govKeys.decisions.detail(id!),
    queryFn: () => decisionsApi.get(id!),
    enabled: !!id,
  });
}

/** Decision statistics */
export function useDecisionStatistics(params?: { project_id?: string; wave_id?: string; days?: number }) {
  return useQuery({
    queryKey: govKeys.decisions.stats(params),
    queryFn: () => decisionsApi.statistics(params),
  });
}

// ============================================================================
// DECISION MUTATIONS
// ============================================================================

/** Create a new decision */
export function useCreateDecision() {
  const qc = useQueryClient();
  return useMutation<DecisionResponse, Error, DecisionCreate>({
    mutationFn: (data) => decisionsApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.decisions.all });
    },
  });
}

/** Update a decision */
export function useUpdateDecision() {
  const qc = useQueryClient();
  return useMutation<DecisionResponse, Error, { id: string; data: DecisionUpdate }>({
    mutationFn: ({ id, data }) => decisionsApi.update(id, data),
    onSuccess: (_res: DecisionResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.decisions.all });
      void qc.invalidateQueries({ queryKey: govKeys.decisions.detail(variables.id) });
    },
  });
}

/** Delete a decision */
export function useDeleteDecision() {
  const qc = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => decisionsApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.decisions.all });
    },
  });
}

/** Submit decision for approval */
export function useSubmitDecision() {
  const qc = useQueryClient();
  return useMutation<DecisionResponse, Error, { id: string; submittedBy: string }>({
    mutationFn: ({ id, submittedBy }) => decisionsApi.submit(id, submittedBy),
    onSuccess: (_res: DecisionResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.decisions.all });
      void qc.invalidateQueries({ queryKey: govKeys.decisions.detail(variables.id) });
    },
  });
}

/** Approve or reject a decision */
export function useApproveDecision() {
  const qc = useQueryClient();
  return useMutation<DecisionResponse, Error, { id: string; data: DecisionApproval }>({
    mutationFn: ({ id, data }) => decisionsApi.approve(id, data),
    onSuccess: (_res: DecisionResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.decisions.all });
      void qc.invalidateQueries({ queryKey: govKeys.decisions.detail(variables.id) });
    },
  });
}

/** Mark decision as implemented */
export function useImplementDecision() {
  const qc = useQueryClient();
  return useMutation<DecisionResponse, Error, {
    id: string;
    implementedBy: string;
    implementationNotes?: string;
  }>({
    mutationFn: ({ id, implementedBy, implementationNotes }) =>
      decisionsApi.implement(id, implementedBy, implementationNotes),
    onSuccess: (_res: DecisionResponse, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.decisions.all });
      void qc.invalidateQueries({ queryKey: govKeys.decisions.detail(variables.id) });
    },
  });
}

// ============================================================================
// TASK QUERIES (Governance Tracker v2)
// ============================================================================

/** List tasks with filters */
export function useTasks(params: TaskListParams = {}) {
  return useQuery({
    queryKey: govKeys.tasks.list(params),
    queryFn: () => tasksApi.list(params),
  });
}

/** Get single task by ID */
export function useTask(id: string | undefined) {
  return useQuery({
    queryKey: govKeys.tasks.detail(id!),
    queryFn: () => tasksApi.get(id!),
    enabled: !!id,
  });
}

/** Task statistics */
export function useTaskStatistics(params?: { project_id?: string; wave_id?: string; days?: number }) {
  return useQuery({
    queryKey: govKeys.tasks.stats(params),
    queryFn: () => tasksApi.statistics(params),
  });
}

/** Task comments */
export function useTaskComments(taskId: string | undefined) {
  return useQuery({
    queryKey: govKeys.tasks.comments(taskId!),
    queryFn: () => tasksApi.listComments(taskId!),
    enabled: !!taskId,
  });
}

/** Task history */
export function useTaskHistory(taskId: string | undefined) {
  return useQuery({
    queryKey: govKeys.tasks.history(taskId!),
    queryFn: () => tasksApi.listHistory(taskId!),
    enabled: !!taskId,
  });
}

/** Task dependencies */
export function useTaskDependencies(taskId: string | undefined) {
  return useQuery({
    queryKey: govKeys.tasks.dependencies(taskId!),
    queryFn: () => tasksApi.listDependencies(taskId!),
    enabled: !!taskId,
  });
}

/** Sub-tasks */
export function useSubTasks(taskId: string | undefined) {
  return useQuery({
    queryKey: govKeys.tasks.subTasks(taskId!),
    queryFn: () => tasksApi.listSubTasks(taskId!),
    enabled: !!taskId,
  });
}

// ============================================================================
// TASK MUTATIONS
// ============================================================================

/** Create a new task */
export function useCreateTask() {
  const qc = useQueryClient();
  return useMutation<TaskResponse, Error, TaskCreate>({
    mutationFn: (data) => tasksApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.all });
    },
  });
}

/** Update a task */
export function useUpdateTask() {
  const qc = useQueryClient();
  return useMutation<TaskResponse, Error, { id: string; updatedBy: string; data: TaskUpdate }>({
    mutationFn: ({ id, updatedBy, data }) => tasksApi.update(id, updatedBy, data),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.all });
      void qc.invalidateQueries({ queryKey: govKeys.tasks.detail(variables.id) });
    },
  });
}

/** Delete a task */
export function useDeleteTask() {
  const qc = useQueryClient();
  return useMutation<void, Error, { id: string; deletedBy: string }>({
    mutationFn: ({ id, deletedBy }) => tasksApi.delete(id, deletedBy),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.all });
    },
  });
}

/** Change task status */
export function useChangeTaskStatus() {
  const qc = useQueryClient();
  return useMutation<TaskResponse, Error, {
    taskId: string;
    newStatus: TaskStatus;
    changedBy: string;
    comment?: string;
  }>({
    mutationFn: ({ taskId, newStatus, changedBy, comment }) =>
      tasksApi.changeStatus(taskId, newStatus, changedBy, comment),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.all });
      void qc.invalidateQueries({ queryKey: govKeys.tasks.detail(variables.taskId) });
      void qc.invalidateQueries({ queryKey: govKeys.tasks.history(variables.taskId) });
    },
  });
}

/** Assign task */
export function useAssignTask() {
  const qc = useQueryClient();
  return useMutation<TaskResponse, Error, {
    taskId: string;
    assignedTo: string;
    assignedBy: string;
    comment?: string;
  }>({
    mutationFn: ({ taskId, assignedTo, assignedBy, comment }) =>
      tasksApi.assign(taskId, assignedTo, assignedBy, comment),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.all });
      void qc.invalidateQueries({ queryKey: govKeys.tasks.detail(variables.taskId) });
    },
  });
}

/** Update task completion percentage */
export function useUpdateTaskCompletion() {
  const qc = useQueryClient();
  return useMutation<TaskResponse, Error, { taskId: string; completionPct: number; updatedBy: string }>({
    mutationFn: ({ taskId, completionPct, updatedBy }) =>
      tasksApi.updateCompletion(taskId, completionPct, updatedBy),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.all });
      void qc.invalidateQueries({ queryKey: govKeys.tasks.detail(variables.taskId) });
    },
  });
}

/** Add task comment */
export function useAddTaskComment() {
  const qc = useQueryClient();
  return useMutation<TaskCommentResponse, Error, {
    taskId: string;
    commentedBy: string;
    data: TaskCommentCreate;
  }>({
    mutationFn: ({ taskId, commentedBy, data }) =>
      tasksApi.addComment(taskId, commentedBy, data),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.comments(variables.taskId) });
      void qc.invalidateQueries({ queryKey: govKeys.tasks.detail(variables.taskId) });
    },
  });
}

/** Delete task comment */
export function useDeleteTaskComment() {
  const qc = useQueryClient();
  return useMutation<void, Error, { taskId: string; commentId: string }>({
    mutationFn: ({ taskId, commentId }) => tasksApi.deleteComment(taskId, commentId),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.comments(variables.taskId) });
    },
  });
}

/** Bulk task status */
export function useTaskBulkStatus() {
  const qc = useQueryClient();
  return useMutation<unknown, Error, TaskBulkStatusUpdate>({
    mutationFn: (data) => tasksApi.bulkStatus(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.all });
    },
  });
}

/** Bulk task assign */
export function useTaskBulkAssign() {
  const qc = useQueryClient();
  return useMutation<unknown, Error, TaskBulkAssignment>({
    mutationFn: (data) => tasksApi.bulkAssign(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.all });
    },
  });
}

/** Add task dependency */
export function useAddTaskDependency() {
  const qc = useQueryClient();
  return useMutation<unknown, Error, { taskId: string; data: TaskDependencyCreate }>({
    mutationFn: ({ taskId, data }) => tasksApi.addDependency(taskId, data),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.dependencies(variables.taskId) });
    },
  });
}

/** Delete task dependency */
export function useDeleteTaskDependency() {
  const qc = useQueryClient();
  return useMutation<void, Error, { taskId: string; depId: string }>({
    mutationFn: ({ taskId, depId }) => tasksApi.deleteDependency(taskId, depId),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.tasks.dependencies(variables.taskId) });
    },
  });
}

// ============================================================================
// GOVERNANCE LABELS HOOKS
// ============================================================================

/** List labels for a project */
export function useLabels(projectId: string | undefined) {
  return useQuery({
    queryKey: govKeys.labels.list(projectId!),
    queryFn: () => labelsApi.list({ project_id: projectId! }),
    enabled: !!projectId,
  });
}

/** Labels for a specific item */
export function useLabelsForItem(itemType: GovernanceItemType | undefined, itemId: string | undefined) {
  return useQuery({
    queryKey: govKeys.labels.forItem(itemType!, itemId!),
    queryFn: () => labelsApi.listForItem(itemType!, itemId!),
    enabled: !!itemType && !!itemId,
  });
}

/** Create label */
export function useCreateLabel() {
  const qc = useQueryClient();
  return useMutation<LabelResponse, Error, LabelCreate>({
    mutationFn: (data) => labelsApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.labels.all });
    },
  });
}

/** Update label */
export function useUpdateLabel() {
  const qc = useQueryClient();
  return useMutation<LabelResponse, Error, { id: string; data: LabelUpdate }>({
    mutationFn: ({ id, data }) => labelsApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.labels.all });
    },
  });
}

/** Assign label to item */
export function useAssignLabel() {
  const qc = useQueryClient();
  return useMutation<unknown, Error, ItemLabelAssign>({
    mutationFn: (data) => labelsApi.assign(data),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.labels.forItem(variables.item_type, variables.item_id) });
    },
  });
}

/** Remove label from item */
export function useRemoveLabel() {
  const qc = useQueryClient();
  return useMutation<void, Error, { itemType: GovernanceItemType; itemId: string; labelId: string }>({
    mutationFn: ({ itemType, itemId, labelId }) => labelsApi.remove(itemType, itemId, labelId),
    onSuccess: (_res, variables) => {
      void qc.invalidateQueries({ queryKey: govKeys.labels.forItem(variables.itemType, variables.itemId) });
    },
  });
}

// ============================================================================
// GOVERNANCE LINKS HOOKS
// ============================================================================

/** Links for a specific item */
export function useLinksForItem(itemType: GovernanceItemType | undefined, itemId: string | undefined) {
  return useQuery({
    queryKey: govKeys.links.forItem(itemType!, itemId!),
    queryFn: () => linksApi.listForItem(itemType!, itemId!),
    enabled: !!itemType && !!itemId,
  });
}

/** Create link */
export function useCreateLink() {
  const qc = useQueryClient();
  return useMutation<LinkResponse, Error, LinkCreate>({
    mutationFn: (data) => linksApi.create(data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.links.all });
    },
  });
}

/** Delete link */
export function useDeleteLink() {
  const qc = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => linksApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.links.all });
    },
  });
}

// ============================================================================
// SLA CONFIG HOOKS
// ============================================================================

/** List SLA configs */
export function useSLAConfigs(projectId: string | undefined) {
  return useQuery({
    queryKey: govKeys.sla.list(projectId!),
    queryFn: () => slaApi.list(projectId!),
    enabled: !!projectId,
  });
}

/** SLA aging report */
export function useAgingReport(projectId: string | undefined) {
  return useQuery({
    queryKey: govKeys.sla.aging(projectId!),
    queryFn: () => slaApi.agingReport(projectId!),
    enabled: !!projectId,
  });
}

/** Create SLA config */
export function useCreateSLAConfig() {
  const qc = useQueryClient();
  return useMutation<SLAConfigResponse, Error, { data: SLAConfigCreate; createdBy: string }>({
    mutationFn: ({ data, createdBy }) => slaApi.create(data, createdBy),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.sla.all });
    },
  });
}

/** Update SLA config */
export function useUpdateSLAConfig() {
  const qc = useQueryClient();
  return useMutation<SLAConfigResponse, Error, { id: string; data: SLAConfigUpdate }>({
    mutationFn: ({ id, data }) => slaApi.update(id, data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.sla.all });
    },
  });
}

/** Delete SLA config */
export function useDeleteSLAConfig() {
  const qc = useQueryClient();
  return useMutation<void, Error, string>({
    mutationFn: (id) => slaApi.delete(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: govKeys.sla.all });
    },
  });
}

// ============================================================================
// GOVERNANCE DASHBOARD HOOKS (SESSION 7)
// ============================================================================

/** Combined dashboard statistics */
export function useDashboardStatistics(projectId: string | undefined, waveId?: string, days?: number) {
  return useQuery<CombinedStatistics>({
    queryKey: govKeys.dashboard.stats(projectId!, waveId, days),
    queryFn: () => dashboardApi.statistics({ project_id: projectId!, wave_id: waveId, days }),
    enabled: !!projectId,
  });
}

/** Aging summary with buckets */
export function useAgingSummary(projectId: string | undefined) {
  return useQuery<AgingSummary>({
    queryKey: govKeys.dashboard.aging(projectId!),
    queryFn: () => dashboardApi.agingSummary(projectId!),
    enabled: !!projectId,
  });
}

/** Assignee workload distribution */
export function useAssigneeWorkload(projectId: string | undefined) {
  return useQuery<AssigneeWorkload[]>({
    queryKey: govKeys.dashboard.workload(projectId!),
    queryFn: () => dashboardApi.workload(projectId!),
    enabled: !!projectId,
  });
}

/** Unified search across governance items */
export function useDashboardSearch(projectId: string | undefined, query: string) {
  return useQuery<UnifiedSearchResponse>({
    queryKey: govKeys.dashboard.search(projectId!, query),
    queryFn: () => dashboardApi.search({ project_id: projectId!, q: query }),
    enabled: !!projectId && query.length >= 2,
  });
}


// ============================================================================
// SAVED FILTER HOOKS (SESSION 9)
// ============================================================================

/** List saved filters for a project/user/item_type */
export function useSavedFilters(projectId: string | undefined, userId?: string, itemType?: string) {
  return useQuery({
    queryKey: govKeys.savedFilters.list(projectId!, userId, itemType),
    queryFn: () => savedFiltersApi.list({ project_id: projectId!, user_id: userId, item_type: itemType }),
    enabled: !!projectId,
  });
}

/** Create a new saved filter */
export function useCreateSavedFilter() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: SavedFilterCreate) => savedFiltersApi.create(data),
    onSuccess: (_data, vars) => {
      qc.invalidateQueries({ queryKey: ['gov-saved-filters', vars.project_id] });
    },
  });
}

/** Update a saved filter */
export function useUpdateSavedFilter() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (args: { id: string; data: SavedFilterUpdate; projectId: string }) =>
      savedFiltersApi.update(args.id, args.data),
    onSuccess: (_data, vars) => {
      qc.invalidateQueries({ queryKey: ['gov-saved-filters', vars.projectId] });
    },
  });
}

/** Delete a saved filter */
export function useDeleteSavedFilter() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (args: { id: string; projectId: string }) =>
      savedFiltersApi.delete(args.id),
    onSuccess: (_data, vars) => {
      qc.invalidateQueries({ queryKey: ['gov-saved-filters', vars.projectId] });
    },
  });
}
