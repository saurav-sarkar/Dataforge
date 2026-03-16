// ═══════════════════════════════════════════════════════════
// QualityScoreCard — Compact 6-dimension mapping quality score display
// ═══════════════════════════════════════════════════════════

import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Loader2, ShieldCheck } from 'lucide-react'
import { useMappingQualityScore } from '@/hooks/useAIMappingSuggestions'

const GRADE_COLORS: Record<string, string> = {
  A: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  B: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
  C: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  D: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  F: 'bg-red-500/15 text-red-400 border-red-500/30',
}

interface QualityScoreCardProps {
  mappingId: string
}

export default function QualityScoreCard({ mappingId }: QualityScoreCardProps) {
  const { data: quality, isLoading } = useMappingQualityScore(mappingId)

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 px-3 py-2 rounded-lg border border-border bg-card text-xs text-muted-foreground">
        <Loader2 className="w-3.5 h-3.5 animate-spin" />
        Computing quality score...
      </div>
    )
  }

  if (!quality) return null

  const gradeColor = GRADE_COLORS[quality.grade] ?? GRADE_COLORS.F
  const dims = Object.values(quality.dimensions).sort((a, b) => a.code.localeCompare(b.code))

  return (
    <div className="flex items-start gap-4 px-4 py-3 rounded-lg border border-border bg-card">
      {/* Grade badge */}
      <div className="flex flex-col items-center gap-1">
        <div className={`w-12 h-12 rounded-lg border-2 flex items-center justify-center text-xl font-bold ${gradeColor}`}>
          {quality.grade}
        </div>
        <span className="text-[10px] font-mono text-muted-foreground">{quality.overall_score.toFixed(0)}%</span>
      </div>

      {/* Dimensions */}
      <div className="flex-1 grid grid-cols-3 gap-x-6 gap-y-1.5">
        {dims.map(dim => (
          <div key={dim.code} className="flex items-center gap-2">
            <Badge variant="outline" className="text-[9px] px-1 h-4 font-mono shrink-0 w-8 justify-center">
              {dim.code}
            </Badge>
            <span className="text-[11px] text-muted-foreground truncate flex-1" title={dim.detail}>
              {dim.name}
            </span>
            <Progress value={dim.score} className="h-1.5 w-16 shrink-0" />
            <span className="text-[10px] font-mono text-muted-foreground w-8 text-right">
              {dim.score.toFixed(0)}
            </span>
          </div>
        ))}
      </div>

      {/* Ready badge */}
      <div className="flex flex-col items-center gap-1 shrink-0">
        {quality.ready_for_approval ? (
          <Badge className="bg-emerald-500/15 text-emerald-400 border-emerald-500/30 text-[10px] gap-1">
            <ShieldCheck className="w-3 h-3" /> Ready
          </Badge>
        ) : (
          <Badge variant="outline" className="text-[10px] text-muted-foreground">
            Not Ready
          </Badge>
        )}
        <span className="text-[10px] text-muted-foreground">
          {quality.mapped_fields}/{quality.total_fields} mapped
        </span>
      </div>
    </div>
  )
}
