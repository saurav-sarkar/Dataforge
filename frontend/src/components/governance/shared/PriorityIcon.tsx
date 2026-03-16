import { ArrowUp, ArrowDown, Minus, ChevronsUp, ChevronsDown } from 'lucide-react'

const PRIORITY_MAP: Record<number, { icon: typeof ArrowUp; color: string; label: string }> = {
  1: { icon: ChevronsUp, color: 'text-red-400',    label: 'P1' },
  2: { icon: ArrowUp,    color: 'text-orange-400', label: 'P2' },
  3: { icon: Minus,      color: 'text-amber-400',  label: 'P3' },
  4: { icon: ArrowDown,  color: 'text-blue-400',   label: 'P4' },
  5: { icon: ChevronsDown, color: 'text-slate-400', label: 'P5' },
}

interface Props {
  priority: number
  showLabel?: boolean
}

export default function PriorityIcon({ priority, showLabel }: Props) {
  const cfg = PRIORITY_MAP[priority] ?? PRIORITY_MAP[3]
  const Icon = cfg.icon
  return (
    <span className={`inline-flex items-center gap-1 ${cfg.color}`} title={cfg.label}>
      <Icon className="w-3.5 h-3.5" />
      {showLabel && <span className="text-xs font-medium">{cfg.label}</span>}
    </span>
  )
}
