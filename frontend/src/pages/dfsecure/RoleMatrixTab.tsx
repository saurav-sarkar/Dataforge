/**
 * DFSecure Role Matrix Tab — Sub-tab navigation: Requirements | Profiles | SoD Rules
 * Uses OracleDataGrid for flat requirements view.
 * Admin editing: add, edit, delete requirements via toolbar actions.
 */
import { useState, useMemo, useCallback } from 'react'
import { Grid3X3, Loader2, Sprout, ChevronRight, ChevronDown, Plus, Pencil, Trash2, UserCog, ShieldAlert, Briefcase, Shield, Key, X, GitBranch } from 'lucide-react'
import { toast } from '@/hooks/use-toast'
import {
  useDFSecureRequirements,
  useDFSecureRequirementsModules,
  useDFSecureSeedRequirements,
  useDFSecureCreateRequirement,
  useDFSecureUpdateRequirement,
  useDFSecureDeleteRequirement,
  useDFSecureConnections,
  useDFSecureRoleHierarchy,
  useDFSecureComplianceTags,
  useDFSecureSoDRules,
} from '../../hooks/useDFSecure'
import type { RequirementResponse, RequirementCreateInput, RoleHierarchyNode } from '../../lib/dfsecure-api'
import OracleDataGrid from '../../components/OracleDataGrid'
import ProfilesSection from './ProfilesSection'
import SoDSection, { SoDTestAssignment, SoDViolationsSection } from './SoDSection'

type SubTab = 'requirements' | 'profiles' | 'sod'

const SUB_TABS: { id: SubTab; label: string; icon: React.ReactNode }[] = [
  { id: 'requirements', label: 'Requirements', icon: <Grid3X3 className="w-3.5 h-3.5" /> },
  { id: 'profiles', label: 'Role Profiles', icon: <UserCog className="w-3.5 h-3.5" /> },
  { id: 'sod', label: 'SoD Rules', icon: <ShieldAlert className="w-3.5 h-3.5" /> },
]

const ACCESS_LABELS: Record<string, string> = {
  NONE: 'None',
  BU: 'Business Unit',
  BU_SET: 'BU + Set',
  BU_PROC: 'BU + Procurement BU',
  LEDGER: 'Ledger',
  INV_ORG: 'Inventory Org',
  LEGAL_ENTITY: 'Legal Entity',
}

const ACCESS_OPTIONS = Object.entries(ACCESS_LABELS).map(([value, label]) => ({ value, label }))
const REQUIREMENT_OPTIONS = ['REQUIRED', 'OPTIONAL', 'CONDITIONAL']

// ── Role Hierarchy Tree (Phase 2 Break 2) ──────────────────────

const ROLE_TYPE_ICONS: Record<string, { icon: React.ReactNode; color: string }> = {
  JOB: { icon: <Briefcase className="w-3.5 h-3.5" />, color: 'text-blue-400' },
  DUTY: { icon: <Shield className="w-3.5 h-3.5" />, color: 'text-amber-400' },
  PRIVILEGE: { icon: <Key className="w-3.5 h-3.5" />, color: 'text-emerald-400' },
  ABSTRACT: { icon: <GitBranch className="w-3.5 h-3.5" />, color: 'text-violet-400' },
  UNKNOWN: { icon: <GitBranch className="w-3.5 h-3.5" />, color: 'text-muted-foreground' },
}

function getRoleTypeStyle(roleType: string) {
  const normalized = (roleType || '').toUpperCase()
  if (normalized.includes('JOB')) return ROLE_TYPE_ICONS.JOB
  if (normalized.includes('DUTY')) return ROLE_TYPE_ICONS.DUTY
  if (normalized.includes('PRIVILEGE') || normalized.includes('PRIV')) return ROLE_TYPE_ICONS.PRIVILEGE
  if (normalized.includes('ABSTRACT')) return ROLE_TYPE_ICONS.ABSTRACT
  return ROLE_TYPE_ICONS.UNKNOWN
}

function HierarchyTreeNode({ node, defaultExpanded }: { node: RoleHierarchyNode; defaultExpanded?: boolean }) {
  const [expanded, setExpanded] = useState(defaultExpanded ?? node.depth < 2)
  const hasChildren = node.children && node.children.length > 0
  const style = getRoleTypeStyle(node.role_type)

  return (
    <div>
      <div
        className="flex items-center gap-1.5 py-1 px-2 rounded hover:bg-muted/30 cursor-pointer group"
        style={{ paddingLeft: `${node.depth * 20 + 8}px` }}
        onClick={() => hasChildren && setExpanded(!expanded)}
      >
        {hasChildren ? (
          expanded ? <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" /> : <ChevronRight className="w-3.5 h-3.5 text-muted-foreground" />
        ) : (
          <span className="w-3.5" />
        )}
        <span className={style.color}>{style.icon}</span>
        <span className="text-sm font-medium">{node.role_name}</span>
        <span className="text-xs text-muted-foreground font-mono ml-1">{node.role_code}</span>
        <span className="text-[10px] text-muted-foreground/60 ml-auto">{node.role_type}</span>
      </div>
      {expanded && hasChildren && node.children.map((child, i) => (
        <HierarchyTreeNode key={`${child.role_code}-${i}`} node={child} />
      ))}
    </div>
  )
}

export function RoleHierarchySideSheet({
  roleId,
  roleCode,
  roleName,
  connectionId,
  onClose,
}: {
  roleId: string
  roleCode: string
  roleName: string
  connectionId: string
  onClose: () => void
}) {
  const { data: hierarchy, isLoading } = useDFSecureRoleHierarchy(roleId, connectionId)
  const { data: tags } = useDFSecureComplianceTags({ resource_type: 'role_catalog', resource_id: roleId })
  const { data: sodRules } = useDFSecureSoDRules()

  // Find SoD rules that reference this role code
  const relatedSoD = useMemo(() => {
    if (!sodRules?.items) return []
    return sodRules.items.filter(r => r.role_code_a === roleCode || r.role_code_b === roleCode)
  }, [sodRules, roleCode])

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/40" onClick={onClose}>
      <div className="w-[520px] bg-card border-l border-border h-full overflow-auto shadow-2xl" onClick={e => e.stopPropagation()}>
        <div className="sticky top-0 bg-card border-b border-border px-5 py-4 flex items-center justify-between z-10">
          <div>
            <h3 className="text-lg font-semibold">{roleName}</h3>
            <p className="text-xs text-muted-foreground font-mono">{roleCode}</p>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-muted/50 text-muted-foreground"><X className="w-5 h-5" /></button>
        </div>

        <div className="p-5 space-y-5">
          {/* Hierarchy Tree */}
          <div>
            <h4 className="text-sm font-semibold mb-2 flex items-center gap-1.5"><GitBranch className="w-4 h-4 text-blue-500" /> Role Hierarchy</h4>
            {isLoading ? (
              <div className="flex items-center gap-2 text-muted-foreground text-sm py-4"><Loader2 className="w-4 h-4 animate-spin" /> Loading hierarchy...</div>
            ) : hierarchy ? (
              <div className="border border-border rounded-lg bg-muted/10 py-1">
                <HierarchyTreeNode node={hierarchy} defaultExpanded />
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No hierarchy data available</p>
            )}
          </div>

          {/* SoD Conflicts */}
          <div>
            <h4 className="text-sm font-semibold mb-2 flex items-center gap-1.5"><ShieldAlert className="w-4 h-4 text-red-500" /> SoD Conflicts</h4>
            {relatedSoD.length === 0 ? (
              <p className="text-sm text-muted-foreground">No SoD rules reference this role</p>
            ) : (
              <div className="space-y-1">
                {relatedSoD.map(rule => (
                  <div key={rule.id} className="flex items-center gap-2 text-xs px-3 py-2 border border-border rounded-lg">
                    <span className={`px-1.5 py-0.5 rounded font-medium ${
                      rule.severity === 'HIGH' ? 'bg-red-500/10 text-red-400' :
                      rule.severity === 'MEDIUM' ? 'bg-yellow-500/10 text-yellow-400' :
                      'bg-blue-500/10 text-blue-400'
                    }`}>{rule.severity}</span>
                    <span className="font-medium">{rule.name}</span>
                    <span className="text-muted-foreground font-mono">{rule.role_code_a} / {rule.role_code_b}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Compliance Tags */}
          <div>
            <h4 className="text-sm font-semibold mb-2 flex items-center gap-1.5"><Shield className="w-4 h-4 text-violet-500" /> Compliance Tags</h4>
            {!tags?.items?.length ? (
              <p className="text-sm text-muted-foreground">No compliance tags assigned</p>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {tags.items.map(tag => {
                  const color = tag.framework === 'SOX' ? 'bg-purple-500/10 text-purple-400' :
                    tag.framework === 'ITGC' ? 'bg-blue-500/10 text-blue-400' :
                    tag.framework === 'GDPR' ? 'bg-green-500/10 text-green-400' :
                    tag.framework === 'HIPAA' ? 'bg-red-500/10 text-red-400' :
                    'bg-amber-500/10 text-amber-400'
                  return (
                    <span key={tag.id} className={`px-2 py-1 rounded text-xs font-medium ${color}`}>
                      {tag.control_id}: {tag.control_name}
                    </span>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

const EMPTY_FORM: RequirementCreateInput = {
  entity_code: '',
  entity_name: '',
  module: '',
  operation_type: '',
  operation_name: '',
  role_code: '',
  role_requirement: 'REQUIRED',
  data_access_needed: 'NONE',
  display_order: 0,
}

function RequirementFormDialog({
  title,
  initial,
  saving,
  onSubmit,
  onClose,
}: {
  title: string
  initial: RequirementCreateInput
  saving: boolean
  onSubmit: (data: RequirementCreateInput) => void
  onClose: () => void
}) {
  const [form, setForm] = useState<RequirementCreateInput>(initial)
  const set = (field: string, value: string | number) => setForm(prev => ({ ...prev, [field]: value }))

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-card border border-border rounded-xl p-6 w-[560px] max-h-[85vh] overflow-auto shadow-xl">
        <h3 className="text-lg font-semibold mb-4">{title}</h3>
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">Entity Code *</label>
              <input value={form.entity_code} onChange={e => set('entity_code', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. AP_INVOICES" />
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Entity Name *</label>
              <input value={form.entity_name} onChange={e => set('entity_name', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. AP Invoices" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">Module *</label>
              <input value={form.module} onChange={e => set('module', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. Payables" />
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Role Code *</label>
              <input value={form.role_code} onChange={e => set('role_code', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. ORA_AP_INVOICES_MANAGER" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">Operation Type *</label>
              <input value={form.operation_type} onChange={e => set('operation_type', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. FBDI_IMPORT" />
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Operation Name *</label>
              <input value={form.operation_name} onChange={e => set('operation_name', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. Import Invoices" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">Role Requirement</label>
              <select value={form.role_requirement || 'REQUIRED'} onChange={e => set('role_requirement', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                {REQUIREMENT_OPTIONS.map(o => <option key={o} value={o}>{o}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Data Access Needed</label>
              <select value={form.data_access_needed || 'NONE'} onChange={e => set('data_access_needed', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background">
                {ACCESS_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground">FBDI Template</label>
            <input value={form.fbdi_template || ''} onChange={e => set('fbdi_template', e.target.value)}
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="Optional" />
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground">REST Endpoint</label>
            <input value={form.rest_endpoint || ''} onChange={e => set('rest_endpoint', e.target.value)}
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="Optional" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">ESS Job Definition</label>
              <input value={form.ess_job_definition || ''} onChange={e => set('ess_job_definition', e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="Optional" />
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Display Order</label>
              <input type="number" value={form.display_order || 0} onChange={e => set('display_order', Number(e.target.value))}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" />
            </div>
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground">Notes</label>
            <input value={form.notes || ''} onChange={e => set('notes', e.target.value)}
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="Optional notes" />
          </div>
        </div>
        <div className="flex justify-end gap-2 mt-6">
          <button type="button" onClick={onClose} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
          <button onClick={() => onSubmit(form)} disabled={saving || !form.entity_code || !form.role_code || !form.module || !form.operation_type}
            className="px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
            {saving ? 'Saving...' : 'Save'}
          </button>
        </div>
      </div>
    </div>
  )
}

function RequirementsSection() {
  const [selectedModule, setSelectedModule] = useState<string | undefined>()
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [editingReq, setEditingReq] = useState<RequirementResponse | null>(null)
  const [hierarchyRole, setHierarchyRole] = useState<{ roleId: string; roleCode: string; roleName: string } | null>(null)
  const [hierarchyConnectionId, setHierarchyConnectionId] = useState('')
  const { data: connections } = useDFSecureConnections()

  const { data: modules, isLoading: modulesLoading } = useDFSecureRequirementsModules()
  const { data: requirements, isLoading: reqLoading } = useDFSecureRequirements(
    selectedModule ? { module: selectedModule } : undefined
  )
  const seedMutation = useDFSecureSeedRequirements()
  const createMutation = useDFSecureCreateRequirement()
  const updateMutation = useDFSecureUpdateRequirement()
  const deleteMutation = useDFSecureDeleteRequirement()

  const [confirmSeed, setConfirmSeed] = useState(false)
  const handleSeed = () => {
    if (!confirmSeed) {
      setConfirmSeed(true)
      return
    }
    seedMutation.mutate(undefined, {
      onSuccess: () => {
        toast({ title: 'Seed complete', description: 'Entity-role matrix has been seeded.' })
        setConfirmSeed(false)
      },
      onError: () => {
        toast({ title: 'Seed failed', description: 'Could not seed entity-role matrix.', variant: 'destructive' })
        setConfirmSeed(false)
      },
    })
  }

  const handleCreate = useCallback((data: RequirementCreateInput) => {
    createMutation.mutate(data, {
      onSuccess: () => setShowCreateDialog(false),
    })
  }, [createMutation])

  const handleUpdate = useCallback((data: RequirementCreateInput) => {
    if (!editingReq) return
    updateMutation.mutate(
      { id: editingReq.id, data },
      { onSuccess: () => setEditingReq(null) },
    )
  }, [editingReq, updateMutation])

  const [deleteTarget, setDeleteTarget] = useState<{ id: string; label: string } | null>(null)
  const handleDelete = useCallback((id: string, entityCode: string, roleCode: string) => {
    setDeleteTarget({ id, label: `${entityCode} / ${roleCode}` })
  }, [])
  const confirmDeleteReq = useCallback(() => {
    if (!deleteTarget) return
    deleteMutation.mutate(deleteTarget.id, {
      onSuccess: () => {
        toast({ title: 'Requirement deleted', description: `"${deleteTarget.label}" has been removed.` })
        setDeleteTarget(null)
      },
      onError: () => {
        toast({ title: 'Delete failed', description: 'Could not delete requirement.', variant: 'destructive' })
        setDeleteTarget(null)
      },
    })
  }, [deleteTarget, deleteMutation])

  const rows = useMemo(() => {
    if (!requirements?.items) return []
    return requirements.items.map(r => ({
      id: r.id,
      entity_code: r.entity_code,
      entity_name: r.entity_name,
      module: r.module,
      operation_name: r.operation_name,
      operation_type: r.operation_type,
      role_code: r.role_code,
      role_requirement: r.role_requirement,
      data_access_needed: ACCESS_LABELS[r.data_access_needed] || r.data_access_needed,
      fbdi_template: r.fbdi_template || '—',
      rest_endpoint: r.rest_endpoint || '—',
      _actions: '...',
    }))
  }, [requirements])

  const toolbar = (
    <div className="flex items-center gap-2">
      <select value={selectedModule || ''} onChange={e => setSelectedModule(e.target.value || undefined)}
        className="px-3 py-1.5 text-sm border border-border rounded-lg bg-background min-w-[180px]">
        <option value="">All Modules</option>
        {(modules?.items || []).map(m => (
          <option key={m.module} value={m.module}>{m.module} ({m.entity_count} entities, {m.role_count} roles)</option>
        ))}
      </select>

      <button onClick={() => setShowCreateDialog(true)}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90">
        <Plus className="w-4 h-4" />
        Add Requirement
      </button>

      {confirmSeed ? (
        <div className="flex items-center gap-1.5">
          <button onClick={handleSeed} disabled={seedMutation.isPending}
            className="px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
            {seedMutation.isPending ? 'Seeding...' : 'Confirm Seed'}
          </button>
          <button onClick={() => setConfirmSeed(false)}
            className="px-3 py-1.5 text-sm rounded-lg border border-border hover:bg-muted/50">
            Cancel
          </button>
        </div>
      ) : (
        <button onClick={handleSeed} disabled={seedMutation.isPending}
          className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border border-border hover:bg-muted/50 disabled:opacity-50">
          {seedMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sprout className="w-4 h-4" />}
          Seed Matrix
        </button>
      )}

      {seedMutation.isSuccess && (
        <span className="text-xs text-emerald-600">
          Seeded: {seedMutation.data.roles_created} roles, {seedMutation.data.requirements_created} requirements
        </span>
      )}
    </div>
  )

  const isLoading = modulesLoading || reqLoading

  // Show module cards when no module selected and no data
  if (!selectedModule && !isLoading && modules?.items && modules.items.length > 0 && !requirements?.items?.length) {
    return (
      <div className="space-y-4">
        <div className="flex items-center gap-3">{toolbar}</div>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-2">
          {modules.items.map(m => (
            <button key={m.module} onClick={() => setSelectedModule(m.module)}
              className="bg-card border border-border rounded-xl p-3 text-left hover:border-primary/50 transition-colors group">
              <div className="text-sm font-semibold">{m.module}</div>
              <div className="text-xs text-muted-foreground mt-1">{m.entity_count} entities</div>
              <div className="text-xs text-muted-foreground">{m.role_count} roles</div>
              <ChevronRight className="w-3.5 h-3.5 text-muted-foreground/50 group-hover:text-primary mt-1.5" />
            </button>
          ))}
        </div>

        {showCreateDialog && (
          <RequirementFormDialog title="Add Requirement" initial={EMPTY_FORM}
            saving={createMutation.isPending} onSubmit={handleCreate} onClose={() => setShowCreateDialog(false)} />
        )}
      </div>
    )
  }

  if (!isLoading && !requirements?.items?.length) {
    return (
      <div className="space-y-4">
        <div className="flex items-center gap-3">{toolbar}</div>
        <div className="text-center text-muted-foreground py-12">
          <Grid3X3 className="w-10 h-10 mx-auto mb-3 opacity-30" />
          <p className="font-medium">No requirements loaded</p>
          <p className="text-sm mt-1">Click "Seed Matrix" to load the built-in entity-role requirements, or add one manually</p>
        </div>

        {showCreateDialog && (
          <RequirementFormDialog title="Add Requirement" initial={EMPTY_FORM}
            saving={createMutation.isPending} onSubmit={handleCreate} onClose={() => setShowCreateDialog(false)} />
        )}
      </div>
    )
  }

  return (
    <>
      <OracleDataGrid
        rows={rows}
        columns={['entity_code', 'entity_name', 'module', 'operation_name', 'operation_type', 'role_code', 'role_requirement', 'data_access_needed', 'fbdi_template']}
        totalRows={requirements?.total || rows.length}
        isLoading={isLoading}
        toolbarExtra={toolbar}
        defaultPageSize={100}
      />

      {/* Inline action strip below the grid */}
      {requirements?.items && requirements.items.length > 0 && (
        <div className="mt-2 border border-border rounded-lg bg-card overflow-auto max-h-[200px]">
          <table className="w-full text-xs">
            <thead className="bg-muted/30 sticky top-0">
              <tr>
                <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Entity</th>
                <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Role</th>
                <th className="text-left px-3 py-1.5 font-medium text-muted-foreground">Operation</th>
                <th className="px-3 py-1.5 w-16"></th>
              </tr>
            </thead>
            <tbody>
              {requirements.items.map(r => (
                <tr key={r.id} className="border-t border-border/50 hover:bg-muted/20">
                  <td className="px-3 py-1">{r.entity_code}</td>
                  <td className="px-3 py-1">
                    <button
                      onClick={() => setHierarchyRole({ roleId: r.id, roleCode: r.role_code, roleName: r.role_code })}
                      className="text-primary hover:underline font-mono"
                      title="View role hierarchy"
                    >
                      {r.role_code}
                    </button>
                  </td>
                  <td className="px-3 py-1">{r.operation_type}</td>
                  <td className="px-3 py-1">
                    <div className="flex items-center gap-1 justify-end">
                      <button onClick={() => setEditingReq(r)}
                        className="p-1 rounded text-muted-foreground hover:text-primary hover:bg-muted/50" title="Edit">
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => handleDelete(r.id, r.entity_code, r.role_code)}
                        className="p-1 rounded text-muted-foreground hover:text-destructive hover:bg-destructive/10" title="Delete">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showCreateDialog && (
        <RequirementFormDialog title="Add Requirement" initial={EMPTY_FORM}
          saving={createMutation.isPending} onSubmit={handleCreate} onClose={() => setShowCreateDialog(false)} />
      )}

      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-card border border-border rounded-xl p-6 w-[400px] shadow-xl">
            <h3 className="text-lg font-semibold mb-2">Delete Requirement</h3>
            <p className="text-sm text-muted-foreground mb-4">Are you sure you want to delete "{deleteTarget.label}"?</p>
            <div className="flex justify-end gap-2">
              <button onClick={() => setDeleteTarget(null)}
                className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
              <button onClick={confirmDeleteReq} disabled={deleteMutation.isPending}
                className="px-4 py-2 text-sm rounded-lg bg-destructive text-destructive-foreground hover:bg-destructive/90 disabled:opacity-50">
                {deleteMutation.isPending ? 'Deleting...' : 'Delete'}
              </button>
            </div>
          </div>
        </div>
      )}

      {editingReq && (
        <RequirementFormDialog
          title="Edit Requirement"
          initial={{
            entity_code: editingReq.entity_code,
            entity_name: editingReq.entity_name,
            module: editingReq.module,
            operation_type: editingReq.operation_type,
            operation_name: editingReq.operation_name,
            role_code: editingReq.role_code,
            role_requirement: editingReq.role_requirement,
            data_access_needed: editingReq.data_access_needed,
            fbdi_template: editingReq.fbdi_template || undefined,
            ess_job_definition: editingReq.ess_job_definition || undefined,
            rest_endpoint: editingReq.rest_endpoint || undefined,
            notes: editingReq.notes || undefined,
            display_order: editingReq.display_order,
          }}
          saving={updateMutation.isPending}
          onSubmit={handleUpdate}
          onClose={() => setEditingReq(null)}
        />
      )}

      {/* Role Hierarchy Side Sheet — requires connection selection */}
      {hierarchyRole && !hierarchyConnectionId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-card border border-border rounded-xl p-6 w-[400px] shadow-xl">
            <h3 className="text-lg font-semibold mb-2">Select Connection</h3>
            <p className="text-sm text-muted-foreground mb-3">
              Choose a connection to discover the hierarchy for <span className="font-mono text-foreground">{hierarchyRole.roleCode}</span>
            </p>
            <select
              onChange={e => setHierarchyConnectionId(e.target.value)}
              className="w-full bg-background border border-border rounded px-3 py-2 text-sm mb-4"
            >
              <option value="">Select connection...</option>
              {connections?.items.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <div className="flex justify-end gap-2">
              <button onClick={() => setHierarchyRole(null)} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
            </div>
          </div>
        </div>
      )}

      {hierarchyRole && hierarchyConnectionId && (
        <RoleHierarchySideSheet
          roleId={hierarchyRole.roleId}
          roleCode={hierarchyRole.roleCode}
          roleName={hierarchyRole.roleName}
          connectionId={hierarchyConnectionId}
          onClose={() => { setHierarchyRole(null); setHierarchyConnectionId('') }}
        />
      )}
    </>
  )
}

export default function RoleMatrixTab() {
  const [subTab, setSubTab] = useState<SubTab>('requirements')

  return (
    <div className="space-y-3">
      {/* Sub-tab navigation */}
      <div className="flex items-center gap-1 border-b border-border pb-0">
        {SUB_TABS.map(tab => (
          <button
            key={tab.id}
            onClick={() => setSubTab(tab.id)}
            className={`flex items-center gap-1.5 px-3 py-2 text-sm font-medium border-b-2 transition-colors ${
              subTab === tab.id
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground hover:border-border'
            }`}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>

      {/* Sub-tab content */}
      {subTab === 'requirements' && <RequirementsSection />}
      {subTab === 'profiles' && <ProfilesSection />}
      {subTab === 'sod' && (
        <>
          <SoDSection />
          <SoDViolationsSection />
          <SoDTestAssignment />
        </>
      )}
    </div>
  )
}
