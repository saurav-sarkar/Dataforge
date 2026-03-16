// ============================================================================
// DFMiner — Query Templates
// Pre-built queries organized by Oracle Fusion module for non-SQL users
// ============================================================================

import { useState, useMemo } from 'react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import {
  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,
} from '@/components/ui/tooltip'
import {
  Search, FileText, ChevronRight, ChevronDown,
  Truck, Users, Receipt, Landmark, Package, FolderKanban,
  Building2, Coins, ClipboardList, BarChart3,
  CheckCircle2, AlertTriangle,
} from 'lucide-react'
import { useDFMinerSchemaTables } from '@/hooks/useDFMiner'
import FusionExtractionTemplates from './FusionExtractionTemplates'

interface QueryTemplate {
  id: string
  name: string
  description: string
  sql: string
  tags?: string[]
}

interface TemplateCategory {
  id: string
  label: string
  icon: React.ElementType
  color: string
  templates: QueryTemplate[]
}

const TEMPLATE_CATEGORIES: TemplateCategory[] = [
  {
    id: 'procurement',
    label: 'Procurement',
    icon: ClipboardList,
    color: 'text-blue-400',
    templates: [
      {
        id: 'po-all',
        name: 'Purchase Orders',
        description: 'All purchase orders with status and amounts',
        sql: `SELECT * FROM PO_HEADERS_ALL`,
        tags: ['PO'],
      },
      {
        id: 'po-open',
        name: 'Open Purchase Orders',
        description: 'Purchase orders with open status',
        sql: `SELECT * FROM PO_HEADERS_ALL WHERE CLOSED_CODE = 'OPEN'`,
        tags: ['PO'],
      },
      {
        id: 'po-lines',
        name: 'Purchase Order Lines',
        description: 'All PO line items with quantities and pricing',
        sql: `SELECT * FROM PO_LINES_ALL`,
        tags: ['PO'],
      },
      {
        id: 'requisitions',
        name: 'Requisitions',
        description: 'Purchase requisition headers',
        sql: `SELECT * FROM POR_REQUISITION_HEADERS_ALL`,
        tags: ['REQ'],
      },
    ],
  },
  {
    id: 'suppliers',
    label: 'Suppliers',
    icon: Truck,
    color: 'text-amber-400',
    templates: [
      {
        id: 'suppliers-all',
        name: 'All Suppliers',
        description: 'Complete supplier master list',
        sql: `SELECT * FROM POZ_SUPPLIERS`,
        tags: ['AP'],
      },
      {
        id: 'suppliers-active',
        name: 'Active Suppliers',
        description: 'Suppliers with active status only',
        sql: `SELECT * FROM POZ_SUPPLIERS WHERE END_DATE_ACTIVE IS NULL`,
        tags: ['AP'],
      },
      {
        id: 'supplier-sites',
        name: 'Supplier Sites',
        description: 'All supplier site addresses and configurations',
        sql: `SELECT * FROM POZ_SUPPLIER_SITES_ALL_M`,
        tags: ['AP'],
      },
      {
        id: 'supplier-contacts',
        name: 'Supplier Contacts',
        description: 'Contact persons for suppliers',
        sql: `SELECT * FROM POZ_SUPPLIER_CONTACTS`,
        tags: ['AP'],
      },
    ],
  },
  {
    id: 'payables',
    label: 'Payables',
    icon: Receipt,
    color: 'text-red-400',
    templates: [
      {
        id: 'invoices-all',
        name: 'AP Invoices',
        description: 'All accounts payable invoices',
        sql: `SELECT * FROM AP_INVOICES_ALL`,
        tags: ['AP'],
      },
      {
        id: 'invoice-lines',
        name: 'AP Invoice Lines',
        description: 'Invoice line details with amounts',
        sql: `SELECT * FROM AP_INVOICE_LINES_ALL`,
        tags: ['AP'],
      },
      {
        id: 'payments',
        name: 'Payments',
        description: 'Payment records and disbursements',
        sql: `SELECT * FROM AP_CHECKS_ALL`,
        tags: ['AP'],
      },
    ],
  },
  {
    id: 'receivables',
    label: 'Receivables',
    icon: Coins,
    color: 'text-emerald-400',
    templates: [
      {
        id: 'ar-invoices',
        name: 'AR Invoices',
        description: 'Accounts receivable invoices and transactions',
        sql: `SELECT * FROM RA_CUSTOMER_TRX_ALL`,
        tags: ['AR'],
      },
      {
        id: 'cash-receipts',
        name: 'Cash Receipts',
        description: 'Cash receipt records',
        sql: `SELECT * FROM AR_CASH_RECEIPTS_ALL`,
        tags: ['AR'],
      },
    ],
  },
  {
    id: 'gl',
    label: 'General Ledger',
    icon: Landmark,
    color: 'text-purple-400',
    templates: [
      {
        id: 'gl-journals',
        name: 'Journal Entries',
        description: 'GL journal entry headers',
        sql: `SELECT * FROM GL_JE_HEADERS`,
        tags: ['GL'],
      },
      {
        id: 'gl-lines',
        name: 'Journal Lines',
        description: 'GL journal entry line details',
        sql: `SELECT * FROM GL_JE_LINES`,
        tags: ['GL'],
      },
      {
        id: 'gl-balances',
        name: 'GL Balances',
        description: 'General ledger account balances',
        sql: `SELECT * FROM GL_BALANCES`,
        tags: ['GL'],
      },
      {
        id: 'gl-ledgers',
        name: 'Ledgers',
        description: 'Configured ledger definitions',
        sql: `SELECT * FROM GL_LEDGERS`,
        tags: ['GL'],
      },
      {
        id: 'gl-periods',
        name: 'Accounting Periods',
        description: 'GL accounting period calendar',
        sql: `SELECT * FROM GL_PERIOD_STATUSES`,
        tags: ['GL'],
      },
    ],
  },
  {
    id: 'customers',
    label: 'Customers & Parties',
    icon: Users,
    color: 'text-cyan-400',
    templates: [
      {
        id: 'hz-parties',
        name: 'Trading Community Parties',
        description: 'All parties (customers, suppliers, organizations)',
        sql: `SELECT * FROM HZ_PARTIES`,
        tags: ['TCA'],
      },
      {
        id: 'hz-sites',
        name: 'Party Sites',
        description: 'Party site addresses',
        sql: `SELECT * FROM HZ_PARTY_SITES`,
        tags: ['TCA'],
      },
      {
        id: 'cust-accounts',
        name: 'Customer Accounts',
        description: 'Customer account records',
        sql: `SELECT * FROM HZ_CUST_ACCOUNTS`,
        tags: ['AR'],
      },
      {
        id: 'locations',
        name: 'Locations',
        description: 'Address locations',
        sql: `SELECT * FROM HZ_LOCATIONS`,
        tags: ['TCA'],
      },
    ],
  },
  {
    id: 'inventory',
    label: 'Inventory & Items',
    icon: Package,
    color: 'text-orange-400',
    templates: [
      {
        id: 'items',
        name: 'Items Master',
        description: 'Inventory items / product master',
        sql: `SELECT * FROM EGP_SYSTEM_ITEMS_B`,
        tags: ['INV'],
      },
      {
        id: 'inv-orgs',
        name: 'Inventory Organizations',
        description: 'Warehouse and inventory org definitions',
        sql: `SELECT * FROM INV_ORG_PARAMETERS`,
        tags: ['INV'],
      },
      {
        id: 'onhand',
        name: 'On-Hand Quantities',
        description: 'Current inventory on-hand balances',
        sql: `SELECT * FROM INV_ONHAND_QUANTITIES_DETAIL`,
        tags: ['INV'],
      },
    ],
  },
  {
    id: 'projects',
    label: 'Projects',
    icon: FolderKanban,
    color: 'text-pink-400',
    templates: [
      {
        id: 'projects-all',
        name: 'All Projects',
        description: 'Project headers and configurations',
        sql: `SELECT * FROM PJF_PROJECTS_ALL_B`,
        tags: ['PPM'],
      },
      {
        id: 'project-tasks',
        name: 'Project Tasks',
        description: 'Task breakdown for projects',
        sql: `SELECT * FROM PJF_TASKS_B`,
        tags: ['PPM'],
      },
    ],
  },
  {
    id: 'orders',
    label: 'Order Management',
    icon: BarChart3,
    color: 'text-teal-400',
    templates: [
      {
        id: 'sales-orders',
        name: 'Sales Orders',
        description: 'Sales order headers',
        sql: `SELECT * FROM DOO_HEADERS_ALL`,
        tags: ['OM'],
      },
      {
        id: 'sales-order-lines',
        name: 'Sales Order Lines',
        description: 'Sales order line items',
        sql: `SELECT * FROM DOO_LINES_ALL`,
        tags: ['OM'],
      },
    ],
  },
  {
    id: 'hcm',
    label: 'Human Capital (HCM)',
    icon: Building2,
    color: 'text-indigo-400',
    templates: [
      {
        id: 'workers',
        name: 'Workers / Employees',
        description: 'Employee and contingent worker records',
        sql: `SELECT * FROM PER_ALL_PEOPLE_F`,
        tags: ['HCM'],
      },
      {
        id: 'departments',
        name: 'Departments',
        description: 'Department definitions',
        sql: `SELECT * FROM HR_ALL_ORGANIZATION_UNITS WHERE CLASSIFICATION_CODE = 'DEPARTMENT'`,
        tags: ['HCM'],
      },
      {
        id: 'jobs',
        name: 'Jobs',
        description: 'Job definitions',
        sql: `SELECT * FROM PER_JOBS_F`,
        tags: ['HCM'],
      },
      {
        id: 'positions',
        name: 'Positions',
        description: 'Position definitions',
        sql: `SELECT * FROM HR_ALL_POSITIONS_F`,
        tags: ['HCM'],
      },
      {
        id: 'organizations',
        name: 'Organizations',
        description: 'Organization hierarchy',
        sql: `SELECT * FROM HR_ALL_ORGANIZATION_UNITS`,
        tags: ['HCM'],
      },
    ],
  },
  {
    id: 'assets',
    label: 'Fixed Assets',
    icon: Landmark,
    color: 'text-yellow-400',
    templates: [
      {
        id: 'fa-additions',
        name: 'Asset Additions',
        description: 'Fixed asset records',
        sql: `SELECT * FROM FA_ADDITIONS_B`,
        tags: ['FA'],
      },
      {
        id: 'fa-books',
        name: 'Asset Books',
        description: 'Asset book configurations',
        sql: `SELECT * FROM FA_BOOKS`,
        tags: ['FA'],
      },
    ],
  },
  {
    id: 'setup',
    label: 'Setup & Reference',
    icon: FileText,
    color: 'text-gray-400',
    templates: [
      {
        id: 'lookups',
        name: 'Lookup Values',
        description: 'FND lookup codes and values',
        sql: `SELECT * FROM FND_LOOKUP_VALUES_VL`,
        tags: ['Setup'],
      },
      {
        id: 'currencies',
        name: 'Currencies',
        description: 'Currency definitions',
        sql: `SELECT * FROM FND_CURRENCIES`,
        tags: ['Setup'],
      },
      {
        id: 'territories',
        name: 'Territories / Countries',
        description: 'Country and territory reference data',
        sql: `SELECT * FROM FND_TERRITORIES_TL`,
        tags: ['Setup'],
      },
    ],
  },
]

/** Extract table name from a simple SELECT ... FROM TABLE_NAME ... query */
function extractTableName(sql: string): string | null {
  const match = sql.match(/\bFROM\s+([A-Z0-9_]+)/i)
  return match ? match[1].toUpperCase() : null
}

interface QueryTemplatesProps {
  onSelect: (sql: string) => void
  connectionId?: string
}

export default function QueryTemplates({ onSelect, connectionId }: QueryTemplatesProps) {
  const [search, setSearch] = useState('')
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})

  // Fetch schema tables for the active connection to validate template table names
  const { data: schemaData } = useDFMinerSchemaTables(connectionId)

  // Build a Set of known table names (uppercase) for O(1) lookups
  const knownTables = useMemo(() => {
    if (!schemaData?.tables) return null // null = no schema loaded (don't show validation)
    return new Set(schemaData.tables.map(t => t.table_name.toUpperCase()))
  }, [schemaData])

  const toggle = (id: string) => {
    setExpanded(prev => ({ ...prev, [id]: !prev[id] }))
  }

  const searchLower = search.toLowerCase()

  const filtered = TEMPLATE_CATEGORIES.map(cat => ({
    ...cat,
    templates: cat.templates.filter(t =>
      !search ||
      t.name.toLowerCase().includes(searchLower) ||
      t.description.toLowerCase().includes(searchLower) ||
      t.sql.toLowerCase().includes(searchLower) ||
      t.tags?.some(tag => tag.toLowerCase().includes(searchLower)) ||
      cat.label.toLowerCase().includes(searchLower)
    ),
  })).filter(cat => cat.templates.length > 0)

  return (
    <div className="flex flex-col h-full">
      {/* Search */}
      <div className="p-2 border-b border-border">
        <div className="relative">
          <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
          <Input
            placeholder="Search templates..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="h-7 pl-7 text-xs"
          />
        </div>
      </div>

      {/* Template list */}
      <ScrollArea className="flex-1">
        <div className="p-1">
          {filtered.map(cat => {
            const Icon = cat.icon
            const isOpen = expanded[cat.id] ?? (search.length > 0)

            return (
              <div key={cat.id} className="mb-0.5">
                {/* Category header */}
                <button
                  className="w-full flex items-center gap-1.5 px-2 py-1.5 text-xs font-medium rounded hover:bg-muted/50 transition-colors"
                  onClick={() => toggle(cat.id)}
                >
                  {isOpen ? (
                    <ChevronDown className="w-3 h-3 text-muted-foreground" />
                  ) : (
                    <ChevronRight className="w-3 h-3 text-muted-foreground" />
                  )}
                  <Icon className={`w-3.5 h-3.5 ${cat.color}`} />
                  <span className="flex-1 text-left">{cat.label}</span>
                  <Badge variant="secondary" className="text-[9px] px-1 py-0 h-4">
                    {cat.templates.length}
                  </Badge>
                </button>

                {/* Templates */}
                {isOpen && (
                  <div className="ml-3 border-l border-border/50 pl-2">
                    {cat.templates.map(t => {
                      const tableName = extractTableName(t.sql)
                      // null = no schema loaded yet, undefined = can't determine
                      const isValid = knownTables && tableName
                        ? knownTables.has(tableName)
                        : undefined

                      return (
                        <button
                          key={t.id}
                          className="w-full text-left px-2 py-1.5 rounded text-xs hover:bg-muted/50 transition-colors group"
                          onClick={() => onSelect(t.sql)}
                          title={t.sql}
                        >
                          <div className="flex items-center gap-1.5">
                            <FileText className="w-3 h-3 text-muted-foreground group-hover:text-foreground" />
                            <span className="font-medium truncate flex-1">{t.name}</span>
                            {isValid === true && (
                              <TooltipProvider delayDuration={200}>
                                <Tooltip>
                                  <TooltipTrigger asChild>
                                    <CheckCircle2 className="w-3 h-3 text-emerald-500 flex-shrink-0" />
                                  </TooltipTrigger>
                                  <TooltipContent side="right" className="text-[10px]">
                                    <p>Table <span className="font-mono">{tableName}</span> found in schema</p>
                                  </TooltipContent>
                                </Tooltip>
                              </TooltipProvider>
                            )}
                            {isValid === false && (
                              <TooltipProvider delayDuration={200}>
                                <Tooltip>
                                  <TooltipTrigger asChild>
                                    <AlertTriangle className="w-3 h-3 text-amber-500 flex-shrink-0" />
                                  </TooltipTrigger>
                                  <TooltipContent side="right" className="text-[10px]">
                                    <p>Table <span className="font-mono">{tableName}</span> not found in schema</p>
                                  </TooltipContent>
                                </Tooltip>
                              </TooltipProvider>
                            )}
                          </div>
                          <p className="text-[10px] text-muted-foreground mt-0.5 pl-[18px] line-clamp-1">
                            {t.description}
                          </p>
                        </button>
                      )
                    })}
                  </div>
                )}
              </div>
            )
          })}

          {filtered.length === 0 && (
            <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
              <Search className="w-6 h-6 mb-2 opacity-30" />
              <p className="text-xs">No templates match "{search}"</p>
            </div>
          )}

          {/* Divider + Fusion Extraction Templates (API-fetched) */}
          {!search && (
            <>
              <div className="my-2 border-t border-border" />
              <FusionExtractionTemplates onSelect={onSelect} connectionId={connectionId} />
            </>
          )}
        </div>
      </ScrollArea>
    </div>
  )
}
