// ============================================================================
// DFMiner — Git Panel (Sidebar)
// Displays Git-managed .sql files, recent commits, and commit/pull actions.
// ============================================================================

import { useState, useMemo } from 'react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import {
  GitBranch, GitCommitHorizontal, FileCode2, RefreshCw, Settings2,
  Search, Loader2, FolderGit2, Download, ChevronDown, ChevronRight,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useDFMinerGitConfig,
  useDFMinerGitFiles,
  useDFMinerGitHistory,
  useCommitToGit,
  usePullGit,
} from '@/hooks/useDFMiner'
import GitConfigDialog from './GitConfigDialog'

interface GitPanelProps {
  onOpenInTab: (name: string, sql: string) => void
  currentSql: string
  currentTabTitle: string
}

function formatRelativeDate(dateStr: string): string {
  try {
    const date = new Date(dateStr)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMin = Math.floor(diffMs / 60_000)
    if (diffMin < 1) return 'just now'
    if (diffMin < 60) return `${diffMin}m ago`
    const diffHr = Math.floor(diffMin / 60)
    if (diffHr < 24) return `${diffHr}h ago`
    const diffDays = Math.floor(diffHr / 24)
    if (diffDays < 30) return `${diffDays}d ago`
    return date.toLocaleDateString()
  } catch {
    return dateStr
  }
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  return `${(bytes / 1024).toFixed(1)} KB`
}

export default function GitPanel({ onOpenInTab, currentSql, currentTabTitle }: GitPanelProps) {
  const [configDialogOpen, setConfigDialogOpen] = useState(false)
  const [search, setSearch] = useState('')
  const [commitOpen, setCommitOpen] = useState(false)
  const [commitFilename, setCommitFilename] = useState('')
  const [commitMessage, setCommitMessage] = useState('')
  const [filesExpanded, setFilesExpanded] = useState(true)
  const [historyExpanded, setHistoryExpanded] = useState(true)

  const { data: config, isLoading: configLoading, isError: configError } = useDFMinerGitConfig()
  const hasConfig = !!config && !configError
  const { data: filesData, isLoading: filesLoading, isError: filesError } = useDFMinerGitFiles(hasConfig)
  const { data: historyData, isError: historyError } = useDFMinerGitHistory({ limit: 10 })
  const commitMutation = useCommitToGit()
  const pullMutation = usePullGit()

  const filteredFiles = useMemo(() => {
    if (!filesData?.files) return []
    if (!search.trim()) return filesData.files
    const lower = search.toLowerCase()
    return filesData.files.filter(f => f.filename.toLowerCase().includes(lower))
  }, [filesData, search])

  const handleFileClick = async (filepath: string, filename: string) => {
    try {
      const { dfminerGitApi } = await import('@/lib/dfminer-api')
      const data = await dfminerGitApi.getFile(filepath)
      onOpenInTab(filename.replace(/\.sql$/i, ''), data.sql_text)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to load file')
    }
  }

  const handleCommit = () => {
    const name = commitFilename.trim()
    if (!name) { toast.error('Enter a filename'); return }
    if (!/^[a-zA-Z0-9_-]+$/.test(name)) {
      toast.error('Filename can only contain letters, numbers, hyphens, and underscores')
      return
    }
    if (!currentSql.trim()) { toast.error('No SQL to commit'); return }

    commitMutation.mutate(
      {
        filename: name,
        sql_text: currentSql,
        commit_message: commitMessage.trim() || undefined,
      },
      {
        onSuccess: (data) => {
          toast.success(data.message)
          setCommitOpen(false)
          setCommitFilename('')
          setCommitMessage('')
        },
        onError: (err) => toast.error(err.message),
      },
    )
  }

  const handlePull = () => {
    pullMutation.mutate(undefined, {
      onSuccess: (data) => {
        if (data.success) {
          toast.success(data.message)
        } else {
          toast.error(data.message)
        }
      },
      onError: (err) => toast.error(err.message),
    })
  }

  const openCommitForm = () => {
    // Pre-fill filename from current tab title
    const sanitized = (currentTabTitle || 'query')
      .replace(/[^a-zA-Z0-9_-]/g, '_')
      .replace(/_+/g, '_')
      .replace(/^_|_$/g, '')
      .toLowerCase()
    setCommitFilename(sanitized)
    setCommitMessage('')
    setCommitOpen(true)
  }

  // ─── Not configured state ──────────────────────────────────────────────

  if (configLoading) {
    return (
      <div className="flex items-center justify-center h-32 text-muted-foreground text-xs gap-2">
        <Loader2 className="w-3.5 h-3.5 animate-spin" />
        Loading...
      </div>
    )
  }

  if (!hasConfig) {
    return (
      <div className="flex flex-col items-center justify-center h-48 gap-3 px-4 text-center">
        <FolderGit2 className="w-8 h-8 text-muted-foreground/50" />
        <div>
          <p className="text-sm font-medium">Git Not Configured</p>
          <p className="text-[11px] text-muted-foreground mt-1">
            Connect a Git repository to version-control your SQL queries.
          </p>
        </div>
        <Button size="sm" onClick={() => setConfigDialogOpen(true)}>
          <GitBranch className="w-3.5 h-3.5 mr-1.5" />
          Connect Repository
        </Button>
        <GitConfigDialog
          open={configDialogOpen}
          onClose={() => setConfigDialogOpen(false)}
          existing={null}
        />
      </div>
    )
  }

  // ─── Configured state ─────────────────────────────────────────────────

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center gap-1.5 px-2 py-1.5 border-b border-border bg-muted/20">
        <GitBranch className="w-3 h-3 text-muted-foreground" />
        <span className="text-[10px] text-muted-foreground truncate flex-1">
          {config.branch}
          {config.subfolder ? ` / ${config.subfolder}` : ''}
        </span>
        <Button variant="ghost" size="sm" className="h-6 w-6 p-0" onClick={() => setConfigDialogOpen(true)}>
          <Settings2 className="w-3 h-3" />
        </Button>
      </div>

      {/* Actions */}
      <div className="flex gap-1 px-2 py-1.5 border-b border-border">
        <Button
          variant="outline"
          size="sm"
          className="h-6 text-[10px] flex-1 gap-1"
          onClick={handlePull}
          disabled={pullMutation.isPending}
        >
          {pullMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : <RefreshCw className="w-3 h-3" />}
          Pull
        </Button>
        <Button
          variant="default"
          size="sm"
          className="h-6 text-[10px] flex-1 gap-1"
          onClick={openCommitForm}
          disabled={!currentSql.trim()}
        >
          <GitCommitHorizontal className="w-3 h-3" />
          Commit
        </Button>
      </div>

      {/* Commit inline form */}
      {commitOpen && (
        <div className="px-2 py-2 border-b border-border bg-muted/30 space-y-1.5">
          <Label className="text-[10px]">Filename (.sql auto-appended)</Label>
          <Input
            value={commitFilename}
            onChange={e => setCommitFilename(e.target.value)}
            placeholder="my_query"
            className="h-7 text-xs"
          />
          <Label className="text-[10px]">Commit Message (optional)</Label>
          <Input
            value={commitMessage}
            onChange={e => setCommitMessage(e.target.value)}
            placeholder="Update query"
            className="h-7 text-xs"
            onKeyDown={e => { if (e.key === 'Enter') handleCommit() }}
          />
          <div className="flex gap-1 pt-0.5">
            <Button
              size="sm"
              className="h-6 text-[10px] flex-1"
              onClick={handleCommit}
              disabled={commitMutation.isPending || !commitFilename.trim()}
            >
              {commitMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin mr-1" /> : null}
              Commit & Push
            </Button>
            <Button variant="ghost" size="sm" className="h-6 text-[10px]" onClick={() => setCommitOpen(false)}>
              Cancel
            </Button>
          </div>
        </div>
      )}

      <ScrollArea className="flex-1">
        {/* Files section */}
        <div className="px-2 pt-2">
          <button
            className="flex items-center gap-1 text-[10px] font-semibold text-muted-foreground uppercase tracking-wide w-full hover:text-foreground"
            onClick={() => setFilesExpanded(!filesExpanded)}
          >
            {filesExpanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
            Files
            {filesData && (
              <Badge variant="secondary" className="text-[9px] px-1 py-0 h-3.5 ml-auto">
                {filesData.total}
              </Badge>
            )}
          </button>

          {filesExpanded && (
            <>
              {(filesData?.total ?? 0) > 5 && (
                <div className="mt-1.5 mb-1">
                  <div className="relative">
                    <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-3 h-3 text-muted-foreground" />
                    <Input
                      value={search}
                      onChange={e => setSearch(e.target.value)}
                      placeholder="Filter files..."
                      className="h-6 text-[10px] pl-6"
                    />
                  </div>
                </div>
              )}

              {filesError ? (
                <p className="text-[10px] text-destructive py-2 text-center">
                  Could not load files. Check your Git configuration.
                </p>
              ) : filesLoading ? (
                <div className="flex items-center gap-1.5 py-3 justify-center text-xs text-muted-foreground">
                  <Loader2 className="w-3 h-3 animate-spin" /> Loading files...
                </div>
              ) : filteredFiles.length === 0 ? (
                <p className="text-[10px] text-muted-foreground py-2 text-center">
                  {search ? 'No matching files' : 'No .sql files yet'}
                </p>
              ) : (
                <div className="space-y-0.5 mt-1">
                  {filteredFiles.map(f => (
                    <button
                      key={f.path}
                      className="flex items-center gap-1.5 w-full px-1.5 py-1 rounded text-left hover:bg-muted/60 transition-colors group"
                      onClick={() => handleFileClick(f.path, f.filename)}
                    >
                      <FileCode2 className="w-3 h-3 text-blue-500 flex-shrink-0" />
                      <span className="text-[11px] truncate flex-1">{f.filename}</span>
                      <span className="text-[9px] text-muted-foreground">{formatBytes(f.size_bytes)}</span>
                      <Download className="w-3 h-3 text-muted-foreground opacity-0 group-hover:opacity-100" />
                    </button>
                  ))}
                </div>
              )}
            </>
          )}
        </div>

        {/* Commits section */}
        <div className="px-2 pt-3 pb-2">
          <button
            className="flex items-center gap-1 text-[10px] font-semibold text-muted-foreground uppercase tracking-wide w-full hover:text-foreground"
            onClick={() => setHistoryExpanded(!historyExpanded)}
          >
            {historyExpanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
            Recent Commits
            {historyData && (
              <Badge variant="secondary" className="text-[9px] px-1 py-0 h-3.5 ml-auto">
                {historyData.total}
              </Badge>
            )}
          </button>

          {historyExpanded && historyError && (
            <p className="text-[10px] text-destructive py-2 text-center">
              Could not load commit history.
            </p>
          )}
          {historyExpanded && !historyError && historyData?.commits && (
            <div className="space-y-0.5 mt-1">
              {historyData.commits.length === 0 ? (
                <p className="text-[10px] text-muted-foreground py-2 text-center">No commits yet</p>
              ) : (
                historyData.commits.map(c => (
                  <div
                    key={c.commit_hash}
                    className="flex items-start gap-1.5 px-1.5 py-1 rounded hover:bg-muted/40"
                  >
                    <GitCommitHorizontal className="w-3 h-3 text-muted-foreground mt-0.5 flex-shrink-0" />
                    <div className="min-w-0 flex-1">
                      <p className="text-[11px] truncate">{c.message}</p>
                      <p className="text-[9px] text-muted-foreground">
                        <span className="font-mono">{c.short_hash}</span>
                        {' '}&middot;{' '}
                        {formatRelativeDate(c.date)}
                      </p>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </ScrollArea>

      <GitConfigDialog
        open={configDialogOpen}
        onClose={() => setConfigDialogOpen(false)}
        existing={config}
      />
    </div>
  )
}
