/**
 * EndpointDetailSheet — Swagger/OpenAPI-style side panel
 * ─────────────────────────────────────────────────────────────────────────────
 * Tabs: Description | Parameters | Schema | Try It | Load Table
 * Features: HTTP method badges, humanized field names, schema extraction,
 *           load table generation, Postman-style request builder.
 */

import { useState, useCallback, useMemo, useEffect, useRef } from 'react'
import {
  Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription,
} from '@/components/ui/sheet'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Separator } from '@/components/ui/separator'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  Globe, FileJson, Search, Loader2,
  Braces, FileText, List, Plus, Trash2,
  Copy, Check, CheckCircle2, XCircle, Clock, Send,
  Database, Zap, AlertCircle, Info, Table2,
  Play, ArrowLeft, ExternalLink, Crosshair, Save, Eye,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useEndpointSchema, useTestOracleEndpoint, useExtractSchema,
} from '@/hooks/useProjectData'
import JsonTreeViewer from '@/components/JsonTreeViewer'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { oracleConfigsApi, oracleFusionApi, loadTablesApi, projectsApi } from '@/lib/project-api'
import type { OracleFusionEndpointResponse, ResponseCaptureConfig, LoadTableDefinitionResponse, ProjectResponse } from '@/lib/project-types'
import { useApp } from '@/App'

// ─── Props ───────────────────────────────────────────────────────────────────

export type EnrichedEndpoint = OracleFusionEndpointResponse & {
  _projectName?: string
  _env?: string
  _instanceUrl?: string
  _resolvedUrl?: string
  _moduleName?: string
  _entityName?: string
}

interface EndpointDetailSheetProps {
  endpoint: EnrichedEndpoint | null
  open: boolean
  onOpenChange: (open: boolean) => void
  initialTab?: string
  /** Whether a schema already exists for this endpoint (from parent's bulk query) */
  hasExtractedSchema?: boolean
}

interface EndpointDetailPageProps {
  endpoint: EnrichedEndpoint
  onBack: () => void
  initialTab?: string
  hasExtractedSchema?: boolean
  /** Project selected in the page-level header filter */
  pageProjectId?: string | null
}

// ─── Types ───────────────────────────────────────────────────────────────────

interface FieldEntry {
  id: string
  name: string
  value: string
  type: string
  required: boolean
  description: string
  enabled: boolean
}

// ─── Humanize Helper ─────────────────────────────────────────────────────────

/** Convert PascalCase / camelCase / snake_case to "Human Readable"
 *  e.g. PersonId → "Person ID", person_id → "Person ID", personId → "Person ID"
 */
export function humanizeFieldName(name: string): string {
  if (!name) return ''
  // snake_case → split on underscores
  let result = name.replace(/_/g, ' ')
  // PascalCase / camelCase → insert space before uppercase
  result = result.replace(/([a-z0-9])([A-Z])/g, '$1 $2')
  // Handle consecutive uppercase (e.g. "HTML" in "HTMLParser")
  result = result.replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2')
  // Title case each word, handle common abbreviations
  const abbreviations = new Set(['id', 'url', 'api', 'uri', 'uuid', 'html', 'css', 'js', 'ts', 'db', 'sql', 'xml', 'json', 'http', 'https', 'ftp', 'ssh', 'ip', 'dns', 'erp', 'crm', 'hr', 'gl', 'ap', 'ar', 'po', 'so', 'fbdi', 'soap', 'rest', 'ddl', 'dml'])
  return result
    .split(' ')
    .filter(w => w.length > 0)
    .map(word => {
      const lower = word.toLowerCase()
      if (abbreviations.has(lower)) return word.toUpperCase()
      return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase()
    })
    .join(' ')
}

// ─── HTTP Method Badge ───────────────────────────────────────────────────────

const METHOD_COLORS: Record<string, string> = {
  GET:    'bg-emerald-500/15 text-emerald-400 border-emerald-500/25',
  POST:   'bg-blue-500/15 text-blue-400 border-blue-500/25',
  PUT:    'bg-amber-500/15 text-amber-400 border-amber-500/25',
  PATCH:  'bg-violet-500/15 text-violet-400 border-violet-500/25',
  DELETE: 'bg-red-500/15 text-red-400 border-red-500/25',
}

function MethodBadge({ method, size = 'md' }: { method: string; size?: 'sm' | 'md' | 'lg' }) {
  const colors = METHOD_COLORS[method?.toUpperCase()] ?? 'bg-muted text-muted-foreground border-border'
  const sizeClasses = {
    sm: 'text-[9px] px-1.5 py-0 h-4 font-bold',
    md: 'text-[10px] px-2 py-0.5 font-bold',
    lg: 'text-xs px-3 py-1 font-bold',
  }
  return (
    <Badge variant="outline" className={`${colors} ${sizeClasses[size]} font-mono tracking-wider`}>
      {method?.toUpperCase() ?? 'GET'}
    </Badge>
  )
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function formatDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '\u2014'
  try {
    return new Date(dateStr).toLocaleString(undefined, {
      year: 'numeric', month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit',
    })
  } catch { return dateStr }
}

let fieldIdCounter = 0
function nextFieldId(): string {
  return `f_${++fieldIdCounter}_${Date.now()}`
}

/** Detect whether an Oracle field is required from its metadata */
function isFieldRequired(name: string, d: Record<string, unknown>, requiredSet: Set<string>): boolean {
  // 1. Present in the required_fields dict
  if (requiredSet.has(name)) return true
  // 2. Per-field required flag (boolean or string)
  const req = d.required ?? d.Required
  if (req === true || req === 'true' || req === 'Y' || req === 'yes') return true
  // 3. nullable === false means NOT NULL → required
  const nullable = d.nullable ?? d.Nullable
  if (nullable === false || nullable === 'false' || nullable === 'N' || nullable === 'no') return true
  return false
}

/** Extract flat field definitions from schema.fields or field_mappings */
function extractFieldDefs(
  schemaFields?: Record<string, unknown> | null,
  requiredFields?: Record<string, unknown> | null,
  _optionalFields?: Record<string, unknown> | null,
  fieldMappings?: Record<string, unknown> | null,
): { name: string; type: string; required: boolean; description: string }[] {
  if (schemaFields && Object.keys(schemaFields).length > 0) {
    const requiredSet = new Set(requiredFields ? Object.keys(requiredFields) : [])
    return Object.entries(schemaFields).map(([name, info]) => {
      const d = typeof info === 'object' && info !== null ? (info as Record<string, unknown>) : {}
      return {
        name,
        type: String(d.type ?? d.dataType ?? 'string'),
        required: isFieldRequired(name, d, requiredSet),
        description: String(d.description ?? d.title ?? ''),
      }
    })
  }

  if (fieldMappings && Object.keys(fieldMappings).length > 0) {
    const simpleFields = (fieldMappings.simple_fields ?? fieldMappings) as Record<string, unknown>
    if (typeof simpleFields === 'object' && simpleFields !== null) {
      return Object.entries(simpleFields).map(([name, info]) => {
        const d = typeof info === 'object' && info !== null ? (info as Record<string, unknown>) : {}
        return {
          name,
          type: String(d.type ?? d.oracle_field ?? 'string'),
          required: Boolean(d.required),
          description: String(d.description ?? d.source ?? ''),
        }
      })
    }
  }

  return []
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function EndpointDetailSheet({
  endpoint, open, onOpenChange, initialTab = 'description', hasExtractedSchema = false,
}: EndpointDetailSheetProps) {
  const [activeTab, setActiveTab] = useState(initialTab)

  // Reset tab when initialTab prop changes
  if (open && activeTab !== initialTab && initialTab !== 'description') {
    setActiveTab(initialTab)
  }

  if (!endpoint) return null

  const method = endpoint.rest_method ?? (endpoint.protocol === 'SOAP' ? 'POST' : 'GET')
  const resolvedUrl = endpoint._resolvedUrl || endpoint.rest_endpoint_url || endpoint.soap_service_url || ''

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-full sm:max-w-2xl p-0 flex flex-col">
        {/* ─── Header: Method Badge + URL (Swagger-style) ─── */}
        <SheetHeader className="px-6 pt-6 pb-3 shrink-0 space-y-3">
          {/* Method + URL bar */}
          <div className="flex items-center gap-2 rounded-lg border border-border bg-muted/30 px-3 py-2">
            <MethodBadge method={method} size="lg" />
            <span className="text-xs font-mono text-muted-foreground truncate flex-1" title={resolvedUrl}>
              {resolvedUrl || '/endpoint-not-configured'}
            </span>
            <Button
              variant="ghost" size="sm" className="h-6 w-6 p-0 shrink-0"
              onClick={() => {
                navigator.clipboard.writeText(resolvedUrl)
                toast.success('URL copied')
              }}
            >
              <Copy className="w-3 h-3" />
            </Button>
          </div>

          {/* Title + badges */}
          <div className="pr-8">
            <SheetTitle className="text-sm font-semibold">
              {endpoint.endpoint_name}
            </SheetTitle>
            <SheetDescription className="text-xs text-muted-foreground mt-0.5">
              {endpoint.description || endpoint.endpoint_code}
            </SheetDescription>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <Badge variant="outline" className={`text-[10px] ${
              endpoint.protocol === 'REST'
                ? 'bg-blue-500/10 text-blue-400 border-blue-500/20'
                : 'bg-amber-500/10 text-amber-400 border-amber-500/20'
            }`}>
              {endpoint.protocol}
            </Badge>
            <Badge variant="outline" className={`text-[10px] ${
              endpoint.is_active
                ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                : 'bg-muted text-muted-foreground border-border'
            }`}>
              {endpoint.is_active ? 'Active' : 'Inactive'}
            </Badge>
            {endpoint.is_test_mode && (
              <Badge variant="outline" className="text-[10px] bg-amber-500/10 text-amber-400 border-amber-500/20">
                Test Mode
              </Badge>
            )}
            {endpoint._moduleName && endpoint._moduleName !== 'Unassigned' && (
              <Badge variant="outline" className="text-[10px]">{endpoint._moduleName}</Badge>
            )}
            {endpoint._entityName && endpoint._entityName !== 'Unassigned' && (
              <Badge variant="outline" className="text-[10px]">{endpoint._entityName}</Badge>
            )}
          </div>
        </SheetHeader>

        <Separator />

        {/* ─── Tabs ─── */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="flex-1 flex flex-col min-h-0">
          <TabsList className="mx-6 mt-3 mb-0 w-auto justify-start h-8 bg-muted/50">
            <TabsTrigger value="description" className="text-xs h-7 px-2.5">
              <FileText className="w-3 h-3 mr-1" /> Description
            </TabsTrigger>
            <TabsTrigger value="parameters" className="text-xs h-7 px-2.5">
              <List className="w-3 h-3 mr-1" /> Parameters
            </TabsTrigger>
            <TabsTrigger value="schema" className="text-xs h-7 px-2.5">
              <Braces className="w-3 h-3 mr-1" /> Schema
            </TabsTrigger>
            <TabsTrigger value="tryit" className="text-xs h-7 px-2.5">
              <Play className="w-3 h-3 mr-1" /> Try It
            </TabsTrigger>
            <TabsTrigger value="fetchdata" className="text-xs h-7 px-2.5">
              <Database className="w-3 h-3 mr-1" /> Fetch Data
            </TabsTrigger>
            <TabsTrigger value="capture" className="text-xs h-7 px-2.5">
              <Crosshair className="w-3 h-3 mr-1" /> Capture
            </TabsTrigger>
            <TabsTrigger value="loadtable" className="text-xs h-7 px-2.5">
              <Table2 className="w-3 h-3 mr-1" /> Load Table
            </TabsTrigger>
          </TabsList>

          <ScrollArea className="flex-1">
            <TabsContent value="description" className="px-6 py-4 mt-0 space-y-5">
              <DescriptionTab endpoint={endpoint} />
            </TabsContent>

            <TabsContent value="parameters" className="px-6 py-4 mt-0">
              <ParametersTab
                endpointCode={hasExtractedSchema ? endpoint.endpoint_code : undefined}
                fieldMappings={endpoint.field_mappings}
              />
            </TabsContent>

            <TabsContent value="schema" className="px-6 py-4 mt-0">
              <SchemaTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
            </TabsContent>

            <TabsContent value="tryit" className="px-6 py-4 mt-0">
              <TryItTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
            </TabsContent>

            <TabsContent value="fetchdata" className="px-6 py-4 mt-0">
              <FetchDataTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
            </TabsContent>

            <TabsContent value="capture" className="px-6 py-4 mt-0">
              <ResponseCaptureTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
            </TabsContent>

            <TabsContent value="loadtable" className="px-6 py-4 mt-0">
              <LoadTableTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
            </TabsContent>
          </ScrollArea>
        </Tabs>
      </SheetContent>
    </Sheet>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// Full-page detail view (replaces sheet for wider layout)
// ═══════════════════════════════════════════════════════════════════════════════

export function EndpointDetailPage({
  endpoint, onBack, initialTab = 'description', hasExtractedSchema = false,
  pageProjectId,
}: EndpointDetailPageProps) {
  const [activeTab, setActiveTab] = useState(initialTab)

  const method = endpoint.rest_method ?? (endpoint.protocol === 'SOAP' ? 'POST' : 'GET')
  const resolvedUrl = endpoint._resolvedUrl || endpoint.rest_endpoint_url || endpoint.soap_service_url || ''

  return (
    <div className="space-y-4">
      {/* Back button + breadcrumb */}
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="sm" className="h-8 gap-1.5 text-xs" onClick={onBack}>
          <ArrowLeft className="w-3.5 h-3.5" /> Back to Catalog
        </Button>
        <Separator orientation="vertical" className="h-4" />
        <span className="text-xs text-muted-foreground">
          {endpoint._moduleName && endpoint._moduleName !== 'Unassigned' && <>{endpoint._moduleName} / </>}
          {endpoint._entityName && endpoint._entityName !== 'Unassigned' && <>{endpoint._entityName} / </>}
          <span className="text-foreground font-medium">{endpoint.endpoint_name}</span>
        </span>
      </div>

      {/* Header: Method Badge + URL + Title + Badges */}
      <div className="rounded-lg border border-border bg-card p-5 space-y-3">
        <div className="flex items-center gap-2 rounded-lg border border-border bg-muted/30 px-3 py-2">
          <MethodBadge method={method} size="lg" />
          <span className="text-xs font-mono text-muted-foreground truncate flex-1" title={resolvedUrl}>
            {resolvedUrl || '/endpoint-not-configured'}
          </span>
          <Button
            variant="ghost" size="sm" className="h-6 w-6 p-0 shrink-0"
            onClick={() => { navigator.clipboard.writeText(resolvedUrl); toast.success('URL copied') }}
          >
            <Copy className="w-3 h-3" />
          </Button>
        </div>

        <div>
          <h2 className="text-base font-semibold">{endpoint.endpoint_name}</h2>
          <p className="text-xs text-muted-foreground mt-0.5">{endpoint.description || endpoint.endpoint_code}</p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <Badge variant="outline" className={`text-[10px] ${
            endpoint.protocol === 'REST'
              ? 'bg-blue-500/10 text-blue-400 border-blue-500/20'
              : 'bg-amber-500/10 text-amber-400 border-amber-500/20'
          }`}>
            {endpoint.protocol}
          </Badge>
          <Badge variant="outline" className={`text-[10px] ${
            endpoint.is_active
              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
              : 'bg-muted text-muted-foreground border-border'
          }`}>
            {endpoint.is_active ? 'Active' : 'Inactive'}
          </Badge>
          {endpoint.is_test_mode && (
            <Badge variant="outline" className="text-[10px] bg-amber-500/10 text-amber-400 border-amber-500/20">
              Test Mode
            </Badge>
          )}
          {endpoint._moduleName && endpoint._moduleName !== 'Unassigned' && (
            <Badge variant="outline" className="text-[10px]">{endpoint._moduleName}</Badge>
          )}
          {endpoint._entityName && endpoint._entityName !== 'Unassigned' && (
            <Badge variant="outline" className="text-[10px]">{endpoint._entityName}</Badge>
          )}
          {endpoint._projectName && (
            <Badge variant="outline" className="text-[10px]">{endpoint._projectName}{endpoint._env ? ` (${endpoint._env})` : ''}</Badge>
          )}
        </div>
      </div>

      {/* Tabs — full width */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="w-auto justify-start h-9 bg-muted/50">
          <TabsTrigger value="description" className="text-xs h-8 px-3">
            <FileText className="w-3.5 h-3.5 mr-1.5" /> Description
          </TabsTrigger>
          <TabsTrigger value="parameters" className="text-xs h-8 px-3">
            <List className="w-3.5 h-3.5 mr-1.5" /> Parameters
          </TabsTrigger>
          <TabsTrigger value="schema" className="text-xs h-8 px-3">
            <Braces className="w-3.5 h-3.5 mr-1.5" /> Schema
          </TabsTrigger>
          <TabsTrigger value="tryit" className="text-xs h-8 px-3">
            <Play className="w-3.5 h-3.5 mr-1.5" /> Try It
          </TabsTrigger>
          <TabsTrigger value="fetchdata" className="text-xs h-8 px-3">
            <Database className="w-3.5 h-3.5 mr-1.5" /> Fetch Data
          </TabsTrigger>
          <TabsTrigger value="capture" className="text-xs h-8 px-3">
            <Crosshair className="w-3.5 h-3.5 mr-1.5" /> Capture
          </TabsTrigger>
          <TabsTrigger value="loadtable" className="text-xs h-8 px-3">
            <Table2 className="w-3.5 h-3.5 mr-1.5" /> Load Table
          </TabsTrigger>
        </TabsList>

        <div className="mt-4">
          <TabsContent value="description" className="mt-0">
            <DescriptionTab endpoint={endpoint} />
          </TabsContent>

          <TabsContent value="parameters" className="mt-0">
            <ParametersTab
              endpointCode={hasExtractedSchema ? endpoint.endpoint_code : undefined}
              fieldMappings={endpoint.field_mappings}
            />
          </TabsContent>

          <TabsContent value="schema" className="mt-0">
            <SchemaTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
          </TabsContent>

          <TabsContent value="tryit" className="mt-0">
            <TryItTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
          </TabsContent>

          <TabsContent value="fetchdata" className="mt-0">
            <FetchDataTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
          </TabsContent>

          <TabsContent value="capture" className="mt-0">
            <ResponseCaptureTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} />
          </TabsContent>

          <TabsContent value="loadtable" className="mt-0">
            <LoadTableTab endpoint={endpoint} hasExtractedSchema={hasExtractedSchema} pageProjectId={pageProjectId} />
          </TabsContent>
        </div>
      </Tabs>
    </div>
  )
}

// ═══════════════════════════════════════════════════════════════════════════════
// Tab components
// ═══════════════════════════════════════════════════════════════════════════════

// ─── Description Tab ─────────────────────────────────────────────────────────

function DescriptionTab({ endpoint }: { endpoint: NonNullable<EndpointDetailSheetProps['endpoint']> }) {
  const sections = [
    {
      title: 'Overview',
      icon: <Info className="w-3.5 h-3.5 text-primary" />,
      rows: [
        { label: 'Endpoint Name', value: endpoint.endpoint_name },
        { label: 'Endpoint Code', value: endpoint.endpoint_code, mono: true },
        { label: 'Description', value: endpoint.description },
        { label: 'Protocol', value: endpoint.protocol },
        ...(endpoint.rest_method ? [{ label: 'HTTP Method', value: endpoint.rest_method }] : []),
      ],
    },
    {
      title: 'Project Context',
      icon: <Globe className="w-3.5 h-3.5 text-blue-400" />,
      rows: [
        { label: 'Project', value: endpoint._projectName },
        { label: 'Module', value: endpoint._moduleName },
        { label: 'Entity', value: endpoint._entityName },
        ...(endpoint._env ? [{ label: 'Environment', value: endpoint._env }] : []),
      ],
    },
    {
      title: 'Data Source',
      icon: <Database className="w-3.5 h-3.5 text-emerald-400" />,
      rows: [
        { label: 'Client Data Table', value: endpoint.clientdata_table_name, mono: true },
        { label: 'Schema', value: endpoint.clientdata_schema_name ?? 'public', mono: true },
      ],
    },
    {
      title: 'Load Configuration',
      icon: <Zap className="w-3.5 h-3.5 text-amber-400" />,
      rows: [
        { label: 'Batch Size', value: endpoint.batch_size?.toString() },
        { label: 'Max Threads', value: endpoint.max_parallel_threads?.toString() },
        { label: 'Retry Count', value: endpoint.retry_count?.toString() },
        { label: 'Timeout', value: endpoint.timeout_seconds ? `${endpoint.timeout_seconds}s` : undefined },
        { label: 'Load Sequence', value: endpoint.load_sequence?.toString() },
      ],
    },
    {
      title: 'Audit',
      icon: <Clock className="w-3.5 h-3.5 text-muted-foreground" />,
      rows: [
        { label: 'Created', value: formatDate(endpoint.created_at) },
        { label: 'Updated', value: formatDate(endpoint.updated_at) },
        { label: 'Created By', value: endpoint.created_by },
      ],
    },
  ]

  return (
    <>
      {sections.map((section, idx) => (
        <div key={section.title}>
          {idx > 0 && <Separator className="my-4" />}
          <div className="flex items-center gap-2 mb-3">
            {section.icon}
            <p className="text-xs font-semibold text-foreground">{section.title}</p>
          </div>
          <div className="space-y-1">
            {section.rows.map(row => (
              <div key={row.label} className="flex items-start justify-between gap-4 py-1">
                <span className="text-xs text-muted-foreground shrink-0">{row.label}</span>
                <span className={`text-xs text-right ${row.mono ? 'font-mono' : ''}`}>
                  {row.value || <span className="text-muted-foreground/50">{'\u2014'}</span>}
                </span>
              </div>
            ))}
          </div>
        </div>
      ))}
    </>
  )
}

// ─── Parameters Tab ──────────────────────────────────────────────────────────

function ParametersTab({ endpointCode, fieldMappings }: { endpointCode: string | undefined; fieldMappings: Record<string, unknown> }) {
  const { data: schema, isLoading } = useEndpointSchema(endpointCode)
  const [fieldSearch, setFieldSearch] = useState('')

  if (isLoading) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-40 w-full" />
      </div>
    )
  }

  const fieldDefs = extractFieldDefs(
    schema?.fields, schema?.required_fields, schema?.optional_fields, fieldMappings,
  )

  if (fieldDefs.length === 0) {
    return (
      <div className="text-center py-8">
        <List className="w-8 h-8 text-muted-foreground mx-auto mb-3" />
        <p className="text-sm text-muted-foreground">No parameters defined.</p>
        <p className="text-xs text-muted-foreground/70 mt-1">
          Extract the schema to populate parameter definitions.
        </p>
      </div>
    )
  }

  const filtered = fieldSearch
    ? fieldDefs.filter(f =>
        f.name.toLowerCase().includes(fieldSearch.toLowerCase()) ||
        humanizeFieldName(f.name).toLowerCase().includes(fieldSearch.toLowerCase()) ||
        f.description.toLowerCase().includes(fieldSearch.toLowerCase())
      )
    : fieldDefs

  const requiredCount = fieldDefs.filter(f => f.required).length
  const optionalCount = fieldDefs.length - requiredCount

  return (
    <div className="space-y-4">
      {/* Summary badges */}
      <div className="flex items-center gap-2 flex-wrap">
        <Badge variant="outline" className="text-[10px]">{fieldDefs.length} parameters</Badge>
        {requiredCount > 0 && (
          <Badge className="text-[10px] bg-red-500/10 text-red-400 border-red-500/20">{requiredCount} required</Badge>
        )}
        <Badge variant="outline" className="text-[10px] text-muted-foreground">{optionalCount} optional</Badge>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
        <Input
          placeholder="Search parameters..."
          value={fieldSearch}
          onChange={e => setFieldSearch(e.target.value)}
          className="h-7 text-xs pl-8"
        />
      </div>

      {/* Parameter list — Swagger-style cards */}
      <div className="space-y-1.5">
        {filtered.map(f => (
          <div key={f.name} className="rounded-md border border-border p-3 hover:bg-muted/20 transition-colors">
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-semibold text-foreground">{humanizeFieldName(f.name)}</span>
              {f.required && (
                <Badge className="text-[9px] bg-red-500/15 text-red-400 border-red-500/20 h-4 px-1">required</Badge>
              )}
              <Badge variant="outline" className="text-[9px] font-mono h-4 px-1.5">{f.type}</Badge>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-mono text-muted-foreground">{f.name}</span>
            </div>
            {f.description && (
              <p className="text-[11px] text-muted-foreground mt-1">{f.description}</p>
            )}
          </div>
        ))}
      </div>

      {filtered.length === 0 && fieldSearch && (
        <p className="text-xs text-muted-foreground text-center py-4">No parameters match "{fieldSearch}"</p>
      )}
    </div>
  )
}

// ─── Schema Tab ──────────────────────────────────────────────────────────────

function SchemaTab({ endpoint, hasExtractedSchema = false }: {
  endpoint: NonNullable<EndpointDetailSheetProps['endpoint']>
  hasExtractedSchema?: boolean
}) {
  const { data: schema, isLoading, isError } = useEndpointSchema(
    hasExtractedSchema ? endpoint.endpoint_code : undefined,
  )
  const extractMutation = useExtractSchema()
  const queryClient = useQueryClient()

  // Poll for schema after extraction is triggered
  const [extractionPending, setExtractionPending] = useState(false)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  useEffect(() => {
    if (!extractionPending) return
    pollRef.current = setInterval(async () => {
      try {
        const result = await oracleFusionApi.getSchema(endpoint.endpoint_code)
        if (result) {
          // Schema arrived — stop polling and refresh caches
          setExtractionPending(false)
          toast.success(`Schema extracted for ${endpoint.endpoint_code}`)
          void queryClient.invalidateQueries({ queryKey: ['endpointSchema', endpoint.endpoint_code] })
          void queryClient.invalidateQueries({ queryKey: ['oracle-fusion-schemas-all'] })
        }
      } catch { /* keep polling */ }
    }, 3000)
    return () => { if (pollRef.current) clearInterval(pollRef.current) }
  }, [extractionPending, endpoint.endpoint_code, queryClient])

  // Fetch Oracle configs for this endpoint's project to populate environment selector
  const { data: configsData } = useQuery({
    queryKey: ['oracle-configs-for-project', endpoint.project_id],
    queryFn: () => oracleConfigsApi.list({ project_id: endpoint.project_id!, limit: 50 }),
    enabled: !!endpoint.project_id,
    staleTime: 5 * 60 * 1000,
  })
  const oracleConfigs = configsData?.items ?? []
  const availableEnvs = useMemo(() => {
    const envs = oracleConfigs
      .filter(c => c.environment && c.username)
      .map(c => ({ env: c.environment, name: c.config_name, active: c.is_active }))
    // Deduplicate by env
    const seen = new Set<string>()
    return envs.filter(e => { if (seen.has(e.env)) return false; seen.add(e.env); return true })
  }, [oracleConfigs])

  // Default to the first active env, or the endpoint's _env, or first available
  const [selectedEnv, setSelectedEnv] = useState<string>('')
  const [schemaFieldSearch, setSchemaFieldSearch] = useState('')

  // Auto-select environment when configs load
  const defaultEnv = useMemo(() => {
    if (availableEnvs.length === 0) return ''
    // Prefer endpoint's known env
    const epEnv = endpoint._env?.toUpperCase()
    if (epEnv && availableEnvs.some(e => e.env === epEnv)) return epEnv
    // Prefer active config
    const active = availableEnvs.find(e => e.active)
    if (active) return active.env
    return availableEnvs[0].env
  }, [availableEnvs, endpoint._env])

  const effectiveEnv = selectedEnv || defaultEnv

  const hasSchema = !isError && schema
  const fieldDefs = extractFieldDefs(
    schema?.fields, schema?.required_fields, schema?.optional_fields, endpoint.field_mappings,
  )

  function handleExtract() {
    if (!effectiveEnv) {
      toast.error('No Oracle environment available. Configure one in Project Settings.')
      return
    }
    extractMutation.mutate({
      endpoint_url: endpoint.rest_endpoint_url || endpoint.soap_service_url || '',
      protocol: endpoint.protocol,
      endpoint_code: endpoint.endpoint_code,
      project_id: endpoint.project_id || null,
      oracle_environment: effectiveEnv,
      oracle_pod_url: endpoint._instanceUrl || null,
    }, {
      onSuccess: (res) => {
        if (res.extraction_success) {
          toast.success(`Schema extracted: ${res.fields_count ?? 0} fields`)
          void queryClient.invalidateQueries({ queryKey: ['endpointSchema', endpoint.endpoint_code] })
          void queryClient.invalidateQueries({ queryKey: ['oracle-fusion-schemas-all'] })
        } else if (res.celery_task_id) {
          toast.info('Schema extraction started — polling for result...')
          setExtractionPending(true)
        } else {
          toast.info(res.message || 'Schema extraction queued')
        }
      },
      onError: (err) => toast.error(err.message || 'Schema extraction failed'),
    })
  }

  if (isLoading) {
    return (
      <div className="space-y-3">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-40 w-full" />
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {/* Extraction status + trigger */}
      <div className="rounded-lg border border-border p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileJson className="w-4 h-4 text-primary" />
            <span className="text-xs font-semibold text-foreground">Schema Extraction</span>
          </div>
          {hasSchema ? (
            <Badge variant="outline" className="text-[10px] bg-emerald-500/10 text-emerald-400 border-emerald-500/20">
              <CheckCircle2 className="w-3 h-3 mr-1" /> Extracted
            </Badge>
          ) : extractionPending ? (
            <Badge variant="outline" className="text-[10px] bg-blue-500/10 text-blue-400 border-blue-500/20">
              <Loader2 className="w-3 h-3 mr-1 animate-spin" /> Extracting...
            </Badge>
          ) : (
            <Badge variant="outline" className="text-[10px] bg-amber-500/10 text-amber-400 border-amber-500/20">
              <AlertCircle className="w-3 h-3 mr-1" /> Not Extracted
            </Badge>
          )}
        </div>

        {hasSchema && (() => {
          const metadata = schema?.raw_schema?.metadata as Record<string, unknown> | undefined
          const totalResults = metadata?.total_results ?? metadata?.totalResults
          const recordCount = metadata?.record_count ?? metadata?.count
          const displayCount = totalResults ?? recordCount
          return (
            <div className="grid grid-cols-4 gap-3">
              <div className="text-center">
                <p className="text-sm font-bold text-foreground">{fieldDefs.length}</p>
                <p className="text-[10px] text-muted-foreground">Fields</p>
              </div>
              <div className="text-center">
                <p className="text-sm font-bold text-red-400">{fieldDefs.filter(f => f.required).length}</p>
                <p className="text-[10px] text-muted-foreground">Required</p>
              </div>
              <div className="text-center">
                <p className="text-sm font-bold text-muted-foreground">{fieldDefs.filter(f => !f.required).length}</p>
                <p className="text-[10px] text-muted-foreground">Optional</p>
              </div>
              <div className="text-center">
                <p className="text-sm font-bold text-blue-400">
                  {displayCount != null ? Number(displayCount).toLocaleString() : '—'}
                </p>
                <p className="text-[10px] text-muted-foreground">Records</p>
              </div>
            </div>
          )
        })()}

        {hasSchema && (
          <div className="flex items-center gap-2 flex-wrap text-[10px] text-muted-foreground">
            {schema!.schema_version && <span>v{schema!.schema_version}</span>}
            {schema!.extraction_method && <span>{'\u00b7'} {schema!.extraction_method}</span>}
            <span>{'\u00b7'} {formatDate(schema!.extraction_timestamp)}</span>
          </div>
        )}

        {/* Environment selector */}
        {availableEnvs.length > 0 ? (
          <div className="space-y-1.5">
            <p className="text-[10px] text-muted-foreground font-medium">Oracle Environment</p>
            <Select value={effectiveEnv} onValueChange={setSelectedEnv}>
              <SelectTrigger className="h-7 text-xs">
                <SelectValue placeholder="Select environment..." />
              </SelectTrigger>
              <SelectContent>
                {availableEnvs.map(e => (
                  <SelectItem key={e.env} value={e.env}>
                    {e.env}{e.active ? ' (active)' : ''} — {e.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        ) : endpoint.project_id ? (
          <div className="flex items-center gap-1.5 text-[10px] text-amber-400">
            <AlertCircle className="w-3 h-3" />
            <span>No Oracle config with credentials found for this project</span>
          </div>
        ) : (
          <div className="flex items-center gap-1.5 text-[10px] text-muted-foreground/70">
            <Info className="w-3 h-3" />
            <span>Endpoint has no project — assign it to use stored credentials</span>
          </div>
        )}

        <Button
          size="sm" variant={hasSchema ? 'outline' : 'default'}
          className="w-full gap-1.5 text-xs h-7"
          onClick={handleExtract}
          disabled={extractMutation.isPending || extractionPending || !effectiveEnv}
        >
          {extractMutation.isPending || extractionPending ? (
            <><Loader2 className="w-3.5 h-3.5 animate-spin" /> {extractionPending ? 'Waiting for worker...' : 'Submitting...'}</>
          ) : hasSchema ? (
            <><Zap className="w-3.5 h-3.5" /> Re-extract Schema</>
          ) : (
            <><Zap className="w-3.5 h-3.5" /> Extract Schema</>
          )}
        </Button>
      </div>

      {/* Fields table — flat 2D view */}
      {fieldDefs.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-foreground">Fields ({fieldDefs.length})</p>
            <Input
              placeholder="Filter fields..."
              value={schemaFieldSearch}
              onChange={e => setSchemaFieldSearch(e.target.value)}
              className="h-7 w-56 text-xs"
            />
          </div>
          <div className="rounded-md border border-border overflow-auto max-h-[600px]">
            <table className="w-full text-xs">
              <thead className="bg-muted/50 sticky top-0 z-10">
                <tr>
                  <th className="text-left px-3 py-2 font-semibold text-muted-foreground w-8">#</th>
                  <th className="text-left px-3 py-2 font-semibold text-muted-foreground">Field Name</th>
                  <th className="text-left px-3 py-2 font-semibold text-muted-foreground w-24">Type</th>
                  <th className="text-center px-3 py-2 font-semibold text-muted-foreground w-16">Req</th>
                  <th className="text-left px-3 py-2 font-semibold text-muted-foreground w-20">Max Len</th>
                  <th className="text-center px-3 py-2 font-semibold text-muted-foreground w-16">Upd</th>
                  <th className="text-left px-3 py-2 font-semibold text-muted-foreground">Description</th>
                </tr>
              </thead>
              <tbody>
                {fieldDefs
                  .filter(f => !schemaFieldSearch || f.name.toLowerCase().includes(schemaFieldSearch.toLowerCase()) || f.description.toLowerCase().includes(schemaFieldSearch.toLowerCase()))
                  .map((f, i) => {
                    // Get richer metadata from schema.fields if available
                    const meta = schema?.fields?.[f.name] as Record<string, unknown> | undefined
                    const maxLen = meta?.max_length ?? meta?.maxLength ?? ''
                    const updatable = meta?.updatable
                    return (
                      <tr key={f.name} className="border-t border-border/30 hover:bg-muted/15">
                        <td className="px-3 py-1.5 text-muted-foreground/50 tabular-nums">{i + 1}</td>
                        <td className="px-3 py-1.5 font-mono text-foreground">{f.name}</td>
                        <td className="px-3 py-1.5">
                          <Badge variant="outline" className="text-[9px] font-mono px-1.5 py-0">{f.type}</Badge>
                        </td>
                        <td className="px-3 py-1.5 text-center">
                          {f.required
                            ? <span className="text-red-400 font-bold">Yes</span>
                            : <span className="text-muted-foreground/40">—</span>}
                        </td>
                        <td className="px-3 py-1.5 text-muted-foreground tabular-nums">{maxLen ? String(maxLen) : '—'}</td>
                        <td className="px-3 py-1.5 text-center">
                          {updatable === true ? <span className="text-emerald-400">Yes</span>
                            : updatable === false ? <span className="text-muted-foreground/40">No</span>
                            : <span className="text-muted-foreground/40">—</span>}
                        </td>
                        <td className="px-3 py-1.5 text-muted-foreground truncate max-w-[300px]" title={f.description}>{f.description || '—'}</td>
                      </tr>
                    )
                  })}
              </tbody>
            </table>
          </div>
        </div>
      )}

    </div>
  )
}

// ─── Try It Tab (Request Builder) ────────────────────────────────────────────

function TryItTab({ endpoint, hasExtractedSchema = false }: {
  endpoint: NonNullable<EndpointDetailSheetProps['endpoint']>
  hasExtractedSchema?: boolean
}) {
  const { data: schema, isLoading: schemaLoading } = useEndpointSchema(hasExtractedSchema ? endpoint.endpoint_code : undefined)
  const testMutation = useTestOracleEndpoint()

  const [method, setMethod] = useState(endpoint.rest_method ?? 'GET')
  const [fields, setFields] = useState<FieldEntry[]>([])
  const [fieldsInitialized, setFieldsInitialized] = useState(false)
  const [response, setResponse] = useState<Record<string, unknown> | null>(null)
  const [jsonCopied, setJsonCopied] = useState(false)

  const fieldDefs = useMemo(() => {
    return extractFieldDefs(
      schema?.fields, schema?.required_fields, schema?.optional_fields, endpoint.field_mappings,
    )
  }, [schema, endpoint])

  // Populate field entries when defs change
  if (fieldDefs.length > 0 && !fieldsInitialized) {
    const entries: FieldEntry[] = fieldDefs.map(f => ({
      id: nextFieldId(),
      name: f.name,
      value: '',
      type: f.type,
      required: f.required,
      description: f.description,
      enabled: true,
    }))
    setFields(entries)
    setFieldsInitialized(true)
  }

  if (fieldDefs.length === 0 && !fieldsInitialized && !schemaLoading) {
    setFields([{ id: nextFieldId(), name: '', value: '', type: 'string', required: false, description: '', enabled: true }])
    setFieldsInitialized(true)
  }

  const requestBody = useMemo(() => {
    const body: Record<string, unknown> = {}
    for (const f of fields) {
      if (!f.enabled || !f.name.trim() || !f.value.trim()) continue
      const type = f.type.toLowerCase()
      if (['integer', 'number', 'decimal', 'float'].includes(type)) {
        const num = Number(f.value)
        body[f.name] = isNaN(num) ? f.value : num
      } else if (['boolean', 'bool'].includes(type)) {
        body[f.name] = f.value.toLowerCase() === 'true'
      } else {
        body[f.name] = f.value
      }
    }
    return body
  }, [fields])

  const resolvedUrl = endpoint._resolvedUrl || endpoint.rest_endpoint_url || endpoint.soap_service_url || ''

  const addField = useCallback(() => {
    setFields(prev => [...prev, {
      id: nextFieldId(), name: '', value: '', type: 'string', required: false, description: '', enabled: true,
    }])
  }, [])

  const removeField = useCallback((id: string) => {
    setFields(prev => prev.filter(f => f.id !== id))
  }, [])

  const updateField = useCallback((id: string, key: keyof FieldEntry, val: string | boolean) => {
    setFields(prev => prev.map(f => f.id === id ? { ...f, [key]: val } : f))
  }, [])

  const handleCopyJson = useCallback(() => {
    navigator.clipboard.writeText(JSON.stringify(requestBody, null, 2))
    setJsonCopied(true)
    toast.success('JSON copied')
    setTimeout(() => setJsonCopied(false), 2000)
  }, [requestBody])

  const handleSend = useCallback(() => {
    setResponse(null)
    const payload = method === 'GET' ? {} : requestBody
    testMutation.mutate(
      { endpointId: endpoint.id, payload },
      {
        onSuccess: (data) => {
          setResponse(data)
          toast.success('Request sent (describe/connectivity test)')
        },
        onError: (err) => {
          setResponse({ error: err.message, status: 'failed' })
          toast.error('Request failed')
        },
      },
    )
  }, [endpoint, method, requestBody, testMutation])

  return (
    <div className="space-y-4">
      {/* Info banner */}
      <div className="p-2.5 rounded-md bg-blue-500/10 border border-blue-500/20 flex items-start gap-2">
        <Info className="w-3.5 h-3.5 text-blue-400 mt-0.5 shrink-0" />
        <p className="text-[11px] text-blue-400">
          This sends a describe/connectivity test only. No data is sent to Oracle Fusion.
        </p>
      </div>

      {/* Method + URL bar */}
      <div className="flex items-center gap-2">
        <Select value={method} onValueChange={setMethod}>
          <SelectTrigger className="w-24 h-8 text-xs font-mono">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {['GET', 'POST', 'PUT', 'PATCH'].map(m => (
              <SelectItem key={m} value={m} className="text-xs font-mono">{m}</SelectItem>
            ))}
          </SelectContent>
        </Select>
        <div className="flex-1 px-3 py-1.5 rounded-md border border-border bg-muted/20 overflow-hidden">
          <span className="text-[11px] font-mono text-muted-foreground truncate block" title={resolvedUrl}>
            {resolvedUrl || 'No URL configured'}
          </span>
        </div>
      </div>

      {/* Fields form */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <p className="text-xs font-semibold text-foreground">
            {method === 'GET' ? 'Query Parameters' : 'Request Body'}
          </p>
          <Button variant="ghost" size="sm" className="h-6 text-[11px] gap-1 px-2" onClick={addField}>
            <Plus className="w-3 h-3" /> Add
          </Button>
        </div>

        {schemaLoading ? (
          <div className="space-y-2">
            {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-8 w-full" />)}
          </div>
        ) : (
          <div className="space-y-1.5">
            <div className="grid grid-cols-[24px_1fr_1fr_60px_28px] gap-1.5 items-center">
              <span />
              <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider px-1">Field</span>
              <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider px-1">Value</span>
              <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider px-1">Type</span>
              <span />
            </div>

            {fields.map((f) => (
              <div key={f.id} className={`grid grid-cols-[24px_1fr_1fr_60px_28px] gap-1.5 items-center ${!f.enabled ? 'opacity-40' : ''}`}>
                <input
                  type="checkbox"
                  checked={f.enabled}
                  onChange={e => updateField(f.id, 'enabled', e.target.checked)}
                  className="w-3.5 h-3.5 rounded border-border cursor-pointer accent-primary"
                />
                <Input
                  value={f.name}
                  onChange={e => updateField(f.id, 'name', e.target.value)}
                  placeholder="field_name"
                  className="h-7 text-xs font-mono"
                  disabled={!f.enabled}
                />
                <Input
                  value={f.value}
                  onChange={e => updateField(f.id, 'value', e.target.value)}
                  placeholder={f.required ? 'required' : 'value'}
                  className={`h-7 text-xs ${f.required && !f.value ? 'border-red-500/40' : ''}`}
                  disabled={!f.enabled}
                />
                <Badge variant="outline" className="text-[9px] font-mono h-5 justify-center">
                  {f.type}
                </Badge>
                <Button
                  variant="ghost" size="sm"
                  className="h-6 w-6 p-0 text-muted-foreground hover:text-red-400"
                  onClick={() => removeField(f.id)}
                >
                  <Trash2 className="w-3 h-3" />
                </Button>
              </div>
            ))}
          </div>
        )}
      </div>

      <Separator />

      {/* JSON Preview */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <p className="text-xs font-semibold text-foreground">
            {method === 'GET' ? 'Query Preview' : 'JSON Body Preview'}
          </p>
          <Button variant="ghost" size="sm" className="h-6 text-[11px] gap-1 px-2" onClick={handleCopyJson}>
            {jsonCopied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
            {jsonCopied ? 'Copied' : 'Copy'}
          </Button>
        </div>
        <div className="rounded-md border border-border bg-muted/20 p-3 font-mono text-xs leading-relaxed max-h-[200px] overflow-auto">
          <pre className="text-foreground whitespace-pre-wrap break-all">
            {Object.keys(requestBody).length > 0
              ? JSON.stringify(requestBody, null, 2)
              : <span className="text-muted-foreground italic">{'{ }'} — Fill in field values above</span>
            }
          </pre>
        </div>
      </div>

      {/* Send button */}
      <Button
        className="w-full gap-1.5 text-xs h-8"
        onClick={handleSend}
        disabled={testMutation.isPending}
      >
        {testMutation.isPending ? (
          <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Testing...</>
        ) : (
          <><Send className="w-3.5 h-3.5" /> Send {method} Request</>
        )}
      </Button>

      {/* Response */}
      {response && (
        <>
          <Separator />
          <div className="space-y-3">
            <p className="text-xs font-semibold text-foreground">Response</p>

            <div className="flex items-center gap-3 flex-wrap">
              {response.status === 'pending' && (
                <div className="flex items-center gap-1.5">
                  <Clock className="w-3.5 h-3.5 text-amber-400" />
                  <span className="text-xs text-amber-400">Task Queued</span>
                </div>
              )}
              {response.status === 'success' && (
                <div className="flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                  <span className="text-xs text-emerald-400">Success</span>
                </div>
              )}
              {(response.status === 'failed' || response.status === 'error' || !!response.error) && (
                <div className="flex items-center gap-1.5">
                  <XCircle className="w-3.5 h-3.5 text-red-400" />
                  <span className="text-xs text-red-400">{String(response.error || 'Failed')}</span>
                </div>
              )}
              {!!response.task_id && (
                <Badge variant="outline" className="text-[10px] font-mono">
                  Task: {String(response.task_id).slice(0, 8)}...
                </Badge>
              )}
            </div>

            {!!response.message && (
              <div className="p-2 rounded-md bg-blue-500/10 border border-blue-500/20">
                <p className="text-[11px] text-blue-400">{String(response.message)}</p>
              </div>
            )}

            <JsonTreeViewer data={response} maxHeight="300px" />
          </div>
        </>
      )}
    </div>
  )
}

// ─── Fetch Data Tab (navigates to Oracle Data Viewer page) ──────────────────

function FetchDataTab({ endpoint, hasExtractedSchema = false }: {
  endpoint: NonNullable<EndpointDetailSheetProps['endpoint']>
  hasExtractedSchema?: boolean
}) {
  const { setCurrentPage } = useApp()
  const { data: schema } = useEndpointSchema(hasExtractedSchema ? endpoint.endpoint_code : undefined)

  // Fetch Oracle configs for environment resolution
  const { data: configsData } = useQuery({
    queryKey: ['oracle-configs-for-project', endpoint.project_id],
    queryFn: () => oracleConfigsApi.list({ project_id: endpoint.project_id!, limit: 50 }),
    enabled: !!endpoint.project_id,
    staleTime: 5 * 60 * 1000,
  })
  const oracleConfigs = configsData?.items ?? []

  const availableEnvs = useMemo(() => {
    const envs = oracleConfigs
      .filter(c => c.environment && c.username)
      .map(c => ({ env: c.environment, name: c.config_name, active: c.is_active }))
    const seen = new Set<string>()
    return envs.filter(e => { if (seen.has(e.env)) return false; seen.add(e.env); return true })
  }, [oracleConfigs])

  const defaultEnv = useMemo(() => {
    if (availableEnvs.length === 0) return ''
    const epEnv = endpoint._env?.toUpperCase()
    if (epEnv && availableEnvs.some(e => e.env === epEnv)) return epEnv
    const active = availableEnvs.find(e => e.active)
    if (active) return active.env
    return availableEnvs[0].env
  }, [availableEnvs, endpoint._env])

  const effectiveEnv = defaultEnv

  // Get total record count from schema metadata
  const metadata = schema?.raw_schema?.metadata as Record<string, unknown> | undefined
  const metaTotalResults = metadata?.total_results ?? metadata?.totalResults
  const metaRecordCount = metadata?.record_count ?? metadata?.count
  const knownTotal = metaTotalResults ?? metaRecordCount

  const hasSchema = !!schema

  if (!hasSchema) {
    return (
      <div className="flex flex-col items-center justify-center py-12 gap-3">
        <Database className="w-10 h-10 text-muted-foreground/20" />
        <p className="text-sm text-muted-foreground">Extract the schema first to fetch data.</p>
        <p className="text-[11px] text-muted-foreground/60">Go to the Schema tab and click "Extract Schema".</p>
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {/* Endpoint info */}
      <div className="rounded-lg border border-border p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Database className="w-4 h-4 text-blue-400" />
          <span className="text-xs font-semibold text-foreground">Fetch Data from Oracle</span>
        </div>

        <div className="text-xs text-muted-foreground space-y-1.5">
          <p>
            <span className="font-medium text-foreground">Endpoint:</span>{' '}
            {endpoint.endpoint_code}
          </p>
          <p>
            <span className="font-medium text-foreground">Environment:</span>{' '}
            {effectiveEnv || <span className="text-amber-400">No environment configured</span>}
          </p>
          {knownTotal != null && (
            <p>
              <span className="font-medium text-foreground">Total Records:</span>{' '}
              {Number(knownTotal).toLocaleString()}
            </p>
          )}
        </div>
      </div>

      {/* Description */}
      <div className="rounded-lg border border-border p-4 space-y-2">
        <p className="text-xs text-muted-foreground">
          Opens the <span className="font-medium text-foreground">Oracle Data Viewer</span> where you can:
        </p>
        <ul className="text-xs text-muted-foreground space-y-1 ml-4 list-disc">
          <li>Choose how many records to fetch (100 or all)</li>
          <li>Browse data with Excel-like filtering, search, and column visibility</li>
          <li>Export to CSV</li>
          <li>Promote to a <span className="font-medium text-foreground">Reference Table</span> for cross-project lookups</li>
        </ul>
      </div>

      {/* Action button */}
      <Button
        size="sm" variant="default"
        className="w-full gap-1.5 text-xs h-9"
        onClick={() => {
          setCurrentPage('oracle-data-viewer', {
            endpoint,
            effectiveEnv,
            knownTotal: knownTotal != null ? Number(knownTotal) : null,
          })
        }}
        disabled={!effectiveEnv}
      >
        <ExternalLink className="w-3.5 h-3.5" /> Open Data Viewer
      </Button>

      {!effectiveEnv && (
        <p className="text-[11px] text-amber-400 text-center">
          Configure an Oracle environment in Project Settings to enable data fetching.
        </p>
      )}
    </div>
  )
}


// ─── Response Capture Tab ───────────────────────────────────────────────────

function ResponseCaptureTab({ endpoint, hasExtractedSchema = false }: {
  endpoint: EnrichedEndpoint
  hasExtractedSchema?: boolean
}) {
  const queryClient = useQueryClient()
  const [config, setConfig] = useState<ResponseCaptureConfig | null>(
    endpoint.response_capture_config ?? null
  )
  const [dirty, setDirty] = useState(false)
  const [autoSuggested, setAutoSuggested] = useState(false)

  // Suggest capture config from schema
  const suggestMutation = useMutation({
    mutationFn: () => oracleFusionApi.suggestCaptureConfig(endpoint.id),
    onSuccess: (data) => {
      setConfig(data.suggested_config)
      setDirty(true)
      toast.success(`Suggested ${data.suggested_config.capture_from_post.length} capture fields`)
      // Auto-save if this was triggered automatically (no existing config)
      if (!endpoint.response_capture_config) {
        oracleFusionApi.updateEndpoint(endpoint.id, { response_capture_config: data.suggested_config })
          .then(() => {
            setDirty(false)
            queryClient.invalidateQueries({ queryKey: ['oracle-fusion-endpoints'] })
            toast.success('Response capture config auto-saved')
          })
          .catch(() => { /* user can manually save */ })
      }
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Failed to suggest capture config')
    },
  })

  // Save config to endpoint
  const saveMutation = useMutation({
    mutationFn: () => oracleFusionApi.updateEndpoint(endpoint.id, { response_capture_config: config }),
    onSuccess: () => {
      setDirty(false)
      queryClient.invalidateQueries({ queryKey: ['oracle-fusion-endpoints'] })
      toast.success('Response capture config saved')
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Failed to save config')
    },
  })

  // Toggle a field's inclusion
  const toggleCaptureField = (index: number) => {
    if (!config) return
    const updated = [...config.capture_from_post]
    updated.splice(index, 1)
    setConfig({ ...config, capture_from_post: updated })
    setDirty(true)
  }

  // Toggle GET enrichment
  const toggleEnrichment = () => {
    if (!config) return
    const current = config.enrich_via_get
    setConfig({
      ...config,
      enrich_via_get: current
        ? { ...current, enabled: !current.enabled }
        : { enabled: true, id_field: null, additional_fields: [] },
    })
    setDirty(true)
  }

  // Auto-suggest capture config when schema is extracted but no config exists
  useEffect(() => {
    if (hasExtractedSchema && !config && !autoSuggested && !suggestMutation.isPending) {
      setAutoSuggested(true)
      suggestMutation.mutate()
    }
  }, [hasExtractedSchema, config, autoSuggested]) // eslint-disable-line react-hooks/exhaustive-deps

  if (!hasExtractedSchema) {
    return (
      <div className="text-center py-8 space-y-3">
        <Crosshair className="w-8 h-8 mx-auto text-muted-foreground/40" />
        <p className="text-sm text-muted-foreground">
          Extract a schema first to configure response capture.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-medium">Response Capture Configuration</h3>
          <p className="text-[11px] text-muted-foreground">
            Define which fields to capture from POST responses into a reference table.
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            size="sm" variant="outline" className="text-xs h-7 gap-1"
            onClick={() => suggestMutation.mutate()}
            disabled={suggestMutation.isPending}
          >
            {suggestMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Zap className="w-3 h-3" />}
            Auto-Suggest
          </Button>
          {dirty && (
            <Button
              size="sm" className="text-xs h-7 gap-1"
              onClick={() => saveMutation.mutate()}
              disabled={saveMutation.isPending}
            >
              {saveMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <Save className="w-3 h-3" />}
              Save
            </Button>
          )}
        </div>
      </div>

      {/* No config yet */}
      {!config && (
        <div className="border border-dashed rounded-lg p-6 text-center space-y-2">
          <Crosshair className="w-6 h-6 mx-auto text-muted-foreground/50" />
          <p className="text-xs text-muted-foreground">
            No response capture configured. Click <strong>Auto-Suggest</strong> to generate a configuration from the extracted schema.
          </p>
        </div>
      )}

      {/* Config exists */}
      {config && (
        <div className="space-y-4">
          {/* Reference Table */}
          <div className="bg-muted/30 rounded-lg p-3 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium">Reference Table</span>
              <Badge variant="outline" className="text-[10px] font-mono">
                {config.reference_table_name || 'auto-generated'}
              </Badge>
            </div>
            <div className="grid grid-cols-2 gap-2 text-[11px]">
              <div>
                <span className="text-muted-foreground">Key Column:</span>{' '}
                <span className="font-mono">{config.key_column || 'none'}</span>
              </div>
              <div>
                <span className="text-muted-foreground">Source Link:</span>{' '}
                <span className="font-mono">{config.source_record_link_column}</span>
              </div>
            </div>
          </div>

          {/* POST Capture Fields */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-medium">POST Response Fields ({config.capture_from_post.length})</h4>
            </div>
            {config.capture_from_post.length === 0 ? (
              <p className="text-[11px] text-muted-foreground italic">No fields selected for capture.</p>
            ) : (
              <div className="border rounded-lg overflow-hidden">
                <table className="w-full text-[11px]">
                  <thead>
                    <tr className="bg-muted/50">
                      <th className="text-left px-2 py-1.5 font-medium">Response Path</th>
                      <th className="text-left px-2 py-1.5 font-medium">Column</th>
                      <th className="text-left px-2 py-1.5 font-medium">Type</th>
                      <th className="text-center px-2 py-1.5 font-medium">Key</th>
                      <th className="text-center px-2 py-1.5 font-medium w-8"></th>
                    </tr>
                  </thead>
                  <tbody>
                    {config.capture_from_post.map((field, idx) => (
                      <tr key={idx} className="border-t">
                        <td className="px-2 py-1 font-mono">{field.response_path}</td>
                        <td className="px-2 py-1 font-mono">{field.column_name}</td>
                        <td className="px-2 py-1">{field.data_type}</td>
                        <td className="px-2 py-1 text-center">
                          {field.is_key && <CheckCircle2 className="w-3 h-3 text-green-500 mx-auto" />}
                        </td>
                        <td className="px-2 py-1 text-center">
                          <button
                            className="text-muted-foreground hover:text-destructive"
                            onClick={() => toggleCaptureField(idx)}
                            title="Remove field"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* GET Enrichment */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-medium">GET Enrichment</h4>
              <Button
                size="sm" variant="ghost" className="text-[10px] h-6 px-2"
                onClick={toggleEnrichment}
              >
                {config.enrich_via_get?.enabled ? 'Disable' : 'Enable'}
              </Button>
            </div>
            {config.enrich_via_get?.enabled ? (
              <div className="bg-muted/30 rounded-lg p-3 space-y-2">
                <div className="text-[11px]">
                  <span className="text-muted-foreground">ID Field for GET:</span>{' '}
                  <span className="font-mono">{config.enrich_via_get.id_field || 'not set'}</span>
                </div>
                <p className="text-[11px] text-muted-foreground">
                  After POST, a background thread will GET /{'{'}id{'}'} to fetch{' '}
                  {config.enrich_via_get.additional_fields.length} additional field(s) into the reference table.
                </p>
                {config.enrich_via_get.additional_fields.length > 0 && (
                  <div className="border rounded overflow-hidden mt-1">
                    <table className="w-full text-[11px]">
                      <thead>
                        <tr className="bg-muted/50">
                          <th className="text-left px-2 py-1 font-medium">Field</th>
                          <th className="text-left px-2 py-1 font-medium">Column</th>
                        </tr>
                      </thead>
                      <tbody>
                        {config.enrich_via_get.additional_fields.slice(0, 10).map((f, i) => (
                          <tr key={i} className="border-t">
                            <td className="px-2 py-0.5 font-mono">{f.response_path}</td>
                            <td className="px-2 py-0.5 font-mono">{f.column_name}</td>
                          </tr>
                        ))}
                        {config.enrich_via_get.additional_fields.length > 10 && (
                          <tr className="border-t">
                            <td colSpan={2} className="px-2 py-0.5 text-muted-foreground italic">
                              ...and {config.enrich_via_get.additional_fields.length - 10} more
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-[11px] text-muted-foreground italic">
                GET enrichment disabled. Enable to fetch additional fields after POST.
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

// ─── Load Table Tab ─────────────────────────────────────────────────────────

function LoadTableTab({ endpoint, hasExtractedSchema = false, pageProjectId }: {
  endpoint: EnrichedEndpoint
  hasExtractedSchema?: boolean
  pageProjectId?: string | null
}) {
  const queryClient = useQueryClient()
  const [ddlPreview, setDdlPreview] = useState<string | null>(null)
  const [previewColumns, setPreviewColumns] = useState<number>(0)
  const [previewTableName, setPreviewTableName] = useState<string>('')
  const [selectedProjectId, setSelectedProjectId] = useState<string>('')

  // Effective project_id: page-level header > inline selector
  // pageProjectId comes from the page's project filter dropdown
  // NOTE: endpoint.project_id is NOT used — it represents which project
  // discovered/owns the endpoint, not which project should own the load table.
  const effectiveProjectId = pageProjectId || selectedProjectId || ''

  // Fetch projects for inline selector (only when no page-level project selected)
  const needsInlineSelector = !pageProjectId
  const { data: projectsResp } = useQuery({
    queryKey: ['projects-list-for-load-table'],
    queryFn: () => projectsApi.list({ limit: 100 }),
    enabled: needsInlineSelector,
    staleTime: 60_000,
  })

  // Fetch existing load tables for this endpoint + project
  const { data: existingTablesResp, isLoading: loadingExisting } = useQuery({
    queryKey: ['load-tables', 'by-endpoint', endpoint.id, effectiveProjectId],
    queryFn: () => loadTablesApi.list({
      endpoint_id: endpoint.id,
      ...(effectiveProjectId ? { project_id: effectiveProjectId } : {}),
    }),
    enabled: !!endpoint.id,
    staleTime: 30_000,
  })
  const existingTables: LoadTableDefinitionResponse[] =
    existingTablesResp?.items ?? (existingTablesResp as unknown as LoadTableDefinitionResponse[]) ?? []

  // Preview DDL mutation
  const previewMutation = useMutation({
    mutationFn: () => loadTablesApi.preview(endpoint.id),
    onSuccess: (data) => {
      if (data && data.success) {
        setDdlPreview(data.ddl)
        setPreviewColumns(data.column_count)
        setPreviewTableName(data.table_name)
        toast.success(`Preview: ${data.column_count} columns → ${data.table_name}`)
      } else {
        toast.error(data?.error_message || 'Preview failed')
      }
    },
    onError: (err: Error) => toast.error(err.message),
  })

  // Generate load table mutation
  const generateMutation = useMutation({
    mutationFn: () => {
      if (!effectiveProjectId) throw new Error('Select a project before generating a load table')
      return loadTablesApi.generate({
        endpoint_id: endpoint.id,
        project_id: effectiveProjectId,
      })
    },
    onSuccess: (data) => {
      if (data.success) {
        toast.success(`Load table "${data.table_name}" created with ${data.column_count} columns`)
        setDdlPreview(data.generated_ddl ?? null)
        queryClient.invalidateQueries({ queryKey: ['load-tables'] })
      } else {
        toast.error(data.error_message || 'Generation failed')
      }
    },
    onError: (err: Error) => toast.error(err.message),
  })

  if (!hasExtractedSchema) {
    return (
      <div className="text-center py-8 space-y-3">
        <Table2 className="w-8 h-8 mx-auto text-muted-foreground/40" />
        <p className="text-sm text-muted-foreground">
          Extract a schema first to generate a load table.
        </p>
        <p className="text-[11px] text-muted-foreground/60">
          Go to the <strong>Schema</strong> tab and click "Extract Schema", then come back here.
        </p>
      </div>
    )
  }

  const method = endpoint.rest_method ?? 'GET'

  return (
    <div className="space-y-5">
      {/* Info banner */}
      <div className="p-2.5 rounded-md bg-blue-500/10 border border-blue-500/20 flex items-start gap-2">
        <Info className="w-3.5 h-3.5 text-blue-400 mt-0.5 shrink-0" />
        <div className="text-[11px] text-blue-400 space-y-0.5">
          <p>
            Generate a <strong>load table</strong> in the Client Data DB from this endpoint's extracted schema.
            The load table stores data prepared for Oracle Fusion {method} operations.
          </p>
          {method === 'POST' && (
            <p>Only writable (POST-insertable) fields are included.</p>
          )}
        </div>
      </div>

      {/* Project selector (when no page-level project selected) */}
      {needsInlineSelector && (
        <div className="p-2.5 rounded-md bg-amber-500/10 border border-amber-500/20 space-y-2">
          <div className="flex items-start gap-2">
            <AlertCircle className="w-3.5 h-3.5 text-amber-400 mt-0.5 shrink-0" />
            <p className="text-[11px] text-amber-400">
              Select a project to scope the load table:
            </p>
          </div>
          <Select value={selectedProjectId} onValueChange={setSelectedProjectId}>
            <SelectTrigger className="h-8 text-xs">
              <SelectValue placeholder="Select project..." />
            </SelectTrigger>
            <SelectContent>
              {(projectsResp?.items ?? []).map((p: ProjectResponse) => (
                <SelectItem key={p.id} value={p.id}>{p.project_name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      )}

      {/* Existing load tables */}
      {loadingExisting ? (
        <Skeleton className="h-20 w-full" />
      ) : existingTables.length > 0 ? (
        <div className="space-y-2">
          <h4 className="text-xs font-semibold text-foreground">
            Existing Load Tables ({existingTables.length})
          </h4>
          <div className="border rounded-lg overflow-hidden">
            <table className="w-full text-[11px]">
              <thead>
                <tr className="bg-muted/50">
                  <th className="text-left px-3 py-1.5 font-medium">Table Name</th>
                  <th className="text-center px-3 py-1.5 font-medium">Columns</th>
                  <th className="text-center px-3 py-1.5 font-medium">Status</th>
                  <th className="text-left px-3 py-1.5 font-medium">Created</th>
                </tr>
              </thead>
              <tbody>
                {existingTables.map(t => (
                  <tr key={t.id} className="border-t border-border/30 hover:bg-muted/15">
                    <td className="px-3 py-1.5 font-mono text-foreground">{t.table_name}</td>
                    <td className="px-3 py-1.5 text-center tabular-nums">{t.column_count}</td>
                    <td className="px-3 py-1.5 text-center">
                      <Badge
                        variant="outline"
                        className={`text-[9px] ${
                          t.is_active
                            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                            : 'bg-muted text-muted-foreground'
                        }`}
                      >
                        {t.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </td>
                    <td className="px-3 py-1.5 text-muted-foreground">
                      {new Date(t.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="border border-dashed rounded-lg p-6 text-center space-y-2">
          <Database className="w-6 h-6 mx-auto text-muted-foreground/50" />
          <p className="text-xs text-muted-foreground">
            No load table generated yet for this endpoint.
          </p>
        </div>
      )}

      {/* Action buttons */}
      <div className="flex gap-2">
        <Button
          size="sm" variant="outline"
          className="flex-1 gap-1.5 text-xs h-8"
          onClick={() => previewMutation.mutate()}
          disabled={previewMutation.isPending}
        >
          {previewMutation.isPending ? (
            <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Generating Preview...</>
          ) : (
            <><Eye className="w-3.5 h-3.5" /> Preview DDL</>
          )}
        </Button>
        <Button
          size="sm" variant="default"
          className="flex-1 gap-1.5 text-xs h-8"
          onClick={() => generateMutation.mutate()}
          disabled={generateMutation.isPending || !effectiveProjectId}
        >
          {generateMutation.isPending ? (
            <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Creating...</>
          ) : (
            <><Database className="w-3.5 h-3.5" /> Generate Load Table</>
          )}
        </Button>
      </div>

      {/* DDL Preview */}
      {ddlPreview && (
        <>
          <Separator />
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-semibold text-foreground">
                DDL Preview{previewTableName ? ` — ${previewTableName}` : ''}{previewColumns ? ` (${previewColumns} columns)` : ''}
              </h4>
              <Button
                variant="ghost" size="sm" className="h-6 text-[11px] gap-1 px-2"
                onClick={() => {
                  navigator.clipboard.writeText(ddlPreview)
                  toast.success('DDL copied')
                }}
              >
                <Copy className="w-3 h-3" /> Copy
              </Button>
            </div>
            <div className="rounded-md border border-border bg-muted/20 p-3 font-mono text-[11px] leading-relaxed max-h-[400px] overflow-auto whitespace-pre-wrap">
              {ddlPreview}
            </div>
          </div>
        </>
      )}
    </div>
  )
}

