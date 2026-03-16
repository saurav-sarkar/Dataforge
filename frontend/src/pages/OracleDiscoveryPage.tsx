import { useState, useMemo } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  Radar, Play, Loader2, CheckCircle2, GitCompare, Send,
  Globe, Search, RefreshCw, Clock, Filter, Database,
  ChevronRight, ChevronDown, Layers, Eye, Pencil, ShieldCheck, Zap, FileJson,
} from 'lucide-react'
import { toast } from 'sonner'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useProjects, useExtractSchema } from '../hooks/useProjectData'
import {
  useDiscoveryRuns, useDiscoveryRunPolling,
  useDiscoveryResults, useDiscoverySummary,
  useStartDiscovery, useCancelDiscovery,
  useReviewResult, useBulkReview,
  useCommitDiscovery, useDiscoveryDiffReport,
} from '../hooks/useOracleDiscovery'
import DiscoveryRunList from '../components/oracle-discovery/DiscoveryRunList'
import DiscoveryResultsTable from '../components/oracle-discovery/DiscoveryResultsTable'
import DiscoveryReviewPanel from '../components/oracle-discovery/DiscoveryReviewPanel'
import DiscoveryDiffViewer from '../components/oracle-discovery/DiscoveryDiffViewer'
import { oracleFusionApi, oracleConfigsApi } from '../lib/project-api'
import { listERPModules, type ERPModuleResponse } from '../lib/erp-modules-api'
import { listEntityTypes, type EntityTypeResponse } from '../lib/entity-types-api'
import type { OracleFusionEndpointResponse, OracleAPIConfigResponse } from '../lib/project-types'
import { EndpointDetailPage, humanizeFieldName } from '../components/oracle-discovery/EndpointDetailSheet'
import type { EnrichedEndpoint } from '../components/oracle-discovery/EndpointDetailSheet'
import { EndpointConfigDialog } from '../components/project-settings/EndpointConfigDialog'

// ─── Endpoint Catalog Tab ────────────────────────────────────────────────

// Helper: persist filter state to sessionStorage
const FILTER_STORAGE_KEY = 'df:endpoint-discovery:filters'

function loadSavedFilters() {
  try {
    const raw = sessionStorage.getItem(FILTER_STORAGE_KEY)
    if (raw) return JSON.parse(raw) as Record<string, string>
  } catch {}
  return {}
}

function saveFilters(filters: Record<string, string>) {
  try {
    sessionStorage.setItem(FILTER_STORAGE_KEY, JSON.stringify(filters))
  } catch {}
}

function EndpointCatalogTab() {
  const queryClient = useQueryClient()

  // ─── Filters (restored from sessionStorage) ───
  const saved = loadSavedFilters()
  const [search, _setSearch] = useState(saved.search ?? '')
  const [domainFilter, _setDomainFilter] = useState(saved.domain ?? '__all__')
  const [entityFilter, _setEntityFilter] = useState(saved.entity ?? '__all__')
  const [protocolFilter, _setProtocolFilter] = useState(saved.protocol ?? '__all__')
  const [projectFilter, _setProjectFilter] = useState(saved.project ?? '__all__')
  const [expandedModules, setExpandedModules] = useState<Set<string>>(new Set())

  // Wrapped setters that also persist to sessionStorage
  const persistFilters = (overrides: Partial<Record<string, string>>) => {
    saveFilters({ search, domain: domainFilter, entity: entityFilter, protocol: protocolFilter, project: projectFilter, ...overrides })
  }
  const setSearch = (v: string) => { _setSearch(v); persistFilters({ search: v }) }
  const setDomainFilter = (v: string) => { _setDomainFilter(v); persistFilters({ domain: v }) }
  const setEntityFilter = (v: string) => { _setEntityFilter(v); persistFilters({ entity: v }) }
  const setProtocolFilter = (v: string) => { _setProtocolFilter(v); persistFilters({ protocol: v }) }
  const setProjectFilter = (v: string) => { _setProjectFilter(v); persistFilters({ project: v }) }

  // ─── Endpoint detail page state ───
  const [selectedEndpoint, setSelectedEndpoint] = useState<EnrichedEndpoint | null>(null)
  const [detailSheetTab, setDetailSheetTab] = useState('description')

  // ─── Edit Dialog state ───
  const [editEndpoint, setEditEndpoint] = useState<OracleFusionEndpointResponse | null>(null)
  const [editDialogOpen, setEditDialogOpen] = useState(false)

  // ─── Inline validate / extract ───
  const [validatingId, setValidatingId] = useState<string | null>(null)
  const extractSchemaMutation = useExtractSchema()

  // ─── Data queries ───
  const { data: endpoints, isLoading, dataUpdatedAt, refetch, isFetching } = useQuery({
    queryKey: ['oracle-fusion-endpoints-all'],
    queryFn: () => oracleFusionApi.listEndpoints({ limit: 1000 }),
    staleTime: 5 * 60 * 1000,
  })

  const { data: modulesData } = useQuery({
    queryKey: ['erp-modules-all'],
    queryFn: () => listERPModules({ limit: 500 }),
    staleTime: 10 * 60 * 1000,
  })

  const { data: entityTypesData } = useQuery({
    queryKey: ['entity-types-all'],
    queryFn: () => listEntityTypes({ limit: 500 }),
    staleTime: 10 * 60 * 1000,
  })

  const { data: projectsData } = useProjects({ limit: 200 })

  const { data: oracleConfigsData } = useQuery({
    queryKey: ['oracle-configs-all'],
    queryFn: () => oracleConfigsApi.list({ limit: 200 }),
    staleTime: 10 * 60 * 1000,
  })

  // Fetch all schemas to show schema status per endpoint
  const { data: schemasData } = useQuery({
    queryKey: ['oracle-fusion-schemas-all'],
    queryFn: () => oracleFusionApi.listSchemas({ limit: 1000 }),
    staleTime: 5 * 60 * 1000,
  })

  const modules = modulesData?.items ?? []
  const entityTypes = entityTypesData?.items ?? []
  const projects = projectsData?.items ?? []
  const oracleConfigs = oracleConfigsData?.items ?? []
  const allEndpoints = endpoints ?? []
  const allSchemas = schemasData ?? []

  // ─── Lookup maps ───
  const moduleMap = useMemo(() => {
    const map = new Map<string, ERPModuleResponse>()
    modules.forEach(m => map.set(m.id, m))
    return map
  }, [modules])

  const entityMap = useMemo(() => {
    const map = new Map<string, EntityTypeResponse>()
    entityTypes.forEach(e => map.set(e.id, e))
    return map
  }, [entityTypes])

  const projectMap = useMemo(() => {
    const map = new Map<string, string>()
    projects.forEach(p => map.set(p.id, p.project_name))
    return map
  }, [projects])

  // Map project_id → oracle config(s) for environment info
  const projectConfigMap = useMemo(() => {
    const map = new Map<string, OracleAPIConfigResponse[]>()
    oracleConfigs.forEach(c => {
      if (c.project_id) {
        const arr = map.get(c.project_id) ?? []
        arr.push(c)
        map.set(c.project_id, arr)
      }
    })
    return map
  }, [oracleConfigs])

  // Schema status map: endpoint_code → has schema extracted
  const schemaStatusMap = useMemo(() => {
    const map = new Map<string, boolean>()
    allSchemas.forEach(s => {
      if (s.extraction_success && s.is_latest) {
        map.set(s.endpoint_code, true)
      }
    })
    return map
  }, [allSchemas])

  // Project tested map: project_id → has a config with successful test connection
  const projectTestedMap = useMemo(() => {
    const map = new Map<string, { env: string }>()
    oracleConfigs.forEach(c => {
      if (c.project_id && c.last_test_status?.toUpperCase() === 'SUCCESS' && c.username) {
        // Prefer active config
        if (!map.has(c.project_id) || c.is_active) {
          map.set(c.project_id, { env: c.environment })
        }
      }
    })
    return map
  }, [oracleConfigs])

  // ─── Unique domains for filter dropdown ───
  const availableDomains = useMemo(() => {
    const domainSet = new Map<string, string>()
    allEndpoints.forEach(ep => {
      if (ep.erp_module_id) {
        const mod = moduleMap.get(ep.erp_module_id)
        if (mod) {
          domainSet.set(mod.id, mod.module_name)
        }
      }
    })
    return Array.from(domainSet.entries()).sort((a, b) => a[1].localeCompare(b[1]))
  }, [allEndpoints, moduleMap])

  // ─── Unique entities for filter dropdown ───
  const availableEntities = useMemo(() => {
    const entSet = new Map<string, string>()
    allEndpoints.forEach(ep => {
      if (ep.entity_type_id) {
        const ent = entityMap.get(ep.entity_type_id)
        if (ent) {
          entSet.set(ent.id, ent.entity_name)
        }
      }
    })
    return Array.from(entSet.entries()).sort((a, b) => a[1].localeCompare(b[1]))
  }, [allEndpoints, entityMap])

  // ─── Projects with Oracle configs (for filter dropdown + environment display) ───
  const availableProjects = useMemo(() => {
    const pSet = new Map<string, { name: string; env: string; instanceUrl: string; configName: string }>()
    // Build from oracle configs — these are projects that have Oracle environments configured
    oracleConfigs.forEach(cfg => {
      if (cfg.project_id) {
        const name = projectMap.get(cfg.project_id) ?? 'Unknown'
        // Use the active config, or first one if none active
        if (!pSet.has(cfg.project_id) || cfg.is_active) {
          pSet.set(cfg.project_id, {
            name,
            env: cfg.environment ?? '',
            instanceUrl: cfg.instance_url ?? '',
            configName: cfg.config_name ?? '',
          })
        }
      }
    })
    // Also include projects from endpoints that have a project_id
    allEndpoints.forEach(ep => {
      if (ep.project_id && !pSet.has(ep.project_id)) {
        const name = projectMap.get(ep.project_id) ?? 'Unknown'
        pSet.set(ep.project_id, { name, env: '', instanceUrl: '', configName: '' })
      }
    })
    return Array.from(pSet.entries()).sort((a, b) => a[1].name.localeCompare(b[1].name))
  }, [allEndpoints, oracleConfigs, projectMap])

  // ─── Filtered endpoints ───
  const filtered = useMemo(() => {
    return allEndpoints.filter(ep => {
      if (domainFilter !== '__all__' && ep.erp_module_id !== domainFilter) return false
      if (entityFilter !== '__all__') {
        if (ep.entity_type_id !== entityFilter && ep.entity_sub_type_id !== entityFilter) return false
      }
      if (protocolFilter !== '__all__' && ep.protocol !== protocolFilter) return false
      // Project filter: show endpoints owned by this project + global (null project_id)
      if (projectFilter !== '__all__' && ep.project_id && ep.project_id !== projectFilter) return false
      if (search) {
        const q = search.toLowerCase()
        const name = ep.endpoint_name?.toLowerCase() ?? ''
        const code = ep.endpoint_code?.toLowerCase() ?? ''
        const url = ep.rest_endpoint_url?.toLowerCase() ?? ''
        if (!name.includes(q) && !code.includes(q) && !url.includes(q)) return false
      }
      return true
    })
  }, [allEndpoints, domainFilter, entityFilter, protocolFilter, projectFilter, search])

  // ─── Group by module → entity for tree view ───
  const groupedByModule = useMemo(() => {
    const groups = new Map<string, {
      module: ERPModuleResponse | null
      moduleId: string
      entities: Map<string, {
        entity: EntityTypeResponse | null
        entityId: string
        endpoints: (OracleFusionEndpointResponse & { _projectName?: string; _entityName?: string; _moduleName?: string; _env?: string; _instanceUrl?: string; _resolvedUrl?: string })[]
      }>
    }>()

    // When a project is selected, use its config for environment context
    const selectedProjInfo = projectFilter !== '__all__'
      ? availableProjects.find(([id]) => id === projectFilter)?.[1]
      : null
    const cfgs = projectFilter !== '__all__' ? (projectConfigMap.get(projectFilter) ?? []) : []
    const selectedConfig = cfgs.find(c => c.is_active) ?? cfgs[0]

    // Resolve template URLs with actual config values
    function resolveUrl(templateUrl: string | null | undefined): string {
      if (!templateUrl) return ''
      if (!selectedConfig) return templateUrl
      return templateUrl
        .replace(/\{pod_base_url\}/g, selectedConfig.instance_url ?? '')
        .replace(/\{rest_version\}/g, selectedConfig.rest_api_version ?? selectedConfig.api_version_path ?? 'latest')
    }

    filtered.forEach(ep => {
      const moduleId = ep.erp_module_id ?? '_none_'
      const entityId = ep.entity_type_id ?? '_none_'
      const mod = ep.erp_module_id ? moduleMap.get(ep.erp_module_id) ?? null : null
      const ent = ep.entity_type_id ? entityMap.get(ep.entity_type_id) ?? null : null
      // Use selected project context if available, else fall back to endpoint's project_id
      const projectName = selectedProjInfo?.name ?? (ep.project_id ? projectMap.get(ep.project_id) ?? 'Unknown' : 'Global')
      const envLabel = selectedProjInfo?.env ?? ''
      const instanceUrl = selectedProjInfo?.instanceUrl ?? ''
      // Resolve template URL with actual config values
      const resolvedUrl = resolveUrl(ep.rest_endpoint_url ?? ep.soap_service_url)

      if (!groups.has(moduleId)) {
        groups.set(moduleId, { module: mod, moduleId, entities: new Map() })
      }
      const group = groups.get(moduleId)!
      if (!group.entities.has(entityId)) {
        group.entities.set(entityId, { entity: ent, entityId, endpoints: [] })
      }
      // Use selected project context when endpoint has no project_id
      const effectiveProjectId = ep.project_id ?? (projectFilter !== '__all__' ? projectFilter : null)

      group.entities.get(entityId)!.endpoints.push({
        ...ep,
        project_id: effectiveProjectId,
        _projectName: projectName,
        _entityName: ent?.entity_name ?? 'Unassigned',
        _moduleName: mod?.module_name ?? 'Unassigned',
        _env: envLabel,
        _instanceUrl: instanceUrl,
        _resolvedUrl: resolvedUrl,
      })
    })

    // Sort: named modules first, then by name
    return Array.from(groups.values()).sort((a, b) => {
      if (!a.module && b.module) return 1
      if (a.module && !b.module) return -1
      return (a.module?.module_name ?? '').localeCompare(b.module?.module_name ?? '')
    })
  }, [filtered, moduleMap, entityMap, projectMap, projectFilter, availableProjects, projectConfigMap])

  // ─── Summary stats ───
  const stats = useMemo(() => {
    const total = allEndpoints.length
    const rest = allEndpoints.filter(e => e.protocol === 'REST').length
    const soap = allEndpoints.filter(e => e.protocol === 'SOAP').length
    const active = allEndpoints.filter(e => e.is_active).length
    const projectCount = new Set(allEndpoints.map(e => e.project_id).filter(Boolean)).size
    return { total, rest, soap, active, projectCount }
  }, [allEndpoints])

  function toggleModule(moduleId: string) {
    setExpandedModules(prev => {
      const next = new Set(prev)
      if (next.has(moduleId)) next.delete(moduleId)
      else next.add(moduleId)
      return next
    })
  }

  function handleRefresh() {
    void queryClient.invalidateQueries({ queryKey: ['oracle-fusion-endpoints-all'] })
    refetch()
    toast.success('Refreshing endpoints...')
  }

  const lastFetchTime = dataUpdatedAt
    ? new Date(dataUpdatedAt).toLocaleString('en-AU', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' })
    : null

  // ─── If an endpoint is selected, show full-page detail view ───
  if (selectedEndpoint) {
    return (
      <EndpointDetailPage
        endpoint={selectedEndpoint}
        onBack={() => setSelectedEndpoint(null)}
        initialTab={detailSheetTab}
        hasExtractedSchema={schemaStatusMap.has(selectedEndpoint.endpoint_code)}
        pageProjectId={projectFilter !== '__all__' ? projectFilter : null}
      />
    )
  }

  return (
    <div className="space-y-4">
      {/* Summary banner */}
      <div className="grid grid-cols-5 gap-3">
        {[
          { label: 'Total Endpoints', value: stats.total, color: 'text-primary' },
          { label: 'REST', value: stats.rest, color: 'text-blue-400' },
          { label: 'SOAP', value: stats.soap, color: 'text-amber-400' },
          { label: 'Active', value: stats.active, color: 'text-emerald-400' },
          { label: 'Projects', value: stats.projectCount, color: 'text-violet-400' },
        ].map(s => (
          <Card key={s.label} className="bg-card border-border">
            <CardContent className="p-3 text-center">
              <p className={`text-xl font-bold ${s.color}`}>{isLoading ? '-' : s.value}</p>
              <p className="text-[11px] text-muted-foreground mt-0.5">{s.label}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Last fetch timestamp + refresh */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Clock className="w-3.5 h-3.5" />
          {lastFetchTime ? (
            <span>Last fetched: {lastFetchTime}</span>
          ) : (
            <span>Loading...</span>
          )}
        </div>
        <Button variant="outline" size="sm" className="gap-1.5 text-xs h-7"
          onClick={handleRefresh} disabled={isFetching}>
          {isFetching ? (
            <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Fetching...</>
          ) : (
            <><RefreshCw className="w-3.5 h-3.5" /> Re-fetch Endpoints</>
          )}
        </Button>
      </div>

      {/* Filters row */}
      <Card className="bg-card border-border">
        <CardContent className="p-3">
          <div className="flex items-center gap-2">
            <Filter className="w-3.5 h-3.5 text-muted-foreground flex-shrink-0" />
            <div className="relative flex-1 max-w-xs">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
              <Input placeholder="Search endpoints..."
                value={search} onChange={e => setSearch(e.target.value)}
                className="h-7 text-xs pl-8" />
            </div>
            <Select value={domainFilter} onValueChange={setDomainFilter}>
              <SelectTrigger className="w-44 h-7 text-xs">
                <SelectValue placeholder="Domain" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__">All Domains</SelectItem>
                {availableDomains.map(([id, name]) => (
                  <SelectItem key={id} value={id}>{name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={entityFilter} onValueChange={setEntityFilter}>
              <SelectTrigger className="w-48 h-7 text-xs">
                <SelectValue placeholder="Entity / Sub-Entity" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__">All Entities</SelectItem>
                {availableEntities.map(([id, name]) => (
                  <SelectItem key={id} value={id}>{name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={protocolFilter} onValueChange={setProtocolFilter}>
              <SelectTrigger className="w-28 h-7 text-xs">
                <SelectValue placeholder="Protocol" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__">All</SelectItem>
                <SelectItem value="REST">REST</SelectItem>
                <SelectItem value="SOAP">SOAP</SelectItem>
              </SelectContent>
            </Select>
            <Select value={projectFilter} onValueChange={setProjectFilter}>
              <SelectTrigger className="w-64 h-7 text-xs">
                <SelectValue placeholder="Project" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__">All Projects</SelectItem>
                {availableProjects.map(([id, info]) => (
                  <SelectItem key={id} value={id}>
                    {info.name}{info.env ? ` — ${info.env}` : ''}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {(domainFilter !== '__all__' || entityFilter !== '__all__' || protocolFilter !== '__all__' || projectFilter !== '__all__' || search) && (
              <Button variant="ghost" size="sm" className="text-xs h-7 px-2 text-muted-foreground"
                onClick={() => { _setDomainFilter('__all__'); _setEntityFilter('__all__'); _setProtocolFilter('__all__'); _setProjectFilter('__all__'); _setSearch(''); sessionStorage.removeItem(FILTER_STORAGE_KEY) }}>
                Clear
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Environment connection banner — visible when a project is selected */}
      {projectFilter !== '__all__' && (() => {
        const projEntry = availableProjects.find(([id]) => id === projectFilter)
        const projInfo = projEntry?.[1]
        const configs = projectConfigMap.get(projectFilter) ?? []
        const activeConfig = configs.find(c => c.is_active) ?? configs[0]
        if (!projInfo) return null
        return (
          <Card className="bg-card border-border">
            <CardContent className="p-3 flex items-center gap-4">
              <div className="w-9 h-9 rounded-xl bg-emerald-500/15 flex items-center justify-center flex-shrink-0">
                <Globe className="w-4.5 h-4.5 text-emerald-400" />
              </div>
              <div className="min-w-0">
                <p className="text-sm font-medium text-foreground">
                  {projInfo.name}{projInfo.configName ? ` — ${projInfo.configName}` : ''}
                </p>
                <p className="text-[11px] text-muted-foreground truncate">
                  {projInfo.instanceUrl || 'No environment configured'}
                </p>
              </div>
              {projInfo.env && (
                <Badge className="bg-cyan-500/15 text-cyan-400 border-cyan-500/20 text-[10px]">
                  {projInfo.env}
                </Badge>
              )}
              {activeConfig?.oracle_cloud_version && (
                <span className="text-[11px] text-muted-foreground">v{activeConfig.oracle_cloud_version}</span>
              )}
              {activeConfig?.rest_api_version && (
                <span className="text-[11px] text-muted-foreground">REST {activeConfig.rest_api_version}</span>
              )}
              {activeConfig?.last_test_status && (
                <Badge className={`text-[10px] ml-auto ${
                  activeConfig.last_test_status.toLowerCase() === 'success'
                    ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/20'
                    : 'bg-red-500/15 text-red-400 border-red-500/20'
                }`}>
                  <CheckCircle2 className="w-3 h-3 mr-1" />
                  {activeConfig.last_test_status.toLowerCase() === 'success' ? 'Connected' : 'Failed'}
                </Badge>
              )}
            </CardContent>
          </Card>
        )
      })()}

      {/* Results count */}
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <span>{filtered.length} endpoint{filtered.length !== 1 ? 's' : ''}</span>
        {filtered.length !== allEndpoints.length && (
          <span className="text-muted-foreground/60">(filtered from {allEndpoints.length})</span>
        )}
        <span className="text-muted-foreground/40">|</span>
        <span>{groupedByModule.length} domain{groupedByModule.length !== 1 ? 's' : ''}</span>
      </div>

      {/* Endpoint tree: grouped by Module → Entity */}
      {isLoading ? (
        <Card className="bg-card border-border">
          <CardContent className="p-8 text-center">
            <Loader2 className="w-6 h-6 animate-spin text-primary mx-auto mb-2" />
            <p className="text-sm text-muted-foreground">Loading endpoints...</p>
          </CardContent>
        </Card>
      ) : filtered.length === 0 ? (
        <Card className="bg-card border-border">
          <CardContent className="p-8 text-center">
            <Radar className="w-8 h-8 text-muted-foreground mx-auto mb-2" />
            <p className="text-sm text-muted-foreground">
              {allEndpoints.length === 0
                ? 'No endpoints configured yet. Run Endpoint Discovery from a project to populate.'
                : 'No endpoints match the current filters.'}
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-2">
          {groupedByModule.map(group => {
            const moduleId = group.moduleId
            const moduleName = group.module?.module_name ?? 'Unassigned Module'
            const moduleCode = group.module?.module_code ?? ''
            const moduleEndpointCount = Array.from(group.entities.values()).reduce((s, e) => s + e.endpoints.length, 0)
            const isExpanded = expandedModules.has(moduleId) || !!search
            const entitiesArr = Array.from(group.entities.values()).sort((a, b) =>
              (a.entity?.entity_name ?? '').localeCompare(b.entity?.entity_name ?? ''))

            return (
              <Card key={moduleId} className="bg-card border-border overflow-hidden">
                {/* Module header */}
                <button
                  className="w-full flex items-center gap-3 px-4 py-3 hover:bg-muted/30 transition-colors text-left"
                  onClick={() => toggleModule(moduleId)}
                >
                  {isExpanded
                    ? <ChevronDown className="w-4 h-4 text-muted-foreground flex-shrink-0" />
                    : <ChevronRight className="w-4 h-4 text-muted-foreground flex-shrink-0" />}
                  <Layers className="w-4 h-4 text-primary flex-shrink-0" />
                  <span className="text-sm font-semibold text-foreground">{moduleName}</span>
                  {moduleCode && (
                    <Badge variant="outline" className="text-[10px] font-mono">{moduleCode}</Badge>
                  )}
                  <span className="text-xs text-muted-foreground ml-auto">
                    {moduleEndpointCount} endpoint{moduleEndpointCount !== 1 ? 's' : ''}
                    {' '}across {entitiesArr.length} entit{entitiesArr.length !== 1 ? 'ies' : 'y'}
                  </span>
                </button>

                {/* Expanded: entities + endpoints */}
                {isExpanded && (
                  <div className="border-t border-border">
                    {entitiesArr.map(({ entity, entityId, endpoints: eps }) => (
                      <div key={entityId} className="border-b border-border/50 last:border-b-0">
                        {/* Entity subheader */}
                        <div className="flex items-center gap-2 px-4 py-2 bg-muted/20">
                          <Database className="w-3.5 h-3.5 text-muted-foreground" />
                          <span className="text-xs font-medium text-foreground">
                            {entity?.entity_name ?? 'Unassigned Entity'}
                          </span>
                          {entity?.entity_code && (
                            <span className="text-[10px] font-mono text-muted-foreground">{entity.entity_code}</span>
                          )}
                          {entity?.domain && (
                            <Badge variant="outline" className="text-[10px]">{entity.domain}</Badge>
                          )}
                          <span className="text-[11px] text-muted-foreground ml-auto">
                            {eps.length} endpoint{eps.length !== 1 ? 's' : ''}
                          </span>
                        </div>

                        {/* Endpoints table */}
                        <table className="w-full">
                          <thead>
                            <tr className="bg-muted/10">
                              {['Method', 'Endpoint', 'URL / Operation', 'Data Table', 'Schema', 'Status', 'Actions'].map(h => (
                                <th key={h} className={`text-[10px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-1.5 text-left ${h === 'Actions' ? 'w-32' : h === 'Method' ? 'w-20' : h === 'Schema' ? 'w-20' : ''}`}>{h}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {eps.map(ep => {
                              const httpMethod = ep.rest_method ?? (ep.protocol === 'SOAP' ? 'POST' : 'GET')
                              const methodColors: Record<string, string> = {
                                GET:    'bg-emerald-500/15 text-emerald-400 border-emerald-500/25',
                                POST:   'bg-blue-500/15 text-blue-400 border-blue-500/25',
                                PUT:    'bg-amber-500/15 text-amber-400 border-amber-500/25',
                                PATCH:  'bg-violet-500/15 text-violet-400 border-violet-500/25',
                                DELETE: 'bg-red-500/15 text-red-400 border-red-500/25',
                              }
                              const methodColor = methodColors[httpMethod.toUpperCase()] ?? 'bg-muted text-muted-foreground border-border'
                              const hasSchema = schemaStatusMap.has(ep.endpoint_code)
                              const testedConfig = ep.project_id ? projectTestedMap.get(ep.project_id) : undefined

                              return (
                                <tr key={ep.id} className="border-t border-border/30 hover:bg-muted/15 transition-colors cursor-pointer"
                                  onClick={() => { setSelectedEndpoint(ep); setDetailSheetTab('description');  }}>
                                  <td className="px-4 py-2">
                                    <Badge variant="outline" className={`text-[9px] font-mono font-bold tracking-wider ${methodColor}`}>
                                      {httpMethod.toUpperCase()}
                                    </Badge>
                                  </td>
                                  <td className="px-4 py-2">
                                    <div>
                                      <p className="text-xs font-medium text-foreground">{humanizeFieldName(ep.endpoint_name)}</p>
                                      <p className="text-[10px] font-mono text-muted-foreground">{ep.endpoint_code}</p>
                                    </div>
                                  </td>
                                  <td className="px-4 py-2">
                                    <p className="text-[11px] font-mono text-muted-foreground truncate max-w-md" title={ep._resolvedUrl || ep.rest_endpoint_url || ep.soap_service_url || ''}>
                                      {ep._resolvedUrl || ep.rest_endpoint_url || ep.soap_operation || '-'}
                                    </p>
                                  </td>
                                  <td className="px-4 py-2">
                                    <span className="text-[11px] font-mono text-muted-foreground">{ep.clientdata_table_name}</span>
                                  </td>
                                  <td className="px-4 py-2">
                                    {hasSchema ? (
                                      <Badge variant="outline" className="text-[9px] bg-emerald-500/10 text-emerald-400 border-emerald-500/20">
                                        <FileJson className="w-2.5 h-2.5 mr-0.5" /> Yes
                                      </Badge>
                                    ) : (
                                      <span className="text-[10px] text-muted-foreground/50">—</span>
                                    )}
                                  </td>
                                  <td className="px-4 py-2">
                                    <Badge variant="outline" className={`text-[10px] ${
                                      ep.is_active
                                        ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                                        : 'bg-muted text-muted-foreground border-border'
                                    }`}>
                                      {ep.is_active ? 'Active' : 'Inactive'}
                                    </Badge>
                                  </td>
                                  <td className="px-4 py-2">
                                    <div className="flex items-center gap-1">
                                      <Button
                                        variant="ghost" size="sm"
                                        className="h-6 w-6 p-0 text-muted-foreground hover:text-foreground"
                                        title="View details"
                                        onClick={(e) => { e.stopPropagation(); setSelectedEndpoint(ep); setDetailSheetTab('description');  }}
                                      >
                                        <Eye className="w-3.5 h-3.5" />
                                      </Button>
                                      {!hasSchema && testedConfig && (
                                        <Button
                                          variant="ghost" size="sm"
                                          className="h-6 w-6 p-0 text-muted-foreground hover:text-blue-400"
                                          title={`Extract schema via ${testedConfig.env}`}
                                          disabled={extractSchemaMutation.isPending}
                                          onClick={(e) => {
                                            e.stopPropagation()
                                            extractSchemaMutation.mutate({
                                              endpoint_url: ep.rest_endpoint_url || ep.soap_service_url || '',
                                              protocol: ep.protocol,
                                              endpoint_code: ep.endpoint_code,
                                              project_id: ep.project_id || null,
                                              oracle_environment: testedConfig.env,
                                            }, {
                                              onSuccess: (res) => {
                                                toast.info(res.message || 'Schema extraction queued (worker task)')
                                                void queryClient.invalidateQueries({ queryKey: ['oracle-fusion-schemas-all'] })
                                              },
                                              onError: () => toast.error(`${ep.endpoint_name}: Extraction failed`),
                                            })
                                          }}
                                        >
                                          {extractSchemaMutation.isPending
                                            ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                            : <Zap className="w-3.5 h-3.5" />}
                                        </Button>
                                      )}
                                      <Button
                                        variant="ghost" size="sm"
                                        className="h-6 w-6 p-0 text-muted-foreground hover:text-emerald-400"
                                        title="Validate config"
                                        disabled={validatingId === ep.id}
                                        onClick={(e) => {
                                          e.stopPropagation()
                                          setValidatingId(ep.id)
                                          oracleFusionApi.validateEndpoint(ep.id)
                                            .then((res) => {
                                              const valid = (res as Record<string, unknown>).is_valid ?? (res as Record<string, unknown>).valid
                                              if (valid) toast.success(`${ep.endpoint_name}: Config valid`)
                                              else toast.warning(`${ep.endpoint_name}: Validation issues found`)
                                            })
                                            .catch(() => toast.error(`${ep.endpoint_name}: Validation failed`))
                                            .finally(() => setValidatingId(null))
                                        }}
                                      >
                                        {validatingId === ep.id
                                          ? <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                          : <ShieldCheck className="w-3.5 h-3.5" />}
                                      </Button>
                                      <Button
                                        variant="ghost" size="sm"
                                        className="h-6 w-6 p-0 text-muted-foreground hover:text-amber-400"
                                        title="Edit endpoint"
                                        onClick={(e) => { e.stopPropagation(); setEditEndpoint(ep); setEditDialogOpen(true) }}
                                      >
                                        <Pencil className="w-3.5 h-3.5" />
                                      </Button>
                                    </div>
                                  </td>
                                </tr>
                              )
                            })}
                          </tbody>
                        </table>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            )
          })}
        </div>
      )}

      {/* Endpoint Edit Dialog */}
      {editEndpoint && (
        <EndpointConfigDialog
          open={editDialogOpen}
          onOpenChange={setEditDialogOpen}
          projectId={editEndpoint.project_id ?? ''}
          erpSystemId={editEndpoint.erp_system_id ?? ''}
          erpModuleId={editEndpoint.erp_module_id ?? null}
          entityTypeId={editEndpoint.entity_type_id ?? null}
          endpoint={editEndpoint}
        />
      )}
    </div>
  )
}


// ─── Discovery Runs Tab (unchanged from before) ──────────────────────────

function DiscoveryRunsTab() {
  // Project selection
  const [projectId, setProjectId] = useState('')
  const { data: projectsData } = useProjects({ limit: 200 })
  const projects = projectsData?.items ?? []

  // Run state
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState('runs')

  // Start discovery form
  const [podBaseUrl, setPodBaseUrl] = useState('')
  const [discoveryType, setDiscoveryType] = useState('rest')
  const [authType, setAuthType] = useState('BASIC')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  // Results filter state
  const [actionFilter, setActionFilter] = useState('__all__')
  const [reviewFilter, setReviewFilter] = useState('__all__')
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [reviewingResultId, setReviewingResultId] = useState<string | null>(null)

  // Queries
  const { data: runsData, isLoading: runsLoading } = useDiscoveryRuns(
    projectId ? { project_id: projectId, limit: 50 } : undefined,
  )
  const runs = runsData?.items ?? []

  // Polling active run
  const activeRun = runs.find(r => r.status === 'pending' || r.status === 'in_progress')
  const pollingRunId = activeRun?.id
  useDiscoveryRunPolling(pollingRunId, !!pollingRunId)

  // Selected run details
  const { data: resultsData, isLoading: resultsLoading } = useDiscoveryResults(
    selectedRunId ?? undefined,
    {
      action: actionFilter === '__all__' ? undefined : actionFilter,
      review_status: reviewFilter === '__all__' ? undefined : reviewFilter,
      limit: 200,
    },
  )
  const results = resultsData?.items ?? []
  const { data: summary } = useDiscoverySummary(selectedRunId ?? undefined)
  const { data: diffReport, isLoading: diffLoading } = useDiscoveryDiffReport(
    activeTab === 'diff' ? (selectedRunId ?? undefined) : undefined,
  )

  const reviewingResult = reviewingResultId
    ? results.find(r => r.id === reviewingResultId) ?? null
    : null

  // Mutations
  const startDiscovery = useStartDiscovery()
  const cancelDiscovery = useCancelDiscovery()
  const reviewResult = useReviewResult()
  const bulkReview = useBulkReview()
  const commitDiscovery = useCommitDiscovery()

  function handleStartDiscovery() {
    if (!projectId || !podBaseUrl) {
      toast.error('Project and Pod URL are required')
      return
    }
    startDiscovery.mutate({
      project_id: projectId,
      pod_base_url: podBaseUrl,
      discovery_type: discoveryType,
      auth_type: authType,
      username: username || undefined,
      password: password || undefined,
      initiated_by: 'ui-user',
    }, {
      onSuccess: (run) => {
        toast.success('Discovery started')
        setSelectedRunId(run.id)
        setActiveTab('results')
      },
      onError: () => toast.error('Failed to start discovery'),
    })
  }

  function handleCancelRun(runId: string) {
    cancelDiscovery.mutate(runId, {
      onSuccess: () => toast.success('Discovery cancelled'),
      onError: () => toast.error('Failed to cancel'),
    })
  }

  function handleViewRun(runId: string) {
    setSelectedRunId(runId)
    setActiveTab('results')
  }

  function handleSubmitReview(resultId: string, data: Parameters<typeof reviewResult.mutate>[0]['data']) {
    if (!selectedRunId) return
    reviewResult.mutate({ runId: selectedRunId, resultId, data }, {
      onSuccess: () => {
        toast.success('Review submitted')
        setReviewingResultId(null)
      },
      onError: () => toast.error('Review failed'),
    })
  }

  function handleBulkReview(status: string, notes: string) {
    if (!selectedRunId || selectedIds.length === 0) return
    bulkReview.mutate({
      runId: selectedRunId,
      data: {
        result_ids: selectedIds,
        review_status: status,
        review_notes: notes || undefined,
      },
    }, {
      onSuccess: (res) => {
        toast.success(`${res.updated} results updated`)
        setSelectedIds([])
        setReviewingResultId(null)
      },
      onError: () => toast.error('Bulk review failed'),
    })
  }

  function handleCommit() {
    if (!selectedRunId) return
    commitDiscovery.mutate({
      runId: selectedRunId,
      data: { commit_new: true, commit_updated: true, committed_by: 'ui-user' },
    }, {
      onSuccess: (res) => {
        toast.success(`Committed: ${res.endpoints_created} endpoints created, ${res.endpoints_updated} updated`)
      },
      onError: () => toast.error('Commit failed'),
    })
  }

  return (
    <div className="space-y-4">
      {/* Project selector */}
      <div className="flex items-center gap-2">
        <Select value={projectId} onValueChange={setProjectId}>
          <SelectTrigger className="w-56 h-8 text-xs">
            <SelectValue placeholder="Select project..." />
          </SelectTrigger>
          <SelectContent>
            {projects.map(p => (
              <SelectItem key={p.id} value={p.id}>{p.project_name}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {!projectId ? (
        <Card className="bg-card border-border">
          <CardContent className="p-8 text-center">
            <Radar className="w-10 h-10 text-muted-foreground mx-auto mb-3" />
            <p className="text-sm text-muted-foreground">Select a project to manage discovery runs.</p>
          </CardContent>
        </Card>
      ) : (
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList>
            <TabsTrigger value="runs" className="text-xs">Discovery Runs</TabsTrigger>
            <TabsTrigger value="start" className="text-xs">New Discovery</TabsTrigger>
            {selectedRunId && (
              <>
                <TabsTrigger value="results" className="text-xs">
                  Results {summary ? `(${summary.total_resources_found})` : ''}
                </TabsTrigger>
                <TabsTrigger value="diff" className="text-xs">Diff Report</TabsTrigger>
              </>
            )}
          </TabsList>

          <TabsContent value="runs" className="mt-4">
            <DiscoveryRunList
              runs={runs}
              isLoading={runsLoading}
              onViewRun={handleViewRun}
              onCancelRun={handleCancelRun}
            />
          </TabsContent>

          <TabsContent value="start" className="mt-4">
            <Card className="bg-card border-border max-w-xl">
              <CardContent className="p-5 space-y-4">
                <h3 className="text-sm font-semibold text-foreground">Start Discovery</h3>
                <div className="space-y-3">
                  <div>
                    <label className="text-[11px] text-muted-foreground font-medium">Pod Base URL</label>
                    <Input placeholder="https://fa-xxxx.oraclecloud.com" value={podBaseUrl}
                      onChange={e => setPodBaseUrl(e.target.value)}
                      className="h-8 text-xs mt-1" />
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="text-[11px] text-muted-foreground font-medium">Discovery Type</label>
                      <Select value={discoveryType} onValueChange={setDiscoveryType}>
                        <SelectTrigger className="h-8 text-xs mt-1"><SelectValue /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="rest">REST</SelectItem>
                          <SelectItem value="soap">SOAP</SelectItem>
                          <SelectItem value="both">Both</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <label className="text-[11px] text-muted-foreground font-medium">Auth Type</label>
                      <Select value={authType} onValueChange={setAuthType}>
                        <SelectTrigger className="h-8 text-xs mt-1"><SelectValue /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="BASIC">Basic Auth</SelectItem>
                          <SelectItem value="TOKEN">Bearer Token</SelectItem>
                          <SelectItem value="NONE">None</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                  {authType === 'BASIC' && (
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="text-[11px] text-muted-foreground font-medium">Username</label>
                        <Input value={username} onChange={e => setUsername(e.target.value)}
                          className="h-8 text-xs mt-1" />
                      </div>
                      <div>
                        <label className="text-[11px] text-muted-foreground font-medium">Password</label>
                        <Input type="password" value={password} onChange={e => setPassword(e.target.value)}
                          className="h-8 text-xs mt-1" />
                      </div>
                    </div>
                  )}
                  <Button className="w-full gap-1.5 text-xs h-8" onClick={handleStartDiscovery}
                    disabled={startDiscovery.isPending || !podBaseUrl}>
                    {startDiscovery.isPending ? (
                      <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Starting...</>
                    ) : (
                      <><Play className="w-3.5 h-3.5" /> Start Discovery</>
                    )}
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {selectedRunId && (
            <TabsContent value="results" className="mt-4">
              <div className="flex gap-4">
                <div className="flex-1 min-w-0">
                  {(selectedIds.length > 0 || summary) && (
                    <div className="flex items-center gap-2 mb-3">
                      {selectedIds.length > 0 && (
                        <Button size="sm" variant="outline" className="gap-1 text-xs h-7"
                          onClick={() => setReviewingResultId(null)}>
                          <CheckCircle2 className="w-3 h-3" /> Bulk Review ({selectedIds.length})
                        </Button>
                      )}
                      {summary && summary.approved > 0 && (
                        <Button size="sm" className="gap-1 text-xs h-7 ml-auto"
                          onClick={handleCommit} disabled={commitDiscovery.isPending}>
                          {commitDiscovery.isPending ? (
                            <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Committing...</>
                          ) : (
                            <><Send className="w-3.5 h-3.5" /> Commit {summary.approved} Approved</>
                          )}
                        </Button>
                      )}
                    </div>
                  )}
                  <DiscoveryResultsTable
                    results={results}
                    summary={summary}
                    isLoading={resultsLoading}
                    actionFilter={actionFilter}
                    reviewFilter={reviewFilter}
                    onActionFilterChange={setActionFilter}
                    onReviewFilterChange={setReviewFilter}
                    selectedIds={selectedIds}
                    onSelectionChange={setSelectedIds}
                    onReviewSingle={setReviewingResultId}
                  />
                </div>
                {(reviewingResultId || selectedIds.length > 0) && (
                  <div className="w-80 flex-shrink-0">
                    <DiscoveryReviewPanel
                      result={reviewingResult}
                      bulkCount={reviewingResultId ? 0 : selectedIds.length}
                      onClose={() => { setReviewingResultId(null); setSelectedIds([]) }}
                      onSubmitReview={handleSubmitReview}
                      onBulkReview={handleBulkReview}
                      isSubmitting={reviewResult.isPending || bulkReview.isPending}
                    />
                  </div>
                )}
              </div>
            </TabsContent>
          )}

          {selectedRunId && (
            <TabsContent value="diff" className="mt-4">
              <div className="flex items-center gap-2 mb-3">
                <GitCompare className="w-4 h-4 text-muted-foreground" />
                <h3 className="text-sm font-semibold text-foreground">Diff Report</h3>
                {diffReport && (
                  <Badge variant="outline" className="text-[11px]">
                    {diffReport.total_diffs} changes
                  </Badge>
                )}
              </div>
              <DiscoveryDiffViewer report={diffReport} isLoading={diffLoading} />
            </TabsContent>
          )}
        </Tabs>
      )}
    </div>
  )
}


// ─── Main Page ───────────────────────────────────────────────────────────

export default function OracleDiscoveryPage() {
  const [mainTab, setMainTab] = useState('endpoints')

  return (
    <div className="space-y-5 max-w-[1400px]">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-foreground">Endpoint Discovery</h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            Discover, classify, and manage Oracle Fusion REST/SOAP endpoints across all projects
          </p>
        </div>
      </div>

      {/* Main tabs */}
      <Tabs value={mainTab} onValueChange={setMainTab}>
        <TabsList>
          <TabsTrigger value="endpoints" className="text-xs gap-1.5">
            <Globe className="w-3.5 h-3.5" /> Endpoint Catalog
          </TabsTrigger>
          <TabsTrigger value="discovery" className="text-xs gap-1.5">
            <Radar className="w-3.5 h-3.5" /> Discovery Runs
          </TabsTrigger>
        </TabsList>

        <TabsContent value="endpoints" className="mt-4">
          <EndpointCatalogTab />
        </TabsContent>

        <TabsContent value="discovery" className="mt-4">
          <DiscoveryRunsTab />
        </TabsContent>
      </Tabs>
    </div>
  )
}
