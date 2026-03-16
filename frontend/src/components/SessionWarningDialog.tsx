// ═══════════════════════════════════════════════════════════
// DataForge AI — Session Warning Dialog
// Shows countdown before idle timeout, with Extend/Logout.
// ═══════════════════════════════════════════════════════════

import {
  AlertDialog,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { Clock, Loader2, LogOut } from 'lucide-react'

interface SessionWarningDialogProps {
  open: boolean
  remainingSeconds: number
  isExtending: boolean
  onExtend: () => void
  onLogout: () => void
}

function formatTime(totalSeconds: number): string {
  const m = Math.floor(totalSeconds / 60)
  const s = totalSeconds % 60
  return `${m}:${s.toString().padStart(2, '0')}`
}

export default function SessionWarningDialog({
  open,
  remainingSeconds,
  isExtending,
  onExtend,
  onLogout,
}: SessionWarningDialogProps) {
  return (
    <AlertDialog open={open}>
      <AlertDialogContent className="max-w-md">
        <AlertDialogHeader>
          <AlertDialogTitle className="flex items-center gap-2">
            <Clock className="w-5 h-5 text-amber-500" />
            Session Expiring
          </AlertDialogTitle>
          <AlertDialogDescription className="space-y-3">
            <p>
              Your session will expire in{' '}
              <span className="font-mono font-semibold text-foreground">
                {formatTime(remainingSeconds)}
              </span>{' '}
              due to inactivity.
            </p>
            <p>Any unsaved work will be lost.</p>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <Button variant="outline" onClick={onLogout} className="gap-1.5">
            <LogOut className="w-4 h-4" />
            Log Out
          </Button>
          <Button onClick={onExtend} disabled={isExtending} className="gap-1.5">
            {isExtending ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Clock className="w-4 h-4" />
            )}
            Extend Session
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
