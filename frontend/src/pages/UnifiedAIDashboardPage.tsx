// ============================================================================
// DataForge AI — Unified AI Dashboard Page
// Week 23: Combined DFMiner + DASM AI analytics overview.
// ============================================================================

import { useState } from 'react'
import {
  Brain, Pickaxe, Columns3, Activity, TrendingUp, Users,
  ThumbsUp, CheckCircle2, XCircle, Clock, Database
} from 'lucide-react'
import { useUnifiedDashboard } from '../hooks/useUnifiedDashboard'

const PERIOD_OPTIONS = [
  { label: '7 days', value: 7 },
  { label: '14 days', value: 14 },
  { label: '30 days', value: 30 },
  { label: '90 days', value: 90 },
]

function StatCard({ icon: Icon, label, value, sub, color = 'text-primary' }: {
  icon: React.ElementType; label: string; value: string | number; sub?: string; color?: string
}) {
  return (
    <div className="bg-card border border-border rounded-xl p-4 flex items-start gap-3">
      <div className={`p-2 rounded-lg bg-muted/50 ${color}`}>
        <Icon className="w-5 h-5" />
      </div>
      <div className="min-w-0">
        <p className="text-xs text-muted-foreground truncate">{label}</p>
        <p className="text-xl font-bold text-foreground">{value}</p>
        {sub && <p className="text-xs text-muted-foreground mt-0.5">{sub}</p>}
      </div>
    </div>
  )
}

export default function UnifiedAIDashboardPage() {
  const [days, setDays] = useState(30)
  const { data, isLoading, error } = useUnifiedDashboard(days)

  if (error) {
    return (
      <div className="p-6">
        <div className="bg-destructive/10 border border-destructive/30 rounded-lg p-4 text-destructive">
          Failed to load AI dashboard: {(error as Error).message}
        </div>
      </div>
    )
  }

  const dfm = data?.dfminer
  const dasm = data?.dasm_mapping

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground flex items-center gap-2">
            <Brain className="w-6 h-6 text-primary" />
            AI Dashboard
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Unified analytics across DFMiner AI + DASM Mapping AI
          </p>
        </div>
        <select
          value={days}
          onChange={e => setDays(Number(e.target.value))}
          className="px-3 py-1.5 text-sm border border-border rounded-lg bg-card text-foreground"
        >
          {PERIOD_OPTIONS.map(o => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-40">
          <div className="w-6 h-6 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
        </div>
      ) : data ? (
        <>
          {/* Combined Overview */}
          <section>
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">
              Combined Overview
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard icon={Activity} label="Total AI Requests" value={data.combined_ai_requests} />
              <StatCard icon={TrendingUp} label="Combined Accuracy" value={`${(data.combined_accuracy * 100).toFixed(1)}%`} />
              <StatCard icon={Database} label="Cross-System Ref Tables" value={data.cross_system_ref_tables} color="text-emerald-500" />
              <StatCard icon={Clock} label="Period" value={`${data.period_days} days`} sub={`Generated: ${new Date(data.generated_at).toLocaleString()}`} />
            </div>
          </section>

          {/* DFMiner AI */}
          <section>
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3 flex items-center gap-2">
              <Pickaxe className="w-4 h-4" /> DFMiner AI Engine
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard icon={Brain} label="AI Queries" value={dfm?.total_queries ?? 0} sub={`${dfm?.successful ?? 0} successful / ${dfm?.failed ?? 0} failed`} />
              <StatCard icon={TrendingUp} label="Avg Confidence" value={`${((dfm?.avg_confidence ?? 0) * 100).toFixed(1)}%`} sub={`Avg ${(dfm?.avg_execution_time_ms ?? 0).toFixed(0)}ms`} />
              <StatCard icon={ThumbsUp} label="Feedback" value={dfm?.total_feedback ?? 0} sub={`${dfm?.positive_feedback ?? 0} positive / ${dfm?.negative_feedback ?? 0} negative`} color="text-emerald-500" />
              <StatCard icon={Users} label="Unique Users" value={dfm?.unique_users ?? 0} sub={`Correction rate: ${((dfm?.correction_rate ?? 0) * 100).toFixed(1)}%`} />
            </div>
          </section>

          {/* DASM AI Mapping */}
          <section>
            <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3 flex items-center gap-2">
              <Columns3 className="w-4 h-4" /> DASM AI Mapping
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard icon={Brain} label="Total Suggestions" value={dasm?.total_suggestions ?? 0} sub={`${dasm?.thesaurus_count ?? 0} thesaurus / ${dasm?.ai_count ?? 0} AI`} />
              <StatCard icon={CheckCircle2} label="Accepted" value={dasm?.accepted ?? 0} sub={`Rate: ${((dasm?.acceptance_rate ?? 0) * 100).toFixed(1)}%`} color="text-emerald-500" />
              <StatCard icon={XCircle} label="Rejected" value={dasm?.rejected ?? 0} sub={`${dasm?.modified ?? 0} modified / ${dasm?.pending ?? 0} pending`} color="text-orange-500" />
              <StatCard icon={TrendingUp} label="Avg Confidence" value={`${((dasm?.avg_confidence ?? 0) * 100).toFixed(1)}%`} sub={`${dasm?.unique_mappings ?? 0} unique mappings`} />
            </div>
          </section>
        </>
      ) : null}
    </div>
  )
}
