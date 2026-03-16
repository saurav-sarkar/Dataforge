// ============================================================================
// DFMiner -- Seed Pack Browser
// Sidebar panel: browse seed packs by system/module/entity.
// Click to auto-populate the extraction dialog.
// ============================================================================

import { useState, useEffect } from 'react'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { Search, Package, Database, ChevronRight } from 'lucide-react'
import { useSeedPacksBySystem } from '@/hooks/useDFMiner'
import type { SeedPackResponse } from '@/lib/dfminer-source-types'
import {
  CONNECTOR_TYPE_LABELS,
  DOMAIN_LABELS, CATEGORY_LABELS,
} from '@/lib/dfminer-constants'

const SYSTEMS = [
  'ORACLE_FUSION', 'SAP_ECC', 'ORACLE_EBS',
  'SALESFORCE', 'DYNAMICS365',
]

interface SeedPackBrowserProps {
  onSelect: (pack: SeedPackResponse) => void
  activeConnectorType?: string
}

export default function SeedPackBrowser({ onSelect, activeConnectorType }: SeedPackBrowserProps) {
  const [system, setSystem] = useState(activeConnectorType || 'ORACLE_FUSION')

  // Sync with active connection's connector type when it changes
  useEffect(() => {
    if (activeConnectorType && SYSTEMS.includes(activeConnectorType)) {
      setSystem(activeConnectorType)
    }
  }, [activeConnectorType])
  const [search, setSearch] = useState('')
  const [domainFilter] = useState<string>('')

  const { data: packs, isLoading } = useSeedPacksBySystem(system)
  const items = packs ?? []

  const filtered = items.filter((p) => {
    if (search) {
      const q = search.toLowerCase()
      if (
        !p.display_name.toLowerCase().includes(q) &&
        !p.source_object_name.toLowerCase().includes(q) &&
        !p.entity_code.toLowerCase().includes(q)
      ) {
        return false
      }
    }
    if (domainFilter && p.domain !== domainFilter) return false
    return true
  })

  // Group by domain
  const grouped = filtered.reduce<Record<string, SeedPackResponse[]>>((acc, p) => {
    const domain = p.domain ?? 'OTHER'
    if (!acc[domain]) acc[domain] = []
    acc[domain].push(p)
    return acc
  }, {})

  return (
    <div className="flex flex-col h-full">
      <div className="p-3 space-y-2 border-b">
        <div className="flex items-center gap-2 text-sm font-medium">
          <Package className="h-4 w-4" />
          Seed Packs
        </div>
        <Select value={system} onValueChange={setSystem}>
          <SelectTrigger className="h-8 text-xs">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {SYSTEMS.map((s) => (
              <SelectItem key={s} value={s}>
                {CONNECTOR_TYPE_LABELS[s] ?? s}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <div className="relative">
          <Search className="absolute left-2 top-2 h-3 w-3 text-muted-foreground" />
          <Input
            className="h-7 pl-7 text-xs"
            placeholder="Search entities..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <ScrollArea className="flex-1">
        <div className="p-2 space-y-3">
          {isLoading && (
            <p className="text-xs text-muted-foreground text-center py-4">Loading...</p>
          )}
          {!isLoading && filtered.length === 0 && (
            <p className="text-xs text-muted-foreground text-center py-4">
              No seed packs for {CONNECTOR_TYPE_LABELS[system] ?? system}
            </p>
          )}
          {Object.entries(grouped).map(([domain, domainPacks]) => (
            <div key={domain}>
              <div className="text-xs font-medium text-muted-foreground uppercase tracking-wide mb-1">
                {DOMAIN_LABELS[domain] ?? domain}
              </div>
              {domainPacks.map((pack) => (
                <button
                  key={pack.id}
                  className="w-full text-left px-2 py-1.5 rounded hover:bg-accent/50 transition-colors group"
                  onClick={() => onSelect(pack)}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-1.5 min-w-0">
                      <Database className="h-3 w-3 text-muted-foreground shrink-0" />
                      <span className="text-xs font-medium truncate">{pack.display_name}</span>
                    </div>
                    <ChevronRight className="h-3 w-3 text-muted-foreground opacity-0 group-hover:opacity-100" />
                  </div>
                  <div className="flex items-center gap-1 mt-0.5 ml-4.5">
                    <code className="text-[10px] text-muted-foreground">{pack.source_object_name}</code>
                    {pack.category && (
                      <Badge variant="outline" className="text-[9px] h-4 px-1">
                        {CATEGORY_LABELS[pack.category] ?? pack.category}
                      </Badge>
                    )}
                  </div>
                </button>
              ))}
            </div>
          ))}
        </div>
      </ScrollArea>
    </div>
  )
}
