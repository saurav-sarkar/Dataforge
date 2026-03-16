/**
 * DFSecure — AI Risk Assessment Panel
 * Shows risk score badge, AI-generated findings, and recommended actions.
 * Used in UsersTab detail view and as standalone panel.
 */
import { useState } from 'react'
import { Brain, ShieldAlert, ShieldCheck, AlertTriangle, Loader2, RefreshCw, ChevronDown, ChevronRight } from 'lucide-react'
import { useDFSecureAssessUserRisk } from '../../hooks/useDFSecure'
import type { RiskAssessmentResult, RiskFinding } from '../../lib/dfsecure-api'

const SEVERITY_COLORS: Record<string, string> = {
  LOW: 'text-emerald-500 bg-emerald-500/10',
  MEDIUM: 'text-amber-500 bg-amber-500/10',
  HIGH: 'text-orange-500 bg-orange-500/10',
  CRITICAL: 'text-red-500 bg-red-500/10',
}

const CATEGORY_LABELS: Record<string, string> = {
  SOD_CONFLICT: 'SoD Conflict',
  EXCESSIVE_PRIVILEGE: 'Excessive Privilege',
  DORMANT_ROLE: 'Dormant Role',
  DATA_ACCESS_BREADTH: 'Data Access Breadth',
  ACCOUNT_ANOMALY: 'Account Anomaly',
  COMPLIANCE_RISK: 'Compliance Risk',
}

export function RiskScoreBadge({ score, size = 'sm' }: { score: number | null | undefined; size?: 'sm' | 'md' | 'lg' }) {
  if (score == null) {
    return (
      <span className="px-1.5 py-0.5 text-[10px] font-medium rounded bg-muted text-muted-foreground">
        N/A
      </span>
    )
  }

  const color =
    score <= 20 ? 'bg-emerald-500/15 text-emerald-600 border-emerald-500/30' :
    score <= 40 ? 'bg-blue-500/15 text-blue-600 border-blue-500/30' :
    score <= 60 ? 'bg-amber-500/15 text-amber-600 border-amber-500/30' :
    score <= 80 ? 'bg-orange-500/15 text-orange-600 border-orange-500/30' :
    'bg-red-500/15 text-red-600 border-red-500/30'

  const sizeClass = size === 'lg' ? 'px-3 py-1.5 text-lg font-bold' : size === 'md' ? 'px-2 py-1 text-sm font-semibold' : 'px-1.5 py-0.5 text-[11px] font-semibold'

  return (
    <span className={`${sizeClass} rounded border ${color} tabular-nums`}>
      {score}
    </span>
  )
}

function FindingCard({ finding }: { finding: RiskFinding }) {
  const [expanded, setExpanded] = useState(false)
  const severityClass = SEVERITY_COLORS[finding.severity] || SEVERITY_COLORS.LOW
  const categoryLabel = CATEGORY_LABELS[finding.category] || finding.category

  return (
    <div className="border border-border rounded-lg p-3 bg-card">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-2 w-full text-left"
      >
        {expanded ? <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" /> : <ChevronRight className="w-3.5 h-3.5 text-muted-foreground" />}
        <span className={`px-1.5 py-0.5 text-[10px] font-semibold rounded ${severityClass}`}>
          {finding.severity}
        </span>
        <span className="text-xs font-medium text-muted-foreground">{categoryLabel}</span>
        <span className="text-sm flex-1 truncate">{finding.description}</span>
      </button>
      {expanded && (
        <div className="mt-2 pl-6 text-sm text-muted-foreground">
          <p className="mb-1"><span className="font-medium text-foreground">Finding:</span> {finding.description}</p>
          <p><span className="font-medium text-foreground">Recommendation:</span> {finding.recommendation}</p>
        </div>
      )}
    </div>
  )
}

interface AIRiskPanelProps {
  userId: string
  currentScore?: number | null
  currentAssessment?: RiskAssessmentResult | null
  assessedAt?: string | null
}

export default function AIRiskPanel({ userId, currentScore, currentAssessment, assessedAt }: AIRiskPanelProps) {
  const [result, setResult] = useState<RiskAssessmentResult | null>(null)
  const assessMutation = useDFSecureAssessUserRisk()

  const assessment = result || currentAssessment
  const score = result?.risk_score ?? currentScore
  const riskLevel = result?.risk_level ?? assessment?.risk_level
  const lastAssessed = result?.assessed_at ?? assessedAt

  const handleAssess = () => {
    assessMutation.mutate(userId, {
      onSuccess: (data) => setResult(data),
    })
  }

  const RiskIcon = score == null ? Brain : score <= 40 ? ShieldCheck : score <= 60 ? AlertTriangle : ShieldAlert
  const iconColor = score == null ? 'text-muted-foreground' : score <= 40 ? 'text-emerald-500' : score <= 60 ? 'text-amber-500' : 'text-red-500'

  return (
    <div className="space-y-4">
      {/* Header with score */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center bg-card border border-border ${iconColor}`}>
            <RiskIcon className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-semibold">AI Risk Assessment</h3>
            <p className="text-xs text-muted-foreground">
              {lastAssessed ? `Last assessed: ${new Date(lastAssessed).toLocaleString()}` : 'Not yet assessed'}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <RiskScoreBadge score={score ?? null} size="lg" />
          <button
            onClick={handleAssess}
            disabled={assessMutation.isPending}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
          >
            {assessMutation.isPending ? (
              <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Analyzing...</>
            ) : (
              <><RefreshCw className="w-3.5 h-3.5" /> {score != null ? 'Re-assess' : 'Assess Risk'}</>
            )}
          </button>
        </div>
      </div>

      {/* Risk Level + Summary */}
      {assessment && (
        <div className="bg-muted/30 rounded-lg p-4">
          {riskLevel && (
            <span className={`inline-block px-2 py-0.5 text-xs font-bold rounded mb-2 ${
              riskLevel === 'LOW' || riskLevel === 'MODERATE' ? 'bg-emerald-500/15 text-emerald-600' :
              riskLevel === 'ELEVATED' ? 'bg-amber-500/15 text-amber-600' :
              riskLevel === 'HIGH' ? 'bg-orange-500/15 text-orange-600' :
              'bg-red-500/15 text-red-600'
            }`}>
              {riskLevel}
            </span>
          )}
          <p className="text-sm">{assessment.summary}</p>
        </div>
      )}

      {/* Findings */}
      {assessment && assessment.findings && assessment.findings.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">
            Findings ({assessment.findings.length})
          </h4>
          <div className="space-y-2">
            {assessment.findings.map((f, i) => (
              <FindingCard key={i} finding={f} />
            ))}
          </div>
        </div>
      )}

      {/* Recommended Actions */}
      {assessment && assessment.recommended_actions && assessment.recommended_actions.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">
            Recommended Actions
          </h4>
          <ul className="space-y-1.5">
            {assessment.recommended_actions.map((action, i) => (
              <li key={i} className="flex items-start gap-2 text-sm">
                <span className="text-primary font-bold mt-0.5">{i + 1}.</span>
                <span>{action}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Error */}
      {assessMutation.isError && (
        <div className="text-sm text-red-500 bg-red-500/10 rounded-lg p-3">
          {assessMutation.error instanceof Error ? assessMutation.error.message : 'Assessment failed'}
        </div>
      )}
    </div>
  )
}
