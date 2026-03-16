/**
 * EnhancedColumnTable — Merged column quality + D2 match status table.
 *
 * Merges two data sources:
 *   - profile.column_profiles (actual file columns with stats)
 *   - score.dimension_details.D2.column_matches (mandatory column match info)
 *
 * Columns: Name | Type | Completeness | Distinct | Match Status | Matched As | Quality | Action
 * Unmatched mandatory columns shown as "Missing" rows at bottom.
 */
import { useMemo } from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { AlertTriangle, Plus } from 'lucide-react';

import type { ColumnProfile, QualificationScore } from '@/lib/qualification-types';

interface Props {
  columns: ColumnProfile[];
  score: QualificationScore;
  onAddAlias: (columnName: string) => void;
}

interface ColumnMatch {
  col: string;
  matched_as: string | null;
  via_alias: boolean;
  found: boolean;
}

export default function EnhancedColumnTable({ columns, score, onAddAlias }: Props) {
  const d2Matches: ColumnMatch[] = score.dimension_details?.D2?.column_matches ?? [];

  // Build problem columns set from violations
  const problemColumns = useMemo(() => {
    const set = new Set<string>();
    if (score.dimension_details) {
      for (const detail of Object.values(score.dimension_details)) {
        const det = detail as Record<string, any>;
        for (const v of det.violations ?? []) {
          const str = typeof v === 'string' ? v : JSON.stringify(v);
          for (const col of columns) {
            if (str.toLowerCase().includes(col.col_name.toLowerCase())) {
              set.add(col.col_name);
            }
          }
        }
      }
    }
    return set;
  }, [score.dimension_details, columns]);

  // Build a lookup: file column name (lower) → match info
  const matchByFileCol = useMemo(() => {
    const map = new Map<string, ColumnMatch>();
    for (const m of d2Matches) {
      if (m.found && m.matched_as) {
        map.set(m.matched_as.toLowerCase(), m);
      }
    }
    return map;
  }, [d2Matches]);

  // Mandatory columns NOT found in the file
  const missingMandatory = useMemo(
    () => d2Matches.filter((m) => !m.found),
    [d2Matches],
  );

  return (
    <div className="overflow-x-auto">
      <table className="w-full">
        <thead>
          <tr className="border-b border-border bg-muted/30">
            {['Column', 'Type', 'Completeness', 'Distinct', 'Match Status', 'Matched As', 'Quality', 'Action'].map((h) => (
              <th key={h} className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-2 text-left">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {/* Existing file columns */}
          {columns.map((cp, i) => {
            const completeness = 100 - (cp.null_pct || 0);
            const quality = completeness >= 95 ? 'Excellent'
              : completeness >= 80 ? 'Good'
              : completeness >= 60 ? 'Warning'
              : 'Low';
            const qualityColors: Record<string, string> = {
              Excellent: 'bg-emerald-500/15 text-emerald-400',
              Good: 'bg-blue-500/15 text-blue-400',
              Warning: 'bg-amber-500/15 text-amber-400',
              Low: 'bg-red-500/15 text-red-400',
            };
            const isProblem = problemColumns.has(cp.col_name);

            // Check if this file column is in D2 matches
            const match = matchByFileCol.get(cp.col_name.toLowerCase());

            return (
              <tr
                key={i}
                className={`border-b border-border/50 hover:bg-muted/20 ${isProblem ? 'bg-red-500/5' : ''}`}
              >
                <td className="px-4 py-2">
                  <span className={`text-xs font-mono font-medium ${isProblem ? 'text-red-400' : 'text-foreground'}`}>
                    {cp.col_name}
                    {isProblem && <AlertTriangle className="w-3 h-3 inline ml-1 text-red-400" />}
                  </span>
                </td>
                <td className="px-4 py-2">
                  <Badge variant="outline" className="text-[10px] font-mono">
                    {cp.dtype_inferred || '—'}
                  </Badge>
                </td>
                <td className="px-4 py-2">
                  <div className="flex items-center gap-2">
                    <div className="w-16">
                      <Progress value={completeness} className="h-1.5" />
                    </div>
                    <span className="text-[11px] font-mono">{completeness.toFixed(1)}%</span>
                  </div>
                </td>
                <td className="px-4 py-2 text-[11px] font-mono text-muted-foreground">
                  {cp.distinct_count?.toLocaleString()}
                </td>
                <td className="px-4 py-2">
                  {match ? (
                    <Badge variant="outline" className="text-[9px] text-emerald-400 border-emerald-400/30">
                      Found
                    </Badge>
                  ) : (
                    <span className="text-[10px] text-muted-foreground">—</span>
                  )}
                </td>
                <td className="px-4 py-2">
                  {match ? (
                    <span className="text-[11px] font-mono text-muted-foreground">
                      {match.col}
                      {match.via_alias && (
                        <Badge variant="outline" className="text-[8px] ml-1 text-blue-400 border-blue-400/30">
                          via alias
                        </Badge>
                      )}
                    </span>
                  ) : (
                    <span className="text-[10px] text-muted-foreground">—</span>
                  )}
                </td>
                <td className="px-4 py-2">
                  <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded-full ${qualityColors[quality]}`}>
                    {quality}
                  </span>
                </td>
                <td className="px-4 py-2">
                  {!match && (
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-5 px-1.5 text-[9px] gap-0.5 text-blue-400 hover:text-blue-300"
                      onClick={(e) => { e.stopPropagation(); onAddAlias(cp.col_name); }}
                    >
                      <Plus className="w-2.5 h-2.5" />
                      Alias
                    </Button>
                  )}
                </td>
              </tr>
            );
          })}

          {/* Missing mandatory columns (not found in file) */}
          {missingMandatory.map((m, i) => (
            <tr key={`missing-${i}`} className="border-b border-border/50 bg-red-500/5">
              <td className="px-4 py-2">
                <span className="text-xs font-mono font-medium text-red-400">
                  {m.col}
                  <AlertTriangle className="w-3 h-3 inline ml-1" />
                </span>
              </td>
              <td className="px-4 py-2 text-[10px] text-muted-foreground">—</td>
              <td className="px-4 py-2 text-[10px] text-muted-foreground">—</td>
              <td className="px-4 py-2 text-[10px] text-muted-foreground">—</td>
              <td className="px-4 py-2">
                <Badge variant="outline" className="text-[9px] text-red-400 border-red-400/30">
                  Not Found
                </Badge>
              </td>
              <td className="px-4 py-2 text-[10px] text-muted-foreground">—</td>
              <td className="px-4 py-2 text-[10px] text-muted-foreground">—</td>
              <td className="px-4 py-2">
                <Button
                  size="sm"
                  variant="ghost"
                  className="h-5 px-1.5 text-[9px] gap-0.5 text-blue-400 hover:text-blue-300"
                  onClick={(e) => { e.stopPropagation(); onAddAlias(m.col); }}
                >
                  <Plus className="w-2.5 h-2.5" />
                  Alias
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
