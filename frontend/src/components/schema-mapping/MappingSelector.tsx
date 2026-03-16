// ═══════════════════════════════════════════════════════════
// Mapping Selector — Dropdown + Create Dialog
// Picks from existing source-to-load mappings or creates new
// ═══════════════════════════════════════════════════════════

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { ChevronDown, Plus, Search } from 'lucide-react'
import { mappingApi } from '@/lib/mapping-api'
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem,
  DropdownMenuTrigger, DropdownMenuSeparator, DropdownMenuLabel,
} from '@/components/ui/dropdown-menu'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'

interface MappingSelectorProps {
  projectId: string
  entityTypeId?: string | null
  selectedMappingId: string | null
  onSelect: (id: string | null) => void
}

export default function MappingSelector({
  projectId, entityTypeId, selectedMappingId, onSelect,
}: MappingSelectorProps) {
  const [createOpen, setCreateOpen] = useState(false)
  const [searchText, setSearchText] = useState('')
  const qc = useQueryClient()

  // Fetch mappings for project
  const { data: mappings = [] } = useQuery({
    queryKey: ['mappings', 'list', projectId],
    queryFn: () => mappingApi.list({
      project_id: projectId,
      entity_type_id: entityTypeId ?? undefined,
      limit: 200,
    }),
    enabled: !!projectId,
  })

  const selected = mappings.find((m) => m.id === selectedMappingId)
  const filtered = mappings.filter((m) =>
    !searchText || m.mapping_name.toLowerCase().includes(searchText.toLowerCase())
  )

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="outline" className="min-w-[220px] justify-between gap-2">
            <span className="truncate text-sm">
              {selected ? selected.mapping_name : 'Select Mapping...'}
            </span>
            {selected && (
              <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
                {selected.mapping_percentage}%
              </Badge>
            )}
            <ChevronDown className="h-4 w-4 shrink-0 opacity-60" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="start" className="w-[320px]">
          <div className="px-2 py-1.5">
            <div className="relative">
              <Search className="absolute left-2 top-2.5 h-3.5 w-3.5 text-muted-foreground" />
              <Input
                placeholder="Search mappings..."
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
                className="pl-8 h-8 text-sm"
              />
            </div>
          </div>
          <DropdownMenuSeparator />
          <DropdownMenuLabel className="text-xs text-muted-foreground">
            {filtered.length} mapping{filtered.length !== 1 ? 's' : ''}
          </DropdownMenuLabel>
          {filtered.map((m) => (
            <DropdownMenuItem
              key={m.id}
              className="flex items-center justify-between gap-2 cursor-pointer"
              onSelect={() => onSelect(m.id)}
            >
              <div className="flex flex-col min-w-0">
                <span className="text-sm truncate font-medium">{m.mapping_name}</span>
                <span className="text-[11px] text-muted-foreground truncate">
                  {m.source_table_name} → {m.load_table_name}
                </span>
              </div>
              <Badge
                variant={m.mapping_percentage === 100 ? 'default' : 'secondary'}
                className="shrink-0 text-[10px] px-1.5"
              >
                {m.mapping_percentage}%
              </Badge>
            </DropdownMenuItem>
          ))}
          {filtered.length === 0 && (
            <div className="px-3 py-4 text-center text-sm text-muted-foreground">
              No mappings found
            </div>
          )}
          <DropdownMenuSeparator />
          <DropdownMenuItem
            className="cursor-pointer"
            onSelect={() => setCreateOpen(true)}
          >
            <Plus className="h-4 w-4 mr-2" />
            Create New Mapping
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      {createOpen && (
        <CreateMappingDialog
          projectId={projectId}
          open={createOpen}
          onClose={() => setCreateOpen(false)}
          onCreated={(id) => {
            void qc.invalidateQueries({ queryKey: ['mappings', 'list'] })
            onSelect(id)
            setCreateOpen(false)
          }}
        />
      )}
    </>
  )
}

// ─── Create Mapping Dialog ─────────────────────────────────

function CreateMappingDialog({
  projectId, open, onClose, onCreated,
}: {
  projectId: string
  open: boolean
  onClose: () => void
  onCreated: (id: string) => void
}) {
  const [name, setName] = useState('')
  const [sourceTableId, setSourceTableId] = useState('')
  const [loadTableId, setLoadTableId] = useState('')
  const [description, setDescription] = useState('')

  const { data: sourceTables = [] } = useQuery({
    queryKey: ['source-tables', projectId],
    queryFn: () => mappingApi.listSourceTables(projectId),
    enabled: !!projectId,
  })

  const { data: loadTables = [] } = useQuery({
    queryKey: ['load-tables', projectId],
    queryFn: () => mappingApi.listLoadTables(projectId),
    enabled: !!projectId,
  })

  const createMutation = useMutation({
    mutationFn: () =>
      mappingApi.create({
        project_id: projectId,
        source_table_id: sourceTableId,
        load_table_id: loadTableId,
        mapping_name: name,
        description: description || undefined,
      }),
    onSuccess: (data) => {
      toast.success('Mapping created')
      onCreated(data.id)
    },
    onError: (e: Error) => toast.error(e.message),
  })

  const canCreate = name.trim() && sourceTableId && loadTableId

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="sm:max-w-[560px]">
        <DialogHeader>
          <DialogTitle>Create New Mapping</DialogTitle>
        </DialogHeader>
        <div className="grid gap-4 py-2">
          <div className="grid gap-1.5">
            <Label htmlFor="mapping-name">Mapping Name</Label>
            <Input
              id="mapping-name"
              placeholder="e.g. Suppliers → FND_SUPPLIERS"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="grid gap-1.5">
            <Label>Source Table</Label>
            <Select value={sourceTableId} onValueChange={setSourceTableId}>
              <SelectTrigger className="truncate">
                <SelectValue placeholder="Select source table..." />
              </SelectTrigger>
              <SelectContent position="popper" className="max-w-[var(--radix-select-trigger-width)] overflow-hidden">
                {sourceTables.map((t) => (
                  <SelectItem key={t.id} value={t.id} className="truncate">
                    {t.display_name || t.table_name}
                    <span className="text-muted-foreground ml-1">({t.row_count} rows)</span>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="grid gap-1.5">
            <Label>Load Table (Target)</Label>
            <Select value={loadTableId} onValueChange={setLoadTableId}>
              <SelectTrigger className="truncate">
                <SelectValue placeholder="Select load table..." />
              </SelectTrigger>
              <SelectContent position="popper" className="max-w-[var(--radix-select-trigger-width)] overflow-hidden">
                {loadTables.map((t) => (
                  <SelectItem key={t.id} value={t.id} className="truncate">
                    {t.display_name || t.table_name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="grid gap-1.5">
            <Label htmlFor="mapping-desc">Description (optional)</Label>
            <Input
              id="mapping-desc"
              placeholder="Brief description..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button
            onClick={() => createMutation.mutate()}
            disabled={!canCreate || createMutation.isPending}
          >
            {createMutation.isPending ? 'Creating...' : 'Create Mapping'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
