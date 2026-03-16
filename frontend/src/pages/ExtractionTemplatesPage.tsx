/**
 * ExtractionTemplatesPage — Browse and inspect BIP extraction templates.
 *
 * Two-level navigation:
 *   1. Template list — cards grouped by object_category, filterable by category / bip_service
 *   2. Template detail — BIP SQL, column mapping, natural keys, conflict columns, metadata
 *
 * Templates are seed-data managed — editable (PATCH) but not user-created (no POST).
 */
import { useState, useMemo } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  ArrowLeft, Code2, Columns3, Database, FileCode, Key,
  Layers, Search, Table2, Tag,
} from 'lucide-react'
import {
  useExtractionTemplates,
  useExtractionTemplateCategories,
  useExtractionTemplate,
  useUpdateExtractionTemplate,
} from '@/hooks/useExtractionTemplates'
import type {
  FusionExtractionTemplateListItem,
  FusionExtractionTemplateResponse,
} from '@/lib/extraction-templates-api'

// ─── Category icon / color mapping ──────────────────────────────────────────

const CATEGORY_ICONS: Record<string, React.ElementType> = {
  FINANCE: Database,
  PROCUREMENT: Layers,
  HCM: Columns3,
  PROJECTS: FileCode,
  SETUP: Table2,
  INVENTORY: Layers,
}

const CATEGORY_COLORS: Record<string, string> = {
  FINANCE: 'text-emerald-400',
  PROCUREMENT: 'text-cyan-400',
  HCM: 'text-violet-400',
  PROJECTS: 'text-amber-400',
  SETUP: 'text-blue-400',
  INVENTORY: 'text-orange-400',
}

// ─── Main Page ──────────────────────────────────────────────────────────────

export default function ExtractionTemplatesPage() {
  const [selectedTemplateId, setSelectedTemplateId] = useState<string | null>(null)
  const [categoryFilter, setCategoryFilter] = useState<string>('__all__')
  const [serviceFilter, setServiceFilter] = useState<string>('__all__')
  const [searchQuery, setSearchQuery] = useState('')

  // List queries
  const { data: templatesData, isLoading: templatesLoading } = useExtractionTemplates({
    category: categoryFilter !== '__all__' ? categoryFilter : undefined,
    bip_service: serviceFilter !== '__all__' ? serviceFilter : undefined,
    active_only: false,
  })
  const templates = templatesData?.items ?? []

  const { data: categories } = useExtractionTemplateCategories()

  // Detail query
  const { data: templateDetail, isLoading: detailLoading } = useExtractionTemplate(
    selectedTemplateId ?? undefined,
  )

  // Filtered templates
  const filteredTemplates = useMemo(() => {
    if (!searchQuery.trim()) return templates
    const q = searchQuery.toLowerCase()
    return templates.filter(
      t =>
        t.display_name.toLowerCase().includes(q) ||
        t.object_name.toLowerCase().includes(q) ||
        t.target_table.toLowerCase().includes(q),
    )
  }, [templates, searchQuery])

  // Group by category
  const grouped = useMemo(() => {
    const map = new Map<string, FusionExtractionTemplateListItem[]>()
    for (const t of filteredTemplates) {
      const cat = t.object_category || 'OTHER'
      if (!map.has(cat)) map.set(cat, [])
      map.get(cat)!.push(t)
    }
    // Sort groups alphabetically, each group sorted by display_order
    const sorted = Array.from(map.entries()).sort(([a], [b]) => a.localeCompare(b))
    for (const [, items] of sorted) {
      items.sort((a, b) => a.display_order - b.display_order)
    }
    return sorted
  }, [filteredTemplates])

  // Unique BIP services for filter
  const bipServices = useMemo(() => {
    const s = new Set(templates.map(t => t.bip_service))
    return Array.from(s).sort()
  }, [templates])

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          {selectedTemplateId && (
            <Button variant="ghost" size="icon" onClick={() => setSelectedTemplateId(null)}>
              <ArrowLeft className="w-4 h-4" />
            </Button>
          )}
          <div>
            <h1 className="text-xl font-semibold tracking-tight">
              {templateDetail
                ? templateDetail.display_name
                : 'Extraction Templates'}
            </h1>
            <p className="text-xs text-muted-foreground mt-0.5">
              {templateDetail
                ? `${templateDetail.object_category} · ${templateDetail.object_name} · ${templateDetail.target_table}`
                : `${templates.length} BIP extraction template${templates.length !== 1 ? 's' : ''} across ${categories?.length ?? 0} categories`}
            </p>
          </div>
        </div>

        {!selectedTemplateId && (
          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
              <Input
                placeholder="Search templates..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="pl-8 h-8 w-52 text-xs"
              />
            </div>

            <Select value={categoryFilter} onValueChange={setCategoryFilter}>
              <SelectTrigger className="h-8 w-36 text-xs">
                <SelectValue placeholder="All Categories" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__" className="text-xs">All Categories</SelectItem>
                {(categories ?? []).map(c => (
                  <SelectItem key={c.category} value={c.category} className="text-xs">
                    {c.category} ({c.count})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select value={serviceFilter} onValueChange={setServiceFilter}>
              <SelectTrigger className="h-8 w-40 text-xs">
                <SelectValue placeholder="All Services" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__" className="text-xs">All BIP Services</SelectItem>
                {bipServices.map(s => (
                  <SelectItem key={s} value={s} className="text-xs">{s}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}
      </div>

      {/* Template list view */}
      {!selectedTemplateId && (
        <TemplateListView
          grouped={grouped}
          isLoading={templatesLoading}
          onSelect={id => setSelectedTemplateId(id)}
        />
      )}

      {/* Template detail view */}
      {selectedTemplateId && (
        <TemplateDetailView
          template={templateDetail ?? null}
          isLoading={detailLoading}
        />
      )}
    </div>
  )
}


// ─── Template List ──────────────────────────────────────────────────────────

function TemplateListView({
  grouped,
  isLoading,
  onSelect,
}: {
  grouped: [string, FusionExtractionTemplateListItem[]][]
  isLoading: boolean
  onSelect: (id: string) => void
}) {
  if (isLoading) {
    return (
      <div className="space-y-4">
        {Array.from({ length: 3 }).map((_, i) => (
          <div key={i} className="space-y-2">
            <Skeleton className="h-5 w-40" />
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {Array.from({ length: 3 }).map((_, j) => (
                <Skeleton key={j} className="h-24 rounded-lg" />
              ))}
            </div>
          </div>
        ))}
      </div>
    )
  }

  if (grouped.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-muted-foreground">
        <FileCode className="w-10 h-10 mb-3 opacity-40" />
        <p className="text-sm">No extraction templates found</p>
        <p className="text-xs mt-1">Templates are managed via seed data</p>
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {grouped.map(([category, items]) => {
        const Icon = CATEGORY_ICONS[category] ?? Database
        const color = CATEGORY_COLORS[category] ?? 'text-muted-foreground'

        return (
          <div key={category}>
            {/* Category header */}
            <div className="flex items-center gap-2 mb-2">
              <div className={`p-1 rounded ${color}`}>
                <Icon className="w-3.5 h-3.5" />
              </div>
              <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                {category}
              </span>
              <Badge variant="outline" className="text-[10px]">{items.length}</Badge>
            </div>

            {/* Template cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {items.map(t => (
                <button
                  key={t.id}
                  onClick={() => onSelect(t.id)}
                  className="text-left border rounded-lg p-4 hover:bg-muted/40 transition-colors group"
                >
                  <div className="flex items-start gap-3">
                    <div className={`p-2 rounded-md bg-muted/60 ${color}`}>
                      <Code2 className="w-4 h-4" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-sm group-hover:text-primary transition-colors truncate">
                        {t.display_name}
                      </div>
                      <div className="text-[11px] text-muted-foreground mt-0.5 truncate">
                        {t.object_name}
                      </div>
                      <div className="flex items-center gap-2 mt-2 flex-wrap">
                        <Badge variant="outline" className="text-[10px]">
                          {t.target_table}
                        </Badge>
                        <Badge variant="outline" className="text-[10px] text-blue-400">
                          {t.bip_service}
                        </Badge>
                        {t.estimated_rows && (
                          <span className="text-[10px] text-muted-foreground">
                            ~{t.estimated_rows} rows
                          </span>
                        )}
                        {!t.is_active && (
                          <Badge variant="outline" className="text-[10px] text-red-400">
                            Inactive
                          </Badge>
                        )}
                      </div>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>
        )
      })}
    </div>
  )
}


// ─── Template Detail ────────────────────────────────────────────────────────

function TemplateDetailView({
  template,
  isLoading,
}: {
  template: FusionExtractionTemplateResponse | null
  isLoading: boolean
}) {
  const updateMutation = useUpdateExtractionTemplate()

  if (isLoading || !template) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-full" />
        <Skeleton className="h-64 w-full" />
        <Skeleton className="h-40 w-full" />
      </div>
    )
  }

  const columnMappingEntries = Object.entries(template.column_mapping)

  return (
    <div className="space-y-4">
      {/* Metadata cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <MetaCard icon={Tag} label="Category" value={template.object_category} />
        <MetaCard icon={Database} label="Target Table" value={template.target_table} />
        <MetaCard icon={Layers} label="BIP Service" value={template.bip_service} />
        <MetaCard
          icon={Table2}
          label="Estimated Rows"
          value={template.estimated_rows ?? 'Unknown'}
        />
      </div>

      {/* Active toggle */}
      <div className="flex items-center gap-3">
        <Badge
          variant={template.is_active ? 'default' : 'outline'}
          className={`text-xs cursor-pointer ${template.is_active ? '' : 'text-red-400'}`}
          onClick={() => {
            updateMutation.mutate({
              id: template.id,
              data: { is_active: !template.is_active },
            })
          }}
        >
          {template.is_active ? 'Active' : 'Inactive'}
        </Badge>
        {template.description && (
          <span className="text-xs text-muted-foreground">{template.description}</span>
        )}
      </div>

      {/* BIP SQL Template */}
      <div className="border rounded-lg overflow-hidden">
        <div className="flex items-center gap-2 px-4 py-2 bg-muted/40 border-b">
          <Code2 className="w-3.5 h-3.5 text-primary" />
          <span className="text-xs font-medium">BIP SQL Template</span>
        </div>
        <pre className="p-4 text-xs font-mono text-foreground/90 overflow-x-auto whitespace-pre-wrap leading-relaxed max-h-80 overflow-y-auto">
          {template.bip_sql_template}
        </pre>
      </div>

      {/* Column Mapping */}
      <div className="border rounded-lg overflow-hidden">
        <div className="flex items-center gap-2 px-4 py-2 bg-muted/40 border-b">
          <Columns3 className="w-3.5 h-3.5 text-primary" />
          <span className="text-xs font-medium">Column Mapping</span>
          <Badge variant="outline" className="text-[10px] ml-auto">
            {columnMappingEntries.length} columns
          </Badge>
        </div>
        <div className="max-h-72 overflow-y-auto">
          <table className="w-full text-xs">
            <thead className="sticky top-0 bg-background border-b">
              <tr>
                <th className="text-left px-4 py-2 font-medium text-muted-foreground">BIP Column</th>
                <th className="text-left px-4 py-2 font-medium text-muted-foreground">Target Column</th>
              </tr>
            </thead>
            <tbody>
              {columnMappingEntries.map(([bip, target]) => (
                <tr key={bip} className="border-b last:border-0 hover:bg-muted/30">
                  <td className="px-4 py-1.5 font-mono text-[11px]">{bip}</td>
                  <td className="px-4 py-1.5 font-mono text-[11px]">
                    {target.startsWith('_lookup_') ? (
                      <span className="text-amber-400 italic">{target}</span>
                    ) : (
                      target
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Natural Keys + Conflict Columns + Source Tables */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {/* Natural Keys */}
        <div className="border rounded-lg overflow-hidden">
          <div className="flex items-center gap-2 px-4 py-2 bg-muted/40 border-b">
            <Key className="w-3.5 h-3.5 text-amber-400" />
            <span className="text-xs font-medium">Natural Keys</span>
          </div>
          <div className="p-3 space-y-1">
            {template.natural_keys.length === 0 ? (
              <span className="text-[11px] text-muted-foreground italic">None defined</span>
            ) : (
              template.natural_keys.map(k => (
                <div key={k} className="text-[11px] font-mono px-2 py-1 rounded bg-muted/40">
                  {k}
                </div>
              ))
            )}
          </div>
        </div>

        {/* Conflict Columns */}
        <div className="border rounded-lg overflow-hidden">
          <div className="flex items-center gap-2 px-4 py-2 bg-muted/40 border-b">
            <Key className="w-3.5 h-3.5 text-cyan-400" />
            <span className="text-xs font-medium">Conflict Columns (Upsert)</span>
          </div>
          <div className="p-3 space-y-1">
            {template.conflict_columns.length === 0 ? (
              <span className="text-[11px] text-muted-foreground italic">None defined</span>
            ) : (
              template.conflict_columns.map(c => (
                <div key={c} className="text-[11px] font-mono px-2 py-1 rounded bg-muted/40">
                  {c}
                </div>
              ))
            )}
          </div>
        </div>

        {/* Source Tables */}
        <div className="border rounded-lg overflow-hidden">
          <div className="flex items-center gap-2 px-4 py-2 bg-muted/40 border-b">
            <Table2 className="w-3.5 h-3.5 text-violet-400" />
            <span className="text-xs font-medium">Source Tables</span>
          </div>
          <div className="p-3 space-y-1">
            {!template.source_tables || template.source_tables.length === 0 ? (
              <span className="text-[11px] text-muted-foreground italic">None defined</span>
            ) : (
              template.source_tables.map(t => (
                <div key={t} className="text-[11px] font-mono px-2 py-1 rounded bg-muted/40">
                  {t}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Footer metadata */}
      <div className="flex items-center gap-4 text-[11px] text-muted-foreground pt-2 border-t">
        <span>Target model: <code className="bg-muted/60 px-1 rounded">{template.target_model}</code></span>
        <span>Order: {template.display_order}</span>
        <span>Created: {new Date(template.created_at).toLocaleDateString()}</span>
        <span>Updated: {new Date(template.updated_at).toLocaleDateString()}</span>
      </div>
    </div>
  )
}


// ─── MetaCard ───────────────────────────────────────────────────────────────

function MetaCard({ icon: Icon, label, value }: { icon: React.ElementType; label: string; value: string }) {
  return (
    <div className="border rounded-lg p-3">
      <div className="flex items-center gap-1.5 text-[10px] text-muted-foreground mb-1">
        <Icon className="w-3 h-3" />
        {label}
      </div>
      <div className="text-sm font-medium truncate">{value}</div>
    </div>
  )
}
