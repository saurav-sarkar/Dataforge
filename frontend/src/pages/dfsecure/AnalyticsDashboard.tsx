/**
 * DFSecure — Analytics Dashboard
 * Recharts-based security analytics with time-series charts.
 */
import { useState } from 'react'
import { BarChart3 } from 'lucide-react'
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell,
} from 'recharts'
import {
  useDFSecureComplianceTrend,
  useDFSecureAssignmentTrend,
  useDFSecureSoDTrend,
  useDFSecureTopRoles,
  useDFSecureRiskDistribution,
  useDFSecureConnections,
} from '../../hooks/useDFSecure'

const PERIOD_OPTIONS = [
  { label: '30d', value: 30 },
  { label: '90d', value: 90 },
  { label: '180d', value: 180 },
  { label: '1y', value: 365 },
]

const RISK_COLORS = ['#22c55e', '#3b82f6', '#f59e0b', '#f97316', '#ef4444']

export default function AnalyticsDashboard() {
  const [days, setDays] = useState(30)
  const [connId, setConnId] = useState<string | undefined>(undefined)
  const { data: connections } = useDFSecureConnections()
  const { data: compliance } = useDFSecureComplianceTrend(days, connId)
  const { data: assignments } = useDFSecureAssignmentTrend(days, connId)
  const { data: sodTrend } = useDFSecureSoDTrend(days, connId)
  const { data: topRoles } = useDFSecureTopRoles(10, connId)
  const { data: riskDist } = useDFSecureRiskDistribution(connId)

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="flex items-center gap-3 flex-wrap">
        <div className="flex items-center gap-1.5">
          <BarChart3 className="w-5 h-5 text-primary" />
          <h3 className="text-lg font-semibold">Security Analytics</h3>
        </div>
        <div className="flex gap-1 bg-muted rounded-lg p-0.5">
          {PERIOD_OPTIONS.map(p => (
            <button
              key={p.value}
              onClick={() => setDays(p.value)}
              className={`px-3 py-1 text-xs font-medium rounded-md transition-colors ${
                days === p.value ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
        <select
          value={connId || ''}
          onChange={e => setConnId(e.target.value || undefined)}
          className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background"
        >
          <option value="">All connections</option>
          {connections?.items.map(c => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Compliance Trend */}
        <div className="bg-card border border-border rounded-xl p-5">
          <h4 className="text-sm font-semibold mb-4">Compliance Rate Over Time</h4>
          {compliance && compliance.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={compliance}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                <Tooltip
                  contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: 8, fontSize: 12 }}
                />
                <Line type="monotone" dataKey="compliance_rate" stroke="#22c55e" strokeWidth={2} dot={false} name="Compliance %" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-sm text-muted-foreground">No scan data for this period</div>
          )}
        </div>

        {/* SoD Violations Trend */}
        <div className="bg-card border border-border rounded-xl p-5">
          <h4 className="text-sm font-semibold mb-4">SoD Violations Over Time</h4>
          {sodTrend && sodTrend.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={sodTrend}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                <YAxis tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                <Tooltip
                  contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: 8, fontSize: 12 }}
                />
                <Bar dataKey="violations" fill="#ef4444" radius={[4, 4, 0, 0]} name="Violations" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-sm text-muted-foreground">No SoD violations in this period</div>
          )}
        </div>

        {/* Assignment Trend */}
        <div className="bg-card border border-border rounded-xl p-5">
          <h4 className="text-sm font-semibold mb-4">Role Assignments Over Time</h4>
          {assignments && assignments.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={assignments}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                <YAxis tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                <Tooltip
                  contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: 8, fontSize: 12 }}
                />
                <Bar dataKey="assignments" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Assignments" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-sm text-muted-foreground">No assignments in this period</div>
          )}
        </div>

        {/* Top Roles */}
        <div className="bg-card border border-border rounded-xl p-5">
          <h4 className="text-sm font-semibold mb-4">Top Assigned Roles</h4>
          {topRoles && topRoles.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={topRoles} layout="vertical" margin={{ left: 120 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis type="number" tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                <YAxis type="category" dataKey="role_code" tick={{ fontSize: 9 }} stroke="hsl(var(--muted-foreground))" width={120} />
                <Tooltip
                  contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: 8, fontSize: 12 }}
                />
                <Bar dataKey="count" fill="#8b5cf6" radius={[0, 4, 4, 0]} name="Assignments" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-sm text-muted-foreground">No role assignments found</div>
          )}
        </div>

        {/* Risk Distribution Pie */}
        <div className="bg-card border border-border rounded-xl p-5 lg:col-span-2">
          <h4 className="text-sm font-semibold mb-4">Risk Score Distribution</h4>
          {riskDist && riskDist.total > 0 ? (
            <div className="flex items-center gap-8">
              <ResponsiveContainer width="50%" height={200}>
                <PieChart>
                  <Pie
                    data={riskDist.buckets}
                    dataKey="count"
                    nameKey="range"
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={2}
                  >
                    {riskDist.buckets.map((_, i) => (
                      <Cell key={i} fill={RISK_COLORS[i % RISK_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ background: 'hsl(var(--card))', border: '1px solid hsl(var(--border))', borderRadius: 8, fontSize: 12 }}
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="space-y-2">
                {riskDist.buckets.map((b, i) => (
                  <div key={b.range} className="flex items-center gap-2 text-sm">
                    <div className="w-3 h-3 rounded-sm" style={{ backgroundColor: RISK_COLORS[i] }} />
                    <span className="text-muted-foreground w-16">{b.range}</span>
                    <span className="font-semibold">{b.count}</span>
                    <span className="text-xs text-muted-foreground">
                      ({riskDist.total > 0 ? Math.round(b.count / riskDist.total * 100) : 0}%)
                    </span>
                  </div>
                ))}
                <div className="pt-1 border-t border-border text-xs text-muted-foreground">
                  Total assessed: {riskDist.total}
                </div>
              </div>
            </div>
          ) : (
            <div className="h-[200px] flex items-center justify-center text-sm text-muted-foreground">
              Run AI Risk Assessment to see distribution
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
