interface Props {
  name?: string | null
  size?: 'sm' | 'md'
}

export default function AssigneeAvatar({ name, size = 'sm' }: Props) {
  if (!name) {
    return <span className="text-xs text-muted-foreground italic">Unassigned</span>
  }
  const initials = name
    .split(/[\s._@-]+/)
    .slice(0, 2)
    .map(s => s[0]?.toUpperCase() ?? '')
    .join('')
  const dim = size === 'sm' ? 'w-6 h-6 text-[10px]' : 'w-8 h-8 text-xs'
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className={`${dim} rounded-full bg-primary/20 text-primary font-semibold inline-flex items-center justify-center flex-shrink-0`}>
        {initials}
      </span>
      <span className="text-xs text-foreground truncate max-w-[100px]">{name}</span>
    </span>
  )
}
