// ============================================================================
// DFMiner — Git Config Dialog
// Setup / edit Git repository connection for SQL query version control.
// ============================================================================

import { useState, useEffect, useMemo } from 'react'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import {
  Loader2, CheckCircle2, AlertCircle, GitBranch, FolderGit2,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  useCreateDFMinerGitConfig,
  useUpdateDFMinerGitConfig,
  useDeleteDFMinerGitConfig,
  useTestDFMinerGit,
} from '@/hooks/useDFMiner'
import type { GitConfigResponse } from '@/lib/dfminer-types'

interface GitConfigDialogProps {
  open: boolean
  onClose: () => void
  existing: GitConfigResponse | null
}

function detectProvider(url: string): string {
  const lower = url.toLowerCase()
  if (lower.includes('gitlab')) return 'gitlab'
  if (lower.includes('bitbucket')) return 'bitbucket'
  return 'github'
}

const PROVIDER_COLORS: Record<string, string> = {
  github: 'bg-gray-900 text-white dark:bg-white dark:text-gray-900',
  gitlab: 'bg-orange-600 text-white',
  bitbucket: 'bg-blue-600 text-white',
}

export default function GitConfigDialog({ open, onClose, existing }: GitConfigDialogProps) {
  const [repoUrl, setRepoUrl] = useState('')
  const [branch, setBranch] = useState('main')
  const [subfolder, setSubfolder] = useState('')
  const [pat, setPat] = useState('')
  const [authorName, setAuthorName] = useState('DFMiner User')
  const [authorEmail, setAuthorEmail] = useState('dfminer@dataforgeai.com')

  const isEdit = !!existing

  const createMutation = useCreateDFMinerGitConfig()
  const updateMutation = useUpdateDFMinerGitConfig()
  const deleteMutation = useDeleteDFMinerGitConfig()
  const testMutation = useTestDFMinerGit()

  // Populate fields when editing
  useEffect(() => {
    if (existing) {
      setRepoUrl(existing.repo_url)
      setBranch(existing.branch)
      setSubfolder(existing.subfolder || '')
      setPat('') // never pre-fill PAT
      setAuthorName(existing.git_author_name)
      setAuthorEmail(existing.git_author_email)
    } else {
      setRepoUrl('')
      setBranch('main')
      setSubfolder('')
      setPat('')
      setAuthorName('DFMiner User')
      setAuthorEmail('dfminer@dataforgeai.com')
    }
  }, [existing, open])

  const provider = useMemo(() => detectProvider(repoUrl), [repoUrl])

  const canSubmit = repoUrl.trim() && (isEdit || pat.trim())

  const handleSubmit = () => {
    if (!canSubmit) return

    if (isEdit) {
      const data: Record<string, unknown> = {}
      if (repoUrl !== existing!.repo_url) data.repo_url = repoUrl.trim()
      if (branch !== existing!.branch) data.branch = branch.trim()
      if (subfolder !== (existing!.subfolder || '')) data.subfolder = subfolder.trim()
      if (pat) data.pat = pat
      if (authorName !== existing!.git_author_name) data.git_author_name = authorName.trim()
      if (authorEmail !== existing!.git_author_email) data.git_author_email = authorEmail.trim()

      if (Object.keys(data).length === 0) {
        toast.info('No changes to save')
        return
      }

      updateMutation.mutate(data, {
        onSuccess: () => {
          toast.success('Git configuration updated')
          onClose()
        },
        onError: (err) => toast.error(err.message),
      })
    } else {
      createMutation.mutate(
        {
          repo_url: repoUrl.trim(),
          branch: branch.trim() || 'main',
          subfolder: subfolder.trim(),
          pat,
          git_author_name: authorName.trim(),
          git_author_email: authorEmail.trim(),
        },
        {
          onSuccess: () => {
            toast.success('Git repository configured')
            onClose()
          },
          onError: (err) => toast.error(err.message),
        },
      )
    }
  }

  const handleTest = () => {
    testMutation.mutate(undefined, {
      onSuccess: (data) => {
        if (data.success) {
          toast.success(`Connection successful (${data.duration_ms}ms)`)
        } else {
          toast.error(`Connection failed: ${data.message}`)
        }
      },
      onError: (err) => toast.error(err.message),
    })
  }

  const handleDelete = () => {
    if (!confirm('Delete Git configuration? This will also remove the local workspace.')) return
    deleteMutation.mutate(undefined, {
      onSuccess: () => {
        toast.success('Git configuration removed')
        onClose()
      },
      onError: (err) => toast.error(err.message),
    })
  }

  const isSaving = createMutation.isPending || updateMutation.isPending

  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) onClose() }}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <FolderGit2 className="w-5 h-5" />
            {isEdit ? 'Git Repository Settings' : 'Connect Git Repository'}
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4 py-2">
          {/* Repository URL */}
          <div className="space-y-1.5">
            <Label htmlFor="git-repo-url">Repository URL</Label>
            <div className="flex gap-2">
              <Input
                id="git-repo-url"
                value={repoUrl}
                onChange={e => setRepoUrl(e.target.value)}
                placeholder="https://github.com/user/sql-queries.git"
                className="flex-1"
              />
              {repoUrl && (
                <Badge className={`text-[10px] ${PROVIDER_COLORS[provider] || ''}`}>
                  {provider}
                </Badge>
              )}
            </div>
          </div>

          {/* Branch + Subfolder */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="git-branch">
                <GitBranch className="w-3 h-3 inline mr-1" />
                Branch
              </Label>
              <Input
                id="git-branch"
                value={branch}
                onChange={e => setBranch(e.target.value)}
                placeholder="main"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="git-subfolder">Subfolder Path</Label>
              <Input
                id="git-subfolder"
                value={subfolder}
                onChange={e => setSubfolder(e.target.value)}
                placeholder="queries/dfminer"
              />
            </div>
          </div>

          {/* PAT */}
          <div className="space-y-1.5">
            <Label htmlFor="git-pat">
              Personal Access Token
              {isEdit && <span className="text-muted-foreground text-[10px] ml-1">(leave blank to keep current)</span>}
            </Label>
            <Input
              id="git-pat"
              type="password"
              value={pat}
              onChange={e => setPat(e.target.value)}
              placeholder={isEdit ? '****** (unchanged)' : 'ghp_xxxxxxxxxxxx'}
            />
            <p className="text-[11px] text-muted-foreground">
              Fine-grained PAT with repo read/write scope. Never stored in plaintext.
            </p>
          </div>

          {/* Author */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="git-author-name">Git Author Name</Label>
              <Input
                id="git-author-name"
                value={authorName}
                onChange={e => setAuthorName(e.target.value)}
                placeholder="DFMiner User"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="git-author-email">Git Author Email</Label>
              <Input
                id="git-author-email"
                value={authorEmail}
                onChange={e => setAuthorEmail(e.target.value)}
                placeholder="dfminer@dataforgeai.com"
              />
            </div>
          </div>

          {/* Test connection (only when config exists) */}
          {isEdit && (
            <div className="flex items-center gap-2 pt-1">
              <Button
                variant="outline"
                size="sm"
                onClick={handleTest}
                disabled={testMutation.isPending}
              >
                {testMutation.isPending ? (
                  <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />
                ) : (
                  <GitBranch className="w-3.5 h-3.5 mr-1.5" />
                )}
                Test Connection
              </Button>
              {existing?.last_test_status === 'success' && (
                <span className="flex items-center gap-1 text-xs text-emerald-600">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Connected
                </span>
              )}
              {existing?.last_test_status === 'failed' && (
                <span className="flex items-center gap-1 text-xs text-destructive">
                  <AlertCircle className="w-3.5 h-3.5" /> Failed
                </span>
              )}
            </div>
          )}
        </div>

        <DialogFooter className="flex items-center gap-2">
          {isEdit && (
            <Button
              variant="destructive"
              size="sm"
              onClick={handleDelete}
              disabled={deleteMutation.isPending}
              className="mr-auto"
            >
              {deleteMutation.isPending ? <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
              Remove
            </Button>
          )}
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={!canSubmit || isSaving}>
            {isSaving ? <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : null}
            {isEdit ? 'Save Changes' : 'Connect Repository'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
