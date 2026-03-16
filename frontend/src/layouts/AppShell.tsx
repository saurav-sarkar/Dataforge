import { lazy, Suspense } from 'react'
import Sidebar from '../components/Sidebar'
import Header from '../components/Header'
import { useApp } from '../App'
import DashboardPage from '../pages/DashboardPage'
import ProjectsPage from '../pages/ProjectsPage'
import FilesPage from '../pages/FilesPage'
import MappingPage from '../pages/MappingPage'
import GovernancePage from '../pages/GovernancePage'
import ReportsPage from '../pages/ReportsPage'
import SettingsPage from '../pages/SettingsPage'
import AiAssistantPage from '../pages/AiAssistantPage'
import ProfilingPage from '../pages/ProfilingPage'
import CleansingPage from '../pages/CleansingPage'
import OraclePage from '../pages/OraclePage'
import OracleDiscoveryPage from '../pages/OracleDiscoveryPage'
import ShoutoutsPage from '../pages/ShoutoutsPage'
import SourceTablesPage from '../pages/SourceTablesPage'
import OracleDataViewerPage from '../pages/OracleDataViewerPage'
import ReferenceTablesPage from '../pages/ReferenceTablesPage'
import PlaceholderPage from '../pages/PlaceholderPage'
import TransformationsPage from '../pages/TransformationsPage'
import RulesCatalogPage from '../pages/RulesCatalogPage'
import LoadExecutionPage from '../pages/LoadExecutionPage'
import UnifiedAIDashboardPage from '../pages/UnifiedAIDashboardPage'
import GlobalReferencesPage from '../pages/GlobalReferencesPage'
import FusionReferencesPage from '../pages/FusionReferencesPage'
import CrosswalkMappingPage from '../pages/CrosswalkMappingPage'

// Lazy-loaded pages for code splitting (large bundles)
const AIGatewayPage = lazy(() => import('../pages/AIGatewayPage'))
const DFMinerPage = lazy(() => import('../pages/DFMinerPage'))
const DataPipelinePage = lazy(() => import('../pages/DataPipelinePage'))
const ReferenceTableManagerPage = lazy(() => import('../pages/ReferenceTableManagerPage'))
const DFSecurePage = lazy(() => import('../pages/DFSecurePage'))

const pages: Record<string, React.ComponentType> = {
  dashboard: DashboardPage,
  projects: ProjectsPage,
  files: FilesPage,
  profiling: ProfilingPage,
  'source-tables': SourceTablesPage,
  cleaning: CleansingPage,
  transformations: TransformationsPage,
  mapping: MappingPage,
  oracle: OraclePage,
  discovery: OracleDiscoveryPage,
  'oracle-data-viewer': OracleDataViewerPage,
  'reference-tables': ReferenceTablesPage,
  loading: LoadExecutionPage,
  governance: GovernancePage,
  shoutouts: ShoutoutsPage,
  reports: ReportsPage,
  users: SettingsPage,
  settings: SettingsPage,
  ai: AiAssistantPage,
  'ai-gateway': AIGatewayPage,
  rulesadmin: RulesCatalogPage,
  dfminer: DFMinerPage,
  dfsecure: DFSecurePage,
  'ai-dashboard': UnifiedAIDashboardPage,
  'global-references': GlobalReferencesPage,
  'fusion-references': FusionReferencesPage,
  'crosswalk-mapping': CrosswalkMappingPage,
  'data-pipeline': DataPipelinePage,
  'reference-manager': ReferenceTableManagerPage,
}

export default function AppShell() {
  const { currentPage } = useApp()
  const PageComponent = pages[currentPage] || PlaceholderPage

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-background">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header />
        <main className="flex-1 overflow-auto p-5">
          <Suspense fallback={
            <div className="flex items-center justify-center h-full">
              <div className="w-6 h-6 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
            </div>
          }>
            <PageComponent />
          </Suspense>
        </main>
      </div>
    </div>
  )
}
