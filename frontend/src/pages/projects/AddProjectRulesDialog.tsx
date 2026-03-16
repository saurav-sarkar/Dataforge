// ============================================================================
// Add Rules Dialog — multi-select rules to add to a project
// ============================================================================

import { useState, useMemo } from 'react';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

import { Search } from 'lucide-react';
import { useRules, useRuleCategories, useBulkAddProjectRules } from '@/hooks/useRulesCatalog';
import { RULE_STATUS_CONFIG, RULE_TYPE_CONFIG } from '@/lib/rules-types';
import type { RuleStatus } from '@/lib/rules-types';

const __ALL = '__all__';

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  existingRuleIds: Set<string>;
}

export default function AddProjectRulesDialog({ open, onOpenChange, projectId, existingRuleIds }: Props) {
  const [search, setSearch] = useState('');
  const [filterCategory, setFilterCategory] = useState(__ALL);
  const [filterStatus, setFilterStatus] = useState(__ALL);
  const [selected, setSelected] = useState<Set<string>>(new Set());

  const { data: categories = [] } = useRuleCategories();
  const { data } = useRules({
    limit: 500,
    ...(filterCategory !== __ALL ? { category_id: filterCategory } : {}),
    ...(filterStatus !== __ALL ? { status: filterStatus as RuleStatus } : {}),
  });

  const bulkAdd = useBulkAddProjectRules();

  // Filter out already-assigned rules + search
  const availableRules = useMemo(() => {
    const rules = data?.items ?? [];
    return rules.filter(r => {
      if (existingRuleIds.has(r.id)) return false;
      if (search) {
        const q = search.toLowerCase();
        return r.rule_code.toLowerCase().includes(q)
          || r.rule_name.toLowerCase().includes(q)
          || r.description.toLowerCase().includes(q);
      }
      return true;
    });
  }, [data, existingRuleIds, search]);

  const toggleRule = (ruleId: string) => {
    setSelected(prev => {
      const next = new Set(prev);
      if (next.has(ruleId)) next.delete(ruleId); else next.add(ruleId);
      return next;
    });
  };

  const toggleAll = () => {
    if (selected.size === availableRules.length) {
      setSelected(new Set());
    } else {
      setSelected(new Set(availableRules.map(r => r.id)));
    }
  };

  const handleAdd = () => {
    if (selected.size === 0) return;
    bulkAdd.mutate({
      project_id: projectId,
      rule_ids: Array.from(selected),
      is_mandatory: true,
      start_order: 1,
      added_by: 'admin',
    }, {
      onSuccess: () => {
        setSelected(new Set());
        onOpenChange(false);
      },
    });
  };

  const catMap = useMemo(() => new Map(categories.map(c => [c.id, c])), [categories]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-[90vw] w-full p-0 gap-0" style={{ maxHeight: '80vh', display: 'flex', flexDirection: 'column' }}>
        <DialogHeader className="px-6 pt-6 pb-4 flex-shrink-0">
          <DialogTitle>Add Rules to Project</DialogTitle>
        </DialogHeader>

        {/* Filters */}
        <div className="flex items-center gap-2 px-6 pb-3 flex-shrink-0">
          <div className="relative flex-1">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted-foreground" />
            <Input className="h-8 text-xs pl-8" placeholder="Search rules..."
              value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <Select value={filterCategory} onValueChange={setFilterCategory}>
            <SelectTrigger className="h-8 text-xs w-[150px]"><SelectValue placeholder="Category" /></SelectTrigger>
            <SelectContent>
              <SelectItem value={__ALL}>All Categories</SelectItem>
              {categories.map(c => (
                <SelectItem key={c.id} value={c.id}>{c.category_name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={filterStatus} onValueChange={setFilterStatus}>
            <SelectTrigger className="h-8 text-xs w-[120px]"><SelectValue placeholder="Status" /></SelectTrigger>
            <SelectContent>
              <SelectItem value={__ALL}>All</SelectItem>
              {(Object.keys(RULE_STATUS_CONFIG) as RuleStatus[]).map(s => (
                <SelectItem key={s} value={s}>{RULE_STATUS_CONFIG[s].label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* Select All — sticky */}
        {availableRules.length > 0 && (
          <div className="flex items-center gap-3 px-6 py-2 border-y bg-muted/30 flex-shrink-0">
            <Checkbox
              checked={selected.size > 0 && selected.size === availableRules.length}
              onCheckedChange={toggleAll} />
            <span className="text-xs font-medium text-muted-foreground">
              {selected.size > 0 ? `${selected.size} selected` : `${availableRules.length} available`}
            </span>
          </div>
        )}

        {/* Rules List — scrollable */}
        <div className="overflow-y-auto flex-1 min-h-0 px-3">
          {availableRules.length === 0 ? (
            <div className="text-center py-8 text-sm text-muted-foreground">
              No available rules to add
            </div>
          ) : (
            availableRules.map(rule => {
              const cat = catMap.get(rule.category_id);
              const stCfg = RULE_STATUS_CONFIG[rule.status];
              const tpCfg = RULE_TYPE_CONFIG[rule.rule_type];
              return (
                <div key={rule.id}
                  className="flex items-center gap-3 px-3 py-2 border-b border-border/50 hover:bg-muted/20 cursor-pointer rounded"
                  onClick={() => toggleRule(rule.id)}>
                  <Checkbox checked={selected.has(rule.id)} onCheckedChange={() => toggleRule(rule.id)} />
                  <span className="font-mono text-[10px] text-muted-foreground w-24 shrink-0">{rule.rule_code}</span>
                  <div className="w-48 shrink-0">
                    <p className="text-xs font-medium truncate">{rule.rule_name}</p>
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs text-muted-foreground">{rule.description}</p>
                  </div>
                  {cat && <Badge variant="outline" className="text-[10px] shrink-0">{cat.category_name}</Badge>}
                  <Badge variant="secondary" className="text-[10px] shrink-0"
                    style={{ backgroundColor: (tpCfg?.color ?? '#888') + '20', color: tpCfg?.color }}>
                    {tpCfg?.label ?? rule.rule_type}
                  </Badge>
                  <Badge variant="outline" className="text-[10px] shrink-0"
                    style={{ borderColor: stCfg?.color, color: stCfg?.color }}>
                    {stCfg?.label ?? rule.status}
                  </Badge>
                </div>
              );
            })
          )}
        </div>

        <DialogFooter className="px-6 py-4 border-t flex-shrink-0">
          <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button onClick={handleAdd} disabled={selected.size === 0 || bulkAdd.isPending}>
            {bulkAdd.isPending ? 'Adding...' : `Add ${selected.size} Rule${selected.size !== 1 ? 's' : ''}`}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
