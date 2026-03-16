import { Droppable, Draggable } from '@hello-pangea/dnd'
import type { IssueResponse, IssueStatus } from '../../../lib/governance-types'
import { ISSUE_STATUS_CONFIG } from '../../../lib/governance-types'
import IssueCard from './IssueCard'

interface Props {
  status: IssueStatus
  issues: IssueResponse[]
  onCardClick: (issue: IssueResponse) => void
}

export default function KanbanColumn({ status, issues, onCardClick }: Props) {
  const cfg = ISSUE_STATUS_CONFIG[status] ?? ISSUE_STATUS_CONFIG.open

  return (
    <div className="flex flex-col w-[280px] min-w-[280px] bg-muted/10 rounded-xl border border-border">
      {/* Column header */}
      <div className="flex items-center gap-2 px-3 py-2.5 border-b border-border">
        <span className={`w-2 h-2 rounded-full ${cfg.bg.split(' ')[0]?.replace('/15', '/60') || 'bg-muted'}`} />
        <span className="text-sm font-medium text-foreground">{cfg.label}</span>
        <span className="text-[11px] text-muted-foreground ml-auto bg-muted/50 px-1.5 py-0.5 rounded-full">
          {issues.length}
        </span>
      </div>

      {/* Droppable area */}
      <Droppable droppableId={status}>
        {(provided, snapshot) => (
          <div
            ref={provided.innerRef}
            {...provided.droppableProps}
            className={`flex-1 overflow-y-auto p-2 space-y-2 min-h-[100px] transition-colors ${
              snapshot.isDraggingOver ? 'bg-primary/5' : ''
            }`}
          >
            {issues.map((issue, index) => (
              <Draggable key={issue.id} draggableId={issue.id} index={index}>
                {(dragProvided, dragSnapshot) => (
                  <div
                    ref={dragProvided.innerRef}
                    {...dragProvided.draggableProps}
                    {...dragProvided.dragHandleProps}
                  >
                    <IssueCard
                      issue={issue}
                      onClick={() => onCardClick(issue)}
                      isDragging={dragSnapshot.isDragging}
                    />
                  </div>
                )}
              </Draggable>
            ))}
            {provided.placeholder}
          </div>
        )}
      </Droppable>
    </div>
  )
}
