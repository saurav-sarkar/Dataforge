// ============================================================================
// DataForge AI — GovernancePage
// Full governance workbench: Issues board + Decisions log + Detail panel
// Wired to 27 backend endpoints via useGovernance hooks
// ============================================================================

import { useState, useMemo, useCallback, useEffect } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Input } from '@/components/ui/input'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription,
} from '@/components/ui/dialog'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger,
  DropdownMenuSeparator,
} from '@/components/ui/dropdown-menu'
import {
  AlertTriangle, CheckCircle2, Clock, Plus, Search, MessageSquare,
  Stamp, User, Calendar, Tag,
  MoreHorizontal, X, Trash2, ArrowRight, Loader2,
  BarChart3, Eye, FileText, ListTodo, LayoutDashboard,
  TrendingUp, Users, Timer, Download,
  List, LayoutGrid,
} from 'lucide-react'

// ── New governance issue components ──────────────────────────────────────────
import IssueTableView from '@/components/governance/issues/IssueTableView'
import IssueBoardView from '@/components/governance/issues/IssueBoardView'
import IssueDetailView from '@/components/governance/issues/IssueDetailView'
import IssueCreateEditView from '@/components/governance/issues/IssueCreateEditView'
import IssueFilters, { type IssueFilterState, EMPTY_FILTERS } from '@/components/governance/issues/IssueFilters'

// ── Project hooks ────────────────────────────────────────────────────────────
import { useProjects } from '@/hooks/useProjectData'
import type { ProjectResponse } from '@/lib/project-types'

// ── Governance hooks (separate from project hooks) ──────────────────────────
import {
  useIssues, useIssue, useIssueStatistics,
  useCreateIssue, useUpdateIssue, useChangeIssueStatus, useAssignIssue,
  useBulkStatusUpdate, useBulkAssignment,
  useDecisions, useDecisionStatistics,
  useCreateDecision, useApproveDecision, useSubmitDecision, useImplementDecision,
  useDeleteDecision,
  // Governance Tracker v2 — Tasks
  useTasks, useTaskStatistics,
  useCreateTask, useChangeTaskStatus, useAssignTask, useDeleteTask,
  // Dashboard (SESSION 7)
  useDashboardStatistics, useAgingSummary, useAssigneeWorkload, useDashboardSearch,
} from '@/hooks/useGovernance'

import {
  SEVERITY_CONFIG, ISSUE_STATUS_CONFIG, DECISION_STATUS_CONFIG, IMPACT_CONFIG,
  ISSUE_TYPE_CONFIG, TASK_STATUS_CONFIG, TASK_TYPE_CONFIG,
} from '@/lib/governance-types'
import { downloadCsvExport } from '@/lib/governance-api'
import type {
  IssueResponse, IssueCreate, IssueUpdate, IssueStatus, IssueSeverity, IssueType,
  DecisionResponse, DecisionCreate, DecisionStatus, DecisionImpact, DecisionType,
  TaskResponse, TaskCreate, TaskStatus, TaskType,
  AssigneeWorkload, UnifiedSearchResult,
} from '@/lib/governance-types'

// ── Auth context for current user ───────────────────────────────────────────
import { useAuth } from '@/contexts/AuthContext'
import { useUsers } from '@/hooks/useUsers'

// ============================================================================
// HELPERS
// ============================================================================

function timeAgo(dateStr: string): string {
  const seconds = Math.floor((Date.now() - new Date(dateStr).getTime()) / 1000);
  if (seconds < 60) return 'just now';
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 30) return `${days}d ago`;
  return new Date(dateStr).toLocaleDateString();
}

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export default function GovernancePage() {
  const { user: currentUser } = useAuth();
  const currentUsername = currentUser?.username ?? currentUser?.email ?? 'system';

  // ── Project selector ──────────────────────────────────────────────────────
  const { data: projectsData } = useProjects({ limit: 100 });
  const projects: ProjectResponse[] = useMemo(
    () => (projectsData as any)?.items ?? (Array.isArray(projectsData) ? projectsData : []),
    [projectsData],
  );
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const projectId = selectedProjectId || projects[0]?.id || null;

  // ── Tab state ─────────────────────────────────────────────────────────────
  const [activeTab, setActiveTab] = useState<'dashboard' | 'issues' | 'decisions' | 'tasks'>('dashboard');

  // ── Issue view mode (Jira-like) ──────────────────────────────────────────
  const [issueViewMode, setIssueViewMode] = useState<'table' | 'board'>(() =>
    (localStorage.getItem('df_issue_view') as 'table' | 'board') || 'table'
  );
  const [issueDetailId, setIssueDetailId] = useState<string | null>(null);
  const [issueEditId, setIssueEditId] = useState<string | 'new' | null>(null);
  const [issueFilters, setIssueFilters] = useState<IssueFilterState>(EMPTY_FILTERS);
  const [issuePage, setIssuePage] = useState(1);
  const [issuePageSize, setIssuePageSize] = useState(50);

  // Persist view mode
  useEffect(() => { localStorage.setItem('df_issue_view', issueViewMode) }, [issueViewMode]);

  // ── Issue filters (used for CSV export) ──────────────────────────────────
  const [issueStatusFilter] = useState<string>('all');
  const [issueSeverityFilter] = useState<string>('all');
  const [issueTypeFilter] = useState<string>('all');

  // ── Decision filters ──────────────────────────────────────────────────────
  const [decisionSearch, setDecisionSearch] = useState('');
  const [decisionStatusFilter, setDecisionStatusFilter] = useState<string>('all');

  // ── Task filters ──────────────────────────────────────────────────────────
  const [taskSearch, setTaskSearch] = useState('');
  const [taskStatusFilter, setTaskStatusFilter] = useState<string>('all');
  const [taskTypeFilter, setTaskTypeFilter] = useState<string>('all');

  // ── Dashboard search ───────────────────────────────────────────────────
  const [dashboardSearch, setDashboardSearch] = useState('');

  // ── Selection state (for bulk ops) ────────────────────────────────────────
  const [selectedIssueIds, setSelectedIssueIds] = useState<Set<string>>(new Set());

  // ── Dialogs ───────────────────────────────────────────────────────────────
  const [showCreateIssue, setShowCreateIssue] = useState(false);
  const [showCreateDecision, setShowCreateDecision] = useState(false);
  const [showCreateTask, setShowCreateTask] = useState(false);
  const [showBulkAction, setShowBulkAction] = useState<'status' | 'assign' | null>(null);
  const [deleteDecisionTarget, setDeleteDecisionTarget] = useState<DecisionResponse | null>(null);

  // ── Build filter params ───────────────────────────────────────────────────
  // New Jira-like filters
  const issueParamsNew = useMemo(() => {
    const p: Record<string, string | number | boolean | undefined> = {
      limit: issuePageSize,
      skip: (issuePage - 1) * issuePageSize,
    };
    if (issueFilters.statuses.length === 1) p.status = issueFilters.statuses[0];
    if (issueFilters.severities.length === 1) p.severity = issueFilters.severities[0];
    if (issueFilters.type) p.issue_type = issueFilters.type;
    if (issueFilters.source) p.source = issueFilters.source;
    if (issueFilters.assignee) p.assigned_to = issueFilters.assignee;
    if (issueFilters.search) p.search = issueFilters.search;
    return p;
  }, [issueFilters, issuePage, issuePageSize]);

  const decisionParams = useMemo(() => {
    const p: Record<string, string | number | boolean | undefined> = { limit: 100 };
    if (decisionStatusFilter !== 'all') p.status = decisionStatusFilter;
    return p;
  }, [decisionStatusFilter]);

  const taskParams = useMemo(() => {
    const p: Record<string, string | number | boolean | undefined> = { limit: 100 };
    if (taskStatusFilter !== 'all') p.status = taskStatusFilter;
    if (taskTypeFilter !== 'all') p.task_type = taskTypeFilter;
    return p;
  }, [taskStatusFilter, taskTypeFilter]);

  // ── Queries ───────────────────────────────────────────────────────────────
  const { data: issuesData, isLoading: issuesLoading } = useIssues(issueParamsNew);
  const { data: issueStats } = useIssueStatistics();

  // Full-screen detail issue (new Jira-like view)
  const { data: detailIssue } = useIssue(issueDetailId ?? undefined);
  const { data: editIssue } = useIssue(
    issueEditId && issueEditId !== 'new' ? issueEditId : undefined,
  );

  const { data: decisionsData, isLoading: decisionsLoading } = useDecisions(decisionParams);
  const { data: decisionStats } = useDecisionStatistics();

  const { data: tasksData, isLoading: tasksLoading } = useTasks(taskParams);
  const { data: taskStats } = useTaskStatistics();

  // Dashboard queries (pass undefined projectId — dashboard works without project scope for now)
  const { data: dashStats } = useDashboardStatistics(undefined);
  const { data: agingSummary } = useAgingSummary(undefined);
  const { data: workloadData } = useAssigneeWorkload(undefined);
  const { data: searchResults } = useDashboardSearch(undefined, dashboardSearch);

  const { users: usersList } = useUsers();

  // ── Mutations ─────────────────────────────────────────────────────────────
  const createIssueMut = useCreateIssue();
  const updateIssueMut = useUpdateIssue();
  const changeStatusMut = useChangeIssueStatus();
  const assignIssueMut = useAssignIssue();
  const bulkStatusMut = useBulkStatusUpdate();
  const bulkAssignMut = useBulkAssignment();
  const createDecisionMut = useCreateDecision();
  const submitDecisionMut = useSubmitDecision();
  const approveDecisionMut = useApproveDecision();
  const implementDecisionMut = useImplementDecision();
  const deleteDecisionMut = useDeleteDecision();

  const createTaskMut = useCreateTask();
  const changeTaskStatusMut = useChangeTaskStatus();
  const assignTaskMut = useAssignTask();
  const deleteTaskMut = useDeleteTask();

  // ── Derived data ──────────────────────────────────────────────────────────
  const issues = useMemo(() => {
    let items = issuesData?.items ?? [];
    // Client-side multi-filter (API only supports single status/severity)
    if (issueFilters.statuses.length > 1) {
      items = items.filter((i: IssueResponse) => issueFilters.statuses.includes(i.status));
    }
    if (issueFilters.severities.length > 1) {
      items = items.filter((i: IssueResponse) => issueFilters.severities.includes(i.severity));
    }
    return items;
  }, [issuesData, issueFilters]);

  const decisions = useMemo(() => {
    const items = decisionsData?.items ?? [];
    if (!decisionSearch.trim()) return items;
    const q = decisionSearch.toLowerCase();
    return items.filter((d: DecisionResponse) =>
      d.title.toLowerCase().includes(q) ||
      d.decision_number.toLowerCase().includes(q)
    );
  }, [decisionsData, decisionSearch]);

  const tasks = useMemo(() => {
    const items = tasksData?.items ?? [];
    if (!taskSearch.trim()) return items;
    const q = taskSearch.toLowerCase();
    return items.filter((t: TaskResponse) =>
      t.title.toLowerCase().includes(q) ||
      t.task_number.toLowerCase().includes(q) ||
      (t.assigned_to ?? '').toLowerCase().includes(q)
    );
  }, [tasksData, taskSearch]);

  // ── Handlers ──────────────────────────────────────────────────────────────

  const toggleIssueSelection = useCallback((id: string) => {
    setSelectedIssueIds(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }, []);

  const handleDeleteDecision = useCallback((decision: DecisionResponse) => {
    setDeleteDecisionTarget(decision);
  }, []);

  const confirmDeleteDecision = useCallback(() => {
    if (!deleteDecisionTarget) return;
    deleteDecisionMut.mutate(deleteDecisionTarget.id, {
      onSuccess: () => setDeleteDecisionTarget(null),
    });
  }, [deleteDecisionTarget, deleteDecisionMut]);

  // ── CSV Export handlers ──────────────────────────────────────────────────
  const handleExportIssues = useCallback(() => {
    const filters: Record<string, string | number | boolean | undefined> = {};
    if (issueStatusFilter !== 'all') filters.status = issueStatusFilter;
    if (issueSeverityFilter !== 'all') filters.severity = issueSeverityFilter;
    if (issueTypeFilter !== 'all') filters.issue_type = issueTypeFilter;
    downloadCsvExport('issues', filters).catch(console.error);
  }, [issueStatusFilter, issueSeverityFilter, issueTypeFilter]);

  const handleExportDecisions = useCallback(() => {
    const filters: Record<string, string | number | boolean | undefined> = {};
    if (decisionStatusFilter !== 'all') filters.status = decisionStatusFilter;
    downloadCsvExport('decisions', filters).catch(console.error);
  }, [decisionStatusFilter]);

  const handleExportTasks = useCallback(() => {
    const filters: Record<string, string | number | boolean | undefined> = {};
    if (taskStatusFilter !== 'all') filters.status = taskStatusFilter;
    if (taskTypeFilter !== 'all') filters.task_type = taskTypeFilter;
    downloadCsvExport('tasks', filters).catch(console.error);
  }, [taskStatusFilter, taskTypeFilter]);

  const handleQuickTaskStatus = useCallback((taskId: string, newStatus: TaskStatus) => {
    changeTaskStatusMut.mutate({
      taskId,
      newStatus,
      changedBy: currentUsername,
    });
  }, [currentUsername, changeTaskStatusMut]);

  // ============================================================================
  // RENDER
  // ============================================================================

  return (
    <div className="space-y-5 max-w-[1440px]">
      {/* ── Header ─────────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">DFNexus - Issues, Tasks &amp; Decisions</h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            Raise issues, track tasks, and log decisions across the data conversion lifecycle
          </p>
        </div>
        <div className="flex gap-2 items-center">
          <Select
            value={projectId ?? ''}
            onValueChange={(v) => setSelectedProjectId(v)}
          >
            <SelectTrigger className="h-8 w-52 text-xs">
              <SelectValue placeholder="Select project..." />
            </SelectTrigger>
            <SelectContent>
              {projects.map((p) => (
                <SelectItem key={p.id} value={p.id}>
                  {p.project_code} — {p.project_name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {/* Create buttons moved into each tab's toolbar for consistent alignment */}
        </div>
      </div>

      {/* ── Stats cards ────────────────────────────────────────────────────── */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3">
        <StatCard icon={<AlertTriangle className="w-4 h-4 text-red-400" />}
          label="Open Issues" value={issueStats?.open_issues ?? 0} />
        <StatCard icon={<Clock className="w-4 h-4 text-amber-400" />}
          label="Critical Open" value={issueStats?.critical_open ?? 0}
          accent={issueStats?.critical_open ? 'text-red-400' : undefined} />
        <StatCard icon={<CheckCircle2 className="w-4 h-4 text-emerald-400" />}
          label="Resolved" value={issueStats?.resolved_issues ?? 0} />
        <StatCard icon={<BarChart3 className="w-4 h-4 text-blue-400" />}
          label="Total Issues" value={issueStats?.total_issues ?? 0} />
        <StatCard icon={<Stamp className="w-4 h-4 text-purple-400" />}
          label="Pending Approvals" value={decisionStats?.pending_approval ?? 0} />
        <StatCard icon={<FileText className="w-4 h-4 text-cyan-400" />}
          label="Decisions" value={decisionStats?.total_decisions ?? 0} />
        <StatCard icon={<ListTodo className="w-4 h-4 text-teal-400" />}
          label="Open Tasks" value={taskStats?.open_tasks ?? 0} />
        <StatCard icon={<AlertTriangle className="w-4 h-4 text-rose-400" />}
          label="Blocked Tasks" value={taskStats?.blocked_tasks ?? 0}
          accent={taskStats?.blocked_tasks ? 'text-rose-400' : undefined} />
      </div>

      {/* ── Main Tabs ──────────────────────────────────────────────────────── */}
      <Tabs value={activeTab} onValueChange={(v: string) => setActiveTab(v as 'dashboard' | 'issues' | 'decisions' | 'tasks')}>
        <div className="flex items-center justify-between mb-3">
          <TabsList>
            <TabsTrigger value="dashboard" className="gap-1.5">
              <LayoutDashboard className="w-3.5 h-3.5" />
              Dashboard
            </TabsTrigger>
            <TabsTrigger value="issues" className="gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5" />
              Issues {issuesData?.total ? `(${issuesData.total})` : ''}
            </TabsTrigger>
            <TabsTrigger value="decisions" className="gap-1.5">
              <Stamp className="w-3.5 h-3.5" />
              Decisions {decisionsData?.total ? `(${decisionsData.total})` : ''}
            </TabsTrigger>
            <TabsTrigger value="tasks" className="gap-1.5">
              <ListTodo className="w-3.5 h-3.5" />
              Tasks {tasksData?.total ? `(${tasksData.total})` : ''}
            </TabsTrigger>
          </TabsList>

          {/* Bulk actions moved to issues toolbar */}
        </div>

        {/* ════════════════ DASHBOARD TAB ════════════════════════════════════ */}
        <TabsContent value="dashboard" className="space-y-4 mt-0">
          <DashboardTab
            dashStats={dashStats ?? null}
            agingSummary={agingSummary ?? null}
            workloadData={workloadData ?? []}
            searchQuery={dashboardSearch}
            onSearchChange={setDashboardSearch}
            searchResults={searchResults?.items ?? []}
            onNavigateToItem={(itemType, _itemId) => {
              if (itemType === 'issue') setActiveTab('issues');
              else if (itemType === 'decision') setActiveTab('decisions');
              else if (itemType === 'task') setActiveTab('tasks');
            }}
            issueStats={issueStats ?? null}
            decisionStats={decisionStats ?? null}
            taskStats={taskStats ?? null}
          />
        </TabsContent>

        {/* ════════════════ ISSUES TAB (Jira-like) ═══════════════════════════ */}
        <TabsContent value="issues" className="mt-0">
          {/* Full-screen Detail View */}
          {issueDetailId && detailIssue ? (
            <div className="rounded-xl border border-border bg-card overflow-hidden" style={{ minHeight: 500 }}>
              <IssueDetailView
                issue={detailIssue}
                onBack={() => setIssueDetailId(null)}
                onEdit={() => { setIssueEditId(issueDetailId); setIssueDetailId(null); }}
                onStatusChange={(newStatus) => changeStatusMut.mutate({
                  issueId: issueDetailId,
                  newStatus,
                  changedBy: currentUsername,
                })}
                onSeverityChange={(severity) => updateIssueMut.mutate({
                  id: issueDetailId,
                  updatedBy: currentUsername,
                  data: { severity },
                })}
                onPriorityChange={(priority) => updateIssueMut.mutate({
                  id: issueDetailId,
                  updatedBy: currentUsername,
                  data: { priority },
                })}
                onAssigneeChange={(assignee) => assignIssueMut.mutate({
                  issueId: issueDetailId,
                  assignedTo: assignee,
                  assignedBy: currentUsername,
                })}
                currentUser={currentUsername}
              />
            </div>
          ) : issueEditId ? (
            /* Full-screen Create/Edit View */
            <div className="rounded-xl border border-border bg-card overflow-hidden" style={{ minHeight: 500 }}>
              <IssueCreateEditView
                issue={issueEditId !== 'new' ? editIssue ?? null : null}
                projectId={projectId ?? ''}
                currentUser={currentUsername}
                saving={createIssueMut.isPending || updateIssueMut.isPending}
                onCancel={() => setIssueEditId(null)}
                onSave={(data, isNew) => {
                  if (isNew) {
                    createIssueMut.mutate(data as IssueCreate, {
                      onSuccess: () => setIssueEditId(null),
                    });
                  } else {
                    updateIssueMut.mutate({
                      id: issueEditId as string,
                      updatedBy: currentUsername,
                      data: data as IssueUpdate,
                    }, {
                      onSuccess: () => setIssueEditId(null),
                    });
                  }
                }}
              />
            </div>
          ) : (
            /* Issues List/Board View */
            <div className="space-y-3">
              {/* Toolbar: Create + View Toggle + Filters */}
              <div className="flex items-center gap-3">
                <Button size="sm" className="gap-1.5" onClick={() => setIssueEditId('new')}>
                  <Plus className="w-4 h-4" /> Create Issue
                </Button>
                <div className="flex items-center rounded-md border border-border overflow-hidden">
                  <button
                    onClick={() => setIssueViewMode('table')}
                    className={`px-2.5 py-1.5 text-xs flex items-center gap-1 transition-colors ${
                      issueViewMode === 'table' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:bg-muted/50'
                    }`}
                  >
                    <List className="w-3.5 h-3.5" /> Table
                  </button>
                  <button
                    onClick={() => setIssueViewMode('board')}
                    className={`px-2.5 py-1.5 text-xs flex items-center gap-1 transition-colors ${
                      issueViewMode === 'board' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground hover:bg-muted/50'
                    }`}
                  >
                    <LayoutGrid className="w-3.5 h-3.5" /> Board
                  </button>
                </div>

                {/* Bulk actions */}
                {selectedIssueIds.size > 0 && (
                  <div className="flex items-center gap-2 ml-auto">
                    <span className="text-xs text-muted-foreground">{selectedIssueIds.size} selected</span>
                    <Button size="sm" variant="outline" onClick={() => setShowBulkAction('status')}>
                      Bulk Status
                    </Button>
                    <Button size="sm" variant="outline" onClick={() => setShowBulkAction('assign')}>
                      Bulk Assign
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => setSelectedIssueIds(new Set())}>
                      Clear
                    </Button>
                  </div>
                )}

                <div className="ml-auto">
                  <Button variant="outline" size="sm" className="h-8 text-xs gap-1" onClick={handleExportIssues}>
                    <Download className="w-3.5 h-3.5" /> Export
                  </Button>
                </div>
              </div>

              {/* Filter bar */}
              <IssueFilters filters={issueFilters} onChange={(f) => { setIssueFilters(f); setIssuePage(1); }} />

              {/* Content */}
              {issuesLoading ? (
                <div className="flex items-center justify-center py-16 text-muted-foreground">
                  <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading issues...
                </div>
              ) : issueViewMode === 'table' ? (
                <IssueTableView
                  issues={issues}
                  selectedIds={selectedIssueIds}
                  onToggleSelect={toggleIssueSelection}
                  onToggleAll={() => {
                    if (issues.every((i: IssueResponse) => selectedIssueIds.has(i.id))) {
                      setSelectedIssueIds(new Set());
                    } else {
                      setSelectedIssueIds(new Set(issues.map((i: IssueResponse) => i.id)));
                    }
                  }}
                  onRowClick={(issue) => setIssueDetailId(issue.id)}
                  page={issuePage}
                  pageSize={issuePageSize}
                  total={issuesData?.total ?? 0}
                  onPageChange={setIssuePage}
                  onPageSizeChange={(size) => { setIssuePageSize(size); setIssuePage(1); }}
                />
              ) : (
                <IssueBoardView
                  issues={issues}
                  onCardClick={(issue) => setIssueDetailId(issue.id)}
                  onStatusChange={(issueId, newStatus) => changeStatusMut.mutate({
                    issueId,
                    newStatus,
                    changedBy: currentUsername,
                  })}
                />
              )}
            </div>
          )}
        </TabsContent>

        {/* ════════════════ DECISIONS TAB ════════════════════════════════════ */}
        <TabsContent value="decisions" className="space-y-3 mt-0">
          {/* Toolbar — same alignment as Issues tab */}
          <div className="flex items-center gap-3">
            <Button size="sm" className="gap-1.5" onClick={() => setShowCreateDecision(true)}>
              <Plus className="w-4 h-4" /> Log Decision
            </Button>
            <div className="relative flex-1 min-w-[200px] max-w-[320px]">
              <Search className="absolute left-2.5 top-2.5 w-4 h-4 text-muted-foreground" />
              <Input placeholder="Search decisions..."
                className="pl-9 h-9 text-sm"
                value={decisionSearch}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setDecisionSearch(e.target.value)} />
            </div>
            <Select value={decisionStatusFilter} onValueChange={setDecisionStatusFilter}>
              <SelectTrigger className="w-[170px] h-9 text-xs">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Statuses</SelectItem>
                {(Object.keys(DECISION_STATUS_CONFIG) as DecisionStatus[]).map(s => (
                  <SelectItem key={s} value={s}>{DECISION_STATUS_CONFIG[s].label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <div className="ml-auto">
              <Button variant="outline" size="sm" className="h-8 text-xs gap-1" onClick={handleExportDecisions}>
                <Download className="w-3.5 h-3.5" /> Export
              </Button>
            </div>
          </div>

          {/* Decision list */}
          {decisionsLoading ? (
            <div className="flex items-center justify-center py-12 text-muted-foreground">
              <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading decisions...
            </div>
          ) : decisions.length === 0 ? (
            <Card>
              <CardContent className="py-12 text-center text-muted-foreground text-sm">
                No decisions logged yet. Click "Log Decision" to start.
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-2">
              {decisions.map((dec: DecisionResponse) => (
                <DecisionRow
                  key={dec.id}
                  decision={dec}
                  onSubmit={() => submitDecisionMut.mutate({ id: dec.id, submittedBy: currentUsername })}
                  onApprove={(notes: string) => approveDecisionMut.mutate({
                    id: dec.id,
                    data: { approved: true, approved_by: currentUsername, approval_notes: notes || undefined },
                  })}
                  onReject={(notes: string) => approveDecisionMut.mutate({
                    id: dec.id,
                    data: { approved: false, approved_by: currentUsername, approval_notes: notes || undefined },
                  })}
                  onImplement={() => implementDecisionMut.mutate({
                    id: dec.id,
                    implementedBy: currentUsername,
                  })}
                  onDelete={handleDeleteDecision}
                />
              ))}
            </div>
          )}
        </TabsContent>

        {/* ════════════════ TASKS TAB ══════════════════════════════════════ */}
        <TabsContent value="tasks" className="space-y-3 mt-0">
          {/* Toolbar — same alignment as Issues tab */}
          <div className="flex items-center gap-3">
            <Button size="sm" className="gap-1.5" onClick={() => setShowCreateTask(true)}>
              <Plus className="w-4 h-4" /> New Task
            </Button>
            <div className="relative flex-1 min-w-[200px] max-w-[320px]">
              <Search className="absolute left-2.5 top-2.5 w-4 h-4 text-muted-foreground" />
              <Input placeholder="Search tasks..."
                className="pl-9 h-9 text-sm"
                value={taskSearch}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setTaskSearch(e.target.value)} />
            </div>
            <Select value={taskStatusFilter} onValueChange={setTaskStatusFilter}>
              <SelectTrigger className="w-[150px] h-9 text-xs">
                <SelectValue placeholder="Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Statuses</SelectItem>
                {(Object.keys(TASK_STATUS_CONFIG) as TaskStatus[]).map(s => (
                  <SelectItem key={s} value={s}>{TASK_STATUS_CONFIG[s].label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={taskTypeFilter} onValueChange={setTaskTypeFilter}>
              <SelectTrigger className="w-[160px] h-9 text-xs">
                <SelectValue placeholder="Type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Types</SelectItem>
                {(Object.keys(TASK_TYPE_CONFIG) as TaskType[]).map(t => (
                  <SelectItem key={t} value={t}>{TASK_TYPE_CONFIG[t].icon} {TASK_TYPE_CONFIG[t].label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <div className="ml-auto">
              <Button variant="outline" size="sm" className="h-8 text-xs gap-1" onClick={handleExportTasks}>
                <Download className="w-3.5 h-3.5" /> Export
              </Button>
            </div>
          </div>

          {/* Task list */}
          {tasksLoading ? (
            <div className="flex items-center justify-center py-12 text-muted-foreground">
              <Loader2 className="w-5 h-5 animate-spin mr-2" /> Loading tasks...
            </div>
          ) : tasks.length === 0 ? (
            <Card>
              <CardContent className="py-12 text-center text-muted-foreground text-sm">
                No tasks found. Click "New Task" to create one.
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-2">
              {tasks.map((task: TaskResponse) => (
                <TaskRow
                  key={task.id}
                  task={task}
                  onQuickStatus={handleQuickTaskStatus}
                  users={usersList}
                  onAssign={(assignedTo: string) => {
                    assignTaskMut.mutate({
                      taskId: task.id,
                      assignedTo,
                      assignedBy: currentUsername,
                    });
                  }}
                  onDelete={() => {
                    deleteTaskMut.mutate({ id: task.id, deletedBy: currentUsername });
                  }}
                />
              ))}
            </div>
          )}
        </TabsContent>
      </Tabs>

      {/* ── Dialogs ──────────────────────────────────────────────────────── */}
      <CreateIssueDialog
        open={showCreateIssue}
        onClose={() => setShowCreateIssue(false)}
        onCreate={(data: IssueCreate) => {
          createIssueMut.mutate(data, { onSuccess: () => setShowCreateIssue(false) });
        }}
        isCreating={createIssueMut.isPending}
        currentUsername={currentUsername}
        users={usersList}
        projectId={projectId ?? ''}
      />

      <CreateDecisionDialog
        open={showCreateDecision}
        onClose={() => setShowCreateDecision(false)}
        onCreate={(data: DecisionCreate) => {
          createDecisionMut.mutate(data, { onSuccess: () => setShowCreateDecision(false) });
        }}
        isCreating={createDecisionMut.isPending}
        currentUsername={currentUsername}
        projectId={projectId ?? ''}
      />

      <CreateTaskDialog
        open={showCreateTask}
        onClose={() => setShowCreateTask(false)}
        onCreate={(data: TaskCreate) => {
          createTaskMut.mutate(data, { onSuccess: () => setShowCreateTask(false) });
        }}
        isCreating={createTaskMut.isPending}
        currentUsername={currentUsername}
        users={usersList}
        projectId={projectId ?? ''}
      />

      <BulkActionDialog
        type={showBulkAction}
        selectedCount={selectedIssueIds.size}
        onClose={() => setShowBulkAction(null)}
        onBulkStatus={(newStatus: IssueStatus, comment?: string) => {
          bulkStatusMut.mutate({
            issue_ids: Array.from(selectedIssueIds),
            new_status: newStatus,
            updated_by: currentUsername,
            comment,
          }, {
            onSuccess: () => { setShowBulkAction(null); setSelectedIssueIds(new Set()); },
          });
        }}
        onBulkAssign={(assignedTo: string, comment?: string) => {
          bulkAssignMut.mutate({
            issue_ids: Array.from(selectedIssueIds),
            assigned_to: assignedTo,
            updated_by: currentUsername,
            comment,
          }, {
            onSuccess: () => { setShowBulkAction(null); setSelectedIssueIds(new Set()); },
          });
        }}
        isPending={bulkStatusMut.isPending || bulkAssignMut.isPending}
        users={usersList}
      />

      {/* ── Delete Decision Confirmation Dialog ──────────────────────────── */}
      <DeleteDecisionDialog
        decision={deleteDecisionTarget}
        open={!!deleteDecisionTarget}
        onClose={() => setDeleteDecisionTarget(null)}
        onConfirm={confirmDeleteDecision}
        isDeleting={deleteDecisionMut.isPending}
      />
    </div>
  )
}

// ============================================================================
// SUB-COMPONENTS
// ============================================================================

function StatCard({ icon, label, value, accent }: {
  icon: React.ReactNode; label: string; value: number; accent?: string;
}) {
  return (
    <Card>
      <CardContent className="p-3">
        <div className="flex items-center gap-2 mb-1">{icon}
          <span className="text-xs text-muted-foreground">{label}</span>
        </div>
        <div className={`text-xl font-bold ${accent ?? 'text-foreground'}`}>{value}</div>
      </CardContent>
    </Card>
  );
}


// ── Decision Row ────────────────────────────────────────────────────────────

function DecisionRow({ decision, onSubmit, onApprove, onReject, onImplement, onDelete }: {
  decision: DecisionResponse;
  onSubmit: () => void;
  onApprove: (notes: string) => void;
  onReject: (notes: string) => void;
  onImplement: () => void;
  onDelete: (decision: DecisionResponse) => void;
}) {
  const st = DECISION_STATUS_CONFIG[decision.status] ?? DECISION_STATUS_CONFIG.draft;
  const imp = IMPACT_CONFIG[decision.impact] ?? IMPACT_CONFIG.medium;

  // Only allow delete on draft or rejected decisions
  const canDelete = decision.status === 'draft' || decision.status === 'rejected';

  return (
    <Card className="hover:bg-muted/30 transition-colors">
      <CardContent className="p-3">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-mono text-muted-foreground">{decision.decision_number}</span>
              <Badge variant="outline" className={`text-[10px] px-1.5 py-0 ${st.bg} ${st.color}`}>
                {st.label}
              </Badge>
              <Badge variant="outline" className={`text-[10px] px-1.5 py-0 ${imp.bg} ${imp.color} border`}>
                {imp.label} Impact
              </Badge>
              {decision.requires_client_approval && (
                <Badge variant="outline" className="text-[10px] px-1.5 py-0 bg-violet-500/15 text-violet-400">
                  Client Approval
                </Badge>
              )}
            </div>
            <h4 className="text-sm font-medium text-foreground">{decision.title}</h4>
            <p className="text-xs text-muted-foreground mt-1 line-clamp-2">{decision.description}</p>
            <div className="flex items-center gap-3 mt-1.5 text-[11px] text-muted-foreground">
              <span>Proposed by {decision.proposed_by}</span>
              <span>· {timeAgo(decision.proposed_at)}</span>
              {decision.issue_number && <span>· Linked: {decision.issue_number}</span>}
              {(decision.comment_count ?? 0) > 0 && (
                <span className="flex items-center gap-0.5">
                  <MessageSquare className="w-3 h-3" /> {decision.comment_count}
                </span>
              )}
            </div>
          </div>

          {/* Actions based on status */}
          <div className="flex items-center gap-1 flex-shrink-0">
            {decision.status === 'draft' && (
              <Button size="sm" variant="outline" className="h-7 text-xs" onClick={onSubmit}>
                Submit
              </Button>
            )}
            {decision.status === 'pending_approval' && (
              <>
                <Button size="sm" variant="outline" className="h-7 text-xs text-emerald-400"
                  onClick={() => onApprove('')}>
                  Approve
                </Button>
                <Button size="sm" variant="outline" className="h-7 text-xs text-red-400"
                  onClick={() => onReject('')}>
                  Reject
                </Button>
              </>
            )}
            {decision.status === 'approved' && (
              <Button size="sm" variant="outline" className="h-7 text-xs" onClick={onImplement}>
                Mark Implemented
              </Button>
            )}

            {/* More actions dropdown with delete */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="sm" className="h-7 w-7 p-0">
                  <MoreHorizontal className="w-4 h-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-48">
                <DropdownMenuItem onClick={() => {/* TODO: view detail */}}>
                  <Eye className="w-3.5 h-3.5 mr-2" /> View Details
                </DropdownMenuItem>
                {canDelete && (
                  <>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem
                      className="text-red-500 focus:text-red-500 focus:bg-red-500/10"
                      onClick={() => onDelete(decision)}
                    >
                      <Trash2 className="w-3.5 h-3.5 mr-2" /> Delete Decision
                    </DropdownMenuItem>
                  </>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

// ── Delete Decision Confirmation Dialog ─────────────────────────────────────

function DeleteDecisionDialog({ decision, open, onClose, onConfirm, isDeleting }: {
  decision: DecisionResponse | null;
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
  isDeleting: boolean;
}) {
  if (!decision) return null;

  return (
    <Dialog open={open} onOpenChange={(v: boolean) => !v && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-full bg-red-500/10 flex items-center justify-center">
              <Trash2 className="w-4 h-4 text-red-500" />
            </div>
            Delete Decision
          </DialogTitle>
          <DialogDescription>
            This will permanently remove the decision from governance records.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="rounded-lg border border-border bg-muted/30 p-3">
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-mono text-muted-foreground">{decision.decision_number}</span>
              <Badge variant="outline" className="text-[10px] px-1.5 py-0">
                {DECISION_STATUS_CONFIG[decision.status]?.label ?? decision.status}
              </Badge>
            </div>
            <p className="text-sm font-medium text-foreground">{decision.title}</p>
            <p className="text-xs text-muted-foreground mt-1 line-clamp-2">{decision.description}</p>
          </div>
          <div className="bg-amber-500/10 border border-amber-500/20 rounded-lg p-3">
            <p className="text-xs text-amber-600 dark:text-amber-400">
              <strong>Note:</strong> This is a soft delete for audit trail purposes. 
              The decision record will be marked as deleted but retained in the system history.
            </p>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={isDeleting}>
            Cancel
          </Button>
          <Button
            variant="destructive"
            onClick={onConfirm}
            disabled={isDeleting}
          >
            {isDeleting ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Trash2 className="w-4 h-4 mr-2" />}
            Delete Decision
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Create Issue Dialog ─────────────────────────────────────────────────────

function CreateIssueDialog({ open, onClose, onCreate, isCreating, currentUsername, users, projectId }: {
  open: boolean;
  onClose: () => void;
  onCreate: (data: IssueCreate) => void;
  isCreating: boolean;
  currentUsername: string;
  users: Array<{ id: string; full_name: string; username: string }>;
  projectId: string;
}) {
  const [form, setForm] = useState({
    title: '', description: '', issue_type: 'data_quality' as IssueType,
    severity: 'medium' as IssueSeverity, priority: 3, assigned_to: '',
  });

  const handleSubmit = () => {
    if (!form.title.trim() || !form.description.trim()) return;
    onCreate({
      ...form,
      project_id: projectId,
      raised_by: currentUsername,
      source: 'manual',
      assigned_to: form.assigned_to || undefined,
    });
    setForm({ title: '', description: '', issue_type: 'data_quality', severity: 'medium', priority: 3, assigned_to: '' });
  };

  return (
    <Dialog open={open} onOpenChange={(v: boolean) => !v && onClose()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Raise New Issue</DialogTitle>
          <DialogDescription>Create a new issue for tracking and resolution</DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <Input placeholder="Issue title *" value={form.title}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => setForm(p => ({ ...p, title: e.target.value }))} />
          <textarea placeholder="Description *" value={form.description}
            onChange={(e) => setForm(p => ({ ...p, description: e.target.value }))}
            className="w-full min-h-[80px] rounded-md border border-input bg-background px-3 py-2 text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <Select value={form.issue_type}
              onValueChange={(v: string) => setForm(p => ({ ...p, issue_type: v as IssueType }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Type" /></SelectTrigger>
              <SelectContent>
                {(Object.keys(ISSUE_TYPE_CONFIG) as IssueType[]).map(t => (
                  <SelectItem key={t} value={t}>{ISSUE_TYPE_CONFIG[t].icon} {ISSUE_TYPE_CONFIG[t].label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={form.severity}
              onValueChange={(v: string) => setForm(p => ({ ...p, severity: v as IssueSeverity }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Severity" /></SelectTrigger>
              <SelectContent>
                {(Object.keys(SEVERITY_CONFIG) as IssueSeverity[]).map(s => (
                  <SelectItem key={s} value={s}>{SEVERITY_CONFIG[s].label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={form.assigned_to || 'unassigned'}
              onValueChange={(v: string) => setForm(p => ({ ...p, assigned_to: v === 'unassigned' ? '' : v }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Assign to" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="unassigned">Unassigned</SelectItem>
                {users.map(u => (
                  <SelectItem key={u.id} value={u.username}>{u.full_name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={String(form.priority)}
              onValueChange={(v: string) => setForm(p => ({ ...p, priority: parseInt(v, 10) }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Priority" /></SelectTrigger>
              <SelectContent>
                {[1, 2, 3, 4, 5].map(p => (
                  <SelectItem key={p} value={String(p)}>P{p} {p === 1 ? '(Highest)' : p === 5 ? '(Lowest)' : ''}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={isCreating || !form.title.trim() || !form.description.trim()}>
            {isCreating ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Plus className="w-4 h-4 mr-2" />}
            Create Issue
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Create Decision Dialog ──────────────────────────────────────────────────

function CreateDecisionDialog({ open, onClose, onCreate, isCreating, currentUsername, projectId }: {
  open: boolean;
  onClose: () => void;
  onCreate: (data: DecisionCreate) => void;
  isCreating: boolean;
  currentUsername: string;
  projectId: string;
}) {
  const [form, setForm] = useState({
    title: '', description: '', decision_type: 'business_rule' as DecisionType,
    impact: 'medium' as DecisionImpact, rationale: '',
    requires_client_approval: false,
  });

  const handleSubmit = () => {
    if (!form.title.trim() || !form.description.trim()) return;
    onCreate({
      ...form,
      project_id: projectId,
      proposed_by: currentUsername,
      rationale: form.rationale || undefined,
    });
    setForm({ title: '', description: '', decision_type: 'business_rule', impact: 'medium', rationale: '', requires_client_approval: false });
  };

  return (
    <Dialog open={open} onOpenChange={(v: boolean) => !v && onClose()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Log Decision</DialogTitle>
          <DialogDescription>Document a decision for governance tracking</DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <Input placeholder="Decision title *" value={form.title}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => setForm(p => ({ ...p, title: e.target.value }))} />
          <textarea placeholder="Description *" value={form.description}
            onChange={(e) => setForm(p => ({ ...p, description: e.target.value }))}
            className="w-full min-h-[80px] rounded-md border border-input bg-background px-3 py-2 text-sm" />
          <textarea placeholder="Rationale / Justification" value={form.rationale}
            onChange={(e) => setForm(p => ({ ...p, rationale: e.target.value }))}
            className="w-full min-h-[60px] rounded-md border border-input bg-background px-3 py-2 text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <Select value={form.decision_type}
              onValueChange={(v: string) => setForm(p => ({ ...p, decision_type: v as DecisionType }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Type" /></SelectTrigger>
              <SelectContent>
                {(['data_mapping','business_rule','validation_rule','transformation_logic','data_quality','enrichment','deduplication','exception_handling','technical','project_deletion','other'] as DecisionType[]).map(t => (
                  <SelectItem key={t} value={t}>{t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={form.impact}
              onValueChange={(v: string) => setForm(p => ({ ...p, impact: v as DecisionImpact }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Impact" /></SelectTrigger>
              <SelectContent>
                {(Object.keys(IMPACT_CONFIG) as DecisionImpact[]).map(i => (
                  <SelectItem key={i} value={i}>{IMPACT_CONFIG[i].label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.requires_client_approval}
              onChange={(e) => setForm(p => ({ ...p, requires_client_approval: e.target.checked }))}
              className="rounded" />
            Requires client approval
          </label>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={isCreating || !form.title.trim() || !form.description.trim()}>
            {isCreating ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Stamp className="w-4 h-4 mr-2" />}
            Log Decision
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Bulk Action Dialog ──────────────────────────────────────────────────────

function BulkActionDialog({ type, selectedCount, onClose, onBulkStatus, onBulkAssign, isPending, users }: {
  type: 'status' | 'assign' | null;
  selectedCount: number;
  onClose: () => void;
  onBulkStatus: (status: IssueStatus, comment?: string) => void;
  onBulkAssign: (assignedTo: string, comment?: string) => void;
  isPending: boolean;
  users: Array<{ id: string; full_name: string; username: string }>;
}) {
  const [bulkStatus, setBulkStatus] = useState<IssueStatus>('in_progress');
  const [bulkAssignee, setBulkAssignee] = useState('');
  const [bulkComment, setBulkComment] = useState('');

  if (!type) return null;

  return (
    <Dialog open={!!type} onOpenChange={(v: boolean) => !v && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>
            {type === 'status' ? 'Bulk Status Update' : 'Bulk Assign'}
          </DialogTitle>
          <DialogDescription>
            Apply to {selectedCount} selected issue{selectedCount > 1 ? 's' : ''}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          {type === 'status' && (
            <Select value={bulkStatus} onValueChange={(v: string) => setBulkStatus(v as IssueStatus)}>
              <SelectTrigger><SelectValue placeholder="New status" /></SelectTrigger>
              <SelectContent>
                {(Object.keys(ISSUE_STATUS_CONFIG) as IssueStatus[]).map(s => (
                  <SelectItem key={s} value={s}>{ISSUE_STATUS_CONFIG[s].label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
          {type === 'assign' && (
            <Select value={bulkAssignee} onValueChange={setBulkAssignee}>
              <SelectTrigger><SelectValue placeholder="Assign to..." /></SelectTrigger>
              <SelectContent>
                {users.map(u => (
                  <SelectItem key={u.id} value={u.username}>{u.full_name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
          <Input placeholder="Optional comment..." value={bulkComment}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => setBulkComment(e.target.value)} />
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={() => {
            if (type === 'status') onBulkStatus(bulkStatus, bulkComment || undefined);
            if (type === 'assign' && bulkAssignee) onBulkAssign(bulkAssignee, bulkComment || undefined);
          }} disabled={isPending || (type === 'assign' && !bulkAssignee)}>
            {isPending ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : null}
            Apply to {selectedCount} issues
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Task Row ────────────────────────────────────────────────────────────────

function TaskRow({ task, onQuickStatus, users, onAssign, onDelete }: {
  task: TaskResponse;
  onQuickStatus: (id: string, status: TaskStatus) => void;
  users: Array<{ id: string; full_name: string; username: string; email: string }>;
  onAssign: (assignedTo: string) => void;
  onDelete: () => void;
}) {
  const st = TASK_STATUS_CONFIG[task.status] ?? TASK_STATUS_CONFIG.todo;
  const tp = TASK_TYPE_CONFIG[task.task_type] ?? TASK_TYPE_CONFIG.other;

  return (
    <Card className="hover:bg-muted/30 transition-colors">
      <CardContent className="p-3">
        <div className="flex items-start gap-2">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-mono text-muted-foreground">{task.task_number}</span>
              <Badge variant="outline" className={`text-[10px] px-1.5 py-0 ${st.bg} ${st.color}`}>
                {st.label}
              </Badge>
              <span className="text-[10px] text-muted-foreground">{tp.icon} {tp.label}</span>
              {task.priority <= 2 && (
                <Badge variant="outline" className="text-[10px] px-1.5 py-0 bg-red-500/15 text-red-400 border-red-500/20">
                  P{task.priority}
                </Badge>
              )}
            </div>
            <h4 className="text-sm font-medium text-foreground truncate">{task.title}</h4>
            <div className="flex items-center gap-3 mt-1 text-[11px] text-muted-foreground">
              {task.project_name && <span className="truncate max-w-[120px]">{task.project_name}</span>}
              {task.wave_name && <span>· {task.wave_name}</span>}
              <span className="flex items-center gap-0.5">
                <User className="w-3 h-3" /> {task.assigned_to ?? 'Unassigned'}
              </span>
              {task.due_date && (
                <span className="flex items-center gap-0.5">
                  <Calendar className="w-3 h-3" /> {new Date(task.due_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                </span>
              )}
              {task.completion_percentage > 0 && (
                <span className="flex items-center gap-1">
                  <div className="w-12 h-1.5 bg-muted rounded-full overflow-hidden">
                    <div className="h-full bg-emerald-500 rounded-full" style={{ width: `${task.completion_percentage}%` }} />
                  </div>
                  <span className="text-[10px]">{task.completion_percentage}%</span>
                </span>
              )}
              {(task.comment_count ?? 0) > 0 && (
                <span className="flex items-center gap-0.5">
                  <MessageSquare className="w-3 h-3" /> {task.comment_count}
                </span>
              )}
              {(task.sub_task_count ?? 0) > 0 && (
                <span className="flex items-center gap-0.5">
                  <ListTodo className="w-3 h-3" /> {task.sub_task_count} sub
                </span>
              )}
              {task.tags && task.tags.length > 0 && (
                <span className="flex items-center gap-0.5">
                  <Tag className="w-3 h-3" /> {task.tags.slice(0, 2).join(', ')}
                </span>
              )}
            </div>
          </div>

          {/* Quick actions dropdown */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="h-7 w-7 p-0"
                onClick={(e: React.MouseEvent) => e.stopPropagation()}>
                <MoreHorizontal className="w-4 h-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-48">
              <DropdownMenuItem onClick={() => onQuickStatus(task.id, 'in_progress')}>
                <ArrowRight className="w-3.5 h-3.5 mr-2" /> Start Progress
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => onQuickStatus(task.id, 'in_review')}>
                <Eye className="w-3.5 h-3.5 mr-2" /> Send to Review
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => onQuickStatus(task.id, 'done')}>
                <CheckCircle2 className="w-3.5 h-3.5 mr-2" /> Mark Done
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => onQuickStatus(task.id, 'blocked')}>
                <X className="w-3.5 h-3.5 mr-2" /> Mark Blocked
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              {users.slice(0, 5).map(u => (
                <DropdownMenuItem key={u.id} onClick={() => onAssign(u.username)}>
                  <User className="w-3.5 h-3.5 mr-2" /> Assign → {u.full_name}
                </DropdownMenuItem>
              ))}
              <DropdownMenuSeparator />
              <DropdownMenuItem className="text-red-500 focus:text-red-500 focus:bg-red-500/10" onClick={onDelete}>
                <Trash2 className="w-3.5 h-3.5 mr-2" /> Delete Task
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </CardContent>
    </Card>
  );
}

// ── Create Task Dialog ──────────────────────────────────────────────────────

function CreateTaskDialog({ open, onClose, onCreate, isCreating, currentUsername, users, projectId }: {
  open: boolean;
  onClose: () => void;
  onCreate: (data: TaskCreate) => void;
  isCreating: boolean;
  currentUsername: string;
  users: Array<{ id: string; full_name: string; username: string }>;
  projectId: string;
}) {
  const [form, setForm] = useState({
    title: '', description: '', task_type: 'data_mapping' as TaskType,
    priority: 3, assigned_to: '', due_date: '',
  });

  const handleSubmit = () => {
    if (!form.title.trim() || !form.description.trim()) return;
    onCreate({
      ...form,
      project_id: projectId,
      created_by: currentUsername,
      assigned_to: form.assigned_to || undefined,
      due_date: form.due_date || undefined,
    });
    setForm({ title: '', description: '', task_type: 'data_mapping', priority: 3, assigned_to: '', due_date: '' });
  };

  return (
    <Dialog open={open} onOpenChange={(v: boolean) => !v && onClose()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Create New Task</DialogTitle>
          <DialogDescription>Add a task for tracking and assignment</DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <Input placeholder="Task title *" value={form.title}
            onChange={(e: React.ChangeEvent<HTMLInputElement>) => setForm(p => ({ ...p, title: e.target.value }))} />
          <textarea placeholder="Description *" value={form.description}
            onChange={(e) => setForm(p => ({ ...p, description: e.target.value }))}
            className="w-full min-h-[80px] rounded-md border border-input bg-background px-3 py-2 text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <Select value={form.task_type}
              onValueChange={(v: string) => setForm(p => ({ ...p, task_type: v as TaskType }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Type" /></SelectTrigger>
              <SelectContent>
                {(Object.keys(TASK_TYPE_CONFIG) as TaskType[]).map(t => (
                  <SelectItem key={t} value={t}>{TASK_TYPE_CONFIG[t].icon} {TASK_TYPE_CONFIG[t].label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={String(form.priority)}
              onValueChange={(v: string) => setForm(p => ({ ...p, priority: parseInt(v, 10) }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Priority" /></SelectTrigger>
              <SelectContent>
                {[1, 2, 3, 4, 5].map(p => (
                  <SelectItem key={p} value={String(p)}>P{p} {p === 1 ? '(Highest)' : p === 5 ? '(Lowest)' : ''}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={form.assigned_to || 'unassigned'}
              onValueChange={(v: string) => setForm(p => ({ ...p, assigned_to: v === 'unassigned' ? '' : v }))}>
              <SelectTrigger className="text-xs"><SelectValue placeholder="Assign to" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="unassigned">Unassigned</SelectItem>
                {users.map(u => (
                  <SelectItem key={u.id} value={u.username}>{u.full_name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Input type="date" value={form.due_date}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => setForm(p => ({ ...p, due_date: e.target.value }))}
              className="text-xs" placeholder="Due date" />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={isCreating || !form.title.trim() || !form.description.trim()}>
            {isCreating ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <ListTodo className="w-4 h-4 mr-2" />}
            Create Task
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ============================================================================
// DASHBOARD TAB (SESSION 7)
// ============================================================================

const AGING_BUCKET_COLORS: Record<string, string> = {
  '0-24h': 'bg-emerald-500',
  '1-3d':  'bg-lime-500',
  '3-7d':  'bg-amber-500',
  '7-14d': 'bg-orange-500',
  '14d+':  'bg-red-500',
};

function DashboardTab({ dashStats, agingSummary, workloadData, searchQuery, onSearchChange,
  searchResults, onNavigateToItem, issueStats, decisionStats, taskStats }: {
  dashStats: { combined: { total_items: number; open_items: number; overdue_items: number; resolved_items: number; resolution_rate: number } } | null;
  agingSummary: { buckets: Record<string, number>; total_open: number; total_breached: number } | null;
  workloadData: AssigneeWorkload[];
  searchQuery: string;
  onSearchChange: (q: string) => void;
  searchResults: UnifiedSearchResult[];
  onNavigateToItem: (itemType: string, itemId: string) => void;
  issueStats: { total_issues?: number; by_status?: Record<string, number> } | null;
  decisionStats: { total_decisions?: number; by_status?: Record<string, number> } | null;
  taskStats: { total_tasks?: number; by_status?: Record<string, number> } | null;
}) {
  const combined = dashStats?.combined;
  const maxBucket = agingSummary
    ? Math.max(...Object.values(agingSummary.buckets), 1)
    : 1;

  return (
    <div className="space-y-5">
      {/* ── Unified Search ──────────────────────────────────────────────── */}
      <div className="relative max-w-[480px]">
        <Search className="absolute left-2.5 top-2.5 w-4 h-4 text-muted-foreground" />
        <Input
          placeholder="Search across all issues, decisions, tasks..."
          className="pl-9 h-9 text-sm"
          value={searchQuery}
          onChange={(e: React.ChangeEvent<HTMLInputElement>) => onSearchChange(e.target.value)}
        />
        {searchQuery.length >= 2 && searchResults.length > 0 && (
          <div className="absolute top-10 left-0 right-0 z-50 bg-popover border rounded-md shadow-lg max-h-[280px] overflow-y-auto">
            {searchResults.slice(0, 10).map(r => (
              <button
                key={`${r.item_type}-${r.item_id}`}
                className="w-full flex items-center gap-2 px-3 py-2 text-xs hover:bg-muted/50 text-left"
                onClick={() => { onNavigateToItem(r.item_type, r.item_id); onSearchChange(''); }}
              >
                <Badge variant="outline" className="text-[9px] px-1 py-0">
                  {r.item_type === 'issue' ? 'ISS' : r.item_type === 'decision' ? 'DEC' : 'TSK'}
                </Badge>
                <span className="font-mono text-muted-foreground">{r.item_number}</span>
                <span className="truncate flex-1 text-foreground">{r.title}</span>
                <span className="text-muted-foreground">{r.status}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* ── KPI Cards ──────────────────────────────────────────────────── */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Card>
          <CardContent className="p-3">
            <div className="flex items-center gap-2 mb-1">
              <BarChart3 className="w-4 h-4 text-blue-400" />
              <span className="text-xs text-muted-foreground">Total Open Items</span>
            </div>
            <div className="text-2xl font-bold text-foreground">{combined?.open_items ?? 0}</div>
            <p className="text-[10px] text-muted-foreground mt-0.5">
              of {combined?.total_items ?? 0} total
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3">
            <div className="flex items-center gap-2 mb-1">
              <Timer className="w-4 h-4 text-red-400" />
              <span className="text-xs text-muted-foreground">SLA Breaches</span>
            </div>
            <div className={`text-2xl font-bold ${(agingSummary?.total_breached ?? 0) > 0 ? 'text-red-400' : 'text-foreground'}`}>
              {agingSummary?.total_breached ?? 0}
            </div>
            <p className="text-[10px] text-muted-foreground mt-0.5">
              of {agingSummary?.total_open ?? 0} open items
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3">
            <div className="flex items-center gap-2 mb-1">
              <TrendingUp className="w-4 h-4 text-emerald-400" />
              <span className="text-xs text-muted-foreground">Resolution Rate</span>
            </div>
            <div className="text-2xl font-bold text-foreground">{combined?.resolution_rate ?? 0}%</div>
            <p className="text-[10px] text-muted-foreground mt-0.5">
              {combined?.resolved_items ?? 0} resolved
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3">
            <div className="flex items-center gap-2 mb-1">
              <Clock className="w-4 h-4 text-amber-400" />
              <span className="text-xs text-muted-foreground">Overdue Items</span>
            </div>
            <div className={`text-2xl font-bold ${(combined?.overdue_items ?? 0) > 0 ? 'text-amber-400' : 'text-foreground'}`}>
              {combined?.overdue_items ?? 0}
            </div>
            <p className="text-[10px] text-muted-foreground mt-0.5">past due date</p>
          </CardContent>
        </Card>
      </div>

      {/* ── Aging Summary + Status Breakdown ───────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Aging Buckets */}
        <Card>
          <CardContent className="p-4">
            <h4 className="text-sm font-semibold text-foreground mb-3 flex items-center gap-2">
              <Clock className="w-4 h-4 text-muted-foreground" /> Aging Distribution
            </h4>
            {agingSummary ? (
              <div className="space-y-2">
                {Object.entries(agingSummary.buckets).map(([bucket, count]) => (
                  <div key={bucket} className="flex items-center gap-2">
                    <span className="w-12 text-xs text-muted-foreground text-right">{bucket}</span>
                    <div className="flex-1 h-5 bg-muted/30 rounded-sm overflow-hidden">
                      <div
                        className={`h-full rounded-sm ${AGING_BUCKET_COLORS[bucket] ?? 'bg-blue-500'} transition-all`}
                        style={{ width: `${Math.max((count / maxBucket) * 100, count > 0 ? 4 : 0)}%` }}
                      />
                    </div>
                    <span className="w-8 text-xs text-foreground text-right font-medium">{count}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-muted-foreground text-center py-4">No aging data available</p>
            )}
          </CardContent>
        </Card>

        {/* Status Breakdown */}
        <Card>
          <CardContent className="p-4">
            <h4 className="text-sm font-semibold text-foreground mb-3 flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-muted-foreground" /> By Status
            </h4>
            <div className="grid grid-cols-3 gap-4">
              {/* Issues */}
              <div>
                <p className="text-xs font-medium text-foreground mb-2">Issues ({issueStats?.total_issues ?? 0})</p>
                <div className="space-y-1">
                  {issueStats?.by_status && Object.entries(issueStats.by_status)
                    .filter(([, c]) => c > 0)
                    .map(([status, count]) => (
                      <div key={status} className="flex items-center justify-between text-[11px]">
                        <span className={ISSUE_STATUS_CONFIG[status as IssueStatus]?.color ?? 'text-muted-foreground'}>
                          {ISSUE_STATUS_CONFIG[status as IssueStatus]?.label ?? status}
                        </span>
                        <span className="text-foreground font-medium">{count}</span>
                      </div>
                    ))}
                </div>
              </div>
              {/* Decisions */}
              <div>
                <p className="text-xs font-medium text-foreground mb-2">Decisions ({decisionStats?.total_decisions ?? 0})</p>
                <div className="space-y-1">
                  {decisionStats?.by_status && Object.entries(decisionStats.by_status)
                    .filter(([, c]) => c > 0)
                    .map(([status, count]) => (
                      <div key={status} className="flex items-center justify-between text-[11px]">
                        <span className={DECISION_STATUS_CONFIG[status as DecisionStatus]?.color ?? 'text-muted-foreground'}>
                          {DECISION_STATUS_CONFIG[status as DecisionStatus]?.label ?? status}
                        </span>
                        <span className="text-foreground font-medium">{count}</span>
                      </div>
                    ))}
                </div>
              </div>
              {/* Tasks */}
              <div>
                <p className="text-xs font-medium text-foreground mb-2">Tasks ({taskStats?.total_tasks ?? 0})</p>
                <div className="space-y-1">
                  {taskStats?.by_status && Object.entries(taskStats.by_status)
                    .filter(([, c]) => c > 0)
                    .map(([status, count]) => (
                      <div key={status} className="flex items-center justify-between text-[11px]">
                        <span className={TASK_STATUS_CONFIG[status as TaskStatus]?.color ?? 'text-muted-foreground'}>
                          {TASK_STATUS_CONFIG[status as TaskStatus]?.label ?? status}
                        </span>
                        <span className="text-foreground font-medium">{count}</span>
                      </div>
                    ))}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* ── Assignee Workload Table ────────────────────────────────────── */}
      <Card>
        <CardContent className="p-4">
          <h4 className="text-sm font-semibold text-foreground mb-3 flex items-center gap-2">
            <Users className="w-4 h-4 text-muted-foreground" /> Assignee Workload
          </h4>
          {workloadData.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b text-muted-foreground">
                    <th className="text-left py-2 pr-3 font-medium">Assignee</th>
                    <th className="text-center py-2 px-2 font-medium">Issues</th>
                    <th className="text-center py-2 px-2 font-medium">Decisions</th>
                    <th className="text-center py-2 px-2 font-medium">Tasks</th>
                    <th className="text-center py-2 px-2 font-medium">Overdue</th>
                    <th className="text-right py-2 pl-2 font-medium">Est. Hours</th>
                  </tr>
                </thead>
                <tbody>
                  {workloadData.map(w => (
                    <tr key={w.assignee} className="border-b border-muted/30 hover:bg-muted/20">
                      <td className="py-2 pr-3 text-foreground font-medium flex items-center gap-1.5">
                        <User className="w-3 h-3 text-muted-foreground" />
                        {w.assignee}
                      </td>
                      <td className="text-center py-2 px-2">{w.issue_count}</td>
                      <td className="text-center py-2 px-2">{w.decision_count}</td>
                      <td className="text-center py-2 px-2">{w.task_count}</td>
                      <td className={`text-center py-2 px-2 ${w.overdue_count > 0 ? 'text-red-400 font-medium' : ''}`}>
                        {w.overdue_count}
                      </td>
                      <td className="text-right py-2 pl-2">
                        {w.total_estimated_hours > 0 ? `${w.total_estimated_hours.toFixed(1)}h` : '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-xs text-muted-foreground text-center py-6">
              No workload data available. Assign items to team members to see distribution.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
