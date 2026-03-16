/**
 * JsonTreeViewer — Postman-style collapsible JSON viewer
 * ─────────────────────────────────────────────────────────────────────────────
 * Features: expand/collapse, type-colored values, search highlight,
 * copy-to-clipboard, expand all / collapse all.
 */

import { useState, useCallback, useMemo } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip'
import {
  ChevronRight, ChevronDown, Copy, Check,
  ChevronsUpDown, Search,
} from 'lucide-react'
import { toast } from 'sonner'

// ─── Props ───────────────────────────────────────────────────────────────────

interface JsonTreeViewerProps {
  data: unknown
  maxHeight?: string
  defaultExpanded?: boolean
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function getType(value: unknown): string {
  if (value === null) return 'null'
  if (Array.isArray(value)) return 'array'
  return typeof value
}

function getSummary(value: unknown): string {
  if (Array.isArray(value)) return `Array(${value.length})`
  if (value !== null && typeof value === 'object') return `{${Object.keys(value).length} keys}`
  return ''
}

function matchesSearch(key: string, value: unknown, term: string): boolean {
  if (!term) return false
  const lower = term.toLowerCase()
  if (key.toLowerCase().includes(lower)) return true
  if (value !== null && typeof value !== 'object') {
    return String(value).toLowerCase().includes(lower)
  }
  return false
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function JsonTreeViewer({ data, maxHeight = '600px', defaultExpanded = false }: JsonTreeViewerProps) {
  const [search, setSearch] = useState('')
  const [expandAll, setExpandAll] = useState(defaultExpanded)
  const [expandAllToggle, setExpandAllToggle] = useState(0)
  const [copied, setCopied] = useState(false)

  const handleCopyAll = useCallback(() => {
    try {
      navigator.clipboard.writeText(JSON.stringify(data, null, 2))
      setCopied(true)
      toast.success('Copied to clipboard')
      setTimeout(() => setCopied(false), 2000)
    } catch {
      toast.error('Failed to copy')
    }
  }, [data])

  const handleToggleAll = useCallback(() => {
    setExpandAll(prev => !prev)
    setExpandAllToggle(prev => prev + 1)
  }, [])

  if (data === undefined || data === null) {
    return (
      <div className="text-xs text-muted-foreground italic p-4">No data available</div>
    )
  }

  return (
    <div className="space-y-2">
      {/* Toolbar */}
      <div className="flex items-center gap-2">
        <div className="relative flex-1">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search keys or values..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="h-7 text-xs pl-8"
          />
        </div>
        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="outline" size="sm" className="h-7 w-7 p-0" onClick={handleToggleAll}>
                <ChevronsUpDown className="w-3.5 h-3.5" />
              </Button>
            </TooltipTrigger>
            <TooltipContent><p className="text-xs">{expandAll ? 'Collapse All' : 'Expand All'}</p></TooltipContent>
          </Tooltip>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="outline" size="sm" className="h-7 w-7 p-0" onClick={handleCopyAll}>
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              </Button>
            </TooltipTrigger>
            <TooltipContent><p className="text-xs">Copy JSON</p></TooltipContent>
          </Tooltip>
        </TooltipProvider>
      </div>

      {/* Tree */}
      <ScrollArea style={{ maxHeight }} className="rounded-md border border-border bg-muted/20 p-3">
        <div className="font-mono text-xs leading-relaxed">
          <TreeNode
            keyName={null}
            value={data}
            depth={0}
            search={search}
            expandAll={expandAll}
            expandAllToggle={expandAllToggle}
          />
        </div>
      </ScrollArea>
    </div>
  )
}

// ─── TreeNode (recursive) ────────────────────────────────────────────────────

interface TreeNodeProps {
  keyName: string | null
  value: unknown
  depth: number
  search: string
  expandAll: boolean
  expandAllToggle: number
  isLast?: boolean
}

function TreeNode({ keyName, value, depth, search, expandAll, expandAllToggle, isLast = true }: TreeNodeProps) {
  const type = getType(value)
  const isExpandable = type === 'object' || type === 'array'

  const [expanded, setExpanded] = useState(expandAll || depth < 1)

  // Sync with expandAll toggle
  useMemo(() => {
    setExpanded(expandAll)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [expandAllToggle])

  const highlighted = keyName !== null && matchesSearch(keyName, value, search)

  if (!isExpandable) {
    return (
      <div className={`flex items-start gap-1 py-px ${highlighted ? 'bg-yellow-500/15 rounded' : ''}`}>
        {keyName !== null && (
          <span className="text-foreground shrink-0">"{keyName}"<span className="text-muted-foreground">: </span></span>
        )}
        <ValueDisplay value={value} search={search} />
        {!isLast && <span className="text-muted-foreground">,</span>}
      </div>
    )
  }

  const entries = type === 'array'
    ? (value as unknown[]).map((v, i) => [String(i), v] as const)
    : Object.entries(value as Record<string, unknown>)

  const openBracket = type === 'array' ? '[' : '{'
  const closeBracket = type === 'array' ? ']' : '}'

  return (
    <div>
      <div
        className={`flex items-center gap-1 py-px cursor-pointer hover:bg-muted/40 rounded -ml-1 pl-1 ${highlighted ? 'bg-yellow-500/15' : ''}`}
        onClick={() => setExpanded(!expanded)}
      >
        {expanded
          ? <ChevronDown className="w-3 h-3 text-muted-foreground shrink-0" />
          : <ChevronRight className="w-3 h-3 text-muted-foreground shrink-0" />}
        {keyName !== null && (
          <span className="text-foreground shrink-0">"{keyName}"<span className="text-muted-foreground">: </span></span>
        )}
        <span className="text-muted-foreground">{openBracket}</span>
        {!expanded && (
          <>
            <span className="text-muted-foreground/60 text-[10px] ml-1">{getSummary(value)}</span>
            <span className="text-muted-foreground">{closeBracket}</span>
            {!isLast && <span className="text-muted-foreground">,</span>}
          </>
        )}
      </div>
      {expanded && (
        <>
          <div className="ml-4 border-l border-border/40 pl-2">
            {entries.map(([k, v], i) => (
              <TreeNode
                key={k}
                keyName={type === 'array' ? null : k}
                value={v}
                depth={depth + 1}
                search={search}
                expandAll={expandAll}
                expandAllToggle={expandAllToggle}
                isLast={i === entries.length - 1}
              />
            ))}
          </div>
          <div className="flex items-center gap-1 py-px">
            <span className="text-muted-foreground">{closeBracket}</span>
            {!isLast && <span className="text-muted-foreground">,</span>}
          </div>
        </>
      )}
    </div>
  )
}

// ─── Value Display ───────────────────────────────────────────────────────────

function ValueDisplay({ value, search }: { value: unknown; search: string }) {
  const type = getType(value)

  let colorClass = 'text-foreground'
  let display = ''

  switch (type) {
    case 'string':
      colorClass = 'text-emerald-400'
      display = `"${value as string}"`
      break
    case 'number':
      colorClass = 'text-blue-400'
      display = String(value)
      break
    case 'boolean':
      colorClass = 'text-orange-400'
      display = String(value)
      break
    case 'null':
      colorClass = 'text-muted-foreground italic'
      display = 'null'
      break
    default:
      display = String(value)
  }

  const isHighlighted = search && display.toLowerCase().includes(search.toLowerCase())

  return (
    <span className={`${colorClass} break-all ${isHighlighted ? 'bg-yellow-500/20 rounded px-0.5' : ''}`}>
      {display}
    </span>
  )
}
