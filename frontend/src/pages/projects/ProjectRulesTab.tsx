// ============================================================================
// Project Rules Tab — manage rules assigned to a project
// ============================================================================

import { useState, useCallback, useMemo } from 'react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { Switch } from '@/components/ui/switch';
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Plus, BookOpen, Trash2, CheckCircle, XCircle, Layers, FolderTree } from 'lucide-react';
import {
  useProjectRulesExt, useUpdateProjectRuleExt, useRemoveProjectRule,
} from '@/hooks/useRulesCatalog';
import type { ProjectRuleResponse } from '@/lib/project-types';
import AddProjectRulesDialog from './AddProjectRulesDialog';

interface Props {
  projectId: string;
}

export default function ProjectRulesTab({ projectId }: Props) {
  const { data, isLoading } = useProjectRulesExt(projectId);
  const updateRule = useUpdateProjectRuleExt();
  const removeRule = useRemoveProjectRule();

  const [addDialogOpen, setAddDialogOpen] = useState(false);
  const [removeTarget, setRemoveTarget] = useState<ProjectRuleResponse | null>(null);

  const rules = data?.items ?? [];

  // Summary stats
  const stats = useMemo(() => {
    const total = rules.length;
    const enabled = rules.filter(r => r.is_active).length;
    const disabled = total - enabled;
    const categories = new Set(rules.map(r => r.rule_category).filter(Boolean));
    return { total, enabled, disabled, categories: categories.size };
  }, [rules]);

  // Set of already-assigned rule IDs (for AddDialog filtering)
  const existingRuleIds = useMemo(() => new Set(rules.map(r => r.rule_id)), [rules]);

  const handleToggle = useCallback((rule: ProjectRuleResponse) => {
    updateRule.mutate({ id: rule.id, data: { is_active: !rule.is_active } as never });
  }, [updateRule]);

  const handleRemove = useCallback(() => {
    if (removeTarget) {
      removeRule.mutate(removeTarget.id, { onSuccess: () => setRemoveTarget(null) });
    }
  }, [removeTarget, removeRule]);

  return (
    <div className="space-y-4">
      {/* Summary Cards */}
      <div className="grid grid-cols-4 gap-3">
        <Card>
          <CardContent className="p-3 flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-500/10 flex items-center justify-center">
              <BookOpen className="w-4 h-4 text-blue-500" />
            </div>
            <div>
              <p className="text-lg font-bold">{stats.total}</p>
              <p className="text-[10px] text-muted-foreground">Total Rules</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3 flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-emerald-500/10 flex items-center justify-center">
              <CheckCircle className="w-4 h-4 text-emerald-500" />
            </div>
            <div>
              <p className="text-lg font-bold">{stats.enabled}</p>
              <p className="text-[10px] text-muted-foreground">Enabled</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3 flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-orange-500/10 flex items-center justify-center">
              <XCircle className="w-4 h-4 text-orange-500" />
            </div>
            <div>
              <p className="text-lg font-bold">{stats.disabled}</p>
              <p className="text-[10px] text-muted-foreground">Disabled</p>
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3 flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-purple-500/10 flex items-center justify-center">
              <FolderTree className="w-4 h-4 text-purple-500" />
            </div>
            <div>
              <p className="text-lg font-bold">{stats.categories}</p>
              <p className="text-[10px] text-muted-foreground">Categories</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Actions */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-muted-foreground" />
          <h3 className="text-sm font-semibold">Assigned Rules</h3>
        </div>
        <Button size="sm" onClick={() => setAddDialogOpen(true)}>
          <Plus className="w-3.5 h-3.5 mr-1" /> Add Rules
        </Button>
      </div>

      {/* Rules Table */}
      <Card>
        <CardContent className="p-0">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border bg-muted/30">
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Rule Code</th>
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Name</th>
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Category</th>
                <th className="text-left text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Scope</th>
                <th className="text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Enabled</th>
                <th className="text-center text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2">Order</th>
                <th className="text-right text-[10px] font-semibold uppercase tracking-wider text-muted-foreground px-3 py-2 w-12"></th>
              </tr>
            </thead>
            <tbody>
              {isLoading ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i} className="border-b border-border/50">
                    <td colSpan={7} className="px-3 py-3">
                      <div className="h-4 bg-muted animate-pulse rounded" />
                    </td>
                  </tr>
                ))
              ) : rules.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center py-12 text-sm text-muted-foreground">
                    No rules assigned to this project yet. Click "Add Rules" to get started.
                  </td>
                </tr>
              ) : (
                rules.map(rule => (
                  <tr key={rule.id} className="border-b border-border/50 hover:bg-muted/20 transition-colors">
                    <td className="px-3 py-2">
                      <span className="font-mono text-xs font-medium">{rule.rule_code ?? '—'}</span>
                    </td>
                    <td className="px-3 py-2">
                      <span className="text-xs">{rule.rule_name ?? '—'}</span>
                    </td>
                    <td className="px-3 py-2">
                      {rule.rule_category && (
                        <Badge variant="outline" className="text-[10px]">{rule.rule_category}</Badge>
                      )}
                    </td>
                    <td className="px-3 py-2">
                      {rule.rule_scope && (
                        <Badge variant="outline" className="text-[10px]">{rule.rule_scope}</Badge>
                      )}
                    </td>
                    <td className="px-3 py-2 text-center">
                      <Switch checked={rule.is_active} onCheckedChange={() => handleToggle(rule)} />
                    </td>
                    <td className="px-3 py-2 text-center">
                      <span className="text-xs">{rule.execution_order ?? '—'}</span>
                    </td>
                    <td className="px-3 py-2 text-right">
                      <Button size="icon" variant="ghost" className="h-7 w-7 text-destructive"
                        onClick={() => setRemoveTarget(rule)}>
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>

      {/* Add Dialog */}
      <AddProjectRulesDialog
        open={addDialogOpen}
        onOpenChange={setAddDialogOpen}
        projectId={projectId}
        existingRuleIds={existingRuleIds}
      />

      {/* Remove Confirmation */}
      <AlertDialog open={!!removeTarget} onOpenChange={(open) => { if (!open) setRemoveTarget(null); }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Remove Rule</AlertDialogTitle>
            <AlertDialogDescription>
              Remove <strong>{removeTarget?.rule_code}</strong> from this project?
              The rule will remain in the global catalog.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleRemove} className="bg-destructive text-destructive-foreground">
              Remove
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
