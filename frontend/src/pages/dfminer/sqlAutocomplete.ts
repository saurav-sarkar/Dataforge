// ============================================================================
// DFMiner — Monaco SQL Auto-Complete Provider
// Provides table names, column names, and dialect-aware SQL keywords.
// ============================================================================

import type { languages, editor, IRange } from 'monaco-editor'
import { dfminerSchemaApi } from '@/lib/dfminer-api'
import type { AutocompleteItem } from '@/lib/dfminer-types'
import { getKeywordsForDialect } from './sqlDialectKeywords'

// ─── Detect context from cursor position ────────────────────────────────────

interface SqlContext {
  word: string
  tableContext: string | null
  isTablePosition: boolean
}

function getSqlContext(
  model: editor.ITextModel,
  position: { lineNumber: number; column: number },
): SqlContext {
  const textBefore = model.getValueInRange({
    startLineNumber: 1,
    startColumn: 1,
    endLineNumber: position.lineNumber,
    endColumn: position.column,
  })

  const wordInfo = model.getWordUntilPosition(position)
  const word = wordInfo.word

  const lineText = model.getLineContent(position.lineNumber)
  const beforeCursor = lineText.substring(0, position.column - 1)
  const dotMatch = beforeCursor.match(/(\w+)\.\s*$/)
  const tableContext = dotMatch ? dotMatch[1] : null

  const upperText = textBefore.toUpperCase()
  const lastFrom = Math.max(
    upperText.lastIndexOf('FROM'),
    upperText.lastIndexOf('JOIN'),
  )
  const lastSelect = upperText.lastIndexOf('SELECT')
  const lastWhere = upperText.lastIndexOf('WHERE')
  const isTablePosition = lastFrom > lastSelect && lastFrom > lastWhere

  return { word, tableContext, isTablePosition }
}

// ─── Completion Kind Mapping ────────────────────────────────────────────────

function getCompletionKind(
  kind: string,
  CompletionItemKind: typeof languages.CompletionItemKind,
): languages.CompletionItemKind {
  switch (kind) {
    case 'table': return CompletionItemKind.Class
    case 'view': return CompletionItemKind.Interface
    case 'column': return CompletionItemKind.Field
    case 'keyword': return CompletionItemKind.Keyword
    default: return CompletionItemKind.Text
  }
}

// ─── Provider Factory ───────────────────────────────────────────────────────

/**
 * Creates a Monaco CompletionItemProvider for DFMiner SQL auto-complete.
 * Call this once on editor mount and pass the runtime `monaco` instance.
 */
export function createSqlCompletionProvider(
  getConnectionId: () => string | undefined,
  monaco: typeof import('monaco-editor'),
  getConnectorType?: () => string | undefined,
): languages.CompletionItemProvider {
  // Client-side cache for table suggestions
  let cachedTables: AutocompleteItem[] = []
  let cacheConnectionId = ''
  let cacheTimestamp = 0
  const CACHE_TTL = 5 * 60 * 1000 // 5 min

  async function getTableSuggestions(connectionId: string, prefix: string): Promise<AutocompleteItem[]> {
    const now = Date.now()
    if (
      cacheConnectionId === connectionId &&
      cachedTables.length > 0 &&
      now - cacheTimestamp < CACHE_TTL
    ) {
      if (!prefix) return cachedTables.slice(0, 100)
      const upper = prefix.toUpperCase()
      return cachedTables.filter(t => t.label.startsWith(upper)).slice(0, 100)
    }

    try {
      const resp = await dfminerSchemaApi.autocomplete(connectionId, { q: prefix })
      if (!prefix || prefix.length <= 1) {
        cachedTables = resp.items
        cacheConnectionId = connectionId
        cacheTimestamp = now
      }
      return resp.items
    } catch {
      return []
    }
  }

  async function getColumnSuggestions(connectionId: string, tableName: string, prefix: string): Promise<AutocompleteItem[]> {
    try {
      const resp = await dfminerSchemaApi.autocomplete(connectionId, { q: prefix, table: tableName })
      return resp.items
    } catch {
      return []
    }
  }

  return {
    triggerCharacters: ['.', ' '],

    async provideCompletionItems(
      model: editor.ITextModel,
      position: { lineNumber: number; column: number },
    ): Promise<languages.CompletionList> {
      const connectionId = getConnectionId()
      const ctx = getSqlContext(model, position)
      const wordInfo = model.getWordUntilPosition(position)

      const range: IRange = {
        startLineNumber: position.lineNumber,
        startColumn: wordInfo.startColumn,
        endLineNumber: position.lineNumber,
        endColumn: position.column,
      }

      const suggestions: languages.CompletionItem[] = []

      // 1. Column suggestions (after TABLE_NAME.)
      if (ctx.tableContext && connectionId) {
        const cols = await getColumnSuggestions(connectionId, ctx.tableContext, ctx.word)
        for (const item of cols) {
          suggestions.push({
            label: item.label,
            kind: getCompletionKind(item.kind, monaco.languages.CompletionItemKind),
            detail: item.detail,
            insertText: item.insert_text || item.label,
            range,
            sortText: `0_${item.label}`,
          })
        }
      }

      // 2. Table suggestions (when typing >= 2 chars)
      if (!ctx.tableContext && connectionId && ctx.word.length >= 2) {
        const tables = await getTableSuggestions(connectionId, ctx.word)
        for (const item of tables) {
          suggestions.push({
            label: item.label,
            kind: getCompletionKind(item.kind, monaco.languages.CompletionItemKind),
            detail: item.detail,
            insertText: item.insert_text || item.label,
            range,
            sortText: `1_${item.label}`,
          })
        }
      }

      // 3. SQL keywords (always available, lowest priority — dialect-aware)
      if (ctx.word.length >= 1 && !ctx.tableContext) {
        const upper = ctx.word.toUpperCase()
        const keywords = getKeywordsForDialect(getConnectorType?.())
        for (const kw of keywords) {
          if (kw.startsWith(upper)) {
            suggestions.push({
              label: kw,
              kind: monaco.languages.CompletionItemKind.Keyword,
              detail: 'keyword',
              insertText: kw,
              range,
              sortText: `2_${kw}`,
            })
          }
        }
      }

      return { suggestions }
    },
  }
}
