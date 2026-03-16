/**
 * QualificationReport — Comprehensive problems report for a scored file.
 *
 * Sections:
 * 1. Top Summary Row (Readiness, Confidence, Decision)
 * 2. Promotion Banners (recommendation + status)
 * 3. Report Action Bar (Accept / Accept-with-Fixes / Reject / Override)
 * 4. Override Reason display (if overridden)
 * 5. Hard Blocks Callout (red, always visible)
 * 6. File Overview (collapsible, default open)
 * 7. Dimension Breakdown — clickable DimensionCards (collapsible, default open)
 * 8. Enhanced Column Quality Table with match status (collapsible, default collapsed)
 * 9. Cleanup Activities Checklist (collapsible, default open)
 * 10. Inline Thesaurus Sheet (right panel, opens on +Alias click)
 */
import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import {
  Collapsible, CollapsibleTrigger, CollapsibleContent,
} from '@/components/ui/collapsible';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from '@/components/ui/dialog';
import {
  AlertTriangle, ChevronDown, ChevronRight, Loader2,
  FileSpreadsheet, Info, CheckCircle2, AlertCircle, PenLine, Database,
} from 'lucide-react';
import { useToast } from '@/hooks/use-toast';

import QualificationBadge from '@/components/QualificationBadge';
import DimensionCard from '@/components/qualification/DimensionCard';
import ReportActionBar from '@/components/qualification/ReportActionBar';
import EnhancedColumnTable from '@/components/qualification/EnhancedColumnTable';
import InlineThesaurusSheet from '@/components/qualification/InlineThesaurusSheet';

import {
  useQualificationScore, useQualificationProfile, useOverrideDecision,
} from '@/hooks/useQualification';
import type {
  QualificationScore, QualificationProfile,
  HardBlock, ConfidencePenalty,
} from '@/lib/qualification-types';
import { usePromotionRecommendation, usePromotionStatus, usePromoteFile } from '@/hooks/useFilePromotion';
import { useEntityTypes } from '@/hooks/useProjectData';

interface Props {
  fileId: string;
}

// ── Dimension reference data ─────────────────────────────────

const DIMENSION_LABELS: Record<string, string> = {
  D1: 'Structural Integrity',
  D2: 'Mandatory Completeness',
  D3: 'Domain Validity',
  D4: 'Reference Validity',
  D5: 'Uniqueness & Duplicates',
  D6: 'Mapping Coverage',
  D7: 'Date Effectivity',
  D8: 'Business Rule Compliance',
};

const DIMENSION_KEYS: Record<string, keyof QualificationScore> = {
  D1: 'd1_structural_integrity',
  D2: 'd2_mandatory_completeness',
  D3: 'd3_domain_validity',
  D4: 'd4_reference_validity',
  D5: 'd5_uniqueness_duplicates',
  D6: 'd6_mapping_coverage',
  D7: 'd7_date_effectivity',
  D8: 'd8_business_rule_compliance',
};

const DIMENSION_DESC: Record<string, string> = {
  D1: 'Checks for malformed rows, encoding errors, row shifts, special characters, multiline cells, and comma-in-cell issues.',
  D2: 'Validates that mandatory columns are present and populated above the minimum completeness threshold.',
  D3: 'Checks column values against max lengths, regex patterns, and valid value lists.',
  D4: 'Validates referential integrity against lookup tables (stub — returns 100).',
  D5: 'Detects duplicate rows using natural keys and composite key groups.',
  D6: 'Checks mapping coverage for target system fields (stub — returns 100).',
  D7: 'Validates date columns for format, future dates, and overlapping date ranges.',
  D8: 'Pre-checks source data against Oracle Fusion business rules: cross-column consistency, expected cardinality, data variety, required values, and numeric formats.',
};

function getScoreColor(value: number | null): string {
  if (value === null) return 'text-muted-foreground';
  if (value >= 85) return 'text-emerald-400';
  if (value >= 70) return 'text-amber-400';
  return 'text-red-400';
}

// ── Main Component ───────────────────────────────────────────

export default function QualificationReport({ fileId }: Props) {
  const { data: score, isLoading: scoreLoading } = useQualificationScore(fileId);
  const { data: profile, isLoading: profileLoading } = useQualificationProfile(fileId);
  const { data: promotionRec } = usePromotionRecommendation(fileId);
  const { data: promotionStatus } = usePromotionStatus(fileId);
  const promoteMut = usePromoteFile();
  const { data: entityTypesData } = useEntityTypes();
  const { toast } = useToast();

  // Override dialog state (for the "Override..." button)
  const [showOverrideDialog, setShowOverrideDialog] = useState(false);

  // Thesaurus sheet state
  const [thesaurusOpen, setThesaurusOpen] = useState(false);
  const [thesaurusColumn, setThesaurusColumn] = useState('');

  const handleAddAlias = (columnName: string) => {
    setThesaurusColumn(columnName);
    setThesaurusOpen(true);
  };

  if (scoreLoading || profileLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (!score) {
    return (
      <div className="text-center py-8 text-sm text-muted-foreground">
        No qualification score available for this file.
      </div>
    );
  }

  const readiness = score.readiness_score !== null ? Number(score.readiness_score) : null;
  const confidence = score.confidence_score !== null ? Number(score.confidence_score) : null;
  const effectiveDecision = score.decision_override || score.decision;
  const et = (entityTypesData?.items ?? []).find(e => e.id === score.entity_type_id);
  const entityName = et?.entity_name ?? 'unknown';
  const canPromote = !!promotionRec?.eligible && !promotionStatus;

  return (
    <div className="space-y-4">
      {/* Top Summary Row */}
      <div className="grid grid-cols-3 gap-4">
        <Card className="bg-card">
          <CardContent className="p-4 text-center">
            <p className="text-[11px] text-muted-foreground font-medium mb-1">Readiness Score</p>
            <p className={`text-3xl font-bold ${getScoreColor(readiness)}`}>
              {readiness !== null ? readiness.toFixed(1) : '—'}
            </p>
            <p className="text-[10px] text-muted-foreground mt-0.5">out of 100</p>
          </CardContent>
        </Card>
        <Card className="bg-card">
          <CardContent className="p-4 text-center">
            <p className="text-[11px] text-muted-foreground font-medium mb-1">Confidence</p>
            <p className={`text-3xl font-bold ${confidence !== null && confidence >= 0.85 ? 'text-emerald-400' : confidence !== null && confidence >= 0.65 ? 'text-amber-400' : 'text-red-400'}`}>
              {confidence !== null ? (confidence * 100).toFixed(0) + '%' : '—'}
            </p>
            <p className="text-[10px] text-muted-foreground mt-0.5">
              {(score.confidence_penalties?.length || 0)} penalties
            </p>
          </CardContent>
        </Card>
        <Card className="bg-card">
          <CardContent className="p-4 text-center">
            <p className="text-[11px] text-muted-foreground font-medium mb-2">Decision</p>
            <QualificationBadge
              decision={score.decision}
              decisionOverride={score.decision_override}
              size="md"
            />
            {score.decision_override && (
              <div className="mt-1.5">
                <Badge variant="outline" className="text-[9px] text-purple-400 border-purple-400/30">
                  Override
                </Badge>
                <p className="text-[10px] text-muted-foreground mt-0.5">
                  Original: {score.decision}
                </p>
                {score.decision_overridden_by && (
                  <p className="text-[9px] text-muted-foreground">
                    by {score.decision_overridden_by}
                  </p>
                )}
              </div>
            )}
            {!score.decision_override && score.decision_reason && (
              <p className="text-[10px] text-muted-foreground mt-1.5 line-clamp-2">
                {score.decision_reason}
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Promotion Recommendation Banner */}
      {promotionRec && promotionRec.eligible && !promotionStatus && (
        <Card className="border-blue-500/40 bg-blue-500/5">
          <CardContent className="flex items-center justify-between py-3 px-4">
            <div>
              <p className="text-sm font-medium text-foreground">Ready for Source Table Promotion</p>
              <p className="text-xs text-muted-foreground">
                Readiness score {readiness?.toFixed(1)}% meets the {promotionRec.threshold}% threshold.
                Create a source table to stage this data for cleansing.
              </p>
            </div>
            <Button
              size="sm"
              onClick={() => {
                promoteMut.mutate(
                  { file_id: fileId, project_id: score.project_id, entity_name: entityName },
                  {
                    onSuccess: () => toast({ title: 'Promotion Started', description: 'Check the Source Tables page for progress.' }),
                    onError: (err) => toast({ title: 'Promotion Failed', description: err.message, variant: 'destructive' }),
                  },
                );
              }}
              disabled={promoteMut.isPending}
            >
              {promoteMut.isPending ? <Loader2 className="w-3 h-3 animate-spin mr-1" /> : <Database className="w-3 h-3 mr-1" />}
              Promote to Source Table
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Promotion Status Banner (already promoted) */}
      {promotionStatus && (
        <Card className={
          promotionStatus.promotion_status === 'completed'
            ? 'border-emerald-500/40 bg-emerald-500/5'
            : promotionStatus.promotion_status === 'in_progress'
            ? 'border-blue-500/40 bg-blue-500/5'
            : 'border-red-500/40 bg-red-500/5'
        }>
          <CardContent className="flex items-center justify-between py-3 px-4">
            <div className="flex items-center gap-2">
              <Database className="w-4 h-4" />
              <div>
                <p className="text-sm font-medium">
                  {promotionStatus.promotion_status === 'completed' ? 'Promoted to Source Table' :
                   promotionStatus.promotion_status === 'in_progress' ? 'Promotion in Progress...' : 'Promotion Failed'}
                </p>
                {promotionStatus.source_table_name && (
                  <p className="text-xs text-muted-foreground">Table: {promotionStatus.source_table_name}</p>
                )}
              </div>
            </div>
            <Badge variant="outline" className={`text-[10px] ${
              promotionStatus.promotion_status === 'completed' ? 'text-emerald-500 border-emerald-500/30' :
              promotionStatus.promotion_status === 'in_progress' ? 'text-blue-400 border-blue-400/30' :
              'text-red-400 border-red-400/30'
            }`}>
              {promotionStatus.promotion_status}
            </Badge>
          </CardContent>
        </Card>
      )}

      {/* Report Action Bar (Accept / Reject / Override) */}
      <ReportActionBar
        fileId={fileId}
        projectId={score.project_id}
        entityName={entityName}
        currentDecision={effectiveDecision}
        canPromote={canPromote}
        onOverrideDialog={() => setShowOverrideDialog(true)}
      />

      {/* Override Reason (if overridden) */}
      {score.decision_override && score.decision_override_reason && (
        <Card className="bg-purple-500/5 border-purple-500/30">
          <CardContent className="p-3">
            <div className="flex items-center gap-1.5 mb-1">
              <PenLine className="w-3.5 h-3.5 text-purple-400" />
              <span className="text-[10px] font-semibold text-purple-400 uppercase tracking-wider">
                Override Reason
              </span>
            </div>
            <p className="text-[11px] text-foreground">{score.decision_override_reason}</p>
            <p className="text-[9px] text-muted-foreground mt-1">
              Overridden by {score.decision_overridden_by || 'unknown'}
              {score.decision_overridden_at && (
                <> on {new Date(score.decision_overridden_at).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })}</>
              )}
            </p>
          </CardContent>
        </Card>
      )}

      {/* Section 1: Hard Blocks Callout */}
      {score.hard_blocks && score.hard_blocks.length > 0 && (
        <HardBlocksCallout blocks={score.hard_blocks} />
      )}

      {/* Section 2: File Overview */}
      {profile && (
        <CollapsibleSection title="File Overview" icon={FileSpreadsheet} defaultOpen>
          <FileOverview profile={profile} />
        </CollapsibleSection>
      )}

      {/* Section 3: Dimension Breakdown — clickable cards */}
      <CollapsibleSection title="Dimension Breakdown" icon={AlertCircle} defaultOpen>
        <div className="space-y-2">
          {Object.entries(DIMENSION_KEYS).map(([dimCode, key]) => {
            const rawVal = score[key];
            const value = rawVal !== null && rawVal !== undefined ? Number(rawVal) : null;
            const detail = score.dimension_details?.[dimCode];
            const isStub = detail?.is_stub === true;
            const weight = score.weights_snapshot?.[dimCode];

            if (value === null && !isStub) return null;

            return (
              <DimensionCard
                key={dimCode}
                dimCode={dimCode}
                label={DIMENSION_LABELS[dimCode]}
                description={DIMENSION_DESC[dimCode] ?? 'Custom dimension.'}
                score={value}
                weight={weight}
                isStub={isStub}
                detail={detail}
                onAddAlias={handleAddAlias}
              />
            );
          })}
        </div>
      </CollapsibleSection>

      {/* Section 4: Enhanced Column Quality Table */}
      {profile && profile.column_profiles && profile.column_profiles.length > 0 && (
        <CollapsibleSection title={`Column Quality (${profile.column_count} columns)`} icon={FileSpreadsheet} defaultOpen={false}>
          <EnhancedColumnTable
            columns={profile.column_profiles}
            score={score}
            onAddAlias={handleAddAlias}
          />
        </CollapsibleSection>
      )}

      {/* Section 5: Cleanup Activities */}
      {((score.recommended_actions?.length ?? 0) > 0 || (score.confidence_penalties?.length ?? 0) > 0) && (
        <CollapsibleSection title="Cleanup Activities" icon={CheckCircle2} defaultOpen>
          <CleanupActivities
            actions={score.recommended_actions ?? []}
            penalties={score.confidence_penalties ?? []}
            decisionReason={score.decision_reason}
          />
        </CollapsibleSection>
      )}

      {/* Override Dialog (advanced — full select dropdown) */}
      {showOverrideDialog && (
        <OverrideDialog
          fileId={fileId}
          currentDecision={effectiveDecision}
          onClose={() => setShowOverrideDialog(false)}
        />
      )}

      {/* Inline Thesaurus Sheet */}
      <InlineThesaurusSheet
        open={thesaurusOpen}
        onClose={() => setThesaurusOpen(false)}
        prefilledColumnName={thesaurusColumn}
        fileId={fileId}
        entityTypeId={score.entity_type_id}
        projectId={score.project_id}
      />
    </div>
  );
}

// ── Override Dialog (advanced, full dropdown) ─────────────────

function OverrideDialog({
  fileId,
  currentDecision,
  onClose,
}: {
  fileId: string;
  currentDecision: string;
  onClose: () => void;
}) {
  const [decision, setDecision] = useState('');
  const [reason, setReason] = useState('');
  const overrideMut = useOverrideDecision();
  const { toast } = useToast();

  const handleSubmit = () => {
    if (!decision || !reason.trim()) return;
    overrideMut.mutate(
      { fileId, data: { decision, reason: reason.trim() } },
      {
        onSuccess: () => {
          toast({ title: 'Decision overridden' });
          onClose();
        },
        onError: (err) => {
          toast({ title: 'Error', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  return (
    <Dialog open onOpenChange={() => onClose()}>
      <DialogContent className="max-w-lg w-[90vw]">
        <DialogHeader>
          <DialogTitle className="text-sm">Override Decision</DialogTitle>
          <DialogDescription className="text-xs">
            Manually change the qualification decision for this file.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <p className="text-xs text-muted-foreground">
            Current decision: <span className="font-medium text-foreground">{currentDecision}</span>
          </p>
          <div>
            <Label className="text-xs">New Decision</Label>
            <Select value={decision} onValueChange={setDecision}>
              <SelectTrigger className="h-8 text-xs mt-1">
                <SelectValue placeholder="Select decision..." />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="REVIEW">Review</SelectItem>
                <SelectItem value="EXCEPTION_APPROVED">Exception Approved</SelectItem>
                <SelectItem value="BLOCKED">Blocked</SelectItem>
                <SelectItem value="READY_FOR_LOAD">Ready for Load</SelectItem>
                <SelectItem value="READY_WITH_FIXES">Ready with Fixes</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div>
            <Label className="text-xs">Reason (required)</Label>
            <Textarea
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Explain why this decision is being overridden..."
              className="text-xs mt-1 h-24"
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button
            size="sm"
            onClick={handleSubmit}
            disabled={!decision || !reason.trim() || overrideMut.isPending}
          >
            {overrideMut.isPending && <Loader2 className="w-3 h-3 animate-spin mr-1" />}
            Apply Override
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ── Collapsible Section Wrapper ──────────────────────────────

function CollapsibleSection({
  title,
  icon: Icon,
  defaultOpen,
  children,
}: {
  title: string;
  icon: React.ElementType;
  defaultOpen: boolean;
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <Collapsible open={open} onOpenChange={setOpen}>
      <Card className="bg-card border-border">
        <CollapsibleTrigger asChild>
          <CardHeader className="pb-0 cursor-pointer hover:bg-muted/20 transition-colors">
            <CardTitle className="text-sm font-semibold flex items-center gap-2">
              {open
                ? <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />
                : <ChevronRight className="w-3.5 h-3.5 text-muted-foreground" />
              }
              <Icon className="w-4 h-4 text-muted-foreground" />
              {title}
            </CardTitle>
          </CardHeader>
        </CollapsibleTrigger>
        <CollapsibleContent>
          <CardContent className="pt-3">
            {children}
          </CardContent>
        </CollapsibleContent>
      </Card>
    </Collapsible>
  );
}

// ── Section 1: Hard Blocks ───────────────────────────────────

function HardBlocksCallout({ blocks }: { blocks: HardBlock[] }) {
  return (
    <Card className="bg-card border-red-500/40">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-semibold text-red-400 flex items-center gap-1.5">
          <AlertTriangle className="w-4 h-4" />
          Hard Blocks ({blocks.length}) — File cannot proceed until resolved
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        {blocks.map((hb, i) => (
          <div key={i} className="p-2.5 rounded-md bg-red-500/10 border border-red-500/20">
            <div className="flex items-center gap-2 mb-1">
              <Badge variant="outline" className="text-[9px] text-red-400 border-red-400/30 font-mono">
                {hb.dimension}
              </Badge>
              <span className="text-[10px] text-muted-foreground font-mono">
                threshold: {hb.threshold}% | actual: {typeof hb.actual === 'number' ? hb.actual.toFixed(1) : hb.actual}%
              </span>
            </div>
            <p className="text-[11px] text-red-300">{hb.message}</p>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

// ── Section 2: File Overview ─────────────────────────────────

function FileOverview({ profile }: { profile: QualificationProfile }) {
  const metrics: { label: string; value: string | number | null; warn?: boolean }[] = [
    { label: 'Rows', value: profile.row_count?.toLocaleString() ?? '—' },
    { label: 'Columns', value: profile.column_count?.toLocaleString() ?? '—' },
    { label: 'Encoding', value: profile.file_encoding ?? '—' },
    { label: 'Delimiter', value: profile.delimiter ? JSON.stringify(profile.delimiter) : '—' },
    { label: 'Has Header', value: profile.has_header === null ? '—' : profile.has_header ? 'Yes' : 'No' },
    { label: 'Null %', value: profile.total_null_pct !== null ? profile.total_null_pct.toFixed(1) + '%' : '—', warn: (profile.total_null_pct ?? 0) > 10 },
    { label: 'Duplicate %', value: profile.total_duplicate_pct !== null ? profile.total_duplicate_pct.toFixed(1) + '%' : '—', warn: (profile.total_duplicate_pct ?? 0) > 5 },
    { label: 'Malformed Rows', value: profile.malformed_row_count?.toLocaleString() ?? '0', warn: (profile.malformed_row_count ?? 0) > 0 },
    { label: 'Row Shifts', value: profile.row_shift_count?.toLocaleString() ?? '0', warn: (profile.row_shift_count ?? 0) > 0 },
    { label: 'Encoding Errors', value: profile.encoding_errors?.toLocaleString() ?? '0', warn: (profile.encoding_errors ?? 0) > 0 },
    { label: 'Special Char %', value: profile.special_char_pct !== null ? profile.special_char_pct.toFixed(1) + '%' : '—', warn: (profile.special_char_pct ?? 0) > 5 },
    { label: 'Multiline %', value: profile.multiline_pct !== null ? profile.multiline_pct.toFixed(1) + '%' : '—', warn: (profile.multiline_pct ?? 0) > 10 },
    { label: 'Comma-in-Cell %', value: profile.comma_in_cell_pct !== null ? profile.comma_in_cell_pct.toFixed(1) + '%' : '—', warn: (profile.comma_in_cell_pct ?? 0) > 10 },
    { label: 'Empty Columns', value: profile.empty_column_count?.toLocaleString() ?? '0', warn: (profile.empty_column_count ?? 0) > 0 },
  ];

  return (
    <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 gap-3">
      {metrics.map((m) => (
        <div
          key={m.label}
          className={`p-2 rounded-md border text-center ${
            m.warn
              ? 'border-red-500/30 bg-red-500/5'
              : 'border-border/50 bg-muted/10'
          }`}
        >
          <p className="text-[10px] text-muted-foreground mb-0.5">{m.label}</p>
          <p className={`text-xs font-mono font-bold ${m.warn ? 'text-red-400' : 'text-foreground'}`}>
            {m.value ?? '—'}
          </p>
        </div>
      ))}
    </div>
  );
}

// ── Section 5: Cleanup Activities ────────────────────────────

function CleanupActivities({
  actions,
  penalties,
  decisionReason,
}: {
  actions: string[];
  penalties: ConfidencePenalty[];
  decisionReason: string | null;
}) {
  // Categorize actions by prefix
  const blocking = actions.filter((a) => a.includes('[BLOCKING]'));
  const dimensional = actions.filter((a) => /\[D[1-8]\]/.test(a) && !a.includes('[BLOCKING]'));
  const general = actions.filter((a) => !a.includes('[BLOCKING]') && !/\[D[1-8]\]/.test(a));

  return (
    <div className="space-y-4">
      {/* Blocking actions */}
      {blocking.length > 0 && (
        <div>
          <p className="text-[10px] font-semibold text-red-400 uppercase tracking-wider mb-1.5">
            Blocking Issues
          </p>
          <div className="space-y-1">
            {blocking.map((a, i) => (
              <div key={i} className="flex items-start gap-2 text-[11px] text-red-300 p-1.5 rounded-md bg-red-500/5 border border-red-500/15">
                <AlertTriangle className="w-3 h-3 shrink-0 mt-0.5" />
                <span>{a}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Dimensional actions */}
      {dimensional.length > 0 && (
        <div>
          <p className="text-[10px] font-semibold text-amber-400 uppercase tracking-wider mb-1.5">
            Dimension Issues
          </p>
          <div className="space-y-1">
            {dimensional.map((a, i) => (
              <div key={i} className="flex items-start gap-2 text-[11px] text-amber-300 p-1.5 rounded-md bg-amber-500/5 border border-amber-500/15">
                <AlertCircle className="w-3 h-3 shrink-0 mt-0.5" />
                <span>{a}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* General actions */}
      {general.length > 0 && (
        <div>
          <p className="text-[10px] font-semibold text-blue-400 uppercase tracking-wider mb-1.5">
            General Recommendations
          </p>
          <div className="space-y-1">
            {general.map((a, i) => (
              <div key={i} className="flex items-start gap-2 text-[11px] text-blue-300 p-1.5 rounded-md bg-blue-500/5 border border-blue-500/15">
                <Info className="w-3 h-3 shrink-0 mt-0.5" />
                <span>{a}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Confidence Penalties */}
      {penalties.length > 0 && (
        <div>
          <p className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider mb-1.5">
            Confidence Penalties
          </p>
          <div className="space-y-1">
            {penalties.map((p, i) => (
              <div key={i} className="flex items-center justify-between text-[11px] p-1.5 rounded-md bg-muted/20 border border-border/50">
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="text-[9px] font-mono">{p.type}</Badge>
                  <span className="text-muted-foreground">{p.reason}</span>
                </div>
                <span className="text-red-400 font-mono font-bold">
                  {p.impact > 0 ? '-' : ''}{(Math.abs(p.impact) * 100).toFixed(0)}%
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Decision Rationale */}
      {decisionReason && (
        <div className="p-3 rounded-md bg-muted/20 border border-border/50">
          <div className="flex items-center gap-1.5 mb-1">
            <Info className="w-3.5 h-3.5 text-muted-foreground" />
            <p className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">
              Decision Rationale
            </p>
          </div>
          <p className="text-[11px] text-foreground">{decisionReason}</p>
        </div>
      )}
    </div>
  );
}
