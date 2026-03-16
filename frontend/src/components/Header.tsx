import { useApp } from '../App'
import { useAuth } from '../contexts/AuthContext'
import { useGlobalProject } from '../hooks/useGlobalProject'
import { Button } from '@/components/ui/button'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  Sun, Moon, LogOut, ChevronRight, HelpCircle, FolderKanban,
} from 'lucide-react'
import CommandPalette from './CommandPalette'
import NotificationBell from './notifications/NotificationBell'
import MentionsBadge from './mentions/MentionsBadge'

const PROJECT_PAGES = new Set([
  'files', 'profiling', 'source-tables', 'cleaning', 'transformations', 'enrichment', 'dedup',
  'mapping', 'oracle', 'discovery', 'reference-tables', 'loading',
  'governance', 'signoffs', 'reconciliation', 'audit',
  'ai', 'reports', 'quality',
  'fusion-references', 'crosswalk-mapping',
  'data-pipeline',
])

const pageTitles: Record<string, { title: string; breadcrumb?: string[] }> = {
  // Overview
  dashboard: { title: 'Dashboard' },
  // Data Pipeline
  'data-pipeline': { title: 'Data Pipeline', breadcrumb: ['Data Pipeline'] },
  // Projects
  projects: { title: 'Projects & Waves', breadcrumb: ['Projects'] },
  // Pipeline sub-activities (standalone access via command palette)
  files: { title: 'File Management', breadcrumb: ['Data Pipeline', 'Acquire'] },
  profiling: { title: 'Data Profiling', breadcrumb: ['Data Pipeline', 'Acquire'] },
  'source-tables': { title: 'Source Tables', breadcrumb: ['Data Pipeline', 'Acquire'] },
  cleaning: { title: 'Cleansing & Rules', breadcrumb: ['Data Pipeline', 'Cleanse'] },
  transformations: { title: 'Transformations', breadcrumb: ['Data Pipeline', 'Transform'] },
  enrichment: { title: 'Enrichment', breadcrumb: ['Data Pipeline', 'Enrich'] },
  dedup: { title: 'Deduplication', breadcrumb: ['Data Pipeline', 'DeDupe'] },
  mapping: { title: 'Schema Mapping', breadcrumb: ['Data Pipeline', 'Map'] },
  'crosswalk-mapping': { title: 'Crosswalk Mapping', breadcrumb: ['Data Pipeline', 'Map'] },
  loading: { title: 'Load Orchestration', breadcrumb: ['Data Pipeline', 'Load'] },
  oracle: { title: 'Oracle Fusion', breadcrumb: ['Data Pipeline', 'Load'] },
  'oracle-data-viewer': { title: 'Oracle Data Viewer', breadcrumb: ['Data Pipeline', 'Load'] },
  reports: { title: 'Reports & Analytics', breadcrumb: ['Data Pipeline', 'Cut Over'] },
  quality: { title: 'Quality Scores', breadcrumb: ['Data Pipeline', 'Cut Over'] },
  // Governance (pipeline stages accessed standalone)
  governance: { title: 'DFNexus - Issues, Tasks & Decisions', breadcrumb: ['Tools'] },
  signoffs: { title: 'Sign-offs', breadcrumb: ['Data Pipeline', 'Sign-Off'] },
  reconciliation: { title: 'Reconciliation', breadcrumb: ['Data Pipeline', 'Recon'] },
  audit: { title: 'Audit Trail', breadcrumb: ['Data Pipeline', 'Govern'] },
  // Tools
  dfminer: { title: 'DFMiner', breadcrumb: ['Tools'] },
  'reference-manager': { title: 'Reference Table Manager', breadcrumb: ['Tools'] },
  'reference-tables': { title: 'Reference Tables', breadcrumb: ['Tools'] },
  'fusion-references': { title: 'Fusion References', breadcrumb: ['Tools'] },
  discovery: { title: 'Endpoint Discovery', breadcrumb: ['Tools'] },
  shoutouts: { title: 'Shoutouts', breadcrumb: ['Collaboration'] },
  // Intelligence
  ai: { title: 'AI Assistant', breadcrumb: ['Intelligence'] },
  'ai-dashboard': { title: 'AI Dashboard', breadcrumb: ['Intelligence'] },
  'ai-gateway': { title: 'AI Gateway Settings', breadcrumb: ['Administration'] },
  // Administration
  users: { title: 'Users & Roles', breadcrumb: ['Administration'] },
  organizations: { title: 'Organizations', breadcrumb: ['Administration'] },
  'global-references': { title: 'Global References', breadcrumb: ['Administration'] },
  rulesadmin: { title: 'Rules Catalog', breadcrumb: ['Administration'] },
  settings: { title: 'Settings', breadcrumb: ['Administration'] },
}

export default function Header() {
  const { currentPage, theme, toggleTheme } = useApp()
  const { logout } = useAuth()
  const { projectId, setProjectId, projects } = useGlobalProject()
  const page = pageTitles[currentPage] || { title: currentPage }
  const showProjectSelector = PROJECT_PAGES.has(currentPage)

  return (
    <header className="h-14 bg-card border-b border-border flex items-center justify-between px-5 flex-shrink-0">
      {/* Left: Breadcrumb & Title */}
      <div className="flex items-center gap-2">
        {page.breadcrumb && (
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            {page.breadcrumb.map((b, i) => (
              <span key={i} className="flex items-center gap-1.5">
                <span className="hover:text-foreground cursor-pointer transition-colors">{b}</span>
                <ChevronRight className="w-3 h-3" />
              </span>
            ))}
          </div>
        )}
        <h1 className="text-sm font-semibold text-foreground">
          {currentPage === 'dfminer' ? (
            <><span style={{ color: '#3b82f6' }}>DF</span><span style={{ color: '#D4A574' }}>Miner</span></>
          ) : page.title}
        </h1>

        {/* Global project selector */}
        {showProjectSelector && projects.length > 0 && (
          <>
            <div className="w-px h-5 bg-border mx-1" />
            <Select value={projectId || undefined} onValueChange={setProjectId}>
              <SelectTrigger className="h-8 w-[240px] text-xs gap-1.5">
                <FolderKanban className="w-3.5 h-3.5 text-muted-foreground flex-shrink-0" />
                <SelectValue placeholder="Select project..." />
              </SelectTrigger>
              <SelectContent>
                {projects.filter((p) => p.id).map((p) => (
                  <SelectItem key={p.id} value={p.id}>
                    {p.project_name ?? p.project_code}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </>
        )}
      </div>

      {/* Right: Actions */}
      <div className="flex items-center gap-2">
        {/* Global Search — Command Palette */}
        <CommandPalette />

        <Button variant="ghost" size="icon" className="h-8 w-8 text-muted-foreground hover:text-foreground">
          <HelpCircle className="w-4 h-4" />
        </Button>

        {/* @Mentions Badge */}
        <MentionsBadge />

        {/* Notification Bell */}
        <NotificationBell />

        <Button variant="ghost" size="icon" className="h-8 w-8 text-muted-foreground hover:text-foreground"
          onClick={toggleTheme}>
          {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </Button>

        <div className="w-px h-5 bg-border mx-1" />

        <Button variant="ghost" size="icon" className="h-8 w-8 text-muted-foreground hover:text-destructive"
          onClick={() => logout()}>
          <LogOut className="w-4 h-4" />
        </Button>
      </div>
    </header>
  )
}
