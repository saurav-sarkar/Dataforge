import { useState } from 'react'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from '@/components/ui/dialog'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  Plus, Search, Users, Shield, MoreVertical, Clock, UserCheck, UserX,
  Key, Trash2, Edit2, ChevronLeft, ChevronRight, CheckCircle2, Loader2,
} from 'lucide-react'
import { useUsers } from '@/hooks/useUsers'
import { useRoles } from '@/hooks/useRoles'
import { useAuth } from '@/contexts/AuthContext'
import { useToast } from '@/hooks/use-toast'
import type {
  UserResponse, UserCreate, UserUpdate, RoleResponse, RoleCreate,
  RoleAssignmentResponse,
} from '@/lib/types'
import { rolesApi } from '@/lib/api'

// ═══════════════════════════════════════════════════════════
// UsersPage — Wired to Backend
// ═══════════════════════════════════════════════════════════

export default function UsersPage() {
  const { hasPermission } = useAuth()
  const { toast } = useToast()

  // ── State ──────────────────────────────────────────────
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const pageSize = 20

  const usersHook = useUsers({ page, pageSize, search })
  const rolesHook = useRoles()

  // ── Dialog state ───────────────────────────────────────
  const [inviteOpen, setInviteOpen] = useState(false)
  const [editUser, setEditUser] = useState<UserResponse | null>(null)
  const [passwordUser, setPasswordUser] = useState<UserResponse | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<{ type: 'user' | 'role'; id: string; name: string } | null>(null)
  const [createRoleOpen, setCreateRoleOpen] = useState(false)
  const [manageRolesUser, setManageRolesUser] = useState<UserResponse | null>(null)

  const canManageUsers = hasPermission('users', 'manage')

  // ── Handlers ───────────────────────────────────────────
  const handleActivate = async (userId: string) => {
    try {
      await usersHook.activateUser(userId)
      toast({ title: 'User Activated', description: 'User account has been activated.' })
    } catch {
      toast({ title: 'Error', description: 'Failed to activate user.', variant: 'destructive' })
    }
  }

  const handleDeactivate = async (userId: string) => {
    try {
      await usersHook.deactivateUser(userId)
      toast({ title: 'User Deactivated', description: 'User account has been deactivated.' })
    } catch {
      toast({ title: 'Error', description: 'Failed to deactivate user.', variant: 'destructive' })
    }
  }

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return
    try {
      if (deleteTarget.type === 'user') {
        await usersHook.deleteUser(deleteTarget.id)
        toast({ title: 'User Deleted', description: `${deleteTarget.name} has been removed.` })
      } else {
        await rolesHook.deleteRole(deleteTarget.id)
        toast({ title: 'Role Deleted', description: `${deleteTarget.name} has been removed.` })
      }
    } catch {
      toast({ title: 'Error', description: `Failed to delete ${deleteTarget.type}.`, variant: 'destructive' })
    } finally {
      setDeleteTarget(null)
    }
  }

  // ═══════════════════════════════════════════════════════
  // RENDER
  // ═══════════════════════════════════════════════════════

  return (
    <div className="space-y-5 max-w-[1400px]">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">Users & Roles</h2>
          <p className="text-xs text-muted-foreground mt-0.5">Manage platform users, role assignments, and access control</p>
        </div>
        {canManageUsers && (
          <Button size="sm" className="gap-1.5" onClick={() => setInviteOpen(true)}>
            <Plus className="w-4 h-4" /> Invite User
          </Button>
        )}
      </div>

      {/* Stats Row */}
      {usersHook.stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: 'Total Users', value: usersHook.stats.total_users, icon: Users },
            { label: 'Active', value: usersHook.stats.active_users, icon: UserCheck },
            { label: 'Inactive', value: usersHook.stats.inactive_users, icon: UserX },
            { label: 'Superusers', value: usersHook.stats.superusers, icon: Shield },
          ].map(s => (
            <Card key={s.label} className="bg-card border-border">
              <CardContent className="p-4 flex items-center gap-3">
                <div className="p-2 rounded-lg bg-muted/50">
                  <s.icon className="w-4 h-4 text-muted-foreground" />
                </div>
                <div>
                  <p className="text-xl font-bold text-foreground">{s.value}</p>
                  <p className="text-[11px] text-muted-foreground">{s.label}</p>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Tabs */}
      <Tabs defaultValue="users">
        <TabsList>
          <TabsTrigger value="users" className="text-xs gap-1.5">
            <Users className="w-3.5 h-3.5" /> Users ({usersHook.total})
          </TabsTrigger>
          <TabsTrigger value="roles" className="text-xs gap-1.5">
            <Shield className="w-3.5 h-3.5" /> Roles ({rolesHook.total})
          </TabsTrigger>
        </TabsList>

        {/* ─── Users Tab ────────────────────────────────── */}
        <TabsContent value="users" className="mt-4">
          <Card className="bg-card border-border">
            <CardHeader className="pb-3">
              <div className="flex items-center gap-2">
                <div className="relative flex-1 max-w-xs">
                  <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
                  <Input
                    placeholder="Search users..."
                    value={search}
                    onChange={e => { setSearch(e.target.value); setPage(1) }}
                    className="h-8 pl-8 text-xs"
                  />
                </div>
                <Select value={statusFilter} onValueChange={v => { setStatusFilter(v); setPage(1) }}>
                  <SelectTrigger className="h-8 w-[130px] text-xs">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Status</SelectItem>
                    <SelectItem value="active">Active</SelectItem>
                    <SelectItem value="inactive">Inactive</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardHeader>
            <CardContent className="p-0">
              {usersHook.loading ? (
                <div className="flex items-center justify-center py-12 text-muted-foreground">
                  <Loader2 className="w-5 h-5 animate-spin mr-2" />
                  <span className="text-xs">Loading users...</span>
                </div>
              ) : usersHook.error ? (
                <div className="text-center py-12 text-xs text-destructive">{usersHook.error}</div>
              ) : (
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border bg-muted/30">
                      {['User', 'Department', 'Status', 'Last Login', ''].map(h => (
                        <th key={h} className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-3 text-left">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {filteredUsers(usersHook.users, statusFilter).map(u => (
                      <tr key={u.id} className="border-b border-border/50 hover:bg-muted/20">
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center text-white text-xs font-bold flex-shrink-0">
                              {initials(u.full_name || u.username)}
                            </div>
                            <div>
                              <p className="text-xs font-medium text-foreground">{u.full_name || u.username}</p>
                              <p className="text-[11px] text-muted-foreground">{u.email}</p>
                            </div>
                          </div>
                        </td>
                        <td className="px-4 py-3 text-xs text-muted-foreground">{u.department || '—'}</td>
                        <td className="px-4 py-3">
                          <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${
                            u.is_active ? 'bg-emerald-500/15 text-emerald-400' : 'bg-muted text-muted-foreground'
                          }`}>
                            {u.is_active ? 'Active' : 'Inactive'}
                          </span>
                          {u.is_superuser && <Badge variant="outline" className="text-[10px] ml-1.5">Super</Badge>}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-1 text-xs text-muted-foreground">
                            <Clock className="w-3 h-3" />
                            {u.updated_at ? formatRelative(u.updated_at) : 'Never'}
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="icon" className="h-7 w-7">
                                <MoreVertical className="w-3.5 h-3.5" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end" className="w-44">
                              <DropdownMenuItem onClick={() => setEditUser(u)}>
                                <Edit2 className="w-3.5 h-3.5 mr-2" /> Edit User
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => setManageRolesUser(u)}>
                                <Shield className="w-3.5 h-3.5 mr-2" /> Manage Roles
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => setPasswordUser(u)}>
                                <Key className="w-3.5 h-3.5 mr-2" /> Change Password
                              </DropdownMenuItem>
                              <DropdownMenuSeparator />
                              {u.is_active ? (
                                <DropdownMenuItem onClick={() => handleDeactivate(u.id)}>
                                  <UserX className="w-3.5 h-3.5 mr-2" /> Deactivate
                                </DropdownMenuItem>
                              ) : (
                                <DropdownMenuItem onClick={() => handleActivate(u.id)}>
                                  <UserCheck className="w-3.5 h-3.5 mr-2" /> Activate
                                </DropdownMenuItem>
                              )}
                              <DropdownMenuSeparator />
                              <DropdownMenuItem
                                className="text-destructive focus:text-destructive"
                                onClick={() => setDeleteTarget({ type: 'user', id: u.id, name: u.full_name || u.username })}
                              >
                                <Trash2 className="w-3.5 h-3.5 mr-2" /> Delete
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </td>
                      </tr>
                    ))}
                    {filteredUsers(usersHook.users, statusFilter).length === 0 && (
                      <tr>
                        <td colSpan={5} className="text-center py-12 text-xs text-muted-foreground">
                          No users found
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              )}
            </CardContent>
          </Card>

          {/* Pagination */}
          {usersHook.pages > 1 && (
            <div className="flex items-center justify-between mt-3">
              <p className="text-xs text-muted-foreground">
                Page {page} of {usersHook.pages} ({usersHook.total} users)
              </p>
              <div className="flex items-center gap-1">
                <Button variant="outline" size="icon" className="h-7 w-7" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>
                  <ChevronLeft className="w-3.5 h-3.5" />
                </Button>
                <Button variant="outline" size="icon" className="h-7 w-7" disabled={page >= usersHook.pages} onClick={() => setPage(p => p + 1)}>
                  <ChevronRight className="w-3.5 h-3.5" />
                </Button>
              </div>
            </div>
          )}
        </TabsContent>

        {/* ─── Roles Tab ────────────────────────────────── */}
        <TabsContent value="roles" className="mt-4">
          <div className="flex items-center justify-between mb-4">
            <div />
            {canManageUsers && (
              <Button size="sm" className="gap-1.5" onClick={() => setCreateRoleOpen(true)}>
                <Plus className="w-4 h-4" /> Create Role
              </Button>
            )}
          </div>

          {rolesHook.loading ? (
            <div className="flex items-center justify-center py-12 text-muted-foreground">
              <Loader2 className="w-5 h-5 animate-spin mr-2" />
              <span className="text-xs">Loading roles...</span>
            </div>
          ) : rolesHook.error ? (
            <div className="text-center py-12 text-xs text-destructive">{rolesHook.error}</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {rolesHook.roles.map(r => (
                <RoleCard
                  key={r.id}
                  role={r}
                  onDelete={canManageUsers ? () => setDeleteTarget({ type: 'role', id: r.id, name: r.role_name }) : undefined}
                />
              ))}
              {rolesHook.roles.length === 0 && (
                <div className="col-span-2 text-center py-12 text-xs text-muted-foreground">No roles configured</div>
              )}
            </div>
          )}
        </TabsContent>
      </Tabs>

      {/* ─── Dialogs ─────────────────────────────────── */}
      <InviteUserDialog
        open={inviteOpen}
        onClose={() => setInviteOpen(false)}
        allRoles={rolesHook.roles}
        onCreate={async (data, roleIds) => {
          const user = await usersHook.createUser(data)
          // Assign selected roles
          for (const roleId of roleIds) {
            try { await rolesApi.assignRole({ user_id: user.id, role_id: roleId }) } catch {}
          }
          if (roleIds.length > 0) { rolesHook.fetchStats(); usersHook.fetchUsers() }
          toast({ title: 'User Created', description: `${data.full_name} has been invited.` })
          setInviteOpen(false)
        }}
      />
      <EditUserDialog
        user={editUser}
        allRoles={rolesHook.roles}
        onClose={() => setEditUser(null)}
        onSave={async (id, data, roleIds) => {
          await usersHook.updateUser(id, data)
          // Sync role assignments: fetch current, add missing, revoke removed
          const current = await rolesApi.listAssignments({ user_id: id, page_size: 200 })
          const currentRoleIds = new Set(current.items.map(a => a.role_id))
          const targetRoleIds = new Set(roleIds)
          for (const roleId of roleIds) {
            if (!currentRoleIds.has(roleId)) {
              try { await rolesApi.assignRole({ user_id: id, role_id: roleId }) } catch {}
            }
          }
          for (const a of current.items) {
            if (!targetRoleIds.has(a.role_id)) {
              try { await rolesApi.revokeAssignment(a.id) } catch {}
            }
          }
          rolesHook.fetchStats()
          toast({ title: 'User Updated', description: 'User details and roles have been saved.' })
          setEditUser(null)
        }}
      />
      <ChangePasswordDialog
        user={passwordUser}
        onClose={() => setPasswordUser(null)}
        onSave={async (id, current, next) => {
          await usersHook.changePassword(id, current, next)
          toast({ title: 'Password Changed', description: 'Password has been updated.' })
          setPasswordUser(null)
        }}
      />
      <CreateRoleDialog
        open={createRoleOpen}
        onClose={() => setCreateRoleOpen(false)}
        onCreate={async (data) => {
          await rolesHook.createRole(data)
          toast({ title: 'Role Created', description: `${data.role_name} has been created.` })
          setCreateRoleOpen(false)
        }}
      />
      <ManageRolesDialog
        user={manageRolesUser}
        allRoles={rolesHook.roles}
        onClose={() => setManageRolesUser(null)}
        onChanged={() => { usersHook.fetchUsers(); rolesHook.fetchStats() }}
      />
      <DeleteConfirmDialog
        target={deleteTarget}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDeleteConfirm}
      />
    </div>
  )
}


// ═══════════════════════════════════════════════════════════
// Helpers
// ═══════════════════════════════════════════════════════════

function initials(name: string): string {
  return name.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase()
}

function formatRelative(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime()
  const mins = Math.floor(diff / 60_000)
  if (mins < 1) return 'Just now'
  if (mins < 60) return `${mins}m ago`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return `${hrs}h ago`
  const days = Math.floor(hrs / 24)
  if (days < 30) return `${days}d ago`
  return `${Math.floor(days / 30)}mo ago`
}

function filteredUsers(users: UserResponse[], filter: string): UserResponse[] {
  if (filter === 'active') return users.filter(u => u.is_active)
  if (filter === 'inactive') return users.filter(u => !u.is_active)
  return users
}


// ═══════════════════════════════════════════════════════════
// Role Card
// ═══════════════════════════════════════════════════════════

function RoleCard({ role, onDelete }: { role: RoleResponse; onDelete?: () => void }) {
  const permCount = Object.values(role.permissions || {}).flat().length

  return (
    <Card className="bg-card border-border">
      <CardContent className="p-4">
        <div className="flex items-start justify-between mb-3">
          <div>
            <div className="flex items-center gap-2">
              <Shield className="w-4 h-4 text-primary" />
              <h4 className="text-sm font-semibold text-foreground">{role.role_name}</h4>
              {role.is_system_role && <Badge variant="secondary" className="text-[10px]">System</Badge>}
            </div>
            <p className="text-xs text-muted-foreground mt-1">{role.description || 'No description'}</p>
          </div>
          <div className="flex items-center gap-2">
            {role.can_sign_off && (
              <Badge variant="outline" className="text-[10px] gap-1">
                <CheckCircle2 className="w-3 h-3" /> Sign-off
              </Badge>
            )}
            {onDelete && !role.is_system_role && (
              <Button variant="ghost" size="icon" className="h-6 w-6" onClick={onDelete}>
                <Trash2 className="w-3 h-3 text-muted-foreground hover:text-destructive" />
              </Button>
            )}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-lg bg-muted/30 text-xs text-muted-foreground flex-1">
            <span className="font-medium text-foreground">{permCount}</span> permission{permCount !== 1 ? 's' : ''}
          </div>
          <Badge variant="outline" className="text-[10px]">{role.role_code}</Badge>
        </div>
      </CardContent>
    </Card>
  )
}


// ═══════════════════════════════════════════════════════════
// Invite User Dialog
// ═══════════════════════════════════════════════════════════

function InviteUserDialog({ open, onClose, allRoles, onCreate }: {
  open: boolean
  onClose: () => void
  allRoles: RoleResponse[]
  onCreate: (data: UserCreate, roleIds: string[]) => Promise<void>
}) {
  const [form, setForm] = useState({ username: '', email: '', full_name: '', department: '', password: '', is_superuser: false })
  const [selectedRoles, setSelectedRoles] = useState<Set<string>>(new Set())
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const toggleRole = (roleId: string) => {
    setSelectedRoles(prev => {
      const next = new Set(prev)
      if (next.has(roleId)) next.delete(roleId); else next.add(roleId)
      return next
    })
  }

  const handleSubmit = async () => {
    if (!form.username || !form.email || !form.full_name || !form.password) {
      setError('Please fill in all required fields.')
      return
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters.')
      return
    }
    setSaving(true)
    setError('')
    try {
      await onCreate({
        username: form.username,
        email: form.email,
        full_name: form.full_name,
        department: form.department || undefined,
        password: form.password,
        is_superuser: form.is_superuser,
      }, [...selectedRoles])
      setForm({ username: '', email: '', full_name: '', department: '', password: '', is_superuser: false })
      setSelectedRoles(new Set())
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to create user.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={v => { if (!v) onClose() }}>
      <DialogContent aria-describedby="invite-user-desc">
        <DialogHeader>
          <DialogTitle>Invite User</DialogTitle>
          <DialogDescription id="invite-user-desc">Create a new platform user account</DialogDescription>
        </DialogHeader>
        <form onSubmit={e => { e.preventDefault(); handleSubmit() }}>
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Username *</Label>
                <Input className="h-8 text-xs mt-1" value={form.username} onChange={e => setForm(f => ({ ...f, username: e.target.value }))} />
              </div>
              <div>
                <Label className="text-xs">Email *</Label>
                <Input type="email" className="h-8 text-xs mt-1" value={form.email} onChange={e => setForm(f => ({ ...f, email: e.target.value }))} />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Full Name *</Label>
                <Input className="h-8 text-xs mt-1" value={form.full_name} onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))} />
              </div>
              <div>
                <Label className="text-xs">Department</Label>
                <Input className="h-8 text-xs mt-1" value={form.department} onChange={e => setForm(f => ({ ...f, department: e.target.value }))} />
              </div>
            </div>
            <div>
              <Label className="text-xs">Password *</Label>
              <Input type="password" className="h-8 text-xs mt-1" value={form.password} onChange={e => setForm(f => ({ ...f, password: e.target.value }))} />
            </div>
            <div className="flex items-center gap-2">
              <Switch checked={form.is_superuser} onCheckedChange={v => setForm(f => ({ ...f, is_superuser: v }))} />
              <Label className="text-xs">Superuser</Label>
            </div>
            {/* Role Selection */}
            {allRoles.length > 0 && (
              <div>
                <Label className="text-xs mb-1.5 block">Assign Roles</Label>
                <div className="space-y-1 max-h-[160px] overflow-y-auto rounded-lg border border-border p-2">
                  {allRoles.map(role => (
                    <label key={role.id} className="flex items-center gap-2 p-1.5 rounded hover:bg-muted/30 cursor-pointer">
                      <input
                        type="checkbox"
                        className="h-3.5 w-3.5 rounded border-primary accent-primary"
                        checked={selectedRoles.has(role.id)}
                        onChange={() => toggleRole(role.id)}
                      />
                      <span className="text-xs text-foreground">{role.role_name}</span>
                      {role.is_system_role && <Badge variant="secondary" className="text-[9px] px-1 py-0">System</Badge>}
                    </label>
                  ))}
                </div>
              </div>
            )}
            {error && <p className="text-xs text-destructive">{error}</p>}
          </div>
          <DialogFooter className="mt-4">
            <Button type="button" variant="outline" size="sm" onClick={onClose}>Cancel</Button>
            <Button type="submit" size="sm" disabled={saving}>
              {saving && <Loader2 className="w-3 h-3 mr-1 animate-spin" />} Create User
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}


// ═══════════════════════════════════════════════════════════
// Edit User Dialog
// ═══════════════════════════════════════════════════════════

function EditUserDialog({ user, allRoles, onClose, onSave }: {
  user: UserResponse | null
  allRoles: RoleResponse[]
  onClose: () => void
  onSave: (id: string, data: UserUpdate, roleIds: string[]) => Promise<void>
}) {
  const [form, setForm] = useState({ full_name: '', department: '', phone: '', location: '', timezone: '' })
  const [selectedRoles, setSelectedRoles] = useState<Set<string>>(new Set())
  const [rolesLoaded, setRolesLoaded] = useState(false)
  const [saving, setSaving] = useState(false)

  const toggleRole = (roleId: string) => {
    setSelectedRoles(prev => {
      const next = new Set(prev)
      if (next.has(roleId)) next.delete(roleId); else next.add(roleId)
      return next
    })
  }

  const handleOpen = (open: boolean) => {
    if (!open) { onClose(); setRolesLoaded(false) }
    if (open && user) {
      setForm({
        full_name: user.full_name || '',
        department: user.department || '',
        phone: user.phone || '',
        location: user.location || '',
        timezone: user.timezone || '',
      })
      // Load current role assignments
      setRolesLoaded(false)
      rolesApi.listAssignments({ user_id: user.id, page_size: 200 }).then(res => {
        setSelectedRoles(new Set(res.items.map(a => a.role_id)))
        setRolesLoaded(true)
      }).catch(() => { setSelectedRoles(new Set()); setRolesLoaded(true) })
    }
  }

  const currentId = user?.id

  const handleSubmit = async () => {
    if (!currentId) return
    setSaving(true)
    try {
      await onSave(currentId, {
        full_name: form.full_name || undefined,
        department: form.department || undefined,
        phone: form.phone || undefined,
        location: form.location || undefined,
        timezone: form.timezone || undefined,
      }, [...selectedRoles])
    } catch {}
    setSaving(false)
  }

  return (
    <Dialog open={!!user} onOpenChange={handleOpen}>
      <DialogContent aria-describedby="edit-user-desc">
        <DialogHeader>
          <DialogTitle>Edit User</DialogTitle>
          <DialogDescription id="edit-user-desc">Update user profile details and role assignments</DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div>
            <Label className="text-xs">Full Name</Label>
            <Input className="h-8 text-xs mt-1" value={form.full_name} onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Department</Label>
              <Input className="h-8 text-xs mt-1" value={form.department} onChange={e => setForm(f => ({ ...f, department: e.target.value }))} />
            </div>
            <div>
              <Label className="text-xs">Phone</Label>
              <Input className="h-8 text-xs mt-1" value={form.phone} onChange={e => setForm(f => ({ ...f, phone: e.target.value }))} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Location</Label>
              <Input className="h-8 text-xs mt-1" value={form.location} onChange={e => setForm(f => ({ ...f, location: e.target.value }))} />
            </div>
            <div>
              <Label className="text-xs">Timezone</Label>
              <Input className="h-8 text-xs mt-1" value={form.timezone} onChange={e => setForm(f => ({ ...f, timezone: e.target.value }))} />
            </div>
          </div>
          {/* Role Selection */}
          {allRoles.length > 0 && (
            <div>
              <Label className="text-xs mb-1.5 block">Roles</Label>
              {!rolesLoaded ? (
                <div className="flex items-center gap-2 py-3 text-muted-foreground">
                  <Loader2 className="w-3 h-3 animate-spin" /><span className="text-[11px]">Loading roles...</span>
                </div>
              ) : (
                <div className="space-y-1 max-h-[160px] overflow-y-auto rounded-lg border border-border p-2">
                  {allRoles.map(role => (
                    <label key={role.id} className="flex items-center gap-2 p-1.5 rounded hover:bg-muted/30 cursor-pointer">
                      <input
                        type="checkbox"
                        className="h-3.5 w-3.5 rounded border-primary accent-primary"
                        checked={selectedRoles.has(role.id)}
                        onChange={() => toggleRole(role.id)}
                      />
                      <span className="text-xs text-foreground">{role.role_name}</span>
                      {role.is_system_role && <Badge variant="secondary" className="text-[9px] px-1 py-0">System</Badge>}
                    </label>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button size="sm" onClick={handleSubmit} disabled={saving}>
            {saving && <Loader2 className="w-3 h-3 mr-1 animate-spin" />} Save Changes
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}


// ═══════════════════════════════════════════════════════════
// Change Password Dialog
// ═══════════════════════════════════════════════════════════

function ChangePasswordDialog({ user, onClose, onSave }: {
  user: UserResponse | null
  onClose: () => void
  onSave: (userId: string, currentPassword: string, newPassword: string) => Promise<void>
}) {
  const [form, setForm] = useState({ current: '', newPw: '', confirm: '' })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async () => {
    if (!user) return
    if (form.newPw.length < 8) { setError('New password must be at least 8 characters.'); return }
    if (form.newPw !== form.confirm) { setError('Passwords do not match.'); return }
    setSaving(true)
    setError('')
    try {
      await onSave(user.id, form.current, form.newPw)
      setForm({ current: '', newPw: '', confirm: '' })
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to change password.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Dialog open={!!user} onOpenChange={v => { if (!v) { onClose(); setForm({ current: '', newPw: '', confirm: '' }); setError('') } }}>
      <DialogContent aria-describedby="change-pw-desc">
        <DialogHeader>
          <DialogTitle>Change Password</DialogTitle>
          <DialogDescription id="change-pw-desc">Update password for {user?.full_name || user?.username}</DialogDescription>
        </DialogHeader>
        <form onSubmit={e => { e.preventDefault(); handleSubmit() }}>
          <div className="space-y-3">
            <div>
              <Label className="text-xs">Current Password</Label>
              <Input type="password" className="h-8 text-xs mt-1" value={form.current} onChange={e => setForm(f => ({ ...f, current: e.target.value }))} />
            </div>
            <div>
              <Label className="text-xs">New Password</Label>
              <Input type="password" className="h-8 text-xs mt-1" value={form.newPw} onChange={e => setForm(f => ({ ...f, newPw: e.target.value }))} />
            </div>
            <div>
              <Label className="text-xs">Confirm New Password</Label>
              <Input type="password" className="h-8 text-xs mt-1" value={form.confirm} onChange={e => setForm(f => ({ ...f, confirm: e.target.value }))} />
            </div>
            {error && <p className="text-xs text-destructive">{error}</p>}
          </div>
          <DialogFooter className="mt-4">
            <Button type="button" variant="outline" size="sm" onClick={onClose}>Cancel</Button>
            <Button type="submit" size="sm" disabled={saving}>
              {saving && <Loader2 className="w-3 h-3 mr-1 animate-spin" />} Change Password
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}


// ═══════════════════════════════════════════════════════════
// Create Role Dialog
// ═══════════════════════════════════════════════════════════

function CreateRoleDialog({ open, onClose, onCreate }: {
  open: boolean
  onClose: () => void
  onCreate: (data: RoleCreate) => Promise<void>
}) {
  const [form, setForm] = useState({ role_code: '', role_name: '', description: '', can_sign_off: false })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async () => {
    if (!form.role_code || !form.role_name) { setError('Role code and name are required.'); return }
    setSaving(true)
    setError('')
    try {
      await onCreate({
        role_code: form.role_code,
        role_name: form.role_name,
        description: form.description || undefined,
        can_sign_off: form.can_sign_off,
      })
      setForm({ role_code: '', role_name: '', description: '', can_sign_off: false })
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to create role.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={v => { if (!v) onClose() }}>
      <DialogContent aria-describedby="create-role-desc">
        <DialogHeader>
          <DialogTitle>Create Role</DialogTitle>
          <DialogDescription id="create-role-desc">Define a new platform role</DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-xs">Role Code *</Label>
              <Input className="h-8 text-xs mt-1" placeholder="e.g. DATA_LEAD" value={form.role_code} onChange={e => setForm(f => ({ ...f, role_code: e.target.value }))} />
            </div>
            <div>
              <Label className="text-xs">Role Name *</Label>
              <Input className="h-8 text-xs mt-1" value={form.role_name} onChange={e => setForm(f => ({ ...f, role_name: e.target.value }))} />
            </div>
          </div>
          <div>
            <Label className="text-xs">Description</Label>
            <Input className="h-8 text-xs mt-1" value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} />
          </div>
          <div className="flex items-center gap-2">
            <Switch checked={form.can_sign_off} onCheckedChange={v => setForm(f => ({ ...f, can_sign_off: v }))} />
            <Label className="text-xs">Can Sign Off</Label>
          </div>
          {error && <p className="text-xs text-destructive">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button size="sm" onClick={handleSubmit} disabled={saving}>
            {saving && <Loader2 className="w-3 h-3 mr-1 animate-spin" />} Create Role
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}


// ═══════════════════════════════════════════════════════════
// Manage Roles Dialog
// ═══════════════════════════════════════════════════════════

function ManageRolesDialog({ user, allRoles, onClose, onChanged }: {
  user: UserResponse | null
  allRoles: RoleResponse[]
  onClose: () => void
  onChanged: () => void
}) {
  const { toast } = useToast()
  const [assignments, setAssignments] = useState<RoleAssignmentResponse[]>([])
  const [loading, setLoading] = useState(false)
  const [busy, setBusy] = useState<string | null>(null)

  // Fetch current assignments when dialog opens
  const fetchAssignments = async (userId: string) => {
    setLoading(true)
    try {
      const res = await rolesApi.listAssignments({ user_id: userId, page_size: 200 })
      setAssignments(res.items)
    } catch {
      setAssignments([])
    } finally {
      setLoading(false)
    }
  }

  const handleOpenChange = (open: boolean) => {
    if (!open) onClose()
    if (open && user) fetchAssignments(user.id)
  }

  // On first open
  if (user && assignments.length === 0 && !loading && busy === null) {
    fetchAssignments(user.id)
  }

  const assignedRoleIds = new Set(assignments.map(a => a.role_id))

  const handleToggle = async (role: RoleResponse) => {
    if (!user) return
    setBusy(role.id)
    try {
      if (assignedRoleIds.has(role.id)) {
        // Revoke — find the assignment
        const assignment = assignments.find(a => a.role_id === role.id)
        if (assignment) {
          await rolesApi.revokeAssignment(assignment.id)
          toast({ title: 'Role Revoked', description: `${role.role_name} removed from ${user.full_name || user.username}.` })
        }
      } else {
        // Assign
        await rolesApi.assignRole({ user_id: user.id, role_id: role.id })
        toast({ title: 'Role Assigned', description: `${role.role_name} assigned to ${user.full_name || user.username}.` })
      }
      await fetchAssignments(user.id)
      onChanged()
    } catch (err: unknown) {
      toast({ title: 'Error', description: err instanceof Error ? err.message : 'Failed to update role.', variant: 'destructive' })
    } finally {
      setBusy(null)
    }
  }

  return (
    <Dialog open={!!user} onOpenChange={handleOpenChange}>
      <DialogContent aria-describedby="manage-roles-desc" className="max-w-md">
        <DialogHeader>
          <DialogTitle>Manage Roles</DialogTitle>
          <DialogDescription id="manage-roles-desc">
            Assign or revoke roles for {user?.full_name || user?.username}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-1 max-h-[400px] overflow-y-auto">
          {loading ? (
            <div className="flex items-center justify-center py-8 text-muted-foreground">
              <Loader2 className="w-4 h-4 animate-spin mr-2" />
              <span className="text-xs">Loading roles...</span>
            </div>
          ) : allRoles.length === 0 ? (
            <p className="text-xs text-muted-foreground text-center py-8">No roles available. Create a role first.</p>
          ) : (
            allRoles.map(role => {
              const isAssigned = assignedRoleIds.has(role.id)
              const isBusy = busy === role.id
              return (
                <div
                  key={role.id}
                  className={`flex items-center justify-between p-3 rounded-lg border transition-colors ${
                    isAssigned ? 'border-primary/30 bg-primary/5' : 'border-border hover:bg-muted/30'
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <Shield className={`w-4 h-4 flex-shrink-0 ${isAssigned ? 'text-primary' : 'text-muted-foreground'}`} />
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        <p className="text-xs font-medium text-foreground">{role.role_name}</p>
                        {role.is_system_role && <Badge variant="secondary" className="text-[9px] px-1 py-0">System</Badge>}
                        {role.can_sign_off && <Badge variant="outline" className="text-[9px] px-1 py-0">Sign-off</Badge>}
                      </div>
                      <p className="text-[11px] text-muted-foreground truncate">{role.description || role.role_code}</p>
                    </div>
                  </div>
                  <Button
                    variant={isAssigned ? 'destructive' : 'default'}
                    size="sm"
                    className="h-7 text-[11px] ml-3 flex-shrink-0"
                    disabled={isBusy}
                    onClick={() => handleToggle(role)}
                  >
                    {isBusy ? (
                      <Loader2 className="w-3 h-3 animate-spin" />
                    ) : isAssigned ? (
                      'Revoke'
                    ) : (
                      'Assign'
                    )}
                  </Button>
                </div>
              )
            })
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Done</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}


// ═══════════════════════════════════════════════════════════
// Delete Confirm Dialog
// ═══════════════════════════════════════════════════════════

function DeleteConfirmDialog({ target, onClose, onConfirm }: {
  target: { type: 'user' | 'role'; id: string; name: string } | null
  onClose: () => void
  onConfirm: () => Promise<void>
}) {
  const [deleting, setDeleting] = useState(false)

  const handleConfirm = async () => {
    setDeleting(true)
    try { await onConfirm() } catch {}
    setDeleting(false)
  }

  return (
    <Dialog open={!!target} onOpenChange={v => { if (!v) onClose() }}>
      <DialogContent aria-describedby="delete-confirm-desc">
        <DialogHeader>
          <DialogTitle>Delete {target?.type === 'user' ? 'User' : 'Role'}</DialogTitle>
          <DialogDescription id="delete-confirm-desc">
            Are you sure you want to delete <strong>{target?.name}</strong>? This action cannot be undone.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button variant="destructive" size="sm" onClick={handleConfirm} disabled={deleting}>
            {deleting && <Loader2 className="w-3 h-3 mr-1 animate-spin" />} Delete
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
