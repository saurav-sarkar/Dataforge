import { useState, useRef } from 'react'
import { AtSign } from 'lucide-react'

interface Props {
  value: string
  onChange: (value: string) => void
  users?: string[]
  placeholder?: string
  rows?: number
}

export default function MentionInput({ value, onChange, users = [], placeholder, rows = 3 }: Props) {
  const [showDropdown, setShowDropdown] = useState(false)
  const [mentionFilter, setMentionFilter] = useState('')
  const [mentionStart, setMentionStart] = useState(-1)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const filteredUsers = users.filter(u =>
    u.toLowerCase().includes(mentionFilter.toLowerCase())
  ).slice(0, 5)

  function handleChange(e: React.ChangeEvent<HTMLTextAreaElement>) {
    const val = e.target.value
    const pos = e.target.selectionStart
    onChange(val)

    // Check for @ trigger
    const textBefore = val.slice(0, pos)
    const atIdx = textBefore.lastIndexOf('@')
    if (atIdx >= 0 && (atIdx === 0 || textBefore[atIdx - 1] === ' ' || textBefore[atIdx - 1] === '\n')) {
      const query = textBefore.slice(atIdx + 1)
      if (!query.includes(' ')) {
        setMentionStart(atIdx)
        setMentionFilter(query)
        setShowDropdown(true)
        return
      }
    }
    setShowDropdown(false)
  }

  function selectUser(username: string) {
    const before = value.slice(0, mentionStart)
    const after = value.slice(mentionStart + mentionFilter.length + 1)
    onChange(`${before}@${username} ${after}`)
    setShowDropdown(false)
    textareaRef.current?.focus()
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (showDropdown && e.key === 'Escape') {
      setShowDropdown(false)
      e.preventDefault()
    }
  }

  return (
    <div className="relative">
      <textarea
        ref={textareaRef}
        value={value}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        onBlur={() => setTimeout(() => setShowDropdown(false), 200)}
        placeholder={placeholder}
        rows={rows}
        className="w-full px-3 py-2 text-sm rounded-md border border-border bg-background text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary resize-y"
      />
      {showDropdown && filteredUsers.length > 0 && (
        <div className="absolute z-50 left-0 bottom-full mb-1 w-56 bg-popover border border-border rounded-md shadow-lg py-1">
          {filteredUsers.map(u => (
            <button
              key={u}
              onMouseDown={e => { e.preventDefault(); selectUser(u) }}
              className="w-full px-3 py-1.5 text-left text-sm hover:bg-muted/50 flex items-center gap-2"
            >
              <AtSign className="w-3 h-3 text-primary" />
              <span>{u}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
