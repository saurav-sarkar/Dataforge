/**
 * WaveDetailPage
 * ─────────────────────────────────────────────────────────────────────────────
 * Dedicated detail view for a single Wave, rendered inside ProjectsPage's
 * right panel when a user clicks a wave row.
 *
 * Tab structure:
 *   Overview │ Scope │ Progress
 *
 * Props-driven (no React Router) — the parent (ProjectsPage) passes:
 *   - projectId: current project UUID
 *   - waveId:    selected wave UUID
 *   - onBack:    callback to return to project detail view
 *
 * File: frontend/src/pages/projects/WaveDetailPage.tsx
 *
 * ─── WIRING CHECKLIST ──────────────────────────────────────────────────────
 *
 * 1. ProjectsPage.tsx — already wired (see changes in that file):
 *      - Added `selectedWaveId` state
 *      - Wave rows call `setSelectedWaveId(w.id)` on click
 *      - When selectedWaveId is set, renders <WaveDetailPage> instead
 *        of the project detail tabs
 *      - onBack clears selectedWaveId
 *
 * 2. App.tsx — remove the unused WaveDetailPage import (it renders
 *    inside ProjectsPage, not as a standalone route)
 *
 * 3. useProjectData.ts — add these hooks if not present:
 *
 *      // Fetch a single wave by ID
 *      export function useWave(waveId?: string) {
 *        return useQuery({
 *          queryKey: ['waves', waveId],
 *          queryFn: () => projectApi.get(`/waves/${waveId}`).then(r => r.data),
 *          enabled: !!waveId,
 *        });
 *      }
 *
 *      // Fetch wave statistics
 *      export function useWaveStats(waveId?: string) {
 *        return useQuery({
 *          queryKey: ['waves', waveId, 'statistics'],
 *          queryFn: () => projectApi.get(`/waves/${waveId}/statistics`).then(r => r.data),
 *          enabled: !!waveId,
 *        });
 *      }
 *
 * 4. Sibling files (already built or to build):
 *      - WaveScopeTab.tsx          ✅ already built
 *      - WaveScopeSummary.tsx      (referenced by WaveScopeTab)
 *      - OpCoAssignmentPanel.tsx   (referenced by WaveScopeTab)
 *      - EntityAssignmentPanel.tsx (referenced by WaveScopeTab)
 * ────────────────────────────────────────────────────────────────────────────
 */

import { useState } from 'react';
import {
  ArrowLeft, Waves, Pencil, Calendar,
  Loader2, Layers, BarChart3,
  Info, Target, AlertTriangle, Save,
} from 'lucide-react';

// ── shadcn/ui
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Input } from '@/components/ui/input';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip';

// ── Hooks
import {
  useWave, useWaveStats, useUpdateWave,
} from '@/hooks/useProjectData';
import { toast } from 'sonner';

import type { WaveResponse } from '@/lib/project-types';

import {
  WAVE_STATUS_CONFIG,
} from '@/lib/project-types';

// ── Wave sub-components
import WaveScopeTab from './WaveScopeTab';

// ─── Utility ─────────────────────────────────────────────────────────────────

const fmtDate = (d?: string | null): string =>
  d ? new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : '—';

const fmtDateTime = (d?: string | null): string =>
  d ? new Date(d).toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—';

// ─── Status Badge (mirrors ProjectsPage) ─────────────────────────────────────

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

// ─── Stat Card ───────────────────────────────────────────────────────────────

interface StatCardProps {
  icon: React.ReactNode;
  label: string;
  value: string | number;
  sub?: string;
}

function StatCard({ icon, label, value, sub }: StatCardProps) {
  return (
    <Card>
      <CardContent className="flex items-center gap-3 py-4 px-4">
        <div className="rounded-lg bg-muted p-2 shrink-0">{icon}</div>
        <div className="min-w-0">
          <p className="text-2xl font-bold leading-none">{value}</p>
          <p className="text-xs text-muted-foreground mt-0.5">{label}</p>
          {sub && <p className="text-[10px] text-muted-foreground/70">{sub}</p>}
        </div>
      </CardContent>
    </Card>
  );
}

// ─── Meta Row ────────────────────────────────────────────────────────────────

function MetaRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-start gap-2 py-1.5">
      <span className="text-xs font-medium text-muted-foreground w-32 shrink-0">{label}</span>
      <span className="text-sm">{children}</span>
    </div>
  );
}

// ═════════════════════════════════════════════════════════════════════════════
// OVERVIEW TAB
// ═════════════════════════════════════════════════════════════════════════════

interface OverviewTabProps {
  wave: WaveResponse;
  stats: Record<string, any> | null;
}

function OverviewTab({ wave, stats }: OverviewTabProps) {
  return (
    <div className="space-y-4">
      {/* ── Stat Cards Row ─────────────────────────────────────────────── */}
      <div className="grid grid-cols-2 gap-3">
        <StatCard
          icon={<Layers className="h-4 w-4 text-violet-500" />}
          label="Datasets"
          value={(wave as any).dataset_count ?? stats?.dataset_count ?? 0}
        />
        <StatCard
          icon={<BarChart3 className="h-4 w-4 text-amber-500" />}
          label="Total Records"
          value={stats?.total_records?.toLocaleString() ?? 0}
        />
      </div>

      {/* ── Wave Metadata Card ─────────────────────────────────────────── */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm flex items-center gap-2">
            <Info className="h-4 w-4 text-muted-foreground" />
            Wave Details
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-0 divide-y">
          <MetaRow label="Wave Code">
            <code className="text-xs font-mono bg-muted px-1.5 py-0.5 rounded">
              {wave.wave_code}
            </code>
          </MetaRow>
          <MetaRow label="Wave Number">#{wave.wave_number}</MetaRow>
          <MetaRow label="Status">
            <StatusBadge status={wave.status} config={WAVE_STATUS_CONFIG} />
          </MetaRow>
          <MetaRow label="Description">
            {wave.description || <span className="text-muted-foreground italic">No description</span>}
          </MetaRow>
          <MetaRow label="Planned Start">{fmtDate(wave.planned_start_date)}</MetaRow>
          <MetaRow label="Planned End">{fmtDate(wave.planned_end_date)}</MetaRow>
          <MetaRow label="Created">{fmtDateTime(wave.created_at)}</MetaRow>
          <MetaRow label="Last Updated">{fmtDateTime(wave.updated_at)}</MetaRow>
        </CardContent>
      </Card>

      {/* ── Timeline / Date Range Visual ───────────────────────────────── */}
      {(wave.planned_start_date || wave.planned_end_date) && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm flex items-center gap-2">
              <Calendar className="h-4 w-4 text-muted-foreground" />
              Timeline
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-3">
              <div className="text-center">
                <p className="text-xs text-muted-foreground">Start</p>
                <p className="text-sm font-medium">{fmtDate(wave.planned_start_date)}</p>
              </div>
              <div className="flex-1 h-1.5 bg-muted rounded-full relative overflow-hidden">
                <TimelineProgress
                  start={wave.planned_start_date}
                  end={wave.planned_end_date}
                  status={wave.status}
                />
              </div>
              <div className="text-center">
                <p className="text-xs text-muted-foreground">End</p>
                <p className="text-sm font-medium">{fmtDate(wave.planned_end_date)}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

/** Visual progress bar based on date range */
function TimelineProgress({ start, end, status }: { start?: string | null; end?: string | null; status: string }) {
  if (!start || !end) return null;
  if (status === 'completed') {
    return <div className="absolute inset-0 bg-emerald-500 rounded-full" />;
  }
  if (status === 'cancelled') {
    return <div className="absolute inset-0 bg-destructive/50 rounded-full" />;
  }
  const s = new Date(start).getTime();
  const e = new Date(end).getTime();
  const now = Date.now();
  const pct = Math.max(0, Math.min(100, ((now - s) / (e - s)) * 100));
  const color = pct > 90 ? 'bg-amber-500' : 'bg-primary';
  return <div className={`absolute inset-y-0 left-0 ${color} rounded-full transition-all`} style={{ width: `${pct}%` }} />;
}

// ═════════════════════════════════════════════════════════════════════════════
// PROGRESS TAB (placeholder)
// ═════════════════════════════════════════════════════════════════════════════

function ProgressTab({ waveId: _waveId }: { waveId: string }) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">Conversion Progress</h3>
      </div>
      <Card>
        <CardContent className="py-12 text-center">
          <BarChart3 className="h-10 w-10 mx-auto mb-3 text-muted-foreground/30" />
          <p className="text-sm text-muted-foreground">
            Conversion progress tracking per entity will be available once
            scope is assigned and batches are processed.
          </p>
          <p className="text-xs text-muted-foreground/60 mt-1">
            Coming in Phase 5 — Data Transform &amp; Load
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

// ═════════════════════════════════════════════════════════════════════════════
// MAIN: WaveDetailPage
// ═════════════════════════════════════════════════════════════════════════════

interface WaveDetailPageProps {
  /** Project UUID — passed from ProjectsPage */
  projectId: string;
  /** Wave UUID — passed from ProjectsPage when user clicks a wave row */
  waveId: string;
  /** Callback to return to the project detail view */
  onBack: () => void;
}

export default function WaveDetailPage({ projectId, waveId, onBack }: WaveDetailPageProps) {
  const [activeTab, setActiveTab] = useState('scope');
  const [showEditDialog, setShowEditDialog] = useState(false);

  // ── Queries
  const { data: wave, isLoading: waveLoading, error: waveError } = useWave(waveId);
  const { data: stats } = useWaveStats(waveId);

  // ── Loading state
  if (waveLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center space-y-3">
          <Loader2 className="h-8 w-8 animate-spin text-primary mx-auto" />
          <p className="text-sm text-muted-foreground">Loading wave…</p>
        </div>
      </div>
    );
  }

  // ── Error / Not Found
  if (waveError || !wave) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center space-y-3">
          <AlertTriangle className="h-10 w-10 text-destructive mx-auto" />
          <p className="text-sm font-medium">Wave not found</p>
          <p className="text-xs text-muted-foreground">
            The wave may have been deleted or the ID is invalid.
          </p>
          <Button variant="outline" size="sm" onClick={onBack}>
            <ArrowLeft className="h-4 w-4 mr-1" /> Go Back
          </Button>
        </div>
      </div>
    );
  }

  return (
    <TooltipProvider>
      <div className="flex flex-col h-full">
        {/* ─── Top Bar: Back + Wave Identity + Actions ───────────────────── */}
        <div className="flex items-center justify-between px-4 py-3 border-b bg-card shrink-0">
          {/* Left: Back + Breadcrumb */}
          <div className="flex items-center gap-3 min-w-0">
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 shrink-0"
                  onClick={onBack}
                >
                  <ArrowLeft className="h-4 w-4" />
                </Button>
              </TooltipTrigger>
              <TooltipContent side="bottom">Back to Project</TooltipContent>
            </Tooltip>

            <div className="flex items-center gap-2 min-w-0">
              <Waves className="h-5 w-5 text-primary shrink-0" />
              <div className="min-w-0">
                <h1 className="text-base font-semibold truncate leading-tight">
                  {wave.wave_name}
                </h1>
                <div className="flex items-center gap-2 mt-0.5">
                  <code className="text-[11px] font-mono text-muted-foreground">
                    {wave.wave_code}
                  </code>
                  <span className="text-muted-foreground/40">·</span>
                  <span className="text-[11px] text-muted-foreground">
                    Wave #{wave.wave_number}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Right: Status + Edit */}
          <div className="flex items-center gap-2 shrink-0">
            <StatusBadge status={wave.status} config={WAVE_STATUS_CONFIG} />
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="outline" size="icon" className="h-8 w-8" onClick={() => setShowEditDialog(true)}>
                  <Pencil className="h-3.5 w-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent side="bottom">Edit Wave</TooltipContent>
            </Tooltip>
          </div>
        </div>

        {/* ─── Tab Navigation + Content ─────────────────────────────────── */}
        <Tabs
          value={activeTab}
          onValueChange={setActiveTab}
          className="flex-1 flex flex-col min-h-0"
        >
          <div className="border-b px-4 shrink-0">
            <TabsList className="inline-flex w-max">
              <TabsTrigger value="overview" className="gap-1.5 text-xs">
                <Info className="h-3.5 w-3.5" /> Overview
              </TabsTrigger>
              <TabsTrigger value="scope" className="gap-1.5 text-xs">
                <Target className="h-3.5 w-3.5" /> Scope
              </TabsTrigger>
              <TabsTrigger value="progress" className="gap-1.5 text-xs">
                <BarChart3 className="h-3.5 w-3.5" /> Progress
              </TabsTrigger>
            </TabsList>
          </div>

          <ScrollArea className="flex-1">
            <div className="p-4">
              {/* ── Overview ──────────────────────────────────────────── */}
              <TabsContent value="overview" className="mt-0">
                <OverviewTab wave={wave} stats={stats ?? null} />
              </TabsContent>

              {/* ── Scope (OpCo + Entity Assignments) ────────────────── */}
              <TabsContent value="scope" className="mt-0">
                <WaveScopeTab waveId={waveId} projectId={projectId} />
              </TabsContent>

              {/* ── Progress (future) ────────────────────────────────── */}
              <TabsContent value="progress" className="mt-0">
                <ProgressTab waveId={waveId} />
              </TabsContent>
            </div>
          </ScrollArea>
        </Tabs>

        {/* Edit Wave Dialog */}
        {showEditDialog && wave && (
          <EditWaveDialog
            wave={wave}
            onClose={() => setShowEditDialog(false)}
          />
        )}
      </div>
    </TooltipProvider>
  );
}

// ─── Edit Wave Dialog ─────────────────────────────────────────────────────────

function EditWaveDialog({ wave, onClose }: { wave: WaveResponse; onClose: () => void }) {
  const updateWave = useUpdateWave();
  const [waveName, setWaveName] = useState(wave.wave_name);
  const [waveCode, setWaveCode] = useState(wave.wave_code);
  const [description, setDescription] = useState(wave.description || '');
  const [plannedStart, setPlannedStart] = useState(wave.planned_start_date?.slice(0, 10) || '');
  const [plannedEnd, setPlannedEnd] = useState(wave.planned_end_date?.slice(0, 10) || '');
  const [status, setStatus] = useState(wave.status);

  const handleSave = () => {
    updateWave.mutate(
      {
        id: wave.id,
        data: {
          wave_name: waveName,
          description: description || undefined,
          planned_start_date: plannedStart || undefined,
          planned_end_date: plannedEnd || undefined,
          status,
        },
      },
      {
        onSuccess: () => {
          toast.success('Wave updated');
          onClose();
        },
        onError: (e: Error) => toast.error(e.message),
      },
    );
  };

  return (
    <Dialog open onOpenChange={() => onClose()}>
      <DialogContent className="sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle>Edit Wave</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 py-2">
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Wave Name</label>
            <Input className="h-9 text-xs" value={waveName} onChange={e => setWaveName(e.target.value)} />
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Wave Code</label>
            <Input className="h-9 text-xs font-mono" value={waveCode} onChange={e => setWaveCode(e.target.value)} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground block mb-1.5">Planned Start</label>
              <Input className="h-9 text-xs" type="date" value={plannedStart} onChange={e => setPlannedStart(e.target.value)} />
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground block mb-1.5">Planned End</label>
              <Input className="h-9 text-xs" type="date" value={plannedEnd} onChange={e => setPlannedEnd(e.target.value)} />
            </div>
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Status</label>
            <Select value={status} onValueChange={(v) => setStatus(v as typeof status)}>
              <SelectTrigger className="h-9 text-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {Object.entries(WAVE_STATUS_CONFIG).map(([key, cfg]) => (
                  <SelectItem key={key} value={key}>{cfg.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground block mb-1.5">Description</label>
            <Input className="h-9 text-xs" value={description} onChange={e => setDescription(e.target.value)} placeholder="Optional description..." />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={updateWave.isPending} className="gap-1.5">
            {updateWave.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
            Save
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
