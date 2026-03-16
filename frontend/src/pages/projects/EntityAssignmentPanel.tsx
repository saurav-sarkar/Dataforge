/**
 * EntityAssignmentPanel
 * ─────────────────────────────────────────────────────────────────────────────
 * Panel for managing Entity Type assignments to a wave.
 * Shows assigned entities grouped by domain (RECEIVABLES, HCM, FINANCIALS).
 * Parent entities display with sub-entities auto-indented below.
 * "+ Assign Entity" opens a catalog picker from global entity_types.
 *
 * File: frontend/src/pages/projects/EntityAssignmentPanel.tsx
 */

import { useState, useMemo } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { Input } from '@/components/ui/input';
import { Checkbox } from '@/components/ui/checkbox';
import { Textarea } from '@/components/ui/textarea';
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
// Collapsible removed — not used in this panel
import {
  Layers,
  Plus,
  Trash2,
  Search,
  ChevronRight,
  ChevronDown,
  GitBranch,
  AlertCircle,
} from 'lucide-react';
import {
  useWaveEntityTree,
  useWaveEntities,
  useAvailableEntities,
  useAssignEntity,
  useBulkAssignEntities,
  useUpdateEntityAssignment,
  useRemoveEntity,
} from '@/hooks/useWaveScope';
import { useProject } from '@/hooks/useProjectData';
import type {
  WaveEntityTreeNode,
  AvailableEntityType,
  WaveEntityAssignmentUpdate,
} from '@/lib/wave-scope-api';

// ─── Domain Colors ────────────────────────────────────────────────────────────

const DOMAIN_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  RECEIVABLES: { bg: 'bg-blue-500/10', text: 'text-blue-400', border: 'border-blue-500/30' },
  FINANCIALS: { bg: 'bg-emerald-500/10', text: 'text-emerald-400', border: 'border-emerald-500/30' },
  HCM: { bg: 'bg-violet-500/10', text: 'text-violet-400', border: 'border-violet-500/30' },
  PAYABLES: { bg: 'bg-amber-500/10', text: 'text-amber-400', border: 'border-amber-500/30' },
  PROCUREMENT: { bg: 'bg-orange-500/10', text: 'text-orange-400', border: 'border-orange-500/30' },
  PROJECTS: { bg: 'bg-cyan-500/10', text: 'text-cyan-400', border: 'border-cyan-500/30' },
  DEFAULT: { bg: 'bg-slate-500/10', text: 'text-slate-400', border: 'border-slate-500/30' },
};

function getDomainStyle(domain: string | null | undefined) {
  return DOMAIN_COLORS[domain ?? 'DEFAULT'] || DOMAIN_COLORS.DEFAULT;
}

const STATUS_STYLES: Record<string, string> = {
  active: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  inactive: 'bg-slate-500/10 text-slate-400 border-slate-500/30',
  completed: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
};

// ═══════════════════════════════════════════════════════════════════════════════
// MAIN COMPONENT
// ═══════════════════════════════════════════════════════════════════════════════

interface EntityAssignmentPanelProps {
  waveId: string;
  projectId: string;
}

export default function EntityAssignmentPanel({ waveId, projectId }: EntityAssignmentPanelProps) {
  const [showPicker, setShowPicker] = useState(false);
  const [removeTarget, setRemoveTarget] = useState<{ id: string; name: string } | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>('all');

  // Queries
  const { data: treeData, isLoading: treeLoading } = useWaveEntityTree(waveId);
  const { data: entityData, isLoading: listLoading } = useWaveEntities(
    waveId,
    statusFilter === 'all' ? undefined : statusFilter
  );

  // Mutations
  const updateMutation = useUpdateEntityAssignment(waveId);
  const removeMutation = useRemoveEntity(waveId);

  const isLoading = treeLoading || listLoading;
  const entityTree = treeData ?? [];
  const entityCount = entityData?.total ?? 0;

  // Group tree nodes by domain
  const groupedByDomain = useMemo(() => {
    const groups: Record<string, WaveEntityTreeNode[]> = {};
    for (const node of entityTree) {
      const domain = node.domain ?? 'UNCATEGORIZED';
      if (!groups[domain]) groups[domain] = [];
      groups[domain].push(node);
    }
    return Object.entries(groups).sort(([a], [b]) => a.localeCompare(b));
  }, [entityTree]);

  const handleRemove = () => {
    if (removeTarget) {
      removeMutation.mutate(removeTarget.id, {
        onSuccess: () => setRemoveTarget(null),
      });
    }
  };

  const handleUpdateStatus = (entityTypeId: string, status: string) => {
    updateMutation.mutate({
      entityTypeId,
      data: { status: status as WaveEntityAssignmentUpdate['status'] },
    });
  };

  return (
    <>
      <Card className="bg-card border-border">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Layers className="w-4 h-4 text-violet-400" />
              <CardTitle className="text-sm font-medium">Entity Types</CardTitle>
              <Badge variant="secondary" className="text-[10px] h-5">
                {entityCount}
              </Badge>
            </div>
            <div className="flex items-center gap-2">
              {/* Status Filter */}
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="h-7 w-[100px] text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All</SelectItem>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="inactive">Inactive</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                </SelectContent>
              </Select>
              <Button
                variant="outline"
                size="sm"
                className="h-7 text-xs gap-1"
                onClick={() => setShowPicker(true)}
              >
                <Plus className="w-3 h-3" />
                Assign Entity
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          {isLoading ? (
            <div className="space-y-3">
              {[1, 2].map((i) => (
                <div key={i} className="space-y-2">
                  <Skeleton className="h-6 w-28" />
                  <Skeleton className="h-14 rounded-lg" />
                  <Skeleton className="h-14 rounded-lg" />
                </div>
              ))}
            </div>
          ) : groupedByDomain.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <Layers className="w-10 h-10 text-muted-foreground/30 mb-3" />
              <p className="text-sm text-muted-foreground mb-1">No entities assigned</p>
              <p className="text-xs text-muted-foreground/70 mb-3">
                Assign entity types from the global catalog to define this wave's scope.
              </p>
              <Button
                variant="outline"
                size="sm"
                className="text-xs gap-1"
                onClick={() => setShowPicker(true)}
              >
                <Plus className="w-3 h-3" />
                Assign First Entity
              </Button>
            </div>
          ) : (
            <div className="space-y-4">
              {groupedByDomain.map(([domain, nodes]) => (
                <DomainGroup
                  key={domain}
                  domain={domain}
                  nodes={nodes}
                  onStatusChange={handleUpdateStatus}
                  onRemove={(id, name) => setRemoveTarget({ id, name })}
                />
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Entity Picker Dialog */}
      <EntityPickerDialog
        waveId={waveId}
        projectId={projectId}
        open={showPicker}
        onOpenChange={setShowPicker}
      />

      {/* Remove Confirmation */}
      <AlertDialog open={!!removeTarget} onOpenChange={() => setRemoveTarget(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Entity from Wave?</AlertDialogTitle>
            <AlertDialogDescription>
              This will remove <strong>{removeTarget?.name}</strong> from this wave's scope.
              If batches exist for this entity, removal will be blocked — set status to "inactive" instead.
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

// ─── Domain Group ─────────────────────────────────────────────────────────────

interface DomainGroupProps {
  domain: string;
  nodes: WaveEntityTreeNode[];
  onStatusChange: (entityTypeId: string, status: string) => void;
  onRemove: (entityTypeId: string, name: string) => void;
}

function DomainGroup({ domain, nodes, onStatusChange, onRemove }: DomainGroupProps) {
  const style = getDomainStyle(domain);

  return (
    <div>
      {/* Domain Header */}
      <div className="flex items-center gap-2 mb-2">
        <Badge
          variant="outline"
          className={`text-[10px] h-5 ${style.bg} ${style.text} ${style.border}`}
        >
          {domain}
        </Badge>
        <span className="text-[10px] text-muted-foreground">
          {nodes.length} {nodes.length === 1 ? 'entity' : 'entities'}
        </span>
      </div>

      {/* Entity Rows */}
      <div className="space-y-1.5">
        {nodes.map((node) => (
          <EntityTreeRow
            key={node.id}
            node={node}
            level={0}
            onStatusChange={onStatusChange}
            onRemove={onRemove}
          />
        ))}
      </div>
    </div>
  );
}

// ─── Entity Tree Row (recursive for sub-entities) ────────────────────────────

interface EntityTreeRowProps {
  node: WaveEntityTreeNode;
  level: number;
  onStatusChange: (entityTypeId: string, status: string) => void;
  onRemove: (entityTypeId: string, name: string) => void;
}

function EntityTreeRow({ node, level, onStatusChange, onRemove }: EntityTreeRowProps) {
  const [expanded, setExpanded] = useState(true);
  const hasChildren = node.children && node.children.length > 0;
  const isParent = node.level === 1;
  const statusStyle = STATUS_STYLES[node.status] || STATUS_STYLES.active;

  return (
    <div>
      <div
        className={`
          flex items-center gap-2 p-2.5 rounded-lg border transition-colors
          hover:bg-muted/40 bg-muted/10 border-border/40
        `}
        style={{ marginLeft: level * 24 }}
      >
        {/* Expand/Collapse for parents */}
        {hasChildren ? (
          <button
            type="button"
            onClick={() => setExpanded(!expanded)}
            className="p-0.5 rounded hover:bg-muted/60"
          >
            {expanded ? (
              <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />
            ) : (
              <ChevronRight className="w-3.5 h-3.5 text-muted-foreground" />
            )}
          </button>
        ) : (
          <div className="w-4.5 flex items-center justify-center">
            {level > 0 ? (
              <GitBranch className="w-3 h-3 text-muted-foreground/50" />
            ) : (
              <div className="w-3" />
            )}
          </div>
        )}

        {/* Entity Info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className={`text-sm ${isParent ? 'font-medium' : 'font-normal'} text-foreground truncate`}>
              {node.entity_name}
            </span>
            <Badge variant="outline" className="text-[10px] h-4 font-mono shrink-0">
              {node.entity_code}
            </Badge>
            <Badge variant="outline" className={`text-[10px] h-4 shrink-0 ${statusStyle}`}>
              {node.status}
            </Badge>
          </div>
          {isParent && hasChildren && (
            <span className="text-[10px] text-muted-foreground">
              {node.children.length} sub-{node.children.length === 1 ? 'entity' : 'entities'}
            </span>
          )}
        </div>

        {/* Priority */}
        {node.priority != null && node.priority > 0 && (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger>
                <Badge variant="outline" className="text-[10px] h-4 shrink-0">
                  P{node.priority}
                </Badge>
              </TooltipTrigger>
              <TooltipContent>Priority {node.priority}</TooltipContent>
            </Tooltip>
          </TooltipProvider>
        )}

        {/* Status Selector */}
        {isParent && (
          <Select
            value={node.status}
            onValueChange={(val) => onStatusChange(node.entity_type_id, val)}
          >
            <SelectTrigger className="h-6 w-[90px] text-[10px] border-none bg-transparent">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="active">Active</SelectItem>
              <SelectItem value="inactive">Inactive</SelectItem>
              <SelectItem value="completed">Completed</SelectItem>
            </SelectContent>
          </Select>
        )}

        {/* Remove (only parent-level) */}
        {isParent && (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-6 w-6 text-muted-foreground hover:text-destructive shrink-0"
                  onClick={() => onRemove(node.entity_type_id, node.entity_name)}
                >
                  <Trash2 className="w-3 h-3" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>Remove from wave</TooltipContent>
            </Tooltip>
          </TooltipProvider>
        )}
      </div>

      {/* Children */}
      {hasChildren && expanded && (
        <div className="mt-1 space-y-1">
          {node.children.map((child) => (
            <EntityTreeRow
              key={child.id || child.entity_type_id}
              node={child}
              level={level + 1}
              onStatusChange={onStatusChange}
              onRemove={onRemove}
            />
          ))}
        </div>
      )}
    </div>
  );
}

// ─── Entity Picker Dialog ────────────────────────────────────────────────────

interface EntityPickerDialogProps {
  waveId: string;
  projectId: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

function EntityPickerDialog({ waveId, projectId, open, onOpenChange }: EntityPickerDialogProps) {
  const [search, setSearch] = useState('');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [scopeNotes, setScopeNotes] = useState('');

  // Get project's ERP system IDs for filtering
  const { data: projectData } = useProject(projectId);
  const erpSystemIds = projectData?.erp_systems?.map((s) => s.erp_system_id);

  const { data: available, isLoading } = useAvailableEntities(
    waveId,
    open,
    erpSystemIds?.length ? erpSystemIds : undefined
  );
  const bulkAssignMutation = useBulkAssignEntities(waveId);
  const singleAssignMutation = useAssignEntity(waveId);

  // Group available entities by domain, show only parent entities (level 1)
  const parentEntities = useMemo(() => {
    return (available ?? []).filter((e: AvailableEntityType) => e.level === 1);
  }, [available]);

  const filtered = parentEntities.filter(
    (e: AvailableEntityType) =>
      e.entity_name.toLowerCase().includes(search.toLowerCase()) ||
      e.entity_code.toLowerCase().includes(search.toLowerCase()) ||
      (e.domain ?? '').toLowerCase().includes(search.toLowerCase())
  );

  // Group filtered by domain
  const grouped = useMemo(() => {
    const groups: Record<string, AvailableEntityType[]> = {};
    for (const entity of filtered) {
      const domain = entity.domain ?? 'UNCATEGORIZED';
      if (!groups[domain]) groups[domain] = [];
      groups[domain].push(entity);
    }
    return Object.entries(groups).sort(([a], [b]) => a.localeCompare(b));
  }, [filtered]);

  const toggleSelection = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleAssign = () => {
    if (selectedIds.length === 0) return;

    const notes = scopeNotes.trim() || undefined;

    if (selectedIds.length === 1) {
      singleAssignMutation.mutate(
        { entity_type_id: selectedIds[0], scope_notes: notes },
        {
          onSuccess: () => {
            resetAndClose();
          },
        }
      );
    } else {
      bulkAssignMutation.mutate(
        { entity_type_ids: selectedIds, scope_notes: notes },
        {
          onSuccess: () => {
            resetAndClose();
          },
        }
      );
    }
  };

  const resetAndClose = () => {
    setSelectedIds([]);
    setSearch('');
    setScopeNotes('');
    onOpenChange(false);
  };

  const isPending = singleAssignMutation.isPending || bulkAssignMutation.isPending;

  return (
    <Dialog
      open={open}
      onOpenChange={(val) => {
        if (!val) {
          setSelectedIds([]);
          setSearch('');
          setScopeNotes('');
        }
        onOpenChange(val);
      }}
    >
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Layers className="w-4 h-4 text-violet-400" />
            Assign Entity Types
          </DialogTitle>
          <DialogDescription>
            Select parent entities to assign. Sub-entities are automatically included.
          </DialogDescription>
        </DialogHeader>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            placeholder="Search by name, code, or domain..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 h-9 text-sm"
          />
        </div>

        {/* Entity Catalog */}
        <div className="max-h-72 overflow-y-auto space-y-3 border rounded-lg p-2">
          {isLoading ? (
            <div className="space-y-2 p-2">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-10 rounded" />
              ))}
            </div>
          ) : grouped.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-6 text-center">
              <AlertCircle className="w-8 h-8 text-muted-foreground/30 mb-2" />
              <p className="text-sm text-muted-foreground">
                {parentEntities.length === 0
                  ? 'All entity types are already assigned to this wave.'
                  : 'No entities match your search.'}
              </p>
            </div>
          ) : (
            grouped.map(([domain, entities]) => {
              const style = getDomainStyle(domain);
              return (
                <div key={domain}>
                  <div className="flex items-center gap-2 mb-1 px-1">
                    <Badge
                      variant="outline"
                      className={`text-[9px] h-4 ${style.bg} ${style.text} ${style.border}`}
                    >
                      {domain}
                    </Badge>
                  </div>
                  <div className="space-y-0.5">
                    {entities.map((entity) => (
                      <EntityPickerRow
                        key={entity.id}
                        entity={entity}
                        selected={selectedIds.includes(entity.id)}
                        onToggle={() => toggleSelection(entity.id)}
                      />
                    ))}
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Optional Scope Notes */}
        {selectedIds.length > 0 && (
          <div>
            <label className="text-xs text-muted-foreground mb-1 block">
              Scope Notes (optional)
            </label>
            <Textarea
              placeholder="E.g., Only US customers for Wave 1..."
              value={scopeNotes}
              onChange={(e) => setScopeNotes(e.target.value)}
              className="h-16 text-sm resize-none"
            />
          </div>
        )}

        {/* Footer */}
        <DialogFooter className="gap-2">
          <div className="flex-1 text-xs text-muted-foreground">
            {selectedIds.length > 0 && `${selectedIds.length} selected — sub-entities auto-included`}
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

// ─── Entity Picker Row ───────────────────────────────────────────────────────

function EntityPickerRow({
  entity,
  selected,
  onToggle,
}: {
  entity: AvailableEntityType;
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
            {entity.entity_name}
          </span>
          <Badge variant="outline" className="text-[10px] h-4 font-mono shrink-0">
            {entity.entity_code}
          </Badge>
        </div>
        <div className="flex items-center gap-2 mt-0.5">
          {entity.erp_module_name && (
            <span className="text-[11px] text-muted-foreground truncate">
              {entity.erp_module_name}
            </span>
          )}
        </div>
      </div>
    </button>
  );
}
