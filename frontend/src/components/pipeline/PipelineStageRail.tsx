import { cn } from '@/lib/utils'
import { PIPELINE_STAGES, type PipelineStageId } from '../../lib/pipeline-types'
import { usePipeline } from '../../contexts/PipelineContext'

export default function PipelineStageRail() {
  const { activeStage, setActiveStage } = usePipeline()

  return (
    <div className="bg-muted/30 border-b border-border px-4 py-3 overflow-x-auto flex-shrink-0">
      <div className="flex items-center gap-1 min-w-max">
        {PIPELINE_STAGES.map((stage, index) => {
          const Icon = stage.icon
          const isActive = activeStage === stage.id
          const isPast = PIPELINE_STAGES.findIndex((s) => s.id === activeStage) > index

          return (
            <div key={stage.id} className="flex items-center">
              {index > 0 && (
                <div
                  className={cn(
                    'h-0.5 w-4 mx-0.5 rounded-full transition-colors',
                    isPast ? 'bg-primary/40' : 'bg-border'
                  )}
                />
              )}
              <button
                onClick={() => setActiveStage(stage.id as PipelineStageId)}
                className={cn(
                  'flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium transition-all',
                  'hover:ring-1 hover:ring-primary/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
                  isActive
                    ? 'bg-primary text-primary-foreground shadow-sm'
                    : isPast
                      ? 'bg-primary/10 text-primary'
                      : 'bg-muted text-muted-foreground hover:bg-muted/80'
                )}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{stage.label}</span>
              </button>
            </div>
          )
        })}
      </div>
    </div>
  )
}
