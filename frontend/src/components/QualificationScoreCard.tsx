/**
 * QualificationScoreCard — Reusable card displaying dimension scores.
 *
 * Shows:
 * - Horizontal bar chart for each dimension (D1-D7)
 * - Readiness score (large number)
 * - Confidence gauge
 * - Decision badge
 * - Hard blocks list
 * - Recommended actions
 */
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { AlertTriangle } from 'lucide-react';
import QualificationBadge from './QualificationBadge';
import type { QualificationScore } from '@/lib/qualification-types';

interface Props {
  score: QualificationScore;
}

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

function getBarColor(value: number | null): string {
  if (value === null) return 'bg-muted';
  if (value >= 85) return 'bg-emerald-500';
  if (value >= 70) return 'bg-amber-500';
  return 'bg-red-500';
}

function getScoreColor(value: number | null): string {
  if (value === null) return 'text-muted-foreground';
  if (value >= 85) return 'text-emerald-400';
  if (value >= 70) return 'text-amber-400';
  return 'text-red-400';
}

export default function QualificationScoreCard({ score }: Props) {
  const readiness = score.readiness_score !== null ? Number(score.readiness_score) : null;
  const confidence = score.confidence_score !== null ? Number(score.confidence_score) : null;

  return (
    <div className="space-y-4">
      {/* Top summary row */}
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
            <QualificationBadge decision={score.decision} size="md" />
            {score.decision_reason && (
              <p className="text-[10px] text-muted-foreground mt-1.5 line-clamp-2">
                {score.decision_reason}
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Dimension Scores */}
      <Card className="bg-card">
        <CardHeader className="pb-3">
          <CardTitle className="text-sm font-semibold">Dimension Scores</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {Object.entries(DIMENSION_KEYS).map(([dimCode, key]) => {
            const rawVal = score[key];
            const value = rawVal !== null && rawVal !== undefined ? Number(rawVal) : null;
            const isStub = score.dimension_details?.[dimCode]?.is_stub === true;
            const weight = score.weights_snapshot?.[dimCode];

            if (value === null && !isStub) return null;

            return (
              <div key={dimCode} className="flex items-center gap-3">
                <div className="w-6 text-[10px] font-mono font-bold text-muted-foreground shrink-0">
                  {dimCode}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[11px] text-foreground truncate">
                      {DIMENSION_LABELS[dimCode]}
                    </span>
                    <div className="flex items-center gap-2">
                      {isStub && (
                        <Badge variant="outline" className="text-[9px] px-1 py-0">stub</Badge>
                      )}
                      {weight !== undefined && (
                        <span className="text-[9px] text-muted-foreground font-mono">
                          w={Number(weight).toFixed(2)}
                        </span>
                      )}
                      <span className={`text-[11px] font-mono font-bold ${getScoreColor(value)}`}>
                        {value !== null ? value.toFixed(1) : '—'}
                      </span>
                    </div>
                  </div>
                  <div className="h-1.5 rounded-full bg-muted overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all ${getBarColor(value)}`}
                      style={{ width: `${value ?? 0}%` }}
                    />
                  </div>
                </div>
              </div>
            );
          })}
        </CardContent>
      </Card>

      {/* Hard Blocks */}
      {score.hard_blocks && score.hard_blocks.length > 0 && (
        <Card className="bg-card border-red-500/30">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold text-red-400 flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4" />
              Hard Blocks ({score.hard_blocks.length})
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {score.hard_blocks.map((hb, i) => (
              <div key={i} className="p-2 rounded-md bg-red-500/10 border border-red-500/20">
                <div className="flex items-center gap-2 mb-0.5">
                  <Badge variant="outline" className="text-[9px] text-red-400 border-red-400/30">
                    {hb.dimension}
                  </Badge>
                  <span className="text-[10px] text-muted-foreground font-mono">
                    threshold: {hb.threshold} | actual: {hb.actual}
                  </span>
                </div>
                <p className="text-[11px] text-red-300">{hb.message}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* Recommended Actions */}
      {score.recommended_actions && score.recommended_actions.length > 0 && (
        <Card className="bg-card">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold">Recommended Actions</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-1">
              {score.recommended_actions.map((action, i) => (
                <li key={i} className="text-[11px] text-muted-foreground flex items-start gap-1.5">
                  <span className="text-muted-foreground/50 mt-0.5">-</span>
                  <span>{action}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
