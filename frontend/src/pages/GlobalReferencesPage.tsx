/**
 * GlobalReferencesPage — Browse platform-wide reference tables.
 *
 * Two views:
 *   1. Table list — cards showing all ref_global_* tables with row counts
 *   2. Data view — drill into a table with OracleDataGrid, search, and pagination
 *
 * Also includes a Validation panel for postal codes, tax IDs, and phone numbers.
 */
import { useState } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import {
  ArrowLeft, Database, Globe, Search, Shield,
  CheckCircle2, XCircle, Phone, Mail, MapPin,
} from 'lucide-react'
import OracleDataGrid from '@/components/OracleDataGrid'
import {
  useGlobalRefTables,
  useGlobalRefTableData,
  useGlobalRefSearch,
  useValidatePostalCode,
  useValidateTaxId,
  useValidatePhone,
} from '@/hooks/useGlobalReferences'
import type { GlobalRefTableInfo, ValidationResponse } from '@/lib/global-references-api'

// ─── Icon mapping per table ──────────────────────────────────────────────────

const TABLE_ICONS: Record<string, React.ElementType> = {
  ref_global_country: Globe,
  ref_global_currency: Database,
  ref_global_language: Database,
  ref_global_subdivision: MapPin,
  ref_global_phone_format: Phone,
  ref_global_postal_format: Mail,
  ref_global_tax_id_format: Shield,
  ref_global_uom: Database,
  ref_global_industry_code: Database,
}

const TABLE_COLORS: Record<string, string> = {
  ref_global_country: 'text-blue-400',
  ref_global_currency: 'text-emerald-400',
  ref_global_language: 'text-violet-400',
  ref_global_subdivision: 'text-amber-400',
  ref_global_phone_format: 'text-cyan-400',
  ref_global_postal_format: 'text-orange-400',
  ref_global_tax_id_format: 'text-rose-400',
  ref_global_uom: 'text-teal-400',
  ref_global_industry_code: 'text-lime-400',
}

// ─── Main Page ───────────────────────────────────────────────────────────────

export default function GlobalReferencesPage() {
  const [selectedTable, setSelectedTable] = useState<GlobalRefTableInfo | null>(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [page, setPage] = useState(0)
  const pageSize = 100

  // Table list query
  const { data: tablesData, isLoading: tablesLoading } = useGlobalRefTables()
  const tables = tablesData?.tables ?? []

  // Data query (when a table is selected)
  const {
    data: tableData,
    isLoading: dataLoading,
  } = useGlobalRefTableData(
    searchQuery ? undefined : selectedTable?.table_name,
    page * pageSize,
    pageSize,
  )

  // Search query
  const {
    data: searchData,
    isLoading: searchLoading,
  } = useGlobalRefSearch(
    searchQuery ? selectedTable?.table_name : undefined,
    searchQuery,
    200,
  )

  const displayData = searchQuery ? searchData : tableData
  const isLoading = searchQuery ? searchLoading : dataLoading

  // Total row count (for header)
  const totalTables = tables.length
  const totalRows = tables.reduce((sum, t) => sum + t.row_count, 0)

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          {selectedTable && (
            <Button
              variant="ghost"
              size="icon"
              onClick={() => { setSelectedTable(null); setSearchQuery(''); setPage(0) }}
            >
              <ArrowLeft className="w-4 h-4" />
            </Button>
          )}
          <div>
            <h1 className="text-xl font-semibold tracking-tight">
              {selectedTable ? selectedTable.display_name : 'Global Reference Data'}
            </h1>
            <p className="text-xs text-muted-foreground mt-0.5">
              {selectedTable
                ? `${selectedTable.table_name} - ${selectedTable.row_count} records`
                : `${totalTables} tables - ${totalRows.toLocaleString()} total records`}
            </p>
          </div>
        </div>

        {selectedTable && (
          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
              <Input
                placeholder="Search..."
                value={searchQuery}
                onChange={e => { setSearchQuery(e.target.value); setPage(0) }}
                className="pl-8 h-8 w-60 text-xs"
              />
            </div>
          </div>
        )}
      </div>

      {/* Table list view */}
      {!selectedTable && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {tablesLoading
            ? Array.from({ length: 9 }).map((_, i) => (
                <Skeleton key={i} className="h-28 rounded-lg" />
              ))
            : tables.map(table => {
                const Icon = TABLE_ICONS[table.table_name] ?? Database
                const color = TABLE_COLORS[table.table_name] ?? 'text-muted-foreground'
                return (
                  <button
                    key={table.table_name}
                    onClick={() => setSelectedTable(table)}
                    className="text-left border rounded-lg p-4 hover:bg-muted/40 transition-colors group"
                  >
                    <div className="flex items-start gap-3">
                      <div className={`p-2 rounded-md bg-muted/60 ${color}`}>
                        <Icon className="w-4 h-4" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-sm group-hover:text-primary transition-colors">
                          {table.display_name}
                        </div>
                        <div className="text-[11px] text-muted-foreground mt-0.5 truncate">
                          {table.table_name}
                        </div>
                        <div className="text-[11px] text-muted-foreground mt-1">
                          {table.description}
                        </div>
                      </div>
                      <Badge variant="outline" className="text-[10px] shrink-0">
                        {table.row_count.toLocaleString()}
                      </Badge>
                    </div>
                  </button>
                )
              })}
        </div>
      )}

      {/* Validation panel (always visible on table list) */}
      {!selectedTable && <ValidationPanel />}

      {/* Data grid view */}
      {selectedTable && (
        <div className="border rounded-lg overflow-hidden" style={{ height: 'calc(100vh - 180px)' }}>
          <OracleDataGrid
            rows={displayData?.rows ?? []}
            columns={displayData?.columns}
            totalRows={displayData?.total ?? 0}
            isLoading={isLoading}
            showRowNumbers
            serverPagination={!searchQuery}
            serverPage={page + 1}
            serverPageSize={pageSize}
            onServerPageChange={(newPage: number) => {
              setPage(newPage - 1)
            }}
          />
        </div>
      )}
    </div>
  )
}


// ─── Validation Panel ────────────────────────────────────────────────────────

function ValidationPanel() {
  const [validationType, setValidationType] = useState<'postal' | 'taxid' | 'phone'>('postal')
  const [countryCode, setCountryCode] = useState('US')
  const [value, setValue] = useState('')
  const [taxIdType, setTaxIdType] = useState('SSN')
  const [result, setResult] = useState<ValidationResponse | null>(null)

  const postalMutation = useValidatePostalCode()
  const taxIdMutation = useValidateTaxId()
  const phoneMutation = useValidatePhone()

  const handleValidate = () => {
    if (!value.trim()) return

    if (validationType === 'postal') {
      postalMutation.mutate(
        { countryCode, postalCode: value },
        { onSuccess: setResult },
      )
    } else if (validationType === 'taxid') {
      taxIdMutation.mutate(
        { countryCode, taxIdType, taxIdValue: value },
        { onSuccess: setResult },
      )
    } else {
      phoneMutation.mutate(
        { countryCode, phoneNumber: value },
        { onSuccess: setResult },
      )
    }
  }

  const isPending = postalMutation.isPending || taxIdMutation.isPending || phoneMutation.isPending

  return (
    <div className="border rounded-lg p-4 space-y-3">
      <div className="flex items-center gap-2 text-sm font-medium">
        <Shield className="w-4 h-4 text-primary" />
        Validation Tool
      </div>

      <div className="flex flex-wrap gap-2">
        {(['postal', 'taxid', 'phone'] as const).map(type => (
          <Button
            key={type}
            variant={validationType === type ? 'default' : 'outline'}
            size="sm"
            className="text-xs h-7"
            onClick={() => { setValidationType(type); setResult(null) }}
          >
            {type === 'postal' ? 'Postal Code' : type === 'taxid' ? 'Tax ID' : 'Phone'}
          </Button>
        ))}
      </div>

      <div className="flex items-end gap-2">
        <div className="space-y-1">
          <label className="text-[11px] text-muted-foreground">Country (ISO alpha-2)</label>
          <Input
            value={countryCode}
            onChange={e => setCountryCode(e.target.value.toUpperCase())}
            className="h-8 w-20 text-xs uppercase"
            maxLength={2}
          />
        </div>

        {validationType === 'taxid' && (
          <div className="space-y-1">
            <label className="text-[11px] text-muted-foreground">Tax ID Type</label>
            <Input
              value={taxIdType}
              onChange={e => setTaxIdType(e.target.value.toUpperCase())}
              className="h-8 w-24 text-xs uppercase"
              placeholder="SSN, PAN..."
            />
          </div>
        )}

        <div className="flex-1 space-y-1">
          <label className="text-[11px] text-muted-foreground">
            {validationType === 'postal' ? 'Postal Code' : validationType === 'taxid' ? 'Tax ID Value' : 'Phone Number'}
          </label>
          <Input
            value={value}
            onChange={e => setValue(e.target.value)}
            className="h-8 text-xs"
            placeholder={
              validationType === 'postal' ? '10001' : validationType === 'taxid' ? 'ABCDE1234F' : '+1 555 123 4567'
            }
            onKeyDown={e => e.key === 'Enter' && handleValidate()}
          />
        </div>

        <Button size="sm" className="h-8 text-xs" onClick={handleValidate} disabled={isPending}>
          Validate
        </Button>
      </div>

      {result && (
        <div className={`flex items-start gap-2 p-3 rounded-md text-xs ${
          result.valid
            ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
            : 'bg-red-500/10 text-red-400 border border-red-500/20'
        }`}>
          {result.valid
            ? <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0" />
            : <XCircle className="w-4 h-4 mt-0.5 shrink-0" />}
          <div className="space-y-1">
            <div className="font-medium">{result.message}</div>
            {result.expected_format && (
              <div className="text-[11px] opacity-80">
                Expected format: <code className="bg-background/40 px-1 rounded">{result.expected_format}</code>
              </div>
            )}
            {result.regex_used && (
              <div className="text-[11px] opacity-80">
                Regex: <code className="bg-background/40 px-1 rounded">{result.regex_used}</code>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
