// ============================================================================
// DFMiner — Live SQL Syntax Validation (Monaco Markers)
// Uses node-sql-parser for client-side validation on non-Oracle dialects.
// Oracle PL/SQL falls back to server-side validation (Phase 7).
// ============================================================================

import { Parser } from 'node-sql-parser'

// Type shims for Monaco — avoids importing the full monaco-editor package
type MonacoEditor = import('monaco-editor').editor.IStandaloneCodeEditor
type MonacoInstance = typeof import('monaco-editor')

export interface ValidationMarker {
  line: number
  column: number
  endLine: number
  endColumn: number
  message: string
  severity: 'error' | 'warning'
}

const MARKER_OWNER = 'dfminer-sql-validator'

// ─── Parser Database Type Mapping ────────────────────────────────────────────

type NodeSqlDbType = 'PostgreSQL' | 'MySQL' | 'TransactSQL' | 'DB2' | null

function getParserDbType(connectorType: string | undefined): NodeSqlDbType {
  switch (connectorType) {
    case 'POSTGRESQL':
      return 'PostgreSQL'
    case 'MYSQL':
      return 'MySQL'
    case 'MSSQL':
      return 'TransactSQL'
    case 'DB2':
      return 'DB2'
    // Oracle PL/SQL — not supported by node-sql-parser
    case 'ORACLE_FUSION':
    case 'ORACLE_DB':
    case 'ORACLE_EBS':
      return null
    default:
      return null
  }
}

// ─── Validate SQL Syntax ─────────────────────────────────────────────────────

export function validateSqlSyntax(
  sql: string,
  connectorType: string | undefined,
): ValidationMarker[] {
  if (!sql.trim()) return []

  const dbType = getParserDbType(connectorType)
  if (!dbType) return [] // Oracle or unknown — skip client-side validation

  const parser = new Parser()
  try {
    parser.astify(sql, { database: dbType })
    return [] // Valid SQL — no errors
  } catch (err: unknown) {
    const marker = parseError(err, sql)
    return marker ? [marker] : []
  }
}

function parseError(err: unknown, sql: string): ValidationMarker | null {
  if (!err || typeof err !== 'object') return null

  const errObj = err as Record<string, unknown>
  const message = String(errObj.message || errObj.name || 'Syntax error')

  // node-sql-parser errors include location info in the message
  // Format: "... at line N, column M" or includes location object
  const location = errObj.location as { start?: { line: number; column: number }; end?: { line: number; column: number } } | undefined

  if (location?.start) {
    return {
      line: location.start.line,
      column: location.start.column + 1,
      endLine: location.end?.line ?? location.start.line,
      endColumn: (location.end?.column ?? location.start.column) + 1,
      message: cleanErrorMessage(message),
      severity: 'error',
    }
  }

  // Fallback: try to parse line/column from message text
  const lineMatch = message.match(/line\s+(\d+)/i)
  const colMatch = message.match(/column\s+(\d+)/i)
  const line = lineMatch ? parseInt(lineMatch[1], 10) : 1
  const column = colMatch ? parseInt(colMatch[1], 10) : 1
  const lineText = sql.split('\n')[line - 1] || ''

  return {
    line,
    column,
    endLine: line,
    endColumn: lineText.length + 1,
    message: cleanErrorMessage(message),
    severity: 'error',
  }
}

function cleanErrorMessage(msg: string): string {
  // Trim the long parser internals, keep user-friendly part
  const idx = msg.indexOf('Syntax error')
  if (idx >= 0) return msg.slice(idx)
  return msg.length > 200 ? msg.slice(0, 200) + '...' : msg
}

// ─── Monaco Integration ──────────────────────────────────────────────────────

/**
 * Sets up live SQL validation on content change.
 * Returns a cleanup function that disposes the listener and clears markers.
 */
export function setupLiveValidation(
  editor: MonacoEditor,
  monaco: MonacoInstance,
  getConnectorType: () => string | undefined,
  debounceMs = 500,
): () => void {
  let timer: ReturnType<typeof setTimeout> | null = null

  function runValidation() {
    const model = editor.getModel()
    if (!model) return

    const sql = model.getValue()
    const connectorType = getConnectorType()
    const markers = validateSqlSyntax(sql, connectorType)

    monaco.editor.setModelMarkers(model, MARKER_OWNER, markers.map(m => ({
      startLineNumber: m.line,
      startColumn: m.column,
      endLineNumber: m.endLine,
      endColumn: m.endColumn,
      message: m.message,
      severity: m.severity === 'error'
        ? monaco.MarkerSeverity.Error
        : monaco.MarkerSeverity.Warning,
    })))
  }

  const disposable = editor.onDidChangeModelContent(() => {
    if (timer) clearTimeout(timer)
    timer = setTimeout(runValidation, debounceMs)
  })

  // Run initial validation
  runValidation()

  return () => {
    if (timer) clearTimeout(timer)
    disposable.dispose()
    const model = editor.getModel()
    if (model) monaco.editor.setModelMarkers(model, MARKER_OWNER, [])
  }
}

/**
 * Get the current error count from Monaco markers for the status bar.
 */
export function getValidationErrorCount(
  editor: MonacoEditor,
  monaco: MonacoInstance,
): number {
  const model = editor.getModel()
  if (!model) return 0
  const markers = monaco.editor.getModelMarkers({ owner: MARKER_OWNER, resource: model.uri })
  return markers.length
}
