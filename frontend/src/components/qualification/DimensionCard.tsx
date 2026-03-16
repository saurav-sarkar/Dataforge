/**
 * DimensionCard — Collapsible card for a single qualification dimension.
 *
 * Collapsed: dimCode badge, label, stub/weight indicators, score, color bar, chevron.
 * Expanded:  description, hard blocks (red), violations (amber),
 *            D2 column matching table with [+Alias], D8 rule results table,
 *            green "No issues" when score >= 85 with no violations.
 */
import { useState } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  AlertTriangle, ChevronDown, ChevronRight, CheckCircle2,
  Link2, Plus, ShieldCheck, XCircle,
} from 'lucide-react';

export interface DimensionCardProps {
  dimCode: string;
  label: string;
  description: string;
  score: number | null;
  weight: number | undefined;
  isStub: boolean;
  detail: Record<string, any> | undefined;
  onAddAlias?: (columnName: string) => void;
}

function getScoreColor(value: number | null): string {
  if (value === null) return 'text-muted-foreground';
  if (value >= 85) return 'text-emerald-400';
  if (value >= 70) return 'text-amber-400';
  return 'text-red-400';
}

function getBarColor(value: number | null): string {
  if (value === null) return 'bg-muted';
  if (value >= 85) return 'bg-emerald-500';
  if (value >= 70) return 'bg-amber-500';
  return 'bg-red-500';
}

export default function DimensionCard({
  dimCode, label, description, score, weight, isStub, detail, onAddAlias,
}: DimensionCardProps) {
  const [expanded, setExpanded] = useState(false);

  const violations: string[] = detail?.violations ?? [];
  const hardBlocks: Array<string | Record<string, any>> = detail?.hard_blocks ?? [];
  const hasIssues = violations.length > 0 || hardBlocks.length > 0;

  return (
    <div
      className="rounded-md border border-border/50 bg-muted/5 overflow-hidden transition-colors hover:bg-muted/10"
    >
      {/* Collapsed Header — always visible */}
      <button
        type="button"
        className="w-full flex items-center gap-3 p-3 text-left"
        onClick={() => setExpanded((p) => !p)}
      >
        <Badge variant="outline" className="text-[10px] font-mono font-bold shrink-0">
          {dimCode}
        </Badge>

        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-1">
            <span className="text-xs text-foreground font-medium truncate">
              {label}
            </span>
            <div className="flex items-center gap-2">
              {isStub && (
                <Badge variant="secondary" className="text-[9px] px-1 py-0">stub</Badge>
              )}
              {weight !== undefined && (
                <span className="text-[9px] text-muted-foreground font-mono">
                  w={Number(weight).toFixed(2)}
                </span>
              )}
              <span className={`text-xs font-mono font-bold ${getScoreColor(score)}`}>
                {score !== null ? score.toFixed(1) : '—'}
              </span>
            </div>
          </div>
          <div className="h-1.5 rounded-full bg-muted overflow-hidden">
            <div
              className={`h-full rounded-full transition-all ${getBarColor(score)}`}
              style={{ width: `${score ?? 0}%` }}
            />
          </div>
        </div>

        {/* Status icon */}
        <div className="shrink-0 ml-1">
          {score !== null && score >= 85 && !hasIssues ? (
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          ) : score !== null && score >= 70 && hardBlocks.length === 0 ? (
            <AlertTriangle className="w-3.5 h-3.5 text-amber-400" />
          ) : score !== null && score < 70 ? (
            <XCircle className="w-3.5 h-3.5 text-red-400" />
          ) : isStub ? (
            <span className="text-[10px] text-muted-foreground">—</span>
          ) : null}
        </div>

        {expanded
          ? <ChevronDown className="w-3.5 h-3.5 text-muted-foreground shrink-0" />
          : <ChevronRight className="w-3.5 h-3.5 text-muted-foreground shrink-0" />
        }
      </button>

      {/* Expanded Content */}
      {expanded && (
        <div className="px-3 pb-3 space-y-2 border-t border-border/30 pt-2">
          {/* Description */}
          <p className="text-[10px] text-muted-foreground">{description}</p>

          {/* Hard blocks */}
          {hardBlocks.length > 0 && (
            <div className="space-y-1">
              <p className="text-[10px] font-semibold text-red-400 uppercase tracking-wider">
                Hard Blocks ({hardBlocks.length})
              </p>
              {hardBlocks.map((hb, i) => {
                const isObj = typeof hb === 'object' && hb !== null;
                return (
                  <div key={i} className="flex items-start gap-1.5 text-[10px] text-red-400 p-1.5 rounded bg-red-500/10 border border-red-500/15">
                    <AlertTriangle className="w-3 h-3 shrink-0 mt-0.5" />
                    <div>
                      {isObj && (hb as Record<string, any>).message ? (
                        <>
                          <span className="font-mono text-[9px] text-red-300 mr-1.5">
                            {(hb as Record<string, any>).rule ?? (hb as Record<string, any>).dimension}
                          </span>
                          <span>{(hb as Record<string, any>).message}</span>
                          {(hb as Record<string, any>).threshold != null && (
                            <span className="ml-1 text-red-300/70 font-mono text-[9px]">
                              (threshold: {(hb as Record<string, any>).threshold}% | actual: {typeof (hb as Record<string, any>).actual === 'number' ? Number((hb as Record<string, any>).actual).toFixed(1) : (hb as Record<string, any>).actual}%)
                            </span>
                          )}
                        </>
                      ) : (
                        <span>{typeof hb === 'string' ? hb : JSON.stringify(hb)}</span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Violations */}
          {violations.length > 0 && (
            <div className="space-y-0.5">
              <p className="text-[10px] font-semibold text-amber-400 uppercase tracking-wider">
                Violations ({violations.length})
              </p>
              {violations.map((v, i) => (
                <div key={i} className="flex items-start gap-1.5 text-[10px] text-amber-400">
                  <span className="text-amber-400/50 mt-0.5">-</span>
                  <span>{typeof v === 'string' ? v : JSON.stringify(v)}</span>
                </div>
              ))}
            </div>
          )}

          {/* No issues */}
          {!hasIssues && !isStub && score !== null && score >= 85 && (
            <div className="flex items-center gap-1.5 text-[10px] text-emerald-400">
              <ShieldCheck className="w-3 h-3" />
              <span>No issues detected.</span>
            </div>
          )}

          {/* D2: Column Matching table */}
          {dimCode === 'D2' && detail?.column_matches && detail.column_matches.length > 0 && (
            <D2ColumnMatches
              matches={detail.column_matches}
              onAddAlias={onAddAlias}
            />
          )}

          {/* D8: Rule Results table */}
          {dimCode === 'D8' && detail?.rule_results && detail.rule_results.length > 0 && (
            <D8RuleResults results={detail.rule_results} />
          )}
        </div>
      )}
    </div>
  );
}

// ── D2 Column Matching ────────────────────────────────────────

function D2ColumnMatches({
  matches,
  onAddAlias,
}: {
  matches: Array<{ col: string; matched_as: string | null; via_alias: boolean; found: boolean }>;
  onAddAlias?: (colName: string) => void;
}) {
  return (
    <div className="mt-1 border border-border/40 rounded-md overflow-hidden">
      <div className="flex items-center gap-1.5 px-2.5 py-1.5 bg-muted/20 border-b border-border/40">
        <Link2 className="w-3 h-3 text-muted-foreground" />
        <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">
          Column Matching
        </span>
      </div>
      <table className="w-full">
        <thead>
          <tr className="border-b border-border/30 bg-muted/10">
            <th className="text-[10px] font-medium text-muted-foreground px-2.5 py-1 text-left">Mandatory Column</th>
            <th className="text-[10px] font-medium text-muted-foreground px-2.5 py-1 text-left">Matched File Column</th>
            <th className="text-[10px] font-medium text-muted-foreground px-2.5 py-1 text-center w-20">Via Alias</th>
            {onAddAlias && (
              <th className="text-[10px] font-medium text-muted-foreground px-2.5 py-1 text-center w-16">Action</th>
            )}
          </tr>
        </thead>
        <tbody>
          {matches.map((m, i) => (
            <tr key={i} className={`border-b border-border/20 ${!m.found ? 'bg-red-500/5' : ''}`}>
              <td className="text-[11px] font-mono px-2.5 py-1 text-foreground">{m.col}</td>
              <td className="text-[11px] font-mono px-2.5 py-1">
                {m.found ? (
                  <span className={m.via_alias ? 'text-blue-400' : 'text-muted-foreground'}>
                    {m.matched_as}
                  </span>
                ) : (
                  <span className="text-red-400 text-[10px]">Not found</span>
                )}
              </td>
              <td className="text-[11px] px-2.5 py-1 text-center">
                {m.found && m.via_alias ? (
                  <Badge variant="outline" className="text-[9px] text-blue-400 border-blue-400/30">
                    Alias
                  </Badge>
                ) : (
                  <span className="text-[10px] text-muted-foreground">—</span>
                )}
              </td>
              {onAddAlias && (
                <td className="text-[11px] px-2.5 py-1 text-center">
                  {!m.found && (
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-5 px-1.5 text-[9px] gap-0.5 text-blue-400 hover:text-blue-300"
                      onClick={(e) => {
                        e.stopPropagation();
                        onAddAlias(m.col);
                      }}
                    >
                      <Plus className="w-2.5 h-2.5" />
                      Alias
                    </Button>
                  )}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ── D8 Rule Results ────────────────────────────────────────────

function D8RuleResults({
  results,
}: {
  results: Array<{ rule_id: string; type: string; passed: boolean; skipped?: boolean; message?: string }>;
}) {
  return (
    <div className="mt-1 border border-border/40 rounded-md overflow-hidden">
      <div className="flex items-center gap-1.5 px-2.5 py-1.5 bg-muted/20 border-b border-border/40">
        <ShieldCheck className="w-3 h-3 text-muted-foreground" />
        <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">
          Business Rule Results
        </span>
      </div>
      <table className="w-full">
        <thead>
          <tr className="border-b border-border/30 bg-muted/10">
            <th className="text-[10px] font-medium text-muted-foreground px-2.5 py-1 text-left">Rule ID</th>
            <th className="text-[10px] font-medium text-muted-foreground px-2.5 py-1 text-left">Type</th>
            <th className="text-[10px] font-medium text-muted-foreground px-2.5 py-1 text-center w-20">Result</th>
            <th className="text-[10px] font-medium text-muted-foreground px-2.5 py-1 text-left">Message</th>
          </tr>
        </thead>
        <tbody>
          {results.map((r, i) => (
            <tr key={i} className="border-b border-border/20">
              <td className="text-[11px] font-mono px-2.5 py-1 text-foreground">{r.rule_id}</td>
              <td className="text-[11px] px-2.5 py-1">
                <Badge variant="outline" className="text-[9px] font-mono">{r.type}</Badge>
              </td>
              <td className="text-[11px] px-2.5 py-1 text-center">
                {r.skipped ? (
                  <Badge variant="secondary" className="text-[9px]">Skipped</Badge>
                ) : r.passed ? (
                  <Badge variant="outline" className="text-[9px] text-emerald-400 border-emerald-400/30">
                    Passed
                  </Badge>
                ) : (
                  <Badge variant="outline" className="text-[9px] text-red-400 border-red-400/30">
                    Failed
                  </Badge>
                )}
              </td>
              <td className="text-[11px] px-2.5 py-1 text-muted-foreground truncate max-w-[250px]">
                {r.message ?? '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
