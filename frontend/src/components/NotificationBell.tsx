import { useState, useRef, useEffect } from 'react'
import { Bell, Check, CheckCheck, AlertTriangle, Trash2, Info, FileText, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useAuth } from '../contexts/AuthContext'

// ============================================================================
// Types
// ============================================================================

interface NotificationItem {
  id: string
  event_type: string
  title: string | null
  message: string
  priority: string
  icon: string
  action_url: string | null
  is_read: boolean
  created_at: string
  project_id: string | null
  decision_id: string | null
}

// ============================================================================
// Icon mapping
// ============================================================================

const iconMap: Record<string, React.ReactNode> = {
  'alert-triangle': <AlertTriangle className="w-4 h-4 text-amber-500" />,
  'trash-2': <Trash2 className="w-4 h-4 text-red-500" />,
  'check': <Check className="w-4 h-4 text-emerald-500" />,
  'file-text': <FileText className="w-4 h-4 text-blue-500" />,
  'info': <Info className="w-4 h-4 text-sky-500" />,
}

const priorityColors: Record<string, string> = {
  urgent: 'border-l-red-500',
  high: 'border-l-amber-500',
  normal: 'border-l-sky-500',
  low: 'border-l-slate-300',
}

// ============================================================================
// Time ago helper
// ============================================================================

function timeAgo(dateStr: string): string {
  const now = new Date()
  const date = new Date(dateStr)
  const seconds = Math.floor((now.getTime() - date.getTime()) / 1000)

  if (seconds < 60) return 'Just now'
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`
  if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`
  return date.toLocaleDateString()
}

// ============================================================================
// Component
// ============================================================================

export default function NotificationBell() {
  const { user } = useAuth()
  const [isOpen, setIsOpen] = useState(false)
  const [unreadCount, setUnreadCount] = useState(0)
  const [notifications, setNotifications] = useState<NotificationItem[]>([])
  const [loading, setLoading] = useState(false)
  const dropdownRef = useRef<HTMLDivElement>(null)

  const username = user?.username || user?.email || 'admin'
  const API_BASE = import.meta.env.VITE_API_URL || ''

  // ── Poll unread count every 30 seconds ──────────────────────────
  useEffect(() => {
    const fetchUnreadCount = async () => {
      try {
        const res = await fetch(
          `${API_BASE}/api/v1/notifications/unread-count?username=${username}`
        )
        if (res.ok) {
          const data = await res.json()
          setUnreadCount(data.count)
        }
      } catch {
        // Silent fail - bell just won't show count
      }
    }

    fetchUnreadCount()
    const interval = setInterval(fetchUnreadCount, 30000) // 30s
    return () => clearInterval(interval)
  }, [username, API_BASE])

  // ── Close dropdown when clicking outside ────────────────────────
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  // ── Fetch notifications when dropdown opens ─────────────────────
  const handleToggle = async () => {
    const willOpen = !isOpen
    setIsOpen(willOpen)

    if (willOpen) {
      setLoading(true)
      try {
        const res = await fetch(
          `${API_BASE}/api/v1/notifications/?username=${username}&limit=10`
        )
        if (res.ok) {
          const data = await res.json()
          setNotifications(data.items || [])
          setUnreadCount(data.unread_count || 0)
        }
      } catch {
        // Show empty state
      } finally {
        setLoading(false)
      }
    }
  }

  // ── Mark single notification as read ────────────────────────────
  const markAsRead = async (notificationId: string) => {
    try {
      const res = await fetch(
        `${API_BASE}/api/v1/notifications/${notificationId}/read?username=${username}`,
        { method: 'PUT' }
      )
      if (res.ok) {
        setNotifications(prev =>
          prev.map(n =>
            n.id === notificationId ? { ...n, is_read: true } : n
          )
        )
        setUnreadCount(prev => Math.max(0, prev - 1))
      }
    } catch {
      // Silent fail
    }
  }

  // ── Mark all as read ────────────────────────────────────────────
  const markAllAsRead = async () => {
    try {
      const res = await fetch(
        `${API_BASE}/api/v1/notifications/mark-all-read?username=${username}`,
        { method: 'PUT' }
      )
      if (res.ok) {
        setNotifications(prev => prev.map(n => ({ ...n, is_read: true })))
        setUnreadCount(0)
      }
    } catch {
      // Silent fail
    }
  }

  // ── Navigate on click ───────────────────────────────────────────
  const handleNotificationClick = (notification: NotificationItem) => {
    if (!notification.is_read) {
      markAsRead(notification.id)
    }
    if (notification.action_url) {
      // Navigate using your router
      // For now, we'll use the app's navigation
      window.location.hash = notification.action_url
    }
    setIsOpen(false)
  }

  return (
    <div className="relative" ref={dropdownRef}>
      {/* Bell Button */}
      <Button
        variant="ghost"
        size="icon"
        className="h-8 w-8 text-muted-foreground hover:text-foreground relative"
        onClick={handleToggle}
      >
        <Bell className="w-4 h-4" />
        {unreadCount > 0 && (
          <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 flex items-center justify-center text-[10px] font-bold text-white bg-destructive rounded-full leading-none">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </Button>

      {/* Dropdown Panel */}
      {isOpen && (
        <div className="absolute right-0 top-10 w-96 bg-popover border border-border rounded-lg shadow-xl z-50 overflow-hidden">
          {/* Header */}
          <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-muted/30">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold text-foreground">Notifications</h3>
              {unreadCount > 0 && (
                <span className="text-xs text-muted-foreground">
                  {unreadCount} unread
                </span>
              )}
            </div>
            <div className="flex items-center gap-1">
              {unreadCount > 0 && (
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-7 text-xs text-muted-foreground hover:text-foreground gap-1"
                  onClick={markAllAsRead}
                >
                  <CheckCheck className="w-3.5 h-3.5" />
                  Mark all read
                </Button>
              )}
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7 text-muted-foreground"
                onClick={() => setIsOpen(false)}
              >
                <X className="w-3.5 h-3.5" />
              </Button>
            </div>
          </div>

          {/* Notification List */}
          <div className="max-h-[400px] overflow-y-auto">
            {loading ? (
              <div className="flex items-center justify-center py-8">
                <div className="w-5 h-5 border-2 border-primary border-t-transparent rounded-full animate-spin" />
              </div>
            ) : notifications.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-8 text-muted-foreground">
                <Bell className="w-8 h-8 mb-2 opacity-30" />
                <p className="text-sm">No notifications</p>
                <p className="text-xs">You're all caught up!</p>
              </div>
            ) : (
              notifications.map((notification) => (
                <div
                  key={notification.id}
                  className={`
                    flex gap-3 px-4 py-3 border-b border-border/50 
                    cursor-pointer transition-colors hover:bg-muted/50
                    border-l-2 ${priorityColors[notification.priority] || priorityColors.normal}
                    ${!notification.is_read ? 'bg-primary/5' : ''}
                  `}
                  onClick={() => handleNotificationClick(notification)}
                >
                  {/* Icon */}
                  <div className="mt-0.5 flex-shrink-0">
                    {iconMap[notification.icon] || iconMap.info}
                  </div>

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between gap-2">
                      <p className={`text-xs leading-snug ${!notification.is_read ? 'font-semibold text-foreground' : 'text-muted-foreground'}`}>
                        {notification.title || notification.message}
                      </p>
                      {!notification.is_read && (
                        <span className="flex-shrink-0 w-2 h-2 mt-1 bg-primary rounded-full" />
                      )}
                    </div>
                    {notification.title && (
                      <p className="text-[11px] text-muted-foreground mt-0.5 line-clamp-2">
                        {notification.message}
                      </p>
                    )}
                    <p className="text-[11px] text-muted-foreground/60 mt-1">
                      {timeAgo(notification.created_at)}
                    </p>
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Footer */}
          {notifications.length > 0 && (
            <div className="px-4 py-2 border-t border-border bg-muted/30 text-center">
              <button
                className="text-xs text-primary hover:text-primary/80 font-medium"
                onClick={() => {
                  setIsOpen(false)
                  // Navigate to full notifications page if you have one
                }}
              >
                View all notifications
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
