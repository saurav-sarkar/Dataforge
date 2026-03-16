import { Suspense, lazy } from 'react'
import { usePipeline } from '../../contexts/PipelineContext'
import { getStage, type SubActivityId } from '../../lib/pipeline-types'
import PlaceholderPanel from './PlaceholderPanel'

// ─── Lazy-loaded page components ──────────────────────────────
const LazyFilesPage = lazy(() => import('../../pages/FilesPage'))
const LazySourceTablesPage = lazy(() => import('../../pages/SourceTablesPage'))
const LazyProfilingPage = lazy(() => import('../../pages/ProfilingPage'))
const LazyCleansingPage = lazy(() => import('../../pages/CleansingPage'))
const LazyTransformationsPage = lazy(() => import('../../pages/TransformationsPage'))
const LazySchemaMappingPage = lazy(() => import('../../pages/SchemaMappingPage'))
const LazyCrosswalkMappingPage = lazy(() => import('../../pages/CrosswalkMappingPage'))
const LazyLoadExecutionPage = lazy(() => import('../../pages/LoadExecutionPage'))
const LazyReportsPage = lazy(() => import('../../pages/ReportsPage'))

// ─── Sub-activity → Component mapping ────────────────────────
const SUB_ACTIVITY_COMPONENTS: Partial<Record<SubActivityId, React.LazyExoticComponent<React.ComponentType>>> = {
  'file-management': LazyFilesPage,
  'source-tables': LazySourceTablesPage,
  'data-profiling': LazyProfilingPage,
  'cleansing-rules': LazyCleansingPage,
  'transformations': LazyTransformationsPage,
  'schema-mappings': LazySchemaMappingPage,
  'crosswalk-mappings': LazyCrosswalkMappingPage,
  'load-orchestration': LazyLoadExecutionPage,
  'reports': LazyReportsPage,
}

function LoadingSkeleton() {
  return (
    <div className="flex items-center justify-center h-full min-h-[200px]">
      <div className="w-6 h-6 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
    </div>
  )
}

export default function PipelineContent() {
  const { activeStage, activeSubActivity } = usePipeline()
  const stage = getStage(activeStage)
  const sub = stage.subActivities.find((s) => s.id === activeSubActivity) ?? stage.subActivities[0]

  // Placeholder stages
  if (sub.isPlaceholder) {
    return (
      <PlaceholderPanel
        title={sub.label}
        description={`The ${sub.label} capability will be available in a future release.`}
        icon={stage.icon}
      />
    )
  }

  // Embedded page component
  const PageComponent = SUB_ACTIVITY_COMPONENTS[sub.id]
  if (PageComponent) {
    return (
      <Suspense fallback={<LoadingSkeleton />}>
        <div
          className="pipeline-embedded-page h-full"
          style={{ '--pipeline-chrome-offset': '140px' } as React.CSSProperties}
        >
          <PageComponent />
        </div>
      </Suspense>
    )
  }

  // Fallback (shouldn't happen)
  return (
    <PlaceholderPanel
      title={sub.label}
      description="This sub-activity is not yet connected."
      icon={stage.icon}
    />
  )
}
