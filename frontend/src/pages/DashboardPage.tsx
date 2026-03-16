import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import {
  FolderKanban, Upload, CheckCircle2, AlertTriangle, Clock, ArrowUpRight,
  ArrowDownRight, Database, Layers, Zap, BarChart3, Activity
} from 'lucide-react'

function KpiCard({ title, value, change, trend, icon: Icon, color }: {
  title: string; value: string; change: string; trend: 'up' | 'down'; icon: React.ElementType; color: string
}) {
  return (
    <Card className="bg-card border-border">
      <CardContent className="p-5">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs text-muted-foreground font-medium uppercase tracking-wider">{title}</p>
            <p className="text-2xl font-bold text-foreground mt-1">{value}</p>
            <div className={`flex items-center gap-1 mt-1.5 text-xs font-medium ${trend === 'up' ? 'text-emerald-500' : 'text-red-400'}`}>
              {trend === 'up' ? <ArrowUpRight className="w-3 h-3" /> : <ArrowDownRight className="w-3 h-3" />}
              <span>{change}</span>
              <span className="text-muted-foreground font-normal">vs last week</span>
            </div>
          </div>
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${color}`}>
            <Icon className="w-5 h-5" />
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function PipelineStageBar({ label, total, completed, color }: { label: string; total: number; completed: number; color: string }) {
  const pct = total > 0 ? Math.round((completed / total) * 100) : 0
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-foreground">{label}</span>
        <span className="text-xs text-muted-foreground">{completed}/{total} records</span>
      </div>
      <div className="h-2 bg-muted rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-all duration-700 ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}

export default function DashboardPage() {
  return (
    <div className="space-y-5 max-w-[1400px]">
      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard title="Active Projects" value="4" change="+1 new" trend="up" icon={FolderKanban}
          color="bg-blue-500/15 text-blue-400" />
        <KpiCard title="Files Processed" value="127" change="+23 this week" trend="up" icon={Upload}
          color="bg-emerald-500/15 text-emerald-400" />
        <KpiCard title="Records Loaded" value="84,291" change="+12.4%" trend="up" icon={Database}
          color="bg-amber-500/15 text-amber-400" />
        <KpiCard title="Open Issues" value="7" change="-3 resolved" trend="down" icon={AlertTriangle}
          color="bg-red-500/15 text-red-400" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Pipeline Progress */}
        <Card className="lg:col-span-2 bg-card border-border">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm font-semibold">Pipeline Progress — Wave 3: Customers</CardTitle>
              <Badge variant="outline" className="text-xs">In Progress</Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <PipelineStageBar label="Acquisition" total={12450} completed={12450} color="bg-blue-500" />
            <PipelineStageBar label="Profiling" total={12450} completed={12450} color="bg-cyan-500" />
            <PipelineStageBar label="Cleansing" total={12450} completed={11820} color="bg-amber-500" />
            <PipelineStageBar label="Enrichment" total={12450} completed={9400} color="bg-purple-500" />
            <PipelineStageBar label="Mapping" total={12450} completed={7200} color="bg-emerald-500" />
            <PipelineStageBar label="Loading" total={12450} completed={3100} color="bg-orange-500" />
            <PipelineStageBar label="Reconciliation" total={12450} completed={1200} color="bg-rose-500" />
          </CardContent>
        </Card>

        {/* Recent Activity */}
        <Card className="bg-card border-border">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold">Recent Activity</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {[
                { icon: CheckCircle2, text: 'Wave 3 cleansing completed', time: '12 min ago', color: 'text-emerald-400' },
                { icon: Upload, text: 'DORSECustomers.xlsx uploaded', time: '1 hr ago', color: 'text-blue-400' },
                { icon: AlertTriangle, text: 'Address validation: 42 failures', time: '2 hrs ago', color: 'text-amber-400' },
                { icon: Zap, text: 'Rule R-047 executed on Suppliers', time: '3 hrs ago', color: 'text-purple-400' },
                { icon: CheckCircle2, text: 'Sign-off approved: Customers W2', time: '5 hrs ago', color: 'text-emerald-400' },
                { icon: Activity, text: 'Oracle Fusion load batch #412', time: '6 hrs ago', color: 'text-cyan-400' },
                { icon: AlertTriangle, text: 'Duplicate cluster found: 14 records', time: '8 hrs ago', color: 'text-amber-400' },
              ].map((item, i) => (
                <div key={i} className="flex items-start gap-3 py-1.5">
                  <item.icon className={`w-4 h-4 mt-0.5 flex-shrink-0 ${item.color}`} />
                  <div className="min-w-0">
                    <p className="text-xs text-foreground">{item.text}</p>
                    <p className="text-[11px] text-muted-foreground">{item.time}</p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Bottom row: Project summary & quality */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Projects summary */}
        <Card className="bg-card border-border">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm font-semibold">Active Projects</CardTitle>
              <Button variant="ghost" size="sm" className="text-xs text-primary">View all →</Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {[
                { name: 'DORSE Migration', client: 'Air Control Concepts', waves: 4, progress: 68, status: 'Active' },
                { name: 'HCM Conversion', client: 'Global Industries', waves: 2, progress: 35, status: 'Active' },
                { name: 'Supplier Onboarding', client: 'Air Control Concepts', waves: 1, progress: 92, status: 'Review' },
                { name: 'Item Master Load', client: 'Pacific Corp', waves: 3, progress: 12, status: 'Planning' },
              ].map((p, i) => (
                <div key={i} className="flex items-center gap-4 p-3 rounded-lg bg-muted/30 hover:bg-muted/50 transition-colors cursor-pointer">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-medium text-foreground">{p.name}</p>
                      <Badge variant={p.status === 'Active' ? 'default' : 'outline'} className="text-[10px]">{p.status}</Badge>
                    </div>
                    <p className="text-xs text-muted-foreground mt-0.5">{p.client} · {p.waves} waves</p>
                  </div>
                  <div className="w-24">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs font-medium text-foreground">{p.progress}%</span>
                    </div>
                    <Progress value={p.progress} className="h-1.5" />
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Quality overview */}
        <Card className="bg-card border-border">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold">Data Quality Overview</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-3">
              {[
                { label: 'Completeness', value: 94.2, color: 'bg-emerald-500', icon: BarChart3 },
                { label: 'Accuracy', value: 88.7, color: 'bg-blue-500', icon: CheckCircle2 },
                { label: 'Consistency', value: 91.5, color: 'bg-amber-500', icon: Layers },
                { label: 'Timeliness', value: 96.1, color: 'bg-purple-500', icon: Clock },
              ].map((q, i) => (
                <div key={i} className="p-4 rounded-xl bg-muted/30 border border-border/50">
                  <div className="flex items-center gap-2 mb-3">
                    <q.icon className="w-4 h-4 text-muted-foreground" />
                    <span className="text-xs font-medium text-muted-foreground">{q.label}</span>
                  </div>
                  <p className="text-2xl font-bold text-foreground">{q.value}%</p>
                  <div className="mt-2 h-1.5 bg-muted rounded-full overflow-hidden">
                    <div className={`h-full rounded-full ${q.color}`} style={{ width: `${q.value}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
