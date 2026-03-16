// ============================================================================
// DFMiner — Main Page (IDE Layout)
// Multi-tab SQL editor + right-click context menu + results grid
// Sidebar: Tables / Templates / Saved Queries
// ============================================================================

import { useState, useCallback, useRef, useEffect, useMemo } from 'react'
import Editor, { type OnMount } from '@monaco-editor/react'
import { useApp } from '@/App'
import {
  ResizablePanelGroup,
  ResizablePanel,
  ResizableHandle,
} from '@/components/ui/resizable'
import type { PanelImperativeHandle } from 'react-resizable-panels'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  ContextMenu, ContextMenuContent, ContextMenuItem,
  ContextMenuSeparator, ContextMenuTrigger, ContextMenuShortcut,
} from '@/components/ui/context-menu'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem,
  DropdownMenuTrigger, DropdownMenuSeparator, DropdownMenuLabel,
} from '@/components/ui/dropdown-menu'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Textarea } from '@/components/ui/textarea'
import {
  Play, History, Settings2, Plus, AlertTriangle, Database,
  Loader2, Pickaxe, PanelLeftClose, PanelLeftOpen,
  AlignLeft, Table2, FileText, Keyboard, X, Download,
  Save, Bookmark, ChevronDown, PanelBottomClose, PanelBottomOpen,
  FileSpreadsheet, Trash2, Info, AlertCircle, CheckCircle2,
  Send, Users, FolderOpen, Sparkles, Wand2, TableProperties, Shield,
  GitBranch, Lock, Package, Globe,
} from 'lucide-react'
import { toast } from 'sonner'
import OracleDataGrid from '@/components/OracleDataGrid'
import ConnectionDialog from './dfminer/ConnectionDialog'
import QueryHistorySheet from './dfminer/QueryHistorySheet'
import QueryTemplates from './dfminer/QueryTemplates'
import TableBrowser from './dfminer/TableBrowser'
import SchemaBrowser from './dfminer/SchemaBrowser'
import AdminPanel from './dfminer/AdminPanel'
import { AIQueryHistoryPanel } from './dfminer/AIQueryHistoryPanel'
import BindVariableDialog from './dfminer/BindVariableDialog'
import HDLExportDialog from './dfminer/HDLExportDialog'
import SnippetManager from './dfminer/SnippetManager'
import GitPanel from './dfminer/GitPanel'
import PGPKeyManager from './dfminer/PGPKeyManager'
import SeedPackBrowser from './dfminer/SeedPackBrowser'
import FileImportPanel from './dfminer/FileImportPanel'
import { createSqlCompletionProvider } from './dfminer/sqlAutocomplete'
import { setupLiveValidation, getValidationErrorCount } from './dfminer/sqlLiveValidator'
import { DATA_SOURCE_LABELS, DATA_SOURCE_COLORS, CONNECTOR_TYPE_LABELS } from '@/lib/dfminer-constants'
import {
  useDFMinerConnections,
  useDFMinerOracleConfigs,
  useCreateDFMinerConnectionFromConfig,
  useExecuteDFMinerQuery,
  useDFMinerSavedQueries,
  useCreateDFMinerSavedQuery,
  useSendToDASM,
  useSaveAsRefTable,
  useSaveAsSourceTable,
  useDASMProjects,
  useDFMinerEvents,
  useGenerateSQL,
  useFixSQL,
  useCommitToGit,
  useDFMinerPGPKeys,
  dfminerKeys,
} from '@/hooks/useDFMiner'
import { useQueryClient } from '@tanstack/react-query'
import type { QueryExecuteResponse, DASMProjectSummary } from '@/lib/dfminer-types'
import type { SeedPackResponse } from '@/lib/dfminer-source-types'

// ─── DML Guard (client-side, visual only — backend enforces) ─────────────────

const DML_BLOCKED_STANDALONE = /\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|MERGE|GRANT|REVOKE|EXEC|EXECUTE|CALL|COMMIT|ROLLBACK|SAVEPOINT|LOCK)\b/i

function stripSqlCommentsAndStrings(sql: string): string {
  let cleaned = sql.replace(/\/\*[\s\S]*?\*\//g, ' ')
  cleaned = cleaned.replace(/--.*$/gm, ' ')
  cleaned = cleaned.replace(/'[^']*'/g, "''")
  return cleaned
}

/**
 * Checks for DML keywords inside a procedural block body.
 * Returns the blocked keyword if found, null if the block is read-only.
 */
function scanBlockInterior(body: string): string | null {
  const match = body.match(/\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|MERGE|GRANT|REVOKE)\b/i)
  return match ? match[0].toUpperCase() : null
}

function detectDmlKeyword(sql: string, connectorType?: string): string | null {
  const cleaned = stripSqlCommentsAndStrings(sql)

  // Allow WITH FUNCTION ... SELECT (Oracle 12c+ inline PL/SQL)
  if (/^\s*WITH\s+FUNCTION\b/i.test(cleaned)) return null

  const isOracle = !connectorType || connectorType === 'ORACLE_FUSION' || connectorType === 'ORACLE_DB' || connectorType === 'ORACLE_EBS'
  const isPostgres = connectorType === 'POSTGRESQL'

  // Oracle: Allow BEGIN...END blocks if interior is read-only
  if (isOracle && /\bBEGIN\b/i.test(cleaned)) {
    const beginMatch = cleaned.match(/\bBEGIN\b([\s\S]*)\bEND\b/i)
    if (beginMatch) {
      const interior = scanBlockInterior(beginMatch[1])
      if (interior) return interior
      // Read-only block (DBMS_OUTPUT, queries, etc.) — allow
      // Still check for standalone DML outside the block
      const outsideBlock = cleaned.replace(/\bBEGIN\b[\s\S]*\bEND\b/i, ' ')
      const outsideMatch = outsideBlock.match(DML_BLOCKED_STANDALONE)
      return outsideMatch ? outsideMatch[0].toUpperCase() : null
    }
  }

  // PostgreSQL: Allow DO $$ ... $$ anonymous blocks if interior is read-only
  if (isPostgres && /\bDO\b/i.test(cleaned)) {
    const doMatch = cleaned.match(/\bDO\b\s*\$\$?([\s\S]*?)\$\$?/i)
    if (doMatch) {
      const interior = scanBlockInterior(doMatch[1])
      if (interior) return interior
      // Read-only block — allow
      const outsideBlock = cleaned.replace(/\bDO\b\s*\$\$?[\s\S]*?\$\$?/i, ' ')
      const outsideMatch = outsideBlock.match(DML_BLOCKED_STANDALONE)
      return outsideMatch ? outsideMatch[0].toUpperCase() : null
    }
  }

  // Block standalone BEGIN/SET for non-procedural contexts
  if (/\b(BEGIN|SET)\b/i.test(cleaned)) {
    // Oracle/PostgreSQL procedural blocks already handled above
    if (!isOracle && !isPostgres) {
      const match = cleaned.match(/\b(BEGIN|SET)\b/i)
      if (match) return match[0].toUpperCase()
    } else if (/\bSET\b/i.test(cleaned)) {
      return 'SET'
    }
  }

  const match = cleaned.match(DML_BLOCKED_STANDALONE)
  return match ? match[0].toUpperCase() : null
}

// ─── Bind Variable Detection ─────────────────────────────────────────────────

const BIND_VAR_REGEX = /(?<!'):([\w]+)/g

function extractBindVariables(sql: string): string[] {
  const cleaned = sql.replace(/'[^']*'/g, "''").replace(/--.*$/gm, '').replace(/\/\*[\s\S]*?\*\//g, '')
  const matches = [...cleaned.matchAll(BIND_VAR_REGEX)]
  // Exclude BIP internal params
  const BIP_INTERNAL = new Set(['p_sql'])
  return [...new Set(matches.map(m => m[1]).filter(p => !BIP_INTERNAL.has(p)))]
}

function substituteBindVariables(sql: string, values: Record<string, { value: string; type: 'string' | 'number' | 'date' }>): string {
  let result = sql
  for (const [param, { value, type }] of Object.entries(values)) {
    const regex = new RegExp(`:${param}\\b`, 'g')
    let replacement: string
    if (type === 'number') {
      replacement = value
    } else if (type === 'date') {
      replacement = `TO_DATE('${value}', 'YYYY-MM-DD')`
    } else {
      replacement = `'${value.replace(/'/g, "''")}'`
    }
    result = result.replace(regex, replacement)
  }
  return result
}

// ─── SQL Formatter (AST-based via sql-formatter) ────────────────────────────

import { format as sqlFormat } from 'sql-formatter'
import type { SqlLanguage } from 'sql-formatter'

function getSqlFormatterLanguage(connectorType?: string): SqlLanguage {
  switch (connectorType) {
    case 'ORACLE_FUSION':
    case 'ORACLE_DB':
    case 'ORACLE_EBS':
      return 'plsql'
    case 'POSTGRESQL':
      return 'postgresql'
    case 'MSSQL':
      return 'transactsql'
    case 'MYSQL':
      return 'mysql'
    case 'DB2':
      return 'db2'
    default:
      return 'sql'
  }
}

function formatSql(sql: string, connectorType?: string): string {
  try {
    return sqlFormat(sql, {
      language: getSqlFormatterLanguage(connectorType),
      tabWidth: 2,
      keywordCase: 'upper',
      linesBetweenQueries: 2,
    })
  } catch {
    // Fallback: return original SQL if formatter fails on edge-case syntax
    return sql
  }
}

// ─── Tab Model ──────────────────────────────────────────────────────────────

interface QueryTab {
  id: string
  title: string
  sql: string
  result: QueryExecuteResponse | null
  savedQueryId?: string
}

let tabCounter = 1

function createTab(title?: string, sql = 'SELECT 1 FROM DUAL'): QueryTab {
  return {
    id: `tab-${tabCounter++}`,
    title: title || `Query ${tabCounter - 1}`,
    sql,
    result: null,
  }
}

// ─── Export Helpers ──────────────────────────────────────────────────────────

function exportCsv(columns: string[], rows: unknown[][]) {
  const header = columns.join(',')
  const body = rows.map(row =>
    row.map(cell => {
      const str = cell == null ? '' : String(cell)
      return str.includes(',') || str.includes('"') || str.includes('\n')
        ? `"${str.replace(/"/g, '""')}"`
        : str
    }).join(',')
  ).join('\n')
  const blob = new Blob([header + '\n' + body], { type: 'text/csv;charset=utf-8;' })
  downloadBlob(blob, 'dfminer-export.csv')
}

function exportJson(columns: string[], rows: unknown[][]) {
  const data = rows.map(row =>
    Object.fromEntries(columns.map((col, i) => [col, row[i]]))
  )
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  downloadBlob(blob, 'dfminer-export.json')
}

function exportHtml(columns: string[], rows: unknown[][]) {
  const esc = (v: unknown) => {
    const s = v == null ? '' : String(v)
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
  }
  const thead = `<tr>${columns.map(c => `<th>${esc(c)}</th>`).join('')}</tr>`
  const tbody = rows.map(row =>
    `<tr>${row.map(cell => `<td>${esc(cell)}</td>`).join('')}</tr>`
  ).join('\n    ')
  const html = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>DFMiner Export</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; margin: 20px; }
    table { border-collapse: collapse; width: 100%; font-size: 13px; }
    th, td { border: 1px solid #d1d5db; padding: 6px 10px; text-align: left; }
    th { background: #1e293b; color: #f8fafc; font-weight: 600; position: sticky; top: 0; }
    tr:nth-child(even) { background: #f8fafc; }
    tr:hover { background: #e0f2fe; }
    .meta { color: #64748b; font-size: 12px; margin-bottom: 12px; }
  </style>
</head>
<body>
  <p class="meta">DFMiner Export &mdash; ${rows.length.toLocaleString()} rows, ${columns.length} columns</p>
  <table>
    <thead>${thead}</thead>
    <tbody>
    ${tbody}
    </tbody>
  </table>
</body>
</html>`
  const blob = new Blob([html], { type: 'text/html;charset=utf-8;' })
  downloadBlob(blob, 'dfminer-export.html')
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

// ─── Log Entries ────────────────────────────────────────────────────────────

interface LogEntry {
  id: string
  timestamp: Date
  level: 'info' | 'warning' | 'error' | 'success'
  message: string
}

let logCounter = 0

// ─── Component ───────────────────────────────────────────────────────────────

export default function DFMinerPage() {
  // Theme
  const { theme } = useApp()

  // Multi-tab state
  const [tabs, setTabs] = useState<QueryTab[]>([createTab()])
  const [activeTabId, setActiveTabId] = useState(tabs[0].id)

  // Messages / log state
  const [messages, setMessages] = useState<LogEntry[]>([])
  const [resultsTab, setResultsTab] = useState<'data' | 'messages'>('data')

  const addLog = useCallback((level: LogEntry['level'], message: string) => {
    setMessages(prev => [...prev, {
      id: `log-${++logCounter}`,
      timestamp: new Date(),
      level,
      message,
    }])
  }, [])

  // Global state
  const [connectionId, setConnectionId] = useState<string>('')
  const [connectionDialogOpen, setConnectionDialogOpen] = useState(false)
  const [editingConnectionId, setEditingConnectionId] = useState<string | null>(null)
  const [historyOpen, setHistoryOpen] = useState(false)
  const [adminPanelOpen, setAdminPanelOpen] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [resultsPanelOpen, setResultsPanelOpen] = useState(true)
  const [maxRows, setMaxRows] = useState<number | null>(100) // null = All Records
  const [shortcutsVisible, setShortcutsVisible] = useState(false)
  const [saveDialogOpen, setSaveDialogOpen] = useState(false)
  const [saveName, setSaveName] = useState('')
  const [saveFolder, setSaveFolder] = useState('')
  const [saveDescription, setSaveDescription] = useState('')
  const [saveShared, setSaveShared] = useState(false)
  const [includeShared, setIncludeShared] = useState(true)

  // Send to File Storage dialog
  const [sendToDasmOpen, setSendToDasmOpen] = useState(false)
  const [sendProjectId, setSendProjectId] = useState('')
  const [sendDescription, setSendDescription] = useState('')
  const [sendResultPath, setSendResultPath] = useState<string | null>(null)

  // Save as Reference Table dialog
  const [refTableOpen, setRefTableOpen] = useState(false)
  const [refTableName, setRefTableName] = useState('')
  const [refDisplayName, setRefDisplayName] = useState('')
  const [refDescription, setRefDescription] = useState('')
  const [refProjectId, setRefProjectId] = useState('')
  const [refIsGlobal, setRefIsGlobal] = useState(false)

  // AI SQL
  const [aiPrompt, setAiPrompt] = useState('')
  const [aiPanelOpen, setAiPanelOpen] = useState(false)
  const [aiQueryHistoryOpen, setAiQueryHistoryOpen] = useState(false)

  // Bind variable dialog
  const [bindVarDialogOpen, setBindVarDialogOpen] = useState(false)
  const [pendingBindParams, setPendingBindParams] = useState<string[]>([])

  // HDL export dialog
  const [hdlExportOpen, setHdlExportOpen] = useState(false)

  // Git commit (quick commit from toolbar/context menu)
  const [gitCommitOpen, setGitCommitOpen] = useState(false)
  const [gitCommitFilename, setGitCommitFilename] = useState('')
  const [gitCommitMessage, setGitCommitMessage] = useState('')

  // PGP encryption
  const [pgpKeyManagerOpen, setPgpKeyManagerOpen] = useState(false)
  const [pgpEnabled, setPgpEnabled] = useState(() => localStorage.getItem('dfminer_pgp_enabled') === 'true')

  // Save as Source Table dialog
  const [srcTableOpen, setSrcTableOpen] = useState(false)
  const [srcTableName, setSrcTableName] = useState('')
  const [srcDisplayName, setSrcDisplayName] = useState('')
  const [srcDescription, setSrcDescription] = useState('')
  const [srcProjectId, setSrcProjectId] = useState('')

  // Cursor position tracking
  const [cursorPosition, setCursorPosition] = useState({ line: 1, column: 1 })

  // Validation error count for status bar
  const [validationErrorCount, setValidationErrorCount] = useState(0)
  const validationCleanupRef = useRef<(() => void) | null>(null)

  // Panel refs for programmatic collapse/expand (avoids conditional rendering)
  const sidebarPanelRef = useRef<PanelImperativeHandle | null>(null)
  const resultsPanelRef = useRef<PanelImperativeHandle | null>(null)

  // Monaco editor ref
  const editorRef = useRef<Parameters<OnMount>[0] | null>(null)
  const connectionIdRef = useRef(connectionId)
  const sqlFileInputRef = useRef<HTMLInputElement>(null)

  // Hooks
  const { data: connections, isLoading: loadingConnections } = useDFMinerConnections()

  // Ref for connections (must come after the hook that defines `connections`)
  const connectionsRef = useRef(connections)
  const { data: oracleConfigs } = useDFMinerOracleConfigs()
  const autoImportMutation = useCreateDFMinerConnectionFromConfig()
  const executeMutation = useExecuteDFMinerQuery()
  const { data: savedQueries } = useDFMinerSavedQueries({ include_shared: includeShared })
  const saveMutation = useCreateDFMinerSavedQuery()
  const sendToDasmMutation = useSendToDASM()
  const refTableMutation = useSaveAsRefTable()
  const srcTableMutation = useSaveAsSourceTable()
  const generateSqlMutation = useGenerateSQL()
  const fixSqlMutation = useFixSQL()
  const gitCommitMutation = useCommitToGit()
  const { data: pgpKeyList } = useDFMinerPGPKeys()
  const { data: dasmProjects, isLoading: projectsLoading, isError: projectsError } = useDASMProjects()
  const queryClient = useQueryClient()
  const autoImportedRef = useRef(false)

  // SSE: listen for background query completion events
  useDFMinerEvents(useCallback((event) => {
    if (event.type === 'query_complete') {
      const status = String(event.status ?? '')
      const query_id = String(event.query_id ?? '')
      const row_count = Number(event.row_count ?? 0)
      const duration_ms = Number(event.duration_ms ?? 0)
      const error_message = String(event.error_message ?? '')
      if (status === 'completed') {
        toast.success(
          `Background query completed: ${row_count.toLocaleString()} rows in ${duration_ms.toLocaleString()}ms`,
        )
        addLog('success', `Background query ${query_id.slice(0, 8)} completed: ${row_count.toLocaleString()} rows`)
      } else if (status === 'failed') {
        toast.error(`Background query failed: ${error_message || 'Unknown error'}`)
        addLog('error', `Background query ${query_id.slice(0, 8)} failed: ${error_message || 'Unknown error'}`)
      }
      // Refresh history so the new result shows up
      void queryClient.invalidateQueries({ queryKey: dfminerKeys.history })
    }
  }, [addLog, queryClient]))

  // Derived state
  const activeTab = tabs.find(t => t.id === activeTabId) ?? tabs[0]
  const sql = activeTab.sql
  const result = activeTab.result

  const setSql = useCallback((newSql: string) => {
    setTabs(prev => prev.map(t =>
      t.id === activeTabId ? { ...t, sql: newSql } : t
    ))
  }, [activeTabId])

  const setResult = useCallback((newResult: QueryExecuteResponse | null) => {
    setTabs(prev => prev.map(t =>
      t.id === activeTabId ? { ...t, result: newResult } : t
    ))
  }, [activeTabId])

  // Auto-select first connection
  useEffect(() => {
    if (!connectionId && connections?.length) {
      setConnectionId(connections[0].id)
    }
  }, [connections, connectionId])

  // Auto-import Oracle configs when no DFMiner connections exist
  useEffect(() => {
    if (
      autoImportedRef.current ||
      loadingConnections ||
      autoImportMutation.isPending ||
      !oracleConfigs?.length ||
      connections === undefined
    ) return

    // Only auto-import when connection list is loaded and empty
    if (connections.length > 0) return

    autoImportedRef.current = true
    const config = oracleConfigs[0]
    autoImportMutation.mutate(
      { oracle_config_id: config.id },
      {
        onSuccess: (conn) => {
          setConnectionId(conn.id)
          toast.success(`Connected to ${conn.name}`)
        },
        onError: (err) => {
          toast.error(`Auto-connect failed: ${err.message}`)
          autoImportedRef.current = false
        },
      },
    )
  }, [connections, oracleConfigs, loadingConnections, autoImportMutation])

  // Keep refs in sync for autocomplete provider & dialect lookups
  useEffect(() => {
    connectionIdRef.current = connectionId
  }, [connectionId])
  useEffect(() => {
    connectionsRef.current = connections
  }, [connections])

  // Re-trigger validation when connection changes (dialect may differ)
  useEffect(() => {
    const editor = editorRef.current
    if (!editor) return
    // Force re-validation by nudging the model content
    const model = editor.getModel()
    if (model) {
      model.setValue(model.getValue())
    }
  }, [connectionId])

  // Panel toggle helpers (use imperative API for reliable resize)
  const toggleSidebar = useCallback(() => {
    const panel = sidebarPanelRef.current
    if (!panel) return
    if (panel.isCollapsed()) { panel.expand(); setSidebarOpen(true) }
    else { panel.collapse(); setSidebarOpen(false) }
  }, [])

  const toggleResults = useCallback(() => {
    const panel = resultsPanelRef.current
    if (!panel) return
    if (panel.isCollapsed()) { panel.expand(); setResultsPanelOpen(true) }
    else { panel.collapse(); setResultsPanelOpen(false) }
  }, [])

  const expandResults = useCallback(() => {
    const panel = resultsPanelRef.current
    if (panel?.isCollapsed()) { panel.expand(); setResultsPanelOpen(true) }
  }, [])

  // DML guard (dialect-aware)
  const currentConnectorType = connections?.find(c => c.id === connectionId)?.connector_type
  const blockedKeyword = detectDmlKeyword(sql, currentConnectorType)
  const isBlocked = !!blockedKeyword
  const isRunning = executeMutation.isPending

  // ─── Tab Management ─────────────────────────────────────────────────────────

  const addTab = useCallback((title?: string, sqlText?: string) => {
    const newTab = createTab(title, sqlText)
    setTabs(prev => [...prev, newTab])
    setActiveTabId(newTab.id)
  }, [])

  const closeTab = useCallback((tabId: string) => {
    setTabs(prev => {
      if (prev.length <= 1) return prev
      const idx = prev.findIndex(t => t.id === tabId)
      const next = prev.filter(t => t.id !== tabId)
      if (tabId === activeTabId) {
        const newIdx = Math.min(idx, next.length - 1)
        setActiveTabId(next[newIdx].id)
      }
      return next
    })
  }, [activeTabId])

  // ─── Execute Query ──────────────────────────────────────────────────────────

  const executeWithSql = useCallback((finalSql: string) => {
    addLog('info', `Executing: ${finalSql.length > 120 ? finalSql.slice(0, 120) + '...' : finalSql}`)
    expandResults()
    setResultsTab('data')
    executeMutation.mutate(
      { connection_id: connectionId, sql: finalSql, ...(maxRows != null ? { max_rows: maxRows } : {}) },
      {
        onSuccess: (data) => {
          setResult(data)
          if (data.status === 'failed') {
            addLog('error', data.error_message || 'Query failed')
            toast.error(data.error_message || 'Query failed')
          } else {
            addLog('success', `Completed: ${(data.row_count ?? 0).toLocaleString()} rows in ${(data.duration_ms ?? 0).toLocaleString()}ms`)
            if (data.truncated) {
              addLog('warning', `Results truncated to ${data.row_count?.toLocaleString()} rows`)
              toast.warning(`Results truncated to ${data.row_count?.toLocaleString()} rows`)
            }
          }
        },
        onError: (err) => {
          addLog('error', `Error: ${err.message}`)
          toast.error(err.message)
        },
      },
    )
  }, [connectionId, executeMutation, setResult, maxRows, addLog, expandResults])

  const handleExecute = useCallback(() => {
    if (!connectionId) { toast.error('Select a connection first'); return }

    // Select-and-execute: use highlighted text if available, otherwise full editor content
    let rawSql = sql
    const editor = editorRef.current
    if (editor) {
      const selection = editor.getSelection()
      if (selection && !selection.isEmpty()) {
        const selectedText = editor.getModel()?.getValueInRange(selection)?.trim()
        if (selectedText) rawSql = selectedText
      }
    }

    // Re-check DML guard against the actual SQL being executed (dialect-aware)
    const ct = connectionsRef.current?.find(c => c.id === connectionIdRef.current)?.connector_type
    const blockedKw = detectDmlKeyword(rawSql, ct)
    if (blockedKw) {
      toast.error(`Blocked: ${blockedKw} statements are not allowed`)
      return
    }

    const trimmed = rawSql.trim()
    if (!trimmed) { toast.error('Enter a SQL query'); return }

    // Check for bind variables
    const bindParams = extractBindVariables(trimmed)
    if (bindParams.length > 0) {
      setPendingBindParams(bindParams)
      setBindVarDialogOpen(true)
      return
    }

    executeWithSql(trimmed)
  }, [connectionId, sql, executeWithSql])

  const handleBindVarSubmit = useCallback((values: Record<string, { value: string; type: 'string' | 'number' | 'date' }>) => {
    setBindVarDialogOpen(false)
    const substituted = substituteBindVariables(sql.trim(), values)
    executeWithSql(substituted)
  }, [sql, executeWithSql])

  // ─── Run SQL from sidebar ──────────────────────────────────────────────────

  const handleRunSql = useCallback((newSql: string) => {
    setSql(newSql)
    editorRef.current?.focus()
    setTimeout(() => {
      if (!connectionId) { toast.error('Select a connection first'); return }
      const trimmed = newSql.trim()
      addLog('info', `Executing: ${trimmed.length > 120 ? trimmed.slice(0, 120) + '...' : trimmed}`)
      expandResults()
      setResultsTab('data')
      executeMutation.mutate(
        { connection_id: connectionId, sql: trimmed, ...(maxRows != null ? { max_rows: maxRows } : {}) },
        {
          onSuccess: (data) => {
            setResult(data)
            if (data.status === 'failed') {
              addLog('error', data.error_message || 'Query failed')
              toast.error(data.error_message || 'Query failed')
            } else {
              addLog('success', `Completed: ${(data.row_count ?? 0).toLocaleString()} rows in ${(data.duration_ms ?? 0).toLocaleString()}ms`)
              if (data.truncated) {
                addLog('warning', `Results truncated to ${data.row_count?.toLocaleString()} rows`)
                toast.warning(`Results truncated to ${data.row_count?.toLocaleString()} rows`)
              }
            }
          },
          onError: (err) => {
            addLog('error', `Error: ${err.message}`)
            toast.error(err.message)
          },
        },
      )
    }, 50)
  }, [connectionId, executeMutation, setSql, setResult, expandResults, maxRows, addLog])

  const handleSidebarSelect = (newSql: string) => {
    setSql(newSql)
    editorRef.current?.focus()
  }

  // ─── Format SQL ─────────────────────────────────────────────────────────────

  const handleFormat = useCallback(() => {
    const conn = connectionsRef.current?.find(c => c.id === connectionIdRef.current)
    setSql(formatSql(sql, conn?.connector_type))
    toast.success('SQL formatted')
  }, [sql, setSql])

  // ─── Save Query ─────────────────────────────────────────────────────────────

  const handleSaveQuery = () => {
    if (!sql.trim()) { toast.error('Nothing to save'); return }
    setSaveName(activeTab.title)
    setSaveFolder('')
    setSaveDescription('')
    setSaveDialogOpen(true)
  }

  // ─── SQL File Operations ──────────────────────────────────────────────────

  const handleSaveSqlFile = () => {
    if (!sql.trim()) { toast.error('Nothing to save'); return }
    const filename = (activeTab.title || 'query').replace(/[^a-zA-Z0-9_-]/g, '_') + '.sql'
    const blob = new Blob([sql], { type: 'text/sql;charset=utf-8;' })
    downloadBlob(blob, filename)
    toast.success(`Saved as ${filename}`)
  }

  const handleOpenSqlFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    file.text().then(text => {
      const name = file.name.replace(/\.sql$/i, '')
      addTab(name, text)
      toast.success(`Opened ${file.name}`)
    }).catch(() => toast.error('Failed to read file'))
    e.target.value = ''
  }

  // Existing folders for datalist in save dialog
  const existingSaveFolders = useMemo(() =>
    [...new Set((savedQueries ?? []).map(q => q.folder).filter((f): f is string => !!f))].sort(),
    [savedQueries],
  )

  const handleSaveConfirm = () => {
    if (!saveName.trim()) return
    saveMutation.mutate(
      {
        name: saveName.trim(),
        sql_text: sql,
        connection_id: connectionId || undefined,
        is_shared: saveShared,
        folder: saveFolder.trim() || undefined,
        description: saveDescription.trim() || undefined,
      },
      {
        onSuccess: () => {
          toast.success(`Query "${saveName}" saved`)
          setSaveDialogOpen(false)
          setSaveShared(false)
          setSaveFolder('')
          setSaveDescription('')
          setTabs(prev => prev.map(t =>
            t.id === activeTabId ? { ...t, title: saveName.trim() } : t
          ))
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  // ─── Send to DASM ──────────────────────────────────────────────────────

  const handleSendToDasm = () => {
    if (!result?.query_id || result.status === 'failed') {
      toast.error('Run a successful query first')
      return
    }
    setSendProjectId(activeConnection?.project_id || '')
    setSendDescription('')
    setSendResultPath(null)
    setSendToDasmOpen(true)
  }

  const handleSendToDasmConfirm = () => {
    if (!result?.query_id || !sendProjectId) return
    const project = dasmProjects?.find((p: DASMProjectSummary) => p.id === sendProjectId)
    if (!project) return

    sendToDasmMutation.mutate(
      {
        query_id: result.query_id,
        project_id: sendProjectId,
        project_code: project.project_code,
        description: sendDescription || undefined,
      },
      {
        onSuccess: (data) => {
          const pathMsg = data.minio_object_key ? ` → ${data.minio_object_key}` : ''
          addLog('success', `Exported ${data.rows_exported.toLocaleString()} rows to file storage (${project.project_code})${pathMsg}`)
          toast.success(data.message)
          setSendToDasmOpen(false)
          if (data.minio_object_key) {
            setSendResultPath(data.minio_object_key)
          }
        },
        onError: (err) => {
          addLog('error', `File storage export failed: ${err.message}`)
          toast.error(err.message)
        },
      },
    )
  }

  // ─── Save as Reference Table ──────────────────────────────────────────────

  const handleSaveAsRefTable = () => {
    if (!result?.query_id || result.status === 'failed') {
      toast.error('Run a successful query first')
      return
    }
    // Extract first table name from SQL for auto-population
    const fromMatch = sql.match(/\bFROM\s+([A-Za-z_][A-Za-z0-9_.]*)/i)
    const sourceTable = fromMatch ? fromMatch[1].replace(/\./g, '_') : ''
    const safeName = sourceTable.toLowerCase().replace(/[^a-z0-9_]/g, '')
    setRefTableName(safeName)
    setRefDisplayName(sourceTable.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()))
    setRefDescription('')
    setRefProjectId(activeConnection?.project_id || '')
    setRefIsGlobal(false)
    setRefTableOpen(true)
  }

  const handleRefTableConfirm = () => {
    if (!result?.query_id || !refTableName.trim()) return
    if (!refIsGlobal && !refProjectId) return

    refTableMutation.mutate(
      {
        query_id: result.query_id,
        table_name: refTableName.trim(),
        display_name: refDisplayName || undefined,
        description: refDescription || undefined,
        project_id: refIsGlobal ? undefined : refProjectId,
      },
      {
        onSuccess: (data) => {
          addLog('success', `Created reference table "${data.table_name}" with ${data.row_count.toLocaleString()} rows`)
          toast.success(data.message)
          setRefTableOpen(false)
        },
        onError: (err) => {
          addLog('error', `Reference table creation failed: ${err.message}`)
          toast.error(err.message)
        },
      },
    )
  }

  // ─── Save as Source Table ────────────────────────────────────────────

  const handleSaveAsSourceTable = () => {
    if (!result?.query_id || result.status === 'failed') {
      toast.error('Run a successful query first')
      return
    }
    const fromMatch = sql.match(/\bFROM\s+([A-Za-z_][A-Za-z0-9_.]*)/i)
    const sourceTable = fromMatch ? fromMatch[1].replace(/\./g, '_') : ''
    const safeName = sourceTable.toLowerCase().replace(/[^a-z0-9_]/g, '')
    setSrcTableName(safeName)
    setSrcDisplayName(sourceTable.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()))
    setSrcDescription('')
    setSrcProjectId(activeConnection?.project_id || '')
    setSrcTableOpen(true)
  }

  const handleSrcTableConfirm = () => {
    if (!result?.query_id || !srcTableName.trim() || !srcProjectId) return

    srcTableMutation.mutate(
      {
        query_id: result.query_id,
        project_id: srcProjectId,
        entity_code: srcTableName.trim(),
        table_name_override: srcTableName.trim(),
        display_name: srcDisplayName || undefined,
        description: srcDescription || undefined,
        connector_type: activeConnection?.connector_type,
        source_system_name: activeConnection?.name,
      },
      {
        onSuccess: (data) => {
          addLog('success', `Created source table "${data.table_name ?? srcTableName}" with ${(data.row_count ?? 0).toLocaleString()} rows`)
          toast.success(data.message)
          setSrcTableOpen(false)
        },
        onError: (err) => {
          addLog('error', `Source table creation failed: ${err.message}`)
          toast.error(err.message)
        },
      },
    )
  }

  const handleSeedPackSelect = (pack: SeedPackResponse) => {
    // Load seed pack's default query into a new tab
    const querySql = pack.default_query ?? `SELECT * FROM ${pack.source_object_name} FETCH FIRST 100 ROWS ONLY`
    addTab(pack.display_name, querySql)
  }

  // ─── AI SQL ──────────────────────────────────────────────────────────────

  const handleAiGenerate = () => {
    if (!aiPrompt.trim() || !connectionId) {
      toast.error('Enter a prompt and select a connection')
      return
    }

    generateSqlMutation.mutate(
      { prompt: aiPrompt, connection_id: connectionId },
      {
        onSuccess: (data) => {
          // Load generated SQL into a new tab
          const label = data.confidence === 'high' ? 'AI' : data.confidence === 'medium' ? 'AI~' : 'AI?'
          const newTab = createTab(`${label}: ${aiPrompt.slice(0, 20)}...`, data.sql)
          setTabs(prev => [...prev, newTab])
          setActiveTabId(newTab.id)
          addLog('success', `AI generated SQL (${data.confidence} confidence): ${data.explanation}`)
          if (data.confidence === 'low') {
            toast.warning(`Low confidence — review carefully: ${data.explanation.slice(0, 80)}`)
          } else {
            toast.success(`SQL generated (${data.confidence}): ${data.explanation.slice(0, 80)}`)
          }
          setAiPrompt('')
        },
        onError: (err) => {
          addLog('error', `AI SQL generation failed: ${err.message}`)
          toast.error(err.message, {
            duration: 8000,
            action: { label: 'Retry', onClick: handleAiGenerate },
          })
        },
      },
    )
  }

  const handleAiFix = () => {
    const currentTab = tabs.find(t => t.id === activeTabId)
    if (!currentTab?.sql || !connectionId) return
    const errorMsg = currentTab.result?.error_message
    if (!errorMsg) {
      toast.error('No error to fix — query must have failed first')
      return
    }

    fixSqlMutation.mutate(
      { sql: currentTab.sql, error_message: errorMsg, connection_id: connectionId },
      {
        onSuccess: (data) => {
          // Load fixed SQL into a new tab
          const newTab = createTab(`Fix: ${currentTab.title}`, data.fixed_sql)
          setTabs(prev => [...prev, newTab])
          setActiveTabId(newTab.id)
          addLog('success', `AI fix: ${data.explanation}`)
          toast.success(`Fix applied: ${data.changes_made.join(', ')}`)
        },
        onError: (err) => {
          addLog('error', `AI fix failed: ${err.message}`)
          toast.error(err.message, {
            duration: 8000,
            action: { label: 'Retry', onClick: handleAiFix },
          })
        },
      },
    )
  }

  // ─── Git Commit from toolbar/context menu ───────────────────────────────────

  const handleOpenGitCommit = () => {
    if (!sql.trim()) { toast.error('Nothing to commit'); return }
    const sanitized = (activeTab.title || 'query')
      .replace(/[^a-zA-Z0-9_-]/g, '_')
      .replace(/_+/g, '_')
      .replace(/^_|_$/g, '')
      .toLowerCase()
    setGitCommitFilename(sanitized)
    setGitCommitMessage('')
    setGitCommitOpen(true)
  }

  const handleGitCommitConfirm = () => {
    const name = gitCommitFilename.trim()
    if (!name || !/^[a-zA-Z0-9_-]+$/.test(name)) return
    gitCommitMutation.mutate(
      { filename: name, sql_text: sql, commit_message: gitCommitMessage.trim() || undefined },
      {
        onSuccess: (data) => {
          toast.success(data.message)
          addLog('success', `Git: ${data.message}`)
          setGitCommitOpen(false)
        },
        onError: (err) => {
          toast.error(err.message)
          addLog('error', `Git commit failed: ${err.message}`)
        },
      },
    )
  }

  // ─── Quick Describe ─────────────────────────────────────────────────────────

  const handleQuickDescribe = useCallback(() => {
    const editor = editorRef.current
    if (!editor) return
    const selection = editor.getSelection()
    const model = editor.getModel()
    if (!selection || !model) return

    let tableName = model.getValueInRange(selection).trim()
    if (!tableName) {
      // Try to get word at cursor
      const pos = editor.getPosition()
      if (pos) {
        const word = model.getWordAtPosition(pos)
        if (word) tableName = word.word
      }
    }
    if (!tableName) { toast.error('Place cursor on a table name'); return }

    const describeSql = `SELECT column_name, data_type, data_length, nullable FROM all_tab_columns WHERE table_name = '${tableName.toUpperCase()}' ORDER BY column_id`
    addTab(`Describe: ${tableName}`, describeSql)
    toast.info(`Quick Describe: ${tableName}`)
  }, [addTab])

  // ─── Export ─────────────────────────────────────────────────────────────────

  const handlePgpToggle = (enabled: boolean) => {
    if (enabled && !pgpKeyList?.keys?.length) {
      setPgpKeyManagerOpen(true)
      toast.info('Configure a PGP key first')
      return
    }
    setPgpEnabled(enabled)
    localStorage.setItem('dfminer_pgp_enabled', String(enabled))
  }

  const defaultPgpKey = pgpKeyList?.keys?.find(k => k.is_default) ?? pgpKeyList?.keys?.[0]

  /** Backend-routed export with optional PGP encryption */
  const handleBackendExport = async (format: 'xlsx' | 'csv') => {
    if (!result?.query_id) return
    try {
      const token = localStorage.getItem('df_access_token') ?? ''
      const apiBase = import.meta.env.VITE_API_URL ?? ''
      const params = new URLSearchParams({ format })
      if (pgpEnabled && defaultPgpKey) {
        params.set('pgp', 'true')
      }
      const res = await fetch(`${apiBase}/api/dfminer/history/${result.query_id}/export?${params}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!res.ok) {
        const err = await res.json().catch(() => null)
        throw new Error(err?.detail ?? `Export failed (${res.status})`)
      }
      const blob = await res.blob()
      const ext = pgpEnabled && defaultPgpKey ? `${format}.pgp` : format
      downloadBlob(blob, `dfminer-export.${ext}`)
      addLog('info', `Exported results as ${format.toUpperCase()}${pgpEnabled ? ' (PGP encrypted)' : ''}`)
      toast.success(`Exported as ${format.toUpperCase()}${pgpEnabled ? ' (encrypted)' : ''}`)
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Export failed'
      addLog('error', `${format.toUpperCase()} export failed: ${msg}`)
      toast.error(msg)
    }
  }

  const handleExportCsv = () => {
    if (!result?.rows?.length || !result.column_names) return
    if (pgpEnabled && defaultPgpKey) {
      handleBackendExport('csv')
      return
    }
    exportCsv(result.column_names, result.rows)
    toast.success('Exported as CSV')
  }

  const handleExportJson = () => {
    if (!result?.rows?.length || !result.column_names) return
    exportJson(result.column_names, result.rows)
    toast.success('Exported as JSON')
  }

  const handleExportHtml = () => {
    if (!result?.rows?.length || !result.column_names) return
    exportHtml(result.column_names, result.rows)
    toast.success('Exported as HTML')
  }

  const handleExportExcel = async () => {
    if (!result?.query_id) return
    await handleBackendExport('xlsx')
  }

  const handleExportHdl = () => {
    if (!result?.rows?.length || !result.column_names) return
    setHdlExportOpen(true)
  }

  // ─── Monaco Editor Mount ───────────────────────────────────────────────────

  const handleEditorMount: OnMount = useCallback((editor, monaco) => {
    editorRef.current = editor

    editor.addAction({
      id: 'dfminer-execute',
      label: 'Execute Query',
      keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter],
      run: () => handleExecute(),
    })
    editor.addAction({
      id: 'dfminer-format',
      label: 'Format SQL',
      keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.KeyF],
      run: () => handleFormat(),
    })
    editor.addAction({
      id: 'dfminer-toggle-sidebar',
      label: 'Toggle Sidebar',
      keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyB],
      run: () => toggleSidebar(),
    })
    editor.addAction({
      id: 'dfminer-save',
      label: 'Save Query',
      keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS],
      run: () => handleSaveQuery(),
    })
    editor.addAction({
      id: 'dfminer-describe',
      label: 'Quick Describe',
      keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyD],
      run: () => handleQuickDescribe(),
    })
    editor.addAction({
      id: 'dfminer-toggle-results',
      label: 'Toggle Results Panel',
      keybindings: [monaco.KeyCode.F8],
      run: () => toggleResults(),
    })
    editor.addAction({
      id: 'dfminer-new-tab',
      label: 'New Query Tab',
      keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyT],
      run: () => addTab(),
    })
    editor.addAction({
      id: 'dfminer-save-sql-file',
      label: 'Save as .sql File',
      keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.KeyS],
      run: () => handleSaveSqlFile(),
    })
    editor.addAction({
      id: 'dfminer-open-sql-file',
      label: 'Open .sql File',
      keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyO],
      run: () => sqlFileInputRef.current?.click(),
    })

    // Track cursor position + selection changes
    editor.onDidChangeCursorPosition((e) => {
      setCursorPosition({ line: e.position.lineNumber, column: e.position.column })
    })
    editor.onDidChangeCursorSelection(() => {
      // Trigger re-render so selectionLength + Run button label update
      const pos = editor.getPosition()
      if (pos) setCursorPosition({ line: pos.lineNumber, column: pos.column })
    })

    // Register SQL auto-complete provider (dialect-aware)
    const getConnectorType = () => connectionsRef.current?.find(c => c.id === connectionIdRef.current)?.connector_type
    const provider = createSqlCompletionProvider(
      () => connectionIdRef.current || undefined,
      monaco,
      getConnectorType,
    )
    const disposable = monaco.languages.registerCompletionItemProvider('sql', provider)

    // Setup live syntax validation (non-Oracle dialects)
    const cleanupValidation = setupLiveValidation(editor, monaco, getConnectorType)
    validationCleanupRef.current = cleanupValidation

    // Track validation error count on marker changes
    const markerDisposable = monaco.editor.onDidChangeMarkers(() => {
      setValidationErrorCount(getValidationErrorCount(editor, monaco))
    })

    editor.focus()

    // Cleanup on unmount
    return () => {
      disposable.dispose()
      cleanupValidation()
      markerDisposable.dispose()
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Update keybindings when handlers change
  useEffect(() => {
    const editor = editorRef.current
    if (!editor) return

    // Re-register execute action with latest closure
    const disposable = editor.addAction({
      id: 'dfminer-execute-latest',
      label: 'Execute Query (latest)',
      keybindings: [],
      run: () => handleExecute(),
    })
    return () => disposable.dispose()
  }, [handleExecute])

  // ─── History item click ────────────────────────────────────────────────────

  const handleHistorySelect = (sqlText: string) => {
    setSql(sqlText)
    setHistoryOpen(false)
    editorRef.current?.focus()
  }

  // ─── Load saved query ──────────────────────────────────────────────────────

  const handleLoadSavedQuery = (name: string, sqlText: string) => {
    addTab(name, sqlText)
  }

  const handleInsertAtCursor = useCallback((text: string) => {
    const editor = editorRef.current
    if (!editor) return
    const pos = editor.getPosition()
    if (pos) {
      editor.executeEdits('snippet-insert', [{
        range: { startLineNumber: pos.lineNumber, startColumn: pos.column,
                 endLineNumber: pos.lineNumber, endColumn: pos.column },
        text,
      }])
    }
    editor.focus()
  }, [])

  // ─── Transform results for OracleDataGrid ─────────────────────────────────

  const gridRows = useMemo(() =>
    result?.rows?.map(row =>
      Object.fromEntries((result.column_names ?? []).map((col, i) => [col, row[i]]))
    ) ?? [],
    [result],
  )
  const gridColumns = result?.column_names ?? []

  const activeConnection = connections?.find(c => c.id === connectionId)

  // Group connections by connector type for the dropdown
  const connectionsByType = useMemo(() => {
    if (!connections?.length) return null
    const map = new Map<string, typeof connections>()
    for (const c of connections) {
      const type = c.connector_type || 'ORACLE_FUSION'
      if (!map.has(type)) map.set(type, [])
      map.get(type)!.push(c)
    }
    return Array.from(map.entries()).sort(([a], [b]) => {
      // Oracle Fusion first, then alphabetical
      if (a === 'ORACLE_FUSION') return -1
      if (b === 'ORACLE_FUSION') return 1
      return (CONNECTOR_TYPE_LABELS[a] ?? a).localeCompare(CONNECTOR_TYPE_LABELS[b] ?? b)
    })
  }, [connections])

  // ─── Selection info ────────────────────────────────────────────────────────

  const selectionLength = useMemo(() => {
    const editor = editorRef.current
    if (!editor) return 0
    const selection = editor.getSelection()
    if (!selection || selection.isEmpty()) return 0
    return editor.getModel()?.getValueInRange(selection).length ?? 0
  }, [cursorPosition]) // Re-calculate when cursor changes

  return (
    <TooltipProvider>
      <div className="flex flex-col h-full gap-1.5">
        {/* ─── Toolbar ──────────────────────────────────────────────────── */}
        <div className="flex items-center gap-2 flex-wrap" role="toolbar" aria-label="Query toolbar">
          {/* Sidebar toggle */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0" onClick={toggleSidebar}>
                {sidebarOpen ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
              </Button>
            </TooltipTrigger>
            <TooltipContent>Toggle Sidebar (Ctrl+B)</TooltipContent>
          </Tooltip>

          <div className="h-5 w-px bg-border" />

          {/* Connection selector */}
          <div className="flex items-center gap-1.5">
            <Database className="w-4 h-4 text-muted-foreground" />
            <Select value={connectionId} onValueChange={setConnectionId}>
              <SelectTrigger className="h-8 w-[280px] text-xs">
                <SelectValue placeholder={loadingConnections ? 'Loading...' : 'Select connection'} />
              </SelectTrigger>
              <SelectContent>
                {connectionsByType ? connectionsByType.map(([type, conns]) => (
                  <SelectGroup key={type}>
                    <SelectLabel className="text-[10px] text-muted-foreground font-normal px-2 py-1">{CONNECTOR_TYPE_LABELS[type] ?? type}</SelectLabel>
                    {conns.map(c => (
                      <SelectItem key={c.id} value={c.id}>
                        <span className="flex items-center gap-1.5">
                          <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${c.is_active ? 'bg-emerald-500' : 'bg-muted-foreground/40'}`} />
                          <span className="truncate">{c.name}</span>
                          <Badge variant="outline" className="text-[8px] px-1 py-0">{c.environment}</Badge>
                          {c.bip_data_source && (
                            <Badge variant="outline" className={`text-[8px] px-1 py-0 ${DATA_SOURCE_COLORS[c.bip_data_source] || ''}`}>
                              {DATA_SOURCE_LABELS[c.bip_data_source] || c.bip_data_source}
                            </Badge>
                          )}
                        </span>
                      </SelectItem>
                    ))}
                  </SelectGroup>
                )) : connections?.map(c => (
                  <SelectItem key={c.id} value={c.id}>
                    <span className="flex items-center gap-2">
                      <span className={`w-1.5 h-1.5 rounded-full ${c.is_active ? 'bg-emerald-500' : 'bg-muted-foreground/40'}`} />
                      {c.name}
                      <Badge variant="outline" className="text-[9px] px-1 py-0 ml-1">{c.environment}</Badge>
                    </span>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="outline" size="sm" className="h-8 w-8 p-0" onClick={() => { setEditingConnectionId(connectionId || null); setConnectionDialogOpen(true) }}>
                  <Settings2 className="w-3.5 h-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Connection Settings</TooltipContent>
            </Tooltip>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button variant="outline" size="sm" className="h-8 w-8 p-0" onClick={() => { setEditingConnectionId(null); setConnectionDialogOpen(true) }}>
                  <Plus className="w-3.5 h-3.5" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>New Connection</TooltipContent>
            </Tooltip>
          </div>

          <div className="h-5 w-px bg-border mx-0.5" />

          {/* Row Limit */}
          <Select value={maxRows == null ? 'all' : String(maxRows)} onValueChange={(v) => setMaxRows(v === 'all' ? null : Number(v))}>
            <SelectTrigger className="h-8 w-[130px] text-xs">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="100">Sample: 100</SelectItem>
              <SelectItem value="500">Sample: 500</SelectItem>
              <SelectItem value="1000">Sample: 1,000</SelectItem>
              <SelectItem value="10000">Sample: 10,000</SelectItem>
              <SelectItem value="100000">Sample: 100,000</SelectItem>
              <SelectItem value="all">All Records</SelectItem>
            </SelectContent>
          </Select>

          {/* Run */}
          <Button size="sm" className="h-8 gap-1.5 text-xs" disabled={isBlocked || isRunning || !connectionId} onClick={handleExecute} aria-label="Execute query (Ctrl+Enter)">
            {isRunning ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            {isRunning ? 'Running...' : selectionLength > 0 ? 'Run Selection' : 'Run'}
            <kbd className="ml-1 text-[9px] opacity-60 bg-background/20 px-1 rounded">Ctrl+Enter</kbd>
          </Button>

          {/* Format */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={handleFormat}>
                <AlignLeft className="w-3.5 h-3.5" />
                Format
              </Button>
            </TooltipTrigger>
            <TooltipContent>Format SQL (Ctrl+Shift+F)</TooltipContent>
          </Tooltip>

          {/* Save */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={handleSaveQuery}>
                <Save className="w-3.5 h-3.5" />
                Save
              </Button>
            </TooltipTrigger>
            <TooltipContent>Save Query (Ctrl+S)</TooltipContent>
          </Tooltip>

          {/* SQL File operations dropdown */}
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="outline" size="sm" className="h-8 w-8 p-0">
                <FileText className="w-3.5 h-3.5" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start">
              <DropdownMenuItem onClick={handleSaveSqlFile}>
                <Download className="w-3.5 h-3.5 mr-2" />
                Save as .sql file
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => sqlFileInputRef.current?.click()}>
                <FolderOpen className="w-3.5 h-3.5 mr-2" />
                Open .sql file
              </DropdownMenuItem>
              <DropdownMenuItem onClick={handleOpenGitCommit} disabled={!sql.trim()}>
                <GitBranch className="w-3.5 h-3.5 mr-2" />
                Commit to Git
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>

          {/* Ask AI */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant={aiPanelOpen ? 'secondary' : 'outline'}
                size="sm"
                className="h-8 gap-1.5 text-xs"
                onClick={() => setAiPanelOpen(prev => !prev)}
              >
                <Sparkles className="w-3.5 h-3.5" />
                Ask AI
              </Button>
            </TooltipTrigger>
            <TooltipContent>Generate SQL from natural language</TooltipContent>
          </Tooltip>

          {/* AI History */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={() => setAiQueryHistoryOpen(true)}>
                <History className="w-3.5 h-3.5" />
                AI History
              </Button>
            </TooltipTrigger>
            <TooltipContent>View AI query history and provide feedback</TooltipContent>
          </Tooltip>

          {/* Export dropdown */}
          {result && result.status !== 'failed' && result.rows?.length ? (
            <>
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="outline" size="sm" className={`h-8 gap-1.5 text-xs ${pgpEnabled ? 'border-emerald-400 text-emerald-700 dark:text-emerald-400' : ''}`}>
                    {pgpEnabled ? <Lock className="w-3.5 h-3.5" /> : <Download className="w-3.5 h-3.5" />}
                    Export{pgpEnabled ? ' (PGP)' : ''}
                    <ChevronDown className="w-3 h-3 opacity-50" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="start" className="w-56">
                  <div className="flex items-center justify-between px-2 py-1.5">
                    <div className="flex items-center gap-1.5">
                      <Lock className="w-3.5 h-3.5 text-emerald-600" />
                      <span className="text-xs font-medium">PGP Encrypt</span>
                    </div>
                    <Switch
                      checked={pgpEnabled}
                      onCheckedChange={handlePgpToggle}
                      className="scale-75"
                    />
                  </div>
                  {pgpEnabled && defaultPgpKey && (
                    <DropdownMenuLabel className="text-[10px] text-muted-foreground font-normal py-0 px-2 pb-1">
                      Key: ...{defaultPgpKey.fingerprint.slice(-8)}
                    </DropdownMenuLabel>
                  )}
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={handleExportCsv}>
                    <FileText className="w-3.5 h-3.5 mr-2" />
                    Export as CSV{pgpEnabled ? ' (.csv.pgp)' : ''}
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={handleExportJson}>
                    <FileText className="w-3.5 h-3.5 mr-2" />
                    Export as JSON
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={handleExportHtml}>
                    <FileText className="w-3.5 h-3.5 mr-2" />
                    Export as HTML
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={handleExportExcel}>
                    <FileSpreadsheet className="w-3.5 h-3.5 mr-2" />
                    Export as Excel{pgpEnabled ? ' (.xlsx.pgp)' : ''}
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={handleExportHdl}>
                    <Database className="w-3.5 h-3.5 mr-2" />
                    Export as HDL
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>

              {/* Save dropdown — primary actions for persisting query results */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="default" size="sm" className="h-8 gap-1.5 text-xs">
                    <Save className="w-3.5 h-3.5" />
                    Save
                    <ChevronDown className="w-3 h-3 opacity-50" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="start" className="w-56">
                  <DropdownMenuItem onClick={handleSaveAsRefTable}>
                    <TableProperties className="w-3.5 h-3.5 mr-2" />
                    Save as Reference Table
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={handleSaveAsSourceTable}>
                    <Database className="w-3.5 h-3.5 mr-2" />
                    Save as Source Table
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem onClick={handleSendToDasm}>
                    <Send className="w-3.5 h-3.5 mr-2" />
                    Send to File Storage (MinIO)
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>

              {/* AI Fix button (visible when query failed) */}
              {result?.status === 'failed' && result?.error_message && (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      variant="outline"
                      size="sm"
                      className="h-8 gap-1.5 text-xs text-amber-600 border-amber-300"
                      onClick={handleAiFix}
                      disabled={fixSqlMutation.isPending}
                    >
                      {fixSqlMutation.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Wand2 className="w-3.5 h-3.5" />}
                      Fix with AI
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Ask AI to fix this failed query</TooltipContent>
                </Tooltip>
              )}
            </>
          ) : null}

          <div className="flex-1" />

          {/* Results toggle */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0" onClick={toggleResults}>
                {resultsPanelOpen ? <PanelBottomClose className="w-3.5 h-3.5" /> : <PanelBottomOpen className="w-3.5 h-3.5" />}
              </Button>
            </TooltipTrigger>
            <TooltipContent>Toggle Results (F8)</TooltipContent>
          </Tooltip>

          {/* Keyboard shortcuts */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0" onClick={() => setShortcutsVisible(v => !v)}>
                <Keyboard className="w-3.5 h-3.5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Keyboard Shortcuts</TooltipContent>
          </Tooltip>

          {/* PGP Key Manager */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="outline"
                size="sm"
                className={`h-8 w-8 p-0 ${pgpEnabled ? 'border-emerald-400 text-emerald-600' : ''}`}
                onClick={() => setPgpKeyManagerOpen(true)}
              >
                <Lock className="w-3.5 h-3.5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>PGP Key Manager{pgpEnabled ? ' (Active)' : ''}</TooltipContent>
          </Tooltip>

          {/* Admin */}
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="outline" size="sm" className="h-8 w-8 p-0" onClick={() => setAdminPanelOpen(true)}>
                <Shield className="w-3.5 h-3.5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Admin Panel</TooltipContent>
          </Tooltip>

          {/* History */}
          <Button variant="outline" size="sm" className="h-8 gap-1.5 text-xs" onClick={() => setHistoryOpen(true)}>
            <History className="w-3.5 h-3.5" />
            History
          </Button>
        </div>

        {/* ─── Keyboard shortcuts bar ───────────────────────────────────── */}
        {shortcutsVisible && (
          <div className="flex items-center gap-4 px-3 py-1.5 rounded-lg bg-muted/50 border border-border text-[11px] text-muted-foreground flex-wrap">
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">Ctrl+Enter</kbd> Run</span>
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">Ctrl+Shift+F</kbd> Format</span>
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">Ctrl+S</kbd> Save</span>
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">Ctrl+D</kbd> Quick Describe</span>
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">Ctrl+T</kbd> New Tab</span>
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">Ctrl+Shift+S</kbd> Save .sql</span>
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">Ctrl+O</kbd> Open .sql</span>
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">Ctrl+B</kbd> Sidebar</span>
            <span><kbd className="px-1 py-0.5 bg-muted rounded text-[10px]">F8</kbd> Toggle Results</span>
          </div>
        )}

        {/* ─── AI Ask Bar ───────────────────────────────────────────────── */}
        {aiPanelOpen && (
          <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-violet-50 dark:bg-violet-950/30 border border-violet-200 dark:border-violet-800">
            <Sparkles className="w-4 h-4 text-violet-500 flex-shrink-0" />
            <Input
              value={aiPrompt}
              onChange={e => setAiPrompt(e.target.value)}
              placeholder="Describe the query you need... (e.g., 'Find all active suppliers in Business Unit ACME')"
              className="h-7 text-xs flex-1 border-violet-200 dark:border-violet-700"
              onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleAiGenerate() } }}
              disabled={generateSqlMutation.isPending}
            />
            <Button
              size="sm"
              className="h-7 gap-1 text-xs bg-violet-600 hover:bg-violet-700 text-white"
              onClick={handleAiGenerate}
              disabled={!aiPrompt.trim() || !connectionId || generateSqlMutation.isPending}
            >
              {generateSqlMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Sparkles className="w-3 h-3" />}
              Generate
            </Button>
            <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={() => setAiPanelOpen(false)}>
              <X className="w-3 h-3" />
            </Button>
          </div>
        )}

        {/* ─── DML Warning Banner ───────────────────────────────────────── */}
        {isBlocked && (
          <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-destructive/10 border border-destructive/30 text-destructive text-xs">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <span><strong>{blockedKeyword}</strong> statements are blocked. DFMiner only allows <strong>SELECT</strong> queries.</span>
          </div>
        )}

        {/* ─── Main Layout ──────────────────────────────────────────────── */}
        {/* All panels always rendered (no conditional fragments). */}
        {/* Sidebar & results use collapsible + panelRef for toggle.  */}
        <ResizablePanelGroup orientation="horizontal" className="flex-1 rounded-lg border border-border">
          {/* Sidebar */}
          <ResizablePanel
            panelRef={sidebarPanelRef}
            id="sidebar"
            collapsible
            collapsedSize="0%"
            defaultSize="25%"
            minSize="12%"
            maxSize="50%"
            onResize={(size) => setSidebarOpen(size.asPercentage > 0)}
          >
            <Tabs defaultValue="schema" className="h-full flex flex-col" aria-label="Sidebar panels">
              <TabsList className="w-full rounded-none border-b border-border bg-muted/30 h-8 p-0">
                <TabsTrigger value="schema" className="flex-1 h-full text-[11px] gap-1 rounded-none data-[state=active]:bg-background">
                  <Database className="w-3 h-3" />
                  Schema
                </TabsTrigger>
                <TabsTrigger value="tables" className="flex-1 h-full text-[11px] gap-1 rounded-none data-[state=active]:bg-background">
                  <Table2 className="w-3 h-3" />
                  Tables
                </TabsTrigger>
                <TabsTrigger value="templates" className="flex-1 h-full text-[11px] gap-1 rounded-none data-[state=active]:bg-background">
                  <FileText className="w-3 h-3" />
                  Templates
                </TabsTrigger>
                <TabsTrigger value="saved" className="flex-1 h-full text-[11px] gap-1 rounded-none data-[state=active]:bg-background">
                  <Bookmark className="w-3 h-3" />
                  Saved
                </TabsTrigger>
                <TabsTrigger value="git" className="flex-1 h-full text-[11px] gap-1 rounded-none data-[state=active]:bg-background">
                  <GitBranch className="w-3 h-3" />
                  Git
                </TabsTrigger>
                <TabsTrigger value="seedpacks" className="flex-1 h-full text-[11px] gap-1 rounded-none data-[state=active]:bg-background">
                  <Package className="w-3 h-3" />
                  Seeds
                </TabsTrigger>
                <TabsTrigger value="import" className="flex-1 h-full text-[11px] gap-1 rounded-none data-[state=active]:bg-background">
                  <FileSpreadsheet className="w-3 h-3" />
                  Import
                </TabsTrigger>
              </TabsList>
              <TabsContent value="schema" className="flex-1 m-0 overflow-hidden">
                <SchemaBrowser connectionId={connectionId} connectorType={activeConnection?.connector_type} bipAvailable={activeConnection?.bip_setup_status === 'available'} bipDataSource={activeConnection?.bip_data_source} onSelect={handleSidebarSelect} onRun={handleRunSql} />
              </TabsContent>
              <TabsContent value="tables" className="flex-1 m-0 overflow-hidden">
                <TableBrowser onSelect={handleSidebarSelect} onRun={handleRunSql} />
              </TabsContent>
              <TabsContent value="templates" className="flex-1 m-0 overflow-hidden">
                <QueryTemplates onSelect={handleSidebarSelect} connectionId={connectionId || undefined} />
              </TabsContent>
              <TabsContent value="saved" className="flex-1 m-0 overflow-hidden">
                <SnippetManager
                  queries={savedQueries ?? []}
                  onInsertAtCursor={handleInsertAtCursor}
                  onOpenInTab={handleLoadSavedQuery}
                  includeShared={includeShared}
                  onIncludeSharedChange={setIncludeShared}
                />
              </TabsContent>
              <TabsContent value="git" className="flex-1 m-0 overflow-hidden">
                <GitPanel
                  onOpenInTab={handleLoadSavedQuery}
                  currentSql={sql}
                  currentTabTitle={activeTab.title}
                />
              </TabsContent>
              <TabsContent value="seedpacks" className="flex-1 m-0 overflow-hidden">
                <SeedPackBrowser onSelect={handleSeedPackSelect} activeConnectorType={activeConnection?.connector_type} />
              </TabsContent>
              <TabsContent value="import" className="flex-1 m-0 overflow-hidden">
                <FileImportPanel />
              </TabsContent>
            </Tabs>
          </ResizablePanel>
          <ResizableHandle withHandle />

          {/* Editor + Results */}
          <ResizablePanel id="editor-area" defaultSize="75%" minSize="40%">
            <div className="flex flex-col h-full">
              {/* Tab bar */}
              <div className="flex items-center border-b border-border bg-muted/30 h-8 px-1 gap-0.5 overflow-x-auto">
                {tabs.map(tab => (
                  <button
                    key={tab.id}
                    className={`flex items-center gap-1 px-2.5 py-1 text-[11px] rounded-t border-b-2 transition-colors whitespace-nowrap max-w-[160px] ${
                      tab.id === activeTabId
                        ? 'border-primary bg-background text-foreground'
                        : 'border-transparent text-muted-foreground hover:text-foreground hover:bg-muted/50'
                    }`}
                    onClick={() => setActiveTabId(tab.id)}
                  >
                    <FileText className="w-3 h-3 flex-shrink-0" />
                    <span className="truncate">{tab.title}</span>
                    {tabs.length > 1 && (
                      <button
                        className="ml-1 p-0.5 rounded hover:bg-muted flex-shrink-0"
                        onClick={e => { e.stopPropagation(); closeTab(tab.id) }}
                      >
                        <X className="w-2.5 h-2.5" />
                      </button>
                    )}
                  </button>
                ))}
                <Tooltip>
                  <TooltipTrigger asChild>
                    <button
                      className="flex items-center justify-center w-6 h-6 rounded hover:bg-muted text-muted-foreground flex-shrink-0"
                      onClick={() => addTab()}
                    >
                      <Plus className="w-3 h-3" />
                    </button>
                  </TooltipTrigger>
                  <TooltipContent>New Tab (Ctrl+T)</TooltipContent>
                </Tooltip>
              </div>

              {/* Editor + Results split */}
              <ResizablePanelGroup orientation="vertical" className="flex-1">
                {/* SQL Editor with context menu */}
                <ResizablePanel id="editor" defaultSize="40%" minSize="15%">
                  <ContextMenu>
                    <ContextMenuTrigger
                      className="h-full block"
                      onDragOver={e => { e.preventDefault(); e.dataTransfer.dropEffect = 'copy' }}
                      onDrop={e => {
                        e.preventDefault()
                        const text = e.dataTransfer.getData('text/plain')
                        if (text && editorRef.current) {
                          const editor = editorRef.current
                          const pos = editor.getPosition()
                          if (pos) {
                            editor.executeEdits('drag-drop', [{
                              range: { startLineNumber: pos.lineNumber, startColumn: pos.column, endLineNumber: pos.lineNumber, endColumn: pos.column },
                              text,
                            }])
                            editor.focus()
                          }
                        }
                      }}
                    >
                      <Editor
                        defaultLanguage="sql"
                        theme={theme === 'light' ? 'vs' : 'vs-dark'}
                        value={sql}
                        onChange={v => setSql(v ?? '')}
                        onMount={handleEditorMount}
                        options={{
                          minimap: { enabled: true, scale: 1, maxColumn: 80 },
                          fontSize: 13,
                          lineNumbers: 'on',
                          scrollBeyondLastLine: false,
                          wordWrap: 'on',
                          automaticLayout: true,
                          padding: { top: 8, bottom: 8 },
                          suggestOnTriggerCharacters: true,
                          tabSize: 2,
                        }}
                        loading={
                          <div className="flex items-center justify-center h-full text-muted-foreground text-sm gap-2">
                            <Loader2 className="w-4 h-4 animate-spin" />
                            Loading editor...
                          </div>
                        }
                      />
                    </ContextMenuTrigger>
                    <ContextMenuContent className="w-56">
                      <ContextMenuItem onClick={handleExecute} disabled={isBlocked || isRunning || !connectionId}>
                        <Play className="w-3.5 h-3.5 mr-2" />
                        Execute
                        <ContextMenuShortcut>Ctrl+Enter</ContextMenuShortcut>
                      </ContextMenuItem>
                      <ContextMenuSeparator />
                      <ContextMenuItem onClick={handleQuickDescribe}>
                        <Table2 className="w-3.5 h-3.5 mr-2" />
                        Quick Describe
                        <ContextMenuShortcut>Ctrl+D</ContextMenuShortcut>
                      </ContextMenuItem>
                      <ContextMenuItem onClick={handleFormat}>
                        <AlignLeft className="w-3.5 h-3.5 mr-2" />
                        Format SQL
                        <ContextMenuShortcut>Ctrl+Shift+F</ContextMenuShortcut>
                      </ContextMenuItem>
                      <ContextMenuSeparator />
                      <ContextMenuItem onClick={handleSaveQuery}>
                        <Save className="w-3.5 h-3.5 mr-2" />
                        Save Query
                        <ContextMenuShortcut>Ctrl+S</ContextMenuShortcut>
                      </ContextMenuItem>
                      <ContextMenuItem onClick={handleSaveSqlFile}>
                        <Download className="w-3.5 h-3.5 mr-2" />
                        Save as .sql file
                        <ContextMenuShortcut>Ctrl+Shift+S</ContextMenuShortcut>
                      </ContextMenuItem>
                      <ContextMenuItem onClick={() => sqlFileInputRef.current?.click()}>
                        <FolderOpen className="w-3.5 h-3.5 mr-2" />
                        Open .sql file
                        <ContextMenuShortcut>Ctrl+O</ContextMenuShortcut>
                      </ContextMenuItem>
                      <ContextMenuItem onClick={handleOpenGitCommit} disabled={!sql.trim()}>
                        <GitBranch className="w-3.5 h-3.5 mr-2" />
                        Commit to Git
                      </ContextMenuItem>
                      <ContextMenuSeparator />
                      <ContextMenuItem onClick={() => addTab()}>
                        <Plus className="w-3.5 h-3.5 mr-2" />
                        New Tab
                        <ContextMenuShortcut>Ctrl+T</ContextMenuShortcut>
                      </ContextMenuItem>
                      <ContextMenuItem onClick={toggleResults}>
                        {resultsPanelOpen ? <PanelBottomClose className="w-3.5 h-3.5 mr-2" /> : <PanelBottomOpen className="w-3.5 h-3.5 mr-2" />}
                        Toggle Results Panel
                        <ContextMenuShortcut>F8</ContextMenuShortcut>
                      </ContextMenuItem>
                    </ContextMenuContent>
                  </ContextMenu>
                </ResizablePanel>

                <ResizableHandle withHandle vertical />
                <ResizablePanel
                  panelRef={resultsPanelRef}
                  id="results"
                  collapsible
                  collapsedSize="0%"
                  defaultSize="60%"
                  minSize="20%"
                  onResize={(size) => setResultsPanelOpen(size.asPercentage > 0)}
                >
                  <div className="h-full flex flex-col">
                    {/* Results sub-tabs: Data | Messages */}
                    <div className="flex items-center border-b border-border bg-muted/30 h-7 px-1 gap-0.5" role="tablist" aria-label="Results view">
                      <button
                        role="tab"
                        aria-selected={resultsTab === 'data'}
                        className={`px-2.5 py-0.5 text-[11px] rounded-t border-b-2 transition-colors ${
                          resultsTab === 'data'
                            ? 'border-primary bg-background text-foreground'
                            : 'border-transparent text-muted-foreground hover:text-foreground hover:bg-muted/50'
                        }`}
                        onClick={() => setResultsTab('data')}
                      >
                        Data
                      </button>
                      <button
                        role="tab"
                        aria-selected={resultsTab === 'messages'}
                        className={`px-2.5 py-0.5 text-[11px] rounded-t border-b-2 transition-colors flex items-center gap-1 ${
                          resultsTab === 'messages'
                            ? 'border-primary bg-background text-foreground'
                            : 'border-transparent text-muted-foreground hover:text-foreground hover:bg-muted/50'
                        }`}
                        onClick={() => setResultsTab('messages')}
                      >
                        Messages
                        {messages.length > 0 && (
                          <Badge variant="secondary" className="text-[9px] px-1 py-0 h-3.5 min-w-[16px] justify-center">
                            {messages.length}
                          </Badge>
                        )}
                      </button>
                      {resultsTab === 'messages' && messages.length > 0 && (
                        <button
                          className="ml-auto mr-1 p-0.5 rounded hover:bg-muted text-muted-foreground"
                          onClick={() => setMessages([])}
                          title="Clear messages"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
                      )}
                    </div>

                    {/* Tab content */}
                    {resultsTab === 'data' ? (
                      result ? (
                        <div className="flex-1 p-2 overflow-hidden">
                          {result.status === 'failed' ? (
                            <div className="flex flex-col items-center justify-center h-full gap-2 text-destructive">
                              <AlertTriangle className="w-8 h-8" />
                              <p className="text-sm font-medium">Query Error</p>
                              <p className="text-xs text-muted-foreground max-w-lg text-center">{result.error_message}</p>
                            </div>
                          ) : (
                            <OracleDataGrid rows={gridRows} columns={gridColumns} totalRows={result.row_count ?? gridRows.length} theme={theme} />
                          )}
                        </div>
                      ) : (
                        <div className="flex-1 flex flex-col items-center justify-center gap-4 text-muted-foreground px-8">
                          <Pickaxe className="w-12 h-12 opacity-20" />
                          <div className="text-center max-w-md">
                            <p className="text-sm font-medium text-foreground/80 mb-1">Query, Access, Analyze Oracle SaaS Data</p>
                            <p className="text-xs leading-relaxed opacity-70">
                              Browse tables or pick a template from the sidebar, or write your own SQL.
                            </p>
                          </div>
                        </div>
                      )
                    ) : (
                      <MessagesPanel messages={messages} />
                    )}
                  </div>
                </ResizablePanel>
              </ResizablePanelGroup>
            </div>
          </ResizablePanel>
        </ResizablePanelGroup>

        {/* ─── Status Bar ───────────────────────────────────────────────── */}
        <div className="flex items-center gap-3 px-1 text-[11px] text-muted-foreground" role="status" aria-label="Query status">
          {result && result.status !== 'failed' && (
            <>
              <span><span className="font-medium text-foreground">{(result.row_count ?? 0).toLocaleString()}</span> rows</span>
              <span className="text-border">|</span>
              <span><span className="font-medium text-foreground">{(result.duration_ms ?? 0).toLocaleString()}</span>ms</span>
              {result.truncated && (
                <>
                  <span className="text-border">|</span>
                  <Badge variant="outline" className="text-[9px] text-amber-500 border-amber-500/30">TRUNCATED at {maxRows != null ? maxRows.toLocaleString() : 'limit'}</Badge>
                </>
              )}
            </>
          )}
          {activeConnection && (
            <>
              {result && result.status !== 'failed' && <span className="text-border">|</span>}
              <span>{activeConnection.name}</span>
              <Badge variant="outline" className="text-[9px] px-1 py-0">
                {CONNECTOR_TYPE_LABELS[activeConnection.connector_type] ?? activeConnection.connector_type ?? 'Oracle Fusion'}
              </Badge>
              <Badge variant="outline" className="text-[9px] px-1 py-0">{activeConnection.auth_type}</Badge>
              {activeConnection.bip_setup_status && activeConnection.bip_setup_status !== 'pending' && (!activeConnection.connector_type || activeConnection.connector_type === 'ORACLE_FUSION') && (
                <Badge
                  variant="outline"
                  className={`text-[9px] px-1 py-0 ${
                    activeConnection.bip_setup_status === 'available' ? 'text-emerald-500 border-emerald-500/30'
                    : activeConnection.bip_setup_status === 'setup_failed' ? 'text-destructive border-destructive/30'
                    : 'text-muted-foreground'
                  }`}
                >
                  BIP: {activeConnection.bip_setup_status}
                </Badge>
              )}
            </>
          )}
          <div className="flex-1" />
          {/* Validation error count */}
          {validationErrorCount > 0 && (
            <span className="flex items-center gap-1 text-destructive">
              <AlertCircle className="h-3 w-3" />
              {validationErrorCount} {validationErrorCount === 1 ? 'error' : 'errors'}
            </span>
          )}
          {/* Line:Column indicator */}
          <span className="tabular-nums">
            Ln {cursorPosition.line}, Col {cursorPosition.column}
            {selectionLength > 0 && <span className="ml-1">({selectionLength} selected)</span>}
          </span>
          <span className="text-border">|</span>
          <span className="opacity-60"><span style={{ color: '#3b82f6' }}>DF</span><span style={{ color: '#D4A574' }}>Miner</span> v0.1</span>
        </div>

        {/* ─── Dialogs ──────────────────────────────────────────────────── */}
        <ConnectionDialog
          open={connectionDialogOpen}
          onOpenChange={setConnectionDialogOpen}
          connectionId={editingConnectionId}
          onCreated={(id) => setConnectionId(id)}
        />
        <QueryHistorySheet
          open={historyOpen}
          onOpenChange={setHistoryOpen}
          connectionId={connectionId}
          onSelect={handleHistorySelect}
        />
        <AdminPanel
          open={adminPanelOpen}
          onOpenChange={setAdminPanelOpen}
          connections={connections ?? []}
        />
        <PGPKeyManager
          open={pgpKeyManagerOpen}
          onOpenChange={setPgpKeyManagerOpen}
        />
        <AIQueryHistoryPanel
          open={aiQueryHistoryOpen}
          onOpenChange={setAiQueryHistoryOpen}
          connectionId={connectionId}
          onSelectSQL={(sql) => {
            const newTab = createTab('From AI History', sql)
            setTabs(prev => [...prev, newTab])
            setActiveTabId(newTab.id)
          }}
        />

        {/* Save Query Dialog */}
        <Dialog open={saveDialogOpen} onOpenChange={setSaveDialogOpen}>
          <DialogContent className="sm:max-w-[400px]">
            <DialogHeader>
              <DialogTitle>Save Query</DialogTitle>
            </DialogHeader>
            <div className="space-y-3 py-2">
              <div className="space-y-1.5">
                <Label htmlFor="save-name" className="text-xs">Query Name</Label>
                <Input
                  id="save-name"
                  value={saveName}
                  onChange={e => setSaveName(e.target.value)}
                  placeholder="My Query"
                  className="h-8 text-xs"
                  onKeyDown={e => { if (e.key === 'Enter') handleSaveConfirm() }}
                  autoFocus
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div className="space-y-1.5">
                  <Label htmlFor="save-folder" className="text-xs flex items-center gap-1">
                    <FolderOpen className="w-3 h-3" />
                    Folder
                  </Label>
                  <Input
                    id="save-folder"
                    value={saveFolder}
                    onChange={e => setSaveFolder(e.target.value)}
                    placeholder="Unfiled"
                    className="h-8 text-xs"
                    list="save-folder-options"
                  />
                  <datalist id="save-folder-options">
                    {existingSaveFolders.map(f => <option key={f} value={f} />)}
                  </datalist>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="save-desc" className="text-xs">Description</Label>
                  <Input
                    id="save-desc"
                    value={saveDescription}
                    onChange={e => setSaveDescription(e.target.value)}
                    placeholder="Optional"
                    className="h-8 text-xs"
                  />
                </div>
              </div>
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="save-shared" className="text-xs flex items-center gap-1.5">
                    <Users className="w-3 h-3" />
                    Share with team
                  </Label>
                  <p className="text-[10px] text-muted-foreground">Visible to all DFMiner users</p>
                </div>
                <Switch id="save-shared" checked={saveShared} onCheckedChange={setSaveShared} />
              </div>
              <div className="rounded-lg bg-muted/50 p-2">
                <p className="text-[10px] text-muted-foreground font-mono line-clamp-3">{sql}</p>
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => setSaveDialogOpen(false)}>Cancel</Button>
              <Button size="sm" className="h-8 text-xs gap-1.5" onClick={handleSaveConfirm} disabled={!saveName.trim() || saveMutation.isPending}>
                {saveMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Save className="w-3 h-3" />}
                Save
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Save as Reference Table Dialog */}
        <Dialog open={refTableOpen} onOpenChange={setRefTableOpen}>
          <DialogContent className="sm:max-w-[460px]">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <TableProperties className="w-4 h-4" />
                Save as Reference Table
              </DialogTitle>
            </DialogHeader>
            <div className="space-y-3 py-2">
              <div className="space-y-1.5">
                <Label htmlFor="ref-table-name" className="text-xs">Table Name <span className="text-destructive">*</span></Label>
                <div className="flex items-center gap-1.5">
                  <span className="text-xs text-muted-foreground whitespace-nowrap">ref_dfm_</span>
                  <Input
                    id="ref-table-name"
                    value={refTableName}
                    onChange={e => setRefTableName(e.target.value.replace(/[^a-zA-Z0-9_]/g, '_').toLowerCase())}
                    placeholder="suppliers_active"
                    className="h-8 text-xs"
                    maxLength={40}
                  />
                </div>
                <p className="text-[10px] text-muted-foreground">Lowercase, underscores only. Will be created in Client Data DB.</p>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="ref-display" className="text-xs">Display Name</Label>
                <Input
                  id="ref-display"
                  value={refDisplayName}
                  onChange={e => setRefDisplayName(e.target.value)}
                  placeholder="Active Suppliers"
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="ref-desc" className="text-xs">Description</Label>
                <Textarea
                  id="ref-desc"
                  value={refDescription}
                  onChange={e => setRefDescription(e.target.value)}
                  placeholder="What is this reference data for?"
                  className="text-xs min-h-[50px] resize-none"
                  rows={2}
                />
              </div>
              {/* Global toggle */}
              <div className="flex items-center justify-between rounded-md border p-2.5">
                <div className="flex items-center gap-2">
                  <Globe className="w-4 h-4 text-muted-foreground" />
                  <div>
                    <p className="text-xs font-medium">Global (cross-project)</p>
                    <p className="text-[10px] text-muted-foreground">Available to all projects</p>
                  </div>
                </div>
                <Switch checked={refIsGlobal} onCheckedChange={setRefIsGlobal} />
              </div>
              {!refIsGlobal && (
                <div className="space-y-1.5">
                  <Label htmlFor="ref-project" className="text-xs">Project <span className="text-destructive">*</span></Label>
                  {projectsError ? (
                    <p className="text-xs text-destructive">Failed to load projects</p>
                  ) : projectsLoading ? (
                    <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                      <Loader2 className="w-3 h-3 animate-spin" /> Loading projects...
                    </p>
                  ) : !dasmProjects?.length ? (
                    <p className="text-xs text-muted-foreground">No active projects found. Create a project in DASM first.</p>
                  ) : (
                    <Select value={refProjectId} onValueChange={setRefProjectId}>
                      <SelectTrigger className="h-8 text-xs" id="ref-project">
                        <SelectValue placeholder="Select a project" />
                      </SelectTrigger>
                      <SelectContent>
                        {dasmProjects.map((p: DASMProjectSummary) => (
                          <SelectItem key={p.id} value={p.id}>
                            <span className="flex items-center gap-2">
                              <FolderOpen className="w-3 h-3" />
                              {p.project_code} — {p.project_name}
                            </span>
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                </div>
              )}
              {result && (
                <div className="rounded-lg bg-muted/50 p-2 text-[11px] space-y-0.5">
                  <p className="text-muted-foreground">
                    <span className="font-medium text-foreground">{(result.row_count ?? 0).toLocaleString()}</span> rows,{' '}
                    <span className="font-medium text-foreground">{(result.column_names?.length ?? 0)}</span> columns
                  </p>
                  <p className="text-muted-foreground font-mono line-clamp-1 text-[10px]">{sql.replace(/\s+/g, ' ').trim()}</p>
                </div>
              )}
            </div>
            <DialogFooter>
              <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => setRefTableOpen(false)}>Cancel</Button>
              <Button
                size="sm"
                className="h-8 text-xs gap-1.5"
                onClick={handleRefTableConfirm}
                disabled={!refTableName.trim() || (!refIsGlobal && !refProjectId) || refTableMutation.isPending}
              >
                {refTableMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <TableProperties className="w-3 h-3" />}
                {refTableMutation.isPending ? 'Creating...' : 'Create Table'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Send to File Storage Dialog */}
        <Dialog open={sendToDasmOpen} onOpenChange={setSendToDasmOpen}>
          <DialogContent className="sm:max-w-[420px]">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <Send className="w-4 h-4" />
                Send to File Storage (DataForge AI)
              </DialogTitle>
            </DialogHeader>
            <div className="space-y-3 py-2">
              <div className="space-y-1.5">
                <Label htmlFor="send-project" className="text-xs">Target Project</Label>
                {projectsError ? (
                  <p className="text-xs text-destructive">Failed to load projects</p>
                ) : projectsLoading ? (
                  <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                    <Loader2 className="w-3 h-3 animate-spin" /> Loading projects...
                  </p>
                ) : !dasmProjects?.length ? (
                  <p className="text-xs text-muted-foreground">No active projects found. Create a project in DASM first.</p>
                ) : (
                  <Select value={sendProjectId} onValueChange={setSendProjectId}>
                    <SelectTrigger className="h-8 text-xs" id="send-project">
                      <SelectValue placeholder="Select a project..." />
                    </SelectTrigger>
                    <SelectContent>
                      {dasmProjects.map((p: DASMProjectSummary) => (
                        <SelectItem key={p.id} value={p.id}>
                          <span className="flex items-center gap-2">
                            <FolderOpen className="w-3 h-3" />
                            {p.project_code} — {p.project_name}
                          </span>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="send-desc" className="text-xs">Description (optional)</Label>
                <Textarea
                  id="send-desc"
                  value={sendDescription}
                  onChange={e => setSendDescription(e.target.value)}
                  placeholder="What is this data for?"
                  className="text-xs min-h-[60px] resize-none"
                  rows={2}
                />
              </div>
              {result && (
                <div className="rounded-lg bg-muted/50 p-2 text-[11px] space-y-0.5">
                  <p className="text-muted-foreground">
                    <span className="font-medium text-foreground">{(result.row_count ?? 0).toLocaleString()}</span> rows,{' '}
                    <span className="font-medium text-foreground">{(result.column_names?.length ?? 0)}</span> columns
                  </p>
                  <p className="text-muted-foreground font-mono line-clamp-1 text-[10px]">{sql.replace(/\s+/g, ' ').trim()}</p>
                </div>
              )}
              {sendResultPath && (
                <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-2 space-y-0.5">
                  <p className="text-[11px] font-medium text-emerald-500 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3 h-3" /> File exported successfully
                  </p>
                  <p className="text-[10px] text-muted-foreground">Storage path:</p>
                  <code className="text-[10px] block font-mono break-all bg-background rounded px-2 py-1 border">{sendResultPath}</code>
                </div>
              )}
            </div>
            <DialogFooter>
              <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => setSendToDasmOpen(false)}>
                {sendResultPath ? 'Close' : 'Cancel'}
              </Button>
              {!sendResultPath && (
                <Button
                  size="sm"
                  className="h-8 text-xs gap-1.5"
                  onClick={handleSendToDasmConfirm}
                  disabled={!sendProjectId || sendToDasmMutation.isPending}
                >
                  {sendToDasmMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Send className="w-3 h-3" />}
                  {sendToDasmMutation.isPending ? 'Exporting...' : 'Export'}
                </Button>
              )}
            </DialogFooter>
          </DialogContent>
        </Dialog>
        {/* Bind Variable Dialog */}
        <BindVariableDialog
          open={bindVarDialogOpen}
          onOpenChange={setBindVarDialogOpen}
          paramNames={pendingBindParams}
          connectionId={connectionId}
          onSubmit={handleBindVarSubmit}
        />

        {/* HDL Export Dialog */}
        <HDLExportDialog
          open={hdlExportOpen}
          onOpenChange={setHdlExportOpen}
          columns={result?.column_names ?? []}
          rows={result?.rows ?? []}
        />

        {/* Git Commit Dialog */}
        <Dialog open={gitCommitOpen} onOpenChange={setGitCommitOpen}>
          <DialogContent className="max-w-sm">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2 text-sm">
                <GitBranch className="w-4 h-4" />
                Commit to Git
              </DialogTitle>
            </DialogHeader>
            <div className="space-y-3 py-1">
              <div className="space-y-1">
                <Label className="text-xs">Filename (.sql auto-appended)</Label>
                <Input
                  value={gitCommitFilename}
                  onChange={e => setGitCommitFilename(e.target.value)}
                  placeholder="my_query"
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">Commit Message (optional)</Label>
                <Input
                  value={gitCommitMessage}
                  onChange={e => setGitCommitMessage(e.target.value)}
                  placeholder="Update query"
                  className="h-8 text-xs"
                  onKeyDown={e => { if (e.key === 'Enter') handleGitCommitConfirm() }}
                />
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" size="sm" onClick={() => setGitCommitOpen(false)}>Cancel</Button>
              <Button
                size="sm"
                onClick={handleGitCommitConfirm}
                disabled={gitCommitMutation.isPending || !gitCommitFilename.trim()}
              >
                {gitCommitMutation.isPending ? <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : <GitBranch className="w-3.5 h-3.5 mr-1.5" />}
                Commit & Push
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Save as Source Table Dialog */}
        <Dialog open={srcTableOpen} onOpenChange={setSrcTableOpen}>
          <DialogContent className="sm:max-w-[460px]">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <Database className="w-4 h-4" />
                Save as Source Table
              </DialogTitle>
            </DialogHeader>
            <div className="space-y-3 py-2">
              <div className="space-y-1.5">
                <Label htmlFor="src-table-name" className="text-xs">Table Name <span className="text-destructive">*</span></Label>
                <div className="flex items-center gap-1.5">
                  <span className="text-xs text-muted-foreground whitespace-nowrap">src_dfm_</span>
                  <Input
                    id="src-table-name"
                    value={srcTableName}
                    onChange={e => setSrcTableName(e.target.value.replace(/[^a-zA-Z0-9_]/g, '_').toLowerCase())}
                    placeholder="suppliers_active"
                    className="h-8 text-xs"
                    maxLength={40}
                  />
                </div>
                <p className="text-[10px] text-muted-foreground">Lowercase, underscores only. Will be created in Client Data DB.</p>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="src-display" className="text-xs">Display Name</Label>
                <Input
                  id="src-display"
                  value={srcDisplayName}
                  onChange={e => setSrcDisplayName(e.target.value)}
                  placeholder="Active Suppliers"
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="src-desc" className="text-xs">Description</Label>
                <Textarea
                  id="src-desc"
                  value={srcDescription}
                  onChange={e => setSrcDescription(e.target.value)}
                  placeholder="What is this source data for?"
                  className="text-xs min-h-[50px] resize-none"
                  rows={2}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="src-project" className="text-xs">Project *</Label>
                {projectsError ? (
                  <p className="text-xs text-destructive">Failed to load projects</p>
                ) : projectsLoading ? (
                  <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                    <Loader2 className="w-3 h-3 animate-spin" /> Loading projects...
                  </p>
                ) : !dasmProjects?.length ? (
                  <p className="text-xs text-muted-foreground">No active projects found. Create a project in DASM first.</p>
                ) : (
                  <Select value={srcProjectId} onValueChange={setSrcProjectId}>
                    <SelectTrigger className="h-8 text-xs" id="src-project">
                      <SelectValue placeholder="Select a project" />
                    </SelectTrigger>
                    <SelectContent>
                      {dasmProjects.map((p: DASMProjectSummary) => (
                        <SelectItem key={p.id} value={p.id}>
                          <span className="flex items-center gap-2">
                            <FolderOpen className="w-3 h-3" />
                            {p.project_code} — {p.project_name}
                          </span>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              </div>
              {result && (
                <div className="rounded-lg bg-muted/50 p-2 text-[11px] space-y-0.5">
                  <p className="text-muted-foreground">
                    <span className="font-medium text-foreground">{(result.row_count ?? 0).toLocaleString()}</span> rows,{' '}
                    <span className="font-medium text-foreground">{(result.column_names?.length ?? 0)}</span> columns
                  </p>
                  <p className="text-muted-foreground font-mono line-clamp-1 text-[10px]">{sql.replace(/\s+/g, ' ').trim()}</p>
                  {activeConnection && (
                    <p className="text-muted-foreground text-[10px]">
                      Source: {activeConnection.name}
                      {activeConnection.connector_type && activeConnection.connector_type !== 'ORACLE_FUSION' && (
                        <Badge variant="outline" className="text-[8px] px-1 py-0 ml-1">{CONNECTOR_TYPE_LABELS[activeConnection.connector_type] ?? activeConnection.connector_type}</Badge>
                      )}
                    </p>
                  )}
                </div>
              )}
            </div>
            <DialogFooter>
              <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => setSrcTableOpen(false)}>Cancel</Button>
              <Button
                size="sm"
                className="h-8 text-xs gap-1.5"
                onClick={handleSrcTableConfirm}
                disabled={!srcTableName.trim() || !srcProjectId || srcTableMutation.isPending}
              >
                {srcTableMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Database className="w-3 h-3" />}
                {srcTableMutation.isPending ? 'Creating...' : 'Create Source Table'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Hidden file input for opening .sql files */}
        <input
          ref={sqlFileInputRef}
          type="file"
          accept=".sql,.txt"
          className="hidden"
          onChange={handleOpenSqlFile}
        />
      </div>
    </TooltipProvider>
  )
}

// ─── Messages Panel ──────────────────────────────────────────────────────

import { ScrollArea } from '@/components/ui/scroll-area'

const LOG_ICONS = {
  info: Info,
  warning: AlertTriangle,
  error: AlertCircle,
  success: CheckCircle2,
} as const

const LOG_COLORS = {
  info: 'text-blue-400',
  warning: 'text-amber-400',
  error: 'text-destructive',
  success: 'text-emerald-400',
} as const

function MessagesPanel({ messages }: { messages: LogEntry[] }) {
  if (!messages.length) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-2 text-muted-foreground">
        <Info className="w-6 h-6 opacity-20" />
        <p className="text-xs">No messages yet</p>
        <p className="text-[10px] opacity-60">Query execution logs will appear here</p>
      </div>
    )
  }

  return (
    <ScrollArea className="flex-1">
      <div className="p-2 space-y-0.5 font-mono text-[11px]">
        {messages.map(entry => {
          const Icon = LOG_ICONS[entry.level]
          return (
            <div key={entry.id} className="flex items-start gap-2 px-2 py-1 rounded hover:bg-muted/30">
              <Icon className={`w-3 h-3 mt-0.5 flex-shrink-0 ${LOG_COLORS[entry.level]}`} />
              <span className="text-muted-foreground/60 flex-shrink-0 tabular-nums">
                {entry.timestamp.toLocaleTimeString()}
              </span>
              <span className="text-foreground/90 break-all">{entry.message}</span>
            </div>
          )
        })}
      </div>
    </ScrollArea>
  )
}

