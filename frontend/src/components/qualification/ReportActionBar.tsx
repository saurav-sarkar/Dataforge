/**
 * ReportActionBar — Accept / Accept-with-Fixes / Reject buttons for a file.
 *
 * Placed in QualificationReport between summary row and hard blocks.
 * Opens AcceptRejectDialog on click.
 */
import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { CheckCircle2, AlertTriangle, XCircle, PenLine } from 'lucide-react';

import AcceptRejectDialog, { type AcceptRejectAction } from './AcceptRejectDialog';

interface Props {
  fileId: string;
  projectId: string;
  entityName: string;
  currentDecision: string;
  canPromote: boolean;
  onOverrideDialog: () => void;
}

export default function ReportActionBar({
  fileId, projectId, entityName, currentDecision, canPromote, onOverrideDialog,
}: Props) {
  const [dialogAction, setDialogAction] = useState<AcceptRejectAction | null>(null);

  const effective = currentDecision;

  return (
    <>
      <div className="flex items-center gap-2 flex-wrap">
        <Button
          size="sm"
          className="h-7 text-[11px] gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white"
          disabled={effective === 'READY_FOR_LOAD'}
          onClick={() => setDialogAction('READY_FOR_LOAD')}
        >
          <CheckCircle2 className="w-3 h-3" />
          Accept for Next Phase
        </Button>
        <Button
          size="sm"
          variant="outline"
          className="h-7 text-[11px] gap-1.5 text-amber-400 border-amber-400/40 hover:bg-amber-500/10"
          disabled={effective === 'READY_WITH_FIXES'}
          onClick={() => setDialogAction('READY_WITH_FIXES')}
        >
          <AlertTriangle className="w-3 h-3" />
          Accept with Fixes
        </Button>
        <Button
          size="sm"
          variant="outline"
          className="h-7 text-[11px] gap-1.5 text-red-400 border-red-400/40 hover:bg-red-500/10"
          disabled={effective === 'BLOCKED'}
          onClick={() => setDialogAction('BLOCKED')}
        >
          <XCircle className="w-3 h-3" />
          Reject File
        </Button>
        <div className="ml-auto">
          <Button
            variant="ghost"
            size="sm"
            className="h-7 text-[11px] gap-1.5 text-muted-foreground"
            onClick={onOverrideDialog}
          >
            <PenLine className="w-3 h-3" />
            Override...
          </Button>
        </div>
      </div>

      {dialogAction && (
        <AcceptRejectDialog
          open
          onClose={() => setDialogAction(null)}
          action={dialogAction}
          fileId={fileId}
          projectId={projectId}
          entityName={entityName}
          currentDecision={effective}
          canPromote={canPromote}
        />
      )}
    </>
  );
}
