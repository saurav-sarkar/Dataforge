// ═══════════════════════════════════════════════════════════
// DataForgeAI — Command Palette (Global Search)
// VS Code-style dropdown anchored below the search bar
// Opens via Ctrl+K / ⌘K or clicking/focusing the search bar
// ═══════════════════════════════════════════════════════════

import { useState, useEffect, useCallback, useRef } from 'react'
import { useApp } from '../App'
import {
  LayoutDashboard, FolderKanban, Upload, BarChart3, Sparkles, Layers,
  GitBranch, Columns3, Workflow, Globe, Truck, AlertTriangle, Stamp,
  Scale, ClipboardList, Brain, FileText, Target, Users, Building2,
  BookOpen, Settings, Plus, UserPlus, Sun, Shield, Database,
  Search, Loader2, ArrowRight, Hash, HardDrive, Zap, Lock,
  FileUp, Cpu, MapPin, Bell, Activity,
} from 'lucide-react'

// ─── Icon Map ─────────────────────────────────────────────
const ICON_MAP: Record<string, React.ElementType> = {
  LayoutDashboard, FolderKanban, Upload, BarChart3, Sparkles, Layers,
  GitBranch, Columns3, Workflow, Globe, Truck, AlertTriangle, Stamp,
  Scale, ClipboardList, Brain, FileText, Target, Users, Building2,
  BookOpen, Settings, Plus, UserPlus, Sun, Shield, Database, Hash,
  HardDrive, Zap, Lock, FileUp, Cpu, MapPin, Bell, Activity,
}

function getIcon(name?: string | null) {
  if (!name) return FileText
  return ICON_MAP[name] || FileText
}

// ─── Types ────────────────────────────────────────────────
interface SearchItem {
  id: string
  category: string
  title: string
  subtitle?: string | null
  icon?: string | null
  page?: string | null
  keywords?: string[]
}

// ─── Static Index ─────────────────────────────────────────
const STATIC_INDEX: SearchItem[] = [
  // Overview
  { id: 'dashboard',  category: 'page', title: 'Dashboard',         subtitle: 'Overview · Metrics & activity',                icon: 'LayoutDashboard', page: 'dashboard',  keywords: ['home', 'overview', 'stats', 'metrics'] },
  // Data Pipeline
  { id: 'projects',   category: 'page', title: 'Projects & Waves',  subtitle: 'Projects · Manage projects & waves',           icon: 'FolderKanban',    page: 'projects',   keywords: ['project', 'wave', 'pipeline', 'batch'] },
  { id: 'files',      category: 'page', title: 'File Management',   subtitle: 'Data Pipeline · Upload & manage files',        icon: 'Upload',          page: 'files',      keywords: ['upload', 'csv', 'xlsx', 'import', 'file'] },
  { id: 'profiling',  category: 'page', title: 'Data Profiling',    subtitle: 'Data Pipeline · Column analysis',              icon: 'BarChart3',       page: 'profiling',  keywords: ['profile', 'column', 'analysis', 'statistics'] },
  { id: 'cleaning',   category: 'page', title: 'Cleansing & Rules', subtitle: 'Data Pipeline · Clean & transform data',       icon: 'Sparkles',        page: 'cleaning',   keywords: ['clean', 'cleanse', 'rule', 'transform', 'standardize'] },
  { id: 'enrichment', category: 'page', title: 'Enrichment',        subtitle: 'Data Pipeline · Address validation',           icon: 'Layers',          page: 'enrichment', keywords: ['address', 'enrich', 'validate', 'geocode', 'osm'] },
  { id: 'dedup',      category: 'page', title: 'Deduplication',     subtitle: 'Data Pipeline · Find & merge duplicates',      icon: 'GitBranch',       page: 'dedup',      keywords: ['duplicate', 'merge', 'match', 'fuzzy'] },
  { id: 'transforms', category: 'page', title: 'Transformations',   subtitle: 'Data Pipeline · Data transformations',         icon: 'Workflow',        page: 'transformations', keywords: ['transform', 'convert', 'expression'] },
  // Load Orchestration
  { id: 'mapping',    category: 'page', title: 'Schema Mapping',    subtitle: 'Load Orchestration · Field mapping',           icon: 'Columns3',        page: 'mapping',    keywords: ['map', 'schema', 'field', 'source', 'load', 'target'] },
  { id: 'oracle',     category: 'page', title: 'Oracle Fusion',     subtitle: 'Load Orchestration · ERP integration & API',   icon: 'Globe',           page: 'oracle',     keywords: ['oracle', 'fusion', 'erp', 'fscm', 'hcm', 'api', 'rest'] },
  { id: 'loading',    category: 'page', title: 'Load Orchestration', subtitle: 'Load Orchestration · FBDI loads & batches',   icon: 'Truck',           page: 'loading',    keywords: ['load', 'fbdi', 'batch', 'orchestrate', 'execute'] },
  // Governance
  { id: 'governance', category: 'page', title: 'DFNexus', subtitle: 'Issues, Tasks & Decisions · Track issues & decisions', icon: 'AlertTriangle',   page: 'governance', keywords: ['issue', 'decision', 'governance', 'jira', 'ticket', 'dfnexus'] },
  { id: 'signoffs',   category: 'page', title: 'Sign-offs',         subtitle: 'Governance · Stage approvals',                 icon: 'Stamp',           page: 'signoffs',   keywords: ['sign-off', 'approve', 'approval', 'signoff'] },
  { id: 'reconcile',  category: 'page', title: 'Reconciliation',    subtitle: 'Governance · Data reconciliation',             icon: 'Scale',           page: 'reconciliation', keywords: ['reconcile', 'compare', 'discrepancy'] },
  { id: 'audit',      category: 'page', title: 'Audit Trail',       subtitle: 'Governance · Activity log',                    icon: 'ClipboardList',   page: 'audit',      keywords: ['audit', 'log', 'history', 'trail', 'activity'] },
  // Intelligence
  { id: 'ai',         category: 'page', title: 'AI Assistant',      subtitle: 'Intelligence · Ask AI for help',               icon: 'Brain',           page: 'ai',         keywords: ['ai', 'assistant', 'suggest', 'intelligent', 'gateway'] },
  { id: 'reports',    category: 'page', title: 'Reports & Analytics', subtitle: 'Intelligence · Generate reports',             icon: 'FileText',        page: 'reports',    keywords: ['report', 'analytics', 'export', 'pdf', 'chart'] },
  { id: 'quality',    category: 'page', title: 'Quality Scores',    subtitle: 'Intelligence · Data quality metrics',          icon: 'Target',          page: 'quality',    keywords: ['quality', 'score', 'dq', 'metric'] },
  // Administration
  { id: 'users',      category: 'page', title: 'Users & Roles',     subtitle: 'Administration · Manage users & permissions',  icon: 'Users',           page: 'users',      keywords: ['user', 'role', 'permission', 'admin', 'rbac'] },
  { id: 'orgs',       category: 'page', title: 'Organizations',     subtitle: 'Administration · Operating companies',         icon: 'Building2',       page: 'organizations', keywords: ['org', 'organization', 'company', 'opco'] },
  { id: 'rulesadmin', category: 'page', title: 'Rules Catalog',     subtitle: 'Administration · Rule definitions',            icon: 'BookOpen',        page: 'rulesadmin', keywords: ['rule', 'catalog', 'template', 'definition'] },
  { id: 'ai-gateway', category: 'page', title: 'AI Gateway Settings', subtitle: 'Administration · AI providers & governance',   icon: 'Cpu',             page: 'ai-gateway', keywords: ['ai', 'gateway', 'provider', 'virtual key', 'budget', 'rate limit', 'model', 'pricing'] },
  { id: 'settings',   category: 'page', title: 'Settings',          subtitle: 'Administration · System settings',             icon: 'Settings',        page: 'settings',   keywords: ['setting', 'config', 'configuration', 'preference', 'system'] },
  // Settings Sub-Pages (all 13 sections)
  { id: 'settings:general',      category: 'sub-page', title: 'Settings → General',            subtitle: 'App environment, logging & debug',           icon: 'Settings', page: 'settings', keywords: ['general', 'environment', 'debug', 'log', 'app name', 'settings'] },
  { id: 'settings:users',        category: 'sub-page', title: 'Settings → Users & Roles',      subtitle: 'User accounts, roles & permissions',         icon: 'Users',    page: 'settings', keywords: ['user', 'role', 'permission', 'rbac', 'account', 'password', 'settings'] },
  { id: 'settings:ai',           category: 'sub-page', title: 'Settings → AI Gateway',         subtitle: 'AI providers & virtual keys',                icon: 'Brain',    page: 'settings', keywords: ['ai', 'gateway', 'anthropic', 'openai', 'claude', 'gpt', 'provider', 'api key', 'settings'] },
  { id: 'settings:database',     category: 'sub-page', title: 'Settings → Database',           subtitle: 'PostgreSQL connection settings',              icon: 'Database', page: 'settings', keywords: ['database', 'postgres', 'postgresql', 'connection', 'db', 'settings'] },
  { id: 'settings:storage',      category: 'sub-page', title: 'Settings → Object Storage',     subtitle: 'MinIO / S3 file storage config',             icon: 'HardDrive', page: 'settings', keywords: ['minio', 's3', 'storage', 'bucket', 'object', 'settings'] },
  { id: 'settings:redis',        category: 'sub-page', title: 'Settings → Cache & Queue',      subtitle: 'Redis caching & Celery broker',              icon: 'Zap',      page: 'settings', keywords: ['redis', 'cache', 'queue', 'celery', 'broker', 'settings'] },
  { id: 'settings:auth',         category: 'sub-page', title: 'Settings → Authentication',     subtitle: 'JWT, Auth0 & encryption keys',               icon: 'Lock',     page: 'settings', keywords: ['auth', 'jwt', 'auth0', 'token', 'encryption', 'secret', 'security', 'settings'] },
  { id: 'settings:files',        category: 'sub-page', title: 'Settings → File Processing',    subtitle: 'Upload limits & chunk settings',              icon: 'FileUp',   page: 'settings', keywords: ['file', 'upload', 'limit', 'chunk', 'max size', 'settings'] },
  { id: 'settings:workers',      category: 'sub-page', title: 'Settings → Workers & Tasks',    subtitle: 'Celery concurrency & timeouts',              icon: 'Cpu',      page: 'settings', keywords: ['worker', 'celery', 'concurrency', 'task', 'flower', 'settings'] },
  { id: 'settings:address',      category: 'sub-page', title: 'Settings → Address Validation', subtitle: 'OSM geocoding & validation',                 icon: 'MapPin',   page: 'settings', keywords: ['address', 'osm', 'geocode', 'validation', 'nominatim', 'settings'] },
  { id: 'settings:notifications', category: 'sub-page', title: 'Settings → Notifications',     subtitle: 'Slack alerts & webhooks',                    icon: 'Bell',     page: 'settings', keywords: ['notification', 'slack', 'webhook', 'alert', 'settings'] },
  { id: 'settings:monitoring',   category: 'sub-page', title: 'Settings → Monitoring',         subtitle: 'Prometheus, Grafana & ELK',                  icon: 'Activity', page: 'settings', keywords: ['monitoring', 'prometheus', 'grafana', 'elk', 'kibana', 'metrics', 'settings'] },
  { id: 'settings:network',      category: 'sub-page', title: 'Settings → Network & CORS',     subtitle: 'Ports, CORS & proxy settings',               icon: 'Globe',    page: 'settings', keywords: ['network', 'cors', 'nginx', 'port', 'proxy', 'settings'] },
  // Quick Actions
  { id: 'action:new-project',    category: 'action', title: 'Create New Project',    subtitle: 'Quick action', icon: 'Plus',          page: 'projects' },
  { id: 'action:upload-file',    category: 'action', title: 'Upload File',           subtitle: 'Quick action', icon: 'Upload',        page: 'files' },
  { id: 'action:new-user',       category: 'action', title: 'Create New User',       subtitle: 'Quick action', icon: 'UserPlus',      page: 'settings' },
  { id: 'action:run-profiling',  category: 'action', title: 'Run Data Profiling',    subtitle: 'Quick action', icon: 'BarChart3',     page: 'profiling' },
  { id: 'action:run-cleansing',  category: 'action', title: 'Run Cleansing',         subtitle: 'Quick action', icon: 'Sparkles',      page: 'cleaning' },
  { id: 'action:create-mapping', category: 'action', title: 'Create Schema Mapping', subtitle: 'Quick action', icon: 'Columns3',      page: 'mapping' },
  { id: 'action:create-issue',   category: 'action', title: 'Create Issue',          subtitle: 'Quick action', icon: 'AlertTriangle', page: 'governance' },
  { id: 'action:toggle-theme',   category: 'action', title: 'Toggle Dark / Light Mode', subtitle: 'Quick action', icon: 'Sun',       page: '__toggle_theme__' },
]

// ─── Category config ──────────────────────────────────────
const CATEGORY_LABELS: Record<string, string> = {
  page: 'Pages', 'sub-page': 'Sub-Pages', action: 'Quick Actions',
  project: 'Projects', wave: 'Waves', file: 'Files',
  user: 'Users', role: 'Roles', rule: 'Rules',
  issue: 'Issues', decision: 'Decisions',
  oracle_config: 'Oracle Configs', erp_module: 'ERP Modules',
}
const CATEGORY_ORDER = [
  'page', 'sub-page', 'action',
  'project', 'wave', 'file', 'user', 'role', 'rule',
  'issue', 'decision', 'oracle_config', 'erp_module',
]

function matchesQuery(item: SearchItem, q: string): boolean {
  const tokens = q.toLowerCase().split(/\s+/).filter(Boolean)
  const haystack = [item.title, item.subtitle || '', ...(item.keywords || [])].join(' ').toLowerCase()
  return tokens.every(t => haystack.includes(t))
}

function getCategoryColor(cat: string): string {
  switch (cat) {
    case 'page':       return 'bg-primary/10 text-primary'
    case 'sub-page':   return 'bg-violet-500/10 text-violet-500'
    case 'action':     return 'bg-amber-500/10 text-amber-500'
    case 'project':    return 'bg-blue-500/10 text-blue-500'
    case 'wave':       return 'bg-cyan-500/10 text-cyan-500'
    case 'file':       return 'bg-green-500/10 text-green-500'
    case 'user':       return 'bg-emerald-500/10 text-emerald-500'
    case 'role':       return 'bg-indigo-500/10 text-indigo-500'
    case 'issue':      return 'bg-destructive/10 text-destructive'
    case 'decision':   return 'bg-orange-500/10 text-orange-500'
    default:           return 'bg-muted text-muted-foreground'
  }
}

// ═══════════════════════════════════════════════════════════
// Component
// ═══════════════════════════════════════════════════════════

export default function CommandPalette() {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [apiResults, setApiResults] = useState<SearchItem[]>([])
  const [loading, setLoading] = useState(false)
  const [selectedIndex, setSelectedIndex] = useState(0)
  const { setCurrentPage, toggleTheme } = useApp()

  const wrapperRef = useRef<HTMLDivElement | null>(null)
  const inputRef = useRef<HTMLInputElement | null>(null)
  const listRef = useRef<HTMLDivElement | null>(null)
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  // ── ⌘K / Ctrl+K global shortcut ────────────────────────
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault()
        inputRef.current?.focus()
        setOpen(true)
      }
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [])

  // ── Click outside to close ─────────────────────────────
  useEffect(() => {
    if (!open) return
    const onClick = (e: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    // Use setTimeout so the same click that opened it doesn't immediately close
    const id = setTimeout(() => document.addEventListener('mousedown', onClick), 0)
    return () => { clearTimeout(id); document.removeEventListener('mousedown', onClick) }
  }, [open])

  // ── Reset on close ─────────────────────────────────────
  useEffect(() => {
    if (!open) {
      setQuery('')
      setApiResults([])
      setLoading(false)
      setSelectedIndex(0)
    }
  }, [open])

  // ── Client-side instant results ────────────────────────
  const clientResults = query.trim().length >= 1
    ? STATIC_INDEX.filter(item => matchesQuery(item, query))
    : []

  const allResults = (() => {
    const ids = new Set(clientResults.map(r => r.id))
    return [...clientResults, ...apiResults.filter(r => !ids.has(r.id))]
  })()

  const grouped: Record<string, SearchItem[]> = {}
  for (const r of allResults) {
    if (!grouped[r.category]) grouped[r.category] = []
    grouped[r.category].push(r)
  }
  const orderedCategories = CATEGORY_ORDER.filter(c => grouped[c])
  const flatResults = orderedCategories.flatMap(c => grouped[c])

  // ── API search (debounced) ─────────────────────────────
  const doApiSearch = useCallback(async (q: string) => {
    if (q.trim().length < 2) { setApiResults([]); setLoading(false); return }
    if (abortRef.current) abortRef.current.abort()
    const ctrl = new AbortController()
    abortRef.current = ctrl
    setLoading(true)
    try {
      const token = localStorage.getItem('df_access_token')
      const res = await fetch(
        `/api/v1/search/global?q=${encodeURIComponent(q.trim())}&limit=10`,
        { headers: { Authorization: `Bearer ${token}` }, signal: ctrl.signal }
      )
      if (!res.ok) throw new Error()
      const data = await res.json()
      setApiResults(
        (data.results || []).filter((r: SearchItem) => r.category !== 'page' && r.category !== 'action')
      )
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === 'AbortError') return
      setApiResults([])
    } finally {
      setLoading(false)
    }
  }, [])

  const onInput = (val: string) => {
    setQuery(val)
    setSelectedIndex(0)
    if (!open) setOpen(true)
    if (debounceRef.current) clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(() => doApiSearch(val), 300)
  }

  // ── Selection ──────────────────────────────────────────
  const handleSelect = useCallback((item: SearchItem) => {
    setOpen(false)
    inputRef.current?.blur()
    if (item.page === '__toggle_theme__') { toggleTheme(); return }
    if (item.page) setCurrentPage(item.page)
  }, [setCurrentPage, toggleTheme])

  // ── Keyboard nav ───────────────────────────────────────
  const onKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (!open && e.key !== 'Escape') {
      // If dropdown not open yet, open it on any key press in the input
      if (query.length >= 1) setOpen(true)
    }

    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setSelectedIndex(i => Math.min(i + 1, flatResults.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setSelectedIndex(i => Math.max(i - 1, 0))
    } else if (e.key === 'Enter' && flatResults[selectedIndex]) {
      e.preventDefault()
      handleSelect(flatResults[selectedIndex])
    } else if (e.key === 'Escape') {
      e.preventDefault()
      setOpen(false)
      inputRef.current?.blur()
    }
  }, [open, query, flatResults, selectedIndex, handleSelect])

  // ── Auto-scroll ────────────────────────────────────────
  useEffect(() => {
    const el = listRef.current?.querySelector(`[data-idx="${selectedIndex}"]`)
    if (el) el.scrollIntoView({ block: 'nearest' })
  }, [selectedIndex])

  // show dropdown when there's something to show
  const showDropdown = open && (query.length >= 1 || false)
  const hasResults = allResults.length > 0

  let runningIdx = -1

  return (
    <div ref={wrapperRef} className="relative hidden md:block">
      {/* ── Search Input (always visible in header) ──── */}
      <div className="relative">
        <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground pointer-events-none" />
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={e => onInput(e.target.value)}
          onFocus={() => { if (query.length >= 1) setOpen(true) }}
          onKeyDown={onKeyDown}
          placeholder="Search anything..."
          autoComplete="off"
          spellCheck={false}
          className={`
            h-8 pl-8 pr-16 rounded-md border text-xs transition-all duration-200
            bg-muted/40 border-border placeholder:text-muted-foreground
            focus:outline-none focus:ring-1 focus:ring-ring focus:bg-muted/60
            ${open ? 'w-80' : 'w-56 focus:w-80'}
          `}
        />
        {loading ? (
          <Loader2 className="absolute right-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 animate-spin text-muted-foreground" />
        ) : (
          <kbd className="absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none inline-flex h-5 select-none items-center gap-0.5 rounded border border-border bg-muted px-1.5 font-mono text-[10px] font-medium text-muted-foreground">
            <span className="text-[11px]">⌘</span>K
          </kbd>
        )}
      </div>

      {/* ── Dropdown Results Panel ─────────────────────── */}
      {showDropdown && (
        <div className="absolute top-[calc(100%+4px)] right-0 w-[480px] z-50
          rounded-lg border border-border bg-popover text-popover-foreground
          shadow-xl shadow-black/20 animate-in fade-in-0 slide-in-from-top-2 duration-150">

          {/* Results */}
          <div ref={listRef} className="max-h-[420px] overflow-y-auto overscroll-contain py-1">

            {/* No results */}
            {!loading && !hasResults && query.length >= 1 && (
              <div className="py-8 text-center text-muted-foreground">
                <p className="text-sm">No results for &quot;{query}&quot;</p>
                <p className="text-xs opacity-50 mt-1">Try a different search term</p>
              </div>
            )}

            {/* Grouped results */}
            {orderedCategories.map((cat, ci) => (
              <div key={cat}>
                {ci > 0 && <div className="h-px bg-border mx-2 my-0.5" />}
                <div className="px-3 pt-2 pb-0.5">
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/60">
                    {CATEGORY_LABELS[cat] || cat}
                  </span>
                </div>
                {grouped[cat].map(item => {
                  runningIdx++
                  const idx = runningIdx
                  const selected = idx === selectedIndex
                  const Icon = getIcon(item.icon)
                  return (
                    <button key={`${item.category}-${item.id}`} data-idx={idx}
                      onClick={() => handleSelect(item)}
                      onMouseEnter={() => setSelectedIndex(idx)}
                      className={`w-full flex items-center gap-2.5 px-2.5 py-1.5 mx-0.5 text-left cursor-pointer transition-colors rounded-md
                        ${selected ? 'bg-accent text-accent-foreground' : 'hover:bg-accent/50'}`}>
                      <div className={`w-7 h-7 rounded-md flex items-center justify-center flex-shrink-0 ${getCategoryColor(item.category)}`}>
                        <Icon className="w-3.5 h-3.5" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="text-[13px] font-medium truncate leading-tight">{item.title}</p>
                        {item.subtitle && (
                          <p className="text-[11px] text-muted-foreground truncate leading-tight">{item.subtitle}</p>
                        )}
                      </div>
                      {selected && <ArrowRight className="w-3 h-3 text-muted-foreground/40 flex-shrink-0" />}
                    </button>
                  )
                })}
              </div>
            ))}
          </div>

          {/* Footer */}
          {hasResults && (
            <div className="flex items-center justify-between border-t border-border px-3 py-1.5 text-[10px] text-muted-foreground">
              <div className="flex items-center gap-2.5">
                <span className="flex items-center gap-0.5">
                  <kbd className="inline-flex h-3.5 items-center rounded border border-border bg-background px-1 font-mono text-[9px]">↑↓</kbd>
                  navigate
                </span>
                <span className="flex items-center gap-0.5">
                  <kbd className="inline-flex h-3.5 items-center rounded border border-border bg-background px-1 font-mono text-[9px]">↵</kbd>
                  go
                </span>
                <span className="flex items-center gap-0.5">
                  <kbd className="inline-flex h-3.5 items-center rounded border border-border bg-background px-1 font-mono text-[9px]">esc</kbd>
                  close
                </span>
              </div>
              <span>{allResults.length} result{allResults.length !== 1 ? 's' : ''}</span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
