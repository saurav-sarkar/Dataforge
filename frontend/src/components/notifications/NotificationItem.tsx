import {
  Check, AlertTriangle, Trash2, Info, FileText, AlertCircle, CheckCircle2,
} from 'lucide-react';
import type { Notification } from '../../hooks/useNotifications';

// ─── Icon mapping by event/icon type ────────────────────────────────────────

const iconMap: Record<string, React.ReactNode> = {
  'alert-triangle': <AlertTriangle className="w-4 h-4 text-amber-500" />,
  'trash-2':        <Trash2 className="w-4 h-4 text-red-500" />,
  'check':          <Check className="w-4 h-4 text-emerald-500" />,
  'check-circle':   <CheckCircle2 className="w-4 h-4 text-emerald-500" />,
  'file-text':      <FileText className="w-4 h-4 text-blue-500" />,
  'info':           <Info className="w-4 h-4 text-sky-500" />,
  'error':          <AlertCircle className="w-4 h-4 text-red-500" />,
};

const priorityColors: Record<string, string> = {
  urgent: 'border-l-red-500',
  high:   'border-l-amber-500',
  normal: 'border-l-sky-500',
  low:    'border-l-slate-300',
};

// ─── Time ago helper ────────────────────────────────────────────────────────

function timeAgo(dateStr: string): string {
  const seconds = Math.floor((Date.now() - new Date(dateStr).getTime()) / 1000);
  if (seconds < 60)    return 'Just now';
  if (seconds < 3600)  return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;
  return new Date(dateStr).toLocaleDateString();
}

// ─── Component ──────────────────────────────────────────────────────────────

interface NotificationItemProps {
  notification: Notification;
  onClick: (notification: Notification) => void;
}

export default function NotificationItem({ notification, onClick }: NotificationItemProps) {
  return (
    <div
      className={`
        flex gap-3 px-4 py-3 border-b border-border/50
        cursor-pointer transition-colors hover:bg-muted/50
        border-l-2 ${priorityColors[notification.priority] || priorityColors.normal}
        ${!notification.is_read ? 'bg-primary/5' : ''}
      `}
      onClick={() => onClick(notification)}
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
  );
}
