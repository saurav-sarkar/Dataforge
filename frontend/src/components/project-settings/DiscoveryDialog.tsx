// ============================================================================
// DataForge AI — Oracle Endpoint Discovery Dialog
// Lets users initiate endpoint discovery from a saved Oracle credential.
// Features: configurable REST version, URL preview, live 2-line ticker.
// ============================================================================

import { useState, useEffect, useCallback, useRef } from 'react';
import { Download, Loader2, Radar, CheckCircle2, XCircle, AlertTriangle } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from '@/components/ui/dialog';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { Progress } from '@/components/ui/progress';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';

import {
  useStartDiscovery, useDiscoveryRunPolling, useCancelDiscovery,
} from '@/hooks/useOracleDiscovery';
import { discoveryApi } from '@/lib/oracle-discovery-api';

import type { OracleAPIConfigResponse } from '@/lib/project-types';

// ─── Props ──────────────────────────────────────────────────────────────────

interface DiscoveryDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  configs: OracleAPIConfigResponse[];
}

type DiscoveryType = 'rest' | 'soap' | 'both';

const TERMINAL_STATUSES = ['completed', 'review_pending', 'failed', 'cancelled'];
const DEFAULT_REST_VERSION = '11.13.18.05';
const API_FAMILIES = ['fscmRestApi', 'hcmRestApi', 'crmRestApi'];

/** Strip "login-" prefix from Oracle SSO URLs to get the REST API base URL */
function normalizeOracleUrl(url: string): string {
  return url.replace(/^(https?:\/\/)login-/, '$1');
}

// ─── Component ──────────────────────────────────────────────────────────────

export function DiscoveryDialog({ open, onOpenChange, projectId, configs }: DiscoveryDialogProps) {
  // Only show configs that have been successfully tested
  const testedConfigs = configs.filter(c => c.last_test_status === 'SUCCESS');

  const [selectedConfigId, setSelectedConfigId] = useState<string>('');
  const [discoveryType, setDiscoveryType] = useState<DiscoveryType>('rest');
  const [restVersion, setRestVersion] = useState<string>(DEFAULT_REST_VERSION);
  const [runId, setRunId] = useState<string | null>(null);

  // Live ticker state — keeps last 2 messages
  const [messageHistory, setMessageHistory] = useState<string[]>([]);
  const lastMessageRef = useRef<string | null>(null);

  const startDiscovery = useStartDiscovery();
  const cancelDiscovery = useCancelDiscovery();

  // Poll discovery run — keep polling unless we've seen a terminal status
  const [seenTerminal, setSeenTerminal] = useState(false);
  const isPolling = !!runId && !seenTerminal;
  const { data: pollData } = useDiscoveryRunPolling(runId ?? undefined, isPolling);

  const status = pollData?.status ?? null;
  const isTerminal = status ? TERMINAL_STATUSES.includes(status) : false;

  // Stop polling once we detect a terminal status
  useEffect(() => {
    if (isTerminal && !seenTerminal) setSeenTerminal(true);
  }, [isTerminal, seenTerminal]);

  // Push new status messages into the ticker history
  useEffect(() => {
    const msg = pollData?.status_message;
    if (msg && msg !== lastMessageRef.current) {
      lastMessageRef.current = msg;
      setMessageHistory(prev => [msg, ...prev].slice(0, 2));
    }
  }, [pollData?.status_message]);

  // Auto-select if only one tested config
  useEffect(() => {
    if (open && testedConfigs.length === 1 && !selectedConfigId) {
      setSelectedConfigId(testedConfigs[0].id);
    }
  }, [open, testedConfigs, selectedConfigId]);

  // Default restVersion from selected credential
  const selectedConfig = configs.find(c => c.id === selectedConfigId);
  useEffect(() => {
    if (selectedConfig) {
      setRestVersion(selectedConfig.rest_api_version || DEFAULT_REST_VERSION);
    }
  }, [selectedConfig]);

  // Reset state when dialog closes
  useEffect(() => {
    if (!open) {
      setSelectedConfigId(testedConfigs.length === 1 ? testedConfigs[0]?.id ?? '' : '');
      setDiscoveryType('rest');
      setRestVersion(DEFAULT_REST_VERSION);
      setRunId(null);
      setSeenTerminal(false);
      setMessageHistory([]);
      lastMessageRef.current = null;
      startDiscovery.reset();
    }
  }, [open]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleStart = useCallback(() => {
    if (!selectedConfig) return;

    startDiscovery.mutate(
      {
        project_id: projectId,
        oracle_config_id: selectedConfig.id,
        pod_base_url: selectedConfig.instance_url,
        auth_type: selectedConfig.auth_type,
        username: selectedConfig.username ?? undefined,
        discovery_type: discoveryType,
        rest_version: restVersion,
      },
      {
        onSuccess: (run) => {
          setRunId(run.id);
        },
      },
    );
  }, [selectedConfig, projectId, discoveryType, restVersion, startDiscovery]);

  const handleCancel = useCallback(() => {
    if (runId) cancelDiscovery.mutate(runId);
  }, [runId, cancelDiscovery]);

  const handleClose = useCallback(() => {
    onOpenChange(false);
  }, [onOpenChange]);

  // ── Render helpers ──────────────────────────────────────────────────────

  const renderConfigSelect = () => (
    <div className="space-y-3">
      <div className="space-y-1.5">
        <Label className="text-xs font-medium">Oracle Credential</Label>
        {testedConfigs.length === 0 ? (
          <p className="text-xs text-muted-foreground">
            No tested credentials available. Test a credential first.
          </p>
        ) : (
          <Select value={selectedConfigId} onValueChange={setSelectedConfigId}>
            <SelectTrigger className="h-8 text-xs">
              <SelectValue placeholder="Select a credential..." />
            </SelectTrigger>
            <SelectContent>
              {testedConfigs.map(cfg => (
                <SelectItem key={cfg.id} value={cfg.id} className="text-xs">
                  <span className="truncate">{cfg.config_name} — {cfg.environment}</span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        )}
      </div>

      <div className="space-y-1.5">
        <Label className="text-xs font-medium">Discovery Type</Label>
        <Select value={discoveryType} onValueChange={v => setDiscoveryType(v as DiscoveryType)}>
          <SelectTrigger className="h-8 text-xs">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="rest" className="text-xs">REST APIs only</SelectItem>
            <SelectItem value="soap" className="text-xs">SOAP Services only</SelectItem>
            <SelectItem value="both" className="text-xs">Both REST &amp; SOAP</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* REST API Version */}
      <div className="space-y-1.5">
        <Label className="text-xs font-medium">REST API Version</Label>
        <Input
          value={restVersion}
          onChange={e => setRestVersion(e.target.value)}
          placeholder="11.13.18.05"
          className="h-8 text-xs font-mono"
        />
      </div>

      {/* Credential Info */}
      {selectedConfig && (
        <div className="rounded-md border p-2 bg-muted/30 space-y-0.5">
          <p className="text-[11px] text-muted-foreground truncate">
            <span className="font-medium text-foreground">Instance:</span> {selectedConfig.instance_url}
          </p>
          <p className="text-[11px] text-muted-foreground">
            <span className="font-medium text-foreground">Auth:</span> {selectedConfig.auth_type}
            {selectedConfig.username ? ` (${selectedConfig.username})` : ''}
          </p>
        </div>
      )}

      {/* Discovery URL Preview */}
      {selectedConfig && restVersion && (discoveryType === 'rest' || discoveryType === 'both') && (() => {
        const baseUrl = normalizeOracleUrl(selectedConfig.instance_url);
        const isNormalized = baseUrl !== selectedConfig.instance_url;
        return (
          <div className="space-y-1">
            <Label className="text-[10px] font-medium text-muted-foreground uppercase tracking-wider">Discovery URLs</Label>
            {isNormalized && (
              <p className="text-[10px] text-amber-600 dark:text-amber-400">
                Note: "login-" prefix stripped — REST APIs use {baseUrl}
              </p>
            )}
            <div className="rounded-md border p-2 bg-muted/20 space-y-0.5">
              {API_FAMILIES.map(family => (
                <p key={family} className="text-[10px] font-mono text-muted-foreground truncate">
                  {baseUrl}/{family}/resources/{restVersion}/describe
                </p>
              ))}
            </div>
          </div>
        );
      })()}
    </div>
  );

  const renderProgress = () => {
    if (!pollData) {
      return (
        <div className="flex items-center justify-center py-4">
          <Loader2 className="w-4 h-4 animate-spin text-muted-foreground" />
          <span className="ml-2 text-sm text-muted-foreground">Starting discovery...</span>
        </div>
      );
    }

    const pct = pollData.progress_pct ?? 0;
    const [currentMsg, prevMsg] = messageHistory;

    return (
      <div className="space-y-2.5">
        <div className="flex items-center gap-2">
          {status === 'failed' ? (
            <XCircle className="w-4 h-4 text-red-500 shrink-0" />
          ) : status === 'cancelled' ? (
            <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0" />
          ) : isTerminal ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
          ) : (
            <Loader2 className="w-4 h-4 animate-spin text-blue-500 shrink-0" />
          )}
          <span className="text-sm font-medium">
            {status === 'failed' ? 'Discovery Failed' :
             status === 'cancelled' ? 'Discovery Cancelled' :
             isTerminal ? 'Discovery Complete' :
             'Discovering Endpoints...'}
          </span>
          <Badge variant="outline" className="text-[10px] ml-auto">{Math.round(pct)}%</Badge>
        </div>

        <Progress value={pct} className="h-1.5" />

        {/* Live 2-line activity ticker */}
        {currentMsg && (
          <div className="rounded-md border p-2 bg-muted/20 overflow-hidden">
            <div className="flex items-center gap-1.5 mb-0.5">
              <span className="text-[10px] font-medium text-muted-foreground uppercase tracking-wider">Activity</span>
              {!isTerminal && (
                <span className="relative flex h-1.5 w-1.5">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-blue-500" />
                </span>
              )}
            </div>
            <p
              key={currentMsg}
              className="text-xs text-foreground truncate animate-in slide-in-from-bottom-1 duration-300"
            >
              {currentMsg}
            </p>
            {prevMsg && (
              <p className="text-xs text-muted-foreground/60 truncate mt-0.5">
                {prevMsg}
              </p>
            )}
          </div>
        )}

        {/* Summary counts — compact 3-col grid */}
        {(pollData.total_resources_found > 0 || isTerminal) && (
          <div className="grid grid-cols-3 gap-1.5">
            <SummaryItem label="Found" value={pollData.total_resources_found} />
            <SummaryItem label="New" value={pollData.new_resources} color="text-emerald-500" />
            <SummaryItem label="Updated" value={pollData.updated_resources} color="text-blue-500" />
            <SummaryItem label="Unchanged" value={pollData.unchanged_resources} color="text-muted-foreground" />
            {pollData.deprecated_resources > 0 && (
              <SummaryItem label="Deprecated" value={pollData.deprecated_resources} color="text-amber-500" />
            )}
            {pollData.errors_count > 0 && (
              <SummaryItem label="Errors" value={pollData.errors_count} color="text-red-500" />
            )}
          </div>
        )}

        {/* Error details for failed runs */}
        {status === 'failed' && pollData.status_message && (
          <div className="rounded-md border border-red-200 bg-red-50 dark:bg-red-950/20 dark:border-red-900 p-2">
            <p className="text-xs text-red-600 dark:text-red-400 line-clamp-3">{pollData.status_message}</p>
          </div>
        )}

        {/* Duration */}
        {pollData.duration_seconds != null && isTerminal && (
          <p className="text-[11px] text-muted-foreground">
            Completed in {pollData.duration_seconds.toFixed(1)}s
          </p>
        )}
      </div>
    );
  };

  // ── Main render ─────────────────────────────────────────────────────────

  const hasStarted = !!runId;
  const canStart = !!selectedConfigId && !startDiscovery.isPending;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md max-h-[85vh] flex flex-col p-5 gap-3">
        <DialogHeader className="space-y-1">
          <DialogTitle className="flex items-center gap-2 text-sm">
            <Radar className="w-4 h-4 text-blue-500" />
            Endpoint Discovery
          </DialogTitle>
          <DialogDescription className="text-[11px]">
            Discover Oracle Fusion REST/SOAP endpoints from your connected instance.
          </DialogDescription>
        </DialogHeader>

        <div className="overflow-y-auto min-h-0 flex-1">
          {!hasStarted ? renderConfigSelect() : renderProgress()}
        </div>

        <DialogFooter className="gap-2 pt-1">
          {!hasStarted ? (
            <>
              <Button variant="outline" size="sm" className="h-7 text-xs" onClick={handleClose}>
                Cancel
              </Button>
              <Button
                size="sm" className="h-7 text-xs gap-1.5"
                onClick={handleStart}
                disabled={!canStart}
              >
                {startDiscovery.isPending && <Loader2 className="w-3 h-3 animate-spin" />}
                <Radar className="w-3 h-3" />
                Start Discovery
              </Button>
            </>
          ) : isTerminal ? (
            <>
              {status === 'failed' && (
                <Button
                  variant="outline" size="sm" className="h-7 text-xs"
                  onClick={() => { setRunId(null); setSeenTerminal(false); setMessageHistory([]); lastMessageRef.current = null; startDiscovery.reset(); }}
                >
                  Retry
                </Button>
              )}
              {pollData && pollData.total_resources_found > 0 && (
                <Button
                  variant="outline" size="sm" className="h-7 text-xs gap-1"
                  onClick={() => { if (runId) discoveryApi.exportResultsCsv(runId); }}
                >
                  <Download className="w-3 h-3" />
                  Export CSV
                </Button>
              )}
              <Button size="sm" className="h-7 text-xs" onClick={handleClose}>
                Close
              </Button>
            </>
          ) : (
            <Button
              variant="outline" size="sm" className="h-7 text-xs"
              onClick={handleCancel}
              disabled={cancelDiscovery.isPending}
            >
              {cancelDiscovery.isPending && <Loader2 className="w-3 h-3 animate-spin mr-1" />}
              Cancel Discovery
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Summary stat item (compact) ────────────────────────────────────────────

function SummaryItem({ label, value, color }: { label: string; value: number; color?: string }) {
  return (
    <div className="rounded border px-2 py-1.5 text-center">
      <p className={`text-sm font-semibold leading-tight ${color ?? 'text-foreground'}`}>{value}</p>
      <p className="text-[9px] text-muted-foreground leading-tight">{label}</p>
    </div>
  );
}
