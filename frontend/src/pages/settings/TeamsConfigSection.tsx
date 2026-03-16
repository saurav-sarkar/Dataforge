// ============================================================================
// DataForge AI — TeamsConfigSection.tsx
// Settings sub-page for Microsoft Teams integration (4 tabs):
//   1. Connection — Config form + test connectivity
//   2. User Sync — Trigger full/delta sync + status panel
//   3. Role Mappings — Entra group → DataForge role CRUD
//   4. Channel Mappings — Project → Teams channel CRUD
// ============================================================================

import { useState, useEffect } from 'react';
import {
  Wifi, RefreshCw, Shield, Hash, Loader2, CheckCircle2, XCircle,
  Plus, Trash2, AlertCircle, Users, Clock, Zap,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Switch } from '@/components/ui/switch';
import { Skeleton } from '@/components/ui/skeleton';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table';
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';

import {
  useTeamsConfig,
  useSaveTeamsConfig,
  useTestTeamsConnection,
  useTeamsSyncStatus,
  useTriggerFullSync,
  useTriggerDeltaSync,
  useTeamsRoleMappings,
  useCreateRoleMapping,
  useDeleteRoleMapping,
  useTeamsChannelMappings,
  useCreateChannelMapping,
  useDeleteChannelMapping,
} from '@/hooks/useTeams';
import { useRoles } from '@/hooks/useRoles';
import type {
  TeamsConfigCreate,
  TeamsRoleMappingCreate,
  TeamsChannelMappingCreate,
} from '@/lib/teams-types';

// ═══════════════════════════════════════════════════════════════════════════
// CONNECTION TAB
// ═══════════════════════════════════════════════════════════════════════════

function ConnectionTab() {
  const { data: config, isLoading } = useTeamsConfig();
  const saveMutation = useSaveTeamsConfig();
  const testMutation = useTestTeamsConnection();

  const [form, setForm] = useState<TeamsConfigCreate>({
    tenant_id: '',
    client_id: '',
    client_secret: '',
    bot_id: '',
    bot_secret: '',
    sync_scope: 'all',
    auto_provision: true,
    deactivation_policy: 'flag_for_review',
    default_role_code: 'VIEWER',
    mention_handle_strategy: 'upn_prefix',
    sync_schedule: '*/15 * * * *',
  });
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (config && config.is_configured) {
      setForm(prev => ({
        ...prev,
        tenant_id: config.tenant_id,
        client_id: config.client_id,
        client_secret: '',
        bot_id: config.bot_id ?? '',
        sync_scope: (['all', 'security_groups', 'attribute_filter'].includes(config.sync_scope)
          ? config.sync_scope : 'all') as TeamsConfigCreate['sync_scope'],
        auto_provision: config.auto_provision,
        deactivation_policy: (['auto_deactivate', 'flag_for_review'].includes(config.deactivation_policy)
          ? config.deactivation_policy : 'flag_for_review') as TeamsConfigCreate['deactivation_policy'],
        default_role_code: config.default_role_code,
        mention_handle_strategy: (['upn_prefix', 'display_name', 'custom_field'].includes(config.mention_handle_strategy)
          ? config.mention_handle_strategy : 'upn_prefix') as TeamsConfigCreate['mention_handle_strategy'],
        sync_schedule: config.sync_schedule,
      }));
    }
  }, [config]);

  const handleSave = () => {
    // Don't send empty client_secret — backend keeps current secret when null/omitted
    const payload = {
      ...form,
      client_secret: form.client_secret || undefined,
      bot_secret: form.bot_secret || undefined,
    };
    saveMutation.mutate(payload as TeamsConfigCreate, {
      onSuccess: () => { setSaved(true); setTimeout(() => setSaved(false), 3000); },
    });
  };

  const handleTest = () => {
    testMutation.mutate();
  };

  if (isLoading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-6">
      {/* Azure AD Credentials */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-sm">Azure AD App Registration</CardTitle>
          <CardDescription className="text-xs">
            {config ? 'Update your Microsoft Entra ID configuration.' : 'Configure your Microsoft Entra ID credentials to connect with Teams.'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label className="text-xs">Tenant ID</Label>
              <Input
                value={form.tenant_id}
                onChange={e => setForm(p => ({ ...p, tenant_id: e.target.value }))}
                placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                className="h-8 text-xs font-mono"
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Client ID</Label>
              <Input
                value={form.client_id}
                onChange={e => setForm(p => ({ ...p, client_id: e.target.value }))}
                placeholder="App Registration Client ID"
                className="h-8 text-xs font-mono"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label className="text-xs">Client Secret</Label>
              <Input
                type="password"
                value={form.client_secret}
                onChange={e => setForm(p => ({ ...p, client_secret: e.target.value }))}
                placeholder={config ? '••••••••  (leave blank to keep current)' : 'Client Secret'}
                className="h-8 text-xs font-mono"
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Bot ID (optional)</Label>
              <Input
                value={form.bot_id ?? ''}
                onChange={e => setForm(p => ({ ...p, bot_id: e.target.value || null }))}
                placeholder="Bot Framework ID"
                className="h-8 text-xs font-mono"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Sync Settings */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-sm">Sync & Provisioning</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-3 gap-4">
            <div className="space-y-1.5">
              <Label className="text-xs">Sync Scope</Label>
              <Select
                value={form.sync_scope}
                onValueChange={v => setForm(p => ({ ...p, sync_scope: v as TeamsConfigCreate['sync_scope'] }))}
              >
                <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all" className="text-xs">All Users</SelectItem>
                  <SelectItem value="security_groups" className="text-xs">Security Groups</SelectItem>
                  <SelectItem value="attribute_filter" className="text-xs">Attribute Filter</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Default Role</Label>
              <Input
                value={form.default_role_code}
                onChange={e => setForm(p => ({ ...p, default_role_code: e.target.value }))}
                className="h-8 text-xs"
              />
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Sync Schedule (cron)</Label>
              <Input
                value={form.sync_schedule}
                onChange={e => setForm(p => ({ ...p, sync_schedule: e.target.value }))}
                className="h-8 text-xs font-mono"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div className="space-y-1.5">
              <Label className="text-xs">Mention Handle Strategy</Label>
              <Select
                value={form.mention_handle_strategy}
                onValueChange={v => setForm(p => ({ ...p, mention_handle_strategy: v as TeamsConfigCreate['mention_handle_strategy'] }))}
              >
                <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="upn_prefix" className="text-xs">UPN Prefix (john.smith)</SelectItem>
                  <SelectItem value="display_name" className="text-xs">Display Name (john.smith)</SelectItem>
                  <SelectItem value="custom_field" className="text-xs">Custom Field</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label className="text-xs">Deactivation Policy</Label>
              <Select
                value={form.deactivation_policy}
                onValueChange={v => setForm(p => ({ ...p, deactivation_policy: v as TeamsConfigCreate['deactivation_policy'] }))}
              >
                <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="flag_for_review" className="text-xs">Flag for Review</SelectItem>
                  <SelectItem value="auto_deactivate" className="text-xs">Auto-Deactivate</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-end pb-0.5">
              <div className="flex items-center gap-2">
                <Switch
                  checked={form.auto_provision}
                  onCheckedChange={v => setForm(p => ({ ...p, auto_provision: v }))}
                />
                <Label className="text-xs">Auto-provision new users</Label>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Actions */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Button size="sm" variant="outline" className="h-8 gap-1.5" onClick={handleTest} disabled={testMutation.isPending}>
            {testMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wifi className="w-3.5 h-3.5" />}
            Test Connection
          </Button>
          {testMutation.data && (
            <span className={`flex items-center gap-1 text-xs ${testMutation.data.success ? 'text-emerald-600' : 'text-destructive'}`}>
              {testMutation.data.success
                ? <><CheckCircle2 className="w-3.5 h-3.5" /> Connected — {testMutation.data.tenant_name} ({testMutation.data.user_count} users)</>
                : <><XCircle className="w-3.5 h-3.5" /> {testMutation.data.message}</>
              }
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {saved && (
            <span className="flex items-center gap-1 text-xs text-emerald-600">
              <CheckCircle2 className="w-3.5 h-3.5" /> Saved
            </span>
          )}
          {saveMutation.isError && (
            <span className="text-xs text-destructive">{saveMutation.error.message}</span>
          )}
          <Button size="sm" className="h-8 gap-1.5" onClick={handleSave} disabled={saveMutation.isPending}>
            {saveMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : null}
            {saveMutation.isPending ? 'Saving...' : 'Save Configuration'}
          </Button>
        </div>
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// SYNC TAB
// ═══════════════════════════════════════════════════════════════════════════

function SyncTab() {
  const { data: status, isLoading } = useTeamsSyncStatus(10_000);
  const fullSyncMutation = useTriggerFullSync();
  const deltaSyncMutation = useTriggerDeltaSync();

  if (isLoading) return <Skeleton className="h-48 w-full" />;

  const formatDate = (d: string | null) =>
    d ? new Date(d).toLocaleString() : 'Never';

  return (
    <div className="space-y-6">
      {/* Status Cards */}
      <div className="grid grid-cols-4 gap-4">
        <Card className="p-4">
          <div className="flex items-center gap-2 mb-1">
            <Clock className="w-4 h-4 text-muted-foreground" />
            <p className="text-xs text-muted-foreground">Last Full Sync</p>
          </div>
          <p className="text-sm font-medium">{formatDate(status?.last_full_sync_at ?? null)}</p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center gap-2 mb-1">
            <Zap className="w-4 h-4 text-muted-foreground" />
            <p className="text-xs text-muted-foreground">Last Delta Sync</p>
          </div>
          <p className="text-sm font-medium">{formatDate(status?.last_delta_sync_at ?? null)}</p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center gap-2 mb-1">
            <Users className="w-4 h-4 text-muted-foreground" />
            <p className="text-xs text-muted-foreground">Users Synced</p>
          </div>
          <p className="text-sm font-medium">{status?.last_sync_user_count ?? 0}</p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center gap-2 mb-1">
            <AlertCircle className="w-4 h-4 text-muted-foreground" />
            <p className="text-xs text-muted-foreground">Status</p>
          </div>
          <Badge variant={status?.last_sync_status === 'success' ? 'default' : status?.last_sync_status === 'failed' ? 'destructive' : 'secondary'} className="text-[10px]">
            {status?.last_sync_status ?? 'Not configured'}
          </Badge>
        </Card>
      </div>

      {/* Error Display */}
      {status?.last_sync_error && (
        <Card className="border-destructive/50 bg-destructive/5 p-4">
          <div className="flex items-start gap-2">
            <XCircle className="w-4 h-4 text-destructive mt-0.5" />
            <div>
              <p className="text-xs font-medium text-destructive">Last Sync Error</p>
              <p className="text-xs text-muted-foreground mt-1">{status.last_sync_error}</p>
            </div>
          </div>
        </Card>
      )}

      {/* Sync Actions */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-sm">Manual Sync Actions</CardTitle>
          <CardDescription className="text-xs">
            Trigger user synchronization from Microsoft Entra ID.
            Delta syncs run automatically per the configured schedule.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-3">
            <Button
              size="sm"
              className="h-8 gap-1.5"
              onClick={() => fullSyncMutation.mutate()}
              disabled={fullSyncMutation.isPending}
            >
              {fullSyncMutation.isPending
                ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                : <RefreshCw className="w-3.5 h-3.5" />
              }
              Full Sync
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="h-8 gap-1.5"
              onClick={() => deltaSyncMutation.mutate()}
              disabled={deltaSyncMutation.isPending}
            >
              {deltaSyncMutation.isPending
                ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                : <Zap className="w-3.5 h-3.5" />
              }
              Delta Sync
            </Button>

            {fullSyncMutation.data && (
              <span className="text-xs text-emerald-600 flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> {fullSyncMutation.data.message}
              </span>
            )}
            {deltaSyncMutation.data && (
              <span className="text-xs text-emerald-600 flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> {deltaSyncMutation.data.message}
              </span>
            )}
          </div>
          <div className="flex items-center gap-2 mt-3">
            <Badge variant={status?.sync_enabled ? 'default' : 'secondary'} className="text-[10px]">
              {status?.sync_enabled ? 'Auto-sync enabled' : 'Auto-sync disabled'}
            </Badge>
            <span className="text-[10px] text-muted-foreground">
              Set TEAMS_SYNC_ENABLED=true in environment to enable automatic delta syncs.
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// ROLE MAPPINGS TAB
// ═══════════════════════════════════════════════════════════════════════════

function RoleMappingsTab() {
  const [showInactive, setShowInactive] = useState(false);
  const { data, isLoading } = useTeamsRoleMappings(showInactive);
  const createMutation = useCreateRoleMapping();
  const deleteMutation = useDeleteRoleMapping();
  const { roles } = useRoles();

  const [dialogOpen, setDialogOpen] = useState(false);
  const [newMapping, setNewMapping] = useState<TeamsRoleMappingCreate>({
    entra_group_id: '',
    entra_group_name: '',
    dataforge_role_id: '',
    priority: 0,
    auto_revoke: true,
  });

  const handleCreate = () => {
    createMutation.mutate(newMapping, {
      onSuccess: () => {
        setDialogOpen(false);
        setNewMapping({ entra_group_id: '', entra_group_name: '', dataforge_role_id: '', priority: 0, auto_revoke: true });
      },
    });
  };

  if (isLoading) return <Skeleton className="h-48 w-full" />;

  const mappings = data?.items ?? [];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <h3 className="text-sm font-medium">Entra Group → DataForge Role Mappings</h3>
          <Badge variant="outline" className="text-[10px]">{mappings.length} mappings</Badge>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5">
            <Switch checked={showInactive} onCheckedChange={setShowInactive} />
            <Label className="text-xs text-muted-foreground">Show inactive</Label>
          </div>
          <Button size="sm" className="h-7 gap-1 text-xs" onClick={() => setDialogOpen(true)}>
            <Plus className="w-3 h-3" /> Add Mapping
          </Button>
        </div>
      </div>

      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="text-xs">Entra Group</TableHead>
              <TableHead className="text-xs">DataForge Role</TableHead>
              <TableHead className="text-xs">Priority</TableHead>
              <TableHead className="text-xs">Auto-Revoke</TableHead>
              <TableHead className="text-xs">Status</TableHead>
              <TableHead className="text-xs w-16"></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {mappings.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center text-xs text-muted-foreground py-8">
                  No role mappings configured. Click "Add Mapping" to create one.
                </TableCell>
              </TableRow>
            ) : (
              mappings.map(m => {
                const roleName = roles.find(r => r.id === m.dataforge_role_id)?.role_name ?? m.dataforge_role_id;
                return (
                  <TableRow key={m.id}>
                    <TableCell>
                      <div>
                        <p className="text-xs font-medium">{m.entra_group_name}</p>
                        <p className="text-[10px] text-muted-foreground font-mono">{m.entra_group_id}</p>
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline" className="text-[10px]">{roleName}</Badge>
                    </TableCell>
                    <TableCell className="text-xs">{m.priority}</TableCell>
                    <TableCell>
                      <Badge variant={m.auto_revoke ? 'default' : 'secondary'} className="text-[10px]">
                        {m.auto_revoke ? 'Yes' : 'No'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant={m.is_active ? 'default' : 'secondary'} className="text-[10px]">
                        {m.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-7 w-7"
                        onClick={() => deleteMutation.mutate(m.id)}
                        disabled={deleteMutation.isPending}
                      >
                        <Trash2 className="w-3.5 h-3.5 text-muted-foreground hover:text-destructive" />
                      </Button>
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
      </Card>

      {/* Create Mapping Dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent aria-describedby="create-role-mapping-desc">
          <DialogHeader>
            <DialogTitle>Add Role Mapping</DialogTitle>
            <DialogDescription id="create-role-mapping-desc">
              Map an Entra ID security group to a DataForge role.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label className="text-xs">Entra Group ID</Label>
                <Input
                  value={newMapping.entra_group_id}
                  onChange={e => setNewMapping(p => ({ ...p, entra_group_id: e.target.value }))}
                  placeholder="Azure AD Group Object ID"
                  className="h-8 text-xs font-mono"
                />
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">Group Display Name</Label>
                <Input
                  value={newMapping.entra_group_name}
                  onChange={e => setNewMapping(p => ({ ...p, entra_group_name: e.target.value }))}
                  placeholder="e.g. DataForge-ProjectManagers"
                  className="h-8 text-xs"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label className="text-xs">DataForge Role</Label>
                <Select
                  value={newMapping.dataforge_role_id}
                  onValueChange={v => setNewMapping(p => ({ ...p, dataforge_role_id: v }))}
                >
                  <SelectTrigger className="h-8 text-xs"><SelectValue placeholder="Select role" /></SelectTrigger>
                  <SelectContent>
                    {roles.map(r => (
                      <SelectItem key={r.id} value={r.id} className="text-xs">{r.role_name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">Priority (higher wins conflicts)</Label>
                <Input
                  type="number"
                  value={newMapping.priority}
                  onChange={e => setNewMapping(p => ({ ...p, priority: Number(e.target.value) }))}
                  className="h-8 text-xs"
                  min={0}
                />
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Switch
                checked={newMapping.auto_revoke}
                onCheckedChange={v => setNewMapping(p => ({ ...p, auto_revoke: v }))}
              />
              <Label className="text-xs">Auto-revoke when user leaves Entra group</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button
              size="sm"
              onClick={handleCreate}
              disabled={createMutation.isPending || !newMapping.entra_group_id || !newMapping.dataforge_role_id}
            >
              {createMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin mr-1.5" /> : null}
              Create Mapping
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// CHANNEL MAPPINGS TAB
// ═══════════════════════════════════════════════════════════════════════════

function ChannelMappingsTab() {
  const { data: mappings, isLoading } = useTeamsChannelMappings();
  const createMutation = useCreateChannelMapping();
  const deleteMutation = useDeleteChannelMapping();

  const [dialogOpen, setDialogOpen] = useState(false);
  const [newMapping, setNewMapping] = useState<TeamsChannelMappingCreate>({
    project_id: '',
    channel_type: 'project',
    teams_team_id: '',
    teams_channel_id: '',
    teams_channel_name: '',
  });

  const handleCreate = () => {
    createMutation.mutate(newMapping, {
      onSuccess: () => {
        setDialogOpen(false);
        setNewMapping({ project_id: '', channel_type: 'project', teams_team_id: '', teams_channel_id: '', teams_channel_name: '' });
      },
    });
  };

  if (isLoading) return <Skeleton className="h-48 w-full" />;

  const items = mappings ?? [];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <h3 className="text-sm font-medium">Project → Teams Channel Mappings</h3>
          <Badge variant="outline" className="text-[10px]">{items.length} channels</Badge>
        </div>
        <Button size="sm" className="h-7 gap-1 text-xs" onClick={() => setDialogOpen(true)}>
          <Plus className="w-3 h-3" /> Link Channel
        </Button>
      </div>

      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="text-xs">Project ID</TableHead>
              <TableHead className="text-xs">Channel Name</TableHead>
              <TableHead className="text-xs">Type</TableHead>
              <TableHead className="text-xs">Teams Channel ID</TableHead>
              <TableHead className="text-xs">Status</TableHead>
              <TableHead className="text-xs w-16"></TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center text-xs text-muted-foreground py-8">
                  No channel mappings configured. Click "Link Channel" to connect a project to a Teams channel.
                </TableCell>
              </TableRow>
            ) : (
              items.map(m => (
                <TableRow key={m.id}>
                  <TableCell className="text-xs font-mono">{m.project_id.slice(0, 8)}...</TableCell>
                  <TableCell className="text-xs font-medium">{m.teams_channel_name ?? '—'}</TableCell>
                  <TableCell>
                    <Badge variant="outline" className="text-[10px]">{m.channel_type}</Badge>
                  </TableCell>
                  <TableCell className="text-[10px] font-mono text-muted-foreground">{m.teams_channel_id}</TableCell>
                  <TableCell>
                    <Badge variant={m.is_active ? 'default' : 'secondary'} className="text-[10px]">
                      {m.is_active ? 'Active' : 'Inactive'}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7"
                      onClick={() => deleteMutation.mutate(m.id)}
                      disabled={deleteMutation.isPending}
                    >
                      <Trash2 className="w-3.5 h-3.5 text-muted-foreground hover:text-destructive" />
                    </Button>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </Card>

      {/* Create Channel Mapping Dialog */}
      <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
        <DialogContent aria-describedby="create-channel-mapping-desc">
          <DialogHeader>
            <DialogTitle>Link Teams Channel</DialogTitle>
            <DialogDescription id="create-channel-mapping-desc">
              Connect a project to a Microsoft Teams channel for notifications.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="space-y-1.5">
              <Label className="text-xs">Project ID</Label>
              <Input
                value={newMapping.project_id}
                onChange={e => setNewMapping(p => ({ ...p, project_id: e.target.value }))}
                placeholder="Project UUID"
                className="h-8 text-xs font-mono"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label className="text-xs">Teams Team ID</Label>
                <Input
                  value={newMapping.teams_team_id}
                  onChange={e => setNewMapping(p => ({ ...p, teams_team_id: e.target.value }))}
                  placeholder="Teams team ID"
                  className="h-8 text-xs font-mono"
                />
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">Teams Channel ID</Label>
                <Input
                  value={newMapping.teams_channel_id}
                  onChange={e => setNewMapping(p => ({ ...p, teams_channel_id: e.target.value }))}
                  placeholder="Channel ID"
                  className="h-8 text-xs font-mono"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label className="text-xs">Channel Name (display)</Label>
                <Input
                  value={newMapping.teams_channel_name ?? ''}
                  onChange={e => setNewMapping(p => ({ ...p, teams_channel_name: e.target.value || null }))}
                  placeholder="e.g. #dataforge-notifications"
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1.5">
                <Label className="text-xs">Channel Type</Label>
                <Select
                  value={newMapping.channel_type}
                  onValueChange={v => setNewMapping(p => ({ ...p, channel_type: v as 'project' | 'alert' }))}
                >
                  <SelectTrigger className="h-8 text-xs"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="project" className="text-xs">Project</SelectItem>
                    <SelectItem value="alert" className="text-xs">Alert</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" size="sm" onClick={() => setDialogOpen(false)}>Cancel</Button>
            <Button
              size="sm"
              onClick={handleCreate}
              disabled={createMutation.isPending || !newMapping.project_id || !newMapping.teams_channel_id}
            >
              {createMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin mr-1.5" /> : null}
              Link Channel
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════════
// MAIN COMPONENT — 4-Tab Layout
// ═══════════════════════════════════════════════════════════════════════════

export default function TeamsConfigSection() {
  return (
    <Tabs defaultValue="connection" className="w-full">
      <TabsList className="mb-4">
        <TabsTrigger value="connection" className="gap-1.5 text-xs">
          <Wifi className="w-3.5 h-3.5" /> Connection
        </TabsTrigger>
        <TabsTrigger value="sync" className="gap-1.5 text-xs">
          <RefreshCw className="w-3.5 h-3.5" /> User Sync
        </TabsTrigger>
        <TabsTrigger value="role-mappings" className="gap-1.5 text-xs">
          <Shield className="w-3.5 h-3.5" /> Role Mappings
        </TabsTrigger>
        <TabsTrigger value="channels" className="gap-1.5 text-xs">
          <Hash className="w-3.5 h-3.5" /> Channel Mappings
        </TabsTrigger>
      </TabsList>

      <TabsContent value="connection">
        <ConnectionTab />
      </TabsContent>
      <TabsContent value="sync">
        <SyncTab />
      </TabsContent>
      <TabsContent value="role-mappings">
        <RoleMappingsTab />
      </TabsContent>
      <TabsContent value="channels">
        <ChannelMappingsTab />
      </TabsContent>
    </Tabs>
  );
}
