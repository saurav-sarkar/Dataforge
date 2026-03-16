import { GripVertical } from "lucide-react"
import { Group, Panel, Separator } from "react-resizable-panels"

import { cn } from "@/lib/utils"

const ResizablePanelGroup = ({
  className,
  orientation,
  ...props
}: React.ComponentProps<typeof Group>) => (
  <Group
    orientation={orientation}
    className={cn(
      "flex h-full w-full",
      orientation === "vertical" && "flex-col",
      className
    )}
    {...props}
  />
)

const ResizablePanel = ({
  className,
  ...props
}: React.ComponentProps<typeof Panel>) => (
  <Panel
    className={cn("min-w-0 min-h-0", className)}
    {...props}
  />
)

const ResizableHandle = ({
  withHandle,
  vertical,
  className,
  ...props
}: React.ComponentProps<typeof Separator> & {
  withHandle?: boolean
  vertical?: boolean
}) => (
  <Separator
    className={cn(
      "relative flex items-center justify-center bg-border focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring focus-visible:ring-offset-1",
      vertical
        ? "h-px w-full after:absolute after:left-0 after:h-1 after:w-full after:-translate-y-1/2"
        : "w-px after:absolute after:inset-y-0 after:left-1/2 after:w-1 after:-translate-x-1/2",
      className
    )}
    {...props}
  >
    {withHandle && (
      <div className={cn(
        "z-10 flex items-center justify-center rounded-sm border bg-border",
        vertical ? "h-3 w-5 rotate-90" : "h-4 w-3"
      )}>
        <GripVertical className="h-2.5 w-2.5" />
      </div>
    )}
  </Separator>
)

export { ResizablePanelGroup, ResizablePanel, ResizableHandle }
