/**
 * ReferenceTablesPage — Browse and manage reference tables + response tables.
 *
 * Two view modes: List (table of reference tables) and Data (drill into a table).
 * Uses OracleDataGrid (DFMiner-consistent) with full-screen and row-level transpose.
 *
 * Reference types:
 *   oracle_data      — Extracted from Oracle GET endpoints
 *   oracle_response  — Dynamic response capture from Oracle POST (Phase 5)
 *   response_capture — Config-based response capture
 *   dfminer_query    — Promoted from DFMiner query results
 */
import { useState, useMemo } from 'react'
import { useReferenceTables, useReferenceTableData, useProjects } from '@/hooks/useProjectData'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import {
  ArrowLeft, BookOpen, Database, Search, Table2, Zap, FileJson, FlaskConical,
} from 'lucide-react'
import OracleDataGrid from '@/components/OracleDataGrid'
import type { ReferenceTableDefinitionResponse } from '@/lib/project-types'

// ─── Constants ────────────────────────────────────────────────────────────────

// Extraction status badge styling
const STATUS_STYLES: Record<string, string> = {
  completed:  'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  active:     'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  pending:    'bg-amber-500/10 text-amber-400 border-amber-500/20',
  extracting: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
  failed:     'bg-red-500/10 text-red-400 border-red-500/20',
}

// Reference type display config
const TYPE_CONFIG: Record<string, { label: string; style: string; icon: typeof Database }> = {
  oracle_data:      { label: 'Oracle Data',      style: 'bg-blue-500/10 text-blue-400 border-blue-500/20',    icon: Database },
  oracle_response:  { label: 'POST Response',    style: 'bg-purple-500/10 text-purple-400 border-purple-500/20', icon: Zap },
  response_capture: { label: 'Response Capture',  style: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/20',    icon: FileJson },
  dfminer_query:    { label: 'DFMiner Query',    style: 'bg-orange-500/10 text-orange-400 border-orange-500/20', icon: FlaskConical },
}

const TYPE_FILTER_OPTIONS = [
  { value: '__all__', label: 'All Types' },
  { value: 'oracle_data', label: 'Oracle Data' },
  { value: 'oracle_response', label: 'POST Response' },
  { value: 'response_capture', label: 'Response Capture' },
  { value: 'dfminer_query', label: 'DFMiner Query' },
]

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function ReferenceTablesPage() {
  const [selectedProjectId, setSelectedProjectId] = useState<string>('')
  const [selectedTypeFilter, setSelectedTypeFilter] = useState<string>('')
  const [selectedTable, setSelectedTable] = useState<ReferenceTableDefinitionResponse | null>(null)
  const [searchTerm, setSearchTerm] = useState('')

  // Queries
  const { data: projectsData } = useProjects()
  const projects = projectsData?.items ?? []

  const queryParams: Record<string, string> = {}
  if (selectedProjectId) queryParams.project_id = selectedProjectId
  if (selectedTypeFilter) queryParams.reference_type = selectedTypeFilter

  const { data: tables = [], isLoading: tablesLoading } = useReferenceTables(queryParams)

  // Filter tables by search (client-side)
  const filteredTables = useMemo(() => {
    if (!searchTerm) return tables
    const s = searchTerm.toLowerCase()
    return tables.filter(t =>
      (t.display_name ?? '').toLowerCase().includes(s) ||
      t.table_name.toLowerCase().includes(s) ||
      (t.source_object_name ?? '').toLowerCase().includes(s) ||
      (t.reference_type ?? '').toLowerCase().includes(s)
    )
  }, [tables, searchTerm])

  // Type counts for filter badges
  const typeCounts = useMemo(() => {
    const counts: Record<string, number> = {}
    for (const t of tables) {
      const rt = t.reference_type ?? 'oracle_data'
      counts[rt] = (counts[rt] || 0) + 1
    }
    return counts
  }, [tables])

  // ─── Data Mode ────────────────────────────────────────────
  if (selectedTable) {
    return (
      <ReferenceTableDataView
        table={selectedTable}
        onBack={() => setSelectedTable(null)}
      />
    )
  }

  // ─── List Mode ────────────────────────────────────────────
  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-blue-400" />
          <h1 className="text-lg font-semibold text-foreground">Reference & Response Tables</h1>
        </div>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-3 flex-wrap">
        <Select
          value={selectedProjectId || '__all__'}
          onValueChange={v => setSelectedProjectId(v === '__all__' ? '' : v)}
        >
          <SelectTrigger className="w-[260px] h-8 text-xs">
            <SelectValue placeholder="All Projects" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="__all__">All Projects</SelectItem>
            {projects.map(p => (
              <SelectItem key={p.id} value={p.id}>{p.project_name}</SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select
          value={selectedTypeFilter || '__all__'}
          onValueChange={v => setSelectedTypeFilter(v === '__all__' ? '' : v)}
        >
          <SelectTrigger className="w-[200px] h-8 text-xs">
            <SelectValue placeholder="All Types" />
          </SelectTrigger>
          <SelectContent>
            {TYPE_FILTER_OPTIONS.map(opt => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
                {opt.value !== '__all__' && typeCounts[opt.value]
                  ? ` (${typeCounts[opt.value]})`
                  : ''}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <div className="relative flex-1 max-w-[300px]">
          <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <Input
            placeholder="Search tables..."
            value={searchTerm}
            onChange={e => setSearchTerm(e.target.value)}
            className="h-8 pl-8 text-xs"
          />
        </div>

        <Badge variant="outline" className="text-[10px] h-6">
          {filteredTables.length} table{filteredTables.length !== 1 ? 's' : ''}
        </Badge>
      </div>

      {/* Table List */}
      {tablesLoading ? (
        <div className="space-y-2">
          {[1, 2, 3].map(i => <Skeleton key={i} className="h-14 w-full rounded-lg" />)}
        </div>
      ) : filteredTables.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 gap-3">
          <Database className="w-10 h-10 text-muted-foreground/20" />
          <p className="text-sm text-muted-foreground">
            {tables.length === 0
              ? 'No reference tables yet. Promote data from the Oracle Data Viewer or run a load execution.'
              : 'No tables match your search.'}
          </p>
        </div>
      ) : (
        <div className="rounded-lg border border-border overflow-hidden">
          <table className="w-full text-xs">
            <thead className="bg-muted/40 border-b border-border">
              <tr>
                <th className="text-left px-4 py-2.5 font-semibold text-muted-foreground">Display Name</th>
                <th className="text-left px-4 py-2.5 font-semibold text-muted-foreground">Table Name</th>
                <th className="text-center px-4 py-2.5 font-semibold text-muted-foreground">Type</th>
                <th className="text-left px-4 py-2.5 font-semibold text-muted-foreground">Source Object</th>
                <th className="text-center px-4 py-2.5 font-semibold text-muted-foreground">Rows</th>
                <th className="text-center px-4 py-2.5 font-semibold text-muted-foreground">Columns</th>
                <th className="text-center px-4 py-2.5 font-semibold text-muted-foreground">Status</th>
                <th className="text-left px-4 py-2.5 font-semibold text-muted-foreground">Created</th>
                <th className="text-right px-4 py-2.5 font-semibold text-muted-foreground">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredTables.map(table => {
                const typeConf = TYPE_CONFIG[table.reference_type] ?? TYPE_CONFIG.oracle_data
                const TypeIcon = typeConf.icon
                return (
                  <tr
                    key={table.id}
                    className="border-t border-border/40 hover:bg-muted/20 cursor-pointer transition-colors"
                    onClick={() => setSelectedTable(table)}
                  >
                    <td className="px-4 py-2.5 font-medium text-foreground">
                      <div className="flex items-center gap-1.5">
                        <TypeIcon className="w-3.5 h-3.5 shrink-0 text-muted-foreground" />
                        {table.display_name || table.table_name}
                      </div>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-muted-foreground text-[11px]">{table.table_name}</td>
                    <td className="px-4 py-2.5 text-center">
                      <Badge variant="outline" className={`text-[9px] ${typeConf.style}`}>
                        {typeConf.label}
                      </Badge>
                    </td>
                    <td className="px-4 py-2.5 text-muted-foreground">{table.source_object_name}</td>
                    <td className="px-4 py-2.5 text-center tabular-nums">{table.row_count?.toLocaleString()}</td>
                    <td className="px-4 py-2.5 text-center tabular-nums">{table.column_count}</td>
                    <td className="px-4 py-2.5 text-center">
                      <Badge variant="outline" className={`text-[9px] ${STATUS_STYLES[table.extraction_status] ?? ''}`}>
                        {table.extraction_status}
                      </Badge>
                    </td>
                    <td className="px-4 py-2.5 text-muted-foreground">
                      {table.created_at
                        ? new Date(table.created_at).toLocaleDateString()
                        : '—'}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <Button
                        variant="ghost" size="sm" className="h-7 text-xs gap-1"
                        onClick={e => { e.stopPropagation(); setSelectedTable(table) }}
                      >
                        <Table2 className="w-3 h-3" /> View Data
                      </Button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

// ─── Data View Mode (DFMiner-consistent OracleDataGrid) ───────────────────────

function ReferenceTableDataView({
  table,
  onBack,
}: {
  table: ReferenceTableDefinitionResponse
  onBack: () => void
}) {
  const { data, isLoading } = useReferenceTableData(table.id, { limit: 10000 })

  const rows = data?.rows ?? []
  const columns = data?.columns ?? []
  const totalRows = data?.total_rows ?? table.row_count

  const typeConf = TYPE_CONFIG[table.reference_type] ?? TYPE_CONFIG.oracle_data
  const TypeIcon = typeConf.icon

  return (
    <div className="flex flex-col h-full gap-3">
      {/* Header */}
      <div className="flex items-center gap-3 flex-wrap">
        <Button variant="ghost" size="sm" className="h-8 gap-1.5 text-xs" onClick={onBack}>
          <ArrowLeft className="w-3.5 h-3.5" /> Back
        </Button>
        <div className="h-5 w-px bg-border" />
        <TypeIcon className="w-4 h-4 text-blue-400" />
        <span className="text-sm font-medium text-foreground">{table.display_name || table.table_name}</span>
        <Badge variant="outline" className="text-[10px] font-mono">{table.table_name}</Badge>
        <Badge variant="outline" className={`text-[9px] ${typeConf.style}`}>
          {typeConf.label}
        </Badge>
        {table.description && (
          <span className="text-xs text-muted-foreground truncate max-w-[300px]" title={table.description}>
            {table.description}
          </span>
        )}
        <div className="ml-auto flex items-center gap-2">
          <Badge variant="outline" className="text-[10px]">
            {(totalRows ?? 0).toLocaleString()} rows, {table.column_count} cols
          </Badge>
        </div>
      </div>

      {/* OracleDataGrid — full-screen, row-level transpose, pagination, CSV export */}
      <div className="flex-1 min-h-0">
        <OracleDataGrid
          rows={rows}
          columns={columns}
          totalRows={totalRows ?? 0}
          isLoading={isLoading}
        />
      </div>
    </div>
  )
}
