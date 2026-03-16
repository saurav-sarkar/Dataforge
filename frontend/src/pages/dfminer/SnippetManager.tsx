// ============================================================================
// DFMiner — Snippet Manager (Enhanced Saved Queries Sidebar)
// Folder grouping, search, inline edit/delete, insert-at-cursor
// ============================================================================

import { useState, useMemo, useRef, useEffect } from 'react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Button } from '@/components/ui/button'
import { Switch } from '@/components/ui/switch'
import {
  Popover, PopoverContent, PopoverTrigger,
} from '@/components/ui/popover'
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel,
  AlertDialogContent, AlertDialogDescription, AlertDialogFooter,
  AlertDialogHeader, AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import {
  Search, Bookmark, Users, FolderOpen, ChevronRight, ChevronDown,
  Copy, ExternalLink, Pencil, Trash2, Loader2,
} from 'lucide-react'
import { toast } from 'sonner'
import { useUpdateDFMinerSavedQuery, useDeleteDFMinerSavedQuery } from '@/hooks/useDFMiner'
import type { SavedQueryResponse } from '@/lib/dfminer-types'

interface SnippetManagerProps {
  queries: SavedQueryResponse[]
  onInsertAtCursor: (sql: string) => void
  onOpenInTab: (name: string, sql: string) => void
  includeShared: boolean
  onIncludeSharedChange: (v: boolean) => void
}

export default function SnippetManager({
  queries,
  onInsertAtCursor,
  onOpenInTab,
  includeShared,
  onIncludeSharedChange,
}: SnippetManagerProps) {
  const [search, setSearch] = useState('')
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})
  const [editingQuery, setEditingQuery] = useState<SavedQueryResponse | null>(null)
  const [editName, setEditName] = useState('')
  const [editFolder, setEditFolder] = useState('')
  const [deleteTarget, setDeleteTarget] = useState<SavedQueryResponse | null>(null)

  const updateMutation = useUpdateDFMinerSavedQuery()
  const deleteMutation = useDeleteDFMinerSavedQuery()

  const editNameRef = useRef<HTMLInputElement>(null)

  // Focus edit name input when popover opens
  useEffect(() => {
    if (editingQuery) {
      setTimeout(() => editNameRef.current?.focus(), 50)
    }
  }, [editingQuery])

  // Existing folders for datalist suggestions
  const existingFolders = useMemo(() =>
    [...new Set(queries.map(q => q.folder).filter((f): f is string => !!f))].sort(),
    [queries],
  )

  // Filter queries by search term
  const searchLower = search.toLowerCase()
  const filtered = useMemo(() =>
    !search
      ? queries
      : queries.filter(q =>
          q.name.toLowerCase().includes(searchLower) ||
          (q.description?.toLowerCase().includes(searchLower)) ||
          q.sql_text.toLowerCase().includes(searchLower) ||
          (q.folder?.toLowerCase().includes(searchLower))
        ),
    [queries, searchLower, search],
  )

  // Group filtered queries by folder
  const grouped = useMemo(() => {
    const groups: Record<string, SavedQueryResponse[]> = {}
    for (const q of filtered) {
      const key = q.folder || '__unfiled__'
      ;(groups[key] ??= []).push(q)
    }
    // Sort: named folders alphabetically, then unfiled last
    const entries = Object.entries(groups).sort(([a], [b]) => {
      if (a === '__unfiled__') return 1
      if (b === '__unfiled__') return -1
      return a.localeCompare(b)
    })
    return entries
  }, [filtered])

  const toggleFolder = (folder: string) =>
    setExpanded(prev => ({ ...prev, [folder]: !prev[folder] }))

  const handleCopy = (sql: string) => {
    void navigator.clipboard.writeText(sql)
    toast.success('SQL copied to clipboard')
  }

  const handleEditOpen = (q: SavedQueryResponse) => {
    setEditName(q.name)
    setEditFolder(q.folder || '')
    setEditingQuery(q)
  }

  const handleEditSave = () => {
    if (!editingQuery || !editName.trim()) return
    updateMutation.mutate(
      { id: editingQuery.id, data: { name: editName.trim(), folder: editFolder.trim() || undefined } },
      {
        onSuccess: () => {
          toast.success('Query updated')
          setEditingQuery(null)
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handleDeleteConfirm = () => {
    if (!deleteTarget) return
    deleteMutation.mutate(deleteTarget.id, {
      onSuccess: () => {
        toast.success(`"${deleteTarget.name}" deleted`)
        setDeleteTarget(null)
      },
      onError: (err) => toast.error(err.message),
    })
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header: search + shared toggle */}
      <div className="border-b border-border space-y-1 px-2 py-1.5">
        <div className="relative">
          <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3 h-3 text-muted-foreground" />
          <Input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search saved queries..."
            className="h-7 text-xs pl-7 pr-2"
          />
        </div>
        <div className="flex items-center justify-between">
          <Label className="text-[10px] text-muted-foreground flex items-center gap-1" htmlFor="snippet-include-shared">
            <Users className="w-3 h-3" />
            Include shared
          </Label>
          <div className="flex items-center gap-2">
            <span className="text-[10px] text-muted-foreground">{filtered.length}</span>
            <Switch id="snippet-include-shared" checked={includeShared} onCheckedChange={onIncludeSharedChange} className="scale-75" />
          </div>
        </div>
      </div>

      {/* Body */}
      {!filtered.length ? (
        <div className="flex flex-col items-center justify-center flex-1 gap-2 text-muted-foreground py-12">
          <Bookmark className="w-6 h-6 opacity-30" />
          <p className="text-xs">{search ? `No matches for "${search}"` : 'No saved queries'}</p>
          {!search && <p className="text-[10px] opacity-60">Save queries with Ctrl+S</p>}
        </div>
      ) : (
        <ScrollArea className="flex-1">
          <div className="p-1 space-y-0.5">
            {grouped.map(([folder, items]) => {
              const isUnfiled = folder === '__unfiled__'
              const folderLabel = isUnfiled ? 'Unfiled' : folder
              const isOpen = expanded[folder] ?? (search.length > 0 || grouped.length === 1)

              return (
                <div key={folder}>
                  {/* Folder header (skip for single unfiled group) */}
                  {!(isUnfiled && grouped.length === 1) && (
                    <button
                      className="w-full flex items-center gap-1.5 px-2 py-1 text-[11px] font-medium text-muted-foreground hover:text-foreground transition-colors"
                      onClick={() => toggleFolder(folder)}
                    >
                      {isOpen ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                      <FolderOpen className="w-3 h-3" />
                      <span className="truncate">{folderLabel}</span>
                      <Badge variant="secondary" className="text-[9px] px-1 py-0 h-3.5 ml-auto">
                        {items.length}
                      </Badge>
                    </button>
                  )}

                  {/* Snippet rows */}
                  {isOpen && items.map(q => (
                    <div
                      key={q.id}
                      className="group w-full text-left px-2 py-1.5 rounded text-xs hover:bg-muted/50 transition-colors cursor-pointer"
                      onClick={() => onInsertAtCursor(q.sql_text)}
                      onDoubleClick={() => onOpenInTab(q.name, q.sql_text)}
                      title="Click to insert at cursor, double-click to open in tab"
                    >
                      <div className="flex items-center gap-1.5">
                        <Bookmark className="w-3 h-3 text-muted-foreground flex-shrink-0" />
                        <span className="font-medium truncate">{q.name}</span>
                        {q.is_shared && (
                          <Badge variant="outline" className="text-[9px] px-1 py-0 h-3.5 flex-shrink-0">
                            <Users className="w-2.5 h-2.5 mr-0.5" />
                            shared
                          </Badge>
                        )}
                        {/* Hover actions */}
                        <div className="ml-auto flex-shrink-0 hidden group-hover:flex items-center gap-0.5" onClick={e => e.stopPropagation()}>
                          <Button
                            variant="ghost" size="icon"
                            className="h-5 w-5"
                            title="Copy SQL"
                            onClick={() => handleCopy(q.sql_text)}
                          >
                            <Copy className="w-3 h-3" />
                          </Button>
                          <Button
                            variant="ghost" size="icon"
                            className="h-5 w-5"
                            title="Open in new tab"
                            onClick={() => onOpenInTab(q.name, q.sql_text)}
                          >
                            <ExternalLink className="w-3 h-3" />
                          </Button>
                          <Popover
                            open={editingQuery?.id === q.id}
                            onOpenChange={open => { if (!open) setEditingQuery(null) }}
                          >
                            <PopoverTrigger asChild>
                              <Button
                                variant="ghost" size="icon"
                                className="h-5 w-5"
                                title="Edit"
                                onClick={() => handleEditOpen(q)}
                              >
                                <Pencil className="w-3 h-3" />
                              </Button>
                            </PopoverTrigger>
                            <PopoverContent side="right" align="start" className="w-56 p-3 space-y-2">
                              <div className="space-y-1">
                                <Label className="text-[10px]">Name</Label>
                                <Input
                                  ref={editNameRef}
                                  value={editName}
                                  onChange={e => setEditName(e.target.value)}
                                  className="h-7 text-xs"
                                  onKeyDown={e => { if (e.key === 'Enter') handleEditSave() }}
                                />
                              </div>
                              <div className="space-y-1">
                                <Label className="text-[10px]">Folder</Label>
                                <Input
                                  value={editFolder}
                                  onChange={e => setEditFolder(e.target.value)}
                                  className="h-7 text-xs"
                                  placeholder="Unfiled"
                                  list="snippet-folders"
                                  onKeyDown={e => { if (e.key === 'Enter') handleEditSave() }}
                                />
                                <datalist id="snippet-folders">
                                  {existingFolders.map(f => <option key={f} value={f} />)}
                                </datalist>
                              </div>
                              <Button
                                size="sm" className="w-full h-7 text-xs"
                                onClick={handleEditSave}
                                disabled={!editName.trim() || updateMutation.isPending}
                              >
                                {updateMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin mr-1" /> : null}
                                Save
                              </Button>
                            </PopoverContent>
                          </Popover>
                          <Button
                            variant="ghost" size="icon"
                            className="h-5 w-5 text-destructive hover:text-destructive"
                            title="Delete"
                            onClick={() => setDeleteTarget(q)}
                          >
                            <Trash2 className="w-3 h-3" />
                          </Button>
                        </div>
                      </div>
                      {q.description && (
                        <p className="text-[10px] text-muted-foreground mt-0.5 pl-[18px] truncate">{q.description}</p>
                      )}
                      <p className="text-[10px] text-muted-foreground mt-0.5 pl-[18px] font-mono line-clamp-1">
                        {q.sql_text.replace(/\s+/g, ' ').trim()}
                      </p>
                    </div>
                  ))}
                </div>
              )
            })}
          </div>
        </ScrollArea>
      )}

      {/* Delete confirmation dialog */}
      <AlertDialog open={!!deleteTarget} onOpenChange={open => { if (!open) setDeleteTarget(null) }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete saved query?</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently delete "{deleteTarget?.name}". This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteConfirm}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              disabled={deleteMutation.isPending}
            >
              {deleteMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin mr-1" /> : null}
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
