/**
 * MappingValidationCard — Week 25
 * Shows validation results before mapping execution.
 */
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import {
  ShieldCheck, CheckCircle2, XCircle, AlertTriangle, Info,
} from 'lucide-react'
import type { ValidateMappingResponse, ValidationResult } from '@/lib/mapping-execution-types'

interface MappingValidationCardProps {
  result: ValidateMappingResponse
}

const SEVERITY_CONFIG: Record<string, { icon: React.ElementType; color: string; bg: string }> = {
  critical: { icon: XCircle, color: 'text-red-400', bg: 'bg-red-500/10' },
  error: { icon: XCircle, color: 'text-red-400', bg: 'bg-red-500/10' },
  warning: { icon: AlertTriangle, color: 'text-amber-400', bg: 'bg-amber-500/10' },
  info: { icon: Info, color: 'text-blue-400', bg: 'bg-blue-500/10' },
}

export default function MappingValidationCard({ result }: MappingValidationCardProps) {
  const passRate = result.checks_performed > 0
    ? Math.round((result.checks_passed / result.checks_performed) * 100)
    : 0

  return (
    <Card className="border-border">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm flex items-center gap-2">
          <ShieldCheck className="w-4 h-4" />
          Validation Results — {result.mapping_name}
          <Badge
            variant="outline"
            className={result.is_valid
              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20 ml-auto'
              : 'bg-red-500/10 text-red-400 border-red-500/20 ml-auto'
            }
          >
            {result.is_valid ? 'Valid' : 'Invalid'}
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Summary bar */}
        <div className="flex items-center gap-6 text-xs">
          <div className="flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-muted-foreground">
              <strong className="text-foreground">{result.checks_passed}</strong> passed
            </span>
          </div>
          <div className="flex items-center gap-1.5">
            <XCircle className="w-3.5 h-3.5 text-red-400" />
            <span className="text-muted-foreground">
              <strong className="text-foreground">{result.checks_failed}</strong> failed
            </span>
          </div>
          <div className="flex items-center gap-2 ml-auto">
            <Progress value={passRate} className="h-1.5 w-24" />
            <span className="text-xs font-mono text-muted-foreground">{passRate}%</span>
          </div>
        </div>

        {/* Individual results */}
        <div className="space-y-1.5">
          {result.results.map((r, i) => (
            <ValidationResultRow key={i} result={r} />
          ))}
        </div>

        {/* Recommendations */}
        {result.recommendations && result.recommendations.length > 0 && (
          <div className="pt-2 border-t border-border">
            <p className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider mb-2">
              Recommendations
            </p>
            <ul className="space-y-1">
              {result.recommendations.map((r, i) => (
                <li key={i} className="text-xs text-muted-foreground flex items-start gap-1.5">
                  <Info className="w-3 h-3 text-blue-400 mt-0.5 flex-shrink-0" />
                  {r}
                </li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

function ValidationResultRow({ result }: { result: ValidationResult }) {
  const cfg = SEVERITY_CONFIG[result.severity] ?? SEVERITY_CONFIG.info
  const Icon = result.passed ? CheckCircle2 : cfg.icon

  return (
    <div className={`flex items-center gap-2 px-3 py-2 rounded-md ${result.passed ? '' : cfg.bg}`}>
      <Icon className={`w-3.5 h-3.5 flex-shrink-0 ${result.passed ? 'text-emerald-400' : cfg.color}`} />
      <div className="flex-1 min-w-0">
        <span className="text-xs font-medium text-foreground">{result.check_name}</span>
        <span className="text-[11px] text-muted-foreground ml-2">{result.message}</span>
      </div>
      <Badge variant="outline" className="text-[9px]">{result.check_type}</Badge>
      {result.affected_records != null && (
        <span className="text-[10px] text-muted-foreground">{result.affected_records} rows</span>
      )}
    </div>
  )
}
