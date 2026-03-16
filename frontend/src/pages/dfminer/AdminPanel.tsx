// ============================================================================
// DFMiner — Admin Panel (Sheet overlay)
// Dashboard analytics, Table Access Rules, Data Masking Rules
// ============================================================================

import { useState } from 'react'
import {
  Sheet, SheetContent, SheetHeader, SheetTitle,
} from '@/components/ui/sheet'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import {
  BarChart3, Shield, Eye, Plus, Trash2, Pencil,
  Activity, Database, AlertTriangle, CheckCircle2, Brain,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useDFMinerAdminDashboard,
  useDFMinerTableAccessRules,
  useCreateTableAccessRule,
  useUpdateTableAccessRule,
  useDeleteTableAccessRule,
  useDFMinerDataMaskingRules,
  useCreateDataMaskingRule,
  useUpdateDataMaskingRule,
  useDeleteDataMaskingRule,
} from '@/hooks/useDFMiner'
import type {
  TableAccessRuleResponse,
  DataMaskingRuleResponse,
  ConnectionResponse,
} from '@/lib/dfminer-types'
import { AITrainingPanel } from './AITrainingPanel'

interface AdminPanelProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  connections: ConnectionResponse[]
}

export default function AdminPanel({ open, onOpenChange, connections }: AdminPanelProps) {
  const [activeTab, setActiveTab] = useState('dashboard')

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-[700px] sm:max-w-[700px] overflow-y-auto">
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <Shield className="w-5 h-5" />
            Admin Panel
          </SheetTitle>
        </SheetHeader>

        <Tabs value={activeTab} onValueChange={setActiveTab} className="mt-4">
          <TabsList className="grid w-full grid-cols-4">
            <TabsTrigger value="dashboard" className="text-xs gap-1">
              <BarChart3 className="w-3.5 h-3.5" />
              Dashboard
            </TabsTrigger>
            <TabsTrigger value="table-access" className="text-xs gap-1">
              <Shield className="w-3.5 h-3.5" />
              Table Access
            </TabsTrigger>
            <TabsTrigger value="data-masking" className="text-xs gap-1">
              <Eye className="w-3.5 h-3.5" />
              Data Masking
            </TabsTrigger>
            <TabsTrigger value="ai-training" className="text-xs gap-1">
              <Brain className="w-3.5 h-3.5" />
              AI Training
            </TabsTrigger>
          </TabsList>

          <TabsContent value="dashboard" className="mt-4">
            <DashboardTab />
          </TabsContent>
          <TabsContent value="table-access" className="mt-4">
            <TableAccessTab connections={connections} />
          </TabsContent>
          <TabsContent value="data-masking" className="mt-4">
            <DataMaskingTab connections={connections} />
          </TabsContent>
          <TabsContent value="ai-training" className="mt-4">
            <AITrainingPanel connections={connections} />
          </TabsContent>
        </Tabs>
      </SheetContent>
    </Sheet>
  )
}

// ─── Dashboard Tab ──────────────────────────────────────────────────────────

function DashboardTab() {
  const [days, setDays] = useState(7)
  const { data, isLoading } = useDFMinerAdminDashboard(days)

  if (isLoading) {
    return <div className="text-sm text-muted-foreground py-8 text-center">Loading dashboard...</div>
  }

  const qa = data?.query_analytics
  const ch = data?.connection_health

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium">Query Analytics</h3>
        <Select value={String(days)} onValueChange={v => setDays(Number(v))}>
          <SelectTrigger className="w-[120px] h-7 text-xs">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="1">Last 24h</SelectItem>
            <SelectItem value="7">Last 7 days</SelectItem>
            <SelectItem value="30">Last 30 days</SelectItem>
            <SelectItem value="90">Last 90 days</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-4 gap-3">
        <StatCard label="Total Queries" value={qa?.total_queries ?? 0} icon={<Activity className="w-4 h-4 text-blue-500" />} />
        <StatCard label="Completed" value={qa?.completed ?? 0} icon={<CheckCircle2 className="w-4 h-4 text-emerald-500" />} />
        <StatCard label="Failed" value={qa?.failed ?? 0} icon={<AlertTriangle className="w-4 h-4 text-red-500" />} />
        <StatCard label="Error Rate" value={`${qa?.error_rate?.toFixed(1) ?? '0'}%`} icon={<AlertTriangle className="w-4 h-4 text-amber-500" />} />
      </div>

      <div className="grid grid-cols-2 gap-3">
        <StatCard label="Avg Duration" value={`${qa?.avg_duration_ms?.toFixed(0) ?? '0'}ms`} icon={<Activity className="w-4 h-4 text-purple-500" />} />
        <StatCard label="P95 Duration" value={`${qa?.p95_duration_ms?.toFixed(0) ?? '0'}ms`} icon={<Activity className="w-4 h-4 text-orange-500" />} />
      </div>

      {/* Connection Health */}
      <h3 className="text-sm font-medium pt-2">Connection Health</h3>
      <div className="grid grid-cols-4 gap-3">
        <StatCard label="Total" value={ch?.total_connections ?? 0} icon={<Database className="w-4 h-4 text-blue-500" />} />
        <StatCard label="Active" value={ch?.active ?? 0} icon={<CheckCircle2 className="w-4 h-4 text-emerald-500" />} />
        <StatCard label="BIP Ready" value={ch?.bip_available ?? 0} icon={<CheckCircle2 className="w-4 h-4 text-cyan-500" />} />
        <StatCard label="BIP Pending" value={ch?.bip_pending ?? 0} icon={<AlertTriangle className="w-4 h-4 text-amber-500" />} />
      </div>

      {ch?.connections && ch.connections.length > 0 && (
        <div className="border rounded-lg overflow-hidden">
          <table className="w-full text-xs">
            <thead className="bg-muted/50">
              <tr>
                <th className="text-left px-3 py-1.5 font-medium">Connection</th>
                <th className="text-left px-3 py-1.5 font-medium">Env</th>
                <th className="text-left px-3 py-1.5 font-medium">Status</th>
                <th className="text-left px-3 py-1.5 font-medium">BIP</th>
              </tr>
            </thead>
            <tbody>
              {ch.connections.map(c => (
                <tr key={c.id} className="border-t">
                  <td className="px-3 py-1.5">{c.name}</td>
                  <td className="px-3 py-1.5">
                    <Badge variant="outline" className="text-[9px]">{c.environment}</Badge>
                  </td>
                  <td className="px-3 py-1.5">
                    <Badge variant={c.is_active ? 'default' : 'secondary'} className="text-[9px]">
                      {c.is_active ? 'Active' : 'Inactive'}
                    </Badge>
                  </td>
                  <td className="px-3 py-1.5">
                    <Badge variant={c.bip_setup_status === 'available' ? 'default' : 'secondary'} className="text-[9px]">
                      {c.bip_setup_status ?? 'N/A'}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function StatCard({ label, value, icon }: { label: string; value: string | number; icon: React.ReactNode }) {
  return (
    <div className="rounded-lg border p-3">
      <div className="flex items-center gap-2 mb-1">{icon}<span className="text-[10px] text-muted-foreground">{label}</span></div>
      <div className="text-lg font-semibold">{value}</div>
    </div>
  )
}

// ─── Table Access Tab ───────────────────────────────────────────────────────

function TableAccessTab({ connections }: { connections: ConnectionResponse[] }) {
  const { data, isLoading } = useDFMinerTableAccessRules()
  const createMutation = useCreateTableAccessRule()
  const updateMutation = useUpdateTableAccessRule()
  const deleteMutation = useDeleteTableAccessRule()

  const [dialogOpen, setDialogOpen] = useState(false)
  const [editingRule, setEditingRule] = useState<TableAccessRuleResponse | null>(null)
  const [form, setForm] = useState({
    connection_id: '' as string,
    table_pattern: '',
    list_type: 'block' as 'allow' | 'block',
    reason: '',
    is_active: true,
    priority: 0,
  })

  function openCreate() {
    setEditingRule(null)
    setForm({ connection_id: '', table_pattern: '', list_type: 'block', reason: '', is_active: true, priority: 0 })
    setDialogOpen(true)
  }

  function openEdit(rule: TableAccessRuleResponse) {
    setEditingRule(rule)
    setForm({
      connection_id: rule.connection_id ?? '',
      table_pattern: rule.table_pattern,
      list_type: rule.list_type as 'allow' | 'block',
      reason: rule.reason ?? '',
      is_active: rule.is_active,
      priority: rule.priority,
    })
    setDialogOpen(true)
  }

  function handleSave() {
    const payload = {
      ...form,
      connection_id: form.connection_id || null,
      reason: form.reason || null,
    }
    if (editingRule) {
      updateMutation.mutate({ id: editingRule.id, data: payload }, {
        onSuccess: () => { toast.success('Rule updated'); setDialogOpen(false) },
        onError: (e) => toast.error(e.message),
      })
    } else {
      createMutation.mutate(payload, {
        onSuccess: () => { toast.success('Rule created'); setDialogOpen(false) },
        onError: (e) => toast.error(e.message),
      })
    }
  }

  function handleDelete(id: string) {
    deleteMutation.mutate(id, {
      onSuccess: () => toast.success('Rule deleted'),
      onError: (e) => toast.error(e.message),
    })
  }

  const rules = data?.items ?? []

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-xs text-muted-foreground">
          Allow/Block rules control which tables users can query. Global rules (no connection) apply to all.
        </p>
        <Button size="sm" className="h-7 text-xs gap-1" onClick={openCreate}>
          <Plus className="w-3.5 h-3.5" /> Add Rule
        </Button>
      </div>

      {isLoading ? (
        <div className="text-sm text-muted-foreground py-4 text-center">Loading...</div>
      ) : rules.length === 0 ? (
        <div className="text-sm text-muted-foreground py-8 text-center">No table access rules configured.</div>
      ) : (
        <div className="border rounded-lg overflow-hidden">
          <table className="w-full text-xs">
            <thead className="bg-muted/50">
              <tr>
                <th className="text-left px-3 py-1.5 font-medium">Pattern</th>
                <th className="text-left px-3 py-1.5 font-medium">Type</th>
                <th className="text-left px-3 py-1.5 font-medium">Scope</th>
                <th className="text-left px-3 py-1.5 font-medium">Priority</th>
                <th className="text-left px-3 py-1.5 font-medium">Active</th>
                <th className="w-16" />
              </tr>
            </thead>
            <tbody>
              {rules.map(rule => (
                <tr key={rule.id} className="border-t">
                  <td className="px-3 py-1.5 font-mono">{rule.table_pattern}</td>
                  <td className="px-3 py-1.5">
                    <Badge variant={rule.list_type === 'block' ? 'destructive' : 'default'} className="text-[9px]">
                      {rule.list_type}
                    </Badge>
                  </td>
                  <td className="px-3 py-1.5 text-muted-foreground">
                    {rule.connection_id ? connections.find(c => c.id === rule.connection_id)?.name ?? 'Specific' : 'Global'}
                  </td>
                  <td className="px-3 py-1.5">{rule.priority}</td>
                  <td className="px-3 py-1.5">
                    <Badge variant={rule.is_active ? 'default' : 'secondary'} className="text-[9px]">
                      {rule.is_active ? 'Yes' : 'No'}
                    </Badge>
                  </td>
                  <td className="px-3 py-1.5">
                    <div className="flex gap-1">
                      <Button variant="ghost" size="sm" className="h-6 w-6 p-0" onClick={() => openEdit(rule)}>
                        <Pencil className="w-3 h-3" />
                      </Button>
                      <Button variant="ghost" size="sm" className="h-6 w-6 p-0 text-destructive" onClick={() => handleDelete(rule.id)}>
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>{editingRule ? 'Edit' : 'Create'} Table Access Rule</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <div>
              <Label className="text-xs">Table Pattern (SQL LIKE)</Label>
              <Input className="h-8 text-xs font-mono" placeholder="HR_%" value={form.table_pattern} onChange={e => setForm(f => ({ ...f, table_pattern: e.target.value }))} />
            </div>
            <div>
              <Label className="text-xs">List Type</Label>
              <Select value={form.list_type} onValueChange={v => setForm(f => ({ ...f, list_type: v as 'allow' | 'block' }))}>
                <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="allow">Allow</SelectItem>
                  <SelectItem value="block">Block</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label className="text-xs">Connection (blank = global)</Label>
              <Select value={form.connection_id} onValueChange={v => setForm(f => ({ ...f, connection_id: v === '__global__' ? '' : v }))}>
                <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Global (all connections)" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="__global__">Global (all connections)</SelectItem>
                  {connections.map(c => <SelectItem key={c.id} value={c.id}>{c.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Priority</Label>
                <Input className="h-8 text-xs" type="number" min={0} max={1000} value={form.priority} onChange={e => setForm(f => ({ ...f, priority: Number(e.target.value) }))} />
              </div>
              <div className="flex items-center gap-2 pt-5">
                <Switch checked={form.is_active} onCheckedChange={v => setForm(f => ({ ...f, is_active: v }))} />
                <Label className="text-xs">Active</Label>
              </div>
            </div>
            <div>
              <Label className="text-xs">Reason (optional)</Label>
              <Input className="h-8 text-xs" placeholder="Why this rule exists" value={form.reason} onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button size="sm" onClick={handleSave} disabled={!form.table_pattern || createMutation.isPending || updateMutation.isPending}>
              {editingRule ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

// ─── Data Masking Tab ───────────────────────────────────────────────────────

function DataMaskingTab({ connections }: { connections: ConnectionResponse[] }) {
  const { data, isLoading } = useDFMinerDataMaskingRules()
  const createMutation = useCreateDataMaskingRule()
  const updateMutation = useUpdateDataMaskingRule()
  const deleteMutation = useDeleteDataMaskingRule()

  const [dialogOpen, setDialogOpen] = useState(false)
  const [editingRule, setEditingRule] = useState<DataMaskingRuleResponse | null>(null)
  const [form, setForm] = useState({
    connection_id: '' as string,
    table_pattern: '',
    column_pattern: '',
    masking_type: 'full' as 'full' | 'partial' | 'hash' | 'null' | 'redact',
    reason: '',
    is_active: true,
    priority: 0,
    show_first: 0,
    show_last: 0,
  })

  function openCreate() {
    setEditingRule(null)
    setForm({ connection_id: '', table_pattern: '', column_pattern: '', masking_type: 'full', reason: '', is_active: true, priority: 0, show_first: 0, show_last: 0 })
    setDialogOpen(true)
  }

  function openEdit(rule: DataMaskingRuleResponse) {
    setEditingRule(rule)
    setForm({
      connection_id: rule.connection_id ?? '',
      table_pattern: rule.table_pattern,
      column_pattern: rule.column_pattern,
      masking_type: rule.masking_type as typeof form.masking_type,
      reason: rule.reason ?? '',
      is_active: rule.is_active,
      priority: rule.priority,
      show_first: Number(rule.masking_config?.show_first ?? 0),
      show_last: Number(rule.masking_config?.show_last ?? 0),
    })
    setDialogOpen(true)
  }

  function handleSave() {
    const masking_config = form.masking_type === 'partial'
      ? { show_first: form.show_first, show_last: form.show_last }
      : null
    const payload = {
      connection_id: form.connection_id || null,
      table_pattern: form.table_pattern,
      column_pattern: form.column_pattern,
      masking_type: form.masking_type,
      masking_config,
      reason: form.reason || null,
      is_active: form.is_active,
      priority: form.priority,
    }
    if (editingRule) {
      updateMutation.mutate({ id: editingRule.id, data: payload }, {
        onSuccess: () => { toast.success('Rule updated'); setDialogOpen(false) },
        onError: (e) => toast.error(e.message),
      })
    } else {
      createMutation.mutate(payload, {
        onSuccess: () => { toast.success('Rule created'); setDialogOpen(false) },
        onError: (e) => toast.error(e.message),
      })
    }
  }

  function handleDelete(id: string) {
    deleteMutation.mutate(id, {
      onSuccess: () => toast.success('Rule deleted'),
      onError: (e) => toast.error(e.message),
    })
  }

  const maskTypeLabels: Record<string, string> = {
    full: 'Full (***)',
    partial: 'Partial',
    hash: 'Hash (SHA)',
    null: 'Null',
    redact: '[REDACTED]',
  }

  const rules = data?.items ?? []

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-xs text-muted-foreground">
          Masking rules automatically protect sensitive columns in query results.
        </p>
        <Button size="sm" className="h-7 text-xs gap-1" onClick={openCreate}>
          <Plus className="w-3.5 h-3.5" /> Add Rule
        </Button>
      </div>

      {isLoading ? (
        <div className="text-sm text-muted-foreground py-4 text-center">Loading...</div>
      ) : rules.length === 0 ? (
        <div className="text-sm text-muted-foreground py-8 text-center">No data masking rules configured.</div>
      ) : (
        <div className="border rounded-lg overflow-hidden">
          <table className="w-full text-xs">
            <thead className="bg-muted/50">
              <tr>
                <th className="text-left px-3 py-1.5 font-medium">Table</th>
                <th className="text-left px-3 py-1.5 font-medium">Column</th>
                <th className="text-left px-3 py-1.5 font-medium">Mask</th>
                <th className="text-left px-3 py-1.5 font-medium">Scope</th>
                <th className="text-left px-3 py-1.5 font-medium">Active</th>
                <th className="w-16" />
              </tr>
            </thead>
            <tbody>
              {rules.map(rule => (
                <tr key={rule.id} className="border-t">
                  <td className="px-3 py-1.5 font-mono">{rule.table_pattern}</td>
                  <td className="px-3 py-1.5 font-mono">{rule.column_pattern}</td>
                  <td className="px-3 py-1.5">
                    <Badge variant="outline" className="text-[9px]">
                      {maskTypeLabels[rule.masking_type] ?? rule.masking_type}
                    </Badge>
                  </td>
                  <td className="px-3 py-1.5 text-muted-foreground">
                    {rule.connection_id ? connections.find(c => c.id === rule.connection_id)?.name ?? 'Specific' : 'Global'}
                  </td>
                  <td className="px-3 py-1.5">
                    <Badge variant={rule.is_active ? 'default' : 'secondary'} className="text-[9px]">
                      {rule.is_active ? 'Yes' : 'No'}
                    </Badge>
                  </td>
                  <td className="px-3 py-1.5">
                    <div className="flex gap-1">
                      <Button variant="ghost" size="sm" className="h-6 w-6 p-0" onClick={() => openEdit(rule)}>
                        <Pencil className="w-3 h-3" />
                      </Button>
                      <Button variant="ghost" size="sm" className="h-6 w-6 p-0 text-destructive" onClick={() => handleDelete(rule.id)}>
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>{editingRule ? 'Edit' : 'Create'} Data Masking Rule</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <div>
              <Label className="text-xs">Table Pattern (SQL LIKE)</Label>
              <Input className="h-8 text-xs font-mono" placeholder="PER_ALL_%" value={form.table_pattern} onChange={e => setForm(f => ({ ...f, table_pattern: e.target.value }))} />
            </div>
            <div>
              <Label className="text-xs">Column Pattern (SQL LIKE)</Label>
              <Input className="h-8 text-xs font-mono" placeholder="%SSN%" value={form.column_pattern} onChange={e => setForm(f => ({ ...f, column_pattern: e.target.value }))} />
            </div>
            <div>
              <Label className="text-xs">Masking Type</Label>
              <Select value={form.masking_type} onValueChange={v => setForm(f => ({ ...f, masking_type: v as typeof f.masking_type }))}>
                <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="full">Full (***)</SelectItem>
                  <SelectItem value="partial">Partial (show first/last N)</SelectItem>
                  <SelectItem value="hash">Hash (SHA-256)</SelectItem>
                  <SelectItem value="null">Null</SelectItem>
                  <SelectItem value="redact">[REDACTED]</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {form.masking_type === 'partial' && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label className="text-xs">Show First N</Label>
                  <Input className="h-8 text-xs" type="number" min={0} value={form.show_first} onChange={e => setForm(f => ({ ...f, show_first: Number(e.target.value) }))} />
                </div>
                <div>
                  <Label className="text-xs">Show Last N</Label>
                  <Input className="h-8 text-xs" type="number" min={0} value={form.show_last} onChange={e => setForm(f => ({ ...f, show_last: Number(e.target.value) }))} />
                </div>
              </div>
            )}
            <div>
              <Label className="text-xs">Connection (blank = global)</Label>
              <Select value={form.connection_id} onValueChange={v => setForm(f => ({ ...f, connection_id: v === '__global__' ? '' : v }))}>
                <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Global (all connections)" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="__global__">Global (all connections)</SelectItem>
                  {connections.map(c => <SelectItem key={c.id} value={c.id}>{c.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Priority</Label>
                <Input className="h-8 text-xs" type="number" min={0} max={1000} value={form.priority} onChange={e => setForm(f => ({ ...f, priority: Number(e.target.value) }))} />
              </div>
              <div className="flex items-center gap-2 pt-5">
                <Switch checked={form.is_active} onCheckedChange={v => setForm(f => ({ ...f, is_active: v }))} />
                <Label className="text-xs">Active</Label>
              </div>
            </div>
            <div>
              <Label className="text-xs">Reason (optional)</Label>
              <Input className="h-8 text-xs" placeholder="PII protection" value={form.reason} onChange={e => setForm(f => ({ ...f, reason: e.target.value }))} />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button size="sm" onClick={handleSave} disabled={!form.table_pattern || !form.column_pattern || createMutation.isPending || updateMutation.isPending}>
              {editingRule ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
