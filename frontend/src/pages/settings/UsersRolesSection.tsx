// ═══════════════════════════════════════════════════════════════
// DataForgeAI — Users & Roles Section (Settings Sub-Component)
// Tabs: Users · Roles · User-Role Matrix
// Extracted from SettingsPage for modular settings architecture
// ═══════════════════════════════════════════════════════════════

import { useState, useEffect, useMemo, useCallback } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { Checkbox } from '@/components/ui/checkbox'
import { Textarea } from '@/components/ui/textarea'
import { Separator } from '@/components/ui/separator'
import { Tooltip, TooltipContent, TooltipTrigger, TooltipProvider } from '@/components/ui/tooltip'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from '@/components/ui/sheet'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Plus, Search, Users, Shield, MoreVertical, Clock,
  UserPlus, Edit2, Trash2, CheckCircle2, XCircle, Key,
  AlertTriangle, Activity, Eye, ChevronLeft, ChevronRight,
  ShieldCheck, Grid3X3, RefreshCw, Lock,
  Stamp, UserCheck, UserX, Crown, Filter
} from 'lucide-react'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useAuth } from '../../contexts/AuthContext'
import { useUsers } from '../../hooks/useUsers'
import { useRoles } from '../../hooks/useRoles'
import { usersApi, rolesApi, ApiError } from '../../lib/api'
import type {
  UserResponse, UserCreate, UserUpdate, UserWithRoles,
  RoleResponse, RoleCreate, RoleUpdate,
  RoleAssignmentResponse,
} from '../../lib/types'


// ═══════════════════════════════════════════════════════════════
// Utility Helpers
// ═══════════════════════════════════════════════════════════════

function timeAgo(dateStr: string | null | undefined): string {
  if (!dateStr) return 'Never'
  const d = new Date(dateStr)
  const now = new Date()
  const diff = Math.floor((now.getTime() - d.getTime()) / 1000)
  if (diff < 60) return 'Just now'
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`
  return d.toLocaleDateString()
}

function initials(name: string): string {
  return name.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase()
}

const AVATAR_GRADIENTS = [
  'from-blue-500 to-cyan-500',
  'from-violet-500 to-purple-500',
  'from-amber-500 to-orange-500',
  'from-emerald-500 to-teal-500',
  'from-rose-500 to-pink-500',
  'from-indigo-500 to-blue-500',
  'from-sky-500 to-blue-500',
  'from-lime-500 to-green-500',
]

function avatarGradient(id: string): string {
  let hash = 0
  for (let i = 0; i < id.length; i++) hash = ((hash << 5) - hash) + id.charCodeAt(i)
  return AVATAR_GRADIENTS[Math.abs(hash) % AVATAR_GRADIENTS.length]
}

const PERMISSION_RESOURCES = [
  'projects', 'waves', 'files', 'datasets', 'mappings', 'rules',
  'governance', 'reports', 'users', 'roles', 'system', 'oracle',
]
const PERMISSION_ACTIONS = ['read', 'create', 'update', 'delete', 'execute', 'approve', 'export']

const SIGN_OFF_SCOPES = [
  { value: 'project_governance', label: 'Project Governance' },
  { value: 'dcv_cycles', label: 'DCV Cycles' },
  { value: 'domain', label: 'Domain' },
  { value: 'technical', label: 'Technical' },
  { value: 'environment', label: 'Environment' },
  { value: 'test_readiness', label: 'Test Readiness' },
  { value: 'volume_acceptance', label: 'Volume Acceptance' },
  { value: 'cutover', label: 'Cutover' },
  { value: 'financial', label: 'Financial' },
  { value: 'hypercare_exit', label: 'Hypercare Exit' },
]


// ═══════════════════════════════════════════════════════════════
// Stat Card Component
// ═══════════════════════════════════════════════════════════════

function StatCard({ label, value, icon: Icon, color }: {
  label: string; value: number | string; icon: React.ElementType; color: string
}) {
  return (
    <div className="flex items-center gap-3 bg-muted/30 rounded-xl px-4 py-3 border border-border/50">
      <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${color}`}>
        <Icon className="w-4 h-4" />
      </div>
      <div>
        <p className="text-lg font-bold text-foreground leading-none">{value}</p>
        <p className="text-[11px] text-muted-foreground mt-0.5">{label}</p>
      </div>
    </div>
  )
}


// ═══════════════════════════════════════════════════════════════
// Create / Edit User Dialog
// ═══════════════════════════════════════════════════════════════

function UserFormDialog({ open, onOpenChange, user, roles, onSave }: {
  open: boolean
  onOpenChange: (o: boolean) => void
  user: UserResponse | null  // null = create mode
  roles: RoleResponse[]
  onSave: () => void
}) {
  const isEdit = !!user
  const [form, setForm] = useState({
    username: '', email: '', full_name: '', password: '',
    department: '', phone: '', location: '', timezone: 'UTC',
    is_active: true,
  })
  const [selectedRoleIds, setSelectedRoleIds] = useState<string[]>([])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [loadingRoles, setLoadingRoles] = useState(false)

  // Load form state and current role assignments on open
  useEffect(() => {
    if (!open) return
    if (user) {
      setForm({
        username: user.username,
        email: user.email,
        full_name: user.full_name,
        password: '',
        department: user.department || '',
        phone: user.phone || '',
        location: user.location || '',
        timezone: user.timezone || 'UTC',
        is_active: user.is_active,
      })
      // Fetch current role assignments for this user
      setLoadingRoles(true)
      usersApi.profile(user.id)
        .then((profile: UserWithRoles) => {
          setSelectedRoleIds(profile.roles?.map(r => r.id) || [])
        })
        .catch(() => setSelectedRoleIds([]))
        .finally(() => setLoadingRoles(false))
    } else {
      setForm({
        username: '', email: '', full_name: '', password: '',
        department: '', phone: '', location: '', timezone: 'UTC',
        is_active: true,
      })
      setSelectedRoleIds([])
    }
    setError('')
  }, [user, open])

  const toggleRole = (roleId: string) => {
    setSelectedRoleIds(prev =>
      prev.includes(roleId) ? prev.filter(id => id !== roleId) : [...prev, roleId]
    )
  }

  const handleSave = async () => {
    setError('')
    if (!form.username.trim() || form.username.length < 3) { setError('Username must be at least 3 characters'); return }
    if (!form.email.trim() || !form.email.includes('@')) { setError('Valid email is required'); return }
    if (!form.full_name.trim()) { setError('Full name is required'); return }
    if (!isEdit && (!form.password || form.password.length < 8)) { setError('Password must be at least 8 characters'); return }

    setSaving(true)
    try {
      let userId: string

      if (isEdit) {
        // Send ALL editable fields including email
        const updated = await usersApi.update(user!.id, {
          email: form.email,
          full_name: form.full_name,
          department: form.department || null,
          phone: form.phone || null,
          location: form.location || null,
          timezone: form.timezone || null,
          is_active: form.is_active,
        } as UserUpdate)
        userId = updated.id
      } else {
        const created = await usersApi.create({
          username: form.username,
          email: form.email,
          full_name: form.full_name,
          password: form.password,
          department: form.department || undefined,
          phone: form.phone || undefined,
          location: form.location || undefined,
          timezone: form.timezone,
          is_active: form.is_active,
        } as UserCreate)
        userId = created.id
      }

      // ── Sync role assignments ────────────────────────
      if (isEdit) {
        // Get current assignments to diff
        const profile = await usersApi.profile(userId)
        const currentRoleIds = profile.roles?.map(r => r.id) || []
        const currentAssignments = profile.active_roles || []

        // Roles to add (in selected but not currently assigned)
        const toAdd = selectedRoleIds.filter(rid => !currentRoleIds.includes(rid))
        // Roles to remove (currently assigned but not in selected)
        const toRemove = currentAssignments.filter(ar => !selectedRoleIds.includes(ar.role_id))

        // Assign new roles
        for (const roleId of toAdd) {
          try {
            await rolesApi.assignRole({ user_id: userId, role_id: roleId })
          } catch { /* skip if already assigned */ }
        }
        // Revoke removed roles
        for (const ar of toRemove) {
          try {
            await rolesApi.revokeAssignment(ar.id)
          } catch { /* skip if already revoked */ }
        }
      } else {
        // New user — assign all selected roles
        for (const roleId of selectedRoleIds) {
          try {
            await rolesApi.assignRole({ user_id: userId, role_id: roleId })
          } catch { /* skip duplicates */ }
        }
      }

      onSave()
      onOpenChange(false)
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : 'Failed to save user')
    } finally {
      setSaving(false)
    }
  }

  const activeRoles = roles.filter(r => r.is_active)

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-xl bg-card border-border max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="text-base">{isEdit ? 'Edit User' : 'Create New User'}</DialogTitle>
          <DialogDescription className="text-xs">
            {isEdit ? 'Update user details and role assignments.' : 'Fill in the details and assign roles to create a new user.'}
          </DialogDescription>
        </DialogHeader>

        <div className="grid gap-4 py-2">
          {/* ── Identity ───────────────────────────────── */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label className="text-xs">Username *</Label>
              <Input value={form.username} disabled={isEdit}
                onChange={e => setForm(f => ({ ...f, username: e.target.value }))}
                placeholder="e.g. jsmith" className={`h-9 text-sm ${isEdit ? 'opacity-60' : ''}`} />
              {isEdit && <p className="text-[10px] text-muted-foreground">Username cannot be changed</p>}
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Email *</Label>
              <Input type="email" value={form.email}
                onChange={e => setForm(f => ({ ...f, email: e.target.value }))}
                placeholder="user@company.com" className="h-9 text-sm" />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label className="text-xs">Full Name *</Label>
              <Input value={form.full_name}
                onChange={e => setForm(f => ({ ...f, full_name: e.target.value }))}
                placeholder="John Smith" className="h-9 text-sm" />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Timezone</Label>
              <Select value={form.timezone} onValueChange={v => setForm(f => ({ ...f, timezone: v }))}>
                <SelectTrigger className="h-9 text-sm">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {['UTC', 'US/Eastern', 'US/Central', 'US/Mountain', 'US/Pacific', 'Europe/London', 'Europe/Paris', 'Asia/Kolkata', 'Asia/Tokyo', 'Australia/Sydney'].map(tz => (
                    <SelectItem key={tz} value={tz} className="text-xs">{tz}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {!isEdit && (
            <div className="space-y-1.5">
              <Label className="text-xs">Password *</Label>
              <Input type="password" value={form.password}
                onChange={e => setForm(f => ({ ...f, password: e.target.value }))}
                placeholder="Min 8 characters" className="h-9 text-sm" />
            </div>
          )}

          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1.5">
              <Label className="text-xs">Department</Label>
              <Input value={form.department}
                onChange={e => setForm(f => ({ ...f, department: e.target.value }))}
                placeholder="Technology" className="h-9 text-sm" />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Phone</Label>
              <Input value={form.phone}
                onChange={e => setForm(f => ({ ...f, phone: e.target.value }))}
                placeholder="+1 555-0100" className="h-9 text-sm" />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Location</Label>
              <Input value={form.location}
                onChange={e => setForm(f => ({ ...f, location: e.target.value }))}
                placeholder="New York, NY" className="h-9 text-sm" />
            </div>
          </div>

          <div className="flex items-center gap-3 pt-1">
            <Switch checked={form.is_active} onCheckedChange={v => setForm(f => ({ ...f, is_active: v }))} />
            <Label className="text-xs">Account Active</Label>
          </div>

          <Separator />

          {/* ── Role Assignment ─────────────────────────── */}
          <div>
            <h4 className="text-xs font-semibold text-foreground mb-2.5 flex items-center gap-2">
              <Shield className="w-3.5 h-3.5 text-primary" />
              Assign Roles
              <span className="text-[10px] font-normal text-muted-foreground ml-1">
                ({selectedRoleIds.length} selected)
              </span>
            </h4>

            {loadingRoles ? (
              <div className="flex items-center gap-2 py-3 text-xs text-muted-foreground">
                <RefreshCw className="w-3.5 h-3.5 animate-spin" /> Loading current roles...
              </div>
            ) : activeRoles.length === 0 ? (
              <p className="text-xs text-muted-foreground italic py-2">No roles available. Create roles first.</p>
            ) : (
              <div className="grid grid-cols-2 gap-1.5 max-h-[180px] overflow-y-auto rounded-lg border border-border p-2.5 bg-muted/20">
                {activeRoles.map(role => {
                  const isChecked = selectedRoleIds.includes(role.id)
                  return (
                    <label
                      key={role.id}
                      className={`flex items-center gap-2.5 rounded-md px-2.5 py-2 cursor-pointer transition-colors ${
                        isChecked
                          ? 'bg-primary/10 border border-primary/20'
                          : 'hover:bg-muted/40 border border-transparent'
                      }`}
                    >
                      <Checkbox
                        checked={isChecked}
                        onCheckedChange={() => toggleRole(role.id)}
                        className="h-3.5 w-3.5"
                      />
                      <div className="min-w-0 flex-1">
                        <p className={`text-xs font-medium leading-tight ${isChecked ? 'text-primary' : 'text-foreground'}`}>
                          {role.role_name}
                        </p>
                        <p className="text-[10px] text-muted-foreground font-mono">{role.role_code}</p>
                      </div>
                      {role.is_system_role && (
                        <Lock className="w-3 h-3 text-amber-500/60 flex-shrink-0" />
                      )}
                      {role.can_sign_off && (
                        <Stamp className="w-3 h-3 text-emerald-500/60 flex-shrink-0" />
                      )}
                    </label>
                  )
                })}
              </div>
            )}
          </div>
        </div>

        {error && (
          <div className="flex items-center gap-2 text-xs text-destructive bg-destructive/10 border border-destructive/20 rounded-lg px-3 py-2">
            <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={saving}>
            {saving ? <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1.5" /> : null}
            {isEdit ? 'Save Changes' : 'Create User'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}


// ═══════════════════════════════════════════════════════════════
// Change Password Dialog
// ═══════════════════════════════════════════════════════════════

function PasswordDialog({ open, onOpenChange, userId, isSelf }: {
  open: boolean; onOpenChange: (o: boolean) => void; userId: string; isSelf: boolean
}) {
  const [current, setCurrent] = useState('')
  const [newPwd, setNewPwd] = useState('')
  const [confirm, setConfirm] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { setCurrent(''); setNewPwd(''); setConfirm(''); setError('') }, [open])

  const handleSave = async () => {
    if (isSelf && !current) { setError('Current password is required'); return }
    if (newPwd.length < 8) { setError('New password must be at least 8 characters'); return }
    if (newPwd !== confirm) { setError('Passwords do not match'); return }
    setSaving(true)
    try {
      await usersApi.changePassword(userId, { current_password: current, new_password: newPwd })
      onOpenChange(false)
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : 'Failed to change password')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-sm bg-card border-border">
        <DialogHeader>
          <DialogTitle className="text-base">Change Password</DialogTitle>
        </DialogHeader>
        <div className="grid gap-3 py-2">
          {isSelf && (
            <div className="space-y-1.5">
              <Label className="text-xs">Current Password</Label>
              <Input type="password" value={current} onChange={e => setCurrent(e.target.value)} className="h-9 text-sm" />
            </div>
          )}
          <div className="space-y-1.5">
            <Label className="text-xs">New Password</Label>
            <Input type="password" value={newPwd} onChange={e => setNewPwd(e.target.value)} className="h-9 text-sm" placeholder="Min 8 characters" />
          </div>
          <div className="space-y-1.5">
            <Label className="text-xs">Confirm Password</Label>
            <Input type="password" value={confirm} onChange={e => setConfirm(e.target.value)} className="h-9 text-sm" />
          </div>
        </div>
        {error && (
          <div className="text-xs text-destructive bg-destructive/10 rounded-lg px-3 py-2">{error}</div>
        )}
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={saving}>
            {saving && <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1.5" />}
            Update Password
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}


// ═══════════════════════════════════════════════════════════════
// User Detail Sheet (Side Panel)
// ═══════════════════════════════════════════════════════════════

function UserDetailSheet({ open, onOpenChange, userId }: {
  open: boolean; onOpenChange: (o: boolean) => void; userId: string | null
}) {
  const [profile, setProfile] = useState<UserWithRoles | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (userId && open) {
      setLoading(true)
      usersApi.profile(userId)
        .then(p => setProfile(p))
        .catch(() => {})
        .finally(() => setLoading(false))
    }
  }, [userId, open])

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-[480px] sm:max-w-[480px] bg-card border-border p-0">
        <SheetHeader className="px-6 pt-6 pb-4 border-b border-border">
          <SheetTitle className="text-base">User Profile</SheetTitle>
          <SheetDescription className="text-xs">View user details and assigned roles</SheetDescription>
        </SheetHeader>

        <ScrollArea className="h-[calc(100vh-100px)]">
          {loading ? (
            <div className="flex items-center justify-center h-48">
              <RefreshCw className="w-5 h-5 animate-spin text-muted-foreground" />
            </div>
          ) : profile ? (
            <div className="p-6 space-y-6">
              {/* Header */}
              <div className="flex items-center gap-4">
                <div className={`w-14 h-14 rounded-full bg-gradient-to-br ${avatarGradient(profile.id)} flex items-center justify-center text-white text-lg font-bold`}>
                  {initials(profile.full_name)}
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-foreground">{profile.full_name}</h3>
                  <p className="text-xs text-muted-foreground">@{profile.username}</p>
                  <p className="text-xs text-muted-foreground">{profile.email}</p>
                </div>
                <div className="ml-auto">
                  <Badge variant={profile.is_active ? 'default' : 'secondary'} className="text-[10px]">
                    {profile.is_active ? 'Active' : 'Inactive'}
                  </Badge>
                </div>
              </div>

              {/* Info Grid */}
              <div className="grid grid-cols-2 gap-3">
                {[
                  { label: 'Department', value: profile.department || '—' },
                  { label: 'Location', value: profile.location || '—' },
                  { label: 'Phone', value: profile.phone || '—' },
                  { label: 'Timezone', value: profile.timezone || 'UTC' },
                  { label: 'Created', value: new Date(profile.created_at).toLocaleDateString() },
                  { label: 'Superuser', value: profile.is_superuser ? 'Yes' : 'No' },
                ].map(item => (
                  <div key={item.label} className="bg-muted/30 rounded-lg px-3 py-2">
                    <p className="text-[10px] text-muted-foreground uppercase tracking-wider">{item.label}</p>
                    <p className="text-xs font-medium text-foreground mt-0.5">{item.value}</p>
                  </div>
                ))}
              </div>

              <Separator />

              {/* Assigned Roles (Read-Only) */}
              <div>
                <h4 className="text-xs font-semibold text-foreground mb-3 flex items-center gap-2">
                  <Shield className="w-3.5 h-3.5 text-primary" />
                  Assigned Roles ({profile.roles?.length || 0})
                  <span className="text-[10px] font-normal text-muted-foreground ml-auto">Manage via Edit User</span>
                </h4>
                <div className="space-y-2">
                  {profile.active_roles?.map(ar => {
                    const role = profile.roles?.find(r => r.id === ar.role_id) || ar.role
                    return (
                      <div key={ar.id} className="flex items-center bg-muted/30 rounded-lg px-3 py-2.5">
                        <div className="flex items-center gap-2.5">
                          <ShieldCheck className="w-4 h-4 text-primary/70" />
                          <div>
                            <p className="text-xs font-medium text-foreground">{role?.role_name || 'Unknown'}</p>
                            <p className="text-[10px] text-muted-foreground">{role?.role_code} · Since {new Date(ar.assigned_at).toLocaleDateString()}</p>
                          </div>
                          {ar.is_primary && <Badge variant="outline" className="text-[9px] h-4">Primary</Badge>}
                        </div>
                      </div>
                    )
                  })}
                  {(!profile.active_roles || profile.active_roles.length === 0) && (
                    <p className="text-xs text-muted-foreground italic py-2">No roles assigned</p>
                  )}
                </div>
              </div>

              <Separator />

              {/* Permissions Summary */}
              <div>
                <h4 className="text-xs font-semibold text-foreground mb-3 flex items-center gap-2">
                  <Key className="w-3.5 h-3.5 text-amber-500" />
                  Effective Permissions
                </h4>
                {profile.is_superuser ? (
                  <div className="bg-amber-500/10 border border-amber-500/20 rounded-lg px-3 py-2 text-xs text-amber-400 flex items-center gap-2">
                    <Crown className="w-3.5 h-3.5" /> Superuser — Full system access
                  </div>
                ) : (
                  <div className="space-y-1.5">
                    {Object.entries(profile.all_permissions || {}).map(([resource, actions]) => (
                      <div key={resource} className="flex items-start gap-2 bg-muted/20 rounded px-2.5 py-1.5">
                        <span className="text-[10px] font-semibold text-primary uppercase tracking-wider min-w-[70px]">{resource}</span>
                        <div className="flex flex-wrap gap-1">
                          {(actions as string[]).map(a => (
                            <span key={a} className="text-[10px] px-1.5 py-0.5 rounded bg-primary/10 text-primary/80">{a}</span>
                          ))}
                        </div>
                      </div>
                    ))}
                    {Object.keys(profile.all_permissions || {}).length === 0 && (
                      <p className="text-xs text-muted-foreground italic">No permissions granted</p>
                    )}
                  </div>
                )}
              </div>
            </div>
          ) : null}
        </ScrollArea>
      </SheetContent>
    </Sheet>
  )
}


// ═══════════════════════════════════════════════════════════════
// Users Tab
// ═══════════════════════════════════════════════════════════════

function UsersTab({ roles }: { roles: RoleResponse[] }) {
  const { user: currentUser } = useAuth()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const { users, total, pages, loading, stats, fetchUsers, fetchStats } = useUsers({ page, pageSize: 15, search: debouncedSearch })

  const [createOpen, setCreateOpen] = useState(false)
  const [editUser, setEditUser] = useState<UserResponse | null>(null)
  const [pwdUser, setPwdUser] = useState<{ id: string; isSelf: boolean } | null>(null)
  const [detailUserId, setDetailUserId] = useState<string | null>(null)
  const [deleteConfirm, setDeleteConfirm] = useState<UserResponse | null>(null)
  const [statusFilter, setStatusFilter] = useState<string>('all')

  // Debounce search
  useEffect(() => {
    const timer = setTimeout(() => { setDebouncedSearch(search); setPage(1) }, 300)
    return () => clearTimeout(timer)
  }, [search])

  const refreshAll = () => { fetchUsers(); fetchStats() }

  const handleToggleActive = async (user: UserResponse) => {
    // Prevent self-deactivation
    if (user.id === currentUser?.id && user.is_active) return
    try {
      if (user.is_active) await usersApi.deactivate(user.id)
      else await usersApi.activate(user.id)
      refreshAll()
    } catch {}
  }

  const handleDelete = async () => {
    if (!deleteConfirm) return
    try {
      await usersApi.delete(deleteConfirm.id)
      refreshAll()
    } catch {}
    setDeleteConfirm(null)
  }

  const filteredUsers = useMemo(() => {
    if (statusFilter === 'all') return users
    if (statusFilter === 'active') return users.filter(u => u.is_active)
    return users.filter(u => !u.is_active)
  }, [users, statusFilter])

  return (
    <div className="space-y-4">
      {/* Stats Row */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
          <StatCard label="Total Users" value={stats.total_users} icon={Users} color="bg-blue-500/15 text-blue-400" />
          <StatCard label="Active" value={stats.active_users} icon={UserCheck} color="bg-emerald-500/15 text-emerald-400" />
          <StatCard label="Inactive" value={stats.inactive_users} icon={UserX} color="bg-zinc-500/15 text-zinc-400" />
          <StatCard label="Superusers" value={stats.superusers} icon={Crown} color="bg-amber-500/15 text-amber-400" />
          <StatCard label="With Roles" value={stats.users_with_roles} icon={ShieldCheck} color="bg-violet-500/15 text-violet-400" />
          <StatCard label="Recent Logins" value={stats.recent_logins} icon={Activity} color="bg-cyan-500/15 text-cyan-400" />
        </div>
      )}

      {/* Toolbar */}
      <Card className="bg-card border-border">
        <CardContent className="p-3">
          <div className="flex items-center gap-3">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
              <Input placeholder="Search by name, email, username..." value={search}
                onChange={e => setSearch(e.target.value)} className="h-8 pl-8 text-xs" />
            </div>
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="h-8 w-32 text-xs">
                <Filter className="w-3 h-3 mr-1.5" />
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all" className="text-xs">All Status</SelectItem>
                <SelectItem value="active" className="text-xs">Active</SelectItem>
                <SelectItem value="inactive" className="text-xs">Inactive</SelectItem>
              </SelectContent>
            </Select>
            <div className="ml-auto flex items-center gap-2">
              <Button variant="outline" size="sm" className="h-8 text-xs gap-1.5" onClick={refreshAll}>
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
              </Button>
              <Button size="sm" className="h-8 text-xs gap-1.5" onClick={() => setCreateOpen(true)}>
                <UserPlus className="w-3.5 h-3.5" /> New User
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Users Table */}
      <Card className="bg-card border-border overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                {['User', 'Roles', 'Department', 'Location', 'Last Login', 'Status', ''].map(h => (
                  <th key={h} className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-2.5 text-left whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loading && filteredUsers.length === 0 ? (
                <tr><td colSpan={7} className="text-center py-12 text-xs text-muted-foreground">
                  <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-muted-foreground/50" />Loading users...
                </td></tr>
              ) : filteredUsers.length === 0 ? (
                <tr><td colSpan={7} className="text-center py-12 text-xs text-muted-foreground">No users found</td></tr>
              ) : filteredUsers.map(u => (
                <tr key={u.id} className="border-b border-border/40 hover:bg-muted/20 transition-colors group">
                  <td className="px-4 py-2.5">
                    <button className="flex items-center gap-3 text-left" onClick={() => setDetailUserId(u.id)}>
                      <div className={`w-8 h-8 rounded-full bg-gradient-to-br ${avatarGradient(u.id)} flex items-center justify-center text-white text-[11px] font-bold flex-shrink-0`}>
                        {initials(u.full_name)}
                      </div>
                      <div>
                        <p className="text-xs font-medium text-foreground group-hover:text-primary transition-colors">{u.full_name}</p>
                        <p className="text-[11px] text-muted-foreground">@{u.username} · {u.email}</p>
                      </div>
                    </button>
                  </td>
                  <td className="px-4 py-2.5">
                    {/* Roles will show after profile fetch - show placeholder from list */}
                    <span className="text-[10px] text-muted-foreground italic">—</span>
                  </td>
                  <td className="px-4 py-2.5 text-xs text-muted-foreground">{u.department || '—'}</td>
                  <td className="px-4 py-2.5 text-xs text-muted-foreground">{u.location || '—'}</td>
                  <td className="px-4 py-2.5">
                    <div className="flex items-center gap-1 text-xs text-muted-foreground">
                      <Clock className="w-3 h-3" />
                      {timeAgo((u as any).last_login_at)}
                    </div>
                  </td>
                  <td className="px-4 py-2.5">
                    <TooltipProvider>
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <button onClick={() => handleToggleActive(u)}
                            disabled={u.id === currentUser?.id && u.is_active}>
                            <span className={`inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full transition-colors ${
                              u.id === currentUser?.id && u.is_active
                                ? 'bg-emerald-500/15 text-emerald-400 cursor-not-allowed opacity-70'
                                : u.is_active
                                  ? 'bg-emerald-500/15 text-emerald-400 hover:bg-emerald-500/25 cursor-pointer'
                                  : 'bg-zinc-500/15 text-zinc-400 hover:bg-zinc-500/25 cursor-pointer'
                            }`}>
                              {u.is_active ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />}
                              {u.is_active ? 'Active' : 'Inactive'}
                            </span>
                          </button>
                        </TooltipTrigger>
                        <TooltipContent className="text-xs">
                          {u.id === currentUser?.id && u.is_active
                            ? 'Cannot deactivate your own account'
                            : `Click to ${u.is_active ? 'deactivate' : 'activate'}`}
                        </TooltipContent>
                      </Tooltip>
                    </TooltipProvider>
                  </td>
                  <td className="px-4 py-2.5">
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" className="h-7 w-7"><MoreVertical className="w-3.5 h-3.5" /></Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end" className="w-44">
                        <DropdownMenuItem className="text-xs gap-2" onClick={() => setDetailUserId(u.id)}>
                          <Eye className="w-3.5 h-3.5" /> View Profile
                        </DropdownMenuItem>
                        <DropdownMenuItem className="text-xs gap-2" onClick={() => setEditUser(u)}>
                          <Edit2 className="w-3.5 h-3.5" /> Edit User
                        </DropdownMenuItem>
                        <DropdownMenuItem className="text-xs gap-2"
                          onClick={() => setPwdUser({ id: u.id, isSelf: u.id === currentUser?.id })}>
                          <Key className="w-3.5 h-3.5" /> Change Password
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        {u.id !== currentUser?.id && (
                          <DropdownMenuItem className="text-xs gap-2" onClick={() => handleToggleActive(u)}>
                            {u.is_active ? <UserX className="w-3.5 h-3.5" /> : <UserCheck className="w-3.5 h-3.5" />}
                            {u.is_active ? 'Deactivate' : 'Activate'}
                          </DropdownMenuItem>
                        )}
                        {u.id !== currentUser?.id && (
                          <DropdownMenuItem className="text-xs gap-2 text-destructive" onClick={() => setDeleteConfirm(u)}>
                            <Trash2 className="w-3.5 h-3.5" /> Delete User
                          </DropdownMenuItem>
                        )}
                        {u.id === currentUser?.id && (
                          <DropdownMenuItem className="text-xs gap-2 text-muted-foreground" disabled>
                            <Lock className="w-3.5 h-3.5" /> Cannot modify own account
                          </DropdownMenuItem>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-border">
            <p className="text-[11px] text-muted-foreground">
              Showing {((page - 1) * 15) + 1}–{Math.min(page * 15, total)} of {total}
            </p>
            <div className="flex items-center gap-1">
              <Button variant="outline" size="icon" className="h-7 w-7" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>
                <ChevronLeft className="w-3.5 h-3.5" />
              </Button>
              {Array.from({ length: Math.min(pages, 5) }, (_, i) => i + 1).map((p) => (
                <Button key={p} variant={page === p ? 'default' : 'outline'} size="icon" className="h-7 w-7 text-xs"
                  onClick={() => setPage(p)}>{p}</Button>
              ))}
              <Button variant="outline" size="icon" className="h-7 w-7" disabled={page >= pages} onClick={() => setPage(p => p + 1)}>
                <ChevronRight className="w-3.5 h-3.5" />
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Dialogs */}
      <UserFormDialog open={createOpen} onOpenChange={setCreateOpen} user={null} roles={roles} onSave={refreshAll} />
      <UserFormDialog open={!!editUser} onOpenChange={o => !o && setEditUser(null)} user={editUser} roles={roles} onSave={refreshAll} />
      {pwdUser && <PasswordDialog open={!!pwdUser} onOpenChange={o => !o && setPwdUser(null)} userId={pwdUser.id} isSelf={pwdUser.isSelf} />}
      <UserDetailSheet open={!!detailUserId} onOpenChange={o => !o && setDetailUserId(null)} userId={detailUserId} />

      {/* Delete Confirmation */}
      <Dialog open={!!deleteConfirm} onOpenChange={o => !o && setDeleteConfirm(null)}>
        <DialogContent className="sm:max-w-sm bg-card border-border">
          <DialogHeader>
            <DialogTitle className="text-base flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-destructive" /> Delete User
            </DialogTitle>
            <DialogDescription className="text-xs">
              This will deactivate <strong>{deleteConfirm?.full_name}</strong> (@{deleteConfirm?.username}).
              This action can be reversed by reactivating the account.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setDeleteConfirm(null)}>Cancel</Button>
            <Button variant="destructive" size="sm" onClick={handleDelete}>Delete User</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}


// ═══════════════════════════════════════════════════════════════
// Create / Edit Role Dialog
// ═══════════════════════════════════════════════════════════════

function RoleFormDialog({ open, onOpenChange, role, onSave }: {
  open: boolean
  onOpenChange: (o: boolean) => void
  role: RoleResponse | null
  onSave: () => void
}) {
  const isEdit = !!role
  const [form, setForm] = useState({
    role_code: '', role_name: '', description: '',
    can_sign_off: false, sign_off_scopes: [] as string[],
    is_active: true, parent_role_id: '',
  })
  const [permissions, setPermissions] = useState<Record<string, string[]>>({})
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (role) {
      setForm({
        role_code: role.role_code,
        role_name: role.role_name,
        description: role.description || '',
        can_sign_off: role.can_sign_off,
        sign_off_scopes: role.sign_off_scopes || [],
        is_active: role.is_active,
        parent_role_id: '',
      })
      setPermissions(role.permissions || {})
    } else {
      setForm({
        role_code: '', role_name: '', description: '',
        can_sign_off: false, sign_off_scopes: [],
        is_active: true, parent_role_id: '',
      })
      setPermissions({})
    }
    setError('')
  }, [role, open])

  const togglePermission = (resource: string, action: string) => {
    setPermissions(prev => {
      const current = prev[resource] || []
      if (current.includes(action)) {
        const updated = current.filter(a => a !== action)
        if (updated.length === 0) {
          const { [resource]: _, ...rest } = prev
          return rest
        }
        return { ...prev, [resource]: updated }
      }
      return { ...prev, [resource]: [...current, action] }
    })
  }

  const toggleResourceAll = (resource: string) => {
    const current = permissions[resource] || []
    if (current.length === PERMISSION_ACTIONS.length) {
      const { [resource]: _, ...rest } = permissions
      setPermissions(rest)
    } else {
      setPermissions({ ...permissions, [resource]: [...PERMISSION_ACTIONS] })
    }
  }

  const toggleScope = (scope: string) => {
    setForm(f => ({
      ...f,
      sign_off_scopes: f.sign_off_scopes.includes(scope)
        ? f.sign_off_scopes.filter(s => s !== scope)
        : [...f.sign_off_scopes, scope],
    }))
  }

  const handleSave = async () => {
    setError('')
    if (!form.role_code.trim() || form.role_code.length < 2) { setError('Role code must be at least 2 characters'); return }
    if (!form.role_name.trim()) { setError('Role name is required'); return }

    setSaving(true)
    try {
      if (isEdit) {
        await rolesApi.update(role!.id, {
          role_name: form.role_name,
          description: form.description || null,
          permissions,
          can_sign_off: form.can_sign_off,
          sign_off_scopes: form.can_sign_off ? form.sign_off_scopes : [],
          is_active: form.is_active,
        } as RoleUpdate)
      } else {
        await rolesApi.create({
          role_code: form.role_code.toUpperCase(),
          role_name: form.role_name,
          description: form.description || undefined,
          permissions,
          can_sign_off: form.can_sign_off,
          sign_off_scopes: form.can_sign_off ? form.sign_off_scopes : undefined,
          parent_role_id: form.parent_role_id || undefined,
          is_active: form.is_active,
        } as RoleCreate)
      }
      onSave()
      onOpenChange(false)
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : 'Failed to save role')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-2xl bg-card border-border max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="text-base">{isEdit ? 'Edit Role' : 'Create New Role'}</DialogTitle>
          <DialogDescription className="text-xs">
            {isEdit ? `Editing ${role?.role_code}` : 'Define role code, permissions, and sign-off authority.'}
          </DialogDescription>
        </DialogHeader>

        <div className="grid gap-4 py-2">
          {/* Basic Info */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label className="text-xs">Role Code *</Label>
              <Input value={form.role_code} disabled={isEdit}
                onChange={e => setForm(f => ({ ...f, role_code: e.target.value.toUpperCase() }))}
                placeholder="e.g. DC_LEAD" className="h-9 text-sm font-mono" />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Role Name *</Label>
              <Input value={form.role_name}
                onChange={e => setForm(f => ({ ...f, role_name: e.target.value }))}
                placeholder="Data Conversion Lead" className="h-9 text-sm" />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label className="text-xs">Description</Label>
            <Textarea value={form.description}
              onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
              placeholder="Describe this role's responsibilities..." className="text-sm min-h-[60px] resize-none" />
          </div>

          <Separator />

          {/* Permissions Matrix */}
          <div>
            <h4 className="text-xs font-semibold text-foreground mb-3 flex items-center gap-2">
              <Key className="w-3.5 h-3.5 text-amber-500" /> Permissions
            </h4>
            <div className="border border-border rounded-lg overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="bg-muted/30">
                      <th className="text-[10px] font-semibold text-muted-foreground uppercase px-3 py-2 text-left w-28">Resource</th>
                      {PERMISSION_ACTIONS.map(a => (
                        <th key={a} className="text-[10px] font-semibold text-muted-foreground uppercase px-2 py-2 text-center">{a}</th>
                      ))}
                      <th className="text-[10px] font-semibold text-muted-foreground uppercase px-2 py-2 text-center">All</th>
                    </tr>
                  </thead>
                  <tbody>
                    {PERMISSION_RESOURCES.map(resource => {
                      const resPerms = permissions[resource] || []
                      const allChecked = resPerms.length === PERMISSION_ACTIONS.length
                      return (
                        <tr key={resource} className="border-t border-border/50 hover:bg-muted/10">
                          <td className="px-3 py-1.5 text-[11px] font-medium text-foreground capitalize">{resource}</td>
                          {PERMISSION_ACTIONS.map(action => (
                            <td key={action} className="px-2 py-1.5 text-center">
                              <Checkbox
                                checked={resPerms.includes(action)}
                                onCheckedChange={() => togglePermission(resource, action)}
                                className="h-3.5 w-3.5"
                              />
                            </td>
                          ))}
                          <td className="px-2 py-1.5 text-center">
                            <Checkbox checked={allChecked} onCheckedChange={() => toggleResourceAll(resource)} className="h-3.5 w-3.5" />
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <Separator />

          {/* Sign-off Authority */}
          <div>
            <div className="flex items-center gap-3 mb-3">
              <Switch checked={form.can_sign_off} onCheckedChange={v => setForm(f => ({ ...f, can_sign_off: v }))} />
              <Label className="text-xs font-semibold flex items-center gap-2">
                <Stamp className="w-3.5 h-3.5 text-emerald-500" /> Sign-off Authority
              </Label>
            </div>
            {form.can_sign_off && (
              <div className="grid grid-cols-2 gap-2 pl-8">
                {SIGN_OFF_SCOPES.map(scope => (
                  <label key={scope.value} className="flex items-center gap-2 text-xs text-muted-foreground hover:text-foreground cursor-pointer">
                    <Checkbox
                      checked={form.sign_off_scopes.includes(scope.value)}
                      onCheckedChange={() => toggleScope(scope.value)}
                      className="h-3.5 w-3.5"
                    />
                    {scope.label}
                  </label>
                ))}
              </div>
            )}
          </div>

          <div className="flex items-center gap-3">
            <Switch checked={form.is_active} onCheckedChange={v => setForm(f => ({ ...f, is_active: v }))} />
            <Label className="text-xs">Role Active</Label>
          </div>
        </div>

        {error && (
          <div className="flex items-center gap-2 text-xs text-destructive bg-destructive/10 border border-destructive/20 rounded-lg px-3 py-2">
            <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" /><span>{error}</span>
          </div>
        )}

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={saving}>
            {saving && <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1.5" />}
            {isEdit ? 'Save Changes' : 'Create Role'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}


// ═══════════════════════════════════════════════════════════════
// Roles Tab
// ═══════════════════════════════════════════════════════════════

function RolesTab({ roles, loading, stats, onRefresh }: {
  roles: RoleResponse[]; loading: boolean
  stats: any; onRefresh: () => void
}) {
  const [search, setSearch] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [editRole, setEditRole] = useState<RoleResponse | null>(null)
  const [deleteConfirm, setDeleteConfirm] = useState<RoleResponse | null>(null)
  const [filterType, setFilterType] = useState<string>('all')

  const filtered = useMemo(() => {
    let list = roles
    if (search) {
      const s = search.toLowerCase()
      list = list.filter(r => r.role_code.toLowerCase().includes(s) || r.role_name.toLowerCase().includes(s))
    }
    if (filterType === 'system') list = list.filter(r => r.is_system_role)
    if (filterType === 'custom') list = list.filter(r => !r.is_system_role)
    if (filterType === 'signoff') list = list.filter(r => r.can_sign_off)
    return list
  }, [roles, search, filterType])

  const handleDelete = async () => {
    if (!deleteConfirm) return
    try {
      await rolesApi.delete(deleteConfirm.id)
      onRefresh()
    } catch {}
    setDeleteConfirm(null)
  }

  return (
    <div className="space-y-4">
      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <StatCard label="Total Roles" value={stats.total_roles} icon={Shield} color="bg-blue-500/15 text-blue-400" />
          <StatCard label="Active" value={stats.active_roles} icon={CheckCircle2} color="bg-emerald-500/15 text-emerald-400" />
          <StatCard label="System Roles" value={stats.system_roles} icon={Lock} color="bg-amber-500/15 text-amber-400" />
          <StatCard label="With Sign-off" value={stats.roles_with_sign_off} icon={Stamp} color="bg-violet-500/15 text-violet-400" />
        </div>
      )}

      {/* Toolbar */}
      <Card className="bg-card border-border">
        <CardContent className="p-3">
          <div className="flex items-center gap-3">
            <div className="relative flex-1 max-w-sm">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
              <Input placeholder="Search roles..." value={search}
                onChange={e => setSearch(e.target.value)} className="h-8 pl-8 text-xs" />
            </div>
            <Select value={filterType} onValueChange={setFilterType}>
              <SelectTrigger className="h-8 w-36 text-xs">
                <Filter className="w-3 h-3 mr-1.5" />
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all" className="text-xs">All Roles</SelectItem>
                <SelectItem value="system" className="text-xs">System Roles</SelectItem>
                <SelectItem value="custom" className="text-xs">Custom Roles</SelectItem>
                <SelectItem value="signoff" className="text-xs">With Sign-off</SelectItem>
              </SelectContent>
            </Select>
            <div className="ml-auto flex items-center gap-2">
              <Button variant="outline" size="sm" className="h-8 text-xs gap-1.5" onClick={onRefresh}>
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
              </Button>
              <Button size="sm" className="h-8 text-xs gap-1.5" onClick={() => setCreateOpen(true)}>
                <Plus className="w-3.5 h-3.5" /> New Role
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Roles Grid */}
      {loading && filtered.length === 0 ? (
        <div className="text-center py-16 text-xs text-muted-foreground">
          <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-muted-foreground/50" />Loading roles...
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-16 text-xs text-muted-foreground">No roles found</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
          {filtered.map(role => (
            <Card key={role.id} className={`bg-card border-border hover:border-primary/30 transition-all group ${!role.is_active ? 'opacity-60' : ''}`}>
              <CardContent className="p-4">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2.5">
                    <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${role.is_system_role ? 'bg-amber-500/15 text-amber-400' : 'bg-primary/15 text-primary'}`}>
                      {role.is_system_role ? <Lock className="w-4 h-4" /> : <Shield className="w-4 h-4" />}
                    </div>
                    <div>
                      <h4 className="text-sm font-semibold text-foreground leading-tight">{role.role_name}</h4>
                      <p className="text-[11px] font-mono text-muted-foreground">{role.role_code}</p>
                    </div>
                  </div>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="icon" className="h-7 w-7 opacity-0 group-hover:opacity-100 transition-opacity">
                        <MoreVertical className="w-3.5 h-3.5" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" className="w-40">
                      <DropdownMenuItem className="text-xs gap-2" onClick={() => setEditRole(role)}>
                        <Edit2 className="w-3.5 h-3.5" /> Edit Role
                      </DropdownMenuItem>
                      {!role.is_system_role && (
                        <DropdownMenuItem className="text-xs gap-2 text-destructive" onClick={() => setDeleteConfirm(role)}>
                          <Trash2 className="w-3.5 h-3.5" /> Delete Role
                        </DropdownMenuItem>
                      )}
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>

                {role.description && (
                  <p className="text-[11px] text-muted-foreground mb-3 line-clamp-2">{role.description}</p>
                )}

                <div className="flex flex-wrap gap-1.5 mb-3">
                  {role.is_system_role && <Badge variant="outline" className="text-[9px] h-5 border-amber-500/30 text-amber-400">System</Badge>}
                  {role.can_sign_off && <Badge variant="outline" className="text-[9px] h-5 border-emerald-500/30 text-emerald-400">Sign-off</Badge>}
                  {!role.is_active && <Badge variant="secondary" className="text-[9px] h-5">Inactive</Badge>}
                </div>

                {/* Permission Summary */}
                <div className="bg-muted/30 rounded-lg px-3 py-2">
                  <p className="text-[10px] text-muted-foreground uppercase tracking-wider mb-1.5">Permissions</p>
                  <div className="flex flex-wrap gap-1">
                    {Object.keys(role.permissions || {}).length > 0 ? (
                      Object.keys(role.permissions).slice(0, 5).map(r => (
                        <span key={r} className="text-[10px] px-1.5 py-0.5 rounded bg-primary/10 text-primary/80 capitalize">{r}</span>
                      ))
                    ) : (
                      <span className="text-[10px] text-muted-foreground italic">No permissions</span>
                    )}
                    {Object.keys(role.permissions || {}).length > 5 && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-muted text-muted-foreground">+{Object.keys(role.permissions).length - 5}</span>
                    )}
                  </div>
                </div>

                {/* Sign-off Scopes */}
                {role.can_sign_off && role.sign_off_scopes && role.sign_off_scopes.length > 0 && (
                  <div className="mt-2 bg-emerald-500/5 rounded-lg px-3 py-2">
                    <p className="text-[10px] text-emerald-400/70 uppercase tracking-wider mb-1.5">Sign-off Scopes</p>
                    <div className="flex flex-wrap gap-1">
                      {role.sign_off_scopes.map((s: string) => (
                        <span key={s} className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400/80">
                          {s.replace(/_/g, ' ')}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Dialogs */}
      <RoleFormDialog open={createOpen} onOpenChange={setCreateOpen} role={null} onSave={onRefresh} />
      <RoleFormDialog open={!!editRole} onOpenChange={o => !o && setEditRole(null)} role={editRole} onSave={onRefresh} />

      <Dialog open={!!deleteConfirm} onOpenChange={o => !o && setDeleteConfirm(null)}>
        <DialogContent className="sm:max-w-sm bg-card border-border">
          <DialogHeader>
            <DialogTitle className="text-base flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-destructive" /> Delete Role
            </DialogTitle>
            <DialogDescription className="text-xs">
              Are you sure you want to delete <strong>{deleteConfirm?.role_name}</strong> ({deleteConfirm?.role_code})?
              This cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setDeleteConfirm(null)}>Cancel</Button>
            <Button variant="destructive" size="sm" onClick={handleDelete}>Delete Role</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}


// ═══════════════════════════════════════════════════════════════
// User-Role Matrix Tab
// ═══════════════════════════════════════════════════════════════

function MatrixTab({ users, roles, onRefresh }: {
  users: UserResponse[]; roles: RoleResponse[]; onRefresh: () => void
}) {
  const [assignments, setAssignments] = useState<RoleAssignmentResponse[]>([])
  const [loading, setLoading] = useState(false)
  const [toggling, setToggling] = useState<string | null>(null)

  const fetchAssignments = useCallback(async () => {
    setLoading(true)
    try {
      const res = await rolesApi.listAssignments({ page_size: 500 })
      setAssignments(res.items)
    } catch {}
    setLoading(false)
  }, [])

  useEffect(() => { fetchAssignments() }, [fetchAssignments])

  const activeRoles = roles.filter(r => r.is_active)
  const assignmentMap = useMemo(() => {
    const map: Record<string, Record<string, string>> = {} // userId -> roleId -> assignmentId
    assignments.forEach(a => {
      if (!map[a.user_id]) map[a.user_id] = {}
      map[a.user_id][a.role_id] = a.id
    })
    return map
  }, [assignments])

  const toggleAssignment = async (userId: string, roleId: string) => {
    const key = `${userId}-${roleId}`
    setToggling(key)
    try {
      const existingId = assignmentMap[userId]?.[roleId]
      if (existingId) {
        await rolesApi.revokeAssignment(existingId)
      } else {
        await rolesApi.assignRole({ user_id: userId, role_id: roleId })
      }
      await fetchAssignments()
      onRefresh()
    } catch {}
    setToggling(null)
  }

  return (
    <div className="space-y-4">
      <Card className="bg-card border-border">
        <CardContent className="p-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Grid3X3 className="w-4 h-4 text-primary" />
            <span className="text-xs font-medium text-foreground">
              {users.length} Users × {activeRoles.length} Roles
            </span>
            <span className="text-[10px] text-muted-foreground">
              · {assignments.length} assignments
            </span>
          </div>
          <Button variant="outline" size="sm" className="h-8 text-xs gap-1.5" onClick={fetchAssignments}>
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
          </Button>
        </CardContent>
      </Card>

      <Card className="bg-card border-border overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-2.5 text-left sticky left-0 bg-muted/30 z-10 min-w-[200px]">
                  User
                </th>
                {activeRoles.map(role => (
                  <th key={role.id} className="text-center px-2 py-2.5 min-w-[80px]">
                    <TooltipProvider>
                      <Tooltip>
                        <TooltipTrigger>
                          <div className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">
                            {role.role_code}
                          </div>
                        </TooltipTrigger>
                        <TooltipContent className="text-xs">{role.role_name}</TooltipContent>
                      </Tooltip>
                    </TooltipProvider>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loading && users.length === 0 ? (
                <tr><td colSpan={activeRoles.length + 1} className="text-center py-12 text-xs text-muted-foreground">
                  <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-muted-foreground/50" />Loading matrix...
                </td></tr>
              ) : users.map(user => (
                <tr key={user.id} className="border-b border-border/40 hover:bg-muted/10">
                  <td className="px-4 py-2 sticky left-0 bg-card z-10">
                    <div className="flex items-center gap-2.5">
                      <div className={`w-7 h-7 rounded-full bg-gradient-to-br ${avatarGradient(user.id)} flex items-center justify-center text-white text-[10px] font-bold flex-shrink-0`}>
                        {initials(user.full_name)}
                      </div>
                      <div>
                        <p className="text-xs font-medium text-foreground leading-tight">{user.full_name}</p>
                        <p className="text-[10px] text-muted-foreground">@{user.username}</p>
                      </div>
                    </div>
                  </td>
                  {activeRoles.map(role => {
                    const isAssigned = !!assignmentMap[user.id]?.[role.id]
                    const key = `${user.id}-${role.id}`
                    const isToggling = toggling === key
                    return (
                      <td key={role.id} className="text-center px-2 py-2">
                        <button
                          onClick={() => toggleAssignment(user.id, role.id)}
                          disabled={isToggling}
                          className={`w-7 h-7 rounded-md flex items-center justify-center mx-auto transition-all ${
                            isAssigned
                              ? 'bg-primary/15 text-primary hover:bg-primary/25'
                              : 'bg-transparent text-transparent hover:bg-muted/40 hover:text-muted-foreground'
                          } ${isToggling ? 'animate-pulse' : ''}`}
                        >
                          {isToggling ? (
                            <RefreshCw className="w-3 h-3 animate-spin" />
                          ) : isAssigned ? (
                            <CheckCircle2 className="w-4 h-4" />
                          ) : (
                            <span className="w-3 h-3 rounded-sm border border-border/50" />
                          )}
                        </button>
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}


// ═══════════════════════════════════════════════════════════════
// Main Settings Page
// ═══════════════════════════════════════════════════════════════


// ═══════════════════════════════════════════════════════════════
// Exported Component — used by SettingsPage
// ═══════════════════════════════════════════════════════════════

export default function UsersRolesSection() {
  const [activeTab, setActiveTab] = useState('users')
  const { users, fetchUsers, stats: userStats, fetchStats: fetchUserStats } = useUsers({ pageSize: 200 })
  const { roles, loading: rolesLoading, stats: roleStats, fetchRoles, fetchStats: fetchRoleStats } = useRoles()

  const refreshAll = () => {
    fetchUsers()
    fetchUserStats()
    fetchRoles()
    fetchRoleStats()
  }

  return (
    <div className="space-y-4">
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="h-9">
          <TabsTrigger value="users" className="text-xs gap-1.5 px-4">
            <Users className="w-3.5 h-3.5" /> Users
            {userStats && <span className="ml-1 text-[10px] opacity-60">({userStats.total_users})</span>}
          </TabsTrigger>
          <TabsTrigger value="roles" className="text-xs gap-1.5 px-4">
            <Shield className="w-3.5 h-3.5" /> Roles
            {roleStats && <span className="ml-1 text-[10px] opacity-60">({roleStats.total_roles})</span>}
          </TabsTrigger>
          <TabsTrigger value="matrix" className="text-xs gap-1.5 px-4">
            <Grid3X3 className="w-3.5 h-3.5" /> User-Role Matrix
          </TabsTrigger>
        </TabsList>

        <TabsContent value="users" className="mt-4">
          <UsersTab roles={roles} />
        </TabsContent>

        <TabsContent value="roles" className="mt-4">
          <RolesTab roles={roles} loading={rolesLoading} stats={roleStats} onRefresh={() => { fetchRoles(); fetchRoleStats() }} />
        </TabsContent>

        <TabsContent value="matrix" className="mt-4">
          <MatrixTab users={users} roles={roles} onRefresh={refreshAll} />
        </TabsContent>
      </Tabs>
    </div>
  )
}
