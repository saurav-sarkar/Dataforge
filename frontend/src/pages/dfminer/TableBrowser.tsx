// ============================================================================
// DFMiner — Table Browser
// Browse Oracle Fusion tables organized by module with descriptions.
// Click table → generates SELECT * FROM <table> query
// ============================================================================

import { useState, useMemo } from 'react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import {
  Search, Table2, ChevronRight, ChevronDown, Copy, Play,
} from 'lucide-react'
import { toast } from 'sonner'

interface FusionTable {
  name: string
  rest_resource?: string
  api_family?: string
  description: string
}

interface TableModule {
  id: string
  label: string
  prefix: string
  tables: FusionTable[]
}

const FUSION_TABLES: TableModule[] = [
  {
    id: 'ap',
    label: 'Payables (AP)',
    prefix: 'AP_',
    tables: [
      { name: 'AP_SUPPLIERS', rest_resource: 'suppliers', api_family: 'fscmRestApi', description: 'Supplier master records' },
      { name: 'AP_INVOICES_ALL', rest_resource: 'invoices', api_family: 'fscmRestApi', description: 'AP invoice headers' },
      { name: 'AP_INVOICE_LINES_ALL', rest_resource: 'invoiceLines', api_family: 'fscmRestApi', description: 'AP invoice line items' },
      { name: 'AP_PAYMENTS_ALL', rest_resource: 'payments', api_family: 'fscmRestApi', description: 'Payment disbursements' },
      { name: 'AP_PAYMENT_SCHEDULES_ALL', rest_resource: 'paymentSchedules', api_family: 'fscmRestApi', description: 'Payment schedules' },
    ],
  },
  {
    id: 'po',
    label: 'Procurement (PO)',
    prefix: 'PO_',
    tables: [
      { name: 'PO_HEADERS_ALL', rest_resource: 'purchaseOrders', api_family: 'fscmRestApi', description: 'Purchase order headers' },
      { name: 'PO_LINES_ALL', rest_resource: 'purchaseOrderLines', api_family: 'fscmRestApi', description: 'Purchase order lines' },
      { name: 'POR_REQUISITION_HEADERS_ALL', rest_resource: 'requisitions', api_family: 'fscmRestApi', description: 'Purchase requisitions' },
      { name: 'POR_REQUISITION_LINES_ALL', rest_resource: 'requisitionLines', api_family: 'fscmRestApi', description: 'Requisition line items' },
      { name: 'POZ_SUPPLIERS', rest_resource: 'suppliers', api_family: 'fscmRestApi', description: 'Supplier records (alt view)' },
      { name: 'POZ_SUPPLIER_SITES_ALL', rest_resource: 'supplierSites', api_family: 'fscmRestApi', description: 'Supplier site addresses' },
      { name: 'POZ_SUPPLIER_CONTACTS', rest_resource: 'supplierContacts', api_family: 'fscmRestApi', description: 'Supplier contacts' },
    ],
  },
  {
    id: 'ar',
    label: 'Receivables (AR)',
    prefix: 'AR_',
    tables: [
      { name: 'RA_CUSTOMER_TRX_ALL', rest_resource: 'receivablesInvoices', api_family: 'fscmRestApi', description: 'AR invoices and transactions' },
      { name: 'AR_CASH_RECEIPTS_ALL', rest_resource: 'standardReceipts', api_family: 'fscmRestApi', description: 'Cash receipt records' },
      { name: 'AR_PAYMENT_SCHEDULES_ALL', rest_resource: 'arPaymentSchedules', api_family: 'fscmRestApi', description: 'AR payment schedules' },
      { name: 'HZ_CUST_ACCOUNTS', rest_resource: 'customerAccounts', api_family: 'fscmRestApi', description: 'Customer accounts' },
      { name: 'HZ_CUST_ACCT_SITES_ALL', rest_resource: 'customerAccountSites', api_family: 'fscmRestApi', description: 'Customer account sites' },
    ],
  },
  {
    id: 'gl',
    label: 'General Ledger (GL)',
    prefix: 'GL_',
    tables: [
      { name: 'GL_JE_HEADERS', rest_resource: 'journalEntries', api_family: 'fscmRestApi', description: 'Journal entry headers' },
      { name: 'GL_JE_LINES', rest_resource: 'journalEntryLines', api_family: 'fscmRestApi', description: 'Journal entry lines' },
      { name: 'GL_BALANCES', rest_resource: 'generalLedgerBalances', api_family: 'fscmRestApi', description: 'Account balances' },
      { name: 'GL_CODE_COMBINATIONS', rest_resource: 'glCodeCombinations', api_family: 'fscmRestApi', description: 'Chart of accounts combinations' },
      { name: 'GL_LEDGERS', rest_resource: 'ledgers', api_family: 'fscmRestApi', description: 'Ledger definitions' },
      { name: 'GL_PERIODS', rest_resource: 'accountingPeriods', api_family: 'fscmRestApi', description: 'Accounting period calendar' },
    ],
  },
  {
    id: 'tca',
    label: 'Trading Community (TCA)',
    prefix: 'HZ_',
    tables: [
      { name: 'HZ_PARTIES', rest_resource: 'tradingCommunityParties', api_family: 'crmRestApi', description: 'Party master (customers, orgs, people)' },
      { name: 'HZ_PARTY_SITES', rest_resource: 'tradingCommunityPartySites', api_family: 'crmRestApi', description: 'Party site addresses' },
      { name: 'HZ_LOCATIONS', rest_resource: 'locations', api_family: 'fscmRestApi', description: 'Physical address locations' },
      { name: 'HZ_CONTACT_POINTS', rest_resource: 'contactPoints', api_family: 'fscmRestApi', description: 'Phone, email, URL contact points' },
    ],
  },
  {
    id: 'inv',
    label: 'Inventory (INV)',
    prefix: 'INV_',
    tables: [
      { name: 'EGP_SYSTEM_ITEMS_B', rest_resource: 'inventoryItems', api_family: 'fscmRestApi', description: 'Item/product master' },
      { name: 'INV_ORG_PARAMETERS', rest_resource: 'inventoryOrganizations', api_family: 'fscmRestApi', description: 'Inventory organization setup' },
      { name: 'INV_ONHAND_QUANTITIES_DETAIL', rest_resource: 'inventoryOnhandBalances', api_family: 'fscmRestApi', description: 'On-hand balances' },
    ],
  },
  {
    id: 'om',
    label: 'Order Management',
    prefix: 'DOO_',
    tables: [
      { name: 'DOO_HEADERS_ALL', rest_resource: 'salesOrders', api_family: 'fscmRestApi', description: 'Sales order headers' },
      { name: 'DOO_LINES_ALL', rest_resource: 'salesOrderLines', api_family: 'fscmRestApi', description: 'Sales order lines' },
    ],
  },
  {
    id: 'ppm',
    label: 'Projects (PPM)',
    prefix: 'PJF_',
    tables: [
      { name: 'PJF_PROJECTS_ALL_B', rest_resource: 'projects', api_family: 'fscmRestApi', description: 'Project headers' },
      { name: 'PJF_TASKS_B', rest_resource: 'projectTasks', api_family: 'fscmRestApi', description: 'Project task breakdown' },
    ],
  },
  {
    id: 'fa',
    label: 'Fixed Assets (FA)',
    prefix: 'FA_',
    tables: [
      { name: 'FA_ADDITIONS_B', rest_resource: 'fixedAssets', api_family: 'fscmRestApi', description: 'Asset addition records' },
      { name: 'FA_BOOKS', rest_resource: 'assetBooks', api_family: 'fscmRestApi', description: 'Asset book configurations' },
    ],
  },
  {
    id: 'hcm',
    label: 'Human Capital (HCM)',
    prefix: 'PER_',
    tables: [
      { name: 'PER_ALL_PEOPLE_F', rest_resource: 'workers', api_family: 'hcmRestApi', description: 'Employee / worker records' },
      { name: 'PER_DEPARTMENTS', rest_resource: 'departments', api_family: 'hcmRestApi', description: 'Department definitions' },
      { name: 'PER_JOBS', rest_resource: 'jobs', api_family: 'hcmRestApi', description: 'Job definitions' },
      { name: 'PER_POSITIONS', rest_resource: 'positions', api_family: 'hcmRestApi', description: 'Position definitions' },
      { name: 'PER_GRADES', rest_resource: 'grades', api_family: 'hcmRestApi', description: 'Grade definitions' },
      { name: 'PER_LOCATIONS', rest_resource: 'locations', api_family: 'hcmRestApi', description: 'Work location definitions' },
      { name: 'HR_ORGANIZATION_UNITS', rest_resource: 'organizations', api_family: 'hcmRestApi', description: 'Org hierarchy units' },
    ],
  },
  {
    id: 'setup',
    label: 'Setup & Reference',
    prefix: 'FND_',
    tables: [
      { name: 'FND_LOOKUP_VALUES', rest_resource: 'lookups', api_family: 'fscmRestApi', description: 'Lookup codes and values' },
      { name: 'FND_CURRENCIES', rest_resource: 'currencies', api_family: 'fscmRestApi', description: 'Currency definitions' },
      { name: 'FND_TERRITORIES_TL', rest_resource: 'territories', api_family: 'fscmRestApi', description: 'Country / territory reference' },
    ],
  },
]

interface TableBrowserProps {
  onSelect: (sql: string) => void
  onRun: (sql: string) => void
}

export default function TableBrowser({ onSelect, onRun }: TableBrowserProps) {
  const [search, setSearch] = useState('')
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})

  const toggle = (id: string) => {
    setExpanded(prev => ({ ...prev, [id]: !prev[id] }))
  }

  const searchLower = search.toLowerCase()

  const filtered = useMemo(() =>
    FUSION_TABLES.map(mod => ({
      ...mod,
      tables: mod.tables.filter(t =>
        !search ||
        t.name.toLowerCase().includes(searchLower) ||
        t.description.toLowerCase().includes(searchLower) ||
        (t.rest_resource ?? '').toLowerCase().includes(searchLower) ||
        mod.label.toLowerCase().includes(searchLower)
      ),
    })).filter(mod => mod.tables.length > 0),
    [search, searchLower],
  )

  const totalTables = FUSION_TABLES.reduce((sum, mod) => sum + mod.tables.length, 0)

  return (
    <div className="flex flex-col h-full">
      {/* Search */}
      <div className="p-2 border-b border-border">
        <div className="relative">
          <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <Input
            placeholder={`Search ${totalTables} tables...`}
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="h-7 pl-7 text-xs"
          />
        </div>
      </div>

      {/* Table list */}
      <ScrollArea className="flex-1">
        <div className="p-1">
          {filtered.map(mod => {
            const isOpen = expanded[mod.id] ?? (search.length > 0)

            return (
              <div key={mod.id} className="mb-0.5">
                {/* Module header */}
                <button
                  className="w-full flex items-center gap-1.5 px-2 py-1.5 text-xs font-medium rounded hover:bg-muted/50 transition-colors"
                  onClick={() => toggle(mod.id)}
                >
                  {isOpen ? (
                    <ChevronDown className="w-3 h-3 text-muted-foreground" />
                  ) : (
                    <ChevronRight className="w-3 h-3 text-muted-foreground" />
                  )}
                  <Table2 className="w-3.5 h-3.5 text-muted-foreground" />
                  <span className="flex-1 text-left">{mod.label}</span>
                  <Badge variant="secondary" className="text-[9px] px-1 py-0 h-4">
                    {mod.tables.length}
                  </Badge>
                </button>

                {/* Tables */}
                {isOpen && (
                  <div className="ml-3 border-l border-border/50 pl-1">
                    {mod.tables.map(t => (
                      <div
                        key={t.name}
                        className="group flex items-start gap-1 px-2 py-1.5 rounded hover:bg-muted/50 transition-colors cursor-pointer"
                        onClick={() => onSelect(`SELECT * FROM ${t.name}`)}
                        title={`Click to load • REST: ${t.api_family}/${t.rest_resource}`}
                      >
                        <Table2 className="w-3 h-3 text-muted-foreground mt-0.5 flex-shrink-0" />
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-1.5">
                            <span className="text-[11px] font-mono font-medium truncate">{t.name}</span>
                          </div>
                          <p className="text-[10px] text-muted-foreground line-clamp-1">{t.description}</p>
                        </div>
                        <div className="flex gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0">
                          <button
                            className="p-0.5 rounded hover:bg-muted"
                            onClick={e => {
                              e.stopPropagation()
                              navigator.clipboard.writeText(t.name)
                              toast.success(`Copied ${t.name}`)
                            }}
                            title="Copy table name"
                          >
                            <Copy className="w-3 h-3" />
                          </button>
                          <button
                            className="p-0.5 rounded hover:bg-muted text-emerald-400"
                            onClick={e => {
                              e.stopPropagation()
                              onRun(`SELECT * FROM ${t.name}`)
                            }}
                            title="Run SELECT *"
                          >
                            <Play className="w-3 h-3" />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )
          })}

          {filtered.length === 0 && (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <Search className="w-6 h-6 mb-2 opacity-30" />
              <p className="text-xs">No tables match "{search}"</p>
            </div>
          )}
        </div>
      </ScrollArea>
    </div>
  )
}
