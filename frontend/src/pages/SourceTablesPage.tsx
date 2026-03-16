import { useState, useEffect, useMemo } from 'react'
import { useGlobalProject } from '../hooks/useGlobalProject'
import { usePipelineFilters } from '../hooks/usePipelineFilters'
import {
  useSourceTableList, useSourceTableData, useSourceTableSchema,
  useSourceTableStats, useAddColumn, useRenameColumn, useChangeColumnType,
  useDropColumn, useDropTable,
} from '../hooks/useSourceTables'
import {
  Database, ArrowLeft, Eye, Pencil, Trash2, Plus, Columns3,
  Loader2, AlertTriangle,
} from 'lucide-react'
import OracleDataGrid from '../components/OracleDataGrid'

type ViewMode = 'list' | 'data' | 'schema'

const PG_TYPES = [
  'VARCHAR(100)', 'VARCHAR(255)', 'VARCHAR(500)', 'TEXT',
  'INTEGER', 'BIGINT', 'SMALLINT',
  'NUMERIC(10,2)', 'NUMERIC(7,4)', 'BOOLEAN',
  'TIMESTAMP', 'TIMESTAMPTZ', 'DATE', 'UUID', 'JSONB',
]

export default function SourceTablesPage() {
  const { projectId } = useGlobalProject()
  const { entityTypeId: pipelineEntityTypeId } = usePipelineFilters()
  const [viewMode, setViewMode] = useState<ViewMode>('list')
  const [selectedTableId, setSelectedTableId] = useState<string | null>(null)
  const [dataPage, setDataPage] = useState(1)
  const [dataPageSize, setDataPageSize] = useState(500)

  // Dialogs
  const [showAddCol, setShowAddCol] = useState(false)
  const [showRename, setShowRename] = useState<string | null>(null)
  const [showChangeType, setShowChangeType] = useState<string | null>(null)
  const [showDropCol, setShowDropCol] = useState<string | null>(null)
  const [showDropTable, setShowDropTable] = useState<string | null>(null)

  // Form states
  const [newColName, setNewColName] = useState('')
  const [newColType, setNewColType] = useState('VARCHAR(255)')
  const [newColNullable, setNewColNullable] = useState(true)
  const [renameValue, setRenameValue] = useState('')
  const [changeTypeValue, setChangeTypeValue] = useState('')

  // Reset to list view when project changes
  useEffect(() => {
    if (viewMode !== 'list') goBack()
  }, [projectId]) // eslint-disable-line react-hooks/exhaustive-deps

  // Data
  const { data: tablesData, isLoading: loadingTables } = useSourceTableList(
    projectId ? { project_id: projectId } : undefined
  )
  const allTables = tablesData?.items ?? []
  const tables = pipelineEntityTypeId
    ? allTables.filter((t) => t.entity_type_id === pipelineEntityTypeId)
    : allTables

  const { data: tableData, isLoading: loadingData } = useSourceTableData(
    viewMode === 'data' ? selectedTableId ?? undefined : undefined,
    dataPage, dataPageSize,
  )

  const { data: schemaData, isLoading: loadingSchema } = useSourceTableSchema(
    viewMode === 'schema' ? selectedTableId ?? undefined : undefined
  )

  const { data: statsData } = useSourceTableStats(
    viewMode === 'schema' ? selectedTableId ?? undefined : undefined
  )

  // Mutations
  const addColMut = useAddColumn()
  const renameMut = useRenameColumn()
  const changeTypeMut = useChangeColumnType()
  const dropColMut = useDropColumn()
  const dropTableMut = useDropTable()

  const selectedTable = useMemo(
    () => tables.find(t => t.id === selectedTableId),
    [tables, selectedTableId]
  )

  function goBack() {
    setViewMode('list')
    setSelectedTableId(null)
    setDataPage(1)
  }

  function openDataView(id: string) {
    setSelectedTableId(id)
    setViewMode('data')
    setDataPage(1)
  }

  function openSchemaView(id: string) {
    setSelectedTableId(id)
    setViewMode('schema')
  }

  function handleAddColumn() {
    if (!selectedTableId || !newColName) return
    addColMut.mutate(
      { id: selectedTableId, col: { name: newColName, data_type: newColType, nullable: newColNullable } },
      { onSuccess: () => { setShowAddCol(false); setNewColName(''); } }
    )
  }

  function handleRename() {
    if (!selectedTableId || !showRename || !renameValue) return
    renameMut.mutate(
      { id: selectedTableId, oldName: showRename, newName: renameValue },
      { onSuccess: () => { setShowRename(null); setRenameValue(''); } }
    )
  }

  function handleChangeType() {
    if (!selectedTableId || !showChangeType || !changeTypeValue) return
    changeTypeMut.mutate(
      { id: selectedTableId, colName: showChangeType, newType: changeTypeValue },
      { onSuccess: () => { setShowChangeType(null); setChangeTypeValue(''); } }
    )
  }

  function handleDropColumn() {
    if (!selectedTableId || !showDropCol) return
    dropColMut.mutate(
      { id: selectedTableId, colName: showDropCol },
      { onSuccess: () => setShowDropCol(null) }
    )
  }

  function handleDropTable() {
    if (!showDropTable) return
    dropTableMut.mutate(
      { id: showDropTable },
      { onSuccess: () => { setShowDropTable(null); goBack(); } }
    )
  }

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          {viewMode !== 'list' && (
            <button onClick={goBack} className="p-1.5 rounded-lg hover:bg-muted/50 text-muted-foreground hover:text-foreground transition-colors">
              <ArrowLeft className="w-5 h-5" />
            </button>
          )}
          <Database className="w-6 h-6 text-primary" />
          <div>
            <h1 className="text-xl font-semibold text-foreground">
              {viewMode === 'list' ? 'Source Tables' : viewMode === 'data' ? 'Data Viewer' : 'Schema Editor'}
            </h1>
            {selectedTable && viewMode !== 'list' && (
              <p className="text-sm text-muted-foreground font-mono">{selectedTable.table_name}</p>
            )}
          </div>
        </div>
      </div>

      {/* Table Info Bar (when viewing table) */}
      {selectedTable && viewMode !== 'list' && (
        <div className="flex items-center gap-6 px-4 py-2.5 rounded-lg bg-muted/30 border border-border text-sm">
          <span><strong>Source:</strong> {selectedTable.original_filename ?? '—'}</span>
          <span><strong>Rows:</strong> {selectedTable.row_count?.toLocaleString() ?? '—'}</span>
          <span><strong>Columns:</strong> {selectedTable.total_columns}</span>
          <span><strong>Version:</strong> v{selectedTable.version}</span>
          <div className="ml-auto flex gap-2">
            <button
              onClick={() => openDataView(selectedTable.id)}
              className={`px-3 py-1 rounded text-xs font-medium transition-colors ${viewMode === 'data' ? 'bg-primary text-primary-foreground' : 'bg-muted hover:bg-muted/70 text-muted-foreground'}`}
            >
              <Eye className="w-3 h-3 inline mr-1" />Data
            </button>
            <button
              onClick={() => openSchemaView(selectedTable.id)}
              className={`px-3 py-1 rounded text-xs font-medium transition-colors ${viewMode === 'schema' ? 'bg-primary text-primary-foreground' : 'bg-muted hover:bg-muted/70 text-muted-foreground'}`}
            >
              <Columns3 className="w-3 h-3 inline mr-1" />Schema
            </button>
          </div>
        </div>
      )}

      {/* ═══════════════════════ MODE 1: TABLE LIST ═══════════════════════ */}
      {viewMode === 'list' && (
        <div className="rounded-xl border border-border bg-card overflow-hidden">
          {loadingTables ? (
            <div className="flex items-center justify-center py-20"><Loader2 className="w-6 h-6 animate-spin text-muted-foreground" /></div>
          ) : tables.length === 0 ? (
            <div className="text-center py-20 text-muted-foreground">
              <Database className="w-10 h-10 mx-auto mb-3 opacity-40" />
              <p className="text-sm">No source tables for this project yet.</p>
              <p className="text-xs mt-1">Promote qualified files from the Data Profiling page.</p>
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border bg-muted/30">
                  <th className="text-left px-4 py-2.5 font-medium text-muted-foreground">Table Name</th>
                  <th className="text-left px-4 py-2.5 font-medium text-muted-foreground">Source File</th>
                  <th className="text-right px-4 py-2.5 font-medium text-muted-foreground">Rows</th>
                  <th className="text-right px-4 py-2.5 font-medium text-muted-foreground">Columns</th>
                  <th className="text-left px-4 py-2.5 font-medium text-muted-foreground">Status</th>
                  <th className="text-left px-4 py-2.5 font-medium text-muted-foreground">Created</th>
                  <th className="text-right px-4 py-2.5 font-medium text-muted-foreground">Actions</th>
                </tr>
              </thead>
              <tbody>
                {tables.map(t => (
                  <tr key={t.id} className="border-b border-border/50 hover:bg-muted/20 transition-colors">
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs text-foreground">{t.table_name}</span>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">{t.original_filename ?? '—'}</td>
                    <td className="px-4 py-3 text-right font-mono">{t.row_count?.toLocaleString() ?? '—'}</td>
                    <td className="px-4 py-3 text-right font-mono">{t.total_columns}</td>
                    <td className="px-4 py-3">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium ${t.is_active ? 'bg-emerald-500/10 text-emerald-500' : 'bg-muted text-muted-foreground'}`}>
                        {t.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-muted-foreground text-xs">
                      {t.created_at ? new Date(t.created_at).toLocaleDateString() : '—'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1">
                        <button onClick={() => openDataView(t.id)} title="View Data" aria-label="View Data" className="p-1.5 rounded hover:bg-muted/50 text-muted-foreground hover:text-foreground"><Eye className="w-3.5 h-3.5" /></button>
                        <button onClick={() => openSchemaView(t.id)} title="Edit Schema" className="p-1.5 rounded hover:bg-muted/50 text-muted-foreground hover:text-foreground"><Pencil className="w-3.5 h-3.5" /></button>
                        <button onClick={() => setShowDropTable(t.id)} title="Drop Table" className="p-1.5 rounded hover:bg-destructive/10 text-muted-foreground hover:text-destructive"><Trash2 className="w-3.5 h-3.5" /></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* ═══════════════════════ MODE 2: DATA VIEWER (read-only) ═══════════════════════ */}
      {viewMode === 'data' && (
        <div className="rounded-xl border border-border bg-card overflow-hidden" style={{ height: 'calc(100vh - var(--pipeline-chrome-offset, 0px) - 280px)', minHeight: '400px' }}>
          <OracleDataGrid
            rows={tableData?.rows ?? []}
            columns={tableData?.columns}
            totalRows={tableData?.total}
            isLoading={loadingData}
            metaColumnPrefix="_src_"
            defaultPageSize={500}
            serverPagination
            serverPage={dataPage}
            serverPageSize={dataPageSize}
            onServerPageChange={(page, size) => {
              setDataPage(page)
              setDataPageSize(size)
            }}
          />
        </div>
      )}

      {/* ═══════════════════════ MODE 3: SCHEMA EDITOR ═══════════════════════ */}
      {viewMode === 'schema' && (
        <div className="space-y-4">
          {/* Stats */}
          {statsData && (
            <div className="grid grid-cols-3 gap-4">
              <div className="rounded-lg border border-border bg-card p-4">
                <p className="text-xs text-muted-foreground">Row Count</p>
                <p className="text-2xl font-semibold">{statsData.row_count.toLocaleString()}</p>
              </div>
              <div className="rounded-lg border border-border bg-card p-4">
                <p className="text-xs text-muted-foreground">Column Count</p>
                <p className="text-2xl font-semibold">{statsData.column_count}</p>
              </div>
              <div className="rounded-lg border border-border bg-card p-4">
                <p className="text-xs text-muted-foreground">Data Columns</p>
                <p className="text-2xl font-semibold">{statsData.column_stats.length}</p>
              </div>
            </div>
          )}

          {/* Column List */}
          <div className="rounded-xl border border-border bg-card overflow-hidden">
            <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-muted/30">
              <h3 className="text-sm font-medium text-foreground">Columns</h3>
              <button onClick={() => setShowAddCol(true)} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary text-primary-foreground text-xs font-medium hover:bg-primary/90">
                <Plus className="w-3 h-3" /> Add Column
              </button>
            </div>

            {loadingSchema ? (
              <div className="flex items-center justify-center py-12"><Loader2 className="w-5 h-5 animate-spin text-muted-foreground" /></div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border bg-muted/20">
                    <th className="text-left px-4 py-2 font-medium text-muted-foreground">#</th>
                    <th className="text-left px-4 py-2 font-medium text-muted-foreground">Column Name</th>
                    <th className="text-left px-4 py-2 font-medium text-muted-foreground">Data Type</th>
                    <th className="text-left px-4 py-2 font-medium text-muted-foreground">Nullable</th>
                    <th className="text-left px-4 py-2 font-medium text-muted-foreground">Default</th>
                    <th className="text-right px-4 py-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {(schemaData ?? []).map((col) => {
                    const isStd = col.column_name.startsWith('_src_')
                    return (
                      <tr key={col.column_name} className={`border-b border-border/30 ${isStd ? 'opacity-50' : 'hover:bg-muted/10'}`}>
                        <td className="px-4 py-2 text-xs text-muted-foreground">{col.ordinal_position}</td>
                        <td className="px-4 py-2 font-mono text-xs">{col.column_name}</td>
                        <td className="px-4 py-2 text-xs">{col.display_type}</td>
                        <td className="px-4 py-2 text-xs">{col.is_nullable === 'YES' ? 'Yes' : 'No'}</td>
                        <td className="px-4 py-2 text-xs text-muted-foreground truncate max-w-[200px]">{col.column_default ?? '—'}</td>
                        <td className="px-4 py-2 text-right">
                          {!isStd && (
                            <div className="flex items-center justify-end gap-1">
                              <button
                                onClick={() => { setShowRename(col.column_name); setRenameValue(col.column_name) }}
                                className="px-2 py-1 rounded text-[11px] hover:bg-muted/50 text-muted-foreground"
                              >Rename</button>
                              <button
                                onClick={() => { setShowChangeType(col.column_name); setChangeTypeValue(col.display_type) }}
                                className="px-2 py-1 rounded text-[11px] hover:bg-muted/50 text-muted-foreground"
                              >Type</button>
                              <button
                                onClick={() => setShowDropCol(col.column_name)}
                                className="px-2 py-1 rounded text-[11px] hover:bg-destructive/10 text-destructive/70"
                              >Drop</button>
                            </div>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {/* ═══════════════════════ DIALOGS ═══════════════════════ */}

      {/* Add Column Dialog */}
      {showAddCol && (
        <Dialog title="Add Column" onClose={() => setShowAddCol(false)} onConfirm={handleAddColumn} loading={addColMut.isPending}>
          <label className="block text-xs font-medium text-muted-foreground mb-1">Column Name</label>
          <input value={newColName} onChange={e => setNewColName(e.target.value)} className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background" placeholder="e.g. supplier_category" />
          <label className="block text-xs font-medium text-muted-foreground mb-1 mt-3">Data Type</label>
          <select value={newColType} onChange={e => setNewColType(e.target.value)} className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background">
            {PG_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
          </select>
          <label className="flex items-center gap-2 mt-3 text-sm">
            <input type="checkbox" checked={newColNullable} onChange={e => setNewColNullable(e.target.checked)} />
            Nullable
          </label>
        </Dialog>
      )}

      {/* Rename Dialog */}
      {showRename && (
        <Dialog title={`Rename: ${showRename}`} onClose={() => setShowRename(null)} onConfirm={handleRename} loading={renameMut.isPending}>
          <input value={renameValue} onChange={e => setRenameValue(e.target.value)} className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background" />
        </Dialog>
      )}

      {/* Change Type Dialog */}
      {showChangeType && (
        <Dialog title={`Change Type: ${showChangeType}`} onClose={() => setShowChangeType(null)} onConfirm={handleChangeType} loading={changeTypeMut.isPending}>
          <p className="text-xs text-amber-500 mb-2 flex items-center gap-1"><AlertTriangle className="w-3 h-3" /> May fail if data cannot be cast.</p>
          <select value={changeTypeValue} onChange={e => setChangeTypeValue(e.target.value)} className="w-full px-3 py-2 text-sm rounded-lg border border-border bg-background">
            {PG_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
          </select>
        </Dialog>
      )}

      {/* Drop Column Dialog */}
      {showDropCol && (
        <Dialog title="Drop Column" onClose={() => setShowDropCol(null)} onConfirm={handleDropColumn} loading={dropColMut.isPending} destructive>
          <p className="text-sm">Are you sure you want to drop column <span className="font-mono font-bold">{showDropCol}</span>? This cannot be undone.</p>
        </Dialog>
      )}

      {/* Drop Table Dialog */}
      {showDropTable && (
        <Dialog title="Drop Source Table" onClose={() => setShowDropTable(null)} onConfirm={handleDropTable} loading={dropTableMut.isPending} destructive>
          <p className="text-sm">This will permanently delete the table and all its data. Are you sure?</p>
        </Dialog>
      )}
    </div>
  )
}

// ─── Simple Dialog Component ────────────────────────────────────────────────

function Dialog({
  title, children, onClose, onConfirm, loading, destructive,
}: {
  title: string; children: React.ReactNode; onClose: () => void; onConfirm: () => void; loading?: boolean; destructive?: boolean;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div className="bg-card border border-border rounded-xl shadow-xl p-5 w-full max-w-md" onClick={e => e.stopPropagation()}>
        <h3 className="text-base font-semibold mb-4">{title}</h3>
        {children}
        <div className="flex items-center justify-end gap-2 mt-5">
          <button onClick={onClose} className="px-4 py-2 text-sm rounded-lg border border-border hover:bg-muted/50">Cancel</button>
          <button
            onClick={onConfirm}
            disabled={loading}
            className={`px-4 py-2 text-sm rounded-lg font-medium text-white disabled:opacity-50 ${destructive ? 'bg-destructive hover:bg-destructive/90' : 'bg-primary hover:bg-primary/90'}`}
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Confirm'}
          </button>
        </div>
      </div>
    </div>
  )
}
