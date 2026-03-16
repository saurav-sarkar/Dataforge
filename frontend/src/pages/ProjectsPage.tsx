// ============================================================================
// DataForge AI — ProjectsPage.tsx
// Complete Project Management UI using shadcn/ui + lucide-react + Tailwind CSS
// ============================================================================

import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import { useQueries } from '@tanstack/react-query';
import {
  FolderOpen, Waves, Building2, Plus, Search, Pencil,
  Trash2, RefreshCw, ChevronDown, ChevronRight, Info, BarChart3,
  GitBranch, Loader2, FileText, Box, Target,
  Settings, Link, BookOpen, Users, Zap, GripVertical,
  CheckCircle2, XCircle, Plug, Shield, AlertTriangle, Save, Radar,
} from 'lucide-react';

// ── shadcn/ui components
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import { Switch } from '@/components/ui/switch';

// ── Hooks and types (from project-specific files)
import {
  useProjects, useProjectStats, useERPSystems,
  useCreateProject, useUpdateProject,
  useAddProjectERPSystem, useRemoveProjectERPSystem,
  useWaves, useCreateWave, useUpdateWave, useDeleteWave,
  useOpCos, useOpCoHierarchy, useCreateOpCo, useUpdateOpCo, useDeleteOpCo,
  useCreateDataset, useUpdateDataset, useDeleteDataset,
  useFiles,
  useOracleEndpoints, useOracleConfigs, useTestOracleConnection, useTestOracleEndpoint, useProjectERPSystems, useEndpointSummary,
  useDeleteOracleConfig, useDeleteOracleEndpoint, useBulkConfigureEndpoints,
  useProjectRules, useUpdateProjectRule,
  useApprovalRules, useRoleAssignments,
  useDeletionDecision, useCreateDecision,
} from '@/hooks/useProjectData';
import { useAuth } from '@/contexts/AuthContext';

import type {
  ProjectResponse, ProjectCreate, ProjectUpdate,
  WaveResponse, WaveCreate, WaveUpdate,
  OperatingCompanyCreate, OperatingCompanyUpdate, OperatingCompanyTree,
  DatasetResponse, DatasetCreate, DatasetUpdate,
  ERPSystemResponse,
  ProjectRuleResponse,
  ProjectERPSystemResponse,
  OracleAPIConfigResponse,
  OracleFusionEndpointResponse,
  EndpointModuleSummary, EndpointEntitySummary,
} from '@/lib/project-types';

import { CredentialDialog } from '@/components/project-settings/CredentialDialog';
import { EndpointConfigDialog } from '@/components/project-settings/EndpointConfigDialog';
import { DiscoveryDialog } from '@/components/project-settings/DiscoveryDialog';
import { ORACLE_ENDPOINT_TEMPLATES } from '@/lib/oracle-endpoint-templates';

import { useToast } from '@/hooks/use-toast';
import { waveEntityApi } from '@/lib/wave-scope-api';
import type { WaveEntityAssignment } from '@/lib/wave-scope-api';

import {
  PROJECT_STATUS_CONFIG, WAVE_STATUS_CONFIG,
  DECISION_STATUS_CONFIG,
} from '@/lib/project-types';
import { PROCESSING_STATUS_CONFIG } from '@/lib/files-types';

// ── Wave Detail sub-page
import WaveDetailPage from '@/pages/projects/WaveDetailPage';
import ProjectRulesTab from '@/pages/projects/ProjectRulesTab';

// ─── Utility Functions ──────────────────────────────────────────────────────

const fmtDate = (d?: string | null): string =>
  d ? new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : '—';

const fmtDateTime = (d?: string | null): string =>
  d ? new Date(d).toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—';

/** Generate human-readable project code: YYMMDD-ACRO-X9Z */
const generateProjectCode = (projectName: string): string => {
  const now = new Date();
  const yy = String(now.getFullYear()).slice(-2);
  const mm = String(now.getMonth() + 1).padStart(2, '0');
  const dd = String(now.getDate()).padStart(2, '0');
  const datePart = `${yy}${mm}${dd}`;
  
  // Generate acronym from project name (first letter of each word, max 4 chars)
  const words = projectName.trim().split(/\s+/).filter(Boolean);
  let acronym = words.map(w => w[0]?.toUpperCase() || '').join('').slice(0, 4);
  if (acronym.length < 2) acronym = (projectName.slice(0, 4) || 'PROJ').toUpperCase();
  
  // Random 3-char alphanumeric suffix for uniqueness
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // No confusing chars like 0/O, 1/I/L
  const suffix = Array.from({ length: 3 }, () => chars[Math.floor(Math.random() * chars.length)]).join('');
  
  return `${datePart}-${acronym}-${suffix}`;
};

// ─── Status Badge Component ─────────────────────────────────────────────────

interface StatusBadgeProps {
  status: string;
  config: Record<string, { label: string; color: string }>;
}

function StatusBadge({ status, config }: StatusBadgeProps) {
  const cfg = config[status] ?? { label: status, color: '#9e9e9e' };
  return (
    <Badge
      variant="outline"
      className="font-semibold text-xs"
      style={{
        backgroundColor: `${cfg.color}20`,
        color: cfg.color,
        borderColor: `${cfg.color}50`,
      }}
    >
      {cfg.label}
    </Badge>
  );
}

// ─── Delete Confirmation Dialog ─────────────────────────────────────────────

interface DeleteDialogProps {
  open: boolean;
  title: string;
  description: string;
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

function DeleteDialog({ open, title, description, loading, onConfirm, onCancel }: DeleteDialogProps) {
  return (
    <AlertDialog open={open} onOpenChange={(isOpen: boolean) => !isOpen && onCancel()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription>{description}</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={loading}>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={onConfirm}
            disabled={loading}
            className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Delete'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

// ─── Project Dialog (Create/Edit) ───────────────────────────────────────────

interface ProjectDialogProps {
  open: boolean;
  project?: ProjectResponse | null;
  erpSystems: ERPSystemResponse[];
  onClose: () => void;
  onSave: (data: ProjectCreate | ProjectUpdate, selectedERPSystemIds: string[]) => void;
  saving?: boolean;
}

function ProjectDialog({ open, project, erpSystems, onClose, onSave, saving }: ProjectDialogProps) {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [client, setClient] = useState('');
  const [desc, setDesc] = useState('');
  const defaultGoLive = new Date(Date.now() + 90 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];
  const todayStr = new Date().toISOString().split('T')[0];

  const [selectedSystems, setSelectedSystems] = useState<string[]>([]);
  const [goLive, setGoLive] = useState(defaultGoLive);
  const [status, setStatus] = useState<string>('draft');
  const [codeManuallyEdited, setCodeManuallyEdited] = useState(false);

  // Danger zone state
  const [dangerOpen, setDangerOpen] = useState(false);
  const [deleteReason, setDeleteReason] = useState('');
  const [decisionCreated, setDecisionCreated] = useState(false);

  const { user } = useAuth();
  const isEdit = !!project;
  const isCancelled = project?.status === 'cancelled';

  // Fetch existing deletion decision for this project
  const { data: deletionDecision } = useDeletionDecision(isEdit ? project?.id : undefined);
  const createDecision = useCreateDecision();

  const hasPendingDeletion = !!deletionDecision && (
    deletionDecision.status === 'draft' ||
    deletionDecision.status === 'pending_approval' ||
    deletionDecision.status === 'approved'
  );

  // Reset form when dialog opens or project changes
  const resetForm = () => {
    setCode(project?.project_code ?? '');
    setName(project?.project_name ?? '');
    setClient(project?.client_name ?? '');
    setDesc(project?.description ?? '');
    setSelectedSystems(
      project?.erp_systems?.map((s) => s.erp_system_id) ?? []
    );
    const goLiveDate = project?.go_live_date
      ? (project.go_live_date.includes('T')
          ? project.go_live_date.split('T')[0]
          : project.go_live_date)
      : '';
    setGoLive(goLiveDate || defaultGoLive);
    setStatus(project?.status ?? 'draft');
    setCodeManuallyEdited(!!project);
    setDangerOpen(false);
    setDeleteReason('');
    setDecisionCreated(false);
  };

  // Trigger reset when dialog opens (ensures defaults apply for Create)
  useEffect(() => {
    if (open) resetForm();
  }, [open, project]);

  const handleNameChange = (newName: string) => {
    setName(newName);
    if (!project && !codeManuallyEdited && newName.trim().length >= 2) {
      setCode(generateProjectCode(newName));
    }
  };

  const handleCodeChange = (newCode: string) => {
    setCode(newCode);
    setCodeManuallyEdited(true);
  };

  const handleSubmit = () => {
    // Derive display name from first selected system
    const primarySystem = erpSystems.find((s) => selectedSystems.includes(s.id));
    const targetSystemName = primarySystem?.system_name || undefined;

    if (isEdit) {
      onSave({
        project_name: name || undefined,
        client_name: client || undefined,
        description: desc || undefined,
        target_system: targetSystemName,
        go_live_date: goLive || undefined,
        status: status as ProjectUpdate['status'],
      }, selectedSystems);
    } else {
      onSave({
        project_code: code,
        project_name: name,
        client_name: client || undefined,
        description: desc || undefined,
        target_system: targetSystemName,
        go_live_date: goLive || undefined,
        status: status as ProjectCreate['status'],
      }, selectedSystems);
    }
  };

  /** Create a Deletion Decision via the Governance module */
  const handleRequestDeletion = () => {
    if (!project || !deleteReason.trim()) return;
    createDecision.mutate({
      project_id: project.id,
      title: `Project Deletion Request — ${project.project_code}`,
      description: [
        `Request to permanently delete project "${project.project_name}" (${project.project_code}).`,
        '',
        `Reason: ${deleteReason.trim()}`,
        '',
        'This action is irrevocable. Once implemented by a Super User (after a mandatory 24-hour cooling-off period), ',
        'all project data including waves, operating companies, batches, files, mappings, and governance records will be permanently removed.',
      ].join('\n'),
      decision_type: 'project_deletion',
      impact: 'critical',
      rationale: deleteReason.trim(),
      alternatives_considered: ['Archive project instead', 'Keep in cancelled state for auditing'],
      requires_business_approval: true,
      requires_technical_approval: false,
      requires_client_approval: false,
      tags: ['project_deletion'],
      metadata: {
        deletion_target: 'project',
        project_id: project.id,
        project_code: project.project_code,
        project_name: project.project_name,
        requested_at: new Date().toISOString(),
      },
      proposed_by: user?.email || user?.username || 'Unknown',
    }, {
      onSuccess: () => setDecisionCreated(true),
    });
  };

  /** Format the 24-hour eligibility time from a decision */
  const getEligibleAt = (decisionDate: string) => {
    const eligible = new Date(new Date(decisionDate).getTime() + 24 * 60 * 60 * 1000);
    return eligible.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen: boolean) => { if (!isOpen) onClose(); else resetForm(); }}>
      <DialogContent className="sm:max-w-[550px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit Project' : 'Create Project'}</DialogTitle>
          <DialogDescription>
            {isEdit 
              ? `Update details for project ${project?.project_code}` 
              : 'Fill in the details to create a new project.'}
          </DialogDescription>
        </DialogHeader>

        {/* ── Pending Deletion Decision Banner ─────────────── */}
        {isEdit && hasPendingDeletion && deletionDecision && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
            <div className="flex items-start gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-600 mt-0.5 shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-amber-800">
                  Deletion Decision — {DECISION_STATUS_CONFIG[deletionDecision.status]?.label}
                </p>
                <p className="text-xs text-amber-700 mt-0.5">
                  Decision <span className="font-mono font-medium">{deletionDecision.decision_number}</span> raised by{' '}
                  <span className="font-medium">{deletionDecision.proposed_by}</span> on{' '}
                  {new Date(deletionDecision.proposed_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                </p>
                {deletionDecision.status === 'pending_approval' && (
                  <p className="text-xs text-amber-700 mt-1">
                    Awaiting Super User approval. Eligible for execution after{' '}
                    <span className="font-medium">{getEligibleAt(deletionDecision.proposed_at)}</span> (24-hour cooling-off).
                  </p>
                )}
                {deletionDecision.status === 'approved' && (
                  <p className="text-xs text-amber-700 mt-1">
                    Approved. Super User can execute permanent deletion from the{' '}
                    <span className="font-medium">Decisions</span> screen.
                  </p>
                )}
                <p className="text-[11px] text-amber-600 mt-2 italic">
                  This project is in governance review. Editing is disabled until the decision is resolved.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* ── Form Fields ─────────────────────────────────── */}
        <div className="grid gap-4 py-4">
          {/* Project Code */}
          <div className="grid gap-2">
            <Label htmlFor="code" className="flex items-center gap-2">
              Project Code
              {!isEdit && (
                <span className="text-xs text-muted-foreground font-normal">(auto-generated, editable)</span>
              )}
            </Label>
            {isEdit ? (
              <div className="flex items-center gap-2">
                <Input 
                  id="code" 
                  value={code} 
                  readOnly 
                  disabled
                  className="font-mono bg-muted"
                />
                <Badge variant="secondary" className="text-xs whitespace-nowrap">Read-only</Badge>
              </div>
            ) : (
              <Input 
                id="code" 
                value={code} 
                onChange={(e) => handleCodeChange(e.target.value)} 
                placeholder="250204-PROJ-A7X"
                className="font-mono"
              />
            )}
          </div>

          <div className="grid gap-2">
            <Label htmlFor="name">Project Name *</Label>
            <Input 
              id="name" 
              value={name} 
              onChange={(e) => handleNameChange(e.target.value)} 
              placeholder="My Project"
              autoFocus
              disabled={hasPendingDeletion}
            />
          </div>

          <div className="grid gap-2">
            <Label htmlFor="client">Client Name</Label>
            <Input 
              id="client" 
              value={client} 
              onChange={(e) => setClient(e.target.value)} 
              placeholder="Acme Corp"
              disabled={hasPendingDeletion}
            />
          </div>

          <div className="grid gap-2">
            <Label htmlFor="desc">Description</Label>
            <Textarea 
              id="desc" 
              value={desc} 
              onChange={(e) => setDesc(e.target.value)} 
              rows={3} 
              placeholder="Project description..."
              disabled={hasPendingDeletion}
            />
          </div>

          <div className="grid gap-2">
            <Label>Target Systems</Label>
            <div className="border rounded-md p-3 space-y-2 max-h-40 overflow-y-auto">
              {erpSystems.filter(s => s.is_active).length === 0 && (
                <p className="text-xs text-muted-foreground">No active ERP systems configured.</p>
              )}
              {erpSystems.filter(s => s.is_active).map((sys) => {
                const checked = selectedSystems.includes(sys.id);
                return (
                  <label key={sys.id} className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={checked}
                      disabled={hasPendingDeletion}
                      onChange={() => {
                        setSelectedSystems((prev) =>
                          checked ? prev.filter((id) => id !== sys.id) : [...prev, sys.id]
                        );
                      }}
                      className="rounded border-gray-300"
                    />
                    <span className="text-sm">{sys.system_name}</span>
                    <span className="text-xs text-muted-foreground">({sys.vendor})</span>
                  </label>
                );
              })}
            </div>
          </div>

          <div className="grid gap-2">
            <Label htmlFor="goLive">Go-Live Date</Label>
            <Input
              id="goLive"
              type="date"
              value={goLive}
              min={todayStr}
              onChange={(e) => setGoLive(e.target.value)}
              disabled={hasPendingDeletion}
            />
          </div>

          <div className="grid gap-2">
            <Label htmlFor="status">Status</Label>
            <Select value={status} onValueChange={setStatus} disabled={hasPendingDeletion}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {Object.entries(PROJECT_STATUS_CONFIG).map(([k, v]) => (
                  <SelectItem key={k} value={k}>{v.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Metadata when editing */}
          {isEdit && project && (
            <div className="border-t pt-4 mt-2">
              <div className="grid grid-cols-2 gap-4 text-xs text-muted-foreground">
                <div>
                  <span className="font-medium">Created:</span>{' '}
                  {new Date(project.created_at).toLocaleString()}
                </div>
                <div>
                  <span className="font-medium">Last Updated:</span>{' '}
                  {new Date(project.updated_at).toLocaleString()}
                </div>
              </div>
            </div>
          )}

          {/* ── Danger Zone — only for Cancelled projects, and only when no pending decision ── */}
          {isEdit && isCancelled && !hasPendingDeletion && (
            <div className="mt-2">
              <button
                type="button"
                onClick={() => setDangerOpen(!dangerOpen)}
                className="w-full flex items-center justify-between py-2 text-xs text-muted-foreground hover:text-red-600 transition-colors"
              >
                <div className="flex items-center gap-1.5">
                  <AlertTriangle className="h-3.5 w-3.5" />
                  <span className="font-medium">Danger Zone</span>
                </div>
                {dangerOpen ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
              </button>

              {dangerOpen && (
                <div className="rounded-lg border border-red-200 bg-red-50/50 p-4 mt-1 space-y-3">
                  {!decisionCreated ? (
                    <>
                      <div>
                        <p className="text-sm font-semibold text-red-800">Request Project Deletion</p>
                        <p className="text-xs text-red-700 mt-1 leading-relaxed">
                          This will create a <span className="font-medium">Decision</span> in DFNexus,
                          assigned to a Super User for approval. Deletion can only be executed after a mandatory 
                          <span className="font-medium"> 24-hour cooling-off period</span> following the decision submission.
                        </p>
                      </div>

                      {/* Warning callout */}
                      <div className="flex items-start gap-2 p-2.5 rounded-md bg-red-100/60 border border-red-200/60">
                        <AlertTriangle className="h-3.5 w-3.5 text-red-600 mt-0.5 shrink-0" />
                        <p className="text-[11px] text-red-700 leading-relaxed">
                          Once deletion is implemented, all project data including waves, operating companies, batches, uploaded files, 
                          transformation mappings, and governance records will be <span className="font-semibold">permanently removed</span> and 
                          cannot be retrieved or restored. This action is irrevocable.
                        </p>
                      </div>

                      {/* Governance process steps */}
                      <div className="flex items-start gap-2 p-2.5 rounded-md bg-slate-50 border border-slate-200">
                        <Info className="h-3.5 w-3.5 text-slate-500 mt-0.5 shrink-0" />
                        <div className="text-[11px] text-slate-700 leading-relaxed space-y-1">
                          <p className="font-medium">Governance process:</p>
                          <p>1. PM / Project Admin submits a deletion Decision (this step)</p>
                          <p>2. Decision is auto-submitted for Super User approval</p>
                          <p>3. 24-hour mandatory cooling-off period begins</p>
                          <p>4. Super User reviews and executes from the Decisions screen</p>
                        </div>
                      </div>

                      <div className="grid gap-2">
                        <Label className="text-xs text-red-800">
                          Reason for deletion <span className="text-red-400">*</span>
                        </Label>
                        <Textarea
                          value={deleteReason}
                          onChange={(e) => setDeleteReason(e.target.value)}
                          rows={2}
                          placeholder="e.g. Project was created in error, client engagement cancelled, replaced by new project..."
                          className="text-xs border-red-200 focus-visible:ring-red-400"
                        />
                      </div>

                      <Button
                        variant="destructive"
                        size="sm"
                        className="h-8 text-xs"
                        disabled={!deleteReason.trim() || createDecision.isPending}
                        onClick={handleRequestDeletion}
                      >
                        {createDecision.isPending ? <Loader2 className="h-3 w-3 animate-spin mr-1" /> : <AlertTriangle className="h-3 w-3 mr-1" />}
                        Raise Deletion Decision
                      </Button>
                    </>
                  ) : (
                    /* Success state — decision created */
                    <div className="flex items-start gap-2">
                      <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
                      <div>
                        <p className="text-sm font-semibold text-emerald-800">Deletion Decision Created</p>
                        <p className="text-xs text-emerald-700 mt-1">
                          A Decision has been submitted for Super User approval via DFNexus.
                          The 24-hour cooling-off period has started. You can track the status in the Decisions screen.
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Show hint for non-cancelled projects */}
          {isEdit && !isCancelled && !hasPendingDeletion && (
            <p className="text-[11px] text-muted-foreground mt-1">
              A project must be in <span className="font-medium">Cancelled</span> status before deletion can be requested.
            </p>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={saving}>Cancel</Button>
          {!hasPendingDeletion && (
            <Button onClick={handleSubmit} disabled={saving || (!isEdit && !code) || !name}>
              {saving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              {isEdit ? 'Save Changes' : 'Create Project'}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Wave Dialog ────────────────────────────────────────────────────────────

interface WaveDialogProps {
  open: boolean;
  projectId: string;
  wave?: WaveResponse | null;
  onClose: () => void;
  onSave: (data: WaveCreate | WaveUpdate) => void;
  saving?: boolean;
}

function WaveDialog({ open, projectId, wave, onClose, onSave, saving }: WaveDialogProps) {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [number, setNumber] = useState(1);
  const [plannedStart, setPlannedStart] = useState('');
  const [plannedEnd, setPlannedEnd] = useState('');
  const [status, setStatus] = useState<string>('draft');
  const [desc, setDesc] = useState('');

  const resetForm = () => {
    setCode(wave?.wave_code ?? '');
    setName(wave?.wave_name ?? '');
    setNumber(wave?.wave_number ?? 1);
    setPlannedStart(wave?.planned_start_date ?? '');
    setPlannedEnd(wave?.planned_end_date ?? '');
    setStatus(wave?.status ?? 'draft');
    setDesc(wave?.description ?? '');
  };

  const isEdit = !!wave;

  const handleSubmit = () => {
    if (isEdit) {
      onSave({
        wave_name: name || undefined,
        wave_number: number,
        planned_start_date: plannedStart || undefined,
        planned_end_date: plannedEnd || undefined,
        status: status as WaveUpdate['status'],
        description: desc || undefined,
      });
    } else {
      onSave({
        project_id: projectId,
        wave_code: code,
        wave_name: name,
        wave_number: number,
        planned_start_date: plannedStart || undefined,
        planned_end_date: plannedEnd || undefined,
        status: status as WaveCreate['status'],
        description: desc || undefined,
      });
    }
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen: boolean) => { if (!isOpen) onClose(); else resetForm(); }}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit Wave' : 'Create Wave'}</DialogTitle>
        </DialogHeader>
        <div className="grid gap-4 py-4">
          {!isEdit && (
            <div className="grid gap-2">
              <Label>Wave Code *</Label>
              <Input value={code} onChange={(e) => setCode(e.target.value)} placeholder="WAVE-01" />
            </div>
          )}
          <div className="grid grid-cols-2 gap-4">
            <div className="grid gap-2">
              <Label>Wave Name *</Label>
              <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Wave 1" />
            </div>
            <div className="grid gap-2">
              <Label>Wave Number</Label>
              <Input type="number" value={number} onChange={(e) => setNumber(parseInt(e.target.value) || 1)} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="grid gap-2">
              <Label>Planned Start</Label>
              <Input type="date" value={plannedStart} onChange={(e) => setPlannedStart(e.target.value)} />
            </div>
            <div className="grid gap-2">
              <Label>Planned End</Label>
              <Input type="date" value={plannedEnd} onChange={(e) => setPlannedEnd(e.target.value)} />
            </div>
          </div>
          <div className="grid gap-2">
            <Label>Status</Label>
            <Select value={status} onValueChange={setStatus}>
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                {Object.entries(WAVE_STATUS_CONFIG).map(([k, v]) => (
                  <SelectItem key={k} value={k}>{v.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="grid gap-2">
            <Label>Description</Label>
            <Textarea value={desc} onChange={(e) => setDesc(e.target.value)} rows={2} />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={saving}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={saving || (!isEdit && !code) || !name}>
            {saving && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
            {isEdit ? 'Save' : 'Create'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── OpCo Dialog ────────────────────────────────────────────────────────────

interface OpCoDialogProps {
  open: boolean;
  projectId: string;
  allOpcos: OperatingCompanyTree[];
  opco?: OperatingCompanyTree | null;
  onClose: () => void;
  onSave: (data: OperatingCompanyCreate | OperatingCompanyUpdate) => void;
  saving?: boolean;
}

function OpCoDialog({ open, projectId, allOpcos, opco, onClose, onSave, saving }: OpCoDialogProps) {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [parentId, setParentId] = useState('');
  const [country, setCountry] = useState('');

  // Reset form whenever dialog opens — clear for create, populate for edit
  useEffect(() => {
    if (open) {
      setCode(opco?.opco_code ?? '');
      setName(opco?.opco_name ?? '');
      setParentId('');
      setCountry(opco?.country ?? '');
    }
  }, [open, opco]);

  const isEdit = !!opco;

  // Flatten for parent dropdown (exclude self)
  const flatOpcos: Array<{ id: string; name: string; depth: number }> = [];
  const flatten = (items: OperatingCompanyTree[], depth = 0): void => {
    items.forEach((o) => {
      if (!isEdit || o.id !== opco?.id) {
        flatOpcos.push({ id: o.id, name: o.opco_name, depth });
      }
      if (o.children?.length) flatten(o.children, depth + 1);
    });
  };
  flatten(allOpcos);

  const handleSubmit = () => {
    if (isEdit) {
      onSave({
        opco_name: name || undefined,
        parent_opco_id: parentId || null,
        country: country || undefined,
      });
    } else {
      onSave({
        project_id: projectId,
        opco_code: code,
        opco_name: name,
        parent_opco_id: parentId || undefined,
        country: country || undefined,
      });
    }
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen: boolean) => { if (!isOpen) onClose(); }}>
      <DialogContent className="sm:max-w-[450px]">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit Business Unit' : 'Create Business Unit'}</DialogTitle>
        </DialogHeader>
        <div className="grid gap-4 py-4">
          {!isEdit && (
            <div className="grid gap-2">
              <Label>BU Code *</Label>
              <Input value={code} onChange={(e) => setCode(e.target.value)} placeholder="BU-US" />
            </div>
          )}
          <div className="grid gap-2">
            <Label>BU Name *</Label>
            <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="US Operations" />
          </div>
          <div className="grid gap-2">
            <Label>Parent BU</Label>
            <Select value={parentId || '__none__'} onValueChange={(v) => setParentId(v === '__none__' ? '' : v)}>
              <SelectTrigger><SelectValue placeholder="None (top-level)" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="__none__">None (top-level)</SelectItem>
                {flatOpcos.map((o) => (
                  <SelectItem key={o.id} value={o.id}>{'—'.repeat(o.depth)} {o.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="grid gap-2">
            <Label>Country</Label>
            <Input value={country} onChange={(e) => setCountry(e.target.value)} placeholder="USA" />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={saving}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={saving || (!isEdit && !code) || !name}>
            {saving && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
            {isEdit ? 'Save' : 'Create'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Dataset Dialog ─────────────────────────────────────────────────────────

interface DatasetDialogProps {
  open: boolean;
  projectId: string;
  opcos: OperatingCompanyTree[];
  dataset?: DatasetResponse | null;
  onClose: () => void;
  onSave: (data: DatasetCreate | DatasetUpdate) => void;
  saving?: boolean;
}

function DatasetDialog({ open, projectId, opcos, dataset, onClose, onSave, saving }: DatasetDialogProps) {
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [opcoId, setOpcoId] = useState('');
  const [domain, setDomain] = useState('');
  const [desc, setDesc] = useState('');

  const resetForm = () => {
    setCode(dataset?.dataset_code ?? '');
    setName(dataset?.dataset_name ?? '');
    setOpcoId(dataset?.operating_company_id ?? '');
    setDomain(dataset?.domain ?? '');
    setDesc(dataset?.description ?? '');
  };

  const isEdit = !!dataset;

  // Flatten opcos
  const flatOpcos: Array<{ id: string; name: string; depth: number }> = [];
  const flatten = (items: OperatingCompanyTree[], depth = 0): void => {
    items.forEach((o) => {
      flatOpcos.push({ id: o.id, name: o.opco_name, depth });
      if (o.children?.length) flatten(o.children, depth + 1);
    });
  };
  flatten(opcos);

  const handleSubmit = () => {
    if (isEdit) {
      onSave({
        dataset_name: name || undefined,
        operating_company_id: opcoId || null,
        domain: domain || undefined,
        description: desc || undefined,
      });
    } else {
      onSave({
        project_id: projectId,
        dataset_code: code,
        dataset_name: name,
        operating_company_id: opcoId || undefined,
        domain: domain || undefined,
        description: desc || undefined,
      });
    }
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen: boolean) => { if (!isOpen) onClose(); else resetForm(); }}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit Dataset' : 'Create Dataset'}</DialogTitle>
        </DialogHeader>
        <div className="grid gap-4 py-4">
          {!isEdit && (
            <div className="grid gap-2">
              <Label>Dataset Code *</Label>
              <Input value={code} onChange={(e) => setCode(e.target.value)} placeholder="DS-CUSTOMERS" />
            </div>
          )}
          <div className="grid gap-2">
            <Label>Dataset Name *</Label>
            <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Customer Master" />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="grid gap-2">
              <Label>Business Unit</Label>
              <Select value={opcoId || '__none__'} onValueChange={(v) => setOpcoId(v === '__none__' ? '' : v)}>
                <SelectTrigger><SelectValue placeholder="Select..." /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="__none__">None</SelectItem>
                  {flatOpcos.map((o) => (
                    <SelectItem key={o.id} value={o.id}>{'—'.repeat(o.depth)} {o.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid gap-2">
              <Label>Domain</Label>
              <Input value={domain} onChange={(e) => setDomain(e.target.value)} placeholder="Finance" />
            </div>
          </div>
          <div className="grid gap-2">
            <Label>Description</Label>
            <Textarea value={desc} onChange={(e) => setDesc(e.target.value)} rows={2} />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose} disabled={saving}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={saving || (!isEdit && !code) || !name}>
            {saving && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
            {isEdit ? 'Save' : 'Create'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── OpCo Tree Node (Recursive) ─────────────────────────────────────────────

interface OpCoTreeNodeProps {
  node: OperatingCompanyTree;
  depth?: number;
  onEdit: (o: OperatingCompanyTree) => void;
  onDelete: (o: OperatingCompanyTree) => void;
}

function OpCoTreeNode({ node, depth = 0, onEdit, onDelete }: OpCoTreeNodeProps) {
  const [expanded, setExpanded] = useState(true);
  const hasChildren = node.children && node.children.length > 0;

  return (
    <div style={{ marginLeft: depth * 24 }}>
      <div className="flex items-center gap-2 py-1.5 px-2 rounded hover:bg-muted/50 group">
        {hasChildren ? (
          <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => setExpanded(!expanded)}>
            {expanded ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
          </Button>
        ) : (
          <div className="w-6" />
        )}
        <GitBranch className="h-4 w-4 text-muted-foreground" />
        <span className="font-mono text-sm font-medium">{node.opco_code}</span>
        <span className="text-sm flex-1">{node.opco_name}</span>
        {node.country && <Badge variant="outline" className="text-xs">{node.country}</Badge>}
        <div className="opacity-0 group-hover:opacity-100 flex gap-1">
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => onEdit(node)}>
                  <Pencil className="h-3.5 w-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Edit</TooltipContent>
            </Tooltip>
          </TooltipProvider>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="ghost" size="icon" className="h-7 w-7 text-destructive" onClick={() => onDelete(node)}>
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Delete</TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
      </div>
      {hasChildren && expanded && (
        <div>
          {node.children!.map((child) => (
            <OpCoTreeNode key={child.id} node={child} depth={depth + 1} onEdit={onEdit} onDelete={onDelete} />
          ))}
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// ENTITY ASSIGNMENT ROW (flat row, shows wave names)
// ═══════════════════════════════════════════════════════════════════════════

interface AssignedEntityRow {
  entity_type_id: string;
  entity_code: string;
  entity_name: string;
  category: string | null;
  domain: string | null;
  level: number;
  status: string;
  waveNames: string[];
}

// ═══════════════════════════════════════════════════════════════════════════
// PROJECT SETTINGS PANEL (Settings Tab content — 4 sub-sections)
// ═══════════════════════════════════════════════════════════════════════════

type ProjSettingsSection = 'connections' | 'rules' | 'team' | 'quality';

const PROJ_SETTINGS_NAV: { id: ProjSettingsSection; label: string; icon: React.ElementType; color: string }[] = [
  { id: 'connections', label: 'Connections', icon: Link, color: 'text-blue-500' },
  { id: 'rules', label: 'Rules', icon: BookOpen, color: 'text-emerald-500' },
  { id: 'team', label: 'Team', icon: Users, color: 'text-amber-500' },
  { id: 'quality', label: 'Quality & Thresholds', icon: Zap, color: 'text-purple-500' },
];

function ProjectSettingsPanel({ projectId, project }: { projectId: string; project: ProjectResponse }) {
  const [section, setSection] = useState<ProjSettingsSection>('connections');

  return (
    <div className="flex gap-0 min-h-[500px] border rounded-lg overflow-hidden">
      {/* Left Sub-nav */}
      <div className="w-48 shrink-0 border-r bg-muted/30">
        <div className="p-3 border-b">
          <p className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">
            Project Settings
          </p>
        </div>
        <nav className="p-1.5 space-y-0.5">
          {PROJ_SETTINGS_NAV.map(nav => {
            const isActive = section === nav.id;
            const NIcon = nav.icon;
            return (
              <button
                key={nav.id}
                onClick={() => setSection(nav.id)}
                className={`
                  w-full flex items-center gap-2 px-2.5 py-2 rounded-md text-xs transition-colors text-left
                  ${isActive
                    ? 'bg-primary/10 text-primary font-medium'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  }
                `}
              >
                <NIcon className={`w-3.5 h-3.5 shrink-0 ${isActive ? 'text-primary' : ''}`} />
                {nav.label}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Right Content */}
      <div className="flex-1 p-4 overflow-y-auto">
        {section === 'connections' && <ConnectionsSection projectId={projectId} />}
        {section === 'rules' && <RulesSection projectId={projectId} />}
        {section === 'team' && <TeamSection projectId={projectId} />}
        {section === 'quality' && <QualitySection projectId={projectId} project={project} />}
      </div>
    </div>
  );
}

// ── Connections Sub-Section (Dynamic ERP Detection) ──────────────────────────

function ConnectionsSection({ projectId }: { projectId: string }) {
  const { data: erpSystems, isLoading: loadingErp } = useProjectERPSystems(projectId);
  const [activeErpId, setActiveErpId] = useState<string | null>(null);

  const systems = erpSystems ?? [];

  // Default to first ERP system when data loads
  useEffect(() => {
    if (systems.length > 0 && !activeErpId) {
      setActiveErpId(systems[0].erp_system_id);
    }
  }, [systems, activeErpId]);

  if (loadingErp) return <div className="space-y-3">{Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-12" />)}</div>;

  // No target ERP systems configured
  if (systems.length === 0) {
    return (
      <Card className="p-6">
        <div className="flex flex-col items-center gap-2 text-center">
          <Target className="w-8 h-8 text-muted-foreground/40" />
          <p className="text-sm font-medium text-muted-foreground">No Target ERP Systems Configured</p>
          <p className="text-xs text-muted-foreground">
            Assign one or more target ERP systems in the project&apos;s General tab to configure endpoint connections.
          </p>
        </div>
      </Card>
    );
  }

  const activeSystem = systems.find(s => s.erp_system_id === activeErpId) ?? systems[0];

  // Multiple ERP systems → render sub-tabs
  if (systems.length > 1) {
    return (
      <div className="space-y-4">
        <Tabs value={activeSystem.erp_system_id} onValueChange={setActiveErpId}>
          <TabsList>
            {systems.map(s => (
              <TabsTrigger key={s.erp_system_id} value={s.erp_system_id} className="text-xs gap-1.5">
                <Plug className="w-3 h-3" />
                {s.system_name ?? s.system_code ?? 'ERP'} Endpoints
                {s.is_primary && <Badge variant="outline" className="text-[9px] py-0 px-1">Primary</Badge>}
              </TabsTrigger>
            ))}
          </TabsList>
          {systems.map(s => (
            <TabsContent key={s.erp_system_id} value={s.erp_system_id}>
              <ERPEndpointsPane projectId={projectId} erpSystem={s} />
            </TabsContent>
          ))}
        </Tabs>
      </div>
    );
  }

  // Single ERP system → render directly (no sub-tabs)
  return <ERPEndpointsPane projectId={projectId} erpSystem={activeSystem} />;
}

// ── ERP Endpoints Pane (for a single target ERP system) ──────────────────────

function ERPEndpointsPane({ projectId, erpSystem }: { projectId: string; erpSystem: ProjectERPSystemResponse }) {
  const erpName = erpSystem.system_name ?? erpSystem.system_code ?? 'ERP';
  const { data: endpoints, isLoading: loadingEndpoints } = useOracleEndpoints({ project_id: projectId, erp_system_id: erpSystem.erp_system_id } as Record<string, string>);
  const { data: configsData, isLoading: loadingConfigs } = useOracleConfigs({ project_id: projectId });

  // Wave filter for endpoint hierarchy
  const [selectedWaveId, setSelectedWaveId] = useState<string | undefined>(undefined);
  const { data: wavesData } = useWaves({ project_id: projectId });
  const waves = wavesData?.items ?? [];

  const { data: summary, isLoading: loadingSummary } = useEndpointSummary(projectId, erpSystem.erp_system_id, selectedWaveId);
  const testEndpoint = useTestOracleEndpoint();
  const testConnection = useTestOracleConnection();
  const deleteConfig = useDeleteOracleConfig();
  const deleteEndpoint = useDeleteOracleEndpoint();
  const [testResults, setTestResults] = useState<Record<string, { status: string; time?: number }>>({});

  // Credential dialog state
  const [credDialogOpen, setCredDialogOpen] = useState(false);
  const [editingConfig, setEditingConfig] = useState<OracleAPIConfigResponse | null>(null);
  const [deleteConfirmId, setDeleteConfirmId] = useState<string | null>(null);

  // Endpoint dialog state
  const [endpointDialogOpen, setEndpointDialogOpen] = useState(false);
  const [configureEntityId, setConfigureEntityId] = useState<string | null>(null);
  const [configureModuleId, setConfigureModuleId] = useState<string | null>(null);
  const [configureEntityCode, setConfigureEntityCode] = useState<string | null>(null);
  const [editingEndpoint, setEditingEndpoint] = useState<OracleFusionEndpointResponse | null>(null);
  const [deleteEndpointId, setDeleteEndpointId] = useState<string | null>(null);

  // Discovery dialog state
  const [discoveryOpen, setDiscoveryOpen] = useState(false);
  const bulkConfigure = useBulkConfigureEndpoints();

  const configs = configsData?.items ?? [];
  const hasTestedConfig = configs.some(c => c.last_test_status === 'SUCCESS');
  const endpointsList = Array.isArray(endpoints) ? endpoints : [];

  // ── Auto-configure endpoints from templates for entities that have 0 endpoints ──
  const autoConfigDone = useRef(false);
  useEffect(() => {
    if (autoConfigDone.current || !summary || summary.modules.length === 0 || bulkConfigure.isPending) return;
    // Collect entities with 0 endpoints that match a known template
    const items: Record<string, unknown>[] = [];
    const collectEntities = (entity: EndpointEntitySummary, moduleId: string) => {
      if (entity.endpoint_count === 0) {
        const templates = ORACLE_ENDPOINT_TEMPLATES[entity.entity_code];
        if (templates) {
          for (const tpl of templates) {
            items.push({
              endpoint_code: tpl.endpoint_code,
              endpoint_name: tpl.endpoint_name,
              description: tpl.description,
              protocol: tpl.protocol,
              rest_endpoint_url: tpl.rest_endpoint_url,
              rest_method: tpl.rest_method,
              clientdata_table_name: tpl.clientdata_table_name,
              load_sequence: tpl.load_sequence,
              field_mappings: {},
              project_id: projectId,
              erp_system_id: erpSystem.erp_system_id,
              erp_module_id: moduleId,
              entity_type_id: entity.entity_type_id,
            });
          }
        }
      }
      for (const sub of entity.sub_entities) {
        collectEntities(sub, moduleId);
      }
    };
    for (const mod of summary.modules) {
      for (const ent of mod.entities) {
        collectEntities(ent, mod.module_id);
      }
    }
    if (items.length > 0) {
      autoConfigDone.current = true;
      bulkConfigure.mutate({ endpoints: items });
    }
  }, [summary, projectId, erpSystem.erp_system_id, bulkConfigure]);

  const handleTestEndpoint = useCallback((epId: string) => {
    setTestResults(prev => ({ ...prev, [epId]: { status: 'testing' } }));
    testEndpoint.mutate({ endpointId: epId }, {
      onSuccess: () => setTestResults(prev => ({ ...prev, [epId]: { status: 'success' } })),
      onError: () => setTestResults(prev => ({ ...prev, [epId]: { status: 'error' } })),
    });
  }, [testEndpoint]);

  const handleTestConnection = useCallback((cfgId: string) => {
    setTestResults(prev => ({ ...prev, [`cfg-${cfgId}`]: { status: 'testing' } }));
    testConnection.mutate(cfgId, {
      onSuccess: (res) => setTestResults(prev => ({
        ...prev, [`cfg-${cfgId}`]: { status: res?.success ? 'success' : 'error', time: res?.response_time_ms ?? undefined }
      })),
      onError: () => setTestResults(prev => ({ ...prev, [`cfg-${cfgId}`]: { status: 'error' } })),
    });
  }, [testConnection]);

  const handleAddCredential = useCallback(() => {
    setEditingConfig(null);
    setCredDialogOpen(true);
  }, []);

  const handleEditCredential = useCallback((cfg: OracleAPIConfigResponse) => {
    setEditingConfig(cfg);
    setCredDialogOpen(true);
  }, []);

  const handleDeleteCredential = useCallback(() => {
    if (!deleteConfirmId) return;
    deleteConfig.mutate(deleteConfirmId, {
      onSuccess: () => setDeleteConfirmId(null),
    });
  }, [deleteConfirmId, deleteConfig]);

  // Endpoint action handlers
  const handleConfigureEntity = useCallback((entityTypeId: string, moduleId: string, entityCode: string) => {
    setConfigureEntityId(entityTypeId);
    setConfigureModuleId(moduleId);
    setConfigureEntityCode(entityCode);
    setEditingEndpoint(null);
    setEndpointDialogOpen(true);
  }, []);

  const handleEditEndpoint = useCallback((ep: OracleFusionEndpointResponse) => {
    setEditingEndpoint(ep);
    setConfigureEntityId(ep.entity_type_id ?? null);
    setConfigureModuleId(ep.erp_module_id ?? null);
    setEndpointDialogOpen(true);
  }, []);

  const handleDeleteEndpoint = useCallback(() => {
    if (!deleteEndpointId) return;
    deleteEndpoint.mutate(deleteEndpointId, {
      onSuccess: () => setDeleteEndpointId(null),
    });
  }, [deleteEndpointId, deleteEndpoint]);

  if (loadingEndpoints || loadingConfigs || loadingSummary) {
    return <div className="space-y-3">{Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-12" />)}</div>;
  }

  return (
    <div className="space-y-5">
      {/* API Credentials — Full CRUD */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Shield className="w-4 h-4 text-emerald-500" />
            <h4 className="text-sm font-semibold">Oracle Fusion Credentials</h4>
            <Badge variant="outline" className="text-[10px]">{configs.length} configured</Badge>
          </div>
          <Button variant="outline" size="sm" className="h-7 text-xs gap-1" onClick={handleAddCredential}>
            <Plus className="w-3 h-3" /> Add Credential
          </Button>
        </div>

        {configs.length === 0 ? (
          <Card className="p-4">
            <p className="text-sm text-muted-foreground">No API credentials configured for this project.</p>
            <p className="text-xs text-muted-foreground mt-1">Click "Add Credential" to configure Oracle Fusion API access.</p>
          </Card>
        ) : (
          <div className="space-y-2">
            {configs.map(cfg => {
              const tr = testResults[`cfg-${cfg.id}`];
              return (
                <Card key={cfg.id} className="p-3">
                  <div className="flex items-center justify-between">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <p className="text-sm font-medium">{cfg.config_name}</p>
                        <Badge variant="outline" className="text-[10px]">{cfg.environment}</Badge>
                        <Badge variant="outline" className="text-[10px] font-mono">{cfg.entity_type}</Badge>
                        <Badge variant="outline" className="text-[10px]">{cfg.auth_type}</Badge>
                        {cfg.is_active ? (
                          <Badge className="bg-emerald-500/10 text-emerald-600 border-emerald-200 text-[10px]">Active</Badge>
                        ) : (
                          <Badge variant="secondary" className="text-[10px]">Inactive</Badge>
                        )}
                      </div>
                      <div className="flex gap-4 mt-1 flex-wrap">
                        <span className="text-xs text-muted-foreground truncate max-w-xs">
                          <span className="text-muted-foreground/60">URL:</span> {cfg.instance_url}
                        </span>
                        {cfg.username && (
                          <span className="text-xs text-muted-foreground">
                            <span className="text-muted-foreground/60">User:</span> {cfg.username}
                          </span>
                        )}
                        <span className="text-xs text-muted-foreground">
                          <span className="text-muted-foreground/60">Cloud:</span> {cfg.oracle_cloud_version} / API: {cfg.rest_api_version}
                        </span>
                        {cfg.last_tested_at && (
                          <span className="text-xs text-muted-foreground">
                            <span className="text-muted-foreground/60">Last test:</span>{' '}
                            {new Date(cfg.last_tested_at).toLocaleDateString()}
                            {cfg.last_test_status === 'SUCCESS' ? ' ✓' : ' ✗'}
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="flex items-center gap-1 ml-2 shrink-0">
                      <Button
                        variant="outline" size="sm" className="h-7 text-xs gap-1"
                        onClick={() => handleTestConnection(cfg.id)}
                        disabled={tr?.status === 'testing'}
                      >
                        {tr?.status === 'testing' ? <Loader2 className="w-3 h-3 animate-spin" /> :
                         tr?.status === 'success' ? <CheckCircle2 className="w-3 h-3 text-emerald-500" /> :
                         tr?.status === 'error' ? <XCircle className="w-3 h-3 text-red-500" /> :
                         <Plug className="w-3 h-3" />}
                        Test
                        {tr?.time ? <span className="text-[10px] text-muted-foreground">({tr.time}ms)</span> : null}
                      </Button>
                      <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={() => handleEditCredential(cfg)}>
                        <Pencil className="w-3 h-3" />
                      </Button>
                      <Button variant="ghost" size="sm" className="h-7 w-7 p-0 text-red-500 hover:text-red-600"
                        onClick={() => setDeleteConfirmId(cfg.id)}>
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>

      {/* Title + Wave Filter */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Plug className="w-4 h-4 text-blue-500" />
          <h4 className="text-sm font-semibold">{erpName} Endpoints</h4>
          <Badge variant="outline" className="text-[10px]">{summary?.total_endpoints ?? endpointsList.length} configured</Badge>
          {waves.length > 0 && (
            <Select value={selectedWaveId ?? '__all__'} onValueChange={(v) => setSelectedWaveId(v === '__all__' ? undefined : v)}>
              <SelectTrigger className="h-7 w-[160px] text-xs ml-2">
                <SelectValue placeholder="All Waves" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__">All Waves</SelectItem>
                {waves.map(w => (
                  <SelectItem key={w.id} value={w.id}>{w.wave_name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </div>
        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <span>
                <Button
                  variant="outline" size="sm" className="h-7 text-xs gap-1"
                  onClick={() => setDiscoveryOpen(true)}
                  disabled={!hasTestedConfig}
                >
                  <Radar className="w-3 h-3" /> Fetch Endpoints
                </Button>
              </span>
            </TooltipTrigger>
            {!hasTestedConfig && (
              <TooltipContent side="left">
                <p className="text-xs">Test an Oracle credential first</p>
              </TooltipContent>
            )}
          </Tooltip>
        </TooltipProvider>
      </div>

      {/* Module → Entity Hierarchy (from summary) */}
      {summary && summary.modules.length > 0 && (
        <div className="space-y-2">
          {summary.modules.map(mod => (
            <ModuleAccordion
              key={mod.module_id}
              module={mod}
              onConfigure={handleConfigureEntity}
              onEditEndpoint={handleEditEndpoint}
              onDeleteEndpoint={setDeleteEndpointId}
              onTestEndpoint={handleTestEndpoint}
              testResults={testResults}
            />
          ))}
        </div>
      )}

      {/* Flat Endpoint Table (fallback when no hierarchy/summary yet) */}
      {(!summary || summary.modules.length === 0) && endpointsList.length > 0 && (
        <Card>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-32">Code</TableHead>
                <TableHead>Name</TableHead>
                <TableHead className="w-20">Protocol</TableHead>
                <TableHead className="w-24">Status</TableHead>
                <TableHead className="w-28 text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {endpointsList.map(ep => {
                const tr = testResults[ep.id];
                return (
                  <TableRow key={ep.id}>
                    <TableCell className="font-mono text-xs font-medium text-blue-600">{ep.endpoint_code}</TableCell>
                    <TableCell className="text-sm">{ep.endpoint_name}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className="text-[10px]">{ep.protocol}</Badge>
                    </TableCell>
                    <TableCell>
                      {ep.is_active ? (
                        <Badge className="bg-emerald-500/10 text-emerald-600 border-emerald-200 text-[10px]">Active</Badge>
                      ) : (
                        <Badge variant="secondary" className="text-[10px]">Inactive</Badge>
                      )}
                    </TableCell>
                    <TableCell className="text-right">
                      <Button
                        variant="ghost" size="sm" className="h-7 text-xs gap-1"
                        onClick={() => handleTestEndpoint(ep.id)}
                        disabled={tr?.status === 'testing'}
                      >
                        {tr?.status === 'testing' ? <Loader2 className="w-3 h-3 animate-spin" /> :
                         tr?.status === 'success' ? <CheckCircle2 className="w-3 h-3 text-emerald-500" /> :
                         tr?.status === 'error' ? <XCircle className="w-3 h-3 text-red-500" /> :
                         <Plug className="w-3 h-3" />}
                        Test
                      </Button>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </Card>
      )}

      {/* Empty state — no endpoints at all */}
      {(!summary || summary.modules.length === 0) && endpointsList.length === 0 && (
        <Card className="p-4">
          <p className="text-sm text-muted-foreground">No endpoints configured for this project yet.</p>
          <p className="text-xs text-muted-foreground mt-1">Endpoints will appear here once configured via the {erpName} Loader module.</p>
        </Card>
      )}

      {/* Credential Create/Edit Dialog */}
      <CredentialDialog
        open={credDialogOpen}
        onOpenChange={setCredDialogOpen}
        projectId={projectId}
        config={editingConfig}
      />

      {/* Delete Credential Confirmation */}
      <AlertDialog open={!!deleteConfirmId} onOpenChange={open => { if (!open) setDeleteConfirmId(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete API Credential?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently delete this credential configuration. Any load jobs or templates linked to it may also be affected.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDeleteCredential} className="bg-red-600 hover:bg-red-700">
              {deleteConfig.isPending ? <Loader2 className="w-3 h-3 mr-1.5 animate-spin" /> : null}
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Endpoint Create/Edit Dialog */}
      <EndpointConfigDialog
        open={endpointDialogOpen}
        onOpenChange={setEndpointDialogOpen}
        projectId={projectId}
        erpSystemId={erpSystem.erp_system_id}
        erpModuleId={configureModuleId}
        entityTypeId={configureEntityId}
        entityCode={configureEntityCode}
        endpoint={editingEndpoint}
      />

      {/* Discovery Dialog */}
      <DiscoveryDialog
        open={discoveryOpen}
        onOpenChange={setDiscoveryOpen}
        projectId={projectId}
        configs={configs}
      />

      {/* Delete Endpoint Confirmation */}
      <AlertDialog open={!!deleteEndpointId} onOpenChange={open => { if (!open) setDeleteEndpointId(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete Endpoint?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently remove this endpoint configuration including its field mappings and load history.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDeleteEndpoint} className="bg-red-600 hover:bg-red-700">
              {deleteEndpoint.isPending ? <Loader2 className="w-3 h-3 mr-1.5 animate-spin" /> : null}
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}

// ── Module Accordion (Module → Entity → Sub-Entity hierarchy) ────────────────

interface ModuleAccordionProps {
  module: EndpointModuleSummary;
  onConfigure: (entityTypeId: string, moduleId: string, entityCode: string) => void;
  onEditEndpoint: (ep: OracleFusionEndpointResponse) => void;
  onDeleteEndpoint: (epId: string) => void;
  onTestEndpoint: (epId: string) => void;
  testResults: Record<string, { status: string; time?: number }>;
}

function ModuleAccordion({ module: mod, onConfigure, onEditEndpoint, onDeleteEndpoint, onTestEndpoint, testResults }: ModuleAccordionProps) {
  const [open, setOpen] = useState(false);

  // Curry onConfigure to inject the module_id — EntityRow passes entityTypeId + entityCode
  const handleConfigure = useCallback((entityTypeId: string, entityCode: string) => {
    onConfigure(entityTypeId, mod.module_id, entityCode);
  }, [onConfigure, mod.module_id]);

  return (
    <Card className="overflow-hidden">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-2 px-4 py-2.5 text-left hover:bg-muted/50 transition-colors"
      >
        {open ? <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" /> : <ChevronRight className="w-3.5 h-3.5 text-muted-foreground" />}
        <Box className="w-3.5 h-3.5 text-blue-500" />
        <span className="text-sm font-medium flex-1">{mod.module_name}</span>
        <Badge variant="outline" className="text-[10px] font-mono">{mod.module_code}</Badge>
        <Badge variant="secondary" className="text-[10px]">{mod.total_endpoints} endpoint{mod.total_endpoints !== 1 ? 's' : ''}</Badge>
      </button>

      {open && (
        <div className="border-t px-4 py-2 space-y-1">
          {mod.entities.length === 0 ? (
            <p className="text-xs text-muted-foreground py-2">No entities in this module.</p>
          ) : (
            mod.entities.map(ent => (
              <EntityRow
                key={ent.entity_type_id}
                entity={ent}
                indent={0}
                onConfigure={handleConfigure}
                onEditEndpoint={onEditEndpoint}
                onDeleteEndpoint={onDeleteEndpoint}
                onTestEndpoint={onTestEndpoint}
                testResults={testResults}
              />
            ))
          )}
        </div>
      )}
    </Card>
  );
}

interface EntityRowProps {
  entity: EndpointEntitySummary;
  indent: number;
  onConfigure: (entityTypeId: string, entityCode: string) => void;
  onEditEndpoint: (ep: OracleFusionEndpointResponse) => void;
  onDeleteEndpoint: (epId: string) => void;
  onTestEndpoint: (epId: string) => void;
  testResults: Record<string, { status: string; time?: number }>;
}

function EntityRow({ entity, indent, onConfigure, onEditEndpoint, onDeleteEndpoint, onTestEndpoint, testResults }: EntityRowProps) {
  const [open, setOpen] = useState(false);
  const hasSubs = entity.sub_entities.length > 0;
  const hasEndpoints = entity.endpoints && entity.endpoints.length > 0;
  const isExpandable = hasSubs || hasEndpoints;

  return (
    <div>
      <div
        className="flex items-center gap-2 py-1.5 hover:bg-muted/30 rounded px-1"
        style={{ paddingLeft: `${indent * 20 + 4}px` }}
      >
        {/* Expand/collapse toggle */}
        <button
          className="shrink-0 w-4 h-4 flex items-center justify-center"
          onClick={() => isExpandable && setOpen(o => !o)}
          disabled={!isExpandable}
        >
          {isExpandable ? (
            open ? <ChevronDown className="w-3 h-3 text-muted-foreground" /> : <ChevronRight className="w-3 h-3 text-muted-foreground" />
          ) : (
            <span className="w-3" />
          )}
        </button>
        <span
          className="text-xs font-medium flex-1 cursor-pointer"
          onClick={() => isExpandable && setOpen(o => !o)}
        >
          {entity.entity_name}
        </span>
        <Badge variant="outline" className="text-[9px] font-mono">{entity.entity_code}</Badge>
        <Badge
          variant={entity.endpoint_count > 0 ? 'default' : 'secondary'}
          className={`text-[9px] ${entity.endpoint_count > 0 ? 'bg-blue-500/10 text-blue-600 border-blue-200' : ''}`}
        >
          {entity.endpoint_count} ep
        </Badge>
        <Button
          variant="ghost" size="sm"
          className="h-6 text-[10px] gap-0.5 px-1.5 text-blue-600 hover:text-blue-700"
          onClick={(e) => { e.stopPropagation(); onConfigure(entity.entity_type_id, entity.entity_code); }}
        >
          <Plus className="w-3 h-3" />
          Configure
        </Button>
      </div>

      {open && (
        <div>
          {/* Inline endpoints for this entity */}
          {hasEndpoints && (
            <div className="space-y-1 py-1" style={{ paddingLeft: `${(indent + 1) * 20 + 4}px` }}>
              {entity.endpoints.map(ep => {
                const tr = testResults[ep.id];
                return (
                  <div key={ep.id} className="flex items-center gap-2 py-1 px-2 rounded bg-muted/30 border border-border/40">
                    <Plug className="w-3 h-3 text-muted-foreground shrink-0" />
                    <span className="font-mono text-[10px] font-semibold text-blue-600">{ep.endpoint_code}</span>
                    <span className="text-[11px] flex-1 truncate">{ep.endpoint_name}</span>
                    <Badge variant="outline" className="text-[9px]">{ep.protocol}</Badge>
                    {ep.is_active ? (
                      <Badge className="bg-emerald-500/10 text-emerald-600 border-emerald-200 text-[9px]">Active</Badge>
                    ) : (
                      <Badge variant="secondary" className="text-[9px]">Inactive</Badge>
                    )}
                    <div className="flex items-center gap-0.5 shrink-0">
                      <Button
                        variant="ghost" size="sm" className="h-5 w-5 p-0"
                        onClick={() => onTestEndpoint(ep.id)}
                        disabled={tr?.status === 'testing'}
                      >
                        {tr?.status === 'testing' ? <Loader2 className="w-2.5 h-2.5 animate-spin" /> :
                         tr?.status === 'success' ? <CheckCircle2 className="w-2.5 h-2.5 text-emerald-500" /> :
                         tr?.status === 'error' ? <XCircle className="w-2.5 h-2.5 text-red-500" /> :
                         <Plug className="w-2.5 h-2.5" />}
                      </Button>
                      <Button variant="ghost" size="sm" className="h-5 w-5 p-0" onClick={() => onEditEndpoint(ep)}>
                        <Pencil className="w-2.5 h-2.5" />
                      </Button>
                      <Button variant="ghost" size="sm" className="h-5 w-5 p-0 text-red-500 hover:text-red-600"
                        onClick={() => onDeleteEndpoint(ep.id)}>
                        <Trash2 className="w-2.5 h-2.5" />
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Sub-entities */}
          {hasSubs && entity.sub_entities.map(sub => (
            <EntityRow
              key={sub.entity_type_id}
              entity={sub}
              indent={indent + 1}
              onConfigure={onConfigure}
              onEditEndpoint={onEditEndpoint}
              onDeleteEndpoint={onDeleteEndpoint}
              onTestEndpoint={onTestEndpoint}
              testResults={testResults}
            />
          ))}
        </div>
      )}
    </div>
  );
}

// ── Rules Sub-Section ─────────────────────────────────────────────────────────

function RulesSection({ projectId }: { projectId: string }) {
  const { data: rulesData, isLoading } = useProjectRules(projectId);
  const { data: approvalRules } = useApprovalRules({ project_id: projectId, include_global: true });
  const updateRule = useUpdateProjectRule();

  const rules = rulesData?.items ?? [];
  const approvals = Array.isArray(approvalRules) ? approvalRules : [];

  const handleToggle = useCallback((rule: ProjectRuleResponse) => {
    updateRule.mutate({ id: rule.id, data: { is_active: !rule.is_active } as any });
  }, [updateRule]);

  if (isLoading) return <div className="space-y-3">{Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-12" />)}</div>;

  return (
    <div className="space-y-5">
      {/* Assigned Rules */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-emerald-500" />
            <h4 className="text-sm font-semibold">Assigned Rules</h4>
            <Badge variant="outline" className="text-[10px]">{rules.length} rules</Badge>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" className="h-7 text-xs gap-1">
              <Plus className="w-3 h-3" /> Assign from Catalog
            </Button>
            <Button variant="outline" size="sm" className="h-7 text-xs gap-1 text-amber-600 border-amber-200 hover:bg-amber-50">
              <Plus className="w-3 h-3" /> Create Custom Rule
            </Button>
          </div>
        </div>

        {rules.length === 0 ? (
          <Card className="p-4">
            <p className="text-sm text-muted-foreground">No rules assigned to this project yet.</p>
            <p className="text-xs text-muted-foreground mt-1">Use "Assign from Catalog" to pull global rules into this project.</p>
          </Card>
        ) : (
          <div className="space-y-1">
            {rules.map((rule, idx) => (
              <Card key={rule.id} className="p-0">
                <div className="flex items-center gap-3 px-3 py-2.5">
                  <GripVertical className="w-4 h-4 text-muted-foreground/40 cursor-grab shrink-0" />
                  <span className="text-xs text-muted-foreground w-6 shrink-0">#{rule.execution_order ?? idx + 1}</span>
                  <span className="font-mono text-xs font-semibold text-emerald-600 w-20 shrink-0">{rule.rule_code ?? '—'}</span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm truncate">{rule.rule_name ?? 'Unnamed Rule'}</p>
                    {rule.rule_description && <p className="text-xs text-muted-foreground truncate">{rule.rule_description}</p>}
                  </div>
                  {rule.rule_category && (
                    <Badge variant="outline" className="text-[10px] shrink-0">{rule.rule_category}</Badge>
                  )}
                  {rule.rule_scope && (
                    <Badge
                      variant="outline"
                      className={`text-[10px] shrink-0 ${rule.rule_scope === 'custom' ? 'border-amber-200 text-amber-600' : 'border-blue-200 text-blue-600'}`}
                    >
                      {rule.rule_scope}
                    </Badge>
                  )}
                  {rule.is_mandatory && (
                    <Badge className="bg-red-500/10 text-red-600 border-red-200 text-[10px] shrink-0">mandatory</Badge>
                  )}
                  <Switch
                    checked={rule.is_active}
                    onCheckedChange={() => handleToggle(rule)}
                    className="shrink-0"
                  />
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Approval Rules */}
      {approvals.length > 0 && (
        <div>
          <div className="flex items-center gap-2 mb-3">
            <Shield className="w-4 h-4 text-purple-500" />
            <h4 className="text-sm font-semibold">Approval Rules</h4>
            <Badge variant="outline" className="text-[10px]">{approvals.length} rules</Badge>
          </div>
          <Card>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Code</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Category</TableHead>
                  <TableHead>Scope</TableHead>
                  <TableHead className="w-20">Active</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {approvals.map(ar => (
                  <TableRow key={ar.id}>
                    <TableCell className="font-mono text-xs">{ar.rule_code}</TableCell>
                    <TableCell className="text-sm">{ar.rule_name}</TableCell>
                    <TableCell><Badge variant="outline" className="text-[10px]">{ar.category ?? '—'}</Badge></TableCell>
                    <TableCell>
                      <Badge variant="outline" className={`text-[10px] ${ar.is_global ? 'text-blue-600' : 'text-amber-600'}`}>
                        {ar.is_global ? 'global' : 'project'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className={`w-2 h-2 rounded-full ${ar.is_active ? 'bg-emerald-500' : 'bg-gray-300'}`} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>
        </div>
      )}
    </div>
  );
}

// ── Team Sub-Section ──────────────────────────────────────────────────────────

function TeamSection({ projectId }: { projectId: string }) {
  const { data: assignmentsData, isLoading } = useRoleAssignments({ project_id: projectId });
  const members = assignmentsData?.items ?? [];

  if (isLoading) return <div className="space-y-3">{Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-12" />)}</div>;

  return (
    <div className="space-y-5">
      <div>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Users className="w-4 h-4 text-amber-500" />
            <h4 className="text-sm font-semibold">Project Members</h4>
            <Badge variant="outline" className="text-[10px]">{members.length} members</Badge>
          </div>
          <Button variant="outline" size="sm" className="h-7 text-xs gap-1">
            <Plus className="w-3 h-3" /> Add Member
          </Button>
        </div>

        {members.length === 0 ? (
          <Card className="p-4">
            <p className="text-sm text-muted-foreground">No team members assigned to this project yet.</p>
            <p className="text-xs text-muted-foreground mt-1">
              Use "Add Member" to assign users from the global user list with project-scoped roles.
            </p>
          </Card>
        ) : (
          <Card>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>User</TableHead>
                  <TableHead>Role</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Valid From</TableHead>
                  <TableHead>Valid Until</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {members.map(m => (
                  <TableRow key={m.id}>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <div className="w-7 h-7 rounded-full bg-primary/10 flex items-center justify-center text-xs font-semibold text-primary">
                          {(m.full_name || m.username || '?').charAt(0).toUpperCase()}
                        </div>
                        <div>
                          <p className="text-sm font-medium">{m.full_name || m.username || '—'}</p>
                          {m.username && <p className="text-[10px] text-muted-foreground">@{m.username}</p>}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline" className="text-[10px]">{m.role_name ?? m.role_code ?? '—'}</Badge>
                    </TableCell>
                    <TableCell>
                      {m.is_active ? (
                        <Badge className="bg-emerald-500/10 text-emerald-600 border-emerald-200 text-[10px]">Active</Badge>
                      ) : (
                        <Badge variant="secondary" className="text-[10px]">Inactive</Badge>
                      )}
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground">
                      {m.valid_from ? new Date(m.valid_from).toLocaleDateString() : '—'}
                    </TableCell>
                    <TableCell className="text-xs text-muted-foreground">
                      {m.valid_until ? new Date(m.valid_until).toLocaleDateString() : '—'}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>
        )}
      </div>
    </div>
  );
}

// ── Quality & Thresholds Sub-Section ──────────────────────────────────────────

interface QualityThreshold {
  key: string;
  label: string;
  description: string;
  globalDefault: string;
  unit: string;
}

const QUALITY_THRESHOLDS: QualityThreshold[] = [
  { key: 'min_accuracy', label: 'Min Accuracy Score', description: 'Minimum acceptable accuracy for data records', globalDefault: '85', unit: '%' },
  { key: 'min_completeness', label: 'Min Completeness', description: 'Minimum field completeness percentage', globalDefault: '80', unit: '%' },
  { key: 'address_confidence', label: 'Address Confidence', description: 'Minimum OSM validation confidence score', globalDefault: '70', unit: '%' },
  { key: 'duplicate_threshold', label: 'Duplicate Threshold', description: 'Fuzzy match threshold for deduplication', globalDefault: '0.85', unit: '' },
  { key: 'max_null_percentage', label: 'Max Null %', description: 'Maximum allowable null percentage per column', globalDefault: '20', unit: '%' },
  { key: 'address_strictness', label: 'Address Strictness', description: 'OSM detection strictness: strict, moderate, or relaxed', globalDefault: 'moderate', unit: '' },
];

function QualitySection({ project }: { projectId: string; project: ProjectResponse }) {
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const [saved, setSaved] = useState(false);

  // Load project metadata overrides
  useEffect(() => {
    const meta = project.metadata_ as Record<string, unknown> | null;
    if (meta?.quality_thresholds) {
      setOverrides(meta.quality_thresholds as Record<string, string>);
    }
  }, [project]);

  const handleOverride = useCallback((key: string, val: string) => {
    setOverrides(prev => {
      const next = { ...prev };
      if (val === '') { delete next[key]; } else { next[key] = val; }
      return next;
    });
    setSaved(false);
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <Zap className="w-4 h-4 text-purple-500" />
          <h4 className="text-sm font-semibold">Quality Thresholds</h4>
        </div>
        <p className="text-xs text-muted-foreground mb-4">
          Override global quality thresholds for this project. Leave blank to inherit the global default.
        </p>

        <Card>
          <CardContent className="p-0 divide-y">
            {QUALITY_THRESHOLDS.map(t => {
              const override = overrides[t.key] ?? '';
              const isOverridden = override !== '';
              return (
                <div key={t.key} className="flex items-center gap-4 px-4 py-3">
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium">{t.label}</p>
                    <p className="text-xs text-muted-foreground">{t.description}</p>
                  </div>
                  <div className="text-center w-20 shrink-0">
                    <p className="text-[10px] text-muted-foreground uppercase">Global</p>
                    <p className="text-sm text-muted-foreground">{t.globalDefault}{t.unit}</p>
                  </div>
                  <div className="w-28 shrink-0">
                    <p className="text-[10px] text-muted-foreground uppercase mb-1">Override</p>
                    <Input
                      value={override}
                      onChange={(e) => handleOverride(t.key, e.target.value)}
                      placeholder="inherit"
                      className={`h-7 text-xs text-center ${isOverridden ? 'border-purple-300 text-purple-700 font-semibold' : ''}`}
                    />
                  </div>
                </div>
              );
            })}
          </CardContent>
        </Card>

        <div className="flex items-center justify-between mt-4">
          <p className="text-xs text-muted-foreground italic">
            Overrides are stored in project metadata and applied during processing.
          </p>
          <div className="flex items-center gap-2">
            {saved && (
              <span className="flex items-center gap-1 text-xs text-emerald-600">
                <CheckCircle2 className="w-3.5 h-3.5" /> Saved
              </span>
            )}
            <Button
              size="sm" className="h-7 text-xs gap-1"
              onClick={() => { setSaved(true); setTimeout(() => setSaved(false), 3000); }}
            >
              <Save className="w-3 h-3" /> Save Thresholds
            </Button>
          </div>
        </div>
      </div>

      {/* Stage Gates Preview */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <AlertTriangle className="w-4 h-4 text-amber-500" />
          <h4 className="text-sm font-semibold">Stage Gates</h4>
        </div>
        <Card className="p-4">
          <p className="text-sm text-muted-foreground">
            Stage gate prerequisites define what must be completed before moving to the next conversion stage.
            Gates check issue resolution, decision approvals, and quality thresholds.
          </p>
          <p className="text-xs text-muted-foreground mt-2 italic">
            Stage gate configuration coming in Phase 4 — Governance module.
          </p>
        </Card>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// MAIN PROJECTS PAGE COMPONENT
// ═══════════════════════════════════════════════════════════════════════════

export default function ProjectsPage() {
  // ── State
  const [search, setSearch] = useState('');
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState('overview');
  const [selectedWaveId, setSelectedWaveId] = useState<string | null>(null);

  // ── Dialog states
  const [projectDialog, setProjectDialog] = useState<{ open: boolean; project?: ProjectResponse | null }>({ open: false });
  const [waveDialog, setWaveDialog] = useState<{ open: boolean; wave?: WaveResponse | null }>({ open: false });
  const [opcoDialog, setOpcoDialog] = useState<{ open: boolean; opco?: OperatingCompanyTree | null }>({ open: false });
  const [datasetDialog, setDatasetDialog] = useState<{ open: boolean; dataset?: DatasetResponse | null }>({ open: false });

  // ── Delete confirm states
  const [deleteWave, setDeleteWave] = useState<WaveResponse | null>(null);
  const [deleteOpco, setDeleteOpco] = useState<OperatingCompanyTree | null>(null);
  const [deleteDataset, setDeleteDataset] = useState<DatasetResponse | null>(null);

  // ── Queries
  const { data: projectsData, isLoading: projectsLoading } = useProjects({ search: search || undefined });
  const { data: stats } = useProjectStats(selectedProjectId ?? undefined);
  const { data: erpSystemsData } = useERPSystems(); // Load ERP systems for dropdown

  // Child entity queries
  const { data: wavesData } = useWaves({ project_id: selectedProjectId ?? undefined });
  const { data: opcosTree } = useOpCoHierarchy(selectedProjectId ?? undefined);
  const { data: opcosFlatData } = useOpCos({ project_id: selectedProjectId ?? undefined });
  const { data: filesData, isLoading: filesLoading, isError: filesError } = useFiles({ project_id: selectedProjectId ?? undefined });

  // Deletion decision for selected project (governance-based deletion)
  const { data: selectedProjectDeletionDecision } = useDeletionDecision(selectedProjectId ?? undefined);

  const { toast } = useToast();

  // ── Mutations
  const createProject = useCreateProject();
  const updateProject = useUpdateProject();

  const createWave = useCreateWave();
  const updateWave = useUpdateWave();
  const delWave = useDeleteWave();

  const createOpCo = useCreateOpCo();
  const updateOpCo = useUpdateOpCo();
  const delOpCo = useDeleteOpCo();

  const createDataset = useCreateDataset();
  const updateDataset = useUpdateDataset();
  const delDataset = useDeleteDataset();

  // ── Derived data
  const projects = projectsData?.items ?? [];
  const selectedProject = projects.find((p) => p.id === selectedProjectId) ?? null;
  const waves = wavesData?.items ?? [];
  const opcoTree = opcosTree ?? [];
  const erpSystems = erpSystemsData?.items ?? [];
  // Backend /files/ returns FileSearchResponse with `files` (not `items`)
  const files = (filesData as any)?.files ?? (filesData as any)?.items ?? [];

  // Fetch entity assignments for each wave in this project
  const waveEntityQueries = useQueries({
    queries: waves.map(w => ({
      queryKey: ['wave-entities', w.id],
      queryFn: () => waveEntityApi.list(w.id, { limit: 1000 }),
      enabled: !!w.id,
      staleTime: 5 * 60 * 1000,
    })),
  });
  const entitiesLoading = waveEntityQueries.some(q => q.isLoading);
  const entitiesError = waveEntityQueries.some(q => q.isError && !q.isLoading);

  // Aggregate entity assignments across all waves for this project
  const assignedEntities: AssignedEntityRow[] = useMemo(() => {
    const entityMap = new Map<string, AssignedEntityRow>();

    waveEntityQueries.forEach((query, idx) => {
      if (!query.data) return;
      const waveName = waves[idx]?.wave_name ?? 'Unknown';
      const items = (query.data as any)?.items ?? [];
      items.forEach((a: WaveEntityAssignment) => {
        const key = a.entity_type_id;
        if (!entityMap.has(key)) {
          entityMap.set(key, {
            entity_type_id: a.entity_type_id,
            entity_code: a.entity_code ?? '',
            entity_name: a.entity_name ?? '',
            category: a.category ?? null,
            domain: a.domain ?? null,
            level: a.level ?? 1,
            status: a.status,
            waveNames: [waveName],
          });
        } else {
          const existing = entityMap.get(key)!;
          if (!existing.waveNames.includes(waveName)) {
            existing.waveNames.push(waveName);
          }
          if (a.status === 'active') existing.status = 'active';
        }
      });
    });

    return Array.from(entityMap.values())
      .sort((a, b) => a.level - b.level || a.entity_code.localeCompare(b.entity_code));
  }, [waveEntityQueries, waves]);

  // ── Handlers
  const addProjectERP = useAddProjectERPSystem();
  const removeProjectERP = useRemoveProjectERPSystem();

  const syncProjectERPSystems = (projectId: string, selectedIds: string[], currentIds: string[]) => {
    const toAdd = selectedIds.filter((id) => !currentIds.includes(id));
    const toRemove = currentIds.filter((id) => !selectedIds.includes(id));
    toAdd.forEach((erpId) => addProjectERP.mutate({ projectId, data: { erp_system_id: erpId } }));
    toRemove.forEach((erpId) => removeProjectERP.mutate({ projectId, erpSystemId: erpId }));
  };

  const handleProjectSave = (data: ProjectCreate | ProjectUpdate, selectedERPSystemIds: string[] = []) => {
    const onError = (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Failed to save project';
      toast({ title: 'Error', description: msg, variant: 'destructive' });
    };
    if (projectDialog.project) {
      const pid = projectDialog.project.id;
      const currentIds = projectDialog.project.erp_systems?.map((s) => s.erp_system_id) ?? [];
      updateProject.mutate({ id: pid, data: data as ProjectUpdate }, {
        onSuccess: () => {
          syncProjectERPSystems(pid, selectedERPSystemIds, currentIds);
          setProjectDialog({ open: false });
        },
        onError,
      });
    } else {
      createProject.mutate(data as ProjectCreate, {
        onSuccess: (created) => {
          syncProjectERPSystems(created.id, selectedERPSystemIds, []);
          setProjectDialog({ open: false });
        },
        onError,
      });
    }
  };

  const handleWaveSave = (data: WaveCreate | WaveUpdate) => {
    const onError = (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Failed to save wave';
      toast({ title: 'Error', description: msg, variant: 'destructive' });
    };
    if (waveDialog.wave) {
      updateWave.mutate({ id: waveDialog.wave.id, data: data as WaveUpdate }, {
        onSuccess: () => setWaveDialog({ open: false }),
        onError,
      });
    } else {
      createWave.mutate(data as WaveCreate, {
        onSuccess: () => setWaveDialog({ open: false }),
        onError,
      });
    }
  };

  const handleOpCoSave = (data: OperatingCompanyCreate | OperatingCompanyUpdate) => {
    const onError = (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Operation failed';
      toast({ title: 'Error', description: msg, variant: 'destructive' });
    };
    if (opcoDialog.opco) {
      updateOpCo.mutate({ id: opcoDialog.opco.id, data: data as OperatingCompanyUpdate }, {
        onSuccess: () => setOpcoDialog({ open: false }),
        onError,
      });
    } else {
      createOpCo.mutate(data as OperatingCompanyCreate, {
        onSuccess: () => setOpcoDialog({ open: false }),
        onError,
      });
    }
  };

  const handleDatasetSave = (data: DatasetCreate | DatasetUpdate) => {
    const onError = (err: unknown) => {
      const msg = err instanceof Error ? err.message : 'Failed to save dataset';
      toast({ title: 'Error', description: msg, variant: 'destructive' });
    };
    if (datasetDialog.dataset) {
      updateDataset.mutate({ id: datasetDialog.dataset.id, data: data as DatasetUpdate }, {
        onSuccess: () => setDatasetDialog({ open: false }),
        onError,
      });
    } else {
      createDataset.mutate(data as DatasetCreate, {
        onSuccess: () => setDatasetDialog({ open: false }),
        onError,
      });
    }
  };

  // ═══════════════════════════════════════════════════════════════════════════
  // RENDER
  // ═══════════════════════════════════════════════════════════════════════════

  return (
    <TooltipProvider>
      <div className="flex h-full">
        {/* ─── LEFT PANEL: Project List ─────────────────────────────────────── */}
        <div className="w-56 border-r flex flex-col">
          <div className="p-2 border-b space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5">
                <FolderOpen className="h-4 w-4 text-primary" />
                <h2 className="font-semibold text-sm">Projects</h2>
              </div>
              <Button size="sm" className="h-7 text-xs px-2" onClick={() => setProjectDialog({ open: true })}>
                <Plus className="h-3.5 w-3.5 mr-0.5" /> New
              </Button>
            </div>
            <div className="relative">
              <Search className="absolute left-2 top-2 h-3.5 w-3.5 text-muted-foreground" />
              <Input
                placeholder="Search..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-7 h-7 text-xs"
              />
            </div>
          </div>

          <ScrollArea className="flex-1">
            <div className="p-1.5 space-y-1">
              {projectsLoading ? (
                Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-16 w-full" />
                ))
              ) : projects.length === 0 ? (
                <p className="text-xs text-muted-foreground p-3">No projects found</p>
              ) : (
                projects.map((p) => (
                  <Card
                    key={p.id}
                    className={`cursor-pointer transition-colors ${
                      p.id === selectedProjectId
                        ? 'border-primary bg-primary/5'
                        : 'hover:border-muted-foreground/30'
                    }`}
                    onClick={() => { setSelectedProjectId(p.id); setActiveTab('overview'); setSelectedWaveId(null); }}
                  >
                    <CardContent className="p-2">
                      <div className="flex items-start justify-between gap-1">
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-xs break-words">{p.project_name}</p>
                          <span className="font-mono text-[10px] text-muted-foreground">{p.project_code}</span>
                        </div>
                        <div className="flex items-center gap-1">
                          {p.status === 'cancelled' && (
                            <Tooltip>
                              <TooltipTrigger>
                                <div className="w-2 h-2 rounded-full bg-red-400" />
                              </TooltipTrigger>
                              <TooltipContent className="text-[10px]">Cancelled</TooltipContent>
                            </Tooltip>
                          )}
                          <StatusBadge status={p.status} config={PROJECT_STATUS_CONFIG} />
                        </div>
                      </div>
                      {p.client_name && <p className="text-[10px] text-muted-foreground mt-0.5 break-words">{p.client_name}</p>}
                    </CardContent>
                  </Card>
                ))
              )}
            </div>
          </ScrollArea>
        </div>

        {/* ─── RIGHT PANEL: Project Detail / Wave Detail ────────────────────── */}
        <div className="flex-1 flex flex-col overflow-hidden">
          {!selectedProject ? (
            <div className="flex-1 flex items-center justify-center">
              <p className="text-muted-foreground">Select a project to view details</p>
            </div>
          ) : selectedWaveId ? (
            <WaveDetailPage
              projectId={selectedProjectId!}
              waveId={selectedWaveId}
              onBack={() => setSelectedWaveId(null)}
            />
          ) : (
            <>
              {/* Header */}
              <div className="p-4 border-b bg-card">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-mono text-xs text-muted-foreground">{selectedProject.project_code}</span>
                    <h1 className="text-xl font-semibold">{selectedProject.project_name}</h1>
                    {selectedProject.client_name && (
                      <p className="text-sm text-muted-foreground">{selectedProject.client_name}</p>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={selectedProject.status} config={PROJECT_STATUS_CONFIG} />
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Button variant="outline" size="icon">
                          <RefreshCw className="h-4 w-4" />
                        </Button>
                      </TooltipTrigger>
                      <TooltipContent>Refresh</TooltipContent>
                    </Tooltip>
                  </div>
                </div>
              </div>

              {/* Pending Deletion Decision Banner (shown above tabs when active) */}
              {selectedProjectDeletionDecision && (selectedProjectDeletionDecision.status === 'pending_approval' || selectedProjectDeletionDecision.status === 'approved') && (() => {
                const dd = selectedProjectDeletionDecision;
                const statusCfg = DECISION_STATUS_CONFIG[dd.status];
                return (
                  <div className="px-4 py-2.5 bg-amber-50 border-b border-amber-200 flex items-center justify-between gap-3">
                    <div className="flex items-center gap-2 min-w-0">
                      <div className="p-1 rounded bg-amber-100">
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-xs font-semibold text-amber-800">
                          Deletion Decision — {statusCfg.label}
                        </p>
                        <p className="text-[10px] text-amber-600 truncate">
                          Decision {dd.decision_number} by {dd.proposed_by} · {new Date(dd.proposed_at).toLocaleDateString()}
                          {dd.status === 'pending_approval' && ' · Awaiting Super User approval'}
                          {dd.status === 'approved' && ' · Ready for execution from Decisions screen'}
                        </p>
                      </div>
                    </div>
                    <Button
                      variant="outline" size="sm"
                      className="h-6 text-[10px] border-amber-200 text-amber-700 hover:bg-amber-100 shrink-0"
                      onClick={() => setProjectDialog({ open: true, project: selectedProject })}
                    >
                      View Details
                    </Button>
                  </div>
                );
              })()}

              {/* Tabs */}
              <Tabs value={activeTab} onValueChange={setActiveTab} className="flex-1 flex flex-col overflow-hidden">
                <div className="px-4 border-b overflow-x-auto">
                  <TabsList className="inline-flex w-max">
                    <TabsTrigger value="overview" className="gap-1.5 text-xs">
                      <Info className="h-3.5 w-3.5" /> Overview
                    </TabsTrigger>
                    <TabsTrigger value="opcos" className="gap-1.5 text-xs">
                      <Building2 className="h-3.5 w-3.5" /> BU's ({opcosFlatData?.items?.length ?? 0})
                    </TabsTrigger>
                    <TabsTrigger value="waves" className="gap-1.5 text-xs">
                      <Waves className="h-3.5 w-3.5" /> Waves ({waves.length})
                    </TabsTrigger>
                    <TabsTrigger value="entities" className="gap-1.5 text-xs">
                      <Box className="h-3.5 w-3.5" /> Entities ({assignedEntities.length})
                    </TabsTrigger>
                    <TabsTrigger value="files" className="gap-1.5 text-xs">
                      <FileText className="h-3.5 w-3.5" /> Files ({files.length})
                    </TabsTrigger>
                    <TabsTrigger value="rules" className="gap-1.5 text-xs">
                      <BookOpen className="h-3.5 w-3.5" /> Rules
                    </TabsTrigger>
                    <TabsTrigger value="settings" className="gap-1.5 text-xs">
                      <Settings className="h-3.5 w-3.5" /> Settings
                    </TabsTrigger>
                  </TabsList>
                </div>

                <ScrollArea className="flex-1 p-4">
                  {/* ── Overview Tab ─────────────────────────────────────────── */}
                  <TabsContent value="overview" className="mt-0 space-y-4">
                    {/* Quick Stats Row */}
                    <div className="grid gap-3 grid-cols-2 md:grid-cols-4 lg:grid-cols-6">
                      <Card className="p-3">
                        <p className="text-[10px] text-muted-foreground uppercase tracking-wider">Status</p>
                        <div className="mt-1">
                          <StatusBadge status={selectedProject.status} config={PROJECT_STATUS_CONFIG} />
                        </div>
                      </Card>
                      <Card className="p-3">
                        <p className="text-[10px] text-muted-foreground uppercase tracking-wider">Waves</p>
                        <p className="text-xl font-bold">{waves.length}</p>
                      </Card>
                      <Card className="p-3">
                        <p className="text-[10px] text-muted-foreground uppercase tracking-wider">BU's</p>
                        <p className="text-xl font-bold">{opcosFlatData?.items?.length ?? 0}</p>
                      </Card>
                      <Card className="p-3">
                        <p className="text-[10px] text-muted-foreground uppercase tracking-wider">Files</p>
                        <p className="text-xl font-bold">{files.length}</p>
                      </Card>
                      <Card className="p-3">
                        <p className="text-[10px] text-muted-foreground uppercase tracking-wider">Go-Live</p>
                        <p className="text-sm font-medium">{fmtDate(selectedProject.go_live_date)}</p>
                      </Card>
                    </div>

                    {/* Project Details - Editable */}
                    <Card>
                      <CardHeader className="pb-3 flex flex-row items-center justify-between">
                        <CardTitle className="text-sm">Project Details</CardTitle>
                        <Button 
                          variant="outline" 
                          size="sm" 
                          className="h-7 text-xs"
                          onClick={() => setProjectDialog({ open: true, project: selectedProject })}
                        >
                          <Pencil className="h-3 w-3 mr-1" /> Edit
                        </Button>
                      </CardHeader>
                      <CardContent>
                        <div className="grid gap-4 md:grid-cols-2">
                          <div className="space-y-3">
                            <div>
                              <Label className="text-xs text-muted-foreground">Project Code</Label>
                              <p className="font-mono text-sm font-medium">{selectedProject.project_code}</p>
                            </div>
                            <div>
                              <Label className="text-xs text-muted-foreground">Project Name</Label>
                              <p className="text-sm font-medium">{selectedProject.project_name}</p>
                            </div>
                            <div>
                              <Label className="text-xs text-muted-foreground">Client Name</Label>
                              <p className="text-sm">{selectedProject.client_name || '—'}</p>
                            </div>
                            <div>
                              <Label className="text-xs text-muted-foreground">Target Systems</Label>
                              <div className="flex flex-wrap gap-1 mt-1">
                                {selectedProject.erp_systems && selectedProject.erp_systems.length > 0
                                  ? selectedProject.erp_systems.map((s) => (
                                      <Badge key={s.erp_system_id} variant="outline" className="text-xs">
                                        {s.system_name}
                                      </Badge>
                                    ))
                                  : <p className="text-sm text-muted-foreground">{selectedProject.target_system || '—'}</p>
                                }
                              </div>
                            </div>
                          </div>
                          <div className="space-y-3">
                            <div>
                              <Label className="text-xs text-muted-foreground">Status</Label>
                              <div className="mt-1">
                                <StatusBadge status={selectedProject.status} config={PROJECT_STATUS_CONFIG} />
                              </div>
                            </div>
                            <div>
                              <Label className="text-xs text-muted-foreground">Go-Live Date</Label>
                              <p className="text-sm">{fmtDate(selectedProject.go_live_date)}</p>
                            </div>
                            <div>
                              <Label className="text-xs text-muted-foreground">Created</Label>
                              <p className="text-sm text-muted-foreground">{fmtDateTime(selectedProject.created_at)}</p>
                            </div>
                            <div>
                              <Label className="text-xs text-muted-foreground">Last Updated</Label>
                              <p className="text-sm text-muted-foreground">{fmtDateTime(selectedProject.updated_at)}</p>
                            </div>
                          </div>
                        </div>
                        {selectedProject.description && (
                          <div className="mt-4 pt-4 border-t">
                            <Label className="text-xs text-muted-foreground">Description</Label>
                            <p className="text-sm mt-1">{selectedProject.description}</p>
                          </div>
                        )}
                      </CardContent>
                    </Card>

                    {/* Statistics */}
                    {stats && Object.keys(stats).length > 0 && (
                      <Card>
                        <CardHeader className="pb-3 flex flex-row items-center gap-2">
                          <BarChart3 className="h-4 w-4" />
                          <CardTitle className="text-sm">Statistics</CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="grid gap-4 grid-cols-2 md:grid-cols-4 lg:grid-cols-6">
                            {Object.entries(stats)
                              .filter(([key]) => key !== 'project_id' && key !== 'id')
                              .map(([key, value]) => (
                              <div key={key}>
                                <p className="text-xs text-muted-foreground capitalize">{key.replace(/_/g, ' ')}</p>
                                <p className="text-lg font-semibold">{String(value)}</p>
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}
                  </TabsContent>

                  {/* ── Waves Tab ────────────────────────────────────────────── */}
                  <TabsContent value="waves" className="mt-0">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-lg font-semibold">Waves</h3>
                      <Button onClick={() => setWaveDialog({ open: true })}>
                        <Plus className="h-4 w-4 mr-1" /> Add Wave
                      </Button>
                    </div>
                    <Card>
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-12">#</TableHead>
                            <TableHead>Code</TableHead>
                            <TableHead>Name</TableHead>
                            <TableHead>Status</TableHead>
                            <TableHead>Planned Start</TableHead>
                            <TableHead>Planned End</TableHead>
                            <TableHead className="w-40 text-right">Actions</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {waves.length === 0 ? (
                            <TableRow>
                              <TableCell colSpan={7} className="text-center text-muted-foreground">
                                No waves
                              </TableCell>
                            </TableRow>
                          ) : (
                            waves.map((w) => (
                              <TableRow
                                key={w.id}
                                className="cursor-pointer hover:bg-muted/50"
                                onClick={() => setSelectedWaveId(w.id)}
                              >
                                <TableCell>{w.wave_number}</TableCell>
                                <TableCell className="font-mono text-sm">{w.wave_code}</TableCell>
                                <TableCell>{w.wave_name}</TableCell>
                                <TableCell><StatusBadge status={w.status} config={WAVE_STATUS_CONFIG} /></TableCell>
                                <TableCell>{fmtDate(w.planned_start_date)}</TableCell>
                                <TableCell>{fmtDate(w.planned_end_date)}</TableCell>
                                <TableCell className="text-right">
                                  <div className="flex justify-end gap-1">
                                    <Tooltip>
                                      <TooltipTrigger asChild>
                                        <Button variant="outline" size="sm" className="h-7 text-xs gap-1" onClick={(e) => { e.stopPropagation(); setSelectedWaveId(w.id); }}>
                                          <Target className="h-3.5 w-3.5" /> Scope
                                        </Button>
                                      </TooltipTrigger>
                                      <TooltipContent>Manage BU &amp; Entity assignments</TooltipContent>
                                    </Tooltip>
                                    <Button variant="ghost" size="icon" className="h-7 w-7" onClick={(e) => { e.stopPropagation(); setWaveDialog({ open: true, wave: w }); }}>
                                      <Pencil className="h-3.5 w-3.5" />
                                    </Button>
                                    <Button variant="ghost" size="icon" className="h-7 w-7 text-destructive" onClick={(e) => { e.stopPropagation(); setDeleteWave(w); }}>
                                      <Trash2 className="h-3.5 w-3.5" />
                                    </Button>
                                  </div>
                                </TableCell>
                              </TableRow>
                            ))
                          )}
                        </TableBody>
                      </Table>
                    </Card>
                  </TabsContent>

                  {/* ── OpCos Tab ────────────────────────────────────────────── */}
                  <TabsContent value="opcos" className="mt-0">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-lg font-semibold">Business Units</h3>
                      <Button onClick={() => setOpcoDialog({ open: true })}>
                        <Plus className="h-4 w-4 mr-1" /> Add BU
                      </Button>
                    </div>
                    <Card className="p-4">
                      {opcoTree.length === 0 ? (
                        <p className="text-muted-foreground">No business units</p>
                      ) : (
                        opcoTree.map((node) => (
                          <OpCoTreeNode
                            key={node.id}
                            node={node}
                            onEdit={(o) => setOpcoDialog({ open: true, opco: o })}
                            onDelete={(o) => setDeleteOpco(o)}
                          />
                        ))
                      )}
                    </Card>
                  </TabsContent>

                  {/* ── Entities Tab (Wave-Assigned Entities) ───────────────── */}
                  <TabsContent value="entities" className="mt-0">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-lg font-semibold">Entities</h3>
                    </div>
                    {waves.length === 0 ? (
                      <Card className="p-6 text-center text-muted-foreground">
                        No waves created for this project. Create a wave and assign entities to see them here.
                      </Card>
                    ) : entitiesLoading ? (
                      <div className="space-y-2">
                        {[1, 2, 3].map((i) => <Skeleton key={i} className="h-10 w-full" />)}
                      </div>
                    ) : entitiesError ? (
                      <Card className="p-6 text-center text-muted-foreground">
                        <AlertTriangle className="h-6 w-6 mx-auto mb-2 text-destructive" />
                        Failed to load entity assignments.
                      </Card>
                    ) : (
                      <Card>
                        <Table>
                          <TableHeader>
                            <TableRow>
                              <TableHead>Code</TableHead>
                              <TableHead>Name</TableHead>
                              <TableHead>Category</TableHead>
                              <TableHead>Domain</TableHead>
                              <TableHead>Level</TableHead>
                              <TableHead>Waves</TableHead>
                              <TableHead>Status</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {assignedEntities.length === 0 ? (
                              <TableRow>
                                <TableCell colSpan={7} className="text-center text-muted-foreground">
                                  No entities assigned to waves yet. Edit a wave to assign entities.
                                </TableCell>
                              </TableRow>
                            ) : (
                              assignedEntities.map((e) => (
                                <TableRow key={e.entity_type_id} className="hover:bg-muted/50">
                                  <TableCell className="font-mono text-sm" style={{ paddingLeft: e.level > 1 ? 28 : 8 }}>
                                    {e.level > 1 && <span className="text-muted-foreground mr-1">└</span>}
                                    {e.entity_code}
                                  </TableCell>
                                  <TableCell className="font-medium">{e.entity_name}</TableCell>
                                  <TableCell>{e.category ?? '—'}</TableCell>
                                  <TableCell>{e.domain ?? '—'}</TableCell>
                                  <TableCell>{e.level === 1 ? 'Entity' : 'Sub-Entity'}</TableCell>
                                  <TableCell>
                                    <div className="flex flex-wrap gap-1">
                                      {e.waveNames.map((wn) => (
                                        <Badge key={wn} variant="outline" className="text-[10px]">
                                          {wn}
                                        </Badge>
                                      ))}
                                    </div>
                                  </TableCell>
                                  <TableCell>
                                    <Badge variant={e.status === 'active' ? 'default' : 'secondary'}>
                                      {e.status === 'active' ? 'Active' : e.status === 'completed' ? 'Completed' : 'Inactive'}
                                    </Badge>
                                  </TableCell>
                                </TableRow>
                              ))
                            )}
                          </TableBody>
                        </Table>
                      </Card>
                    )}
                  </TabsContent>

                  {/* ── Files Tab ────────────────────────────────────────────── */}
                  <TabsContent value="files" className="mt-0">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-lg font-semibold">Files</h3>
                    </div>
                    {filesLoading ? (
                      <div className="space-y-2">
                        {[1, 2, 3].map((i) => <Skeleton key={i} className="h-10 w-full" />)}
                      </div>
                    ) : filesError ? (
                      <Card className="p-6 text-center text-muted-foreground">
                        <AlertTriangle className="h-6 w-6 mx-auto mb-2 text-destructive" />
                        Failed to load files.
                      </Card>
                    ) : (
                      <Card>
                        <Table>
                          <TableHeader>
                            <TableRow>
                              <TableHead>Filename</TableHead>
                              <TableHead>Wave</TableHead>
                              <TableHead>Batch</TableHead>
                              <TableHead>Status</TableHead>
                              <TableHead>Size</TableHead>
                              <TableHead>Uploaded</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {files.length === 0 ? (
                              <TableRow>
                                <TableCell colSpan={6} className="text-center text-muted-foreground">
                                  No files uploaded yet. Use File Management to upload files.
                                </TableCell>
                              </TableRow>
                            ) : (
                              files.map((f: any) => (
                                <TableRow key={f.file_id}>
                                  <TableCell className="font-medium">
                                    <div className="flex items-center gap-2">
                                      <FileText className="h-4 w-4 text-muted-foreground" />
                                      {f.original_filename}
                                    </div>
                                  </TableCell>
                                  <TableCell>{f.wave_name ?? '—'}</TableCell>
                                  <TableCell>{f.batch_name ?? '—'}</TableCell>
                                  <TableCell><StatusBadge status={f.processing_status} config={PROCESSING_STATUS_CONFIG} /></TableCell>
                                  <TableCell>{f.file_size_mb ? `${f.file_size_mb} MB` : '—'}</TableCell>
                                  <TableCell>{fmtDate(f.upload_timestamp)}</TableCell>
                                </TableRow>
                              ))
                            )}
                          </TableBody>
                        </Table>
                      </Card>
                    )}
                  </TabsContent>

                  {/* ── Rules Tab ───────────────────────────────────────────── */}
                  <TabsContent value="rules" className="mt-0">
                    <ProjectRulesTab projectId={selectedProjectId!} />
                  </TabsContent>

                  {/* ── Settings Tab ────────────────────────────────────────── */}
                  <TabsContent value="settings" className="mt-0">
                    <ProjectSettingsPanel projectId={selectedProjectId!} project={selectedProject} />
                  </TabsContent>
                </ScrollArea>
              </Tabs>
            </>
          )}
        </div>

        {/* ─── DIALOGS ──────────────────────────────────────────────────────── */}
        <ProjectDialog
          open={projectDialog.open}
          project={projectDialog.project}
          erpSystems={erpSystems}
          onClose={() => setProjectDialog({ open: false })}
          onSave={handleProjectSave}
          saving={createProject.isPending || updateProject.isPending}
        />

        {selectedProjectId && (
          <>
            <WaveDialog
              open={waveDialog.open}
              projectId={selectedProjectId}
              wave={waveDialog.wave}
              onClose={() => setWaveDialog({ open: false })}
              onSave={handleWaveSave}
              saving={createWave.isPending || updateWave.isPending}
            />
            <OpCoDialog
              open={opcoDialog.open}
              projectId={selectedProjectId}
              allOpcos={opcoTree}
              opco={opcoDialog.opco}
              onClose={() => setOpcoDialog({ open: false })}
              onSave={handleOpCoSave}
              saving={createOpCo.isPending || updateOpCo.isPending}
            />
            <DatasetDialog
              open={datasetDialog.open}
              projectId={selectedProjectId}
              opcos={opcoTree}
              dataset={datasetDialog.dataset}
              onClose={() => setDatasetDialog({ open: false })}
              onSave={handleDatasetSave}
              saving={createDataset.isPending || updateDataset.isPending}
            />
          </>
        )}

        {/* Delete Confirmation Dialogs */}
        <DeleteDialog
          open={!!deleteWave}
          title="Delete Wave?"
          description={`Delete wave "${deleteWave?.wave_name}"?`}
          loading={delWave.isPending}
          onConfirm={() => { delWave.mutate(deleteWave!.id); setDeleteWave(null); }}
          onCancel={() => setDeleteWave(null)}
        />
        <DeleteDialog
          open={!!deleteOpco}
          title="Delete Business Unit?"
          description={`Delete "${deleteOpco?.opco_name}"? Child units will become orphaned.`}
          loading={delOpCo.isPending}
          onConfirm={() => { delOpCo.mutate(deleteOpco!.id); setDeleteOpco(null); }}
          onCancel={() => setDeleteOpco(null)}
        />
        <DeleteDialog
          open={!!deleteDataset}
          title="Delete Dataset?"
          description={`Delete "${deleteDataset?.dataset_name}"? All versions will be deleted.`}
          loading={delDataset.isPending}
          onConfirm={() => { delDataset.mutate(deleteDataset!.id); setDeleteDataset(null); }}
          onCancel={() => setDeleteDataset(null)}
        />
      </div>
    </TooltipProvider>
  );
}

