// ============================================================================
// DataForge AI — AI Gateway Administration Page
// Phase 3: Dashboard + Providers with full CRUD
// ============================================================================

import { useState, useCallback, useEffect, useMemo, memo } from 'react'
import {
  Cpu, Key, Shield, BarChart3, DollarSign, Bell,
  Activity, Settings, ChevronRight, CheckCircle2, XCircle, Loader2,
  Zap, Star, Plus, Pencil, Trash2, Play, Eye, EyeOff, Search,
  TrendingUp, TrendingDown, Minus, AlertTriangle, Copy, RefreshCw, ChevronLeft,
  Server, Calculator, Columns, X,
} from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip,
  ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell,
} from 'recharts'
import {
  useAIGatewayHealth, useAIProviders, useAIBudgets,
  useAIUsageSummary, useAIUsageTimeline, useAIUsageByProject, useAIUsageLogs,
  useAICostAlerts, useAICostForecast,
  useCreateAIProvider, useUpdateAIProvider, useDeleteAIProvider,
  useToggleAIProvider, useSetDefaultAIProvider, useTestAIProvider,
  useAIUseCases, useCreateAIUseCase, useUpdateAIUseCase, useToggleAIUseCase,
  useAIVirtualKeys, useCreateAIVirtualKey, useUpdateAIVirtualKey, useRevokeAIVirtualKey,
  useCreateAIBudget, useUpdateAIBudget, useDeleteAIBudget,
  useAIRateLimits, useCreateAIRateLimit, useUpdateAIRateLimit, useDeleteAIRateLimit,
  useCreateAICostAlert, useUpdateAICostAlert, useDeleteAICostAlert,
  useAIUsageByProvider, useAIUsageByModel, useAIUsageByUseCase,
  useAIUsageLogDetail,
  useAIModelPricing, useSyncAIModelPricing, useAIModelPricingProviders,
  useAIGatewayMetrics, useReloadAIGatewayConfig,
  useProjectAIConfig, useUpsertProjectAIConfig,
  useSetProjectAllowedModels,
  useAIModelPricingModels,
} from '../hooks/useAIGateway'
import { useProjects } from '../hooks/useProjectData'
import { useDebounce } from '../hooks/useDebounce'
import type {
  AIProviderResponse, AIProviderCreate, AIProviderUpdate,
  AIUseCaseResponse, AIUseCaseCreate, AIUseCaseUpdate,
  VirtualKeyResponse, VirtualKeyCreate, VirtualKeyUpdate,
  BudgetResponse, BudgetCreate,
  RateLimitResponse, RateLimitCreate, RateLimitUpdate,
  CostAlertResponse, CostAlertCreate, CostAlertUpdate,
  CostAlertScope, CostAlertThresholdType,
  UsagePeriod, UsageGranularity,
  ProjectAIConfigCreate, ModelPricingResponse,
} from '../lib/ai-gateway-types'
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'

// ─── Tab Definition ──────────────────────────────────────────────────────────

type TabDef = {
  id: string
  label: string
  icon: React.ElementType
  description: string
}

const tabs: TabDef[] = [
  { id: 'overview', label: 'Overview', icon: Activity, description: 'Gateway health, usage metrics, and live feed' },
  { id: 'providers', label: 'Providers', icon: Cpu, description: 'AI provider configurations' },
  { id: 'use-cases', label: 'Use Cases', icon: Zap, description: 'AI use case definitions' },
  { id: 'virtual-keys', label: 'Virtual Keys', icon: Key, description: 'Governance virtual keys' },
  { id: 'budgets', label: 'Budgets', icon: DollarSign, description: 'Spending limits and budgets' },
  { id: 'rate-limits', label: 'Rate Limits', icon: Shield, description: 'Request and token rate limits' },
  { id: 'usage', label: 'Usage & Logs', icon: BarChart3, description: 'Analytics, logs, and cost tracking' },
  { id: 'pricing', label: 'Model Pricing', icon: DollarSign, description: 'Per-model cost configuration' },
  { id: 'alerts', label: 'Cost Alerts', icon: Bell, description: 'Spending alerts and notifications' },
  { id: 'settings', label: 'Settings', icon: Settings, description: 'Gateway configuration' },
]

// ═══════════════════════════════════════════════════════════════════════════════
// OVERVIEW TAB (Enhanced Dashboard)
// ═══════════════════════════════════════════════════════════════════════════════

function OverviewTab() {
  const [period, setPeriod] = useState<UsagePeriod>('30d')
  const [granularity] = useState<UsageGranularity>('daily')

  const { data: health, isLoading: healthLoading } = useAIGatewayHealth()
  const { data: providers } = useAIProviders()
  const { data: budgets } = useAIBudgets()
  const { data: usage } = useAIUsageSummary({ period })
  const { data: timeline } = useAIUsageTimeline({ period, granularity })
  const { data: topProjects } = useAIUsageByProject({ period })
  const { data: recentLogs } = useAIUsageLogs({ limit: 8, sort_by: 'request_timestamp', sort_order: 'desc' })
  const { data: alerts } = useAICostAlerts()
  const { data: forecast } = useAICostForecast(30)

  const gatewayStatus = health?.status ?? 'unknown'
  const isHealthy = gatewayStatus === 'ok' || gatewayStatus === 'healthy'
  const activeProviders = providers?.filter(p => p.is_active).length ?? 0
  const triggeredAlerts = alerts?.filter(a => a.is_active && a.last_triggered_at) ?? []

  return (
    <div className="space-y-5">
      {/* Period Selector */}
      <div className="flex items-center justify-between">
        <div />
        <div className="flex items-center gap-1 bg-muted/50 rounded-lg p-0.5">
          {(['today', '7d', '30d', '90d'] as UsagePeriod[]).map(p => (
            <button key={p} onClick={() => setPeriod(p)}
              className={`px-3 py-1 rounded-md text-xs font-medium transition-all ${
                period === p ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
              }`}>
              {p === 'today' ? 'Today' : p.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {/* Triggered Alerts Banner */}
      {triggeredAlerts.length > 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4">
          <div className="flex items-center gap-2 mb-2">
            <AlertTriangle className="w-4 h-4 text-amber-500" />
            <span className="text-sm font-semibold text-amber-600 dark:text-amber-400">
              {triggeredAlerts.length} Cost Alert{triggeredAlerts.length > 1 ? 's' : ''} Triggered
            </span>
          </div>
          <div className="space-y-1">
            {triggeredAlerts.slice(0, 3).map(a => (
              <p key={a.id} className="text-xs text-muted-foreground">
                {a.scope} alert: ${a.threshold_amount.toFixed(2)} threshold ({a.threshold_type})
              </p>
            ))}
          </div>
        </div>
      )}

      {/* Gateway Health + Usage Summary Row */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-4">
        {/* Gateway Health */}
        <div className={`rounded-xl border p-4 ${
          healthLoading ? 'border-border' :
          isHealthy ? 'border-emerald-500/30 bg-emerald-500/5' :
          'border-destructive/30 bg-destructive/5'
        }`}>
          <div className="flex items-center gap-2 mb-2">
            {healthLoading ? (
              <Loader2 className="w-4 h-4 animate-spin text-muted-foreground" />
            ) : isHealthy ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
            ) : (
              <XCircle className="w-4 h-4 text-destructive" />
            )}
            <span className="text-xs text-muted-foreground">Gateway</span>
          </div>
          <p className="text-lg font-bold">{isHealthy ? 'Operational' : gatewayStatus}</p>
          <p className="text-xs text-muted-foreground mt-1">
            {activeProviders} provider{activeProviders !== 1 ? 's' : ''} active
          </p>
        </div>

        {/* Usage Summary Cards */}
        <MetricCard
          label="Total Requests"
          value={usage ? formatNumber(usage.total_requests) : '—'}
          icon={BarChart3}
          color="text-blue-500"
        />
        <MetricCard
          label="Total Tokens"
          value={usage ? formatNumber(usage.total_tokens) : '—'}
          icon={Zap}
          color="text-purple-500"
        />
        <MetricCard
          label="Total Cost"
          value={usage ? `$${usage.total_cost.toFixed(2)}` : '—'}
          icon={DollarSign}
          color="text-amber-500"
          sub={forecast ? `${forecast.trend_direction === 'increasing' ? '+' : ''}$${forecast.projected_cost.toFixed(0)} projected` : undefined}
          trend={forecast?.trend_direction}
        />
        <MetricCard
          label="Success Rate"
          value={usage ? `${usage.success_rate.toFixed(1)}%` : '—'}
          icon={CheckCircle2}
          color={usage && usage.success_rate >= 99 ? 'text-emerald-500' : 'text-amber-500'}
          sub={usage ? `${usage.avg_duration_ms.toFixed(0)}ms avg` : undefined}
        />
      </div>

      {/* Cost Trend Chart */}
      {timeline && timeline.length > 0 && (
        <div className="rounded-xl border border-border bg-card p-5">
          <h3 className="text-sm font-semibold mb-4">Cost & Token Usage Trend</h3>
          <div className="h-56" role="img" aria-label="Cost and token usage trend chart">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={timeline} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorCost" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                <XAxis
                  dataKey="timestamp" tickLine={false} axisLine={false}
                  tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }}
                  tickFormatter={(v: string) => {
                    const d = new Date(v)
                    return `${d.getMonth() + 1}/${d.getDate()}`
                  }}
                />
                <YAxis
                  tickLine={false} axisLine={false} width={50}
                  tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }}
                  tickFormatter={(v: number) => `$${v.toFixed(0)}`}
                />
                <RechartsTooltip
                  contentStyle={{
                    backgroundColor: 'hsl(var(--card))',
                    border: '1px solid hsl(var(--border))',
                    borderRadius: '8px',
                    fontSize: '12px',
                  }}
                  formatter={(value?: number, name?: string) => [
                    value != null ? (name === 'cost' ? `$${value.toFixed(4)}` : formatNumber(value)) : '—',
                    name === 'cost' ? 'Cost' : name === 'tokens' ? 'Tokens' : (name ?? ''),
                  ]}
                />
                <Area type="monotone" dataKey="cost" stroke="hsl(var(--primary))"
                  fill="url(#colorCost)" strokeWidth={2} dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Provider Grid + Budget Gauges Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Provider Status Grid */}
        <div className="rounded-xl border border-border bg-card">
          <div className="px-5 py-3 border-b border-border">
            <h3 className="text-sm font-semibold">Provider Status</h3>
          </div>
          <div className="p-4 grid grid-cols-2 gap-3">
            {providers?.map(p => (
              <div key={p.id} className="rounded-lg border border-border p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium">{p.provider_name}</span>
                  <div className={`w-2 h-2 rounded-full ${p.is_active ? 'bg-emerald-500' : 'bg-muted-foreground/30'}`}
                    role="status" aria-label={p.is_active ? 'Active' : 'Inactive'} />
                </div>
                <p className="text-xs text-muted-foreground">
                  {p.available_models?.length ?? 0} model{(p.available_models?.length ?? 0) !== 1 ? 's' : ''}
                </p>
                <p className="text-xs text-muted-foreground font-mono">{p.default_model}</p>
                {p.is_default && (
                  <span className="inline-block mt-1 text-[9px] font-bold bg-primary/10 text-primary px-1.5 py-0.5 rounded">
                    DEFAULT
                  </span>
                )}
              </div>
            )) ?? (
              <p className="col-span-2 text-xs text-muted-foreground text-center py-4">No providers configured</p>
            )}
          </div>
        </div>

        {/* Budget Gauges */}
        <div className="rounded-xl border border-border bg-card">
          <div className="px-5 py-3 border-b border-border">
            <h3 className="text-sm font-semibold">Budget Utilization</h3>
          </div>
          <div className="p-4 space-y-4">
            {budgets && budgets.length > 0 ? budgets.map(b => {
              const pct = Number(b.utilization_pct) || 0
              const color = pct >= 90 ? 'bg-destructive' : pct >= 70 ? 'bg-amber-500' : 'bg-emerald-500'
              return (
                <div key={b.id}>
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-sm font-medium">{b.id}</span>
                    <span className="text-xs text-muted-foreground">
                      ${Number(b.current_usage).toFixed(2)} / ${Number(b.max_limit).toFixed(2)}
                    </span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-muted/50 overflow-hidden">
                    <div className={`h-full rounded-full transition-all ${color}`}
                      style={{ width: `${Math.min(pct, 100)}%` }} />
                  </div>
                  <div className="flex items-center justify-between mt-1">
                    <span className="text-[10px] text-muted-foreground">{b.reset_duration} reset</span>
                    <span className={`text-[10px] font-semibold ${pct >= 90 ? 'text-destructive' : pct >= 70 ? 'text-amber-500' : 'text-emerald-500'}`}>
                      {pct.toFixed(1)}%
                    </span>
                  </div>
                </div>
              )
            }) : (
              <p className="text-xs text-muted-foreground text-center py-4">No budgets configured</p>
            )}
          </div>
        </div>
      </div>

      {/* Top Projects + Recent Requests Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Top Projects */}
        <div className="rounded-xl border border-border bg-card">
          <div className="px-5 py-3 border-b border-border">
            <h3 className="text-sm font-semibold">Top Projects by AI Cost</h3>
          </div>
          {topProjects && topProjects.length > 0 ? (
            <div className="p-4 h-52" role="img" aria-label="Top projects by AI cost chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topProjects.slice(0, 5)} layout="vertical"
                  margin={{ top: 0, right: 10, left: 0, bottom: 0 }}>
                  <XAxis type="number" hide />
                  <YAxis type="category" dataKey="dimension_name" width={120}
                    tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }}
                    tickLine={false} axisLine={false} />
                  <RechartsTooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--card))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px',
                      fontSize: '12px',
                    }}
                    formatter={(value?: number) => [`$${(value ?? 0).toFixed(2)}`, 'Cost']}
                  />
                  <Bar dataKey="total_cost" fill="hsl(var(--primary))" radius={[0, 4, 4, 0]}
                    barSize={16} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-muted-foreground text-center py-8">No project usage data yet</p>
          )}
        </div>

        {/* Recent Requests Live Feed */}
        <div className="rounded-xl border border-border bg-card">
          <div className="px-5 py-3 border-b border-border flex items-center justify-between">
            <h3 className="text-sm font-semibold">Recent Requests</h3>
            <div className="flex items-center gap-1.5">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
              <span className="text-[10px] text-muted-foreground">Live</span>
            </div>
          </div>
          <div className="divide-y divide-border max-h-52 overflow-y-auto">
            {recentLogs?.items?.length ? recentLogs.items.map(log => (
              <div key={log.id} className="px-5 py-2.5 flex items-center gap-3">
                <div className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${log.success ? 'bg-emerald-500' : 'bg-destructive'}`} />
                <span className="text-xs font-mono text-muted-foreground w-16 flex-shrink-0">
                  {new Date(log.request_timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
                <span className="text-xs font-medium truncate flex-1">{log.model_used}</span>
                <span className="text-xs text-muted-foreground flex-shrink-0">
                  {log.response_time_ms ? `${log.response_time_ms}ms` : '—'}
                </span>
                {log.estimated_cost != null && (
                  <span className="text-xs text-muted-foreground flex-shrink-0 w-14 text-right">
                    ${Number(log.estimated_cost).toFixed(4)}
                  </span>
                )}
              </div>
            )) : (
              <p className="text-xs text-muted-foreground text-center py-8">No requests logged yet</p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

const MetricCard = memo(function MetricCard({ label, value, icon: Icon, color, sub, trend }: {
  label: string; value: string; icon: React.ElementType; color: string
  sub?: string; trend?: string
}) {
  const TrendIcon = trend === 'increasing' ? TrendingUp : trend === 'decreasing' ? TrendingDown : Minus
  return (
    <div className="rounded-xl border border-border bg-card p-4">
      <div className="flex items-center gap-2 mb-2">
        <div className={`p-1.5 rounded-lg bg-muted/50 ${color}`}>
          <Icon className="w-3.5 h-3.5" />
        </div>
        <span className="text-xs text-muted-foreground">{label}</span>
      </div>
      <p className="text-xl font-bold">{value}</p>
      {sub && (
        <div className="flex items-center gap-1 mt-1">
          {trend && <TrendIcon className={`w-3 h-3 ${trend === 'increasing' ? 'text-amber-500' : trend === 'decreasing' ? 'text-emerald-500' : 'text-muted-foreground'}`} />}
          <span className="text-[10px] text-muted-foreground">{sub}</span>
        </div>
      )}
    </div>
  )
})

function formatNumber(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`
  return String(n)
}

// ═══════════════════════════════════════════════════════════════════════════════
// PROVIDERS TAB
// ═══════════════════════════════════════════════════════════════════════════════

function ProvidersTab() {
  const { data: providers, isLoading } = useAIProviders()
  const [search, setSearch] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [editProvider, setEditProvider] = useState<AIProviderResponse | null>(null)

  const filtered = providers?.filter(p =>
    !search || p.provider_name.toLowerCase().includes(search.toLowerCase())
    || p.provider_code.toLowerCase().includes(search.toLowerCase())
  ) ?? []

  return (
    <div className="space-y-5">
      {/* Toolbar */}
      <div className="flex items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            placeholder="Search providers..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="pl-9 h-9"
          />
        </div>
        <Button size="sm" onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4 mr-1.5" /> Add Provider
        </Button>
      </div>

      {/* Provider Cards Grid */}
      {isLoading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-12">
          <Cpu className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">
            {search ? 'No providers match your search' : 'No providers configured yet'}
          </p>
          {!search && (
            <Button size="sm" variant="outline" className="mt-3" onClick={() => setShowCreate(true)}>
              <Plus className="w-4 h-4 mr-1.5" /> Add First Provider
            </Button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map(p => (
            <ProviderCard key={p.id} provider={p} onEdit={() => setEditProvider(p)} />
          ))}
        </div>
      )}

      {/* Create Dialog */}
      <ProviderDialog
        open={showCreate}
        onOpenChange={setShowCreate}
      />

      {/* Edit Dialog */}
      <ProviderDialog
        open={!!editProvider}
        onOpenChange={open => { if (!open) setEditProvider(null) }}
        provider={editProvider ?? undefined}
      />
    </div>
  )
}

// ─── Provider Card ───────────────────────────────────────────────────────────

function ProviderCard({ provider: p, onEdit }: { provider: AIProviderResponse; onEdit: () => void }) {
  const toggleMutation = useToggleAIProvider()
  const setDefaultMutation = useSetDefaultAIProvider()
  const deleteMutation = useDeleteAIProvider()
  const testMutation = useTestAIProvider()

  const modelCount = p.available_models?.length ?? 0

  return (
    <div className={`rounded-xl border bg-card overflow-hidden transition-all ${
      p.is_active ? 'border-border' : 'border-border/50 opacity-70'
    }`}>
      {/* Header */}
      <div className="px-4 py-3 flex items-center justify-between border-b border-border">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className={`w-2.5 h-2.5 rounded-full flex-shrink-0 ${p.is_active ? 'bg-emerald-500' : 'bg-muted-foreground/30'}`} />
          <div className="min-w-0">
            <h4 className="text-sm font-semibold truncate">{p.provider_name}</h4>
            <p className="text-[10px] text-muted-foreground font-mono">{p.provider_code}</p>
          </div>
        </div>
        <div className="flex items-center gap-1.5 flex-shrink-0">
          {p.is_default && (
            <Star className="w-4 h-4 text-amber-500 fill-amber-500" />
          )}
          <Switch
            checked={p.is_active}
            onCheckedChange={() => toggleMutation.mutate(p.id)}
            disabled={toggleMutation.isPending}
            className="scale-75"
          />
        </div>
      </div>

      {/* Body */}
      <div className="px-4 py-3 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs text-muted-foreground">Default model</span>
          <span className="text-xs font-mono">{p.default_model || '—'}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-xs text-muted-foreground">Models</span>
          <span className="text-xs">{modelCount} available</span>
        </div>
        {p.cost_per_1k_input_tokens != null && (
          <div className="flex items-center justify-between">
            <span className="text-xs text-muted-foreground">Cost (in/out per 1K)</span>
            <span className="text-xs font-mono">
              ${Number(p.cost_per_1k_input_tokens).toFixed(4)} / ${Number(p.cost_per_1k_output_tokens ?? 0).toFixed(4)}
            </span>
          </div>
        )}

        {/* Models List (expandable) */}
        {modelCount > 0 && (
          <div className="mt-2 flex flex-wrap gap-1">
            {p.available_models!.slice(0, 4).map(m => (
              <span key={m} className="text-[10px] px-1.5 py-0.5 rounded bg-muted/50 text-muted-foreground font-mono">
                {m}
              </span>
            ))}
            {modelCount > 4 && (
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-muted/50 text-muted-foreground">
                +{modelCount - 4} more
              </span>
            )}
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="px-4 py-2.5 border-t border-border flex items-center gap-2">
        <Button size="sm" variant="ghost" className="h-7 text-xs px-2"
          onClick={onEdit}>
          <Pencil className="w-3 h-3 mr-1" /> Edit
        </Button>
        <Button size="sm" variant="ghost" className="h-7 text-xs px-2"
          onClick={() => testMutation.mutate({ code: p.provider_code })}
          disabled={testMutation.isPending || !p.is_active}>
          {testMutation.isPending ? <Loader2 className="w-3 h-3 mr-1 animate-spin" /> : <Play className="w-3 h-3 mr-1" />}
          Test
        </Button>
        {!p.is_default && (
          <Button size="sm" variant="ghost" className="h-7 text-xs px-2"
            onClick={() => setDefaultMutation.mutate(p.id)}
            disabled={setDefaultMutation.isPending || !p.is_active}>
            <Star className="w-3 h-3 mr-1" /> Default
          </Button>
        )}
        <div className="flex-1" />
        <Button size="sm" variant="ghost" className="h-7 text-xs px-2 text-destructive hover:text-destructive"
          onClick={() => deleteMutation.mutate(p.id)}
          disabled={deleteMutation.isPending}>
          <Trash2 className="w-3 h-3" />
        </Button>
      </div>

      {/* Test Result Banner */}
      {testMutation.data && (
        <div className={`px-4 py-2 text-xs border-t ${
          testMutation.data.success
            ? 'border-emerald-500/30 bg-emerald-500/5 text-emerald-600 dark:text-emerald-400'
            : 'border-destructive/30 bg-destructive/5 text-destructive'
        }`}>
          {testMutation.data.success ? (
            <span>Connected — {testMutation.data.response_time_ms}ms via {testMutation.data.model_used}</span>
          ) : (
            <span>Failed: {testMutation.data.error}</span>
          )}
        </div>
      )}
    </div>
  )
}

// ─── Provider Create/Edit Dialog ─────────────────────────────────────────────

const EMPTY_FORM: AIProviderCreate = {
  provider_code: '',
  provider_name: '',
  api_endpoint: '',
  api_key_encrypted: '',
  default_model: '',
  available_models: [],
  requests_per_minute: 60,
  tokens_per_minute: 90000,
  is_active: true,
  is_default: false,
}

function ProviderDialog({ open, onOpenChange, provider }: {
  open: boolean
  onOpenChange: (open: boolean) => void
  provider?: AIProviderResponse
}) {
  const isEdit = !!provider
  const createMutation = useCreateAIProvider()
  const updateMutation = useUpdateAIProvider()

  const [form, setForm] = useState<AIProviderCreate>({ ...EMPTY_FORM })
  const [modelsText, setModelsText] = useState('')
  const [showKey, setShowKey] = useState(false)

  useEffect(() => {
    if (provider) {
      setForm({
        provider_code: provider.provider_code,
        provider_name: provider.provider_name,
        api_endpoint: provider.api_endpoint,
        api_key_encrypted: '',
        default_model: provider.default_model,
        available_models: provider.available_models ?? [],
        cost_per_1k_input_tokens: provider.cost_per_1k_input_tokens,
        cost_per_1k_output_tokens: provider.cost_per_1k_output_tokens,
        is_active: provider.is_active,
        is_default: provider.is_default,
      })
      setModelsText((provider.available_models ?? []).join(', '))
    } else {
      setForm({ ...EMPTY_FORM })
      setModelsText('')
    }
    setShowKey(false)
  }, [provider, open])

  const set = useCallback(<K extends keyof AIProviderCreate>(key: K, value: AIProviderCreate[K]) => {
    setForm(prev => ({ ...prev, [key]: value }))
  }, [])

  const isSaving = createMutation.isPending || updateMutation.isPending
  const isValid = form.provider_code.trim() && form.provider_name.trim() && form.api_endpoint.trim()
    && (isEdit || form.api_key_encrypted.trim())

  const handleSave = useCallback(() => {
    const models = modelsText.split(',').map(s => s.trim()).filter(Boolean)
    if (isEdit && provider) {
      const update: AIProviderUpdate = {
        provider_name: form.provider_name,
        api_endpoint: form.api_endpoint,
        default_model: form.default_model,
        available_models: models,
        cost_per_1k_input_tokens: form.cost_per_1k_input_tokens,
        cost_per_1k_output_tokens: form.cost_per_1k_output_tokens,
        is_active: form.is_active,
      }
      if (form.api_key_encrypted) update.api_key_encrypted = form.api_key_encrypted
      updateMutation.mutate({ id: provider.id, data: update }, {
        onSuccess: () => onOpenChange(false),
      })
    } else {
      createMutation.mutate({ ...form, available_models: models }, {
        onSuccess: () => onOpenChange(false),
      })
    }
  }, [form, modelsText, isEdit, provider, createMutation, updateMutation, onOpenChange])

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit' : 'Add'} AI Provider</DialogTitle>
          <DialogDescription>
            {isEdit ? 'Update provider configuration.' : 'Configure a new AI provider connection.'}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 max-h-[60vh] overflow-y-auto pr-1">
          {/* Provider Code */}
          <div>
            <Label className="text-xs">Provider Code</Label>
            <Input value={form.provider_code} disabled={isEdit}
              onChange={e => set('provider_code', e.target.value)}
              placeholder="e.g. anthropic, openai, gemini" className="mt-1 h-9" />
          </div>

          {/* Provider Name */}
          <div>
            <Label className="text-xs">Display Name</Label>
            <Input value={form.provider_name}
              onChange={e => set('provider_name', e.target.value)}
              placeholder="e.g. Anthropic (Claude)" className="mt-1 h-9" />
          </div>

          {/* API Endpoint */}
          <div>
            <Label className="text-xs">API Endpoint</Label>
            <Input value={form.api_endpoint}
              onChange={e => set('api_endpoint', e.target.value)}
              placeholder="https://api.anthropic.com" className="mt-1 h-9" />
          </div>

          {/* API Key */}
          <div>
            <Label className="text-xs">API Key {isEdit && '(leave blank to keep existing)'}</Label>
            <div className="relative mt-1">
              <Input
                type={showKey ? 'text' : 'password'}
                value={form.api_key_encrypted}
                onChange={e => set('api_key_encrypted', e.target.value)}
                placeholder={isEdit ? '••••••••' : 'sk-...'}
                className="h-9 pr-9"
              />
              <button type="button" onClick={() => setShowKey(!showKey)}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground">
                {showKey ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>

          {/* Default Model */}
          <div>
            <Label className="text-xs">Default Model</Label>
            <Input value={form.default_model}
              onChange={e => set('default_model', e.target.value)}
              placeholder="e.g. claude-sonnet-4-20250514" className="mt-1 h-9" />
          </div>

          {/* Available Models (comma-separated) */}
          <div>
            <Label className="text-xs">Available Models (comma-separated)</Label>
            <Input value={modelsText}
              onChange={e => setModelsText(e.target.value)}
              placeholder="claude-sonnet-4-20250514, claude-3-5-haiku-20241022"
              className="mt-1 h-9" />
          </div>

          {/* Cost fields */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Input Cost (per 1K tokens)</Label>
              <Input type="number" step="0.0001" min="0"
                value={form.cost_per_1k_input_tokens ?? ''}
                onChange={e => set('cost_per_1k_input_tokens', e.target.value ? parseFloat(e.target.value) : null)}
                placeholder="0.003" className="mt-1 h-9" />
            </div>
            <div>
              <Label className="text-xs">Output Cost (per 1K tokens)</Label>
              <Input type="number" step="0.0001" min="0"
                value={form.cost_per_1k_output_tokens ?? ''}
                onChange={e => set('cost_per_1k_output_tokens', e.target.value ? parseFloat(e.target.value) : null)}
                placeholder="0.015" className="mt-1 h-9" />
            </div>
          </div>

          {/* Active toggle */}
          <div className="flex items-center justify-between">
            <Label className="text-xs">Active</Label>
            <Switch checked={form.is_active} onCheckedChange={v => set('is_active', v)} />
          </div>
        </div>

        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)} disabled={isSaving}>
            Cancel
          </Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Provider'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// USE CASES TAB
// ═══════════════════════════════════════════════════════════════════════════════

function UseCasesTab() {
  const { data: useCases, isLoading } = useAIUseCases()
  const { data: providers } = useAIProviders()
  const toggleMutation = useToggleAIUseCase()
  const [search, setSearch] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [editUseCase, setEditUseCase] = useState<AIUseCaseResponse | null>(null)

  const filtered = useCases?.filter(u =>
    !search || u.use_case_name.toLowerCase().includes(search.toLowerCase())
    || u.use_case_code.toLowerCase().includes(search.toLowerCase())
  ) ?? []

  const providerName = (id: string) => providers?.find(p => p.id === id)?.provider_name ?? id.slice(0, 8)

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input placeholder="Search use cases..." value={search}
            onChange={e => setSearch(e.target.value)} className="pl-9 h-9" />
        </div>
        <Button size="sm" onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4 mr-1.5" /> Add Use Case
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-12">
          <Zap className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">{search ? 'No use cases match your search' : 'No use cases configured yet'}</p>
          {!search && <Button size="sm" variant="outline" className="mt-3" onClick={() => setShowCreate(true)}>
            <Plus className="w-4 h-4 mr-1.5" /> Add First Use Case
          </Button>}
        </div>
      ) : (
        <div className="rounded-xl border border-border overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Code</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Name</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Provider</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Model</th>
                <th className="text-center px-4 py-2.5 text-xs font-semibold text-muted-foreground">Temp</th>
                <th className="text-center px-4 py-2.5 text-xs font-semibold text-muted-foreground">Max Tokens</th>
                <th className="text-center px-4 py-2.5 text-xs font-semibold text-muted-foreground">Status</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filtered.map(u => (
                <tr key={u.id} className={`hover:bg-muted/20 transition-colors ${!u.is_active ? 'opacity-60' : ''}`}>
                  <td className="px-4 py-3 font-mono text-xs">{u.use_case_code}</td>
                  <td className="px-4 py-3">
                    <span className="font-medium">{u.use_case_name}</span>
                    {u.description && <p className="text-[10px] text-muted-foreground truncate max-w-[200px]">{u.description}</p>}
                  </td>
                  <td className="px-4 py-3 text-xs">{providerName(u.provider_id)}</td>
                  <td className="px-4 py-3 text-xs font-mono">{u.model_override || '(default)'}</td>
                  <td className="px-4 py-3 text-xs text-center">{u.temperature}</td>
                  <td className="px-4 py-3 text-xs text-center">{formatNumber(u.max_tokens)}</td>
                  <td className="px-4 py-3 text-center">
                    <Switch checked={u.is_active} className="scale-75"
                      onCheckedChange={() => toggleMutation.mutate(u.id)} />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-end">
                      <Button size="sm" variant="ghost" className="h-7 text-xs px-2" onClick={() => setEditUseCase(u)}>
                        <Pencil className="w-3 h-3" />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <UseCaseDialog open={showCreate} onOpenChange={setShowCreate} providers={providers ?? []} />
      <UseCaseDialog open={!!editUseCase} onOpenChange={open => { if (!open) setEditUseCase(null) }}
        useCase={editUseCase ?? undefined} providers={providers ?? []} />
    </div>
  )
}

// ─── Use Case Dialog ─────────────────────────────────────────────────────────

const EMPTY_USE_CASE: AIUseCaseCreate = {
  provider_id: '', use_case_code: '', use_case_name: '', description: '',
  model_override: '', system_prompt: '', user_prompt_template: '',
  temperature: 0.7, max_tokens: 4096, is_active: true,
}

function UseCaseDialog({ open, onOpenChange, useCase, providers }: {
  open: boolean; onOpenChange: (open: boolean) => void
  useCase?: AIUseCaseResponse; providers: AIProviderResponse[]
}) {
  const isEdit = !!useCase
  const createMutation = useCreateAIUseCase()
  const updateMutation = useUpdateAIUseCase()
  const [form, setForm] = useState<AIUseCaseCreate>({ ...EMPTY_USE_CASE })

  useEffect(() => {
    if (useCase) {
      setForm({
        provider_id: useCase.provider_id, use_case_code: useCase.use_case_code,
        use_case_name: useCase.use_case_name, description: useCase.description ?? '',
        model_override: useCase.model_override ?? '', system_prompt: '', user_prompt_template: '',
        temperature: useCase.temperature, max_tokens: useCase.max_tokens, is_active: useCase.is_active,
      })
    } else {
      setForm({ ...EMPTY_USE_CASE })
    }
  }, [useCase, open])

  const set = useCallback(<K extends keyof AIUseCaseCreate>(key: K, value: AIUseCaseCreate[K]) => {
    setForm(prev => ({ ...prev, [key]: value }))
  }, [])

  const isSaving = createMutation.isPending || updateMutation.isPending
  const isValid = form.provider_id && form.use_case_code.trim() && form.use_case_name.trim()

  const handleSave = useCallback(() => {
    if (isEdit && useCase) {
      const update: AIUseCaseUpdate = {
        provider_id: form.provider_id, use_case_name: form.use_case_name,
        description: form.description || null, model_override: form.model_override || null,
        temperature: form.temperature, max_tokens: form.max_tokens, is_active: form.is_active,
      }
      if (form.system_prompt) update.system_prompt = form.system_prompt
      if (form.user_prompt_template) update.user_prompt_template = form.user_prompt_template
      updateMutation.mutate({ id: useCase.id, data: update }, { onSuccess: () => onOpenChange(false) })
    } else {
      createMutation.mutate(form, { onSuccess: () => onOpenChange(false) })
    }
  }, [form, isEdit, useCase, createMutation, updateMutation, onOpenChange])

  const selectedProvider = providers.find(p => p.id === form.provider_id)

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit' : 'Add'} Use Case</DialogTitle>
          <DialogDescription>{isEdit ? 'Update use case configuration.' : 'Define a new AI use case with prompt templates.'}</DialogDescription>
        </DialogHeader>
        <div className="space-y-4 max-h-[60vh] overflow-y-auto pr-1">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Use Case Code</Label>
              <Input value={form.use_case_code} disabled={isEdit}
                onChange={e => set('use_case_code', e.target.value)} placeholder="e.g. data-cleaning" className="mt-1 h-9" />
            </div>
            <div>
              <Label className="text-xs">Display Name</Label>
              <Input value={form.use_case_name} onChange={e => set('use_case_name', e.target.value)}
                placeholder="e.g. Data Cleaning Assistant" className="mt-1 h-9" />
            </div>
          </div>
          <div>
            <Label className="text-xs">Description</Label>
            <Input value={form.description ?? ''} onChange={e => set('description', e.target.value)}
              placeholder="Optional description..." className="mt-1 h-9" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Provider</Label>
              <select value={form.provider_id} onChange={e => set('provider_id', e.target.value)}
                className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
                <option value="">Select provider...</option>
                {providers.filter(p => p.is_active).map(p => (
                  <option key={p.id} value={p.id}>{p.provider_name}</option>
                ))}
              </select>
            </div>
            <div>
              <Label className="text-xs">Model Override</Label>
              <select value={form.model_override ?? ''} onChange={e => set('model_override', e.target.value || null)}
                className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
                <option value="">(provider default)</option>
                {selectedProvider?.available_models?.map(m => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <Label className="text-xs">System Prompt {isEdit && '(leave blank to keep existing)'}</Label>
            <textarea value={form.system_prompt} onChange={e => set('system_prompt', e.target.value)}
              placeholder="You are a helpful data migration assistant..."
              className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm font-mono min-h-[100px] resize-y focus:outline-none focus:ring-2 focus:ring-ring" />
          </div>
          <div>
            <Label className="text-xs">User Prompt Template {isEdit && '(leave blank to keep existing)'}</Label>
            <textarea value={form.user_prompt_template} onChange={e => set('user_prompt_template', e.target.value)}
              placeholder="Analyze the following data: {{data}}"
              className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm font-mono min-h-[80px] resize-y focus:outline-none focus:ring-2 focus:ring-ring" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Temperature ({form.temperature})</Label>
              <input type="range" min="0" max="2" step="0.1" value={form.temperature}
                onChange={e => set('temperature', parseFloat(e.target.value))} className="mt-2 w-full accent-primary" />
            </div>
            <div>
              <Label className="text-xs">Max Tokens</Label>
              <Input type="number" min="1" max="128000" value={form.max_tokens}
                onChange={e => set('max_tokens', parseInt(e.target.value) || 4096)} className="mt-1 h-9" />
            </div>
          </div>
          <div className="flex items-center justify-between">
            <Label className="text-xs">Active</Label>
            <Switch checked={form.is_active} onCheckedChange={v => set('is_active', v)} />
          </div>
        </div>
        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)} disabled={isSaving}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Use Case'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// VIRTUAL KEYS TAB
// ═══════════════════════════════════════════════════════════════════════════════

function VirtualKeysTab() {
  const { data: virtualKeys, isLoading } = useAIVirtualKeys()
  const { data: budgets } = useAIBudgets()
  const { data: rateLimits } = useAIRateLimits()
  const revokeMutation = useRevokeAIVirtualKey()
  const [search, setSearch] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [editKey, setEditKey] = useState<VirtualKeyResponse | null>(null)
  const [revokeKey, setRevokeKey] = useState<VirtualKeyResponse | null>(null)
  const [revealedKeys, setRevealedKeys] = useState<Set<string>>(new Set())

  const filtered = virtualKeys?.filter(k =>
    !search || k.name.toLowerCase().includes(search.toLowerCase())
    || k.id.toLowerCase().includes(search.toLowerCase())
  ) ?? []

  const maskValue = (v: string) => v.length > 8 ? `${v.slice(0, 4)}${'*'.repeat(12)}${v.slice(-4)}` : '*'.repeat(16)

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input placeholder="Search virtual keys..." value={search}
            onChange={e => setSearch(e.target.value)} className="pl-9 h-9" />
        </div>
        <Button size="sm" onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4 mr-1.5" /> Create Virtual Key
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-12">
          <Key className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">{search ? 'No virtual keys match your search' : 'No virtual keys created yet'}</p>
          {!search && <Button size="sm" variant="outline" className="mt-3" onClick={() => setShowCreate(true)}>
            <Plus className="w-4 h-4 mr-1.5" /> Create First Key
          </Button>}
        </div>
      ) : (
        <div className="rounded-xl border border-border overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Name</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Key Value</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Status</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Budget</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Rate Limit</th>
                <th className="text-center px-4 py-2.5 text-xs font-semibold text-muted-foreground">Providers</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filtered.map(k => (
                <tr key={k.id} className="hover:bg-muted/20 transition-colors">
                  <td className="px-4 py-3">
                    <span className="font-medium">{k.name}</span>
                    <p className="text-[10px] text-muted-foreground font-mono">{k.id}</p>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1.5">
                      <code className="text-xs font-mono text-muted-foreground">
                        {revealedKeys.has(k.id) ? k.value : maskValue(k.value)}
                      </code>
                      <button onClick={() => setRevealedKeys(prev => {
                        const next = new Set(prev)
                        if (next.has(k.id)) next.delete(k.id); else next.add(k.id)
                        return next
                      })} className="text-muted-foreground hover:text-foreground">
                        {revealedKeys.has(k.id) ? <EyeOff className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
                      </button>
                      <button onClick={() => navigator.clipboard.writeText(k.value)}
                        className="text-muted-foreground hover:text-foreground">
                        <Copy className="w-3 h-3" />
                      </button>
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`inline-flex items-center gap-1 text-xs px-2 py-0.5 rounded-full ${
                      k.is_active !== false ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400' : 'bg-muted text-muted-foreground'
                    }`}>
                      <div className={`w-1.5 h-1.5 rounded-full ${k.is_active !== false ? 'bg-emerald-500' : 'bg-muted-foreground/30'}`} />
                      {k.is_active !== false ? 'Active' : 'Revoked'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{k.budget_id || '—'}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">{k.rate_limit_id || '—'}</td>
                  <td className="px-4 py-3 text-xs text-center">{k.provider_configs?.length ?? 0}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-end gap-1">
                      <Button size="sm" variant="ghost" className="h-7 text-xs px-2" onClick={() => setEditKey(k)}>
                        <Pencil className="w-3 h-3" />
                      </Button>
                      {k.is_active !== false && (
                        <Button size="sm" variant="ghost" className="h-7 text-xs px-2 text-destructive hover:text-destructive"
                          onClick={() => setRevokeKey(k)}>
                          <XCircle className="w-3 h-3" />
                        </Button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <VirtualKeyDialog open={showCreate} onOpenChange={setShowCreate}
        budgets={budgets ?? []} rateLimits={rateLimits ?? []} />
      <VirtualKeyDialog open={!!editKey} onOpenChange={open => { if (!open) setEditKey(null) }}
        virtualKey={editKey ?? undefined} budgets={budgets ?? []} rateLimits={rateLimits ?? []} />

      {/* Revoke Confirmation */}
      <Dialog open={!!revokeKey} onOpenChange={open => { if (!open) setRevokeKey(null) }}>
        <DialogContent className="max-w-sm">
          <DialogHeader>
            <DialogTitle>Revoke Virtual Key</DialogTitle>
            <DialogDescription>
              Are you sure you want to revoke &quot;{revokeKey?.name}&quot;? This action cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="ghost" size="sm" onClick={() => setRevokeKey(null)}>Cancel</Button>
            <Button variant="destructive" size="sm" disabled={revokeMutation.isPending}
              onClick={() => {
                if (revokeKey) revokeMutation.mutate(revokeKey.id, { onSuccess: () => setRevokeKey(null) })
              }}>
              {revokeMutation.isPending && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
              Revoke Key
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

// ─── Virtual Key Dialog ──────────────────────────────────────────────────────

function VirtualKeyDialog({ open, onOpenChange, virtualKey, budgets, rateLimits }: {
  open: boolean; onOpenChange: (open: boolean) => void
  virtualKey?: VirtualKeyResponse; budgets: BudgetResponse[]; rateLimits: RateLimitResponse[]
}) {
  const isEdit = !!virtualKey
  const createMutation = useCreateAIVirtualKey()
  const updateMutation = useUpdateAIVirtualKey()
  const [form, setForm] = useState<VirtualKeyCreate>({
    id: '', name: '', description: '', value: '', budget_id: null, rate_limit_id: null,
  })

  useEffect(() => {
    if (virtualKey) {
      setForm({
        id: virtualKey.id, name: virtualKey.name, description: virtualKey.description ?? '',
        value: virtualKey.value, budget_id: virtualKey.budget_id, rate_limit_id: virtualKey.rate_limit_id,
      })
    } else {
      setForm({
        id: '', name: '', description: '', value: `vk-${crypto.randomUUID().replace(/-/g, '').slice(0, 24)}`,
        budget_id: null, rate_limit_id: null,
      })
    }
  }, [virtualKey, open])

  const set = useCallback(<K extends keyof VirtualKeyCreate>(key: K, value: VirtualKeyCreate[K]) => {
    setForm(prev => ({ ...prev, [key]: value }))
  }, [])

  const isSaving = createMutation.isPending || updateMutation.isPending
  const isValid = form.id.trim() && form.name.trim() && form.value.trim()

  const handleSave = useCallback(() => {
    if (isEdit && virtualKey) {
      const update: VirtualKeyUpdate = {
        name: form.name, description: form.description || null,
        budget_id: form.budget_id, rate_limit_id: form.rate_limit_id,
      }
      updateMutation.mutate({ id: virtualKey.id, data: update }, { onSuccess: () => onOpenChange(false) })
    } else {
      createMutation.mutate(form, { onSuccess: () => onOpenChange(false) })
    }
  }, [form, isEdit, virtualKey, createMutation, updateMutation, onOpenChange])

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit' : 'Create'} Virtual Key</DialogTitle>
          <DialogDescription>{isEdit ? 'Update virtual key settings.' : 'Create a new virtual key for AI gateway access.'}</DialogDescription>
        </DialogHeader>
        <div className="space-y-4 max-h-[60vh] overflow-y-auto pr-1">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Key ID</Label>
              <Input value={form.id} disabled={isEdit}
                onChange={e => set('id', e.target.value)} placeholder="e.g. team-alpha" className="mt-1 h-9" />
            </div>
            <div>
              <Label className="text-xs">Display Name</Label>
              <Input value={form.name} onChange={e => set('name', e.target.value)}
                placeholder="e.g. Team Alpha Key" className="mt-1 h-9" />
            </div>
          </div>
          <div>
            <Label className="text-xs">Description</Label>
            <Input value={form.description ?? ''} onChange={e => set('description', e.target.value)}
              placeholder="Optional description..." className="mt-1 h-9" />
          </div>
          <div>
            <Label className="text-xs">Key Value</Label>
            <div className="flex gap-2 mt-1">
              <Input value={form.value} disabled={isEdit}
                onChange={e => set('value', e.target.value)} className="h-9 font-mono text-xs" />
              {!isEdit && (
                <Button size="sm" variant="outline" className="h-9 px-3 shrink-0"
                  onClick={() => set('value', `vk-${crypto.randomUUID().replace(/-/g, '').slice(0, 24)}`)}>
                  Regenerate
                </Button>
              )}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Budget</Label>
              <select value={form.budget_id ?? ''} onChange={e => set('budget_id', e.target.value || null)}
                className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
                <option value="">(none)</option>
                {budgets.map(b => (
                  <option key={b.id} value={b.id}>{b.id} — ${Number(b.max_limit).toFixed(0)}</option>
                ))}
              </select>
            </div>
            <div>
              <Label className="text-xs">Rate Limit</Label>
              <select value={form.rate_limit_id ?? ''} onChange={e => set('rate_limit_id', e.target.value || null)}
                className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
                <option value="">(none)</option>
                {rateLimits.map(r => (
                  <option key={r.id} value={r.id}>{r.id}</option>
                ))}
              </select>
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)} disabled={isSaving}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Key'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// BUDGETS TAB
// ═══════════════════════════════════════════════════════════════════════════════

function BudgetsTab() {
  const { data: budgets, isLoading } = useAIBudgets()
  const deleteMutation = useDeleteAIBudget()
  const [showCreate, setShowCreate] = useState(false)
  const [editBudget, setEditBudget] = useState<BudgetResponse | null>(null)

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-end">
        <Button size="sm" onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4 mr-1.5" /> Add Budget
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
      ) : !budgets?.length ? (
        <div className="text-center py-12">
          <DollarSign className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">No budgets configured yet</p>
          <Button size="sm" variant="outline" className="mt-3" onClick={() => setShowCreate(true)}>
            <Plus className="w-4 h-4 mr-1.5" /> Add First Budget
          </Button>
        </div>
      ) : (
        <div className="rounded-xl border border-border overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Budget ID</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Max Limit</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Reset Duration</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Current Usage</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground min-w-[160px]">Utilization</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {budgets.map(b => {
                const pct = Number(b.utilization_pct) || 0
                const color = pct >= 90 ? 'bg-destructive' : pct >= 70 ? 'bg-amber-500' : 'bg-emerald-500'
                const textColor = pct >= 90 ? 'text-destructive' : pct >= 70 ? 'text-amber-500' : 'text-emerald-500'
                return (
                  <tr key={b.id} className="hover:bg-muted/20 transition-colors">
                    <td className="px-4 py-3 font-medium font-mono text-xs">{b.id}</td>
                    <td className="px-4 py-3 text-xs text-right font-mono">${Number(b.max_limit).toFixed(2)}</td>
                    <td className="px-4 py-3 text-xs">{b.reset_duration}</td>
                    <td className="px-4 py-3 text-xs text-right font-mono">${Number(b.current_usage).toFixed(2)}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="flex-1 h-2 rounded-full bg-muted/50 overflow-hidden">
                          <div className={`h-full rounded-full transition-all ${color}`}
                            style={{ width: `${Math.min(pct, 100)}%` }} />
                        </div>
                        <span className={`text-[10px] font-semibold w-10 text-right ${textColor}`}>
                          {pct.toFixed(1)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1">
                        <Button size="sm" variant="ghost" className="h-7 text-xs px-2" onClick={() => setEditBudget(b)}>
                          <Pencil className="w-3 h-3" />
                        </Button>
                        <Button size="sm" variant="ghost" className="h-7 text-xs px-2 text-destructive hover:text-destructive"
                          onClick={() => deleteMutation.mutate(b.id)} disabled={deleteMutation.isPending}>
                          <Trash2 className="w-3 h-3" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      <BudgetDialog open={showCreate} onOpenChange={setShowCreate} />
      <BudgetDialog open={!!editBudget} onOpenChange={open => { if (!open) setEditBudget(null) }}
        budget={editBudget ?? undefined} />
    </div>
  )
}

// ─── Budget Dialog ───────────────────────────────────────────────────────────

function BudgetDialog({ open, onOpenChange, budget }: {
  open: boolean; onOpenChange: (open: boolean) => void; budget?: BudgetResponse
}) {
  const isEdit = !!budget
  const createMutation = useCreateAIBudget()
  const updateMutation = useUpdateAIBudget()
  const [form, setForm] = useState<BudgetCreate>({ id: '', max_limit: 100, reset_duration: 'monthly' })

  useEffect(() => {
    if (budget) {
      setForm({ id: budget.id, max_limit: Number(budget.max_limit), reset_duration: budget.reset_duration })
    } else {
      setForm({ id: '', max_limit: 100, reset_duration: 'monthly' })
    }
  }, [budget, open])

  const isSaving = createMutation.isPending || updateMutation.isPending
  const isValid = form.id.trim() && form.max_limit > 0

  const handleSave = useCallback(() => {
    if (isEdit && budget) {
      updateMutation.mutate({ id: budget.id, data: { max_limit: form.max_limit, reset_duration: form.reset_duration } },
        { onSuccess: () => onOpenChange(false) })
    } else {
      createMutation.mutate(form, { onSuccess: () => onOpenChange(false) })
    }
  }, [form, isEdit, budget, createMutation, updateMutation, onOpenChange])

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit' : 'Add'} Budget</DialogTitle>
          <DialogDescription>{isEdit ? 'Update budget limits.' : 'Create a spending budget for AI usage.'}</DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          <div>
            <Label className="text-xs">Budget ID</Label>
            <Input value={form.id} disabled={isEdit}
              onChange={e => setForm(prev => ({ ...prev, id: e.target.value }))}
              placeholder="e.g. monthly-default" className="mt-1 h-9" />
          </div>
          <div>
            <Label className="text-xs">Max Limit ($)</Label>
            <Input type="number" min="0" step="1" value={form.max_limit}
              onChange={e => setForm(prev => ({ ...prev, max_limit: parseFloat(e.target.value) || 0 }))}
              className="mt-1 h-9" />
          </div>
          <div>
            <Label className="text-xs">Reset Duration</Label>
            <select value={form.reset_duration}
              onChange={e => setForm(prev => ({ ...prev, reset_duration: e.target.value }))}
              className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
              <option value="yearly">Yearly</option>
            </select>
          </div>
        </div>
        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)} disabled={isSaving}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Budget'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// RATE LIMITS TAB
// ═══════════════════════════════════════════════════════════════════════════════

function RateLimitsTab() {
  const { data: rateLimits, isLoading } = useAIRateLimits()
  const deleteMutation = useDeleteAIRateLimit()
  const [showCreate, setShowCreate] = useState(false)
  const [editLimit, setEditLimit] = useState<RateLimitResponse | null>(null)

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-end">
        <Button size="sm" onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4 mr-1.5" /> Add Rate Limit
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
      ) : !rateLimits?.length ? (
        <div className="text-center py-12">
          <Shield className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">No rate limits configured yet</p>
          <Button size="sm" variant="outline" className="mt-3" onClick={() => setShowCreate(true)}>
            <Plus className="w-4 h-4 mr-1.5" /> Add First Rate Limit
          </Button>
        </div>
      ) : (
        <div className="space-y-4">
          {rateLimits.map(r => {
            const tokenPct = r.token_max_limit ? (r.token_current_usage / r.token_max_limit) * 100 : 0
            const reqPct = r.request_max_limit ? (r.request_current_usage / r.request_max_limit) * 100 : 0
            return (
              <div key={r.id} className="rounded-xl border border-border bg-card p-4">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <h4 className="text-sm font-semibold font-mono">{r.id}</h4>
                    <p className="text-[10px] text-muted-foreground">
                      Created {new Date(r.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-1">
                    <Button size="sm" variant="ghost" className="h-7 text-xs px-2" onClick={() => setEditLimit(r)}>
                      <Pencil className="w-3 h-3 mr-1" /> Edit
                    </Button>
                    <Button size="sm" variant="ghost" className="h-7 text-xs px-2 text-destructive hover:text-destructive"
                      onClick={() => deleteMutation.mutate(r.id)} disabled={deleteMutation.isPending}>
                      <Trash2 className="w-3 h-3" />
                    </Button>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  {/* Token Limit */}
                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs text-muted-foreground">Token Limit</span>
                      <span className="text-xs font-mono">
                        {r.token_max_limit ? `${formatNumber(r.token_current_usage)} / ${formatNumber(r.token_max_limit)}` : 'Unlimited'}
                      </span>
                    </div>
                    {r.token_max_limit && (
                      <div className="w-full h-2 rounded-full bg-muted/50 overflow-hidden">
                        <div className={`h-full rounded-full transition-all ${
                          tokenPct >= 90 ? 'bg-destructive' : tokenPct >= 70 ? 'bg-amber-500' : 'bg-blue-500'
                        }`} style={{ width: `${Math.min(tokenPct, 100)}%` }} />
                      </div>
                    )}
                    {r.token_reset_duration && (
                      <p className="text-[10px] text-muted-foreground mt-1">Resets: {r.token_reset_duration}</p>
                    )}
                  </div>
                  {/* Request Limit */}
                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs text-muted-foreground">Request Limit</span>
                      <span className="text-xs font-mono">
                        {r.request_max_limit ? `${formatNumber(r.request_current_usage)} / ${formatNumber(r.request_max_limit)}` : 'Unlimited'}
                      </span>
                    </div>
                    {r.request_max_limit && (
                      <div className="w-full h-2 rounded-full bg-muted/50 overflow-hidden">
                        <div className={`h-full rounded-full transition-all ${
                          reqPct >= 90 ? 'bg-destructive' : reqPct >= 70 ? 'bg-amber-500' : 'bg-purple-500'
                        }`} style={{ width: `${Math.min(reqPct, 100)}%` }} />
                      </div>
                    )}
                    {r.request_reset_duration && (
                      <p className="text-[10px] text-muted-foreground mt-1">Resets: {r.request_reset_duration}</p>
                    )}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      <RateLimitDialog open={showCreate} onOpenChange={setShowCreate} />
      <RateLimitDialog open={!!editLimit} onOpenChange={open => { if (!open) setEditLimit(null) }}
        rateLimit={editLimit ?? undefined} />
    </div>
  )
}

// ─── Rate Limit Dialog ───────────────────────────────────────────────────────

function RateLimitDialog({ open, onOpenChange, rateLimit }: {
  open: boolean; onOpenChange: (open: boolean) => void; rateLimit?: RateLimitResponse
}) {
  const isEdit = !!rateLimit
  const createMutation = useCreateAIRateLimit()
  const updateMutation = useUpdateAIRateLimit()
  const [form, setForm] = useState<RateLimitCreate>({
    id: '', token_max_limit: 100000, token_reset_duration: '1h',
    request_max_limit: 1000, request_reset_duration: '1h',
  })

  useEffect(() => {
    if (rateLimit) {
      setForm({
        id: rateLimit.id,
        token_max_limit: rateLimit.token_max_limit ?? undefined,
        token_reset_duration: rateLimit.token_reset_duration ?? undefined,
        request_max_limit: rateLimit.request_max_limit ?? undefined,
        request_reset_duration: rateLimit.request_reset_duration ?? undefined,
      })
    } else {
      setForm({ id: '', token_max_limit: 100000, token_reset_duration: '1h', request_max_limit: 1000, request_reset_duration: '1h' })
    }
  }, [rateLimit, open])

  const isSaving = createMutation.isPending || updateMutation.isPending
  const isValid = form.id.trim()

  const handleSave = useCallback(() => {
    if (isEdit && rateLimit) {
      const update: RateLimitUpdate = {
        token_max_limit: form.token_max_limit, token_reset_duration: form.token_reset_duration,
        request_max_limit: form.request_max_limit, request_reset_duration: form.request_reset_duration,
      }
      updateMutation.mutate({ id: rateLimit.id, data: update }, { onSuccess: () => onOpenChange(false) })
    } else {
      createMutation.mutate(form, { onSuccess: () => onOpenChange(false) })
    }
  }, [form, isEdit, rateLimit, createMutation, updateMutation, onOpenChange])

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit' : 'Add'} Rate Limit</DialogTitle>
          <DialogDescription>{isEdit ? 'Update rate limit configuration.' : 'Create a new rate limit policy.'}</DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          <div>
            <Label className="text-xs">Rate Limit ID</Label>
            <Input value={form.id} disabled={isEdit}
              onChange={e => setForm(prev => ({ ...prev, id: e.target.value }))}
              placeholder="e.g. standard-hourly" className="mt-1 h-9" />
          </div>
          <div className="border rounded-lg p-3 space-y-3">
            <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Token Limits</h4>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Max Tokens</Label>
                <Input type="number" min="0" value={form.token_max_limit ?? ''}
                  onChange={e => setForm(prev => ({ ...prev, token_max_limit: e.target.value ? parseInt(e.target.value) : undefined }))}
                  placeholder="e.g. 100000" className="mt-1 h-9" />
              </div>
              <div>
                <Label className="text-xs">Reset Duration</Label>
                <Input value={form.token_reset_duration ?? ''}
                  onChange={e => setForm(prev => ({ ...prev, token_reset_duration: e.target.value || undefined }))}
                  placeholder="e.g. 1h, 1d" className="mt-1 h-9" />
              </div>
            </div>
          </div>
          <div className="border rounded-lg p-3 space-y-3">
            <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Request Limits</h4>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Max Requests</Label>
                <Input type="number" min="0" value={form.request_max_limit ?? ''}
                  onChange={e => setForm(prev => ({ ...prev, request_max_limit: e.target.value ? parseInt(e.target.value) : undefined }))}
                  placeholder="e.g. 1000" className="mt-1 h-9" />
              </div>
              <div>
                <Label className="text-xs">Reset Duration</Label>
                <Input value={form.request_reset_duration ?? ''}
                  onChange={e => setForm(prev => ({ ...prev, request_reset_duration: e.target.value || undefined }))}
                  placeholder="e.g. 1h, 1d" className="mt-1 h-9" />
              </div>
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)} disabled={isSaving}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Rate Limit'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// COST ALERTS TAB
// ═══════════════════════════════════════════════════════════════════════════════

function CostAlertsTab() {
  const { data: alerts, isLoading } = useAICostAlerts()
  const deleteMutation = useDeleteAICostAlert()
  const [showCreate, setShowCreate] = useState(false)
  const [editAlert, setEditAlert] = useState<CostAlertResponse | null>(null)

  const scopeLabel = (s: CostAlertScope) =>
    s === 'platform' ? 'Platform' : s === 'project' ? 'Project' : 'Virtual Key'

  const scopeColor = (s: CostAlertScope) =>
    s === 'platform' ? 'bg-blue-500/10 text-blue-600 dark:text-blue-400'
      : s === 'project' ? 'bg-purple-500/10 text-purple-600 dark:text-purple-400'
      : 'bg-amber-500/10 text-amber-600 dark:text-amber-400'

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-end">
        <Button size="sm" onClick={() => setShowCreate(true)}>
          <Plus className="w-4 h-4 mr-1.5" /> Add Alert
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
      ) : !alerts?.length ? (
        <div className="text-center py-12">
          <Bell className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">No cost alerts configured yet</p>
          <Button size="sm" variant="outline" className="mt-3" onClick={() => setShowCreate(true)}>
            <Plus className="w-4 h-4 mr-1.5" /> Add First Alert
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {alerts.map(a => (
            <div key={a.id} className={`rounded-xl border bg-card overflow-hidden ${
              !a.is_active ? 'opacity-60 border-border/50' : 'border-border'
            }`}>
              <div className="px-4 py-3 flex items-center justify-between border-b border-border">
                <div className="flex items-center gap-2">
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${scopeColor(a.scope)}`}>
                    {scopeLabel(a.scope)}
                  </span>
                  {a.last_triggered_at && (
                    <span className="inline-flex items-center gap-1 text-[10px] text-amber-600 dark:text-amber-400">
                      <AlertTriangle className="w-3 h-3" /> Triggered
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-1">
                  <span className={`w-2 h-2 rounded-full ${a.is_active ? 'bg-emerald-500' : 'bg-muted-foreground/30'}`} />
                </div>
              </div>
              <div className="px-4 py-3 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">Threshold</span>
                  <span className="text-sm font-semibold">
                    {a.threshold_type === 'absolute' ? `$${a.threshold_amount.toFixed(2)}` : `${a.threshold_amount}% of budget`}
                  </span>
                </div>
                {a.scope_id && (
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-muted-foreground">Scope ID</span>
                    <span className="text-xs font-mono">{a.scope_id}</span>
                  </div>
                )}
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">Channels</span>
                  <div className="flex gap-1">
                    {(a.notification_channels ?? []).map(ch => (
                      <span key={ch} className="text-[10px] px-1.5 py-0.5 rounded bg-muted/50 text-muted-foreground">{ch}</span>
                    ))}
                    {(!a.notification_channels || a.notification_channels.length === 0) && (
                      <span className="text-[10px] text-muted-foreground">—</span>
                    )}
                  </div>
                </div>
                {a.last_triggered_at && (
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-muted-foreground">Last Triggered</span>
                    <span className="text-xs">{new Date(a.last_triggered_at).toLocaleString()}</span>
                  </div>
                )}
              </div>
              <div className="px-4 py-2.5 border-t border-border flex items-center gap-2">
                <Button size="sm" variant="ghost" className="h-7 text-xs px-2" onClick={() => setEditAlert(a)}>
                  <Pencil className="w-3 h-3 mr-1" /> Edit
                </Button>
                <div className="flex-1" />
                <Button size="sm" variant="ghost" className="h-7 text-xs px-2 text-destructive hover:text-destructive"
                  onClick={() => deleteMutation.mutate(a.id)} disabled={deleteMutation.isPending}>
                  <Trash2 className="w-3 h-3" />
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      <CostAlertDialog open={showCreate} onOpenChange={setShowCreate} />
      <CostAlertDialog open={!!editAlert} onOpenChange={open => { if (!open) setEditAlert(null) }}
        alert={editAlert ?? undefined} />
    </div>
  )
}

// ─── Cost Alert Dialog ───────────────────────────────────────────────────────

type AlertFormState = {
  scope: CostAlertScope
  scope_id: string
  threshold_amount: number
  threshold_type: CostAlertThresholdType
  notification_channels: string[]
  is_active: boolean
}

const EMPTY_ALERT: AlertFormState = {
  scope: 'platform', scope_id: '', threshold_amount: 100,
  threshold_type: 'absolute', notification_channels: ['email'], is_active: true,
}

const CHANNEL_OPTIONS = ['email', 'slack', 'teams', 'webhook'] as const

function CostAlertDialog({ open, onOpenChange, alert }: {
  open: boolean; onOpenChange: (open: boolean) => void; alert?: CostAlertResponse
}) {
  const isEdit = !!alert
  const createMutation = useCreateAICostAlert()
  const updateMutation = useUpdateAICostAlert()
  const [form, setForm] = useState<AlertFormState>({ ...EMPTY_ALERT })

  useEffect(() => {
    if (alert) {
      setForm({
        scope: alert.scope, scope_id: alert.scope_id ?? '',
        threshold_amount: alert.threshold_amount, threshold_type: alert.threshold_type,
        notification_channels: alert.notification_channels ?? [], is_active: alert.is_active,
      })
    } else {
      setForm({ ...EMPTY_ALERT })
    }
  }, [alert, open])

  const isSaving = createMutation.isPending || updateMutation.isPending
  const isValid = form.threshold_amount > 0 && (form.scope === 'platform' || form.scope_id.trim())

  const toggleChannel = (ch: string) => {
    setForm(prev => ({
      ...prev,
      notification_channels: prev.notification_channels.includes(ch)
        ? prev.notification_channels.filter(c => c !== ch)
        : [...prev.notification_channels, ch],
    }))
  }

  const handleSave = useCallback(() => {
    if (isEdit && alert) {
      const update: CostAlertUpdate = {
        threshold_amount: form.threshold_amount, threshold_type: form.threshold_type,
        notification_channels: form.notification_channels, is_active: form.is_active,
      }
      updateMutation.mutate({ id: alert.id, data: update }, { onSuccess: () => onOpenChange(false) })
    } else {
      const create: CostAlertCreate = {
        scope: form.scope, threshold_amount: form.threshold_amount,
        threshold_type: form.threshold_type, notification_channels: form.notification_channels,
      }
      if (form.scope !== 'platform' && form.scope_id) create.scope_id = form.scope_id
      createMutation.mutate(create, { onSuccess: () => onOpenChange(false) })
    }
  }, [form, isEdit, alert, createMutation, updateMutation, onOpenChange])

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit' : 'Add'} Cost Alert</DialogTitle>
          <DialogDescription>{isEdit ? 'Update alert settings.' : 'Set up a spending alert with notification channels.'}</DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          {/* Scope */}
          <div>
            <Label className="text-xs">Scope</Label>
            <div className="flex gap-2 mt-1.5">
              {(['platform', 'project', 'virtual_key'] as CostAlertScope[]).map(s => (
                <button key={s} disabled={isEdit}
                  onClick={() => setForm(prev => ({ ...prev, scope: s, scope_id: '' }))}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all border ${
                    form.scope === s
                      ? 'border-primary bg-primary/10 text-primary'
                      : 'border-border text-muted-foreground hover:text-foreground'
                  } ${isEdit ? 'opacity-60 cursor-not-allowed' : ''}`}>
                  {s === 'platform' ? 'Platform' : s === 'project' ? 'Project' : 'Virtual Key'}
                </button>
              ))}
            </div>
          </div>
          {/* Scope ID */}
          {form.scope !== 'platform' && (
            <div>
              <Label className="text-xs">{form.scope === 'project' ? 'Project ID' : 'Virtual Key ID'}</Label>
              <Input value={form.scope_id} disabled={isEdit}
                onChange={e => setForm(prev => ({ ...prev, scope_id: e.target.value }))}
                placeholder={form.scope === 'project' ? 'Enter project ID...' : 'Enter virtual key ID...'}
                className="mt-1 h-9" />
            </div>
          )}
          {/* Threshold */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Threshold Amount</Label>
              <Input type="number" min="0" step="0.01" value={form.threshold_amount}
                onChange={e => setForm(prev => ({ ...prev, threshold_amount: parseFloat(e.target.value) || 0 }))}
                className="mt-1 h-9" />
            </div>
            <div>
              <Label className="text-xs">Threshold Type</Label>
              <select value={form.threshold_type}
                onChange={e => setForm(prev => ({ ...prev, threshold_type: e.target.value as CostAlertThresholdType }))}
                className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
                <option value="absolute">Absolute ($)</option>
                <option value="percentage_of_budget">% of Budget</option>
              </select>
            </div>
          </div>
          {/* Notification Channels */}
          <div>
            <Label className="text-xs">Notification Channels</Label>
            <div className="flex flex-wrap gap-2 mt-1.5">
              {CHANNEL_OPTIONS.map(ch => (
                <button key={ch} onClick={() => toggleChannel(ch)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all border ${
                    form.notification_channels.includes(ch)
                      ? 'border-primary bg-primary/10 text-primary'
                      : 'border-border text-muted-foreground hover:text-foreground'
                  }`}>
                  {ch}
                </button>
              ))}
            </div>
          </div>
          {/* Active toggle (edit only) */}
          {isEdit && (
            <div className="flex items-center justify-between">
              <Label className="text-xs">Active</Label>
              <Switch checked={form.is_active}
                onCheckedChange={v => setForm(prev => ({ ...prev, is_active: v }))} />
            </div>
          )}
        </div>
        <DialogFooter>
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)} disabled={isSaving}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Alert'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// USAGE & LOGS TAB
// ═══════════════════════════════════════════════════════════════════════════════

const DIMENSION_COLORS = ['#6366f1', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#06b6d4', '#f43f5e', '#84cc16']

const TOOLTIP_STYLE = {
  backgroundColor: 'hsl(var(--card))', border: '1px solid hsl(var(--border))',
  borderRadius: '8px', fontSize: '12px',
}

function UsageTab() {
  const [view, setView] = useState<'analytics' | 'logs'>('analytics')
  return (
    <div className="space-y-5">
      <div className="flex items-center gap-1 bg-muted/50 rounded-lg p-0.5 w-fit">
        {(['analytics', 'logs'] as const).map(v => (
          <button key={v} onClick={() => setView(v)}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
              view === v ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
            }`}>
            {v === 'analytics' ? 'Analytics' : 'Request Logs'}
          </button>
        ))}
      </div>
      {view === 'analytics' ? <UsageAnalytics /> : <UsageRequestLogs />}
    </div>
  )
}

// ─── Usage Analytics ─────────────────────────────────────────────────────────

const UsageAnalytics = memo(function UsageAnalytics() {
  const [period, setPeriod] = useState<UsagePeriod>('30d')
  const [granularity, setGranularity] = useState<UsageGranularity>('daily')

  const { data: usage } = useAIUsageSummary({ period })
  const { data: timeline } = useAIUsageTimeline({ period, granularity })
  const { data: byProvider } = useAIUsageByProvider({ period })
  const { data: byModel } = useAIUsageByModel({ period })
  const { data: byUseCase } = useAIUsageByUseCase({ period })
  const { data: byProject } = useAIUsageByProject({ period })
  const { data: forecast } = useAICostForecast(30)

  return (
    <div className="space-y-5">
      {/* Controls Row */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1 bg-muted/50 rounded-lg p-0.5">
          {(['hourly', 'daily', 'weekly', 'monthly'] as UsageGranularity[]).map(g => (
            <button key={g} onClick={() => setGranularity(g)}
              className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-all ${
                granularity === g ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
              }`}>{g.charAt(0).toUpperCase() + g.slice(1)}</button>
          ))}
        </div>
        <div className="flex items-center gap-1 bg-muted/50 rounded-lg p-0.5">
          {(['today', '7d', '30d', '90d'] as UsagePeriod[]).map(p => (
            <button key={p} onClick={() => setPeriod(p)}
              className={`px-3 py-1 rounded-md text-xs font-medium transition-all ${
                period === p ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
              }`}>{p === 'today' ? 'Today' : p.toUpperCase()}</button>
          ))}
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <MetricCard label="Total Requests" value={usage ? formatNumber(usage.total_requests) : '—'} icon={BarChart3} color="text-blue-500" />
        <MetricCard label="Total Tokens" value={usage ? formatNumber(usage.total_tokens) : '—'} icon={Zap} color="text-purple-500"
          sub={usage ? `${formatNumber(usage.total_input_tokens)} in / ${formatNumber(usage.total_output_tokens)} out` : undefined} />
        <MetricCard label="Total Cost" value={usage ? `$${usage.total_cost.toFixed(2)}` : '—'} icon={DollarSign} color="text-amber-500"
          sub={forecast ? `Projected: $${forecast.projected_cost.toFixed(0)}` : undefined} trend={forecast?.trend_direction} />
        <MetricCard label="Avg Latency" value={usage ? `${usage.avg_duration_ms.toFixed(0)}ms` : '—'} icon={Activity} color="text-cyan-500" />
        <MetricCard label="Success Rate" value={usage ? `${usage.success_rate.toFixed(1)}%` : '—'} icon={CheckCircle2}
          color={usage && usage.success_rate >= 99 ? 'text-emerald-500' : 'text-amber-500'} />
      </div>

      {/* Timeline Chart */}
      {timeline && timeline.length > 0 && (
        <div className="rounded-xl border border-border bg-card p-5">
          <h3 className="text-sm font-semibold mb-4">Usage Over Time</h3>
          <div className="h-56" role="img" aria-label="Usage over time chart">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={timeline} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorCostAnalytics" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="colorTokensAnalytics" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                <XAxis dataKey="timestamp" tickLine={false} axisLine={false}
                  tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }}
                  tickFormatter={(v: string) => { const d = new Date(v); return `${d.getMonth() + 1}/${d.getDate()}` }} />
                <YAxis yAxisId="cost" tickLine={false} axisLine={false} width={50}
                  tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }}
                  tickFormatter={(v: number) => `$${v.toFixed(0)}`} />
                <YAxis yAxisId="tokens" orientation="right" tickLine={false} axisLine={false} width={50}
                  tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }}
                  tickFormatter={(v: number) => formatNumber(v)} />
                <RechartsTooltip contentStyle={TOOLTIP_STYLE}
                  formatter={(value?: number, name?: string) => [
                    value != null ? (name === 'cost' ? `$${value.toFixed(4)}` : formatNumber(value)) : '—',
                    name === 'cost' ? 'Cost' : name === 'tokens' ? 'Tokens' : (name ?? ''),
                  ]} />
                <Area yAxisId="cost" type="monotone" dataKey="cost" stroke="hsl(var(--primary))"
                  fill="url(#colorCostAnalytics)" strokeWidth={2} dot={false} />
                <Area yAxisId="tokens" type="monotone" dataKey="tokens" stroke="#8b5cf6"
                  fill="url(#colorTokensAnalytics)" strokeWidth={1.5} dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Dimension Charts - 2x2 Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* By Provider (Donut) */}
        <div className="rounded-xl border border-border bg-card p-5">
          <h3 className="text-sm font-semibold mb-4">Usage by Provider</h3>
          {byProvider && byProvider.length > 0 ? (
            <div className="flex items-center gap-6">
              <div className="w-36 h-36">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={byProvider} dataKey="total_cost" nameKey="dimension_name"
                      innerRadius={35} outerRadius={60} paddingAngle={2}>
                      {byProvider.map((_, i) => <Cell key={i} fill={DIMENSION_COLORS[i % DIMENSION_COLORS.length]} />)}
                    </Pie>
                    <RechartsTooltip contentStyle={TOOLTIP_STYLE}
                      formatter={(value?: number) => [`$${(value ?? 0).toFixed(2)}`, 'Cost']} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex-1 space-y-2">
                {byProvider.map((p, i) => {
                  const total = byProvider.reduce((s, x) => s + x.total_cost, 0)
                  const pct = total > 0 ? (p.total_cost / total) * 100 : 0
                  return (
                    <div key={p.dimension_name} className="flex items-center gap-2">
                      <div className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: DIMENSION_COLORS[i % DIMENSION_COLORS.length] }} />
                      <span className="text-xs truncate flex-1">{p.dimension_name}</span>
                      <span className="text-xs font-mono text-muted-foreground">{pct.toFixed(0)}%</span>
                      <span className="text-xs font-mono w-16 text-right">${p.total_cost.toFixed(2)}</span>
                    </div>
                  )
                })}
              </div>
            </div>
          ) : (
            <p className="text-xs text-muted-foreground text-center py-8">No provider usage data</p>
          )}
        </div>

        {/* By Model (Horizontal Bar) */}
        <div className="rounded-xl border border-border bg-card p-5">
          <h3 className="text-sm font-semibold mb-4">Top Models by Tokens</h3>
          {byModel && byModel.length > 0 ? (
            <div className="h-48" role="img" aria-label="Top models by tokens chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={byModel.slice(0, 8)} layout="vertical" margin={{ top: 0, right: 10, left: 0, bottom: 0 }}>
                  <XAxis type="number" hide />
                  <YAxis type="category" dataKey="dimension_name" width={130}
                    tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }} tickLine={false} axisLine={false} />
                  <RechartsTooltip contentStyle={TOOLTIP_STYLE}
                    formatter={(value?: number) => [formatNumber(value ?? 0), 'Tokens']} />
                  <Bar dataKey="total_tokens" fill="#8b5cf6" radius={[0, 4, 4, 0]} barSize={14} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-muted-foreground text-center py-8">No model usage data</p>
          )}
        </div>

        {/* By Use Case (Vertical Bar) */}
        <div className="rounded-xl border border-border bg-card p-5">
          <h3 className="text-sm font-semibold mb-4">Usage by Use Case</h3>
          {byUseCase && byUseCase.length > 0 ? (
            <div className="h-48" role="img" aria-label="Usage by use case chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={byUseCase} margin={{ top: 5, right: 10, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                  <XAxis dataKey="dimension_name" tick={{ fontSize: 9, fill: 'hsl(var(--muted-foreground))' }}
                    tickLine={false} axisLine={false} />
                  <YAxis tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }}
                    tickLine={false} axisLine={false} tickFormatter={(v: number) => formatNumber(v)} />
                  <RechartsTooltip contentStyle={TOOLTIP_STYLE}
                    formatter={(value?: number) => [formatNumber(value ?? 0), 'Requests']} />
                  <Bar dataKey="total_requests" fill="#10b981" radius={[4, 4, 0, 0]} barSize={24} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-muted-foreground text-center py-8">No use case data</p>
          )}
        </div>

        {/* By Project (Horizontal Bar) */}
        <div className="rounded-xl border border-border bg-card p-5">
          <h3 className="text-sm font-semibold mb-4">Cost by Project</h3>
          {byProject && byProject.length > 0 ? (
            <div className="h-48" role="img" aria-label="Cost by project chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={byProject.slice(0, 6)} layout="vertical" margin={{ top: 0, right: 10, left: 0, bottom: 0 }}>
                  <XAxis type="number" hide />
                  <YAxis type="category" dataKey="dimension_name" width={120}
                    tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }} tickLine={false} axisLine={false} />
                  <RechartsTooltip contentStyle={TOOLTIP_STYLE}
                    formatter={(value?: number) => [`$${(value ?? 0).toFixed(2)}`, 'Cost']} />
                  <Bar dataKey="total_cost" fill="hsl(var(--primary))" radius={[0, 4, 4, 0]} barSize={14} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-muted-foreground text-center py-8">No project usage data</p>
          )}
        </div>
      </div>

      {/* Cost Forecast Card */}
      {forecast && (
        <div className="rounded-xl border border-border bg-card p-5">
          <h3 className="text-sm font-semibold mb-3">Cost Forecast (Next {forecast.horizon_days} Days)</h3>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <span className="text-xs text-muted-foreground">Projected Cost</span>
              <p className="text-lg font-bold">${forecast.projected_cost.toFixed(2)}</p>
            </div>
            <div>
              <span className="text-xs text-muted-foreground">Daily Avg Cost</span>
              <p className="text-lg font-bold">${forecast.daily_avg_cost.toFixed(2)}</p>
            </div>
            <div>
              <span className="text-xs text-muted-foreground">Daily Avg Requests</span>
              <p className="text-lg font-bold">{formatNumber(forecast.daily_avg_requests)}</p>
            </div>
            <div>
              <span className="text-xs text-muted-foreground">Trend</span>
              <div className="flex items-center gap-1.5 mt-1">
                {forecast.trend_direction === 'increasing' ? <TrendingUp className="w-4 h-4 text-amber-500" /> :
                 forecast.trend_direction === 'decreasing' ? <TrendingDown className="w-4 h-4 text-emerald-500" /> :
                 <Minus className="w-4 h-4 text-muted-foreground" />}
                <span className={`text-sm font-semibold capitalize ${
                  forecast.trend_direction === 'increasing' ? 'text-amber-500' :
                  forecast.trend_direction === 'decreasing' ? 'text-emerald-500' : 'text-muted-foreground'
                }`}>{forecast.trend_direction}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
})

// ─── Request Logs ────────────────────────────────────────────────────────────

function UsageRequestLogs() {
  const { data: providers } = useAIProviders()
  const [page, setPage] = useState(0)
  const [statusFilter, setStatusFilter] = useState('')
  const [providerFilter, setProviderFilter] = useState('')
  const [modelFilter, setModelFilter] = useState('')
  const debouncedModelFilter = useDebounce(modelFilter, 300)
  const [selectedLogId, setSelectedLogId] = useState<string | null>(null)
  const limit = 20

  const { data: logs, isLoading } = useAIUsageLogs({
    skip: page * limit, limit,
    status: statusFilter || undefined,
    provider_id: providerFilter || undefined,
    model: debouncedModelFilter || undefined,
    sort_by: 'request_timestamp', sort_order: 'desc',
  })
  const { data: logDetail } = useAIUsageLogDetail(selectedLogId ?? undefined)

  const totalPages = logs ? Math.ceil(logs.total / limit) : 0
  const hasFilters = statusFilter || providerFilter || modelFilter

  return (
    <div className="space-y-4">
      {/* Filter Bar */}
      <div className="flex items-center gap-3 flex-wrap">
        <select value={statusFilter} onChange={e => { setStatusFilter(e.target.value); setPage(0) }}
          className="h-9 rounded-md border border-input bg-background px-3 text-xs">
          <option value="">All Status</option>
          <option value="success">Success</option>
          <option value="error">Error</option>
        </select>
        <select value={providerFilter} onChange={e => { setProviderFilter(e.target.value); setPage(0) }}
          className="h-9 rounded-md border border-input bg-background px-3 text-xs">
          <option value="">All Providers</option>
          {providers?.map(p => <option key={p.id} value={p.id}>{p.provider_name}</option>)}
        </select>
        <div className="relative">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <Input placeholder="Filter by model..." value={modelFilter}
            onChange={e => { setModelFilter(e.target.value); setPage(0) }} className="pl-8 h-9 w-48 text-xs" />
        </div>
        {hasFilters && (
          <Button size="sm" variant="ghost" className="h-9 text-xs"
            onClick={() => { setStatusFilter(''); setProviderFilter(''); setModelFilter(''); setPage(0) }}>
            <XCircle className="w-3.5 h-3.5 mr-1" /> Reset
          </Button>
        )}
        <span className="text-xs text-muted-foreground ml-auto">
          {logs ? `${logs.total} log${logs.total !== 1 ? 's' : ''}` : '—'}
        </span>
      </div>

      {/* Table */}
      {isLoading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
      ) : !logs?.items?.length ? (
        <div className="text-center py-12">
          <BarChart3 className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">No request logs found</p>
        </div>
      ) : (
        <div className="rounded-xl border border-border overflow-hidden">
          <table className="w-full text-sm" aria-label="AI Gateway request logs">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Time</th>
                <th className="text-center px-3 py-2.5 text-xs font-semibold text-muted-foreground">Status</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Model</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Tokens</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Cost</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {logs.items.map(log => (
                <tr key={log.id} onClick={() => setSelectedLogId(log.id)}
                  className="hover:bg-muted/20 transition-colors cursor-pointer">
                  <td className="px-4 py-2.5 text-xs text-muted-foreground font-mono">
                    {new Date(log.request_timestamp).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <div className={`w-2 h-2 rounded-full mx-auto ${log.success ? 'bg-emerald-500' : 'bg-destructive'}`} />
                  </td>
                  <td className="px-4 py-2.5 text-xs font-mono">{log.model_used}</td>
                  <td className="px-4 py-2.5 text-xs text-right font-mono">
                    {formatNumber(log.total_tokens)}
                    <span className="text-muted-foreground ml-1">({formatNumber(log.input_tokens)}/{formatNumber(log.output_tokens)})</span>
                  </td>
                  <td className="px-4 py-2.5 text-xs text-right font-mono">
                    {log.estimated_cost != null ? `$${Number(log.estimated_cost).toFixed(4)}` : '—'}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-right font-mono">
                    {log.response_time_ms ? (
                      <span className={log.response_time_ms > 3000 ? 'text-destructive' : log.response_time_ms > 1000 ? 'text-amber-500' : ''}>
                        {log.response_time_ms}ms
                      </span>
                    ) : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between">
          <span className="text-xs text-muted-foreground">
            Showing {page * limit + 1}–{Math.min((page + 1) * limit, logs?.total ?? 0)} of {logs?.total ?? 0}
          </span>
          <div className="flex items-center gap-1">
            <Button size="sm" variant="outline" className="h-7 px-2" disabled={page === 0}
              onClick={() => setPage(p => p - 1)}>
              <ChevronLeft className="w-3.5 h-3.5" />
            </Button>
            <span className="text-xs px-2 text-muted-foreground">Page {page + 1} of {totalPages}</span>
            <Button size="sm" variant="outline" className="h-7 px-2" disabled={page >= totalPages - 1}
              onClick={() => setPage(p => p + 1)}>
              <ChevronRight className="w-3.5 h-3.5" />
            </Button>
          </div>
        </div>
      )}

      {/* Log Detail Dialog */}
      <Dialog open={!!selectedLogId} onOpenChange={open => { if (!open) setSelectedLogId(null) }}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Request Log Detail</DialogTitle>
            <DialogDescription>Full details for this AI gateway request.</DialogDescription>
          </DialogHeader>
          {logDetail ? (
            <div className="space-y-3 max-h-[60vh] overflow-y-auto pr-1">
              <div className="grid grid-cols-2 gap-3">
                <DetailField label="Status" value={logDetail.success ? 'Success' : 'Error'}
                  className={logDetail.success ? 'text-emerald-500' : 'text-destructive'} />
                <DetailField label="Timestamp" value={new Date(logDetail.request_timestamp).toLocaleString()} />
                <DetailField label="Provider" value={logDetail.provider_name ?? logDetail.provider_id} />
                <DetailField label="Model" value={logDetail.model_used} mono />
                <DetailField label="Use Case" value={logDetail.use_case_code ?? '—'} />
                <DetailField label="Project" value={logDetail.project_name ?? '—'} />
              </div>
              <div className="border rounded-lg p-3">
                <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-2">Token Usage</h4>
                <div className="grid grid-cols-3 gap-3">
                  <div><span className="text-[10px] text-muted-foreground">Input</span><p className="text-sm font-mono font-semibold">{formatNumber(logDetail.input_tokens)}</p></div>
                  <div><span className="text-[10px] text-muted-foreground">Output</span><p className="text-sm font-mono font-semibold">{formatNumber(logDetail.output_tokens)}</p></div>
                  <div><span className="text-[10px] text-muted-foreground">Total</span><p className="text-sm font-mono font-semibold">{formatNumber(logDetail.total_tokens)}</p></div>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <DetailField label="Estimated Cost" value={logDetail.estimated_cost != null ? `$${Number(logDetail.estimated_cost).toFixed(4)}` : '—'} />
                <DetailField label="Response Time" value={logDetail.response_time_ms ? `${logDetail.response_time_ms}ms` : '—'} />
                <DetailField label="Requested By" value={logDetail.requested_by ?? '—'} />
                <DetailField label="Log ID" value={logDetail.id} mono />
              </div>
              {logDetail.error_message && (
                <div className="border border-destructive/30 bg-destructive/5 rounded-lg p-3">
                  <h4 className="text-xs font-semibold text-destructive mb-1">Error</h4>
                  <p className="text-xs text-destructive/80 font-mono whitespace-pre-wrap">{logDetail.error_message}</p>
                </div>
              )}
            </div>
          ) : (
            <div className="flex justify-center py-8"><Loader2 className="w-5 h-5 animate-spin text-muted-foreground" /></div>
          )}
          <DialogFooter>
            <Button variant="ghost" size="sm" onClick={() => setSelectedLogId(null)}>Close</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function DetailField({ label, value, mono, className }: {
  label: string; value: string; mono?: boolean; className?: string
}) {
  return (
    <div>
      <span className="text-[10px] text-muted-foreground">{label}</span>
      <p className={`text-xs ${mono ? 'font-mono' : ''} ${className ?? ''}`}>{value}</p>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// MODEL PRICING TAB
// ═══════════════════════════════════════════════════════════════════════════════

function ModelPricingTab() {
  const [view, setView] = useState<'table' | 'compare' | 'calculator'>('table')
  return (
    <div className="space-y-5">
      <div className="flex items-center gap-1 bg-muted/50 rounded-lg p-0.5 w-fit">
        {([
          { id: 'table' as const, label: 'Pricing Table' },
          { id: 'compare' as const, label: 'Compare Models' },
          { id: 'calculator' as const, label: 'Cost Calculator' },
        ]).map(v => (
          <button key={v.id} onClick={() => setView(v.id)}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
              view === v.id ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
            }`}>
            {v.label}
          </button>
        ))}
      </div>
      {view === 'table' && <PricingTableView />}
      {view === 'compare' && <ModelCompareView />}
      {view === 'calculator' && <CostCalculatorView />}
    </div>
  )
}

function PricingTableView() {
  const [providerFilter, setProviderFilter] = useState('')
  const [modelSearch, setModelSearch] = useState('')
  const debouncedModelSearch = useDebounce(modelSearch, 300)
  const [page, setPage] = useState(0)
  const limit = 25

  const { data: pricing, isLoading } = useAIModelPricing({
    skip: page * limit, limit,
    provider: providerFilter || undefined,
    model: debouncedModelSearch || undefined,
  })
  const syncMutation = useSyncAIModelPricing()
  const { data: providerList } = useAIModelPricingProviders()

  const totalPages = pricing ? Math.ceil(pricing.total / limit) : 0

  return (
    <div className="space-y-5">
      {/* Toolbar */}
      <div className="flex items-center gap-3 flex-wrap">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input placeholder="Search by model name..." value={modelSearch}
            onChange={e => { setModelSearch(e.target.value); setPage(0) }} className="pl-9 h-9" />
        </div>
        <select value={providerFilter} onChange={e => { setProviderFilter(e.target.value); setPage(0) }}
          className="h-9 rounded-md border border-input bg-background px-3 text-sm">
          <option value="">All Providers</option>
          {providerList?.map(p => <option key={p} value={p}>{p}</option>)}
        </select>
        <Button size="sm" variant="outline" onClick={() => syncMutation.mutate()} disabled={syncMutation.isPending}>
          {syncMutation.isPending ? <Loader2 className="w-4 h-4 mr-1.5 animate-spin" /> : <RefreshCw className="w-4 h-4 mr-1.5" />}
          Sync Pricing
        </Button>
      </div>

      {/* Table */}
      {isLoading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
      ) : !pricing?.items?.length ? (
        <div className="text-center py-12">
          <DollarSign className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">No model pricing data</p>
          <Button size="sm" variant="outline" className="mt-3" onClick={() => syncMutation.mutate()}>
            <RefreshCw className="w-4 h-4 mr-1.5" /> Sync from Gateway
          </Button>
        </div>
      ) : (
        <div className="rounded-xl border border-border overflow-hidden">
          <table className="w-full text-sm" aria-label="Model pricing table">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Model</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Provider</th>
                <th className="text-left px-4 py-2.5 text-xs font-semibold text-muted-foreground">Mode</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Input $/Token</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Output $/Token</th>
                <th className="text-right px-4 py-2.5 text-xs font-semibold text-muted-foreground">Cache Read</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {pricing.items.map(item => (
                <tr key={item.id} className="hover:bg-muted/20 transition-colors">
                  <td className="px-4 py-2.5 text-xs font-mono font-medium">{item.model}</td>
                  <td className="px-4 py-2.5 text-xs">{item.provider}</td>
                  <td className="px-4 py-2.5 text-xs">
                    <span className="px-1.5 py-0.5 rounded bg-muted/50 text-[10px]">{item.mode}</span>
                  </td>
                  <td className="px-4 py-2.5 text-xs text-right font-mono">${Number(item.input_cost_per_token).toFixed(8)}</td>
                  <td className="px-4 py-2.5 text-xs text-right font-mono">${Number(item.output_cost_per_token).toFixed(8)}</td>
                  <td className="px-4 py-2.5 text-xs text-right font-mono text-muted-foreground">
                    {item.cache_read_input_token_cost != null ? `$${Number(item.cache_read_input_token_cost).toFixed(8)}` : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between">
          <span className="text-xs text-muted-foreground">
            Showing {page * limit + 1}–{Math.min((page + 1) * limit, pricing?.total ?? 0)} of {pricing?.total ?? 0}
          </span>
          <div className="flex items-center gap-1">
            <Button size="sm" variant="outline" className="h-7 px-2" disabled={page === 0}
              onClick={() => setPage(p => p - 1)}>
              <ChevronLeft className="w-3.5 h-3.5" />
            </Button>
            <span className="text-xs px-2 text-muted-foreground">Page {page + 1} of {totalPages}</span>
            <Button size="sm" variant="outline" className="h-7 px-2" disabled={page >= totalPages - 1}
              onClick={() => setPage(p => p + 1)}>
              <ChevronRight className="w-3.5 h-3.5" />
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}

// ─── Model Comparison View ──────────────────────────────────────────────────

const COMPARE_COLORS = ['#6366f1', '#f59e0b', '#10b981', '#ef4444']

function ModelCompareView() {
  const [search, setSearch] = useState('')
  const debouncedSearch = useDebounce(search, 300)
  const [selected, setSelected] = useState<ModelPricingResponse[]>([])

  // Fetch all models (high limit for selection)
  const { data: pricing } = useAIModelPricing({ skip: 0, limit: 500, model: debouncedSearch || undefined })
  const items = pricing?.items ?? []

  const addModel = useCallback((model: ModelPricingResponse) => {
    setSelected(prev => {
      if (prev.length >= 4) return prev
      if (prev.some(m => m.id === model.id)) return prev
      return [...prev, model]
    })
  }, [])

  const removeModel = useCallback((id: number) => {
    setSelected(prev => prev.filter(m => m.id !== id))
  }, [])

  const formatCostPer1M = (costPerToken: number) => {
    return `$${(Number(costPerToken) * 1_000_000).toFixed(2)}`
  }

  return (
    <div className="space-y-5">
      {/* Model Selector */}
      <div className="rounded-xl border border-border p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Columns className="w-4 h-4 text-muted-foreground" />
            <h3 className="text-sm font-semibold">Select Models to Compare (max 4)</h3>
          </div>
          {selected.length > 0 && (
            <Button size="sm" variant="ghost" className="h-7 text-xs" onClick={() => setSelected([])}>
              Clear All
            </Button>
          )}
        </div>

        {/* Selected models chips */}
        {selected.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {selected.map((m, i) => (
              <span key={m.id} className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border"
                style={{ borderColor: COMPARE_COLORS[i], color: COMPARE_COLORS[i], backgroundColor: `${COMPARE_COLORS[i]}10` }}>
                {m.model}
                <button onClick={() => removeModel(m.id)} className="hover:opacity-70">
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
        )}

        {/* Search and add */}
        <div className="relative max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input placeholder="Search models to add..." value={search}
            onChange={e => setSearch(e.target.value)} className="pl-9 h-9" />
        </div>

        {search && items.length > 0 && (
          <div className="max-h-40 overflow-y-auto rounded-lg border border-border divide-y divide-border">
            {items.slice(0, 20).map(item => {
              const alreadySelected = selected.some(s => s.id === item.id)
              return (
                <button key={item.id} onClick={() => !alreadySelected && addModel(item)} disabled={alreadySelected || selected.length >= 4}
                  className={`w-full flex items-center justify-between px-3 py-2 text-left text-xs hover:bg-muted/30 transition-colors ${
                    alreadySelected ? 'opacity-50 cursor-not-allowed' : ''
                  }`}>
                  <span className="font-mono">{item.model}</span>
                  <span className="text-muted-foreground">{item.provider}</span>
                </button>
              )
            })}
          </div>
        )}
      </div>

      {/* Comparison Panel */}
      {selected.length >= 2 ? (
        <div className="rounded-xl border border-border overflow-hidden">
          <table className="w-full text-sm" aria-label="Model pricing comparison">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left px-4 py-3 text-xs font-semibold text-muted-foreground w-40">Metric</th>
                {selected.map((m, i) => (
                  <th key={m.id} className="text-right px-4 py-3 text-xs font-semibold" style={{ color: COMPARE_COLORS[i] }}>
                    {m.model}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              <tr className="hover:bg-muted/10">
                <td className="px-4 py-2.5 text-xs text-muted-foreground">Provider</td>
                {selected.map(m => <td key={m.id} className="px-4 py-2.5 text-xs text-right">{m.provider}</td>)}
              </tr>
              <tr className="hover:bg-muted/10">
                <td className="px-4 py-2.5 text-xs text-muted-foreground">Mode</td>
                {selected.map(m => <td key={m.id} className="px-4 py-2.5 text-xs text-right">
                  <span className="px-1.5 py-0.5 rounded bg-muted/50 text-[10px]">{m.mode}</span>
                </td>)}
              </tr>
              <tr className="hover:bg-muted/10">
                <td className="px-4 py-2.5 text-xs text-muted-foreground">Input Cost / 1M tokens</td>
                {selected.map(m => {
                  const cost = Number(m.input_cost_per_token) * 1_000_000
                  const minCost = Math.min(...selected.map(s => Number(s.input_cost_per_token) * 1_000_000))
                  return (
                    <td key={m.id} className={`px-4 py-2.5 text-xs text-right font-mono ${cost === minCost ? 'text-emerald-500 font-bold' : ''}`}>
                      {formatCostPer1M(m.input_cost_per_token)}
                    </td>
                  )
                })}
              </tr>
              <tr className="hover:bg-muted/10">
                <td className="px-4 py-2.5 text-xs text-muted-foreground">Output Cost / 1M tokens</td>
                {selected.map(m => {
                  const cost = Number(m.output_cost_per_token) * 1_000_000
                  const minCost = Math.min(...selected.map(s => Number(s.output_cost_per_token) * 1_000_000))
                  return (
                    <td key={m.id} className={`px-4 py-2.5 text-xs text-right font-mono ${cost === minCost ? 'text-emerald-500 font-bold' : ''}`}>
                      {formatCostPer1M(m.output_cost_per_token)}
                    </td>
                  )
                })}
              </tr>
              <tr className="hover:bg-muted/10">
                <td className="px-4 py-2.5 text-xs text-muted-foreground">Cache Read / 1M tokens</td>
                {selected.map(m => (
                  <td key={m.id} className="px-4 py-2.5 text-xs text-right font-mono text-muted-foreground">
                    {m.cache_read_input_token_cost != null ? formatCostPer1M(m.cache_read_input_token_cost) : '—'}
                  </td>
                ))}
              </tr>
              {/* Estimated cost row for 1K requests */}
              <tr className="hover:bg-muted/10 bg-muted/20">
                <td className="px-4 py-2.5 text-xs font-medium">Est. Cost / 1K Requests<br />
                  <span className="text-[10px] text-muted-foreground">(avg 500 in + 200 out tokens)</span>
                </td>
                {selected.map(m => {
                  const est = (Number(m.input_cost_per_token) * 500 + Number(m.output_cost_per_token) * 200) * 1000
                  const allEst = selected.map(s => (Number(s.input_cost_per_token) * 500 + Number(s.output_cost_per_token) * 200) * 1000)
                  const minEst = Math.min(...allEst)
                  return (
                    <td key={m.id} className={`px-4 py-2.5 text-xs text-right font-mono font-medium ${est === minEst ? 'text-emerald-500' : ''}`}>
                      ${est.toFixed(2)}
                    </td>
                  )
                })}
              </tr>
            </tbody>
          </table>
        </div>
      ) : selected.length === 1 ? (
        <div className="text-center py-8 text-sm text-muted-foreground">
          Select at least 2 models to compare
        </div>
      ) : (
        <div className="text-center py-12">
          <Columns className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">Search and select models above to compare pricing side by side</p>
        </div>
      )}
    </div>
  )
}

// ─── Cost Calculator View ───────────────────────────────────────────────────

function CostCalculatorView() {
  const [search, setSearch] = useState('')
  const debouncedSearch = useDebounce(search, 300)
  const [selectedModel, setSelectedModel] = useState<ModelPricingResponse | null>(null)
  const [inputTokens, setInputTokens] = useState(1000)
  const [outputTokens, setOutputTokens] = useState(500)
  const [requestCount, setRequestCount] = useState(100)

  const { data: pricing } = useAIModelPricing({ skip: 0, limit: 500, model: debouncedSearch || undefined })
  const items = pricing?.items ?? []

  const estimate = useMemo(() => {
    if (!selectedModel) return null
    const inputCost = Number(selectedModel.input_cost_per_token) * inputTokens * requestCount
    const outputCost = Number(selectedModel.output_cost_per_token) * outputTokens * requestCount
    const cacheCost = selectedModel.cache_read_input_token_cost != null
      ? Number(selectedModel.cache_read_input_token_cost) * inputTokens * 0.3 * requestCount
      : 0
    return {
      inputCost,
      outputCost,
      cacheSavings: cacheCost > 0 ? inputCost * 0.3 - cacheCost : 0,
      totalCost: inputCost + outputCost,
      totalWithCache: inputCost * 0.7 + cacheCost + outputCost,
      dailyCost: (inputCost + outputCost) * 30,
    }
  }, [selectedModel, inputTokens, outputTokens, requestCount])

  return (
    <div className="space-y-5">
      {/* Model Selector */}
      <div className="rounded-xl border border-border p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Calculator className="w-4 h-4 text-muted-foreground" />
          <h3 className="text-sm font-semibold">Select a Model</h3>
        </div>

        {selectedModel && (
          <div className="flex items-center gap-2 p-2.5 rounded-lg bg-primary/5 border border-primary/20">
            <span className="text-xs font-mono font-medium text-primary">{selectedModel.model}</span>
            <span className="text-[10px] text-muted-foreground">({selectedModel.provider})</span>
            <button onClick={() => setSelectedModel(null)} className="ml-auto text-muted-foreground hover:text-foreground">
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {!selectedModel && (
          <>
            <div className="relative max-w-sm">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input placeholder="Search models..." value={search}
                onChange={e => setSearch(e.target.value)} className="pl-9 h-9" />
            </div>
            {search && items.length > 0 && (
              <div className="max-h-40 overflow-y-auto rounded-lg border border-border divide-y divide-border">
                {items.slice(0, 15).map(item => (
                  <button key={item.id} onClick={() => { setSelectedModel(item); setSearch('') }}
                    className="w-full flex items-center justify-between px-3 py-2 text-left text-xs hover:bg-muted/30 transition-colors">
                    <span className="font-mono">{item.model}</span>
                    <span className="text-muted-foreground">{item.provider}</span>
                  </button>
                ))}
              </div>
            )}
          </>
        )}
      </div>

      {/* Token Inputs */}
      <div className="rounded-xl border border-border p-5 space-y-4">
        <h3 className="text-sm font-semibold">Usage Parameters</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <Label className="text-xs">Input Tokens / Request</Label>
            <Input type="number" value={inputTokens} onChange={e => setInputTokens(parseInt(e.target.value) || 0)}
              className="mt-1 h-9" />
          </div>
          <div>
            <Label className="text-xs">Output Tokens / Request</Label>
            <Input type="number" value={outputTokens} onChange={e => setOutputTokens(parseInt(e.target.value) || 0)}
              className="mt-1 h-9" />
          </div>
          <div>
            <Label className="text-xs">Number of Requests</Label>
            <Input type="number" value={requestCount} onChange={e => setRequestCount(parseInt(e.target.value) || 0)}
              className="mt-1 h-9" />
          </div>
        </div>
      </div>

      {/* Cost Estimate */}
      {estimate && selectedModel ? (
        <div className="rounded-xl border border-border p-5 space-y-4">
          <h3 className="text-sm font-semibold">Estimated Cost</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Input Cost</span>
              <p className="text-lg font-mono font-bold mt-1">${estimate.inputCost.toFixed(4)}</p>
            </div>
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Output Cost</span>
              <p className="text-lg font-mono font-bold mt-1">${estimate.outputCost.toFixed(4)}</p>
            </div>
            <div className="p-3 rounded-lg bg-primary/10">
              <span className="text-[10px] text-primary uppercase tracking-wider font-medium">Total Cost</span>
              <p className="text-lg font-mono font-bold mt-1 text-primary">${estimate.totalCost.toFixed(4)}</p>
            </div>
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Monthly (×30)</span>
              <p className="text-lg font-mono font-bold mt-1">${estimate.dailyCost.toFixed(2)}</p>
            </div>
          </div>

          {estimate.cacheSavings > 0 && (
            <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
              <span className="text-xs text-emerald-600 font-medium">
                With 30% cache hit rate: ${estimate.totalWithCache.toFixed(4)} (save ${estimate.cacheSavings.toFixed(4)})
              </span>
            </div>
          )}

          {/* Breakdown Table */}
          <div className="rounded-lg border border-border overflow-hidden">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border bg-muted/30">
                  <th className="text-left px-3 py-2 font-semibold text-muted-foreground">Metric</th>
                  <th className="text-right px-3 py-2 font-semibold text-muted-foreground">Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                <tr><td className="px-3 py-2">Model</td><td className="px-3 py-2 text-right font-mono">{selectedModel.model}</td></tr>
                <tr><td className="px-3 py-2">Provider</td><td className="px-3 py-2 text-right">{selectedModel.provider}</td></tr>
                <tr><td className="px-3 py-2">Input Cost / Token</td><td className="px-3 py-2 text-right font-mono">${Number(selectedModel.input_cost_per_token).toFixed(8)}</td></tr>
                <tr><td className="px-3 py-2">Output Cost / Token</td><td className="px-3 py-2 text-right font-mono">${Number(selectedModel.output_cost_per_token).toFixed(8)}</td></tr>
                <tr><td className="px-3 py-2">Total Input Tokens</td><td className="px-3 py-2 text-right font-mono">{(inputTokens * requestCount).toLocaleString()}</td></tr>
                <tr><td className="px-3 py-2">Total Output Tokens</td><td className="px-3 py-2 text-right font-mono">{(outputTokens * requestCount).toLocaleString()}</td></tr>
                <tr className="bg-muted/20 font-medium">
                  <td className="px-3 py-2">Total Estimated Cost</td>
                  <td className="px-3 py-2 text-right font-mono">${estimate.totalCost.toFixed(4)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="text-center py-12">
          <Calculator className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">Select a model above to calculate estimated costs</p>
        </div>
      )}
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// SETTINGS TAB — Gateway Management + Project AI Configuration
// ═══════════════════════════════════════════════════════════════════════════════

function SettingsTab() {
  const [view, setView] = useState<'gateway' | 'project-config'>('gateway')
  return (
    <div className="space-y-5">
      <div className="flex items-center gap-1 bg-muted/50 rounded-lg p-0.5 w-fit">
        {(['gateway', 'project-config'] as const).map(v => (
          <button key={v} onClick={() => setView(v)}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
              view === v ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground'
            }`}>
            {v === 'gateway' ? 'Gateway Management' : 'Project AI Config'}
          </button>
        ))}
      </div>
      {view === 'gateway' ? <GatewayManagement /> : <ProjectAIConfig />}
    </div>
  )
}

// ─── Gateway Management ─────────────────────────────────────────────────────

const GatewayManagement = memo(function GatewayManagement() {
  const { data: health } = useAIGatewayHealth()
  const { data: metrics } = useAIGatewayMetrics()
  const reloadMutation = useReloadAIGatewayConfig()
  const [reloadMsg, setReloadMsg] = useState<string | null>(null)

  const handleReload = useCallback(() => {
    reloadMutation.mutate(undefined, {
      onSuccess: (res) => {
        setReloadMsg(res.message || 'Configuration reloaded successfully')
        setTimeout(() => setReloadMsg(null), 4000)
      },
      onError: () => {
        setReloadMsg('Failed to reload configuration')
        setTimeout(() => setReloadMsg(null), 4000)
      },
    })
  }, [reloadMutation])

  // Parse Prometheus-style metrics text into key-value pairs
  const parsedMetrics = useMemo(() => {
    if (!metrics?.data) return []
    const lines = metrics.data.split('\n').filter(l => l && !l.startsWith('#'))
    return lines.map(line => {
      const [key, val] = line.split(/\s+/)
      return { key, value: val }
    }).filter(m => m.key && m.value)
  }, [metrics])

  return (
    <div className="space-y-6">
      {/* Health Status */}
      <div className="rounded-xl border border-border p-5">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Server className="w-4 h-4 text-muted-foreground" />
            <h3 className="text-sm font-semibold">Gateway Health</h3>
          </div>
          <Button size="sm" variant="outline" onClick={handleReload} disabled={reloadMutation.isPending}>
            {reloadMutation.isPending ? <Loader2 className="w-4 h-4 mr-1.5 animate-spin" /> : <RefreshCw className="w-4 h-4 mr-1.5" />}
            Reload Config
          </Button>
        </div>

        {reloadMsg && (
          <div className="mb-4 p-2.5 rounded-lg bg-primary/10 text-primary text-xs font-medium flex items-center gap-2">
            <CheckCircle2 className="w-3.5 h-3.5" />
            {reloadMsg}
          </div>
        )}

        {health ? (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Status</span>
              <div className="flex items-center gap-1.5 mt-1">
                {health.status === 'healthy' ? (
                  <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                ) : (
                  <XCircle className="w-4 h-4 text-destructive" />
                )}
                <span className="text-sm font-medium capitalize">{health.status}</span>
              </div>
            </div>
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Version</span>
              <p className="text-sm font-mono font-medium mt-1">{health.version ?? '—'}</p>
            </div>
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Active Providers</span>
              <p className="text-sm font-medium mt-1">{health.providers_active}</p>
            </div>
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Uptime</span>
              <p className="text-sm font-medium mt-1">
                {health.uptime_seconds != null
                  ? `${Math.floor(health.uptime_seconds / 3600)}h ${Math.floor((health.uptime_seconds % 3600) / 60)}m`
                  : '—'}
              </p>
            </div>
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Config Store</span>
              <div className="flex items-center gap-1.5 mt-1">
                {health.config_store_connected ? (
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
                ) : (
                  <XCircle className="w-3.5 h-3.5 text-destructive" />
                )}
                <span className="text-xs">{health.config_store_connected ? 'Connected' : 'Disconnected'}</span>
              </div>
            </div>
            <div className="p-3 rounded-lg bg-muted/30">
              <span className="text-[10px] text-muted-foreground uppercase tracking-wider">Logs Store</span>
              <div className="flex items-center gap-1.5 mt-1">
                {health.logs_store_connected ? (
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />
                ) : (
                  <XCircle className="w-3.5 h-3.5 text-destructive" />
                )}
                <span className="text-xs">{health.logs_store_connected ? 'Connected' : 'Disconnected'}</span>
              </div>
            </div>
          </div>
        ) : (
          <div className="flex justify-center py-8">
            <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
          </div>
        )}
      </div>

      {/* Metrics */}
      {parsedMetrics.length > 0 && (
        <div className="rounded-xl border border-border p-5">
          <div className="flex items-center gap-2 mb-4">
            <Activity className="w-4 h-4 text-muted-foreground" />
            <h3 className="text-sm font-semibold">Gateway Metrics</h3>
          </div>
          <div className="rounded-lg border border-border overflow-hidden max-h-80 overflow-y-auto">
            <table className="w-full text-xs" aria-label="Gateway metrics">
              <thead className="sticky top-0">
                <tr className="border-b border-border bg-muted/30">
                  <th className="text-left px-3 py-2 font-semibold text-muted-foreground">Metric</th>
                  <th className="text-right px-3 py-2 font-semibold text-muted-foreground">Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border font-mono">
                {parsedMetrics.map((m, i) => (
                  <tr key={i} className="hover:bg-muted/20">
                    <td className="px-3 py-1.5 text-[11px]">{m.key}</td>
                    <td className="px-3 py-1.5 text-[11px] text-right">{m.value}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
})

// ─── Project AI Configuration ───────────────────────────────────────────────

function ProjectAIConfig() {
  const { data: projectsData } = useProjects({ limit: 200 })
  const projects = projectsData?.items ?? []

  const [selectedProjectId, setSelectedProjectId] = useState<string>('')
  const { data: config, isLoading: configLoading } = useProjectAIConfig(selectedProjectId || undefined)
  const upsertMutation = useUpsertProjectAIConfig()

  // Related data for dropdowns
  const { data: providers } = useAIProviders()
  const { data: budgets } = useAIBudgets()
  const { data: rateLimits } = useAIRateLimits()
  const { data: useCases } = useAIUseCases()
  const { data: virtualKeys } = useAIVirtualKeys()
  const setAllowedModelsMutation = useSetProjectAllowedModels()
  const { data: allModels } = useAIModelPricingModels()

  // Form state
  const [form, setForm] = useState<ProjectAIConfigCreate>({
    is_ai_enabled: true,
    virtual_key_id: null,
    budget_id: null,
    rate_limit_id: null,
    allowed_providers: [],
    allowed_models: [],
    blocked_use_cases: [],
    max_tokens_per_request: 4096,
    max_requests_per_hour: 100,
    require_approval_above_cost: null,
    cooling_off_period_hours: 0,
    notes: null,
  })
  const [saved, setSaved] = useState(false)

  // Sync form when config loads
  useEffect(() => {
    if (config) {
      setForm({
        is_ai_enabled: config.is_ai_enabled,
        virtual_key_id: config.virtual_key_id,
        budget_id: config.budget_id,
        rate_limit_id: config.rate_limit_id,
        allowed_providers: config.allowed_providers,
        allowed_models: config.allowed_models,
        blocked_use_cases: config.blocked_use_cases,
        max_tokens_per_request: config.max_tokens_per_request,
        max_requests_per_hour: config.max_requests_per_hour,
        require_approval_above_cost: config.require_approval_above_cost,
        cooling_off_period_hours: config.cooling_off_period_hours,
        notes: config.notes,
      })
    }
  }, [config])

  const set = useCallback(<K extends keyof ProjectAIConfigCreate>(k: K, v: ProjectAIConfigCreate[K]) => {
    setForm(f => ({ ...f, [k]: v }))
  }, [])

  const handleSave = useCallback(() => {
    if (!selectedProjectId) return
    upsertMutation.mutate({ projectId: selectedProjectId, data: form }, {
      onSuccess: () => {
        // Also update allowed models if changed
        if (form.allowed_models && form.allowed_models.length > 0) {
          setAllowedModelsMutation.mutate({
            projectId: selectedProjectId,
            models: form.allowed_models,
          })
        }
        setSaved(true)
        setTimeout(() => setSaved(false), 3000)
      },
    })
  }, [selectedProjectId, form, upsertMutation, setAllowedModelsMutation])

  const toggleArrayItem = useCallback((field: 'allowed_providers' | 'blocked_use_cases' | 'allowed_models', item: string) => {
    setForm(f => {
      const arr = f[field] ?? []
      return { ...f, [field]: arr.includes(item) ? arr.filter(x => x !== item) : [...arr, item] }
    })
  }, [])

  // Available model names from pricing
  const modelOptions: string[] = useMemo(() => {
    if (allModels && allModels.length > 0) return allModels
    return []
  }, [allModels])

  return (
    <div className="space-y-6">
      {/* Project Selector */}
      <div className="flex items-center gap-3">
        <Label className="text-xs font-medium whitespace-nowrap">Select Project</Label>
        <select value={selectedProjectId} onChange={e => setSelectedProjectId(e.target.value)}
          className="h-9 rounded-md border border-input bg-background px-3 text-sm flex-1 max-w-sm">
          <option value="">— Choose a project —</option>
          {projects.map(p => <option key={p.id} value={p.id}>{p.project_name}</option>)}
        </select>
      </div>

      {!selectedProjectId ? (
        <div className="text-center py-12">
          <Settings className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
          <p className="text-sm text-muted-foreground">Select a project to configure its AI settings</p>
        </div>
      ) : configLoading ? (
        <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
      ) : (
        <div className="space-y-6">
          {/* AI Enabled Toggle */}
          <div className="rounded-xl border border-border p-5">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold">AI Features</h3>
                <p className="text-xs text-muted-foreground mt-0.5">Enable or disable AI capabilities for this project</p>
              </div>
              <Switch checked={form.is_ai_enabled ?? true}
                onCheckedChange={v => set('is_ai_enabled', v)} />
            </div>
          </div>

          {/* Resource Assignments */}
          <div className="rounded-xl border border-border p-5 space-y-4">
            <h3 className="text-sm font-semibold">Resource Assignments</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <Label className="text-xs">Virtual Key</Label>
                <select value={form.virtual_key_id ?? ''} onChange={e => set('virtual_key_id', e.target.value || null)}
                  className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
                  <option value="">None</option>
                  {virtualKeys?.map(vk => <option key={vk.id} value={vk.id}>{vk.name || vk.id}</option>)}
                </select>
              </div>
              <div>
                <Label className="text-xs">Budget</Label>
                <select value={form.budget_id ?? ''} onChange={e => set('budget_id', e.target.value || null)}
                  className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
                  <option value="">None</option>
                  {budgets?.map(b => <option key={b.id} value={b.id}>{b.id} (${Number(b.max_limit).toFixed(0)})</option>)}
                </select>
              </div>
              <div>
                <Label className="text-xs">Rate Limit</Label>
                <select value={form.rate_limit_id ?? ''} onChange={e => set('rate_limit_id', e.target.value || null)}
                  className="mt-1 h-9 w-full rounded-md border border-input bg-background px-3 text-sm">
                  <option value="">None</option>
                  {rateLimits?.map(rl => <option key={rl.id} value={rl.id}>{rl.id}</option>)}
                </select>
              </div>
            </div>
          </div>

          {/* Allowed Providers */}
          <div className="rounded-xl border border-border p-5 space-y-3">
            <h3 className="text-sm font-semibold">Allowed Providers</h3>
            <p className="text-xs text-muted-foreground">Leave empty to allow all providers</p>
            <div className="flex flex-wrap gap-2">
              {providers?.map(p => {
                const selected = form.allowed_providers?.includes(p.provider_code) ?? false
                return (
                  <button key={p.id} onClick={() => toggleArrayItem('allowed_providers', p.provider_code)}
                    className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-all ${
                      selected
                        ? 'border-primary bg-primary/10 text-primary'
                        : 'border-border bg-muted/30 text-muted-foreground hover:text-foreground hover:border-border'
                    }`}>
                    {p.provider_name}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Allowed Models */}
          <div className="rounded-xl border border-border p-5 space-y-3">
            <h3 className="text-sm font-semibold">Allowed Models</h3>
            <p className="text-xs text-muted-foreground">Leave empty to allow all models. Select specific models to restrict usage.</p>
            <div className="flex flex-wrap gap-1.5 max-h-40 overflow-y-auto">
              {modelOptions.map(modelName => {
                const isSelected = form.allowed_models?.includes(modelName) ?? false
                return (
                  <button key={modelName} onClick={() => toggleArrayItem('allowed_models', modelName)}
                    className={`px-2 py-1 rounded text-[11px] font-mono border transition-all ${
                      isSelected
                        ? 'border-primary bg-primary/10 text-primary'
                        : 'border-border bg-muted/20 text-muted-foreground hover:text-foreground'
                    }`}>
                    {modelName}
                  </button>
                )
              })}
              {modelOptions.length === 0 && (
                <span className="text-xs text-muted-foreground italic">Sync model pricing first to see available models</span>
              )}
            </div>
          </div>

          {/* Blocked Use Cases */}
          <div className="rounded-xl border border-border p-5 space-y-3">
            <h3 className="text-sm font-semibold">Blocked Use Cases</h3>
            <p className="text-xs text-muted-foreground">Select use cases to block for this project</p>
            <div className="flex flex-wrap gap-2">
              {useCases?.map(uc => {
                const blocked = form.blocked_use_cases?.includes(uc.use_case_code) ?? false
                return (
                  <button key={uc.id} onClick={() => toggleArrayItem('blocked_use_cases', uc.use_case_code)}
                    className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-all ${
                      blocked
                        ? 'border-destructive bg-destructive/10 text-destructive'
                        : 'border-border bg-muted/30 text-muted-foreground hover:text-foreground'
                    }`}>
                    {uc.use_case_name}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Governance Settings */}
          <div className="rounded-xl border border-border p-5 space-y-4">
            <h3 className="text-sm font-semibold">Governance Settings</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <Label className="text-xs">Max Tokens Per Request</Label>
                <Input type="number" value={form.max_tokens_per_request ?? 4096}
                  onChange={e => set('max_tokens_per_request', parseInt(e.target.value) || 0)}
                  className="mt-1 h-9" />
              </div>
              <div>
                <Label className="text-xs">Max Requests Per Hour</Label>
                <Input type="number" value={form.max_requests_per_hour ?? 100}
                  onChange={e => set('max_requests_per_hour', parseInt(e.target.value) || 0)}
                  className="mt-1 h-9" />
              </div>
              <div>
                <Label className="text-xs">Require Approval Above Cost ($)</Label>
                <Input type="number" step="0.01"
                  value={form.require_approval_above_cost ?? ''}
                  onChange={e => set('require_approval_above_cost', e.target.value ? parseFloat(e.target.value) : null)}
                  placeholder="No limit"
                  className="mt-1 h-9" />
              </div>
              <div>
                <Label className="text-xs">Cooling Off Period (hours)</Label>
                <Input type="number" value={form.cooling_off_period_hours ?? 0}
                  onChange={e => set('cooling_off_period_hours', parseInt(e.target.value) || 0)}
                  className="mt-1 h-9" />
              </div>
            </div>
          </div>

          {/* Notes */}
          <div className="rounded-xl border border-border p-5 space-y-3">
            <Label className="text-xs font-semibold">Notes</Label>
            <textarea value={form.notes ?? ''} onChange={e => set('notes', e.target.value || null)}
              rows={3} placeholder="Optional notes about this project's AI configuration..."
              className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm resize-none" />
          </div>

          {/* Save Button */}
          <div className="flex items-center gap-3">
            <Button onClick={handleSave} disabled={upsertMutation.isPending}>
              {upsertMutation.isPending ? <Loader2 className="w-4 h-4 mr-1.5 animate-spin" /> : <CheckCircle2 className="w-4 h-4 mr-1.5" />}
              Save Configuration
            </Button>
            {saved && (
              <span className="text-xs text-emerald-500 font-medium flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> Saved
              </span>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// PLACEHOLDER TAB (for tabs not yet built)
// ═══════════════════════════════════════════════════════════════════════════════

function PlaceholderTab({ tab }: { tab: TabDef }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center">
      <div className="p-4 rounded-2xl bg-muted/50 mb-4">
        <tab.icon className="w-8 h-8 text-muted-foreground" />
      </div>
      <h3 className="text-lg font-semibold mb-1">{tab.label}</h3>
      <p className="text-sm text-muted-foreground max-w-md">
        {tab.description}. This section will be built in the next phase.
      </p>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// MAIN PAGE
// ═══════════════════════════════════════════════════════════════════════════════

export default function AIGatewayPage() {
  const [activeTab, setActiveTab] = useState('overview')

  const activeTabDef = tabs.find(t => t.id === activeTab) || tabs[0]

  const renderContent = () => {
    switch (activeTab) {
      case 'overview':
        return <OverviewTab />
      case 'providers':
        return <ProvidersTab />
      case 'use-cases':
        return <UseCasesTab />
      case 'virtual-keys':
        return <VirtualKeysTab />
      case 'budgets':
        return <BudgetsTab />
      case 'rate-limits':
        return <RateLimitsTab />
      case 'alerts':
        return <CostAlertsTab />
      case 'usage':
        return <UsageTab />
      case 'pricing':
        return <ModelPricingTab />
      case 'settings':
        return <SettingsTab />
      default:
        return <PlaceholderTab tab={activeTabDef} />
    }
  }

  return (
    <div className="flex h-full">
      {/* Left sidebar tabs */}
      <div className="w-52 shrink-0 border-r border-border/60 overflow-y-auto py-3 px-2">
        <div className="mb-3 px-2">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground/60">
            AI Gateway Settings
          </h2>
        </div>
        <div className="space-y-0.5">
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[13px] transition-all duration-150
                ${activeTab === tab.id
                  ? 'bg-primary/12 text-primary font-medium'
                  : 'text-muted-foreground hover:text-foreground hover:bg-muted/40'}`}
            >
              <tab.icon className="w-3.5 h-3.5 flex-shrink-0" />
              <span className="truncate">{tab.label}</span>
              {activeTab === tab.id && (
                <ChevronRight className="w-3 h-3 ml-auto opacity-50" />
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Right content area */}
      <div className="flex-1 min-w-0 overflow-y-auto">
        <div className="max-w-5xl mx-auto px-6 py-6">
          {/* Page Header */}
          <div className="flex items-center gap-3 mb-5">
            <div className="p-2 rounded-lg bg-primary/10">
              <activeTabDef.icon className="w-5 h-5 text-primary" />
            </div>
            <div>
              <h2 className="text-lg font-semibold">{activeTabDef.label}</h2>
              <p className="text-xs text-muted-foreground">{activeTabDef.description}</p>
            </div>
          </div>

          {renderContent()}
        </div>
      </div>
    </div>
  )
}
