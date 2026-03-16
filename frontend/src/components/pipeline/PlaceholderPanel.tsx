import { Construction } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

interface PlaceholderPanelProps {
  title: string
  description?: string
  icon?: LucideIcon
}

export default function PlaceholderPanel({ title, description, icon: Icon = Construction }: PlaceholderPanelProps) {
  return (
    <div className="flex flex-col items-center justify-center h-full min-h-[300px] gap-4">
      <div className="w-16 h-16 rounded-2xl bg-muted/50 flex items-center justify-center">
        <Icon className="w-8 h-8 text-muted-foreground/60" />
      </div>
      <div className="text-center space-y-1.5">
        <h3 className="text-lg font-semibold text-foreground">{title}</h3>
        <p className="text-sm text-muted-foreground max-w-md">
          {description || 'This feature is coming soon. Stay tuned for updates.'}
        </p>
      </div>
      <span className="text-xs text-muted-foreground/50 bg-muted/30 px-3 py-1 rounded-full">
        Coming Soon
      </span>
    </div>
  )
}
