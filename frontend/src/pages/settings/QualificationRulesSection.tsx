/**
 * QualificationRulesSection — Settings component for managing qualification rules.
 *
 * Entity type selector, rules table with editable weights, is_active toggle,
 * is_stub badge, config editor, weight validation, clone button.
 */
import { useState } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import { Loader2, Plus, Copy, CheckCircle2, AlertTriangle, Settings2 } from 'lucide-react';

import { useEntityTypes } from '@/hooks/useProjectData';
import {
  useQualificationRules,
  useWeightValidation,
  useUpdateRule,
  useCreateRule,
  useDeleteRule,
  useCloneRules,
} from '@/hooks/useQualification';
import DimensionConfigSheet from '@/components/DimensionConfigSheet';
import type { QualificationRule, QualificationRuleCreate } from '@/lib/qualification-types';
import { LOAD_METHODS } from '@/lib/qualification-types';

export default function QualificationRulesSection() {
  const [entityTypeId, setEntityTypeId] = useState<string>('');
  const [loadMethod, setLoadMethod] = useState<string>('REST_API');
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [showCloneDialog, setShowCloneDialog] = useState(false);
  const [cloneTargetId, setCloneTargetId] = useState<string>('');
  const [configRule, setConfigRule] = useState<QualificationRule | null>(null);

  // Entity types
  const { data: entityTypesData } = useEntityTypes();
  const entityTypes = entityTypesData?.items ?? [];

  // Rules for selected entity + load method
  const { data: rules, isLoading } = useQualificationRules(entityTypeId || undefined, loadMethod || undefined);

  // Weight validation
  const { data: weightValidation } = useWeightValidation(entityTypeId || undefined, loadMethod || undefined);

  // Mutations
  const updateRule = useUpdateRule();
  const createRule = useCreateRule();
  const deleteRule = useDeleteRule();
  const cloneRules = useCloneRules();

  const handleWeightChange = (rule: QualificationRule, newWeight: string) => {
    const weight = parseFloat(newWeight);
    if (!isNaN(weight) && weight >= 0 && weight <= 1) {
      updateRule.mutate({ id: rule.id, data: { weight } });
    }
  };

  const handleToggleActive = (rule: QualificationRule) => {
    updateRule.mutate({ id: rule.id, data: { is_active: !rule.is_active } });
  };

  const handleDelete = (ruleId: string) => {
    deleteRule.mutate(ruleId);
  };

  const handleClone = () => {
    if (entityTypeId && cloneTargetId) {
      cloneRules.mutate(
        { source_entity_id: entityTypeId, target_entity_id: cloneTargetId },
        { onSuccess: () => setShowCloneDialog(false) },
      );
    }
  };

  return (
    <div className="space-y-4">
      {/* Entity Selector + Actions */}
      <div className="flex items-center gap-3">
        <Select value={entityTypeId} onValueChange={setEntityTypeId}>
          <SelectTrigger className="h-8 w-64 text-xs">
            <SelectValue placeholder="Select entity type..." />
          </SelectTrigger>
          <SelectContent>
            {entityTypes.map((et) => (
              <SelectItem key={et.id} value={et.id}>
                {et.entity_name} ({et.entity_code})
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={loadMethod} onValueChange={setLoadMethod}>
          <SelectTrigger className="h-8 w-40 text-xs">
            <SelectValue placeholder="Load method..." />
          </SelectTrigger>
          <SelectContent>
            {LOAD_METHODS.map((lm) => (
              <SelectItem key={lm.value} value={lm.value}>
                {lm.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {entityTypeId && (
          <>
            <Button
              size="sm" variant="outline" className="gap-1.5 text-xs"
              onClick={() => setShowAddDialog(true)}
            >
              <Plus className="w-3.5 h-3.5" /> Add Dimension
            </Button>
            <Button
              size="sm" variant="outline" className="gap-1.5 text-xs"
              onClick={() => setShowCloneDialog(true)}
            >
              <Copy className="w-3.5 h-3.5" /> Clone to Entity
            </Button>
          </>
        )}
      </div>

      {/* Weight Validation */}
      {weightValidation && (
        <div className={`flex items-center gap-2 text-xs px-3 py-2 rounded-md ${
          weightValidation.is_valid
            ? 'bg-emerald-500/10 text-emerald-400'
            : 'bg-amber-500/10 text-amber-400'
        }`}>
          {weightValidation.is_valid
            ? <CheckCircle2 className="w-3.5 h-3.5" />
            : <AlertTriangle className="w-3.5 h-3.5" />
          }
          Active weights sum: {weightValidation.total_weight.toFixed(4)}
          {' '} ({weightValidation.active_dimensions} active, {weightValidation.stub_dimensions} stubs)
          {!weightValidation.is_valid && ' — should sum to 1.0'}
        </div>
      )}

      {/* Rules Table */}
      {!entityTypeId ? (
        <Card className="p-8">
          <p className="text-sm text-muted-foreground text-center">
            Select an entity type to view and manage qualification rules.
          </p>
        </Card>
      ) : isLoading ? (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
        </div>
      ) : (
        <Card>
          <CardContent className="p-0">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border bg-muted/30">
                  {['Dim', 'Name', 'Weight', 'Active', 'Stub', 'Description', ''].map(h => (
                    <th key={h} className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider px-4 py-3 text-left">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(rules ?? []).map((rule) => (
                  <tr key={rule.id} className="border-b border-border/50 hover:bg-muted/20">
                    <td className="px-4 py-2.5">
                      <Badge variant="outline" className="text-[10px] font-mono font-bold">
                        {rule.dimension_code}
                      </Badge>
                    </td>
                    <td className="px-4 py-2.5 text-xs text-foreground">{rule.dimension_name}</td>
                    <td className="px-4 py-2.5">
                      <Input
                        type="number"
                        step="0.01"
                        min="0"
                        max="1"
                        value={Number(rule.weight)}
                        className="h-7 w-20 text-xs font-mono"
                        onChange={(e) => handleWeightChange(rule, e.target.value)}
                      />
                    </td>
                    <td className="px-4 py-2.5">
                      <Switch
                        checked={rule.is_active}
                        onCheckedChange={() => handleToggleActive(rule)}
                      />
                    </td>
                    <td className="px-4 py-2.5">
                      {rule.is_stub && (
                        <Badge variant="secondary" className="text-[9px]">stub</Badge>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-[11px] text-muted-foreground max-w-[200px] truncate">
                      {rule.description || '—'}
                    </td>
                    <td className="px-4 py-2.5">
                      <div className="flex items-center gap-1">
                        <Button
                          size="sm" variant="ghost" className="text-[10px] h-6 gap-1"
                          onClick={() => setConfigRule(rule)}
                        >
                          <Settings2 className="w-3 h-3" /> Configure
                        </Button>
                        <Button
                          size="sm" variant="ghost" className="text-[10px] text-red-400 h-6"
                          onClick={() => handleDelete(rule.id)}
                        >
                          Deactivate
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}

      {/* Add Dimension Dialog */}
      <AddDimensionDialog
        open={showAddDialog}
        onClose={() => setShowAddDialog(false)}
        entityTypeId={entityTypeId}
        loadMethod={loadMethod}
        onCreate={(data) => {
          createRule.mutate(data, { onSuccess: () => setShowAddDialog(false) });
        }}
      />

      {/* Dimension Config Sheet */}
      <DimensionConfigSheet
        rule={configRule}
        open={configRule !== null}
        onClose={() => setConfigRule(null)}
      />

      {/* Clone Dialog */}
      <Dialog open={showCloneDialog} onOpenChange={setShowCloneDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="text-sm">Clone Rules to Another Entity</DialogTitle>
          </DialogHeader>
          <div className="space-y-3 py-2">
            <Label className="text-xs">Target Entity Type</Label>
            <Select value={cloneTargetId} onValueChange={setCloneTargetId}>
              <SelectTrigger className="h-8 text-xs">
                <SelectValue placeholder="Select target..." />
              </SelectTrigger>
              <SelectContent>
                {entityTypes
                  .filter((et) => et.id !== entityTypeId)
                  .map((et) => (
                    <SelectItem key={et.id} value={et.id}>
                      {et.entity_name} ({et.entity_code})
                    </SelectItem>
                  ))}
              </SelectContent>
            </Select>
          </div>
          <DialogFooter>
            <Button size="sm" variant="outline" onClick={() => setShowCloneDialog(false)}>
              Cancel
            </Button>
            <Button
              size="sm"
              onClick={handleClone}
              disabled={!cloneTargetId || cloneRules.isPending}
            >
              {cloneRules.isPending ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : 'Clone'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

// ── Add Dimension Dialog ──────────────────────────────────────

function AddDimensionDialog({
  open,
  onClose,
  entityTypeId,
  loadMethod,
  onCreate,
}: {
  open: boolean;
  onClose: () => void;
  entityTypeId: string;
  loadMethod: string;
  onCreate: (data: QualificationRuleCreate) => void;
}) {
  const [form, setForm] = useState({
    dimension_code: '',
    dimension_name: '',
    weight: '0.10',
    is_stub: false,
    description: '',
  });

  const handleSubmit = () => {
    onCreate({
      entity_type_id: entityTypeId,
      load_method: loadMethod,
      dimension_code: form.dimension_code,
      dimension_name: form.dimension_name,
      weight: parseFloat(form.weight),
      is_stub: form.is_stub,
      description: form.description || undefined,
      config: {},
    });
  };

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle className="text-sm">Add Qualification Dimension</DialogTitle>
        </DialogHeader>
        <div className="space-y-3 py-2">
          <div>
            <Label className="text-xs">Dimension Code (e.g. D8)</Label>
            <Input
              className="h-8 text-xs mt-1"
              value={form.dimension_code}
              onChange={(e) => setForm({ ...form, dimension_code: e.target.value })}
              placeholder="D8"
            />
          </div>
          <div>
            <Label className="text-xs">Name</Label>
            <Input
              className="h-8 text-xs mt-1"
              value={form.dimension_name}
              onChange={(e) => setForm({ ...form, dimension_name: e.target.value })}
              placeholder="Custom Dimension"
            />
          </div>
          <div>
            <Label className="text-xs">Weight (0.0 - 1.0)</Label>
            <Input
              type="number"
              step="0.01"
              min="0"
              max="1"
              className="h-8 text-xs mt-1"
              value={form.weight}
              onChange={(e) => setForm({ ...form, weight: e.target.value })}
            />
          </div>
          <div className="flex items-center gap-2">
            <Switch
              checked={form.is_stub}
              onCheckedChange={(v) => setForm({ ...form, is_stub: v })}
            />
            <Label className="text-xs">Is Stub (returns 100, excluded from scoring)</Label>
          </div>
          <div>
            <Label className="text-xs">Description</Label>
            <Input
              className="h-8 text-xs mt-1"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
        </div>
        <DialogFooter>
          <Button size="sm" variant="outline" onClick={onClose}>Cancel</Button>
          <Button size="sm" onClick={handleSubmit} disabled={!form.dimension_code || !form.dimension_name}>
            Create
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
