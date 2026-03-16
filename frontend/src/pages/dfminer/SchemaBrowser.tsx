// ============================================================================
// DFMiner — Live Schema Browser
// Fetches tables/views/columns from the connected Oracle pod via BIP/REST.
// Expandable tree with module grouping, search, and column details.
// ============================================================================

import { useState, useMemo, useCallback } from 'react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import {
  Tooltip, TooltipContent, TooltipTrigger,
} from '@/components/ui/tooltip'
import {
  Search, Table2, ChevronRight, ChevronDown, Copy, Play,
  Loader2, RefreshCw, Database, Columns3, Eye, AlertCircle,
  KeyRound, ListTree, Package, Zap, Hash,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useDFMinerSchemaTables,
  useDFMinerSchemaColumns,
  useDFMinerSchemaIndexes,
  useDFMinerSchemaPackages,
  useRefreshDFMinerSchema,
  useBrowseSchemaTables,
  useBrowseSchemaColumns,
} from '@/hooks/useDFMiner'
import type { SchemaTableInfo, SchemaColumnInfo, SchemaIndexInfo, SchemaPackageInfo } from '@/lib/dfminer-types'
import { DATA_SOURCE_MODULES, DATA_SOURCE_LABELS } from '@/lib/dfminer-constants'

// ─── Wildcard search utility ────────────────────────────────────────────────

function matchesWildcard(pattern: string, value: string): boolean {
  if (!pattern) return true
  const upper = pattern.toUpperCase()
  const target = value.toUpperCase()
  // No wildcards → substring match (backward compatible)
  if (!upper.includes('*') && !upper.includes('?')) {
    return target.includes(upper)
  }
  // Convert wildcards to regex: * → .*, ? → ., escape rest
  const escaped = upper.replace(/([.+^${}()|[\]\\])/g, '\\$1')
  const re = escaped.replace(/\*/g, '.*').replace(/\?/g, '.')
  return new RegExp(`^${re}$`).test(target)
}

interface SchemaBrowserProps {
  connectionId?: string
  connectorType?: string
  bipAvailable?: boolean
  bipDataSource?: string | null
  onSelect: (sql: string) => void
  onRun: (sql: string) => void
}

// ─── Module labels ──────────────────────────────────────────────────────────

const MODULE_LABELS: Record<string, string> = {
  AP: 'Payables (AP)',
  PO: 'Procurement (PO)',
  AR: 'Receivables (AR)',
  GL: 'General Ledger (GL)',
  FA: 'Fixed Assets (FA)',
  CE: 'Cash Mgmt (CE)',
  PAY: 'Payments (PAY)',
  HCM: 'Human Capital (HCM)',
  TAX: 'Tax (ZX)',
  INV: 'Inventory (INV)',
  COST: 'Costing (CST)',
  RCV: 'Receiving (RCV)',
  OKC: 'Contracts (OKC)',
  FUN: 'Intercompany (FUN)',
  FND: 'Foundation (FND)',
  WF: 'Workflow (WF)',
  PIM: 'Product Info (PIM)',
  SCM: 'Supply Chain (SCM)',
  OM: 'Order Mgmt (OM)',
  PRICE: 'Pricing (QP)',
  PROC: 'Procurement Self-Service',
  PLAN: 'Planning (ZPB)',
}

// ─── Column Info Row ────────────────────────────────────────────────────────

function ColumnRow({ col }: { col: SchemaColumnInfo }) {
  const typeStr = col.data_precision
    ? `${col.data_type}(${col.data_precision}${col.data_scale ? `,${col.data_scale}` : ''})`
    : col.data_length && col.data_type !== 'DATE' && col.data_type !== 'CLOB' && col.data_type !== 'BLOB'
      ? `${col.data_type}(${col.data_length})`
      : col.data_type

  return (
    <div
      className="flex items-center gap-1 px-2 py-0.5 text-[10px] hover:bg-muted/30 rounded group cursor-grab active:cursor-grabbing"
      draggable
      onDragStart={e => {
        e.dataTransfer.setData('text/plain', col.column_name)
        e.dataTransfer.effectAllowed = 'copy'
      }}
    >
      {col.nullable === 'N' ? (
        <KeyRound className="w-2.5 h-2.5 text-amber-500 flex-shrink-0" />
      ) : (
        <Columns3 className="w-2.5 h-2.5 text-muted-foreground/50 flex-shrink-0" />
      )}
      <span className="font-mono flex-1 truncate">{col.column_name}</span>
      <span className="text-muted-foreground tabular-nums flex-shrink-0">{typeStr}</span>
      <button
        className="p-0.5 rounded hover:bg-muted opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0"
        onClick={(e) => {
          e.stopPropagation()
          navigator.clipboard.writeText(col.column_name)
          toast.success(`Copied ${col.column_name}`)
        }}
      >
        <Copy className="w-2.5 h-2.5" />
      </button>
    </div>
  )
}

// ─── Index Info Row ─────────────────────────────────────────────────────────

function IndexRow({ idx }: { idx: SchemaIndexInfo }) {
  const label = idx.uniqueness === 'UNIQUE' ? 'UQ' : 'IX'
  return (
    <div className="flex items-center gap-1 px-2 py-0.5 text-[10px] hover:bg-muted/30 rounded group">
      <Hash className="w-2.5 h-2.5 text-blue-400 flex-shrink-0" />
      <span className="font-mono truncate flex-1">{idx.index_name}</span>
      <Badge variant="outline" className="text-[8px] px-1 py-0 h-3.5 flex-shrink-0">
        {label}
      </Badge>
      <Tooltip>
        <TooltipTrigger asChild>
          <span className="text-muted-foreground text-[9px] truncate max-w-[100px] flex-shrink-0 cursor-help">
            {idx.columns.join(', ')}
          </span>
        </TooltipTrigger>
        <TooltipContent side="right" className="max-w-[300px]">
          <p className="text-xs font-mono">{idx.index_name}</p>
          <p className="text-[10px] text-muted-foreground mt-0.5">
            {idx.index_type} · {idx.uniqueness}
          </p>
          <p className="text-[10px] mt-1">Columns: {idx.columns.join(', ')}</p>
        </TooltipContent>
      </Tooltip>
    </div>
  )
}

// ─── Package Info Row ───────────────────────────────────────────────────────

function PackageRow({ pkg }: { pkg: SchemaPackageInfo }) {
  const icon = pkg.object_type === 'PACKAGE'
    ? <Package className="w-2.5 h-2.5 text-purple-400 flex-shrink-0" />
    : pkg.object_type === 'FUNCTION'
      ? <Zap className="w-2.5 h-2.5 text-amber-400 flex-shrink-0" />
      : <Play className="w-2.5 h-2.5 text-emerald-400 flex-shrink-0" />

  return (
    <div className="flex items-center gap-1 px-2 py-0.5 text-[10px] hover:bg-muted/30 rounded group">
      {icon}
      <span className="font-mono truncate flex-1">{pkg.object_name}</span>
      <Badge variant="outline" className="text-[8px] px-1 py-0 h-3.5 flex-shrink-0">
        {pkg.object_type === 'PACKAGE' ? 'PKG' : pkg.object_type === 'FUNCTION' ? 'FN' : 'PROC'}
      </Badge>
      {pkg.status !== 'VALID' && (
        <Badge variant="destructive" className="text-[8px] px-1 py-0 h-3.5 flex-shrink-0">
          {pkg.status}
        </Badge>
      )}
      <button
        className="p-0.5 rounded hover:bg-muted opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0"
        onClick={() => {
          navigator.clipboard.writeText(pkg.object_name)
          toast.success(`Copied ${pkg.object_name}`)
        }}
      >
        <Copy className="w-2.5 h-2.5" />
      </button>
    </div>
  )
}

// ─── Table Row with expandable columns ──────────────────────────────────────

function TableRow({
  table,
  connectionId,
  isOracleFusion,
  expanded,
  onToggle,
  onRun,
}: {
  table: SchemaTableInfo
  connectionId: string
  isOracleFusion: boolean
  expanded: boolean
  onToggle: () => void
  onSelect: (sql: string) => void
  onRun: (sql: string) => void
}) {
  // Oracle Fusion: BIP schema cache columns
  const { data: colData, isLoading: bipColLoading } = useDFMinerSchemaColumns(
    expanded && isOracleFusion ? connectionId : undefined,
    expanded && isOracleFusion ? table.table_name : undefined,
  )
  // Non-Oracle: adapter-based column browse
  const { data: adapterColData, isLoading: adapterColLoading } = useBrowseSchemaColumns(
    expanded && !isOracleFusion ? connectionId : null,
    expanded && !isOracleFusion ? table.table_name : null,
  )
  const { data: idxData } = useDFMinerSchemaIndexes(
    expanded && isOracleFusion ? connectionId : undefined,
    expanded && isOracleFusion ? table.table_name : undefined,
  )

  // Normalize adapter columns to SchemaColumnInfo format
  const columns: SchemaColumnInfo[] = isOracleFusion
    ? (colData?.columns ?? [])
    : (adapterColData?.columns ?? []).map((c, i) => ({
        column_name: c.name,
        data_type: c.data_type,
        data_length: c.max_length,
        data_precision: null,
        data_scale: null,
        nullable: c.nullable ? 'Y' : 'N',
        column_id: i + 1,
      }))
  const colLoading = isOracleFusion ? bipColLoading : adapterColLoading
  const colCached = isOracleFusion ? colData?.cached : false

  const rowCountLabel = table.num_rows != null
    ? table.num_rows >= 1_000_000 ? `${(table.num_rows / 1_000_000).toFixed(1)}M`
      : table.num_rows >= 1_000 ? `${Math.round(table.num_rows / 1_000)}K`
        : String(table.num_rows)
    : null

  return (
    <div className="mb-0.5">
      <div
        className="group flex items-center gap-1 px-2 py-1 rounded hover:bg-muted/50 transition-colors cursor-pointer"
        draggable
        onDragStart={e => {
          e.dataTransfer.setData('text/plain', table.table_name)
          e.dataTransfer.effectAllowed = 'copy'
        }}
        onClick={onToggle}
      >
        {expanded ? (
          <ChevronDown className="w-3 h-3 text-muted-foreground flex-shrink-0" />
        ) : (
          <ChevronRight className="w-3 h-3 text-muted-foreground flex-shrink-0" />
        )}
        {table.table_type === 'VIEW' ? (
          <Eye className="w-3 h-3 text-blue-400 flex-shrink-0" />
        ) : (
          <Table2 className="w-3 h-3 text-muted-foreground flex-shrink-0" />
        )}
        <span className="text-[11px] font-mono font-medium truncate flex-1">{table.table_name}</span>
        {rowCountLabel && (
          <span className="text-[9px] text-muted-foreground tabular-nums flex-shrink-0">{rowCountLabel}</span>
        )}
        <div className="flex gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0">
          <button
            className="p-0.5 rounded hover:bg-muted"
            onClick={e => {
              e.stopPropagation()
              navigator.clipboard.writeText(table.table_name)
              toast.success(`Copied ${table.table_name}`)
            }}
            title="Copy table name"
          >
            <Copy className="w-2.5 h-2.5" />
          </button>
          <button
            className="p-0.5 rounded hover:bg-muted text-emerald-400"
            onClick={e => {
              e.stopPropagation()
              onRun(`SELECT * FROM ${table.table_name} FETCH FIRST 100 ROWS ONLY`)
            }}
            title="Run SELECT * (top 100)"
          >
            <Play className="w-2.5 h-2.5" />
          </button>
        </div>
      </div>

      {expanded && (
        <div className="ml-5 border-l border-border/40 pl-0.5 pb-1">
          {colLoading ? (
            <div className="flex items-center gap-1.5 px-2 py-2 text-[10px] text-muted-foreground">
              <Loader2 className="w-3 h-3 animate-spin" />
              Loading columns...
            </div>
          ) : columns.length ? (
            <>
              <div className="px-2 py-0.5 text-[9px] text-muted-foreground">
                {columns.length} columns {colCached && '(cached)'}
              </div>
              {columns.map(col => (
                <ColumnRow key={col.column_name} col={col} />
              ))}
            </>
          ) : (
            <div className="px-2 py-2 text-[10px] text-muted-foreground">
              No columns found
            </div>
          )}

          {/* Indexes section — shown only when data is available */}
          {idxData && idxData.indexes.length > 0 && (
            <>
              <div className="px-2 pt-1.5 pb-0.5 text-[9px] text-muted-foreground flex items-center gap-1">
                <ListTree className="w-2.5 h-2.5" />
                {idxData.indexes.length} indexes
              </div>
              {idxData.indexes.map(idx => (
                <IndexRow key={idx.index_name} idx={idx} />
              ))}
            </>
          )}
        </div>
      )}
    </div>
  )
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function SchemaBrowser({ connectionId, connectorType, bipAvailable, bipDataSource, onSelect, onRun }: SchemaBrowserProps) {
  const [search, setSearch] = useState('')
  const [expandedModules, setExpandedModules] = useState<Record<string, boolean>>({})
  const [expandedTables, setExpandedTables] = useState<Record<string, boolean>>({})
  const [groupByModule, setGroupByModule] = useState(true)

  const [showPackages, setShowPackages] = useState(false)

  const isOracleFusion = !connectorType || connectorType === 'ORACLE_FUSION'

  // Oracle Fusion: existing BIP schema cache
  const { data, isLoading, error } = useDFMinerSchemaTables(
    isOracleFusion ? connectionId : undefined,
    { include_views: true },
    { enabled: bipAvailable !== false },
  )
  // Non-Oracle: adapter-based schema browse
  const { data: adapterData, isLoading: adapterLoading } = useBrowseSchemaTables(
    !isOracleFusion ? (connectionId ?? null) : null,
    search || undefined,
  )

  const { data: pkgData, isLoading: pkgLoading } = useDFMinerSchemaPackages(
    connectionId,
    { enabled: bipAvailable !== false && showPackages && isOracleFusion },
  )
  const refreshMutation = useRefreshDFMinerSchema()

  // Merge adapter tables into the same SchemaTableInfo format
  const adapterTables: SchemaTableInfo[] = useMemo(() => {
    if (!adapterData?.tables) return []
    return adapterData.tables.map(t => ({
      table_name: t.name,
      table_type: t.type === 'VIEW' ? 'VIEW' : 'TABLE' as 'TABLE' | 'VIEW',
      num_rows: t.row_estimate,
      module: t.schema_name,
    }))
  }, [adapterData])

  const tables = isOracleFusion ? (data?.tables ?? []) : adapterTables
  const isTablesLoading = isOracleFusion ? isLoading : adapterLoading

  // Filter by data source (only show modules relevant to the connected data source)
  const dataSourceFiltered = useMemo(() => {
    if (!bipDataSource) return tables
    const allowed = DATA_SOURCE_MODULES[bipDataSource]
    if (!allowed) return tables
    const moduleSet = new Set(allowed)
    return tables.filter(t => !t.module || moduleSet.has(t.module))
  }, [tables, bipDataSource])

  // Filter by search
  const filtered = useMemo(() => {
    if (!search) return dataSourceFiltered
    return dataSourceFiltered.filter(t => matchesWildcard(search, t.table_name))
  }, [dataSourceFiltered, search])

  // Group by module
  const grouped = useMemo(() => {
    if (!groupByModule) return null
    const map = new Map<string, SchemaTableInfo[]>()
    for (const t of filtered) {
      const mod = t.module || 'OTHER'
      if (!map.has(mod)) map.set(mod, [])
      map.get(mod)!.push(t)
    }
    // Sort modules alphabetically, OTHER last
    return Array.from(map.entries()).sort(([a], [b]) => {
      if (a === 'OTHER') return 1
      if (b === 'OTHER') return -1
      return a.localeCompare(b)
    })
  }, [filtered, groupByModule])

  const toggleModule = useCallback((mod: string) => {
    setExpandedModules(prev => ({ ...prev, [mod]: !prev[mod] }))
  }, [])

  const toggleTable = useCallback((name: string) => {
    setExpandedTables(prev => ({ ...prev, [name]: !prev[name] }))
  }, [])

  const handleRefresh = () => {
    if (!connectionId) return
    refreshMutation.mutate(connectionId, {
      onSuccess: () => toast.success('Schema refreshed'),
      onError: (err) => toast.error(err.message),
    })
  }

  // No connection selected
  if (!connectionId) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-2 text-muted-foreground py-12">
        <Database className="w-6 h-6 opacity-30" />
        <p className="text-xs">Select a connection</p>
        <p className="text-[10px] opacity-60">to browse live schema</p>
      </div>
    )
  }

  // BIP not set up (only relevant for Oracle Fusion)
  if (isOracleFusion && bipAvailable === false) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-2 text-muted-foreground py-12 px-4">
        <AlertCircle className="w-6 h-6 opacity-30" />
        <p className="text-xs text-center">BIP SQL Passthrough required</p>
        <p className="text-[10px] opacity-60 text-center">
          Open Connection Settings and click &quot;Setup BIP&quot; to enable live schema browsing.
        </p>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full" role="region" aria-label="Schema browser">
      {/* Header bar */}
      <div className="p-2 border-b border-border space-y-1.5">
        <div className="flex items-center gap-1">
          <div className="relative flex-1">
            <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
            <Input
              placeholder="Search objects... (* ? wildcards)"
              value={search}
              onChange={e => setSearch(e.target.value)}
              className="h-7 pl-7 text-xs"
              aria-label="Search schema objects"
            />
          </div>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="sm"
                className="h-7 w-7 p-0"
                onClick={handleRefresh}
                disabled={refreshMutation.isPending}
              >
                {refreshMutation.isPending ? (
                  <Loader2 className="w-3 h-3 animate-spin" />
                ) : (
                  <RefreshCw className="w-3 h-3" />
                )}
              </Button>
            </TooltipTrigger>
            <TooltipContent>Refresh Schema</TooltipContent>
          </Tooltip>
        </div>
        <div className="flex items-center gap-2 text-[10px] text-muted-foreground">
          <span>{filtered.length} objects</span>
          {search && (search.includes('*') || search.includes('?')) && (
            <Badge variant="outline" className="text-[8px] px-1 py-0">wildcard</Badge>
          )}
          {bipDataSource && (
            <Badge variant="outline" className="text-[8px] px-1 py-0">
              {DATA_SOURCE_LABELS[bipDataSource] || bipDataSource}
            </Badge>
          )}
          {data?.cached && data.cache_age_seconds != null && (
            <span className="opacity-60">
              (cached {data.cache_age_seconds < 60 ? `${data.cache_age_seconds}s` : `${Math.round(data.cache_age_seconds / 60)}m`} ago)
            </span>
          )}
          <div className="flex-1" />
          <button
            className={`px-1.5 py-0.5 rounded text-[9px] ${!showPackages && groupByModule ? 'bg-primary/10 text-primary' : 'hover:bg-muted/50'}`}
            onClick={() => { setShowPackages(false); setGroupByModule(true) }}
          >
            Grouped
          </button>
          <button
            className={`px-1.5 py-0.5 rounded text-[9px] ${!showPackages && !groupByModule ? 'bg-primary/10 text-primary' : 'hover:bg-muted/50'}`}
            onClick={() => { setShowPackages(false); setGroupByModule(false) }}
          >
            Flat
          </button>
          <button
            className={`px-1.5 py-0.5 rounded text-[9px] ${showPackages ? 'bg-primary/10 text-primary' : 'hover:bg-muted/50'}`}
            onClick={() => setShowPackages(true)}
            title="Packages, procedures & functions"
          >
            PL/SQL
          </button>
        </div>
      </div>

      {/* Content */}
      <ScrollArea className="flex-1">
        {showPackages ? (
          /* ─── Packages / Procedures / Functions View ─────────────── */
          pkgLoading ? (
            <div className="flex flex-col items-center justify-center py-12 gap-2 text-muted-foreground">
              <Loader2 className="w-5 h-5 animate-spin" />
              <p className="text-xs">Loading PL/SQL objects...</p>
            </div>
          ) : pkgData && pkgData.objects.length > 0 ? (
            <div className="p-1">
              <div className="px-2 py-1 text-[9px] text-muted-foreground">
                {pkgData.objects.length} objects
                {pkgData.cached && pkgData.cache_age_seconds != null && (
                  <span className="ml-1 opacity-60">
                    (cached {pkgData.cache_age_seconds < 60 ? `${pkgData.cache_age_seconds}s` : `${Math.round(pkgData.cache_age_seconds / 60)}m`} ago)
                  </span>
                )}
              </div>
              {(['PACKAGE', 'PROCEDURE', 'FUNCTION'] as const).map(objType => {
                const objs = pkgData.objects.filter(p => p.object_type === objType)
                if (objs.length === 0) return null
                const filteredObjs = search
                  ? objs.filter(p => matchesWildcard(search, p.object_name))
                  : objs
                if (filteredObjs.length === 0) return null
                return (
                  <div key={objType} className="mb-1">
                    <div className="px-2 py-1 text-[10px] font-medium text-muted-foreground uppercase tracking-wider">
                      {objType === 'PACKAGE' ? 'Packages' : objType === 'PROCEDURE' ? 'Procedures' : 'Functions'}
                      <span className="ml-1 text-[9px] font-normal">({filteredObjs.length})</span>
                    </div>
                    {filteredObjs.map(pkg => (
                      <PackageRow key={`${pkg.object_type}:${pkg.object_name}`} pkg={pkg} />
                    ))}
                  </div>
                )
              })}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center py-12 gap-2 text-muted-foreground">
              <Package className="w-6 h-6 opacity-30" />
              <p className="text-xs">No PL/SQL objects found</p>
              <p className="text-[10px] opacity-60 text-center px-4">
                Data dictionary views may not be accessible on Fusion Cloud SaaS
              </p>
            </div>
          )
        ) : isTablesLoading ? (
          <div className="flex flex-col items-center justify-center py-12 gap-2 text-muted-foreground">
            <Loader2 className="w-5 h-5 animate-spin" />
            <p className="text-xs">Loading schema...</p>
            <p className="text-[10px] opacity-60">This may take a moment</p>
          </div>
        ) : error ? (
          <div className="flex flex-col items-center justify-center py-12 gap-2 text-muted-foreground px-4">
            <AlertCircle className="w-5 h-5 text-destructive" />
            <p className="text-xs text-center">Failed to load schema</p>
            <p className="text-[10px] text-destructive/80 text-center">
              {error instanceof Error ? error.message : 'Unknown error'}
            </p>
            <Button variant="outline" size="sm" className="h-7 text-[10px] mt-2" onClick={handleRefresh}>
              <RefreshCw className="w-3 h-3 mr-1" />
              Retry
            </Button>
          </div>
        ) : filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 gap-2 text-muted-foreground">
            <Search className="w-6 h-6 opacity-30" />
            <p className="text-xs">
              {search ? `No tables match "${search}"` : 'No tables found'}
            </p>
          </div>
        ) : groupByModule && grouped ? (
          <div className="p-1">
            {grouped.map(([mod, modTables]) => {
              const isOpen = expandedModules[mod] ?? (search.length > 0)
              return (
                <div key={mod} className="mb-0.5">
                  <button
                    className="w-full flex items-center gap-1.5 px-2 py-1.5 text-xs font-medium rounded hover:bg-muted/50 transition-colors"
                    onClick={() => toggleModule(mod)}
                  >
                    {isOpen ? (
                      <ChevronDown className="w-3 h-3 text-muted-foreground" />
                    ) : (
                      <ChevronRight className="w-3 h-3 text-muted-foreground" />
                    )}
                    <Database className="w-3 h-3 text-muted-foreground" />
                    <span className="flex-1 text-left">{MODULE_LABELS[mod] ?? mod}</span>
                    <Badge variant="secondary" className="text-[9px] px-1 py-0 h-4">
                      {modTables.length}
                    </Badge>
                  </button>

                  {isOpen && (
                    <div className="ml-3 border-l border-border/50 pl-0.5">
                      {modTables.map(t => (
                        <TableRow
                          key={t.table_name}
                          table={t}
                          connectionId={connectionId}
                          isOracleFusion={isOracleFusion}
                          expanded={!!expandedTables[t.table_name]}
                          onToggle={() => toggleTable(t.table_name)}
                          onSelect={onSelect}
                          onRun={onRun}
                        />
                      ))}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        ) : (
          <div className="p-1">
            {filtered.map(t => (
              <TableRow
                key={t.table_name}
                table={t}
                connectionId={connectionId}
                isOracleFusion={isOracleFusion}
                expanded={!!expandedTables[t.table_name]}
                onToggle={() => toggleTable(t.table_name)}
                onSelect={onSelect}
                onRun={onRun}
              />
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  )
}
