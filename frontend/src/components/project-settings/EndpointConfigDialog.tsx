// ============================================================================
// DataForge AI — Oracle Fusion Endpoint Create/Edit Dialog
// ============================================================================

import { useState, useEffect, useCallback } from 'react';
import { Loader2, Plug, CheckCircle2, XCircle } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Switch } from '@/components/ui/switch';
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';

import {
  useCreateOracleEndpoint, useUpdateOracleEndpoint, useTestOracleEndpoint,
} from '@/hooks/useProjectData';

import type {
  OracleFusionEndpointResponse, OracleFusionEndpointCreate,
} from '@/lib/project-types';
import { getTemplatesForEntity, type EndpointTemplate } from '@/lib/oracle-endpoint-templates';

// ─── Constants ───────────────────────────────────────────────────────────────

const PROTOCOLS: Array<'REST' | 'SOAP'> = ['REST', 'SOAP'];
const REST_METHODS = ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'];

const DEFAULT_FORM: OracleFusionEndpointCreate = {
  endpoint_code: '',
  endpoint_name: '',
  description: null,
  project_id: null,
  erp_system_id: null,
  erp_module_id: null,
  entity_type_id: null,
  entity_sub_type_id: null,
  protocol: 'REST',
  rest_endpoint_url: null,
  rest_method: 'POST',
  soap_service_url: null,
  soap_operation: null,
  soap_namespace: null,
  clientdata_table_name: '',
  clientdata_schema_name: 'public',
  field_mapping_version: 'v1',
  field_mappings: {},
  reference_data_joins: null,
  batch_size: 100,
  max_parallel_threads: 5,
  retry_count: 3,
  retry_delay_seconds: 5,
  timeout_seconds: 300,
  load_sequence: null,
  is_active: true,
  is_test_mode: false,
};

// ─── Props ───────────────────────────────────────────────────────────────────

interface EndpointConfigDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  erpSystemId: string;
  erpModuleId: string | null;
  entityTypeId: string | null;
  entityCode?: string | null;
  /** If provided, we're editing; otherwise creating */
  endpoint?: OracleFusionEndpointResponse | null;
}

// ─── Component ───────────────────────────────────────────────────────────────

export function EndpointConfigDialog({
  open, onOpenChange, projectId, erpSystemId, erpModuleId, entityTypeId, entityCode, endpoint,
}: EndpointConfigDialogProps) {
  const isEdit = !!endpoint;
  const createMutation = useCreateOracleEndpoint();
  const updateMutation = useUpdateOracleEndpoint();
  const testEndpoint = useTestOracleEndpoint();

  const [form, setForm] = useState<OracleFusionEndpointCreate>({ ...DEFAULT_FORM });
  const [fieldMappingsJson, setFieldMappingsJson] = useState('{}');
  const [jsonError, setJsonError] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ status: string; message?: string } | null>(null);

  // Available templates for the entity code
  const templates = entityCode ? getTemplatesForEntity(entityCode) : [];
  const [selectedTemplateIdx, setSelectedTemplateIdx] = useState(0);

  const applyTemplate = useCallback((tpl: EndpointTemplate) => {
    setForm(prev => ({
      ...prev,
      endpoint_code: tpl.endpoint_code,
      endpoint_name: tpl.endpoint_name,
      description: tpl.description,
      protocol: tpl.protocol,
      rest_endpoint_url: tpl.rest_endpoint_url,
      rest_method: tpl.rest_method,
      clientdata_table_name: tpl.clientdata_table_name,
      load_sequence: tpl.load_sequence,
    }));
  }, []);

  // Populate form when dialog opens
  useEffect(() => {
    if (endpoint) {
      // Edit mode — populate from existing endpoint
      setForm({
        endpoint_code: endpoint.endpoint_code,
        endpoint_name: endpoint.endpoint_name,
        description: endpoint.description ?? null,
        project_id: endpoint.project_id ?? projectId,
        erp_system_id: endpoint.erp_system_id ?? erpSystemId,
        erp_module_id: endpoint.erp_module_id ?? erpModuleId,
        entity_type_id: endpoint.entity_type_id ?? entityTypeId,
        entity_sub_type_id: endpoint.entity_sub_type_id ?? null,
        protocol: (endpoint.protocol as 'REST' | 'SOAP') ?? 'REST',
        rest_endpoint_url: endpoint.rest_endpoint_url ?? null,
        rest_method: endpoint.rest_method ?? 'POST',
        soap_service_url: endpoint.soap_service_url ?? null,
        soap_operation: endpoint.soap_operation ?? null,
        soap_namespace: endpoint.soap_namespace ?? null,
        clientdata_table_name: endpoint.clientdata_table_name,
        clientdata_schema_name: endpoint.clientdata_schema_name ?? 'public',
        field_mapping_version: endpoint.field_mapping_version ?? 'v1',
        field_mappings: endpoint.field_mappings ?? {},
        reference_data_joins: endpoint.reference_data_joins ?? null,
        batch_size: endpoint.batch_size ?? 100,
        max_parallel_threads: endpoint.max_parallel_threads ?? 5,
        retry_count: endpoint.retry_count ?? 3,
        retry_delay_seconds: endpoint.retry_delay_seconds ?? 5,
        timeout_seconds: endpoint.timeout_seconds ?? 300,
        load_sequence: endpoint.load_sequence ?? null,
        is_active: endpoint.is_active,
        is_test_mode: endpoint.is_test_mode,
      });
      setFieldMappingsJson(JSON.stringify(endpoint.field_mappings ?? {}, null, 2));
    } else {
      // Create mode — set defaults with context IDs
      const base: OracleFusionEndpointCreate = {
        ...DEFAULT_FORM,
        project_id: projectId,
        erp_system_id: erpSystemId,
        erp_module_id: erpModuleId,
        entity_type_id: entityTypeId,
      };

      // Pre-populate from first template if available
      const tpls = entityCode ? getTemplatesForEntity(entityCode) : [];
      if (tpls.length > 0) {
        const tpl = tpls[0];
        base.endpoint_code = tpl.endpoint_code;
        base.endpoint_name = tpl.endpoint_name;
        base.description = tpl.description;
        base.protocol = tpl.protocol;
        base.rest_endpoint_url = tpl.rest_endpoint_url;
        base.rest_method = tpl.rest_method;
        base.clientdata_table_name = tpl.clientdata_table_name;
        base.load_sequence = tpl.load_sequence;
      }

      setForm(base);
      setFieldMappingsJson('{}');
      setSelectedTemplateIdx(0);
    }
    setJsonError(null);
    setTestResult(null);
  }, [endpoint, projectId, erpSystemId, erpModuleId, entityTypeId, entityCode, open]);

  const set = useCallback(<K extends keyof OracleFusionEndpointCreate>(key: K, value: OracleFusionEndpointCreate[K]) => {
    setForm(prev => ({ ...prev, [key]: value }));
  }, []);

  const handleFieldMappingsChange = useCallback((value: string) => {
    setFieldMappingsJson(value);
    try {
      const parsed = JSON.parse(value);
      setForm(prev => ({ ...prev, field_mappings: parsed }));
      setJsonError(null);
    } catch {
      setJsonError('Invalid JSON');
    }
  }, []);

  const isSaving = createMutation.isPending || updateMutation.isPending;

  const handleSave = useCallback(() => {
    if (jsonError) return;
    if (isEdit && endpoint) {
      updateMutation.mutate({ id: endpoint.id, data: form }, {
        onSuccess: () => onOpenChange(false),
      });
    } else {
      createMutation.mutate(form, {
        onSuccess: () => onOpenChange(false),
      });
    }
  }, [isEdit, endpoint, form, jsonError, createMutation, updateMutation, onOpenChange]);

  const handleTest = useCallback(() => {
    if (!endpoint) return;
    setTestResult({ status: 'testing' });
    testEndpoint.mutate({ endpointId: endpoint.id }, {
      onSuccess: () => setTestResult({ status: 'success', message: 'Endpoint test passed' }),
      onError: (err) => setTestResult({ status: 'error', message: String(err) }),
    });
  }, [endpoint, testEndpoint]);

  const isValid = form.endpoint_code.trim() !== ''
    && form.endpoint_name.trim() !== ''
    && form.clientdata_table_name.trim() !== ''
    && !jsonError;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit' : 'Configure'} Endpoint</DialogTitle>
          <DialogDescription>
            {isEdit ? 'Update endpoint configuration and field mappings.' : 'Configure a new Oracle Fusion endpoint for data loading.'}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-5 py-2">
          {/* ── Endpoint Template Selector (create mode only) ── */}
          {!isEdit && templates.length > 1 && (
            <fieldset className="space-y-2">
              <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Endpoint Template</legend>
              <div className="flex flex-wrap gap-1.5">
                {templates.map((tpl, idx) => (
                  <button
                    key={tpl.endpoint_code}
                    type="button"
                    onClick={() => { setSelectedTemplateIdx(idx); applyTemplate(tpl); }}
                    className={`px-2.5 py-1 rounded-md text-[11px] font-medium border transition-colors ${
                      selectedTemplateIdx === idx
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-muted/30 text-muted-foreground border-border hover:bg-muted/50'
                    }`}
                  >
                    {tpl.rest_method} — {tpl.endpoint_name.replace(/^.+— /, '')}
                  </button>
                ))}
              </div>
              <p className="text-[10px] text-muted-foreground">
                Select an operation template. Values are pre-filled from Oracle Fusion REST API docs.
              </p>
            </fieldset>
          )}

          {/* ── Basic Info ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Basic Info</legend>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label htmlFor="ep-code" className="text-xs">Endpoint Code *</Label>
                <Input id="ep-code" value={form.endpoint_code} onChange={e => set('endpoint_code', e.target.value)}
                  placeholder="e.g. SUPPLIERS_REST_V1" className="mt-1 font-mono text-sm" disabled={isEdit} />
              </div>
              <div>
                <Label htmlFor="ep-name" className="text-xs">Endpoint Name *</Label>
                <Input id="ep-name" value={form.endpoint_name} onChange={e => set('endpoint_name', e.target.value)}
                  placeholder="e.g. Suppliers Import (REST)" className="mt-1" />
              </div>
              <div className="col-span-2">
                <Label htmlFor="ep-desc" className="text-xs">Description</Label>
                <Input id="ep-desc" value={form.description ?? ''} onChange={e => set('description', e.target.value || null)}
                  placeholder="Optional description" className="mt-1" />
              </div>
            </div>
          </fieldset>

          {/* ── Protocol ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Protocol</legend>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label htmlFor="ep-protocol" className="text-xs">Protocol *</Label>
                <Select value={form.protocol} onValueChange={v => set('protocol', v as 'REST' | 'SOAP')}>
                  <SelectTrigger id="ep-protocol" className="mt-1"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {PROTOCOLS.map(p => <SelectItem key={p} value={p}>{p}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* REST-specific fields */}
            {form.protocol === 'REST' && (
              <div className="grid grid-cols-2 gap-3">
                <div className="col-span-2">
                  <Label htmlFor="ep-rest-url" className="text-xs">REST Endpoint URL</Label>
                  <Input id="ep-rest-url" value={form.rest_endpoint_url ?? ''} onChange={e => set('rest_endpoint_url', e.target.value || null)}
                    placeholder="e.g. /fscmRestApi/resources/11.13.18.05/suppliers" className="mt-1 font-mono text-sm" />
                </div>
                <div>
                  <Label htmlFor="ep-rest-method" className="text-xs">HTTP Method</Label>
                  <Select value={form.rest_method ?? 'POST'} onValueChange={v => set('rest_method', v)}>
                    <SelectTrigger id="ep-rest-method" className="mt-1"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {REST_METHODS.map(m => <SelectItem key={m} value={m}>{m}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            )}

            {/* SOAP-specific fields */}
            {form.protocol === 'SOAP' && (
              <div className="grid grid-cols-2 gap-3">
                <div className="col-span-2">
                  <Label htmlFor="ep-soap-url" className="text-xs">SOAP Service URL</Label>
                  <Input id="ep-soap-url" value={form.soap_service_url ?? ''} onChange={e => set('soap_service_url', e.target.value || null)}
                    placeholder="e.g. https://host/fscmService/SuppliersService" className="mt-1 font-mono text-sm" />
                </div>
                <div>
                  <Label htmlFor="ep-soap-op" className="text-xs">SOAP Operation</Label>
                  <Input id="ep-soap-op" value={form.soap_operation ?? ''} onChange={e => set('soap_operation', e.target.value || null)}
                    placeholder="e.g. importBulkData" className="mt-1" />
                </div>
                <div>
                  <Label htmlFor="ep-soap-ns" className="text-xs">SOAP Namespace</Label>
                  <Input id="ep-soap-ns" value={form.soap_namespace ?? ''} onChange={e => set('soap_namespace', e.target.value || null)}
                    placeholder="e.g. http://xmlns.oracle.com/..." className="mt-1 font-mono text-sm" />
                </div>
              </div>
            )}
          </fieldset>

          {/* ── Data Source ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Data Source</legend>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label htmlFor="ep-table" className="text-xs">Client Data Table *</Label>
                <Input id="ep-table" value={form.clientdata_table_name} onChange={e => set('clientdata_table_name', e.target.value)}
                  placeholder="e.g. stg_suppliers" className="mt-1 font-mono text-sm" />
              </div>
              <div>
                <Label htmlFor="ep-schema" className="text-xs">Schema Name</Label>
                <Input id="ep-schema" value={form.clientdata_schema_name ?? 'public'} onChange={e => set('clientdata_schema_name', e.target.value || 'public')}
                  placeholder="public" className="mt-1 font-mono text-sm" />
              </div>
            </div>
          </fieldset>

          {/* ── Field Mappings ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Field Mappings</legend>
            <div>
              <Label htmlFor="ep-mappings" className="text-xs">
                Mapping JSON {jsonError && <span className="text-red-500 ml-2">{jsonError}</span>}
              </Label>
              <Textarea
                id="ep-mappings"
                value={fieldMappingsJson}
                onChange={e => handleFieldMappingsChange(e.target.value)}
                className={`mt-1 font-mono text-xs min-h-[120px] ${jsonError ? 'border-red-400' : ''}`}
                placeholder='{ "source_column": "target_field", ... }'
              />
              <p className="text-[10px] text-muted-foreground mt-1">
                Map source columns to Oracle Fusion fields. Use JSON format.
              </p>
            </div>
          </fieldset>

          {/* ── Load Configuration ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Load Configuration</legend>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <Label htmlFor="ep-batch" className="text-xs">Batch Size</Label>
                <Input id="ep-batch" type="number" value={form.batch_size ?? 100}
                  onChange={e => set('batch_size', Number(e.target.value) || 100)} className="mt-1" />
              </div>
              <div>
                <Label htmlFor="ep-threads" className="text-xs">Parallel Threads</Label>
                <Input id="ep-threads" type="number" value={form.max_parallel_threads ?? 5}
                  onChange={e => set('max_parallel_threads', Number(e.target.value) || 5)} className="mt-1" />
              </div>
              <div>
                <Label htmlFor="ep-timeout" className="text-xs">Timeout (sec)</Label>
                <Input id="ep-timeout" type="number" value={form.timeout_seconds ?? 300}
                  onChange={e => set('timeout_seconds', Number(e.target.value) || 300)} className="mt-1" />
              </div>
              <div>
                <Label htmlFor="ep-retries" className="text-xs">Retry Count</Label>
                <Input id="ep-retries" type="number" value={form.retry_count ?? 3}
                  onChange={e => set('retry_count', Number(e.target.value) || 3)} className="mt-1" />
              </div>
              <div>
                <Label htmlFor="ep-retry-delay" className="text-xs">Retry Delay (sec)</Label>
                <Input id="ep-retry-delay" type="number" value={form.retry_delay_seconds ?? 5}
                  onChange={e => set('retry_delay_seconds', Number(e.target.value) || 5)} className="mt-1" />
              </div>
              <div>
                <Label htmlFor="ep-sequence" className="text-xs">Load Sequence</Label>
                <Input id="ep-sequence" type="number" value={form.load_sequence ?? ''}
                  onChange={e => set('load_sequence', e.target.value ? Number(e.target.value) : null)} className="mt-1"
                  placeholder="Auto" />
              </div>
            </div>
          </fieldset>

          {/* ── Status Toggles ── */}
          <fieldset className="space-y-3">
            <legend className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">Status</legend>
            <div className="flex items-center gap-6">
              <div className="flex items-center gap-2">
                <Switch id="ep-active" checked={form.is_active ?? true} onCheckedChange={v => set('is_active', v)} />
                <Label htmlFor="ep-active" className="text-xs cursor-pointer">Active</Label>
              </div>
              <div className="flex items-center gap-2">
                <Switch id="ep-test-mode" checked={form.is_test_mode ?? false} onCheckedChange={v => set('is_test_mode', v)} />
                <Label htmlFor="ep-test-mode" className="text-xs cursor-pointer">Test Mode</Label>
              </div>
            </div>
          </fieldset>

          {/* ── Test Endpoint (edit mode only) ── */}
          {isEdit && (
            <div className="flex items-center gap-3 pt-1">
              <Button variant="outline" size="sm" className="h-8 text-xs gap-1.5"
                onClick={handleTest} disabled={testEndpoint.isPending}>
                {testEndpoint.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Plug className="w-3.5 h-3.5" />}
                Test Endpoint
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
        </div>

        <DialogFooter className="gap-2">
          <Button variant="ghost" size="sm" onClick={() => onOpenChange(false)} disabled={isSaving}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={!isValid || isSaving}>
            {isSaving && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Endpoint'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export default EndpointConfigDialog;
