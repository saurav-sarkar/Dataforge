// ============================================================================
// Rule Create / Edit Dialog
// ============================================================================

import { useState, useEffect } from 'react';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import { ScrollArea } from '@/components/ui/scroll-area';
import { useCreateRule, useUpdateRule, useRuleCategories, useRuleScopes } from '@/hooks/useRulesCatalog';
import type { RuleResponse, RuleStatus, RuleType } from '@/lib/rules-types';

const RULE_STATUSES: RuleStatus[] = ['DRAFT', 'ACTIVE', 'PAUSED', 'INACTIVE', 'REVIEW', 'DEPRECATED'];
const RULE_TYPES: RuleType[] = ['REGEX', 'FUNCTION', 'VALIDATION', 'TRANSFORMATION', 'LOOKUP', 'API', 'SQL', 'PYTHON', 'COMPOSITE'];

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  rule?: RuleResponse | null;
}

export default function RuleFormDialog({ open, onOpenChange, rule }: Props) {
  const isEdit = !!rule;
  const createRule = useCreateRule();
  const updateRule = useUpdateRule();
  const { data: categories = [] } = useRuleCategories();
  const { data: scopes = [] } = useRuleScopes();

  const [ruleCode, setRuleCode] = useState('');
  const [ruleName, setRuleName] = useState('');
  const [description, setDescription] = useState('');
  const [reason, setReason] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [scopeId, setScopeId] = useState('');
  const [ruleType, setRuleType] = useState<RuleType>('REGEX');
  const [exampleBefore, setExampleBefore] = useState('');
  const [exampleAfter, setExampleAfter] = useState('');
  const [priority, setPriority] = useState(100);
  const [executionOrder, setExecutionOrder] = useState(0);
  const [isBlocking, setIsBlocking] = useState(false);
  const [status, setStatus] = useState<RuleStatus>('DRAFT');
  const [version, setVersion] = useState('1.0');
  const [ruleDefinition, setRuleDefinition] = useState('{}');
  const [tags, setTags] = useState('');
  const [businessOwner, setBusinessOwner] = useState('');
  const [technicalOwner, setTechnicalOwner] = useState('');

  useEffect(() => {
    if (rule) {
      setRuleCode(rule.rule_code);
      setRuleName(rule.rule_name);
      setDescription(rule.description);
      setReason(rule.reason ?? '');
      setCategoryId(rule.category_id);
      setScopeId(rule.scope_id);
      setRuleType(rule.rule_type);
      setExampleBefore(rule.example_before ?? '');
      setExampleAfter(rule.example_after ?? '');
      setPriority(rule.priority);
      setExecutionOrder(rule.execution_order);
      setIsBlocking(rule.is_blocking);
      setStatus(rule.status);
      setVersion(rule.version);
      setRuleDefinition(JSON.stringify(rule.rule_definition ?? {}, null, 2));
      setTags((rule.tags ?? []).join(', '));
      setBusinessOwner(rule.business_owner ?? '');
      setTechnicalOwner(rule.technical_owner ?? '');
    } else {
      setRuleCode(''); setRuleName(''); setDescription(''); setReason('');
      setCategoryId(''); setScopeId(''); setRuleType('REGEX');
      setExampleBefore(''); setExampleAfter('');
      setPriority(100); setExecutionOrder(0); setIsBlocking(false);
      setStatus('DRAFT'); setVersion('1.0'); setRuleDefinition('{}');
      setTags(''); setBusinessOwner(''); setTechnicalOwner('');
    }
  }, [rule, open]);

  const handleSubmit = () => {
    let parsedDef: Record<string, unknown> = {};
    try { parsedDef = JSON.parse(ruleDefinition); } catch { /* keep empty */ }

    const parsedTags = tags ? tags.split(',').map(t => t.trim()).filter(Boolean) : undefined;

    if (isEdit && rule) {
      updateRule.mutate({ id: rule.id, data: {
        rule_name: ruleName, description, reason: reason || undefined,
        rule_type: ruleType, rule_definition: parsedDef,
        example_before: exampleBefore || undefined, example_after: exampleAfter || undefined,
        priority, execution_order: executionOrder, is_blocking: isBlocking,
        status, version, tags: parsedTags,
        business_owner: businessOwner || undefined, technical_owner: technicalOwner || undefined,
      }}, { onSuccess: () => onOpenChange(false) });
    } else {
      createRule.mutate({
        rule_code: ruleCode, rule_name: ruleName, description,
        reason: reason || undefined, category_id: categoryId, scope_id: scopeId,
        rule_type: ruleType, rule_definition: parsedDef,
        example_before: exampleBefore || undefined, example_after: exampleAfter || undefined,
        priority, execution_order: executionOrder, is_blocking: isBlocking,
        status, version, tags: parsedTags,
        business_owner: businessOwner || undefined, technical_owner: technicalOwner || undefined,
      }, { onSuccess: () => onOpenChange(false) });
    }
  };

  const isPending = createRule.isPending || updateRule.isPending;
  const canSubmit = ruleCode && ruleName && description && categoryId && scopeId;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] flex flex-col">
        <DialogHeader>
          <DialogTitle>{isEdit ? 'Edit Rule' : 'Create Rule'}</DialogTitle>
        </DialogHeader>

        <ScrollArea className="flex-1 pr-4">
          <div className="space-y-4 pb-4">
            {/* Basic Info */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Rule Code</Label>
                <Input className="h-8 text-xs mt-1 font-mono" value={ruleCode}
                  onChange={(e) => setRuleCode(e.target.value)} placeholder="ADDR-G-001"
                  disabled={isEdit} />
              </div>
              <div>
                <Label className="text-xs">Rule Name</Label>
                <Input className="h-8 text-xs mt-1" value={ruleName}
                  onChange={(e) => setRuleName(e.target.value)} placeholder="Remove extra spaces" />
              </div>
            </div>

            <div>
              <Label className="text-xs">Description</Label>
              <Textarea className="text-xs mt-1" rows={2} value={description}
                onChange={(e) => setDescription(e.target.value)} />
            </div>

            <div>
              <Label className="text-xs">Reason</Label>
              <Textarea className="text-xs mt-1" rows={2} value={reason}
                onChange={(e) => setReason(e.target.value)} />
            </div>

            {/* Classification */}
            <div className="grid grid-cols-3 gap-3">
              <div>
                <Label className="text-xs">Category</Label>
                <Select value={categoryId} onValueChange={setCategoryId}>
                  <SelectTrigger className="h-8 text-xs mt-1"><SelectValue placeholder="Select..." /></SelectTrigger>
                  <SelectContent>
                    {categories.map(c => (
                      <SelectItem key={c.id} value={c.id}>{c.category_name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs">Scope</Label>
                <Select value={scopeId} onValueChange={setScopeId}>
                  <SelectTrigger className="h-8 text-xs mt-1"><SelectValue placeholder="Select..." /></SelectTrigger>
                  <SelectContent>
                    {scopes.map(s => (
                      <SelectItem key={s.id} value={s.id}>{s.scope_name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs">Type</Label>
                <Select value={ruleType} onValueChange={(v) => setRuleType(v as RuleType)}>
                  <SelectTrigger className="h-8 text-xs mt-1"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {RULE_TYPES.map(t => <SelectItem key={t} value={t}>{t}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Examples */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs">Example Before</Label>
                <Textarea className="text-xs mt-1 font-mono" rows={2} value={exampleBefore}
                  onChange={(e) => setExampleBefore(e.target.value)} />
              </div>
              <div>
                <Label className="text-xs">Example After</Label>
                <Textarea className="text-xs mt-1 font-mono" rows={2} value={exampleAfter}
                  onChange={(e) => setExampleAfter(e.target.value)} />
              </div>
            </div>

            {/* Execution */}
            <div className="grid grid-cols-4 gap-3">
              <div>
                <Label className="text-xs">Priority</Label>
                <Input type="number" className="h-8 text-xs mt-1" value={priority}
                  onChange={(e) => setPriority(Number(e.target.value))} />
              </div>
              <div>
                <Label className="text-xs">Execution Order</Label>
                <Input type="number" className="h-8 text-xs mt-1" value={executionOrder}
                  onChange={(e) => setExecutionOrder(Number(e.target.value))} />
              </div>
              <div>
                <Label className="text-xs">Status</Label>
                <Select value={status} onValueChange={(v) => setStatus(v as RuleStatus)}>
                  <SelectTrigger className="h-8 text-xs mt-1"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {RULE_STATUSES.map(s => <SelectItem key={s} value={s}>{s}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs">Version</Label>
                <Input className="h-8 text-xs mt-1" value={version}
                  onChange={(e) => setVersion(e.target.value)} />
              </div>
            </div>

            <div className="flex items-center gap-2">
              <Switch checked={isBlocking} onCheckedChange={setIsBlocking} />
              <Label className="text-xs">Blocking rule (halts pipeline on failure)</Label>
            </div>

            {/* Rule Definition */}
            <div>
              <Label className="text-xs">Rule Definition (JSON)</Label>
              <Textarea className="text-xs mt-1 font-mono" rows={4} value={ruleDefinition}
                onChange={(e) => setRuleDefinition(e.target.value)} />
            </div>

            {/* Ownership */}
            <div className="grid grid-cols-3 gap-3">
              <div>
                <Label className="text-xs">Tags (comma-separated)</Label>
                <Input className="h-8 text-xs mt-1" value={tags}
                  onChange={(e) => setTags(e.target.value)} placeholder="address, cleanup" />
              </div>
              <div>
                <Label className="text-xs">Business Owner</Label>
                <Input className="h-8 text-xs mt-1" value={businessOwner}
                  onChange={(e) => setBusinessOwner(e.target.value)} />
              </div>
              <div>
                <Label className="text-xs">Technical Owner</Label>
                <Input className="h-8 text-xs mt-1" value={technicalOwner}
                  onChange={(e) => setTechnicalOwner(e.target.value)} />
              </div>
            </div>
          </div>
        </ScrollArea>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={isPending || !canSubmit}>
            {isPending ? 'Saving...' : isEdit ? 'Update' : 'Create'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
