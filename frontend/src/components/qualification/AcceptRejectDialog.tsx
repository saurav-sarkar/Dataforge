/**
 * AcceptRejectDialog — Confirmation dialog for accept/reject file actions.
 *
 * Shows action-specific title, current decision, required reason textarea,
 * optional "Also promote" checkbox (accept actions only), and confirm button
 * that calls overrideDecision + optionally promoteFile.
 */
import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from '@/components/ui/dialog';
import { Loader2 } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import { useOverrideDecision } from '@/hooks/useQualification';
import { usePromoteFile } from '@/hooks/useFilePromotion';

export type AcceptRejectAction = 'READY_FOR_LOAD' | 'READY_WITH_FIXES' | 'BLOCKED';

interface Props {
  open: boolean;
  onClose: () => void;
  action: AcceptRejectAction;
  fileId: string;
  projectId: string;
  entityName: string;
  currentDecision: string;
  canPromote: boolean;
}

const ACTION_CONFIG: Record<AcceptRejectAction, { title: string; color: string }> = {
  READY_FOR_LOAD: { title: 'Accept File for Next Phase', color: 'text-emerald-400' },
  READY_WITH_FIXES: { title: 'Accept File with Fixes Required', color: 'text-amber-400' },
  BLOCKED: { title: 'Reject File', color: 'text-red-400' },
};

export default function AcceptRejectDialog({
  open, onClose, action, fileId, projectId, entityName, currentDecision, canPromote,
}: Props) {
  const [reason, setReason] = useState('');
  const [alsoPromote, setAlsoPromote] = useState(false);
  const overrideMut = useOverrideDecision();
  const promoteMut = usePromoteFile();
  const { toast } = useToast();

  const cfg = ACTION_CONFIG[action];
  const showPromoteCheckbox = canPromote && action === 'READY_FOR_LOAD';
  const isPending = overrideMut.isPending || promoteMut.isPending;

  const handleConfirm = () => {
    if (!reason.trim()) return;
    overrideMut.mutate(
      { fileId, data: { decision: action, reason: reason.trim() } },
      {
        onSuccess: () => {
          if (alsoPromote && showPromoteCheckbox) {
            promoteMut.mutate(
              { file_id: fileId, project_id: projectId, entity_name: entityName },
              {
                onSuccess: () => {
                  toast({ title: 'Decision Updated & Promotion Started' });
                  onClose();
                },
                onError: (err) => {
                  toast({ title: 'Decision Updated, Promotion Failed', description: err.message, variant: 'destructive' });
                  onClose();
                },
              },
            );
          } else {
            toast({ title: 'Decision Updated', description: `File marked as ${action.replace(/_/g, ' ')}` });
            onClose();
          }
        },
        onError: (err) => {
          toast({ title: 'Error', description: err.message, variant: 'destructive' });
        },
      },
    );
  };

  return (
    <Dialog open={open} onOpenChange={() => onClose()}>
      <DialogContent className="max-w-lg w-[90vw]">
        <DialogHeader>
          <DialogTitle className={`text-sm ${cfg.color}`}>{cfg.title}</DialogTitle>
          <DialogDescription className="text-xs">
            Provide a reason for this action. The decision will be recorded in the audit trail.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          <p className="text-xs text-muted-foreground">
            Current decision: <span className="font-medium text-foreground">{currentDecision}</span>
          </p>

          <div>
            <Label className="text-xs">Reason (required)</Label>
            <Textarea
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Explain why this action is being taken..."
              className="text-xs mt-1 h-24"
            />
          </div>

          {showPromoteCheckbox && (
            <div className="flex items-center gap-2 p-2 rounded-md bg-muted/20 border border-border/50">
              <Checkbox
                id="also-promote"
                checked={alsoPromote}
                onCheckedChange={(c) => setAlsoPromote(c === true)}
              />
              <label htmlFor="also-promote" className="text-xs text-foreground cursor-pointer">
                Also promote to source table
              </label>
            </div>
          )}
        </div>
        <DialogFooter>
          <Button variant="outline" size="sm" onClick={onClose}>Cancel</Button>
          <Button
            size="sm"
            onClick={handleConfirm}
            disabled={!reason.trim() || isPending}
            className={
              action === 'BLOCKED'
                ? 'bg-red-600 hover:bg-red-700'
                : action === 'READY_WITH_FIXES'
                ? 'bg-amber-600 hover:bg-amber-700'
                : ''
            }
          >
            {isPending && <Loader2 className="w-3 h-3 animate-spin mr-1" />}
            Confirm
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
