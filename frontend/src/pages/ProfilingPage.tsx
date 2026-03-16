/**
 * ProfilingPage — Data Profiling & Qualification Scoring.
 *
 * Layout:
 * 1. Header bar: Project selector, Entity filter, Load method, Decision filter, "Qualify All" button
 * 2. Summary cards: Total Files, Avg Readiness, Blocked, Ready for Load
 * 3. Unscored files grouped by entity type with per-entity/individual Qualify buttons
 * 4. Scores table: File name, Entity, Readiness, Confidence, Decision, Date, Actions
 * 5. Detail panel (expandable): Score card, column profiles, issues
 */
import { useState, useEffect, useMemo, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from '@/components/ui/dialog';
import {
  BarChart3, ShieldAlert, CheckCircle2, FileSpreadsheet,
  Loader2, ChevronDown, ChevronRight, Play, Zap, BookOpen, Database, XCircle,
} from 'lucide-react';
import { useToast } from '@/hooks/use-toast';

import QualificationBadge from '@/components/QualificationBadge';
import QualificationReport from '@/components/QualificationReport';

import {
  useQualificationScores,
  useQualificationSummary,
  useQualificationTaskStatus,
  useQualifyFile,
  useQualifyBatch,
  useOverrideDecision,
} from '@/hooks/useQualification';
import { useGlobalProject } from '@/hooks/useGlobalProject';
import { useEntityTypes } from '@/hooks/useProjectData';
import { useFileSearch } from '@/hooks/useFiles';
import { usePipelineFilters } from '@/hooks/usePipelineFilters';
import { useAutoMapColumns } from '@/hooks/useColumnAliases';
import { usePromotionList, usePromotionThreshold, usePromoteFile, usePromotionTaskProgress } from '@/hooks/useFilePromotion';
import type { FilePromotionResponse } from '@/lib/file-promotion-api';

import type { QualificationScore } from '@/lib/qualification-types';
import { LOAD_METHODS } from '@/lib/qualification-types';
import type { FileListItem } from '@/lib/files-types';

export default function ProfilingPage() {
  const { projectId } = useGlobalProject();
  const { entityTypeId: pipelineEntityTypeId } = usePipelineFilters();
  const [entityTypeId, setEntityTypeId] = useState<string>('');
  const [loadMethod, setLoadMethod] = useState<string>('REST_API');
  const [decisionFilter, setDecisionFilter] = useState<string>('__all__');
  const [expandedFileId, setExpandedFileId] = useState<string | null>(null);
  const [activeTaskId, setActiveTaskId] = useState<string | undefined>(undefined);

  const { toast } = useToast();

  // Sync pipeline entity filter into local state
  useEffect(() => {
    if (pipelineEntityTypeId && pipelineEntityTypeId !== entityTypeId) {
      setEntityTypeId(pipelineEntityTypeId);
    }
  }, [pipelineEntityTypeId]);

  // Entity types for entity selector
  const { data: entityTypesData } = useEntityTypes();
  const entityTypes = entityTypesData?.items ?? [];
  const rootEntityTypes = useMemo(() => entityTypes.filter((et) => et.level === 1), [entityTypes]);

  // Files for the selected project (to power "Run Qualification")
  const { data: filesData } = useFileSearch(projectId || null);
  const files = filesData?.files ?? [];

  // Summary
  const { data: summary } = useQualificationSummary(projectId || undefined);

  // Scores list — filter by entity when selected
  const scoreParams = {
    project_id: projectId || undefined,
    decision: decisionFilter !== '__all__' ? decisionFilter : undefined,
    entity_type_id: entityTypeId || undefined,
    limit: 100,
  };
  const { data: scoresData, isLoading: scoresLoading, refetch: refetchScores } = useQualificationScores(scoreParams);
  const scores = scoresData?.items ?? [];

  // Build set of already-scored file IDs to identify un-scored files
  const scoredFileIds = new Set(scores.map((s) => s.file_id));
  const unscoredFiles = files.filter((f) => !scoredFileIds.has(f.file_id));

  // Group unscored files by entity_type_id (from file upload metadata)
  const unscoredByEntity = useMemo(() => {
    const groups: Record<string, FileListItem[]> = {};
    for (const f of unscoredFiles) {
      const key = f.entity_type_id || '__unassigned__';
      if (!groups[key]) groups[key] = [];
      groups[key].push(f);
    }
    return groups;
  }, [unscoredFiles]);

  // Qualification mutations
  const qualifyFile = useQualifyFile();
  const qualifyBatch = useQualifyBatch();
  const autoMap = useAutoMapColumns();

  // Promotion data
  const { data: promotionsData } = usePromotionList({ project_id: projectId || undefined });
  const promotions = promotionsData?.items ?? [];
  const promotionByFileId = useMemo(() => {
    const map: Record<string, FilePromotionResponse> = {};
    for (const p of promotions) map[p.file_id] = p;
    return map;
  }, [promotions]);
  const { data: thresholdData } = usePromotionThreshold();
  const promotionThreshold = thresholdData?.threshold ?? 60;
  const promoteMut = usePromoteFile();
  const [promoteTarget, setPromoteTarget] = useState<QualificationScore | null>(null);

  // Batch selection
  const [selectedFileIds, setSelectedFileIds] = useState<Set<string>>(new Set());
  const [batchOverriding, setBatchOverriding] = useState(false);
  const overrideDecision = useOverrideDecision();

  const toggleFileSelection = useCallback((fileId: string) => {
    setSelectedFileIds((prev) => {
      const next = new Set(prev);
      if (next.has(fileId)) next.delete(fileId);
      else next.add(fileId);
      return next;
    });
  }, []);

  const toggleSelectAll = useCallback(() => {
    if (selectedFileIds.size === scores.length) {
      setSelectedFileIds(new Set());
    } else {
      setSelectedFileIds(new Set(scores.map((s) => s.file_id)));
    }
  }, [scores, selectedFileIds.size]);

  const handleBatchOverride = async (decision: 'READY_FOR_LOAD' | 'BLOCKED') => {
    if (selectedFileIds.size === 0) return;
    setBatchOverriding(true);
    const fileIds = Array.from(selectedFileIds);
    const reason = decision === 'READY_FOR_LOAD'
      ? 'Batch accepted for next phase'
      : 'Batch rejected';
    let successCount = 0;
    for (const fid of fileIds) {
      try {
        await overrideDecision.mutateAsync({ fileId: fid, data: { decision, reason } });
        successCount++;
      } catch {
        // continue with remaining files
      }
    }
    setBatchOverriding(false);
    setSelectedFileIds(new Set());
    toast({
      title: `Batch ${decision === 'READY_FOR_LOAD' ? 'Accept' : 'Reject'} Complete`,
      description: `${successCount} of ${fileIds.length} file(s) updated.`,
    });
    void refetchScores();
  };

  // Task polling
  const { data: taskStatus } = useQualificationTaskStatus(activeTaskId);
  useEffect(() => {
    if (taskStatus?.status === 'SUCCESS' || taskStatus?.status === 'FAILURE') {
      setActiveTaskId(undefined);
      // Refresh scores and summary after task completes
      void refetchScores();
      if (taskStatus.status === 'SUCCESS') {
        toast({ title: 'Qualification Complete', description: 'File profiling and scoring finished.' });
      } else {
        toast({ title: 'Qualification Failed', description: taskStatus.error || 'Task failed.', variant: 'destructive' });
      }
    }
  }, [taskStatus]);

  // Handlers
  // Check whether all files have an entity assigned (for "All Entities" mode)
  const allFilesHaveEntity = files.length > 0 && files.every((f) => !!f.entity_type_id);

  const handleQualifyAll = () => {
    if (files.length === 0) {
      toast({ title: 'No Files', description: 'Upload files first before running qualification.', variant: 'destructive' });
      return;
    }

    if (entityTypeId) {
      // Specific entity selected — qualify all files against that entity
      const fileIds = files.map((f) => f.file_id);
      qualifyBatch.mutate(
        { file_ids: fileIds, entity_type_id: entityTypeId, project_id: projectId || undefined, load_method: loadMethod },
        {
          onSuccess: () => {
            toast({ title: 'Qualification Started', description: `Processing ${fileIds.length} file(s)...` });
            setTimeout(() => void refetchScores(), 5000);
            setTimeout(() => void refetchScores(), 12000);
            setTimeout(() => void refetchScores(), 25000);
          },
          onError: (err) => {
            toast({ title: 'Qualification Failed', description: err.message, variant: 'destructive' });
          },
        },
      );
    } else {
      // "All Entities" — group files by their own entity_type_id and qualify each group
      const groups: Record<string, string[]> = {};
      for (const f of files) {
        if (!f.entity_type_id) continue;
        if (!groups[f.entity_type_id]) groups[f.entity_type_id] = [];
        groups[f.entity_type_id].push(f.file_id);
      }
      const entries = Object.entries(groups);
      if (entries.length === 0) {
        toast({ title: 'No Entity Assigned', description: 'Assign an entity to files before qualifying, or select a specific entity from the filter.', variant: 'destructive' });
        return;
      }
      let totalFiles = 0;
      for (const [etId, fileIds] of entries) {
        totalFiles += fileIds.length;
        qualifyBatch.mutate(
          { file_ids: fileIds, entity_type_id: etId, project_id: projectId || undefined, load_method: loadMethod },
          {
            onError: (err) => {
              toast({ title: 'Qualification Failed', description: err.message, variant: 'destructive' });
            },
          },
        );
      }
      toast({ title: 'Qualification Started', description: `Processing ${totalFiles} file(s) across ${entries.length} entity group(s)...` });
      setTimeout(() => void refetchScores(), 5000);
      setTimeout(() => void refetchScores(), 12000);
      setTimeout(() => void refetchScores(), 25000);
    }
  };

  const handleQualifyGroup = (fileIds: string[], etId: string) => {
    qualifyBatch.mutate(
      { file_ids: fileIds, entity_type_id: etId, project_id: projectId || undefined, load_method: loadMethod },
      {
        onSuccess: () => {
          toast({ title: 'Qualification Started', description: `Processing ${fileIds.length} file(s) for entity...` });
          setTimeout(() => void refetchScores(), 5000);
          setTimeout(() => void refetchScores(), 12000);
          setTimeout(() => void refetchScores(), 25000);
        },
        onError: (err) => {
          toast({ title: 'Qualification Failed', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  const handleQualifySingle = (fileId: string, etIdOverride?: string) => {
    const etId = etIdOverride || entityTypeId;
    if (!etId) {
      toast({ title: 'Select Entity Type', description: 'Choose an entity type to qualify files against.', variant: 'destructive' });
      return;
    }
    qualifyFile.mutate(
      { file_id: fileId, entity_type_id: etId, project_id: projectId || undefined, load_method: loadMethod },
      {
        onSuccess: (res) => {
          setActiveTaskId(res.task_id);
          toast({ title: 'Qualification Started', description: 'Profiling and scoring in progress...' });
        },
        onError: (err) => {
          toast({ title: 'Qualification Failed', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  const handleAutoMap = (fileId: string) => {
    const entityName = entityTypeId
      ? rootEntityTypes.find((e) => e.id === entityTypeId)?.entity_name
      : undefined;
    autoMap.mutate(
      { file_id: fileId, entity_label: entityName },
      {
        onSuccess: (result) => {
          toast({
            title: 'Auto-Map Complete',
            description: `${result.created_count} new alias group(s) created, ${result.skipped_count} column(s) already mapped.`,
          });
        },
        onError: (err) => {
          toast({ title: 'Auto-Map Failed', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  const handlePromote = (score: QualificationScore) => {
    setPromoteTarget(score);
  };

  const confirmPromote = () => {
    if (!promoteTarget) return;
    const et = entityTypes.find((e) => e.id === promoteTarget.entity_type_id);
    const entityName = et?.entity_name ?? 'unknown';
    promoteMut.mutate(
      {
        file_id: promoteTarget.file_id,
        project_id: promoteTarget.project_id || projectId,
        entity_name: entityName,
      },
      {
        onSuccess: () => {
          toast({ title: 'Promotion Started', description: 'File promotion is in progress. Check the Source Tables page for status.' });
          setPromoteTarget(null);
        },
        onError: (err) => {
          toast({ title: 'Promotion Failed', description: err.message, variant: 'destructive' });
          setPromoteTarget(null);
        },
      },
    );
  };

  const getEntityName = (etId: string) => {
    if (etId === '__unassigned__') return 'Unassigned';
    const et = entityTypes.find((e) => e.id === etId);
    return et ? `${et.entity_name} (${et.entity_code})` : etId.slice(0, 8);
  };

  return (
    <div className="space-y-5 max-w-[1400px]">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">Data Profiling & Qualification</h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            Profile files for data quality readiness before Oracle Fusion load
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Select value={entityTypeId || '__none__'} onValueChange={(v) => setEntityTypeId(v === '__none__' ? '' : v)}>
            <SelectTrigger className="h-8 w-52 text-xs">
              <SelectValue placeholder="Select entity type..." />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="__none__">All Entities</SelectItem>
              {rootEntityTypes.map((et) => (
                <SelectItem key={et.id} value={et.id}>
                  {et.entity_name} ({et.entity_code})
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select value={loadMethod} onValueChange={setLoadMethod}>
            <SelectTrigger className="h-8 w-36 text-xs">
              <SelectValue placeholder="Load method..." />
            </SelectTrigger>
            <SelectContent>
              {LOAD_METHODS.map((lm) => (
                <SelectItem key={lm.value} value={lm.value}>
                  {lm.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select value={decisionFilter} onValueChange={setDecisionFilter}>
            <SelectTrigger className="h-8 w-40 text-xs">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="__all__">All Decisions</SelectItem>
              <SelectItem value="BLOCKED">Blocked</SelectItem>
              <SelectItem value="READY_FOR_LOAD">Ready for Load</SelectItem>
              <SelectItem value="READY_WITH_FIXES">Ready with Fixes</SelectItem>
              <SelectItem value="REVIEW">Review</SelectItem>
              <SelectItem value="EXCEPTION_APPROVED">Exception Approved</SelectItem>
            </SelectContent>
          </Select>

          <Button
            size="sm"
            className="h-8 text-xs gap-1.5"
            onClick={handleQualifyAll}
            disabled={!projectId || (!entityTypeId && !allFilesHaveEntity) || files.length === 0 || qualifyBatch.isPending || !!activeTaskId}
          >
            {qualifyBatch.isPending || activeTaskId ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Zap className="w-3.5 h-3.5" />
            )}
            {unscoredFiles.length > 0
              ? `Qualify All (${files.length})`
              : `Re-Qualify All (${files.length})`}
          </Button>
        </div>
      </div>

      {/* Task Progress */}
      {activeTaskId && taskStatus && taskStatus.status !== 'SUCCESS' && taskStatus.status !== 'FAILURE' && (
        <Card className="bg-blue-500/10 border-blue-500/30">
          <CardContent className="p-3 flex items-center gap-3">
            <Loader2 className="w-4 h-4 animate-spin text-blue-400" />
            <div className="flex-1">
              <p className="text-xs text-blue-300">{taskStatus.step || 'Processing...'}</p>
              <Progress value={taskStatus.progress ?? 0} className="h-1.5 mt-1" />
            </div>
            <span className="text-[10px] text-blue-400 font-mono">{taskStatus.progress ?? 0}%</span>
          </CardContent>
        </Card>
      )}

      {/* Summary Cards */}
      {summary && (
        <div className="grid grid-cols-4 gap-4">
          {[
            { label: 'Total Files', value: summary.total_files, icon: FileSpreadsheet, color: 'text-blue-400 bg-blue-500/15' },
            { label: 'Avg Readiness', value: summary.avg_readiness !== null ? `${summary.avg_readiness.toFixed(1)}%` : '—', icon: BarChart3, color: 'text-emerald-400 bg-emerald-500/15' },
            { label: 'Blocked', value: summary.blocked_count, icon: ShieldAlert, color: 'text-red-400 bg-red-500/15' },
            { label: 'Ready for Load', value: summary.ready_for_load_count, icon: CheckCircle2, color: 'text-emerald-400 bg-emerald-500/15' },
          ].map((s, i) => (
            <Card key={i} className="bg-card border-border">
              <CardContent className="p-4 flex items-center gap-3">
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${s.color}`}>
                  <s.icon className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-[11px] text-muted-foreground font-medium">{s.label}</p>
                  <p className="text-xl font-bold text-foreground">{s.value}</p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Unscored Files — grouped by entity */}
      {unscoredFiles.length > 0 && (
        <Card className="bg-card border-border">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold">
              Files Ready for Qualification ({unscoredFiles.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <div className="py-3 px-4 space-y-4">
              {Object.entries(unscoredByEntity).map(([etId, groupFiles]) => (
                <div key={etId} className="space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Badge variant="secondary" className="text-[10px] font-medium">
                        {getEntityName(etId)}
                      </Badge>
                      <span className="text-[10px] text-muted-foreground">
                        {groupFiles.length} file(s)
                      </span>
                    </div>
                    {etId !== '__unassigned__' && (
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-7 text-[11px] gap-1"
                        onClick={() => handleQualifyGroup(groupFiles.map((f) => f.file_id), etId)}
                        disabled={qualifyBatch.isPending || !!activeTaskId}
                      >
                        {qualifyBatch.isPending ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : (
                          <Zap className="w-3 h-3" />
                        )}
                        Qualify Group ({groupFiles.length})
                      </Button>
                    )}
                  </div>
                  {groupFiles.map((f) => (
                    <div
                      key={f.file_id}
                      className="flex items-center justify-between px-3 py-2 rounded-md bg-muted/20 border border-border/50"
                    >
                      <div className="flex items-center gap-2">
                        <FileSpreadsheet className="w-4 h-4 text-muted-foreground" />
                        <span className="text-xs font-medium text-foreground">{f.original_filename}</span>
                        <Badge variant="outline" className="text-[10px]">{f.processing_status}</Badge>
                      </div>
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-7 text-[11px] gap-1"
                        onClick={() => handleQualifySingle(
                          f.file_id,
                          etId !== '__unassigned__' ? etId : undefined,
                        )}
                        disabled={qualifyFile.isPending || !!activeTaskId || (etId === '__unassigned__' && !entityTypeId)}
                      >
                        {qualifyFile.isPending ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : (
                          <Play className="w-3 h-3" />
                        )}
                        Qualify
                      </Button>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Batch Action Bar */}
      {selectedFileIds.size > 0 && (
        <Card className="bg-muted/20 border-border">
          <CardContent className="flex items-center gap-3 py-2.5 px-4">
            <span className="text-xs font-medium text-foreground">
              Selected: {selectedFileIds.size} file(s)
            </span>
            <Button
              size="sm"
              className="h-7 text-[11px] gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white"
              onClick={() => handleBatchOverride('READY_FOR_LOAD')}
              disabled={batchOverriding}
            >
              {batchOverriding ? <Loader2 className="w-3 h-3 animate-spin" /> : <CheckCircle2 className="w-3 h-3" />}
              Accept Selected
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="h-7 text-[11px] gap-1.5 text-red-400 border-red-400/40 hover:bg-red-500/10"
              onClick={() => handleBatchOverride('BLOCKED')}
              disabled={batchOverriding}
            >
              {batchOverriding ? <Loader2 className="w-3 h-3 animate-spin" /> : <XCircle className="w-3 h-3" />}
              Reject Selected
            </Button>
            <Button
              size="sm"
              variant="ghost"
              className="h-7 text-[11px] text-muted-foreground"
              onClick={() => setSelectedFileIds(new Set())}
            >
              Clear
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Scores Table */}
      <Card className="bg-card border-border">
        <CardHeader className="pb-3">
          <CardTitle className="text-sm font-semibold">Qualification Scores</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {scoresLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
            </div>
          ) : scores.length === 0 && unscoredFiles.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-sm text-muted-foreground">
                No files found. Upload files on the Files page first.
              </p>
            </div>
          ) : scores.length === 0 ? (
            <div className="text-center py-8">
              <p className="text-sm text-muted-foreground">
                No scored files yet. Qualify files above to generate scores.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border bg-muted/30">
                    <th className="px-4 py-3 w-8">
                      <Checkbox
                        checked={scores.length > 0 && selectedFileIds.size === scores.length}
                        onCheckedChange={toggleSelectAll}
                      />
                    </th>
                    {['', 'File', 'Entity', 'Readiness', 'Confidence', 'Decision', 'Hard Blocks', 'Scored At', 'Actions'].map(h => (
                      <th key={h} className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-3 text-left">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {scores.map((score) => {
                    const matchedFile = files.find((f) => f.file_id === score.file_id);
                    return (
                      <ScoreRow
                        key={score.id}
                        score={score}
                        filename={matchedFile?.original_filename}
                        entityName={getEntityName(score.entity_type_id)}
                        isExpanded={expandedFileId === score.file_id}
                        onToggle={() => setExpandedFileId(
                          expandedFileId === score.file_id ? null : score.file_id
                        )}
                        onAutoMap={() => handleAutoMap(score.file_id)}
                        isAutoMapping={autoMap.isPending}
                        promotion={promotionByFileId[score.file_id]}
                        promotionThreshold={promotionThreshold}
                        onPromote={() => handlePromote(score)}
                        isSelected={selectedFileIds.has(score.file_id)}
                        onSelectToggle={() => toggleFileSelection(score.file_id)}
                      />
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Promotion Confirmation Dialog */}
      {promoteTarget && (
        <Dialog open onOpenChange={() => setPromoteTarget(null)}>
          <DialogContent className="max-w-lg w-[90vw]">
            <DialogHeader>
              <DialogTitle className="text-sm flex items-center gap-2">
                <Database className="w-4 h-4" /> Promote to Source Table
              </DialogTitle>
              <DialogDescription className="text-xs">
                Create a source table in the Client Data DB from this qualified file.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-2">
              <p className="text-xs text-muted-foreground">
                This will create a source table in the Client Data DB and load data from:
              </p>
              <div className="p-3 rounded-md bg-muted/20 border border-border/50 space-y-1">
                <p className="text-xs font-medium text-foreground">
                  {files.find((f) => f.file_id === promoteTarget.file_id)?.original_filename || promoteTarget.file_id.slice(0, 8)}
                </p>
                <p className="text-[11px] text-muted-foreground">
                  Entity: {getEntityName(promoteTarget.entity_type_id)}
                </p>
                <p className="text-[11px] text-muted-foreground">
                  Readiness: {Number(promoteTarget.readiness_score).toFixed(1)}%
                </p>
              </div>
              <p className="text-[11px] text-muted-foreground">
                The source table will be available on the Source Tables page once promotion completes.
              </p>
            </div>
            <DialogFooter>
              <Button variant="outline" size="sm" onClick={() => setPromoteTarget(null)}>Cancel</Button>
              <Button size="sm" onClick={confirmPromote} disabled={promoteMut.isPending}>
                {promoteMut.isPending && <Loader2 className="w-3 h-3 animate-spin mr-1" />}
                Promote
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
}

// ── Promotion Progress (inline) ───────────────────────────────

function PromotionProgress({ celeryTaskId }: { celeryTaskId: string }) {
  const { data } = usePromotionTaskProgress(celeryTaskId);

  const progress = data?.progress ?? 0;
  const rowsLoaded = data?.rows_loaded ?? 0;
  const totalRows = data?.total_rows ?? 0;
  const remaining = data?.estimated_remaining_secs;

  // Before first poll response, show indeterminate
  if (!data || data.status === 'PENDING') {
    return (
      <div className="flex items-center gap-1.5">
        <Loader2 className="w-3 h-3 animate-spin text-blue-400" />
        <span className="text-[10px] text-muted-foreground">Starting...</span>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-0.5 min-w-[100px]">
      <div className="flex items-center gap-1.5">
        <Progress value={progress} className="h-1.5 w-20" />
        <span className="text-[10px] font-mono text-blue-400">{progress}%</span>
      </div>
      {totalRows > 0 && (
        <span className="text-[9px] text-muted-foreground font-mono leading-none">
          {rowsLoaded.toLocaleString()} / {totalRows.toLocaleString()} rows
          {remaining != null && remaining > 0 ? ` · ~${remaining}s left` : ''}
        </span>
      )}
    </div>
  );
}

// ── Score Row + Expandable Detail ─────────────────────────────

function ScoreRow({
  score,
  filename,
  entityName,
  isExpanded,
  onToggle,
  onAutoMap,
  isAutoMapping,
  promotion,
  promotionThreshold,
  onPromote,
  isSelected,
  onSelectToggle,
}: {
  score: QualificationScore;
  filename?: string;
  entityName: string;
  isExpanded: boolean;
  onToggle: () => void;
  onAutoMap: () => void;
  isAutoMapping: boolean;
  promotion?: FilePromotionResponse;
  promotionThreshold: number;
  onPromote: () => void;
  isSelected: boolean;
  onSelectToggle: () => void;
}) {
  const readiness = score.readiness_score !== null ? Number(score.readiness_score) : null;
  const confidence = score.confidence_score !== null ? Number(score.confidence_score) : null;
  const effectiveDecision = score.decision_override || score.decision;

  return (
    <>
      <tr
        className={`border-b border-border/50 hover:bg-muted/20 cursor-pointer transition-colors ${isSelected ? 'bg-blue-500/5' : ''}`}
        onClick={onToggle}
      >
        <td className="px-4 py-3 w-8">
          <Checkbox
            checked={isSelected}
            onCheckedChange={() => onSelectToggle()}
            onClick={(e) => e.stopPropagation()}
          />
        </td>
        <td className="px-4 py-3 w-8">
          {isExpanded
            ? <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />
            : <ChevronRight className="w-3.5 h-3.5 text-muted-foreground" />
          }
        </td>
        <td className="px-4 py-3">
          <span className="text-xs font-medium text-foreground" title={score.file_id}>
            {filename || `${score.file_id.slice(0, 8)}...`}
          </span>
        </td>
        <td className="px-4 py-3">
          <Badge variant="secondary" className="text-[10px]">
            {entityName}
          </Badge>
        </td>
        <td className="px-4 py-3">
          <div className="flex items-center gap-2">
            <div className="w-16">
              <Progress value={readiness ?? 0} className="h-1.5" />
            </div>
            <span className="text-xs font-mono text-foreground">
              {readiness !== null ? readiness.toFixed(1) : '—'}
            </span>
          </div>
        </td>
        <td className="px-4 py-3 text-xs font-mono text-muted-foreground">
          {confidence !== null ? (confidence * 100).toFixed(0) + '%' : '—'}
        </td>
        <td className="px-4 py-3">
          <QualificationBadge
            decision={score.decision}
            decisionOverride={score.decision_override}
          />
        </td>
        <td className="px-4 py-3 text-xs font-mono text-muted-foreground">
          {score.hard_blocks?.length || 0}
        </td>
        <td className="px-4 py-3 text-xs text-muted-foreground whitespace-nowrap">
          {score.scored_at
            ? new Date(score.scored_at).toLocaleDateString('en-GB', {
                day: '2-digit', month: 'short', year: 'numeric',
              })
            : '—'
          }
        </td>
        <td className="px-4 py-3">
          <div className="flex items-center gap-1">
            <Button
              size="sm"
              variant="ghost"
              className="h-7 text-[10px] gap-1"
              title="Auto-create alias groups from file columns"
              onClick={(e) => { e.stopPropagation(); onAutoMap(); }}
              disabled={isAutoMapping}
            >
              {isAutoMapping ? (
                <Loader2 className="w-3 h-3 animate-spin" />
              ) : (
                <BookOpen className="w-3 h-3" />
              )}
              Auto-Map
            </Button>
            {promotion ? (
              promotion.promotion_status === 'in_progress' && promotion.celery_task_id ? (
                <PromotionProgress celeryTaskId={promotion.celery_task_id} />
              ) : (
                <Badge
                  variant="outline"
                  className={`text-[10px] ${
                    promotion.promotion_status === 'completed'
                      ? 'text-emerald-500 border-emerald-500/30'
                      : promotion.promotion_status === 'failed'
                      ? 'text-red-400 border-red-400/30'
                      : 'text-muted-foreground'
                  }`}
                >
                  {promotion.promotion_status === 'completed' ? 'Promoted' :
                   promotion.promotion_status === 'failed' ? 'Failed' : promotion.promotion_status}
                </Badge>
              )
            ) : readiness !== null && (readiness >= promotionThreshold || effectiveDecision === 'READY_FOR_LOAD' || effectiveDecision === 'READY_WITH_FIXES') && effectiveDecision !== 'BLOCKED' ? (
              <Button
                size="sm"
                variant="outline"
                className="h-7 text-[10px] gap-1"
                title="Promote file to source table"
                onClick={(e) => { e.stopPropagation(); onPromote(); }}
              >
                <Database className="w-3 h-3" />
                Promote
              </Button>
            ) : readiness !== null ? (
              <Button
                size="sm"
                variant="ghost"
                className="h-7 text-[10px] gap-1 text-muted-foreground cursor-not-allowed"
                disabled
                title={
                  effectiveDecision === 'BLOCKED'
                    ? 'File is blocked — override decision to enable promotion'
                    : `Readiness ${readiness.toFixed(0)}% is below the ${promotionThreshold}% threshold`
                }
              >
                <Database className="w-3 h-3" />
                Promote
              </Button>
            ) : null}
          </div>
        </td>
      </tr>

      {/* Expanded Detail */}
      {isExpanded && (
        <tr>
          <td colSpan={10} className="p-4 bg-muted/10">
            <ScoreDetail fileId={score.file_id} />
          </td>
        </tr>
      )}
    </>
  );
}

// ── Score Detail Panel ────────────────────────────────────────

function ScoreDetail({ fileId }: { fileId: string }) {
  return <QualificationReport fileId={fileId} />;
}
