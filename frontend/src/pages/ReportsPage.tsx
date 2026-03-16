import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Progress } from '@/components/ui/progress'
import {
  Download, FileText, BarChart3, TrendingUp,
  CheckCircle2, Loader2, Clock,
} from 'lucide-react'
import { toast } from 'sonner'
import { projectsApi } from '@/lib/project-api'
import type { ProjectResponse } from '@/lib/project-types'
import {
  useLoadStatistics,
  useQualityMetrics,
  useExecutiveDashboard,
  useLoadHistory,
  useExportReport,
  useGenerateReport,
} from '@/hooks/useReports'

export default function ReportsPage() {
  const [projectId, setProjectId] = useState<string>('')

  // Project list
  const { data: projectsResp } = useQuery({
    queryKey: ['projects-for-reports'],
    queryFn: () => projectsApi.list({ skip: 0, limit: 100 }),
  })
  const projects: ProjectResponse[] = projectsResp?.items ?? []

  // Report data
  const filterParams = projectId ? { project_id: projectId } : undefined
  const { data: loadStats, isLoading: loadingStats } = useLoadStatistics(filterParams)
  const { data: qualityMetrics } = useQualityMetrics(filterParams)
  const { data: dashboard } = useExecutiveDashboard(filterParams)
  const { data: loadHistory } = useLoadHistory(filterParams ? { ...filterParams, limit: 20 } : { limit: 20 })
  const exportMutation = useExportReport()
  const generateMutation = useGenerateReport()

  const handleExport = (type: 'loads' | 'quality') => {
    exportMutation.mutate(
      { type, format: 'CSV', project_id: projectId || undefined },
      { onSuccess: () => toast.success(`${type} export started`) },
    )
  }

  const handleGenerate = () => {
    generateMutation.mutate(
      { report_type: 'EXECUTIVE_SUMMARY', project_id: projectId || undefined },
      { onSuccess: () => toast.success('Report generated') },
    )
  }

  return (
    <div className="space-y-5 max-w-[1400px]">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">Reports & Analytics</h2>
          <p className="text-xs text-muted-foreground mt-0.5">Conversion dashboards, readiness reports, and sign-off documentation</p>
        </div>
        <div className="flex items-center gap-2">
          <Select value={projectId || '__all__'} onValueChange={(v) => setProjectId(v === '__all__' ? '' : v)}>
            <SelectTrigger className="h-8 w-56 text-xs">
              <SelectValue placeholder="All Projects" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="__all__">All Projects</SelectItem>
              {projects.filter((p) => p.id).map(p => (
                <SelectItem key={p.id} value={p.id}>{p.project_name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-4 gap-4">
        <KPICard
          label="Total Jobs"
          value={loadStats?.total_jobs ?? 0}
          subtext={loadingStats ? 'Loading...' : `${loadStats?.jobs_by_status?.completed ?? 0} completed`}
          icon={BarChart3}
          color="text-blue-400 bg-blue-500/15"
        />
        <KPICard
          label="Success Rate"
          value={loadStats ? `${loadStats.overall_success_rate.toFixed(1)}%` : '—'}
          subtext={loadStats ? `${loadStats.total_records_loaded.toLocaleString()} loaded` : '—'}
          icon={TrendingUp}
          color="text-emerald-400 bg-emerald-500/15"
        />
        <KPICard
          label="Records Loaded"
          value={loadStats?.total_records_loaded?.toLocaleString() ?? '0'}
          subtext={loadStats ? `${loadStats.total_records_failed.toLocaleString()} failed` : '—'}
          icon={CheckCircle2}
          color="text-amber-400 bg-amber-500/15"
        />
        <KPICard
          label="Avg Duration"
          value={loadStats ? `${loadStats.average_job_duration_seconds}s` : '—'}
          subtext={qualityMetrics ? `${qualityMetrics.total_discrepancies} discrepancies` : '—'}
          icon={Clock}
          color="text-violet-400 bg-violet-500/15"
        />
      </div>

      {/* Object Readiness from Executive Dashboard */}
      {dashboard && (
        <Card className="bg-card border-border">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold">
              Object Readiness
              {projectId && projects.find(p => p.id === projectId) && (
                <span className="text-muted-foreground font-normal ml-2">
                  — {projects.find(p => p.id === projectId)?.project_name}
                </span>
              )}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {dashboard.sign_off_progress && typeof dashboard.sign_off_progress === 'object' ? (
              Object.entries(dashboard.sign_off_progress).map(([stage, info]) => {
                const stageInfo = info as Record<string, unknown>
                const approved = Number(stageInfo.approved ?? 0)
                const total = Number(stageInfo.total ?? 1)
                const pct = total > 0 ? Math.round((approved / total) * 100) : 0
                return (
                  <div key={stage} className="flex items-center gap-4">
                    <div className="w-44">
                      <span className="text-xs font-medium text-foreground">{stage.replace(/_/g, ' ')}</span>
                    </div>
                    <div className="flex-1">
                      <Progress value={pct} className="h-2" />
                    </div>
                    <div className="w-16 text-right">
                      <span className="text-xs font-mono font-medium text-foreground">{pct}%</span>
                    </div>
                    <div className="w-20 text-right">
                      <span className="text-[11px] text-muted-foreground">{approved}/{total}</span>
                    </div>
                  </div>
                )
              })
            ) : (
              <p className="text-xs text-muted-foreground py-4 text-center">No sign-off data available</p>
            )}
          </CardContent>
        </Card>
      )}

      {/* Quality Metrics */}
      {qualityMetrics && (
        <Card className="bg-card border-border">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm font-semibold">Data Quality</CardTitle>
              <Button
                variant="outline"
                size="sm"
                className="gap-1.5 text-xs"
                onClick={() => handleExport('quality')}
                disabled={exportMutation.isPending}
              >
                <Download className="w-3.5 h-3.5" /> Export
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-4 gap-4 text-center">
              <div>
                <div className="text-2xl font-bold text-foreground">
                  {qualityMetrics.average_match_percentage.toFixed(1)}%
                </div>
                <div className="text-[10px] text-muted-foreground uppercase tracking-wide">Match Rate</div>
              </div>
              <div>
                <div className="text-2xl font-bold text-foreground">{qualityMetrics.total_reconciliations}</div>
                <div className="text-[10px] text-muted-foreground uppercase tracking-wide">Reconciliations</div>
              </div>
              <div>
                <div className="text-2xl font-bold text-emerald-400">{qualityMetrics.approved_reconciliations}</div>
                <div className="text-[10px] text-muted-foreground uppercase tracking-wide">Approved</div>
              </div>
              <div>
                <div className="text-2xl font-bold text-red-400">{qualityMetrics.total_discrepancies}</div>
                <div className="text-[10px] text-muted-foreground uppercase tracking-wide">Discrepancies</div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Load History */}
      <Card className="bg-card border-border">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-sm font-semibold">Load History</CardTitle>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                className="gap-1.5 text-xs"
                onClick={() => handleExport('loads')}
                disabled={exportMutation.isPending}
              >
                <Download className="w-3.5 h-3.5" /> Export CSV
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="gap-1.5 text-xs"
                onClick={handleGenerate}
                disabled={generateMutation.isPending}
              >
                {generateMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <FileText className="w-3.5 h-3.5" />}
                Generate Report
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                {['Job', 'Status', 'Records', 'Success Rate', 'Duration', 'Sign-off'].map(h => (
                  <th key={h} className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-3 text-left">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loadHistory?.history?.length ? (
                loadHistory.history.map(h => (
                  <tr key={h.job_id} className="border-b border-border/50 hover:bg-muted/20">
                    <td className="px-4 py-3">
                      <span className="text-xs font-medium text-foreground">{h.job_name}</span>
                      {h.submitted_at && (
                        <span className="text-[10px] text-muted-foreground block">
                          {new Date(h.submitted_at).toLocaleDateString()}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant="outline"
                        className={`text-[10px] ${
                          h.status === 'completed' ? 'bg-emerald-500/10 text-emerald-400' :
                          h.status === 'failed' ? 'bg-red-500/10 text-red-400' :
                          h.status === 'running' ? 'bg-amber-500/10 text-amber-400' :
                          ''
                        }`}
                      >
                        {h.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {h.records_loaded ?? 0}/{h.records_submitted ?? 0}
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs font-mono">{h.success_rate.toFixed(1)}%</span>
                    </td>
                    <td className="px-4 py-3 text-xs text-muted-foreground">
                      {h.duration_seconds != null ? `${h.duration_seconds}s` : '—'}
                    </td>
                    <td className="px-4 py-3">
                      {h.sign_off_stage ? (
                        <Badge variant="outline" className="text-[9px]">
                          {h.sign_off_stage.replace(/_/g, ' ')}
                        </Badge>
                      ) : (
                        <span className="text-[10px] text-muted-foreground">—</span>
                      )}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-sm text-muted-foreground">
                    {loadingStats ? 'Loading...' : 'No load history yet'}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  )
}

// ─── KPI Card ────────────────────────────────────────────

function KPICard({ label, value, subtext, icon: Icon, color }: {
  label: string
  value: string | number
  subtext: string
  icon: React.ElementType
  color: string
}) {
  return (
    <Card className="bg-card border-border">
      <CardContent className="p-4">
        <div className="flex items-center gap-2 mb-2">
          <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${color}`}>
            <Icon className="w-4 h-4" />
          </div>
          <span className="text-[11px] text-muted-foreground font-medium">{label}</span>
        </div>
        <p className="text-2xl font-bold text-foreground">{value}</p>
        <p className="text-[11px] text-muted-foreground mt-0.5">{subtext}</p>
      </CardContent>
    </Card>
  )
}
