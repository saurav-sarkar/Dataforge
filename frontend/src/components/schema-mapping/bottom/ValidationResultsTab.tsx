// ===============================================================
// ValidationResultsTab -- Validation results + quality score
// ===============================================================

import { useMappingQualityScore } from '@/hooks/useAIMappingSuggestions'
import { useValidateMapping } from '@/hooks/useMappingExecution'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { CheckCircle, XCircle, AlertTriangle, BarChart3 } from 'lucide-react'

interface ValidationResultsTabProps {
  mappingId: string | null
}

const SEVERITY_CONFIG: Record<string, { icon: React.ReactNode; className: string }> = {
  error:   { icon: <XCircle className="h-3.5 w-3.5" />,       className: 'text-red-600' },
  warning: { icon: <AlertTriangle className="h-3.5 w-3.5" />,  className: 'text-amber-600' },
  info:    { icon: <CheckCircle className="h-3.5 w-3.5" />,    className: 'text-blue-500' },
}

function gradeColor(grade: string): string {
  switch (grade) {
    case 'A': return 'text-emerald-600 bg-emerald-50 dark:bg-emerald-950'
    case 'B': return 'text-blue-600 bg-blue-50 dark:bg-blue-950'
    case 'C': return 'text-amber-600 bg-amber-50 dark:bg-amber-950'
    case 'D': return 'text-orange-600 bg-orange-50 dark:bg-orange-950'
    default:  return 'text-red-600 bg-red-50 dark:bg-red-950'
  }
}

export default function ValidationResultsTab({ mappingId }: ValidationResultsTabProps) {
  const validate = useValidateMapping()
  const { data: quality, isLoading: qualityLoading } = useMappingQualityScore(mappingId)

  const handleValidate = () => {
    if (!mappingId) return
    validate.mutate({ mapping_id: mappingId })
  }

  if (!mappingId) {
    return (
      <div className="flex items-center justify-center h-full text-muted-foreground text-sm">
        Select a mapping to run validation.
      </div>
    )
  }

  const result = validate.data
  const hasResults = !!result

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {/* Toolbar */}
      <div className="flex items-center gap-2 px-3 py-2 border-b shrink-0">
        <Button
          size="sm"
          className="h-7 text-xs gap-1.5"
          onClick={handleValidate}
          disabled={validate.isPending}
        >
          {validate.isPending ? (
            <>
              <span className="h-3 w-3 border-2 border-current border-t-transparent rounded-full animate-spin" />
              Validating...
            </>
          ) : (
            <>
              <CheckCircle className="h-3 w-3" />
              Run Validation
            </>
          )}
        </Button>

        {hasResults && (
          <>
            <div className="h-4 w-px bg-border" />
            {result.is_valid ? (
              <Badge className="text-[10px] bg-emerald-100 text-emerald-700 dark:bg-emerald-900 dark:text-emerald-300 gap-1">
                <CheckCircle className="h-3 w-3" />
                VALID
              </Badge>
            ) : (
              <Badge variant="destructive" className="text-[10px] gap-1">
                <XCircle className="h-3 w-3" />
                INVALID
              </Badge>
            )}
            <span className="text-[11px] text-muted-foreground">
              {result.checks_passed}/{result.checks_performed} checks passed
            </span>
          </>
        )}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-4">
        {/* Quality Score Card */}
        {(quality || qualityLoading) && (
          <div className="rounded-lg border p-3">
            <div className="flex items-center gap-2 mb-2">
              <BarChart3 className="h-4 w-4 text-muted-foreground" />
              <span className="text-xs font-semibold">Quality Score</span>
            </div>
            {qualityLoading ? (
              <div className="text-xs text-muted-foreground">Loading quality score...</div>
            ) : quality ? (
              <div className="space-y-2">
                <div className="flex items-center gap-3">
                  <span className={`text-2xl font-bold px-2 py-0.5 rounded ${gradeColor(quality.grade)}`}>
                    {quality.grade}
                  </span>
                  <div>
                    <div className="text-lg font-semibold">{quality.overall_score.toFixed(1)}%</div>
                    <div className="text-[11px] text-muted-foreground">
                      {quality.mapped_fields}/{quality.total_fields} fields mapped
                    </div>
                  </div>
                  {quality.ready_for_approval && (
                    <Badge className="text-[10px] bg-emerald-100 text-emerald-700 dark:bg-emerald-900 dark:text-emerald-300 ml-auto">
                      Ready for Approval
                    </Badge>
                  )}
                </div>
                {/* Dimension bars */}
                <div className="grid grid-cols-3 gap-2">
                  {Object.values(quality.dimensions).map(dim => (
                    <div key={dim.code} className="text-[11px]">
                      <div className="flex justify-between mb-0.5">
                        <span className="text-muted-foreground truncate">{dim.name}</span>
                        <span className="font-medium">{dim.score.toFixed(0)}%</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-muted overflow-hidden">
                        <div
                          className="h-full rounded-full bg-primary transition-all"
                          style={{ width: `${Math.min(100, dim.score)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        )}

        {/* Validation Error */}
        {validate.isError && (
          <div className="rounded-lg border border-destructive/50 p-3 text-sm text-destructive">
            Validation failed: {validate.error?.message ?? 'Unknown error'}
          </div>
        )}

        {/* Not run yet placeholder */}
        {!hasResults && !validate.isPending && !validate.isError && (
          <div className="flex flex-col items-center justify-center py-8 text-muted-foreground text-sm gap-2">
            <CheckCircle className="h-8 w-8 opacity-30" />
            <span>Click "Run Validation" to check mapping configuration.</span>
          </div>
        )}

        {/* Validation Results */}
        {hasResults && (
          <>
            {/* Errors and warnings list */}
            {result.results.length > 0 && (
              <div className="space-y-1">
                <h4 className="text-xs font-semibold mb-1.5">
                  Check Results ({result.results.length})
                </h4>
                {result.results.map((check, i) => {
                  const sev = SEVERITY_CONFIG[check.severity] ?? SEVERITY_CONFIG['info']
                  return (
                    <div
                      key={`${check.check_name}-${i}`}
                      className={`flex items-start gap-2 text-xs p-2 rounded-md border ${
                        check.passed ? 'border-transparent' : 'border-border bg-muted/50'
                      }`}
                    >
                      {check.passed ? (
                        <CheckCircle className="h-3.5 w-3.5 text-emerald-500 shrink-0 mt-0.5" />
                      ) : (
                        <span className={`shrink-0 mt-0.5 ${sev.className}`}>{sev.icon}</span>
                      )}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="font-medium">{check.check_name}</span>
                          <Badge variant="outline" className="text-[9px] h-4">
                            {check.check_type}
                          </Badge>
                          {check.affected_records != null && check.affected_records > 0 && (
                            <span className="text-muted-foreground">
                              ({check.affected_records} records)
                            </span>
                          )}
                        </div>
                        <div className="text-muted-foreground mt-0.5">{check.message}</div>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}

            {/* Recommendations */}
            {result.recommendations && result.recommendations.length > 0 && (
              <div className="space-y-1">
                <h4 className="text-xs font-semibold mb-1.5">Recommendations</h4>
                <ul className="space-y-1 text-xs text-muted-foreground list-disc list-inside">
                  {result.recommendations.map((rec, i) => (
                    <li key={i}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
