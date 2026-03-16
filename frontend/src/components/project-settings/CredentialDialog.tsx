// ============================================================================
// DataForge AI — Oracle API Credential Create/Edit Dialog
// ============================================================================

import { useState, useEffect, useCallback } from 'react';
import {
  Loader2, Eye, EyeOff, Plug, CheckCircle2, XCircle,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';

import {
  useCreateOracleConfig, useUpdateOracleConfig, useTestOracleConnection,
} from '@/hooks/useProjectData';

import type {
  OracleAPIConfigResponse, OracleAPIConfigCreate,
  OracleEnvironment, OracleAuthType, OracleEntityType,
} from '@/lib/project-types';

// ─── Constants ───────────────────────────────────────────────────────────────

const AUTH_TYPES: OracleAuthType[] = ['BASIC', 'OAUTH', 'TOKEN'];

const DEFAULT_FORM: OracleAPIConfigCreate = {
  config_name: '',
  project_id: null,
  oracle_cloud_version: '24A',
  rest_api_version: null,
  instance_url: '',
  environment: '',
  pod_name: null,
  auth_type: 'BASIC',
  auth_url: null,
  client_id: null,
  client_secret: null,
  username: null,
  password: null,
  scope: null,
  token_expiry_seconds: 3600,
  entity_type: null,
  sub_entity_type: null,
  api_base_path: '/fscmRestApi/resources',
  api_version_path: null,
  api_entity_path: null,
  http_method: 'POST',
  max_retries: 3,
  retry_delay_seconds: 5,
  timeout_seconds: 120,
};

// ─── Props ───────────────────────────────────────────────────────────────────

interface CredentialDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  /** If provided, we're editing; otherwise creating */
  config?: OracleAPIConfigResponse | null;
}

// ─── Component ───────────────────────────────────────────────────────────────

export function CredentialDialog({ open, onOpenChange, projectId, config }: CredentialDialogProps) {
  const isEdit = !!config;
  const createMutation = useCreateOracleConfig();
  const updateMutation = useUpdateOracleConfig();
  const testConnection = useTestOracleConnection();

  const [form, setForm] = useState<OracleAPIConfigCreate>({ ...DEFAULT_FORM, project_id: projectId });
  const [showSecret, setShowSecret] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [testResult, setTestResult] = useState<{ status: string; message?: string } | null>(null);

  // Populate form when editing
  useEffect(() => {
    if (config) {
      setForm({
        config_name: config.config_name,
        project_id: config.project_id ?? projectId,
        oracle_cloud_version: config.oracle_cloud_version,
        rest_api_version: config.rest_api_version,
        instance_url: config.instance_url,
        environment: config.environment as OracleEnvironment,
        pod_name: config.pod_name ?? null,
        auth_type: config.auth_type as OracleAuthType,
        auth_url: config.auth_url ?? null,
        client_id: config.client_id ?? null,
        client_secret: null, // never returned from backend
        username: config.username ?? null,
        password: null, // never returned from backend
        scope: config.scope ?? null,
        token_expiry_seconds: config.token_expiry_seconds ?? 3600,
        entity_type: config.entity_type as OracleEntityType,
        sub_entity_type: config.sub_entity_type ?? null,
        api_base_path: config.api_base_path ?? '/fscmRestApi/resources',
        api_version_path: config.api_version_path ?? null,
        api_entity_path: config.api_entity_path ?? null,
        http_method: config.http_method ?? 'POST',
        max_retries: config.max_retries ?? 3,
        retry_delay_seconds: config.retry_delay_seconds ?? 5,
        timeout_seconds: config.timeout_seconds ?? 120,
      });
    } else {
      setForm({ ...DEFAULT_FORM, project_id: projectId });
    }
    setTestResult(null);
    setShowSecret(false);
    setShowPassword(false);
  }, [config, projectId, open]);

  const set = useCallback(<K extends keyof OracleAPIConfigCreate>(key: K, value: OracleAPIConfigCreate[K]) => {
    setForm(prev => ({ ...prev, [key]: value }));
  }, []);

  const isSaving = createMutation.isPending || updateMutation.isPending;

  const handleSave = useCallback(() => {
    if (isEdit && config) {
      updateMutation.mutate({ id: config.id, data: form }, {
        onSuccess: () => onOpenChange(false),
      });
    } else {
      createMutation.mutate(form, {
        onSuccess: () => onOpenChange(false),
      });
    }
  }, [isEdit, config, form, createMutation, updateMutation, onOpenChange]);

  const handleTest = useCallback(() => {
    if (!config) return;
    setTestResult({ status: 'testing' });
    testConnection.mutate(config.id, {
      onSuccess: (res) => setTestResult({ status: res?.success ? 'success' : 'error', message: res?.message }),
      onError: (err) => setTestResult({ status: 'error', message: String(err) }),
    });
  }, [config, testConnection]);

  const isValid = form.config_name.trim() !== '' && form.instance_url.trim() !== '' && form.environment.trim() !== '';

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit' : 'Add'} Oracle Fusion Instance Credential</DialogTitle>
          <DialogDescription>
            Configure Oracle Fusion Cloud instance connection and authentication details.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={e => { e.preventDefault(); handleSave() }} autoComplete="off" className="space-y-5 py-2">
          {/* ── Basic Info ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Basic Info</legend>
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <Label htmlFor="cfg-name" className="text-xs">Config Name *</Label>
                <Input id="cfg-name" value={form.config_name} onChange={e => set('config_name', e.target.value)}
                  placeholder="e.g. Oracle Fusion DEV" className="mt-1" />
              </div>
            </div>
          </fieldset>

          {/* ── Oracle Instance ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Oracle Instance</legend>
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <Label htmlFor="cfg-url" className="text-xs">Instance URL *</Label>
                <Input id="cfg-url" value={form.instance_url} onChange={e => set('instance_url', e.target.value)}
                  placeholder="https://fa-xxxx-dev.oraclecloud.com" className="mt-1" />
              </div>
              <div>
                <Label htmlFor="cfg-env" className="text-xs">Environment *</Label>
                <Input id="cfg-env" value={form.environment} onChange={e => set('environment', e.target.value as OracleEnvironment)}
                  placeholder="e.g. DEV1, DEV2, SIT, UAT" className="mt-1" />
              </div>
              <div>
                <Label htmlFor="cfg-pod" className="text-xs">Pod Name</Label>
                <Input id="cfg-pod" value={form.pod_name ?? ''} onChange={e => set('pod_name', e.target.value || null)}
                  placeholder="US2, EMEA, APAC" className="mt-1" />
              </div>
              <div>
                <Label htmlFor="cfg-cloud-ver" className="text-xs">Oracle Cloud Version *</Label>
                <Input id="cfg-cloud-ver" value={form.oracle_cloud_version} onChange={e => set('oracle_cloud_version', e.target.value)}
                  placeholder="24A" className="mt-1" />
              </div>
            </div>
          </fieldset>

          {/* ── Authentication ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Authentication</legend>
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <Label htmlFor="cfg-auth" className="text-xs">Auth Type *</Label>
                <Select value={form.auth_type} onValueChange={v => set('auth_type', v as OracleAuthType)}>
                  <SelectTrigger id="cfg-auth" className="mt-1"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {AUTH_TYPES.map(t => <SelectItem key={t} value={t}>{t}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>

              {/* BASIC auth fields */}
              {form.auth_type === 'BASIC' && (
                <>
                  <div>
                    <Label htmlFor="cfg-user" className="text-xs">Username</Label>
                    <Input id="cfg-user" value={form.username ?? ''} onChange={e => set('username', e.target.value || null)}
                      placeholder="admin@oracle.com" className="mt-1" />
                  </div>
                  <div>
                    <Label htmlFor="cfg-pass" className="text-xs">Password</Label>
                    <div className="relative mt-1">
                      <Input id="cfg-pass" type={showPassword ? 'text' : 'password'}
                        value={form.password ?? ''} onChange={e => set('password', e.target.value || null)}
                        placeholder={isEdit ? '(unchanged if blank)' : 'Enter password'}
                        autoComplete="new-password" />
                      <button type="button" className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                        onClick={() => setShowPassword(p => !p)}>
                        {showPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                  </div>
                </>
              )}

              {/* OAUTH auth fields */}
              {form.auth_type === 'OAUTH' && (
                <>
                  <div>
                    <Label htmlFor="cfg-client-id" className="text-xs">Client ID</Label>
                    <Input id="cfg-client-id" value={form.client_id ?? ''} onChange={e => set('client_id', e.target.value || null)}
                      className="mt-1" />
                  </div>
                  <div>
                    <Label htmlFor="cfg-client-secret" className="text-xs">Client Secret</Label>
                    <div className="relative mt-1">
                      <Input id="cfg-client-secret" type={showSecret ? 'text' : 'password'}
                        value={form.client_secret ?? ''} onChange={e => set('client_secret', e.target.value || null)}
                        placeholder={isEdit ? '(unchanged if blank)' : 'Enter secret'} />
                      <button type="button" className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                        onClick={() => setShowSecret(p => !p)}>
                        {showSecret ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                  </div>
                  <div className="col-span-2">
                    <Label htmlFor="cfg-auth-url" className="text-xs">Auth / Token URL</Label>
                    <Input id="cfg-auth-url" value={form.auth_url ?? ''} onChange={e => set('auth_url', e.target.value || null)}
                      placeholder="https://idcs-xxxx.identity.oraclecloud.com/oauth2/v1/token" className="mt-1" />
                  </div>
                  <div>
                    <Label htmlFor="cfg-scope" className="text-xs">Scope</Label>
                    <Input id="cfg-scope" value={form.scope ?? ''} onChange={e => set('scope', e.target.value || null)}
                      placeholder="urn:opc:resource:..." className="mt-1" />
                  </div>
                  <div>
                    <Label htmlFor="cfg-token-exp" className="text-xs">Token Expiry (seconds)</Label>
                    <Input id="cfg-token-exp" type="number" value={form.token_expiry_seconds ?? 3600}
                      onChange={e => set('token_expiry_seconds', Number(e.target.value) || 3600)} className="mt-1" />
                  </div>
                </>
              )}

              {/* TOKEN auth — uses client_id as the token */}
              {form.auth_type === 'TOKEN' && (
                <div className="col-span-2">
                  <Label htmlFor="cfg-token" className="text-xs">API Token / Key</Label>
                  <div className="relative mt-1">
                    <Input id="cfg-token" type={showSecret ? 'text' : 'password'}
                      value={form.client_id ?? ''} onChange={e => set('client_id', e.target.value || null)}
                      placeholder="Enter static API token" />
                    <button type="button" className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                      onClick={() => setShowSecret(p => !p)}>
                      {showSecret ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                    </button>
                  </div>
                </div>
              )}
            </div>
          </fieldset>

          {/* ── Test Connection (edit mode only) ── */}
          {isEdit && (
            <div className="flex items-center gap-3 pt-1">
              <Button variant="outline" size="sm" className="h-8 text-xs gap-1.5"
                onClick={handleTest} disabled={testConnection.isPending}>
                {testConnection.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Plug className="w-3.5 h-3.5" />}
                Test Connection
              </Button>
              {testResult && (
                <div className="flex items-center gap-1.5">
                  {testResult.status === 'testing' && <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-500" />}
                  {testResult.status === 'success' && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />}
                  {testResult.status === 'error' && <XCircle className="w-3.5 h-3.5 text-red-500" />}
                  <span className="text-xs text-muted-foreground">{testResult.message ?? testResult.status}</span>
                </div>
              )}
            </div>
          )}
        </form>

        <DialogFooter className="gap-2">
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)} disabled={isSaving}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Instance'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export default CredentialDialog;
