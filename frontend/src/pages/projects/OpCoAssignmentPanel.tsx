/**
 * OpCoAssignmentPanel
 * ─────────────────────────────────────────────────────────────────────────────
 * Panel for managing Operating Company assignments to a wave.
 * Shows assigned OpCos with active toggle, notes, and removal.
 * "+ Assign OpCo" opens a picker listing unassigned OpCos from the project.
 *
 * File: frontend/src/pages/projects/OpCoAssignmentPanel.tsx
 */

import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Input } from '@/components/ui/input';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from '@/components/ui/dialog';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import {
  Building2,
  Plus,
  Trash2,
  Search,
  Globe,
  StickyNote,
  AlertCircle,
} from 'lucide-react';
import {
  useWaveOpCos,
  useAvailableOpCos,
  useAssignOpCo,
  useBulkAssignOpCos,
  useUpdateOpCoAssignment,
  useRemoveOpCo,
} from '@/hooks/useWaveScope';
import type { WaveOpCoAssignment, AvailableOpCo } from '@/lib/wave-scope-api';

interface OpCoAssignmentPanelProps {
  waveId: string;
}

export default function OpCoAssignmentPanel({ waveId }: OpCoAssignmentPanelProps) {
  const [showPicker, setShowPicker] = useState(false);
  const [removeTarget, setRemoveTarget] = useState<WaveOpCoAssignment | null>(null);

  // Queries
  const { data: opcoData, isLoading } = useWaveOpCos(waveId);

  // Mutations
  const updateMutation = useUpdateOpCoAssignment(waveId);
  const removeMutation = useRemoveOpCo(waveId);

  const assignedOpCos = opcoData?.items ?? [];

  const handleToggleActive = (assignment: WaveOpCoAssignment) => {
    updateMutation.mutate({
      opcoId: assignment.operating_company_id,
      data: { is_active: !assignment.is_active },
    });
  };

  const handleRemove = () => {
    if (removeTarget) {
      removeMutation.mutate(removeTarget.operating_company_id, {
        onSuccess: () => setRemoveTarget(null),
      });
    }
  };

  return (
    <>
      <Card className="bg-card border-border">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Building2 className="w-4 h-4 text-blue-400" />
              <CardTitle className="text-sm font-medium">Business Units</CardTitle>
              <Badge variant="secondary" className="text-[10px] h-5">
                {assignedOpCos.length}
              </Badge>
            </div>
            <Button
              variant="outline"
              size="sm"
              className="h-7 text-xs gap-1"
              onClick={() => setShowPicker(true)}
            >
              <Plus className="w-3 h-3" />
              Assign BU
            </Button>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          {isLoading ? (
            <div className="space-y-2">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-14 rounded-lg" />
              ))}
            </div>
          ) : assignedOpCos.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Building2 className="w-10 h-10 text-muted-foreground/30 mb-3" />
              <p className="text-sm text-muted-foreground mb-1">No BU's assigned</p>
              <p className="text-xs text-muted-foreground/70 mb-3">
                Assign business units to define which entities are in scope.
              </p>
              <Button
                variant="outline"
                size="sm"
                className="text-xs gap-1"
                onClick={() => setShowPicker(true)}
              >
                <Plus className="w-3 h-3" />
                Assign First BU
              </Button>
            </div>
          ) : (
            <div className="space-y-2">
              {assignedOpCos.map((assignment: WaveOpCoAssignment) => (
                <OpCoRow
                  key={assignment.id}
                  assignment={assignment}
                  onToggle={() => handleToggleActive(assignment)}
                  onRemove={() => setRemoveTarget(assignment)}
                  isToggling={updateMutation.isPending}
                />
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Assign OpCo Picker Dialog */}
      <OpCoPickerDialog
        waveId={waveId}
        open={showPicker}
        onOpenChange={setShowPicker}
      />

      {/* Remove Confirmation */}
      <AlertDialog open={!!removeTarget} onOpenChange={() => setRemoveTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove BU from Wave?</AlertDialogTitle>
            <AlertDialogDescription>
              This will remove <strong>{removeTarget?.opco_name || removeTarget?.operating_company_id}</strong> from
              this wave. If batches exist for this wave+BU combination, removal will be blocked.
              Consider deactivating instead.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleRemove}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {removeMutation.isPending ? 'Removing...' : 'Remove'}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}

// ─── Individual OpCo Row ──────────────────────────────────────────────────────

interface OpCoRowProps {
  assignment: WaveOpCoAssignment;
  onToggle: () => void;
  onRemove: () => void;
  isToggling: boolean;
}

function OpCoRow({ assignment, onToggle, onRemove, isToggling }: OpCoRowProps) {
  return (
    <div
      className={`
        flex items-center gap-3 p-3 rounded-lg border transition-colors
        ${assignment.is_active
          ? 'bg-muted/20 border-border/50 hover:bg-muted/40'
          : 'bg-muted/5 border-border/30 opacity-60'
        }
      `}
    >
      {/* Toggle */}
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <div>
              <Switch
                checked={assignment.is_active}
                onCheckedChange={onToggle}
                disabled={isToggling}
                className="data-[state=checked]:bg-emerald-600"
              />
            </div>
          </TooltipTrigger>
          <TooltipContent>
            {assignment.is_active ? 'Click to deactivate' : 'Click to activate'}
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-foreground truncate">
            {assignment.opco_name || assignment.operating_company_id}
          </span>
          {assignment.opco_code && (
            <Badge variant="outline" className="text-[10px] h-4 font-mono shrink-0">
              {assignment.opco_code}
            </Badge>
          )}
        </div>
        <div className="flex items-center gap-3 mt-0.5">
          {assignment.opco_country && (
            <span className="flex items-center gap-1 text-[11px] text-muted-foreground">
              <Globe className="w-3 h-3" />
              {assignment.opco_country}
            </span>
          )}
          {assignment.opco_currency && (
            <span className="text-[11px] text-muted-foreground">
              {assignment.opco_currency}
            </span>
          )}
          {assignment.notes && (
            <span className="flex items-center gap-1 text-[11px] text-muted-foreground truncate">
              <StickyNote className="w-3 h-3 shrink-0" />
              {assignment.notes}
            </span>
          )}
        </div>
      </div>

      {/* Remove */}
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7 text-muted-foreground hover:text-destructive shrink-0"
              onClick={onRemove}
            >
              <Trash2 className="w-3.5 h-3.5" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>Remove from wave</TooltipContent>
        </Tooltip>
      </TooltipProvider>
    </div>
  );
}

// ─── OpCo Picker Dialog ──────────────────────────────────────────────────────

interface OpCoPickerDialogProps {
  waveId: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

function OpCoPickerDialog({ waveId, open, onOpenChange }: OpCoPickerDialogProps) {
  const [search, setSearch] = useState('');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  const { data: available, isLoading } = useAvailableOpCos(waveId, open);
  const bulkAssignMutation = useBulkAssignOpCos(waveId);
  const singleAssignMutation = useAssignOpCo(waveId);

  const filtered = (available ?? []).filter(
    (opco: AvailableOpCo) =>
      opco.opco_name.toLowerCase().includes(search.toLowerCase()) ||
      opco.opco_code.toLowerCase().includes(search.toLowerCase())
  );

  const toggleSelection = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleAssign = () => {
    if (selectedIds.length === 0) return;

    if (selectedIds.length === 1) {
      singleAssignMutation.mutate(
        { operating_company_id: selectedIds[0] },
        {
          onSuccess: () => {
            setSelectedIds([]);
            setSearch('');
            onOpenChange(false);
          },
        }
      );
    } else {
      bulkAssignMutation.mutate(
        { operating_company_ids: selectedIds },
        {
          onSuccess: () => {
            setSelectedIds([]);
            setSearch('');
            onOpenChange(false);
          },
        }
      );
    }
  };

  const isPending = singleAssignMutation.isPending || bulkAssignMutation.isPending;

  return (
    <Dialog
      open={open}
      onOpenChange={(val) => {
        if (!val) {
          setSelectedIds([]);
          setSearch('');
        }
        onOpenChange(val);
      }}
    >
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Building2 className="w-4 h-4 text-blue-400" />
            Assign Business Units
          </DialogTitle>
          <DialogDescription>
            Select project BU's to assign to this wave.
          </DialogDescription>
        </DialogHeader>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            placeholder="Search by name or code..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 h-9 text-sm"
          />
        </div>

        {/* OpCo List */}
        <div className="max-h-64 overflow-y-auto space-y-1 border rounded-lg p-1">
          {isLoading ? (
            <div className="space-y-2 p-2">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-10 rounded" />
              ))}
            </div>
          ) : filtered.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-6 text-center">
              <AlertCircle className="w-8 h-8 text-muted-foreground/30 mb-2" />
              <p className="text-sm text-muted-foreground">
                {(available ?? []).length === 0
                  ? "All project BU's are already assigned."
                  : "No BU's match your search."}
              </p>
            </div>
          ) : (
            filtered.map((opco: AvailableOpCo) => (
              <PickerRow
                key={opco.id}
                opco={opco}
                selected={selectedIds.includes(opco.id)}
                onToggle={() => toggleSelection(opco.id)}
              />
            ))
          )}
        </div>

        {/* Footer */}
        <DialogFooter className="gap-2">
          <div className="flex-1 text-xs text-muted-foreground">
            {selectedIds.length > 0 && `${selectedIds.length} selected`}
          </div>
          <Button variant="outline" size="sm" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button
            size="sm"
            onClick={handleAssign}
            disabled={selectedIds.length === 0 || isPending}
          >
            {isPending
              ? 'Assigning...'
              : `Assign${selectedIds.length > 0 ? ` (${selectedIds.length})` : ''}`}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Picker Row ──────────────────────────────────────────────────────────────

function PickerRow({
  opco,
  selected,
  onToggle,
}: {
  opco: AvailableOpCo;
  selected: boolean;
  onToggle: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onToggle}
      className={`
        w-full flex items-center gap-3 p-2.5 rounded-md text-left transition-colors
        ${selected
          ? 'bg-primary/10 border border-primary/30'
          : 'hover:bg-muted/50 border border-transparent'
        }
      `}
    >
      <Checkbox checked={selected} className="pointer-events-none" />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-foreground truncate">
            {opco.opco_name}
          </span>
          <Badge variant="outline" className="text-[10px] h-4 font-mono shrink-0">
            {opco.opco_code}
          </Badge>
        </div>
        <div className="flex items-center gap-2 mt-0.5">
          {opco.country && (
            <span className="text-[11px] text-muted-foreground">{opco.country}</span>
          )}
          {opco.legal_entity && (
            <span className="text-[11px] text-muted-foreground truncate">
              {opco.legal_entity}
            </span>
          )}
        </div>
      </div>
    </button>
  );
}
