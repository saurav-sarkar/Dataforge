import { useApp } from '../App'
import { useAuth } from '../contexts/AuthContext'
import { useDFMinerHealth } from '../hooks/useDFMiner'
import { useDFSecureHealth } from '../hooks/useDFSecure'
import {
  LayoutDashboard, FolderKanban,
  Settings, Users, Brain, ChevronDown, ChevronRight, BookOpen,
  PanelLeftClose, PanelLeft,
  Building2, AlertTriangle, Globe, Radar,
  Cpu, Pickaxe, Activity, Workflow, Shield,
} from 'lucide-react'
import { useState } from 'react'

type NavItem = { id: string; label: string; icon: React.ElementType; badge?: string; healthDot?: boolean }

type NavSection = {
  title: string
  items: NavItem[]
}

const navSections: NavSection[] = [
  {
    title: 'Overview',
    items: [
      { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    ],
  },
  {
    title: 'Projects',
    items: [
      { id: 'projects', label: 'Projects & Waves', icon: FolderKanban },
    ],
  },
  {
    title: 'Data Pipeline',
    items: [
      { id: 'data-pipeline', label: 'Data Pipeline', icon: Workflow },
    ],
  },
  {
    title: 'Tools',
    items: [
      { id: 'dfminer', label: 'DFMiner', icon: Pickaxe, healthDot: true },
      { id: 'dfsecure', label: 'DFSecure', icon: Shield, healthDot: true },
      { id: 'reference-manager', label: 'Reference Table Manager', icon: BookOpen },
      { id: 'discovery', label: 'Endpoint Discovery', icon: Radar },
      { id: 'governance', label: 'DFNexus', icon: AlertTriangle },
    ],
  },
  {
    title: 'Intelligence',
    items: [
      { id: 'ai', label: 'AI Assistant', icon: Brain },
      { id: 'ai-dashboard', label: 'AI Dashboard', icon: Activity },
    ],
  },
  {
    title: 'Administration',
    items: [
      { id: 'users', label: 'Users & Roles', icon: Users },
      { id: 'organizations', label: 'Organizations', icon: Building2 },
      { id: 'global-references', label: 'Global References', icon: Globe },
      { id: 'ai-gateway', label: 'AI Gateway Settings', icon: Cpu },
      { id: 'rulesadmin', label: 'Rules Catalog', icon: BookOpen },
      { id: 'settings', label: 'Settings', icon: Settings },
    ],
  },
]

function DFMinerHealthDot() {
  const { data, isError } = useDFMinerHealth()
  const color = isError ? 'bg-red-500' : data?.status === 'ok' ? 'bg-emerald-500' : 'bg-muted-foreground/40'
  return <span className={`w-1.5 h-1.5 rounded-full ${color} flex-shrink-0`} />
}

function DFSecureHealthDot() {
  const { data, isError } = useDFSecureHealth()
  const color = isError ? 'bg-red-500' : data?.status === 'ok' ? 'bg-emerald-500' : 'bg-muted-foreground/40'
  return <span className={`w-1.5 h-1.5 rounded-full ${color} flex-shrink-0`} />
}

function HealthDot({ itemId }: { itemId: string }) {
  if (itemId === 'dfsecure') return <DFSecureHealthDot />
  return <DFMinerHealthDot />
}

function SidebarSection({ section, collapsed }: { section: NavSection; collapsed: boolean }) {
  const { currentPage, setCurrentPage } = useApp()
  const [open, setOpen] = useState(true)

  if (collapsed) {
    return (
      <div className="py-1">
        {section.items.map(item => (
          <button key={item.id} onClick={() => setCurrentPage(item.id)} title={item.label}
            className={`w-full flex items-center justify-center h-10 rounded-lg mx-auto transition-all duration-150
              ${currentPage === item.id 
                ? 'bg-primary/15 text-primary' 
                : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'}`}>
            <item.icon className="w-[18px] h-[18px]" />
          </button>
        ))}
      </div>
    )
  }

  return (
    <div className="mb-1">
      <button onClick={() => setOpen(!open)}
        className="flex items-center justify-between w-full px-3 py-1.5 text-[10px] font-semibold uppercase tracking-[0.12em] text-muted-foreground/60 hover:text-muted-foreground transition-colors">
        <span>{section.title}</span>
        {open ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
      </button>
      {open && (
        <div className="space-y-0.5 px-2">
          {section.items.map(item => (
            <button key={item.id} onClick={() => setCurrentPage(item.id)}
              className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[13px] transition-all duration-150
                ${currentPage === item.id
                  ? 'bg-primary/12 text-primary font-medium'
                  : 'text-muted-foreground hover:text-foreground hover:bg-muted/40'}`}>
              <item.icon className="w-4 h-4 flex-shrink-0" />
              <span className="truncate">
                {item.id === 'dfminer' ? (
                  <><span style={{ color: '#3b82f6' }}>DF</span><span style={{ color: '#D4A574' }}>Miner</span></>
                ) : item.id === 'dfsecure' ? (
                  <><span style={{ color: '#3b82f6' }}>DF</span><span style={{ color: '#22c55e' }}>Secure</span></>
                ) : item.label}
              </span>
              {item.healthDot && <HealthDot itemId={item.id} />}
              {item.badge && (
                <span className="ml-auto text-[10px] font-bold bg-destructive/15 text-destructive px-1.5 py-0.5 rounded-full">
                  {item.badge}
                </span>
              )}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

export default function Sidebar() {
  const { sidebarOpen, setSidebarOpen, theme } = useApp()
  const { user } = useAuth()

  const displayName = user?.full_name || user?.username || 'User'
  const displayRole = user?.roles?.[0]?.role_name || (user?.is_superuser ? 'Admin' : 'User')
  const initials = displayName.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase()

  return (
    <aside className={`flex flex-col h-full bg-card border-r border-border transition-all duration-300 ease-in-out
      ${sidebarOpen ? 'w-60' : 'w-14'}`}>
      {/* Header with Logo */}
      <div className={`flex items-center h-14 border-b border-border flex-shrink-0 ${sidebarOpen ? 'px-3 justify-between' : 'justify-center'}`}>
        {sidebarOpen ? (
          <div className="flex items-center gap-2 min-w-0 flex-1">
            {/* Full logo — swap for dark / light */}
            <img
              src={theme === 'dark' ? '/logos/DataForge-logo2-dark.png' : '/logos/DataForge-logo2.png'}
              alt="DataForgeAI"
              className="h-9 w-auto object-contain"
              style={{ border: 'none', outline: 'none', mixBlendMode: theme === 'dark' ? 'lighten' : 'normal' }}
            />
          </div>
        ) : (
          /* Collapsed: just the icon */
          <img
            src="/logos/DataForge-AppIcon.png"
            alt="DataForgeAI"
            className="w-8 h-8 object-contain"
            style={{ border: 'none', outline: 'none' }}
          />
        )}
        {sidebarOpen && (
          <button onClick={() => setSidebarOpen(!sidebarOpen)}
            className="text-muted-foreground hover:text-foreground transition-colors p-1 rounded-md hover:bg-muted/50 flex-shrink-0">
            <PanelLeftClose className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Expand button when collapsed */}
      {!sidebarOpen && (
        <div className="flex justify-center py-2">
          <button onClick={() => setSidebarOpen(true)}
            className="text-muted-foreground hover:text-foreground transition-colors p-1 rounded-md hover:bg-muted/50">
            <PanelLeft className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto py-3 px-1">
        {navSections.map((section, i) => (
          <SidebarSection key={i} section={section} collapsed={!sidebarOpen} />
        ))}
      </nav>

      {/* User section */}
      <div className={`border-t border-border p-3 flex-shrink-0 ${sidebarOpen ? '' : 'flex justify-center'}`}>
        {sidebarOpen ? (
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center text-white text-xs font-bold flex-shrink-0">
              {initials}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium text-foreground truncate">{displayName}</p>
              <p className="text-[11px] text-muted-foreground truncate">{displayRole}</p>
            </div>
          </div>
        ) : (
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-emerald-500 flex items-center justify-center text-white text-xs font-bold">
            {initials}
          </div>
        )}
      </div>
    </aside>
  )
}
