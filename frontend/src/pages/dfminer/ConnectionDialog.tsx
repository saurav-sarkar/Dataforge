// ============================================================================
// DFMiner — Universal Connection Dialog
// Supports all source system types: Oracle Fusion, PostgreSQL, MSSQL, etc.
// Oracle Fusion: import from existing configs or manual setup
// Others: hostname/port/database form
// ============================================================================

import { useState, useEffect, useRef, useCallback } from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  Loader2, Plug, CheckCircle2, XCircle, Trash2, Globe, Plus,
  Pickaxe, Clock, Shield, Network, Key, Database, Server, Brain,
  Eye, EyeOff, ChevronDown, ChevronUp,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useDFMinerConnections,
  useDFMinerOracleConfigs,
  useCreateDFMinerConnectionFromConfig,
  useCreateDFMinerConnection,
  useDeleteDFMinerConnection,
  useTestDFMinerConnection,
  useUpdateDFMinerConnection,
  useSetupDFMinerBip,
  useVerifyDFMinerBip,
  useSetupMFA,
  useVerifyMFA,
  useDisableMFA,
} from '@/hooks/useDFMiner'
import type {
  ConnectorType,
  ConnectionCreate,
  ConnectionTestResponse,
  OracleConfigSummary,
  BIPSetupResponse,
  MFASetupResponse,
} from '@/lib/dfminer-types'
import {
  CONNECTOR_TYPE_LABELS,
  CONNECTOR_ADAPTER_DEFAULTS,
  DIRECT_DB_TYPES,
  DEFAULT_PORTS,
} from '@/lib/dfminer-types'
import { DATA_SOURCE_LABELS, DATA_SOURCE_COLORS } from '@/lib/dfminer-constants'
import { dfminerAiApi } from '@/lib/dfminer-api'

interface ConnectionDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  connectionId: string | null
  onCreated?: (id: string) => void
}

export default function ConnectionDialog({
  open,
  onOpenChange,
  connectionId,
  onCreated,
}: ConnectionDialogProps) {
  const { data: connections } = useDFMinerConnections()
  const { data: oracleConfigs, isLoading: loadingConfigs } = useDFMinerOracleConfigs()
  const createFromConfigMutation = useCreateDFMinerConnectionFromConfig()
  const createMutation = useCreateDFMinerConnection()
  const deleteMutation = useDeleteDFMinerConnection()
  const testMutation = useTestDFMinerConnection()
  const updateMutation = useUpdateDFMinerConnection()
  const bipSetupMutation = useSetupDFMinerBip()
  const bipVerifyMutation = useVerifyDFMinerBip()
  const mfaSetupMutation = useSetupMFA()
  const mfaVerifyMutation = useVerifyMFA()
  const mfaDisableMutation = useDisableMFA()

  const [testResult, setTestResult] = useState<ConnectionTestResponse | null>(null)
  const [bipResult, setBipResult] = useState<BIPSetupResponse | null>(null)
  const [bipDataSource, setBipDataSource] = useState('ApplicationDB_FSCM')
  const [mfaResult, setMfaResult] = useState<MFASetupResponse | null>(null)
  const [mfaCode, setMfaCode] = useState('')
  const [vannaStatus, setVannaStatus] = useState<'idle' | 'training' | 'success' | 'failed'>('idle')
  const vannaTimerRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const pollVannaStatus = useCallback((taskId: string) => {
    setVannaStatus('training')
    const poll = setInterval(async () => {
      try {
        const res = await dfminerAiApi.trainingTaskStatus(taskId)
        if (res.status === 'SUCCESS') {
          clearInterval(poll)
          setVannaStatus('success')
          toast.success('AI training complete — Vanna is ready')
        } else if (res.status === 'FAILURE') {
          clearInterval(poll)
          setVannaStatus('failed')
        }
      } catch {
        clearInterval(poll)
        setVannaStatus('failed')
      }
    }, 3000)
    vannaTimerRef.current = poll
  }, [])

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      if (vannaTimerRef.current) clearInterval(vannaTimerRef.current)
    }
  }, [])

  const [proxyUrl, setProxyUrl] = useState('')
  const [proxyUsername, setProxyUsername] = useState('')
  const [proxyPassword, setProxyPassword] = useState('')

  // Create mode state
  const [createTab, setCreateTab] = useState<'oracle' | 'database'>('oracle')
  const [newConnectorType, setNewConnectorType] = useState<ConnectorType>('POSTGRESQL')
  const [newName, setNewName] = useState('')
  const [newHostname, setNewHostname] = useState('')
  const [newPort, setNewPort] = useState<number | ''>('')
  const [newDatabase, setNewDatabase] = useState('')
  const [newSchema, setNewSchema] = useState('')
  const [newUsername, setNewUsername] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [newEnvironment, setNewEnvironment] = useState<'DEV' | 'TEST' | 'UAT' | 'PROD'>('DEV')

  // Manual Oracle Fusion form state
  const [showManualOracle, setShowManualOracle] = useState(false)
  const [oracleName, setOracleName] = useState('')
  const [oraclePodUrl, setOraclePodUrl] = useState('')
  const [oracleEnvironment, setOracleEnvironment] = useState<'DEV' | 'TEST' | 'UAT' | 'PROD'>('DEV')
  const [oracleAuthType, setOracleAuthType] = useState<'BASIC' | 'OAUTH'>('BASIC')
  const [oracleUsername, setOracleUsername] = useState('')
  const [oraclePassword, setOraclePassword] = useState('')
  const [showOraclePassword, setShowOraclePassword] = useState(false)
  const [oracleOAuthClientId, setOracleOAuthClientId] = useState('')
  const [oracleOAuthClientSecret, setOracleOAuthClientSecret] = useState('')
  const [oracleOAuthTokenUrl, setOracleOAuthTokenUrl] = useState('')
  const [oracleOAuthScope, setOracleOAuthScope] = useState('')
  const [showOracleSecret, setShowOracleSecret] = useState(false)

  const existing = connections?.find(c => c.id === connectionId)
  const isEdit = !!existing

  useEffect(() => {
    if (existing?.bip_data_source) setBipDataSource(existing.bip_data_source)
  }, [existing?.bip_data_source])

  // Reset create state when dialog opens
  useEffect(() => {
    if (open && !isEdit) {
      setNewName('')
      setNewHostname('')
      setNewPort('')
      setNewDatabase('')
      setNewSchema('')
      setNewUsername('')
      setNewPassword('')
      setNewEnvironment('DEV')
      setTestResult(null)
      // Reset manual Oracle form
      setShowManualOracle(false)
      setOracleName('')
      setOraclePodUrl('')
      setOracleEnvironment('DEV')
      setOracleAuthType('BASIC')
      setOracleUsername('')
      setOraclePassword('')
      setShowOraclePassword(false)
      setOracleOAuthClientId('')
      setOracleOAuthClientSecret('')
      setOracleOAuthTokenUrl('')
      setOracleOAuthScope('')
      setShowOracleSecret(false)
    }
  }, [open, isEdit])

  // Update default port when connector type changes
  useEffect(() => {
    const defPort = DEFAULT_PORTS[newConnectorType]
    if (defPort) setNewPort(defPort)
  }, [newConnectorType])

  const connectedConfigIds = new Set(connections?.map(c => c.oracle_config_id).filter(Boolean) ?? [])

  const handleImport = (config: OracleConfigSummary) => {
    createFromConfigMutation.mutate(
      { oracle_config_id: config.id },
      {
        onSuccess: (conn) => {
          toast.success(`Connection "${conn.name}" created from ${config.config_name}`)
          onCreated?.(conn.id)
          onOpenChange(false)
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handleCreateOracleFusion = () => {
    if (!oracleName || !oraclePodUrl || !oracleUsername || !oraclePassword) {
      toast.error('Name, Pod URL, username, and password are required')
      return
    }
    const payload: ConnectionCreate = {
      name: oracleName,
      connector_type: 'ORACLE_FUSION',
      adapter_type: 'BIP_SOAP',
      pod_url: oraclePodUrl,
      environment: oracleEnvironment,
      username: oracleUsername,
      password: oraclePassword,
    }
    if (oracleAuthType === 'OAUTH') {
      payload.oauth = {
        oauth_client_id: oracleOAuthClientId || null,
        oauth_client_secret: oracleOAuthClientSecret || null,
        oauth_token_url: oracleOAuthTokenUrl || null,
        oauth_scope: oracleOAuthScope || null,
      }
    }
    createMutation.mutate(payload, {
      onSuccess: (conn) => {
        toast.success(`Oracle Fusion connection "${conn.name}" created`)
        onCreated?.(conn.id)
        onOpenChange(false)
      },
      onError: (err) => toast.error(err.message),
    })
  }

  const handleCreateDB = () => {
    if (!newName || !newHostname || !newUsername || !newPassword) {
      toast.error('Name, hostname, username, and password are required')
      return
    }
    createMutation.mutate(
      {
        name: newName,
        connector_type: newConnectorType,
        adapter_type: CONNECTOR_ADAPTER_DEFAULTS[newConnectorType],
        hostname: newHostname,
        port: newPort || undefined,
        database_name: newDatabase || undefined,
        schema_name: newSchema || undefined,
        environment: newEnvironment,
        username: newUsername,
        password: newPassword,
      },
      {
        onSuccess: (conn) => {
          toast.success(`Connection "${conn.name}" created`)
          onCreated?.(conn.id)
          onOpenChange(false)
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handleTest = () => {
    if (!existing) return
    setTestResult(null)
    setVannaStatus('idle')
    if (vannaTimerRef.current) clearInterval(vannaTimerRef.current)
    testMutation.mutate(existing.id, {
      onSuccess: (res) => {
        setTestResult(res)
        if (res.success && res.vanna_training_task_id) {
          pollVannaStatus(res.vanna_training_task_id)
        }
      },
      onError: (err) => toast.error(err.message),
    })
  }

  const handleDelete = () => {
    if (!existing) return
    deleteMutation.mutate(existing.id, {
      onSuccess: () => {
        toast.success('Connection deleted')
        onOpenChange(false)
      },
      onError: (err) => toast.error(err.message),
    })
  }

  const handleBipSetup = (force = false) => {
    if (!existing) return
    setBipResult(null)
    bipSetupMutation.mutate(
      {
        id: existing.id,
        data: {
          data_source: bipDataSource as 'ApplicationDB_FSCM' | 'ApplicationDB_HCM' | 'ApplicationDB_CRM',
          force,
        },
      },
      {
        onSuccess: (res) => {
          setBipResult(res)
          if (res.success) toast.success(res.message)
          else toast.error(res.message)
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handleBipVerify = () => {
    if (!existing) return
    setBipResult(null)
    bipVerifyMutation.mutate(
      { id: existing.id },
      {
        onSuccess: (res) => {
          setBipResult(res)
          if (res.success) toast.success(res.message)
          else toast.error(res.message)
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const isOracleFusion = existing?.connector_type === 'ORACLE_FUSION'
  const isDirectDB = existing ? DIRECT_DB_TYPES.includes(existing.connector_type as ConnectorType) : false
  const bipStatus = existing?.bip_setup_status || 'pending'
  const bipStatusColor = bipStatus === 'available' ? 'text-emerald-500'
    : bipStatus === 'setup_failed' ? 'text-destructive'
    : 'text-muted-foreground'

  // ─── Edit mode ────────────────────────────────────────────────────────────
  if (isEdit && existing) {
    return (
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="sm:max-w-[520px]">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              Connection Details
              <Badge variant="outline" className="text-[10px] ml-1">
                {CONNECTOR_TYPE_LABELS[existing.connector_type as ConnectorType] || existing.connector_type}
              </Badge>
            </DialogTitle>
            <DialogDescription>
              {isOracleFusion
                ? 'Credentials are managed in Oracle Fusion Settings.'
                : `${CONNECTOR_TYPE_LABELS[existing.connector_type as ConnectorType] || existing.connector_type} connection`
              }
            </DialogDescription>
          </DialogHeader>

          <ScrollArea className="max-h-[500px]">
            <div className="space-y-3 py-2">
              <InfoRow label="Name" value={existing.name} />

              {/* Oracle Fusion specific info */}
              {isOracleFusion && (
                <>
                  <InfoRow label="Pod URL" value={existing.pod_url} />
                  <InfoRow label="Auth Type" value={existing.auth_type} badge />
                  {existing.rest_api_version && (
                    <InfoRow label="API Version" value={existing.rest_api_version} />
                  )}
                  <div className="flex items-center gap-3">
                    <span className="text-xs text-muted-foreground w-24 text-right flex-shrink-0">Data Source</span>
                    {existing.bip_data_source ? (
                      <Badge variant="outline" className={`text-[10px] px-1.5 py-0.5 ${DATA_SOURCE_COLORS[existing.bip_data_source] || ''}`}>
                        {DATA_SOURCE_LABELS[existing.bip_data_source] || existing.bip_data_source}
                      </Badge>
                    ) : (
                      <span className="text-xs text-muted-foreground italic">Not configured</span>
                    )}
                  </div>
                </>
              )}

              {/* Direct DB specific info */}
              {isDirectDB && (
                <>
                  {existing.hostname && <InfoRow label="Hostname" value={existing.hostname} />}
                  {existing.port && <InfoRow label="Port" value={String(existing.port)} />}
                  {existing.database_name && <InfoRow label="Database" value={existing.database_name} />}
                  {existing.schema_name && <InfoRow label="Schema" value={existing.schema_name} />}
                </>
              )}

              <InfoRow label="Environment" value={existing.environment} badge />
              <InfoRow label="Username" value={existing.username} />

              {/* Query Timeout */}
              <div className="flex items-center gap-3">
                <span className="text-xs text-muted-foreground w-24 text-right flex-shrink-0">
                  <span className="flex items-center gap-1 justify-end">
                    <Clock className="w-3 h-3" />
                    Timeout
                  </span>
                </span>
                <div className="flex items-center gap-1.5">
                  <Input
                    type="number"
                    className="h-7 w-20 text-xs"
                    defaultValue={existing.query_timeout_seconds}
                    min={10}
                    max={3600}
                    onBlur={(e) => {
                      const val = Math.max(10, Math.min(3600, Number(e.target.value) || 300))
                      if (val !== existing.query_timeout_seconds) {
                        updateMutation.mutate(
                          { id: existing.id, data: { query_timeout_seconds: val } },
                          { onSuccess: () => toast.success(`Timeout set to ${val}s`) },
                        )
                      }
                    }}
                  />
                  <Label className="text-[10px] text-muted-foreground">seconds</Label>
                </div>
              </div>

              {/* Test Connection */}
              <div className="flex items-center gap-2 pt-2">
                <Button
                  variant="outline" size="sm" className="h-8 gap-1.5 text-xs"
                  disabled={testMutation.isPending}
                  onClick={handleTest}
                >
                  {testMutation.isPending ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Plug className="w-3.5 h-3.5" />
                  )}
                  Test Connection
                </Button>
                {testResult && (
                  <span className={`flex items-center gap-1 text-xs ${testResult.success ? 'text-emerald-500' : 'text-destructive'}`}>
                    {testResult.success ? <CheckCircle2 className="w-3.5 h-3.5" /> : <XCircle className="w-3.5 h-3.5" />}
                    {testResult.message}
                  </span>
                )}
              </div>

              {/* Vanna AI Training Progress */}
              {vannaStatus !== 'idle' && (
                <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-violet-50 dark:bg-violet-950/30 border border-violet-200 dark:border-violet-800">
                  {vannaStatus === 'training' && (
                    <>
                      <Loader2 className="w-3.5 h-3.5 text-violet-500 animate-spin flex-shrink-0" />
                      <div className="flex-1 min-w-0">
                        <p className="text-xs font-medium text-violet-700 dark:text-violet-300">AI Training in progress...</p>
                        <p className="text-[10px] text-violet-500 dark:text-violet-400">Training Vanna on schema &amp; catalog data</p>
                        <div className="mt-1 h-1 rounded-full bg-violet-200 dark:bg-violet-900 overflow-hidden">
                          <div className="h-full bg-violet-500 rounded-full animate-pulse" style={{ width: '60%' }} />
                        </div>
                      </div>
                    </>
                  )}
                  {vannaStatus === 'success' && (
                    <>
                      <Brain className="w-3.5 h-3.5 text-emerald-500 flex-shrink-0" />
                      <p className="text-xs text-emerald-600 dark:text-emerald-400">AI trained — Vanna is ready for SQL generation</p>
                    </>
                  )}
                  {vannaStatus === 'failed' && (
                    <>
                      <Brain className="w-3.5 h-3.5 text-amber-500 flex-shrink-0" />
                      <p className="text-xs text-amber-600 dark:text-amber-400">AI training had issues — SQL generation will use direct LLM fallback</p>
                    </>
                  )}
                </div>
              )}

              {/* Oracle Fusion: BIP Setup */}
              {isOracleFusion && (
                <div className="border-t border-border pt-3 space-y-2">
                  <div className="flex items-center gap-2">
                    <Pickaxe className="w-3.5 h-3.5 text-muted-foreground" />
                    <span className="text-xs font-medium">BIP SQL Passthrough</span>
                    <Badge variant="outline" className={`text-[9px] px-1 py-0 ${bipStatusColor}`}>
                      {bipStatus}
                    </Badge>
                  </div>
                  <p className="text-[10px] text-muted-foreground leading-relaxed">
                    Deploy the DFMiner_SQL report on the pod&apos;s BI Publisher.
                  </p>
                  <div className="flex items-center gap-2">
                    <Select value={bipDataSource} onValueChange={setBipDataSource}>
                      <SelectTrigger className="h-7 w-[200px] text-xs">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="ApplicationDB_FSCM">FSCM (Financials/SCM)</SelectItem>
                        <SelectItem value="ApplicationDB_HCM">HCM (Human Capital)</SelectItem>
                        <SelectItem value="ApplicationDB_CRM">CRM (Sales/Marketing)</SelectItem>
                      </SelectContent>
                    </Select>
                    <Button
                      variant="outline" size="sm" className="h-7 gap-1 text-xs"
                      disabled={bipSetupMutation.isPending}
                      onClick={() => handleBipSetup(false)}
                    >
                      {bipSetupMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Pickaxe className="w-3 h-3" />}
                      Auto Setup
                    </Button>
                    <Button
                      variant="default" size="sm" className="h-7 gap-1 text-xs"
                      disabled={bipVerifyMutation.isPending}
                      onClick={handleBipVerify}
                    >
                      {bipVerifyMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <CheckCircle2 className="w-3 h-3" />}
                      Verify BIP
                    </Button>
                  </div>
                  {bipResult && (
                    <div className={`flex items-start gap-1.5 text-xs ${bipResult.success ? 'text-emerald-500' : 'text-destructive'}`}>
                      {bipResult.success ? <CheckCircle2 className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" /> : <XCircle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />}
                      <span>{bipResult.message}</span>
                    </div>
                  )}
                  {existing.bip_report_path && (
                    <p className="text-[10px] text-muted-foreground">
                      Report: <span className="font-mono">{existing.bip_report_path}</span>
                    </p>
                  )}
                </div>
              )}

              {/* HTTP Proxy */}
              <div className="border-t border-border pt-3 space-y-2">
                <div className="flex items-center gap-2">
                  <Network className="w-3.5 h-3.5 text-muted-foreground" />
                  <span className="text-xs font-medium">HTTP Proxy</span>
                  {existing.proxy_url && (
                    <Badge variant="outline" className="text-[9px] px-1 py-0 text-emerald-500">configured</Badge>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <Input
                    placeholder="http://proxy.corp.com:8080"
                    className="h-7 text-xs flex-1"
                    defaultValue={existing.proxy_url || ''}
                    onChange={(e) => setProxyUrl(e.target.value)}
                  />
                  <Button
                    variant="outline" size="sm" className="h-7 text-xs"
                    onClick={() => {
                      updateMutation.mutate(
                        { id: existing.id, data: { proxy: {
                          proxy_url: proxyUrl || null,
                          proxy_username: proxyUsername || null,
                          proxy_password: proxyPassword || null,
                        } } },
                        { onSuccess: () => toast.success('Proxy updated') },
                      )
                    }}
                  >
                    Save
                  </Button>
                </div>
                {existing.proxy_url && (
                  <div className="flex items-center gap-2">
                    <Input placeholder="Proxy username (optional)" className="h-7 text-xs" onChange={(e) => setProxyUsername(e.target.value)} />
                    <Input type="password" placeholder="Proxy password (optional)" className="h-7 text-xs" onChange={(e) => setProxyPassword(e.target.value)} />
                  </div>
                )}
              </div>

              {/* MFA (Oracle Fusion only) */}
              {isOracleFusion && (
                <div className="border-t border-border pt-3 space-y-2">
                  <div className="flex items-center gap-2">
                    <Shield className="w-3.5 h-3.5 text-muted-foreground" />
                    <span className="text-xs font-medium">Multi-Factor Auth (TOTP)</span>
                    <Badge variant="outline" className={`text-[9px] px-1 py-0 ${existing.mfa_enabled ? 'text-emerald-500' : 'text-muted-foreground'}`}>
                      {existing.mfa_enabled ? 'enabled' : 'disabled'}
                    </Badge>
                  </div>
                  {!existing.mfa_enabled ? (
                    <Button
                      variant="outline" size="sm" className="h-7 gap-1 text-xs"
                      disabled={mfaSetupMutation.isPending}
                      onClick={() => {
                        mfaSetupMutation.mutate(existing.id, {
                          onSuccess: (res) => setMfaResult(res),
                          onError: (err) => toast.error(err.message),
                        })
                      }}
                    >
                      {mfaSetupMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Key className="w-3 h-3" />}
                      Setup MFA
                    </Button>
                  ) : (
                    <Button
                      variant="outline" size="sm" className="h-7 gap-1 text-xs text-destructive"
                      disabled={mfaDisableMutation.isPending}
                      onClick={() => {
                        mfaDisableMutation.mutate(existing.id, {
                          onSuccess: () => { setMfaResult(null); toast.success('MFA disabled') },
                          onError: (err) => toast.error(err.message),
                        })
                      }}
                    >
                      Disable MFA
                    </Button>
                  )}
                  {mfaResult?.provisioning_uri && (
                    <div className="space-y-2 bg-muted/50 rounded-md p-2">
                      <p className="text-[10px] text-muted-foreground">Scan this URI in your authenticator app:</p>
                      <code className="text-[9px] block break-all bg-background rounded px-2 py-1 border">{mfaResult.provisioning_uri}</code>
                      <div className="flex items-center gap-2">
                        <Input
                          placeholder="6-digit code" className="h-7 text-xs w-32" maxLength={6}
                          value={mfaCode}
                          onChange={(e) => setMfaCode(e.target.value.replace(/\D/g, ''))}
                        />
                        <Button
                          variant="default" size="sm" className="h-7 text-xs"
                          disabled={mfaCode.length !== 6 || mfaVerifyMutation.isPending}
                          onClick={() => {
                            mfaVerifyMutation.mutate(
                              { id: existing.id, code: mfaCode },
                              {
                                onSuccess: (res) => {
                                  if (res.success) { toast.success('MFA verified!'); setMfaResult(null); setMfaCode('') }
                                  else toast.error(res.message)
                                },
                                onError: (err) => toast.error(err.message),
                              },
                            )
                          }}
                        >
                          Verify
                        </Button>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* OAuth Info */}
              {existing.auth_type === 'OAUTH' && (
                <div className="border-t border-border pt-3 space-y-2">
                  <div className="flex items-center gap-2">
                    <Key className="w-3.5 h-3.5 text-muted-foreground" />
                    <span className="text-xs font-medium">OAuth2 Client Credentials</span>
                    {existing.has_oauth_credentials && (
                      <Badge variant="outline" className="text-[9px] px-1 py-0 text-emerald-500">configured</Badge>
                    )}
                  </div>
                  {existing.oauth_token_url && (
                    <p className="text-[10px] text-muted-foreground">
                      Token URL: <span className="font-mono">{existing.oauth_token_url}</span>
                    </p>
                  )}
                </div>
              )}
            </div>
          </ScrollArea>

          <DialogFooter className="flex justify-between">
            <Button
              variant="destructive" size="sm" className="h-8 gap-1.5 text-xs"
              disabled={deleteMutation.isPending}
              onClick={handleDelete}
            >
              <Trash2 className="w-3.5 h-3.5" />
              Delete
            </Button>
            <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => onOpenChange(false)}>
              Close
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    )
  }

  // ─── Create mode: tabs for Oracle Fusion import or new DB connection ───────
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[560px]">
        <DialogHeader>
          <DialogTitle>Add Connection</DialogTitle>
          <DialogDescription>
            Connect to a source system to query data.
          </DialogDescription>
        </DialogHeader>

        <Tabs value={createTab} onValueChange={(v) => setCreateTab(v as 'oracle' | 'database')}>
          <TabsList className="grid w-full grid-cols-2 h-8">
            <TabsTrigger value="oracle" className="text-xs gap-1.5">
              <Globe className="w-3.5 h-3.5" />
              Oracle Fusion
            </TabsTrigger>
            <TabsTrigger value="database" className="text-xs gap-1.5">
              <Database className="w-3.5 h-3.5" />
              Database / Other
            </TabsTrigger>
          </TabsList>

          {/* Oracle Fusion: pick from existing configs or create manually */}
          <TabsContent value="oracle" className="mt-3">
            <ScrollArea className="max-h-[400px]">
              {/* ── Import from DataForge AI ── */}
              {loadingConfigs ? (
                <div className="flex items-center justify-center py-8 text-muted-foreground">
                  <Loader2 className="w-5 h-5 animate-spin" />
                </div>
              ) : oracleConfigs?.length ? (
                <div className="space-y-1">
                  <p className="text-[10px] text-muted-foreground uppercase tracking-wide font-semibold mb-2">
                    Import from DataForge AI
                  </p>
                  {oracleConfigs.map(config => {
                    const alreadyImported = connectedConfigIds.has(config.id)
                    return (
                      <div
                        key={config.id}
                        className={`flex items-center justify-between rounded-lg border border-border p-3 transition-colors
                          ${alreadyImported ? 'opacity-50' : 'hover:bg-muted/40'}`}
                      >
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <span className="text-sm font-medium truncate">{config.config_name}</span>
                            <Badge variant="outline" className="text-[9px] px-1 py-0">{config.environment}</Badge>
                            <Badge variant="outline" className="text-[9px] px-1 py-0">{config.auth_type}</Badge>
                          </div>
                          <p className="text-[11px] text-muted-foreground truncate">{config.instance_url}</p>
                          {config.username && (
                            <p className="text-[10px] text-muted-foreground/70 truncate">{config.username}</p>
                          )}
                        </div>
                        <div className="ml-3 flex-shrink-0">
                          {alreadyImported ? (
                            <Badge variant="secondary" className="text-[10px]">
                              <CheckCircle2 className="w-3 h-3 mr-1" />
                              Added
                            </Badge>
                          ) : (
                            <Button
                              size="sm" className="h-7 gap-1 text-xs"
                              disabled={createFromConfigMutation.isPending}
                              onClick={() => handleImport(config)}
                            >
                              {createFromConfigMutation.isPending ? (
                                <Loader2 className="w-3 h-3 animate-spin" />
                              ) : (
                                <Plus className="w-3 h-3" />
                              )}
                              Add
                            </Button>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              ) : null}

              {/* ── Divider ── */}
              <div className="flex items-center gap-3 my-4">
                <div className="flex-1 border-t border-border" />
                <button
                  type="button"
                  className="flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
                  onClick={() => setShowManualOracle(v => !v)}
                >
                  <Globe className="w-3.5 h-3.5" />
                  {oracleConfigs?.length ? 'Or create manually' : 'Create Oracle Fusion Connection'}
                  {showManualOracle ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                </button>
                <div className="flex-1 border-t border-border" />
              </div>

              {/* ── Manual Oracle Fusion Form ── */}
              {showManualOracle && (
                <div className="space-y-3 pb-1">
                  {/* Name */}
                  <div className="grid grid-cols-4 items-center gap-3">
                    <Label className="text-xs text-right">Name *</Label>
                    <Input
                      className="col-span-3 h-8 text-xs"
                      placeholder="e.g. Oracle Fusion DEV"
                      value={oracleName}
                      onChange={(e) => setOracleName(e.target.value)}
                    />
                  </div>

                  {/* Pod URL */}
                  <div className="grid grid-cols-4 items-center gap-3">
                    <Label className="text-xs text-right">
                      <span className="flex items-center gap-1 justify-end">
                        <Globe className="w-3 h-3" />
                        Pod URL *
                      </span>
                    </Label>
                    <Input
                      className="col-span-3 h-8 text-xs"
                      placeholder="https://fa-xxxx-dev.oraclecloud.com"
                      value={oraclePodUrl}
                      onChange={(e) => setOraclePodUrl(e.target.value)}
                    />
                  </div>

                  {/* Environment */}
                  <div className="grid grid-cols-4 items-center gap-3">
                    <Label className="text-xs text-right">Environment</Label>
                    <Select value={oracleEnvironment} onValueChange={(v) => setOracleEnvironment(v as typeof oracleEnvironment)}>
                      <SelectTrigger className="col-span-3 h-8 text-xs">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="DEV">DEV</SelectItem>
                        <SelectItem value="TEST">TEST</SelectItem>
                        <SelectItem value="UAT">UAT</SelectItem>
                        <SelectItem value="PROD">PROD</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Auth Type */}
                  <div className="grid grid-cols-4 items-center gap-3">
                    <Label className="text-xs text-right">Auth Type</Label>
                    <Select value={oracleAuthType} onValueChange={(v) => setOracleAuthType(v as typeof oracleAuthType)}>
                      <SelectTrigger className="col-span-3 h-8 text-xs">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="BASIC">Basic Auth</SelectItem>
                        <SelectItem value="OAUTH">OAuth2 Client Credentials</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  {/* Username */}
                  <div className="grid grid-cols-4 items-center gap-3">
                    <Label className="text-xs text-right">Username *</Label>
                    <Input
                      className="col-span-3 h-8 text-xs"
                      placeholder="admin@oracle.com"
                      value={oracleUsername}
                      onChange={(e) => setOracleUsername(e.target.value)}
                    />
                  </div>

                  {/* Password */}
                  <div className="grid grid-cols-4 items-center gap-3">
                    <Label className="text-xs text-right">Password *</Label>
                    <div className="col-span-3 relative">
                      <Input
                        type={showOraclePassword ? 'text' : 'password'}
                        className="h-8 text-xs pr-8"
                        placeholder="Enter password"
                        autoComplete="new-password"
                        value={oraclePassword}
                        onChange={(e) => setOraclePassword(e.target.value)}
                      />
                      <button
                        type="button"
                        className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                        onClick={() => setShowOraclePassword(p => !p)}
                      >
                        {showOraclePassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                  </div>

                  {/* OAuth fields (when auth type is OAUTH) */}
                  {oracleAuthType === 'OAUTH' && (
                    <>
                      <div className="grid grid-cols-4 items-center gap-3">
                        <Label className="text-xs text-right">Client ID</Label>
                        <Input
                          className="col-span-3 h-8 text-xs"
                          placeholder="OAuth client ID"
                          value={oracleOAuthClientId}
                          onChange={(e) => setOracleOAuthClientId(e.target.value)}
                        />
                      </div>
                      <div className="grid grid-cols-4 items-center gap-3">
                        <Label className="text-xs text-right">Client Secret</Label>
                        <div className="col-span-3 relative">
                          <Input
                            type={showOracleSecret ? 'text' : 'password'}
                            className="h-8 text-xs pr-8"
                            placeholder="OAuth client secret"
                            value={oracleOAuthClientSecret}
                            onChange={(e) => setOracleOAuthClientSecret(e.target.value)}
                          />
                          <button
                            type="button"
                            className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                            onClick={() => setShowOracleSecret(p => !p)}
                          >
                            {showOracleSecret ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                          </button>
                        </div>
                      </div>
                      <div className="grid grid-cols-4 items-center gap-3">
                        <Label className="text-xs text-right">Token URL</Label>
                        <Input
                          className="col-span-3 h-8 text-xs"
                          placeholder="https://idcs-xxxx.identity.oraclecloud.com/oauth2/v1/token"
                          value={oracleOAuthTokenUrl}
                          onChange={(e) => setOracleOAuthTokenUrl(e.target.value)}
                        />
                      </div>
                      <div className="grid grid-cols-4 items-center gap-3">
                        <Label className="text-xs text-right">Scope</Label>
                        <Input
                          className="col-span-3 h-8 text-xs"
                          placeholder="urn:opc:resource:... (optional)"
                          value={oracleOAuthScope}
                          onChange={(e) => setOracleOAuthScope(e.target.value)}
                        />
                      </div>
                    </>
                  )}

                  {/* Create Button */}
                  <div className="flex justify-end pt-1">
                    <Button
                      size="sm" className="h-8 gap-1.5 text-xs"
                      disabled={createMutation.isPending || !oracleName || !oraclePodUrl || !oracleUsername || !oraclePassword}
                      onClick={handleCreateOracleFusion}
                    >
                      {createMutation.isPending ? (
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Plus className="w-3.5 h-3.5" />
                      )}
                      Create Connection
                    </Button>
                  </div>
                </div>
              )}
            </ScrollArea>
          </TabsContent>

          {/* Database / Other: manual form */}
          <TabsContent value="database" className="mt-3">
            <div className="space-y-3">
              {/* Connector type */}
              <div className="grid grid-cols-4 items-center gap-3">
                <Label className="text-xs text-right">Type</Label>
                <Select
                  value={newConnectorType}
                  onValueChange={(v) => setNewConnectorType(v as ConnectorType)}
                >
                  <SelectTrigger className="col-span-3 h-8 text-xs">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {(Object.entries(CONNECTOR_TYPE_LABELS) as [ConnectorType, string][])
                      .filter(([k]) => k !== 'ORACLE_FUSION')
                      .map(([k, label]) => (
                        <SelectItem key={k} value={k} className="text-xs">{label}</SelectItem>
                      ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Name */}
              <div className="grid grid-cols-4 items-center gap-3">
                <Label className="text-xs text-right">Name</Label>
                <Input
                  className="col-span-3 h-8 text-xs"
                  placeholder="My PostgreSQL Server"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                />
              </div>

              {/* Host + Port */}
              <div className="grid grid-cols-4 items-center gap-3">
                <Label className="text-xs text-right">
                  <span className="flex items-center gap-1 justify-end">
                    <Server className="w-3 h-3" />
                    Host
                  </span>
                </Label>
                <div className="col-span-3 flex gap-2">
                  <Input
                    className="flex-1 h-8 text-xs"
                    placeholder="hostname or IP"
                    value={newHostname}
                    onChange={(e) => setNewHostname(e.target.value)}
                  />
                  <Input
                    className="w-20 h-8 text-xs"
                    type="number"
                    placeholder="Port"
                    value={newPort}
                    onChange={(e) => setNewPort(e.target.value ? Number(e.target.value) : '')}
                  />
                </div>
              </div>

              {/* Database + Schema */}
              <div className="grid grid-cols-4 items-center gap-3">
                <Label className="text-xs text-right">Database</Label>
                <Input
                  className="col-span-3 h-8 text-xs"
                  placeholder="Database name"
                  value={newDatabase}
                  onChange={(e) => setNewDatabase(e.target.value)}
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-3">
                <Label className="text-xs text-right">Schema</Label>
                <Input
                  className="col-span-3 h-8 text-xs"
                  placeholder="public (optional)"
                  value={newSchema}
                  onChange={(e) => setNewSchema(e.target.value)}
                />
              </div>

              {/* Credentials */}
              <div className="grid grid-cols-4 items-center gap-3">
                <Label className="text-xs text-right">Username</Label>
                <Input
                  className="col-span-3 h-8 text-xs"
                  value={newUsername}
                  onChange={(e) => setNewUsername(e.target.value)}
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-3">
                <Label className="text-xs text-right">Password</Label>
                <Input
                  type="password"
                  className="col-span-3 h-8 text-xs"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />
              </div>

              {/* Environment */}
              <div className="grid grid-cols-4 items-center gap-3">
                <Label className="text-xs text-right">Environment</Label>
                <Select value={newEnvironment} onValueChange={(v) => setNewEnvironment(v as typeof newEnvironment)}>
                  <SelectTrigger className="col-span-3 h-8 text-xs">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="DEV">DEV</SelectItem>
                    <SelectItem value="TEST">TEST</SelectItem>
                    <SelectItem value="UAT">UAT</SelectItem>
                    <SelectItem value="PROD">PROD</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </TabsContent>
        </Tabs>

        <DialogFooter>
          {createTab === 'database' && (
            <Button
              size="sm" className="h-8 gap-1.5 text-xs"
              disabled={createMutation.isPending || !newName || !newHostname || !newUsername || !newPassword}
              onClick={handleCreateDB}
            >
              {createMutation.isPending ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Plus className="w-3.5 h-3.5" />
              )}
              Create Connection
            </Button>
          )}
          <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => onOpenChange(false)}>
            Close
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function InfoRow({ label, value, badge }: { label: string; value: string; badge?: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-muted-foreground w-24 text-right flex-shrink-0">{label}</span>
      {badge ? (
        <Badge variant="outline" className="text-[10px]">{value}</Badge>
      ) : (
        <span className="text-xs text-foreground truncate">{value}</span>
      )}
    </div>
  )
}
