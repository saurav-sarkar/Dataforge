/**
 * DFSecure — Role Profiles Section (sub-tab of Role Matrix)
 * Browse, create, edit, delete role profiles. Seed from built-in data.
 */
import { useState, useMemo } from 'react'
import { UserCog, Plus, Loader2, Sprout, Pencil, Trash2, KeyRound, Database } from 'lucide-react'
import { toast } from '@/hooks/use-toast'
import {
  useDFSecureRoleProfiles,
  useDFSecureCreateRoleProfile,
  useDFSecureUpdateRoleProfile,
  useDFSecureDeleteRoleProfile,
  useDFSecureSeedRoleProfiles,
} from '../../hooks/useDFSecure'
import type { RoleProfileResponse, RoleProfileCreateInput } from '../../lib/dfsecure-api'
import OracleDataGrid from '../../components/OracleDataGrid'

const EMPTY_PROFILE: RoleProfileCreateInput = {
  name: '',
  module: '',
  items: [{ role_code: '' }],
}

function ProfileFormDialog({
  title,
  initial,
  saving,
  onSubmit,
  onClose,
}: {
  title: string
  initial: RoleProfileCreateInput
  saving: boolean
  onSubmit: (data: RoleProfileCreateInput) => void
  onClose: () => void
}) {
  const [form, setForm] = useState<RoleProfileCreateInput>({ ...initial })

  const addRole = () => setForm(f => ({ ...f, items: [...f.items, { role_code: '' }] }))
  const removeRole = (i: number) => setForm(f => ({ ...f, items: f.items.filter((_, idx) => idx !== i) }))
  const setRoleCode = (i: number, val: string) => setForm(f => ({
    ...f, items: f.items.map((item, idx) => idx === i ? { ...item, role_code: val } : item),
  }))

  const addDA = () => setForm(f => ({ ...f, data_access: [...(f.data_access || []), { security_context: '' }] }))
  const removeDA = (i: number) => setForm(f => ({ ...f, data_access: (f.data_access || []).filter((_, idx) => idx !== i) }))
  const setDAContext = (i: number, val: string) => setForm(f => ({
    ...f, data_access: (f.data_access || []).map((da, idx) => idx === i ? { ...da, security_context: val } : da),
  }))

  const valid = form.name && form.module && form.items.some(i => i.role_code)

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-card border border-border rounded-xl p-6 w-[520px] max-h-[85vh] overflow-auto shadow-xl">
        <h3 className="text-lg font-semibold mb-4">{title}</h3>
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-medium text-muted-foreground">Profile Name *</label>
              <input value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. AP Clerk" />
            </div>
            <div>
              <label className="text-xs font-medium text-muted-foreground">Module *</label>
              <input value={form.module} onChange={e => setForm(f => ({ ...f, module: e.target.value }))}
                className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="e.g. AP" />
            </div>
          </div>
          <div>
            <label className="text-xs font-medium text-muted-foreground">Description</label>
            <input value={form.description || ''} onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
              className="mt-1 w-full px-3 py-2 text-sm border border-border rounded-lg bg-background" placeholder="Optional" />
          </div>

          {/* Roles */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="text-xs font-medium text-muted-foreground flex items-center gap-1"><KeyRound className="w-3 h-3" /> Roles *</label>
              <button onClick={addRole} className="text-xs text-primary hover:underline">+ Add Role</button>
            </div>
            {form.items.map((item, i) => (
              <div key={i} className="flex items-center gap-2 mb-1">
                <input value={item.role_code} onChange={e => setRoleCode(i, e.target.value)}
                  className="flex-1 px-2 py-1.5 text-sm border border-border rounded bg-background" placeholder="Role code" />
                {form.items.length > 1 && (
                  <button onClick={() => removeRole(i)} className="p-1 text-muted-foreground hover:text-destructive">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            ))}
          </div>

          {/* Data Access */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="text-xs font-medium text-muted-foreground flex items-center gap-1"><Database className="w-3 h-3" /> Data Access</label>
              <button onClick={addDA} className="text-xs text-primary hover:underline">+ Add Context</button>
            </div>
            {(form.data_access || []).map((da, i) => (
              <div key={i} className="flex items-center gap-2 mb-1">
                <select value={da.security_context} onChange={e => setDAContext(i, e.target.value)}
                  className="flex-1 px-2 py-1.5 text-sm border border-border rounded bg-background">
                  <option value="">Select...</option>
                  <option value="Business Unit">Business Unit</option>
                  <option value="Ledger">Ledger</option>
                  <option value="Inventory Organization">Inventory Organization</option>
                  <option value="Reference Set">Reference Set</option>
                  <option value="Legal Entity">Legal Entity</option>
                </select>
                <button onClick={() => removeDA(i)} className="p-1 text-muted-foreground hover:text-destructive">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
        <div className="flex justify-end gap-2 mt-6">
          <button onClick={onClose} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
          <button onClick={() => onSubmit(form)} disabled={saving || !valid}
            className="px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50">
            {saving ? 'Saving...' : 'Save'}
          </button>
        </div>
      </div>
    </div>
  )
}

export default function ProfilesSection() {
  const [showCreate, setShowCreate] = useState(false)
  const [editing, setEditing] = useState<RoleProfileResponse | null>(null)
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const { data: profiles, isLoading } = useDFSecureRoleProfiles()
  const createMut = useDFSecureCreateRoleProfile()
  const updateMut = useDFSecureUpdateRoleProfile()
  const deleteMut = useDFSecureDeleteRoleProfile()
  const seedMut = useDFSecureSeedRoleProfiles()

  const rows = useMemo(() => {
    if (!profiles?.items) return []
    return profiles.items.map(p => ({
      id: p.id,
      name: p.name,
      module: p.module,
      description: p.description || '—',
      roles: p.items.length,
      data_access: p.data_access.length,
      is_seeded: p.is_seeded ? 'Yes' : 'No',
      is_active: p.is_active ? 'Active' : 'Inactive',
    }))
  }, [profiles])

  const toolbar = (
    <div className="flex items-center gap-2">
      <button onClick={() => setShowCreate(true)}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90">
        <Plus className="w-4 h-4" /> New Profile
      </button>
      <button onClick={() => seedMut.mutate()} disabled={seedMut.isPending}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border border-border hover:bg-muted/50 disabled:opacity-50">
        {seedMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sprout className="w-4 h-4" />}
        Seed Profiles
      </button>
      {seedMut.isSuccess && <span className="text-xs text-emerald-600">Seeded: {seedMut.data.created} created, {seedMut.data.updated} updated</span>}
    </div>
  )

  if (!isLoading && !profiles?.items?.length) {
    return (
      <div className="space-y-4">
        <div className="flex items-center gap-3">{toolbar}</div>
        <div className="text-center text-muted-foreground py-12">
          <UserCog className="w-10 h-10 mx-auto mb-3 opacity-30" />
          <p className="font-medium">No role profiles</p>
          <p className="text-sm mt-1">Click "Seed Profiles" to load built-in profiles, or create one manually</p>
        </div>
        {showCreate && <ProfileFormDialog title="New Role Profile" initial={EMPTY_PROFILE} saving={createMut.isPending}
          onSubmit={d => createMut.mutate(d, { onSuccess: () => setShowCreate(false) })} onClose={() => setShowCreate(false)} />}
      </div>
    )
  }

  return (
    <>
      <OracleDataGrid
        rows={rows}
        columns={['name', 'module', 'description', 'roles', 'data_access', 'is_seeded', 'is_active']}
        totalRows={profiles?.total || rows.length}
        isLoading={isLoading}
        toolbarExtra={toolbar}
        defaultPageSize={50}
      />

      {/* Expanded detail + actions */}
      {profiles?.items && profiles.items.length > 0 && (
        <div className="mt-2 space-y-1">
          {profiles.items.map(p => (
            <div key={p.id} className="border border-border rounded-lg bg-card">
              <div className="flex items-center justify-between px-3 py-2 cursor-pointer hover:bg-muted/20"
                onClick={() => setExpandedId(expandedId === p.id ? null : p.id)}>
                <div className="flex items-center gap-2">
                  <UserCog className="w-3.5 h-3.5 text-primary" />
                  <span className="text-sm font-medium">{p.name}</span>
                  <span className="text-[10px] px-1.5 py-0.5 bg-muted rounded text-muted-foreground">{p.module}</span>
                  <span className="text-xs text-muted-foreground">{p.items.length} roles</span>
                </div>
                <div className="flex items-center gap-1">
                  <button onClick={e => { e.stopPropagation(); setEditing(p) }}
                    className="p-1 rounded text-muted-foreground hover:text-primary hover:bg-muted/50" title="Edit">
                    <Pencil className="w-3.5 h-3.5" />
                  </button>
                  <button onClick={e => {
                    e.stopPropagation()
                    deleteMut.mutate(p.id, {
                      onSuccess: () => toast({ title: 'Profile deleted', description: `"${p.name}" has been removed.` }),
                      onError: () => toast({ title: 'Delete failed', description: 'Could not delete profile.', variant: 'destructive' }),
                    })
                  }}
                    className="p-1 rounded text-muted-foreground hover:text-destructive hover:bg-destructive/10" title="Delete">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
              {expandedId === p.id && (
                <div className="px-4 pb-3 text-xs space-y-1 border-t border-border/50">
                  {p.description && <p className="text-muted-foreground pt-2">{p.description}</p>}
                  <div className="flex gap-4 pt-1">
                    <div>
                      <span className="font-medium">Roles:</span>
                      {p.items.map(item => (
                        <span key={item.id} className="ml-1.5 px-1.5 py-0.5 bg-muted rounded text-muted-foreground">
                          {item.role_code}{!item.is_required && ' (opt)'}
                        </span>
                      ))}
                    </div>
                  </div>
                  {p.data_access.length > 0 && (
                    <div>
                      <span className="font-medium">Data Access:</span>
                      {p.data_access.map(da => (
                        <span key={da.id} className="ml-1.5 px-1.5 py-0.5 bg-blue-500/10 rounded text-blue-400">
                          {da.security_context}{da.description ? ` — ${da.description}` : ''}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {showCreate && <ProfileFormDialog title="New Role Profile" initial={EMPTY_PROFILE} saving={createMut.isPending}
        onSubmit={d => createMut.mutate(d, { onSuccess: () => setShowCreate(false) })} onClose={() => setShowCreate(false)} />}

      {editing && <ProfileFormDialog title="Edit Profile" saving={updateMut.isPending}
        initial={{
          name: editing.name,
          module: editing.module,
          description: editing.description || undefined,
          items: editing.items.map(i => ({ role_code: i.role_code, is_required: i.is_required, display_order: i.display_order })),
          data_access: editing.data_access.map(da => ({ security_context: da.security_context, description: da.description || undefined, is_required: da.is_required })),
        }}
        onSubmit={d => updateMut.mutate({ id: editing.id, data: d }, { onSuccess: () => setEditing(null) })}
        onClose={() => setEditing(null)}
      />}
    </>
  )
}
