/**
 * DimensionConfigSheet — Right-side Sheet panel for editing dimension config.
 *
 * Opens when clicking "Configure" on a rule row in QualificationRulesSection.
 * Shows typed form fields per dimension (D1-D7) with sub-components for
 * string lists and key-value editors. Falls back to raw JSON for unknown dims.
 */
import { useState, useEffect, useCallback } from 'react';
import {
  Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription, SheetFooter,
} from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select';
import { Loader2, Plus, X, AlertTriangle } from 'lucide-react';

import { useUpdateRule } from '@/hooks/useQualification';
import type { QualificationRule } from '@/lib/qualification-types';

interface Props {
  rule: QualificationRule | null;
  open: boolean;
  onClose: () => void;
}

export default function DimensionConfigSheet({ rule, open, onClose }: Props) {
  const [config, setConfig] = useState<Record<string, any>>({});
  const updateRule = useUpdateRule();

  useEffect(() => {
    if (rule) {
      setConfig(structuredClone(rule.config ?? {}));
    }
  }, [rule]);

  const handleSave = () => {
    if (!rule) return;
    updateRule.mutate(
      { id: rule.id, data: { config } },
      { onSuccess: () => onClose() },
    );
  };

  const setField = useCallback((key: string, value: any) => {
    setConfig((prev) => ({ ...prev, [key]: value }));
  }, []);

  if (!rule) return null;

  const dimCode = rule.dimension_code;

  return (
    <Sheet open={open} onOpenChange={(v) => { if (!v) onClose(); }}>
      <SheetContent side="right" className="sm:max-w-lg w-full overflow-y-auto">
        <SheetHeader>
          <SheetTitle className="text-sm">
            Configure {dimCode} — {rule.dimension_name}
          </SheetTitle>
          <SheetDescription className="text-xs">
            Edit scoring thresholds and parameters for this dimension.
            {rule.load_method && (
              <span className="ml-1 text-muted-foreground">
                (Load Method: {rule.load_method})
              </span>
            )}
          </SheetDescription>
        </SheetHeader>

        <div className="mt-6 space-y-5">
          {dimCode === 'D1' && <D1Fields config={config} setField={setField} />}
          {dimCode === 'D2' && <D2Fields config={config} setField={setField} />}
          {dimCode === 'D3' && <D3Fields config={config} setField={setField} />}
          {dimCode === 'D5' && <D5Fields config={config} setField={setField} />}
          {dimCode === 'D7' && <D7Fields config={config} setField={setField} />}
          {dimCode === 'D8' && <D8Fields config={config} setField={setField} />}
          {(dimCode === 'D4' || dimCode === 'D6') && <StubInfo dimCode={dimCode} />}
          {!['D1','D2','D3','D4','D5','D6','D7','D8'].includes(dimCode) && (
            <RawJsonEditor config={config} setConfig={setConfig} />
          )}
        </div>

        <SheetFooter className="mt-8">
          <Button size="sm" variant="outline" onClick={onClose}>Cancel</Button>
          <Button size="sm" onClick={handleSave} disabled={updateRule.isPending}>
            {updateRule.isPending && <Loader2 className="w-3.5 h-3.5 animate-spin mr-1.5" />}
            Save Config
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}

// ── Typed field helpers ───────────────────────────────────────

interface FieldProps {
  config: Record<string, any>;
  setField: (key: string, value: any) => void;
}

function NumField({ label, field, config, setField, hardBlock }: FieldProps & {
  label: string; field: string; hardBlock?: boolean;
}) {
  return (
    <div>
      <div className="flex items-center gap-2 mb-1">
        <Label className="text-xs">{label}</Label>
        {hardBlock && (
          <Badge variant="outline" className="text-[9px] text-red-400 border-red-400/30">
            HARD BLOCK
          </Badge>
        )}
      </div>
      <Input
        type="number"
        step="any"
        className="h-8 text-xs font-mono"
        value={config[field] ?? ''}
        onChange={(e) => {
          const v = e.target.value;
          setField(field, v === '' ? undefined : parseFloat(v));
        }}
      />
    </div>
  );
}

// ── D1: Structural Integrity ─────────────────────────────────

function D1Fields({ config, setField }: FieldProps) {
  return (
    <div className="space-y-4">
      <p className="text-[11px] text-muted-foreground">
        Structural integrity thresholds — penalties for malformed data, encoding issues, and special characters.
      </p>
      <NumField label="Malformed Penalty Factor" field="malformed_penalty_factor" config={config} setField={setField} />
      <NumField label="Row Shift Penalty Factor" field="row_shift_penalty_factor" config={config} setField={setField} />
      <NumField label="Encoding Error Penalty" field="encoding_error_penalty" config={config} setField={setField} />
      <NumField label="Special Char Threshold (%)" field="special_char_threshold_pct" config={config} setField={setField} />
      <NumField label="Multiline Threshold (%)" field="multiline_threshold_pct" config={config} setField={setField} />
      <NumField label="Comma-in-Cell Threshold (%)" field="comma_in_cell_threshold_pct" config={config} setField={setField} />
      <NumField label="Row Shift Block (%)" field="row_shift_block_pct" config={config} setField={setField} hardBlock />
    </div>
  );
}

// ── D2: Mandatory Completeness ───────────────────────────────

function D2Fields({ config, setField }: FieldProps) {
  return (
    <div className="space-y-4">
      <p className="text-[11px] text-muted-foreground">
        Mandatory column completeness — specify required columns and minimum completeness thresholds.
      </p>
      <div>
        <Label className="text-xs mb-1 block">Mandatory Columns</Label>
        <StringListEditor
          value={config.mandatory_columns ?? []}
          onChange={(v) => setField('mandatory_columns', v)}
          placeholder="Column name..."
        />
      </div>
      <NumField label="Min Completeness (%)" field="min_completeness_pct" config={config} setField={setField} hardBlock />
    </div>
  );
}

// ── D3: Domain Validity ──────────────────────────────────────

function D3Fields({ config, setField }: FieldProps) {
  return (
    <div className="space-y-4">
      <p className="text-[11px] text-muted-foreground">
        Domain validity rules — max lengths, regex patterns, and valid value lists per column.
      </p>
      <div>
        <Label className="text-xs mb-1 block">Max Lengths (column → max chars)</Label>
        <KeyValueEditor
          value={config.max_lengths ?? {}}
          onChange={(v) => setField('max_lengths', v)}
          keyPlaceholder="Column name"
          valuePlaceholder="Max length"
          valueType="number"
        />
      </div>
      <div>
        <Label className="text-xs mb-1 block">Patterns (column → regex)</Label>
        <KeyValueEditor
          value={config.patterns ?? {}}
          onChange={(v) => setField('patterns', v)}
          keyPlaceholder="Column name"
          valuePlaceholder="Regex pattern"
        />
      </div>
      <div>
        <Label className="text-xs mb-1 block">Valid Values (column → comma-separated)</Label>
        <KeyValueEditor
          value={config.valid_values ?? {}}
          onChange={(v) => setField('valid_values', v)}
          keyPlaceholder="Column name"
          valuePlaceholder="val1, val2, val3"
        />
      </div>
    </div>
  );
}

// ── D5: Uniqueness & Duplicates ──────────────────────────────

function D5Fields({ config, setField }: FieldProps) {
  return (
    <div className="space-y-4">
      <p className="text-[11px] text-muted-foreground">
        Duplicate detection — define natural keys and composite key groups for uniqueness checks.
      </p>
      <div>
        <Label className="text-xs mb-1 block">Natural Key Columns</Label>
        <StringListEditor
          value={config.natural_key_columns ?? []}
          onChange={(v) => setField('natural_key_columns', v)}
          placeholder="Column name..."
        />
      </div>
      <NumField label="Block Threshold (%)" field="block_threshold_pct" config={config} setField={setField} hardBlock />
      <div>
        <Label className="text-xs mb-1 block">Composite Keys (comma-separated groups)</Label>
        <StringListEditor
          value={config.composite_keys ?? []}
          onChange={(v) => setField('composite_keys', v)}
          placeholder="col1, col2, col3"
        />
      </div>
    </div>
  );
}

// ── D7: Date Effectivity ─────────────────────────────────────

function D7Fields({ config, setField }: FieldProps) {
  return (
    <div className="space-y-4">
      <p className="text-[11px] text-muted-foreground">
        Date validation — specify date columns, expected format, tolerance for future dates, and overlap checks.
      </p>
      <div>
        <Label className="text-xs mb-1 block">Date Columns</Label>
        <StringListEditor
          value={config.date_columns ?? []}
          onChange={(v) => setField('date_columns', v)}
          placeholder="Column name..."
        />
      </div>
      <div>
        <Label className="text-xs mb-1 block">Date Format</Label>
        <Select
          value={config.date_format ?? 'auto'}
          onValueChange={(v) => setField('date_format', v)}
        >
          <SelectTrigger className="h-8 text-xs">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="auto">Auto-detect</SelectItem>
            <SelectItem value="YYYY-MM-DD">YYYY-MM-DD</SelectItem>
            <SelectItem value="DD/MM/YYYY">DD/MM/YYYY</SelectItem>
            <SelectItem value="MM/DD/YYYY">MM/DD/YYYY</SelectItem>
            <SelectItem value="DD-Mon-YYYY">DD-Mon-YYYY</SelectItem>
            <SelectItem value="YYYY/MM/DD">YYYY/MM/DD</SelectItem>
          </SelectContent>
        </Select>
      </div>
      <NumField label="Future Date Tolerance (days)" field="future_date_tolerance_days" config={config} setField={setField} />
      <div className="flex items-center gap-2">
        <Switch
          checked={config.check_overlapping ?? false}
          onCheckedChange={(v) => setField('check_overlapping', v)}
        />
        <Label className="text-xs">Check Overlapping Date Ranges</Label>
      </div>
    </div>
  );
}

// ── D8: Business Rule Compliance ─────────────────────────────

const RULE_TYPES = [
  { value: 'cross_column_not_null', label: 'Cross-Column Not Null' },
  { value: 'expected_cardinality', label: 'Expected Cardinality' },
  { value: 'not_all_same', label: 'Not All Same' },
  { value: 'value_present', label: 'Value Present' },
  { value: 'numeric_format', label: 'Numeric Format' },
] as const;

function D8Fields({ config, setField }: FieldProps) {
  const rules: any[] = config.business_rules ?? [];

  const addRule = (type: string) => {
    const base: Record<string, any> = { type, rule_id: `${type}_${rules.length + 1}` };
    if (type === 'cross_column_not_null') {
      base.primary_col = '';
      base.dependent_col = '';
      base.max_gap_pct = 10;
    } else if (type === 'expected_cardinality') {
      base.column = '';
      base.min_distinct = 2;
      base.max_distinct = 100;
    } else if (type === 'not_all_same') {
      base.column = '';
    } else if (type === 'value_present') {
      base.column = '';
      base.required_value = '';
    } else if (type === 'numeric_format') {
      base.column = '';
    }
    setField('business_rules', [...rules, base]);
  };

  const updateRuleField = (idx: number, key: string, value: any) => {
    const next = [...rules];
    next[idx] = { ...next[idx], [key]: value };
    setField('business_rules', next);
  };

  const removeRule = (idx: number) => {
    setField('business_rules', rules.filter((_, i) => i !== idx));
  };

  return (
    <div className="space-y-4">
      <p className="text-[11px] text-muted-foreground">
        Business rule compliance — pre-check source data against Oracle Fusion validation rules
        using profile-level statistics.
      </p>

      <NumField label="Block on Fail Count" field="block_on_fail_count" config={config} setField={setField} hardBlock />
      <NumField label="Confidence Penalty" field="confidence_penalty" config={config} setField={setField} />

      <div>
        <div className="flex items-center justify-between mb-2">
          <Label className="text-xs font-semibold">Business Rules ({rules.length})</Label>
          <Select onValueChange={addRule}>
            <SelectTrigger className="h-7 w-48 text-[10px]">
              <SelectValue placeholder="Add rule type..." />
            </SelectTrigger>
            <SelectContent>
              {RULE_TYPES.map((rt) => (
                <SelectItem key={rt.value} value={rt.value} className="text-xs">
                  {rt.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-3">
          {rules.map((rule, idx) => (
            <div key={idx} className="p-3 rounded-md border border-border/50 bg-muted/5 space-y-2">
              <div className="flex items-center justify-between">
                <Badge variant="outline" className="text-[9px] font-mono">
                  {rule.type}
                </Badge>
                <Button
                  type="button" size="sm" variant="ghost"
                  className="h-6 w-6 p-0 text-red-400 hover:text-red-300"
                  onClick={() => removeRule(idx)}
                >
                  <X className="w-3 h-3" />
                </Button>
              </div>

              {rule.type === 'cross_column_not_null' && (
                <>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <Label className="text-[10px]">Primary Column</Label>
                      <Input className="h-7 text-xs font-mono mt-0.5" value={rule.primary_col ?? ''}
                        onChange={(e) => updateRuleField(idx, 'primary_col', e.target.value)} />
                    </div>
                    <div>
                      <Label className="text-[10px]">Dependent Column</Label>
                      <Input className="h-7 text-xs font-mono mt-0.5" value={rule.dependent_col ?? ''}
                        onChange={(e) => updateRuleField(idx, 'dependent_col', e.target.value)} />
                    </div>
                  </div>
                  <div>
                    <Label className="text-[10px]">Max Gap %</Label>
                    <Input type="number" step="any" className="h-7 text-xs font-mono mt-0.5 w-24"
                      value={rule.max_gap_pct ?? 10}
                      onChange={(e) => updateRuleField(idx, 'max_gap_pct', parseFloat(e.target.value) || 0)} />
                  </div>
                </>
              )}

              {rule.type === 'expected_cardinality' && (
                <>
                  <div>
                    <Label className="text-[10px]">Column</Label>
                    <Input className="h-7 text-xs font-mono mt-0.5" value={rule.column ?? ''}
                      onChange={(e) => updateRuleField(idx, 'column', e.target.value)} />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <Label className="text-[10px]">Min Distinct</Label>
                      <Input type="number" className="h-7 text-xs font-mono mt-0.5" value={rule.min_distinct ?? 1}
                        onChange={(e) => updateRuleField(idx, 'min_distinct', parseInt(e.target.value) || 1)} />
                    </div>
                    <div>
                      <Label className="text-[10px]">Max Distinct</Label>
                      <Input type="number" className="h-7 text-xs font-mono mt-0.5" value={rule.max_distinct ?? 999999}
                        onChange={(e) => updateRuleField(idx, 'max_distinct', parseInt(e.target.value) || 999999)} />
                    </div>
                  </div>
                </>
              )}

              {(rule.type === 'not_all_same' || rule.type === 'numeric_format') && (
                <div>
                  <Label className="text-[10px]">Column</Label>
                  <Input className="h-7 text-xs font-mono mt-0.5" value={rule.column ?? ''}
                    onChange={(e) => updateRuleField(idx, 'column', e.target.value)} />
                </div>
              )}

              {rule.type === 'value_present' && (
                <>
                  <div>
                    <Label className="text-[10px]">Column</Label>
                    <Input className="h-7 text-xs font-mono mt-0.5" value={rule.column ?? ''}
                      onChange={(e) => updateRuleField(idx, 'column', e.target.value)} />
                  </div>
                  <div>
                    <Label className="text-[10px]">Required Value</Label>
                    <Input className="h-7 text-xs font-mono mt-0.5" value={rule.required_value ?? ''}
                      onChange={(e) => updateRuleField(idx, 'required_value', e.target.value)} />
                  </div>
                </>
              )}
            </div>
          ))}

          {rules.length === 0 && (
            <p className="text-[10px] text-muted-foreground italic py-2 text-center">
              No business rules configured. Use the dropdown above to add rules.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Stub Info (D4, D6) ───────────────────────────────────────

function StubInfo({ dimCode }: { dimCode: string }) {
  return (
    <div className="flex items-start gap-2 p-3 rounded-md bg-amber-500/10 border border-amber-500/20">
      <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
      <div>
        <p className="text-xs text-amber-300 font-medium">
          {dimCode} is a stub dimension
        </p>
        <p className="text-[11px] text-muted-foreground mt-0.5">
          This dimension always returns a score of 100 and is excluded from weighted scoring.
          No configuration is available.
        </p>
      </div>
    </div>
  );
}

// ── Raw JSON Fallback ────────────────────────────────────────

function RawJsonEditor({
  config,
  setConfig,
}: {
  config: Record<string, any>;
  setConfig: (v: Record<string, any>) => void;
}) {
  const [text, setText] = useState(JSON.stringify(config, null, 2));
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setText(JSON.stringify(config, null, 2));
  }, [config]);

  const handleBlur = () => {
    try {
      const parsed = JSON.parse(text);
      setConfig(parsed);
      setError(null);
    } catch {
      setError('Invalid JSON');
    }
  };

  return (
    <div>
      <Label className="text-xs mb-1 block">Config (JSON)</Label>
      <Textarea
        className="font-mono text-xs min-h-[200px]"
        value={text}
        onChange={(e) => setText(e.target.value)}
        onBlur={handleBlur}
      />
      {error && <p className="text-[10px] text-red-400 mt-1">{error}</p>}
    </div>
  );
}

// ── StringListEditor ─────────────────────────────────────────
// Chips + input for managing a list of strings

function StringListEditor({
  value,
  onChange,
  placeholder,
}: {
  value: string[];
  onChange: (v: string[]) => void;
  placeholder?: string;
}) {
  const [input, setInput] = useState('');

  const handleAdd = () => {
    const trimmed = input.trim();
    if (trimmed && !value.includes(trimmed)) {
      onChange([...value, trimmed]);
      setInput('');
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      handleAdd();
    }
  };

  const handleRemove = (item: string) => {
    onChange(value.filter((v) => v !== item));
  };

  return (
    <div>
      {value.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-2">
          {value.map((item) => (
            <Badge key={item} variant="secondary" className="text-[10px] gap-1 pr-1">
              <span className="font-mono">{item}</span>
              <button
                type="button"
                onClick={() => handleRemove(item)}
                className="ml-0.5 hover:text-red-400 transition-colors"
              >
                <X className="w-2.5 h-2.5" />
              </button>
            </Badge>
          ))}
        </div>
      )}
      <div className="flex gap-1.5">
        <Input
          className="h-7 text-xs font-mono flex-1"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
        />
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="h-7 px-2"
          onClick={handleAdd}
          disabled={!input.trim()}
        >
          <Plus className="w-3 h-3" />
        </Button>
      </div>
    </div>
  );
}

// ── KeyValueEditor ───────────────────────────────────────────
// Mini-table for dict configs with add/remove

function KeyValueEditor({
  value,
  onChange,
  keyPlaceholder,
  valuePlaceholder,
  valueType,
}: {
  value: Record<string, any>;
  onChange: (v: Record<string, any>) => void;
  keyPlaceholder?: string;
  valuePlaceholder?: string;
  valueType?: 'number' | 'string';
}) {
  const [newKey, setNewKey] = useState('');
  const [newVal, setNewVal] = useState('');

  const entries = Object.entries(value);

  const handleAdd = () => {
    const k = newKey.trim();
    if (!k) return;
    const v = valueType === 'number' ? parseFloat(newVal) || 0 : newVal;
    onChange({ ...value, [k]: v });
    setNewKey('');
    setNewVal('');
  };

  const handleRemove = (key: string) => {
    const next = { ...value };
    delete next[key];
    onChange(next);
  };

  const handleValueChange = (key: string, newValue: string) => {
    const v = valueType === 'number' ? (newValue === '' ? 0 : parseFloat(newValue)) : newValue;
    onChange({ ...value, [key]: v });
  };

  return (
    <div className="space-y-1.5">
      {entries.map(([k, v]) => (
        <div key={k} className="flex items-center gap-1.5">
          <span className="text-[10px] font-mono text-muted-foreground min-w-[80px] truncate" title={k}>
            {k}
          </span>
          <Input
            className="h-7 text-xs font-mono flex-1"
            type={valueType === 'number' ? 'number' : 'text'}
            value={String(v ?? '')}
            onChange={(e) => handleValueChange(k, e.target.value)}
          />
          <Button
            type="button"
            size="sm"
            variant="ghost"
            className="h-7 w-7 p-0 text-red-400 hover:text-red-300"
            onClick={() => handleRemove(k)}
          >
            <X className="w-3 h-3" />
          </Button>
        </div>
      ))}
      <div className="flex items-center gap-1.5 pt-1 border-t border-border/50">
        <Input
          className="h-7 text-xs font-mono w-[120px]"
          value={newKey}
          onChange={(e) => setNewKey(e.target.value)}
          placeholder={keyPlaceholder}
        />
        <Input
          className="h-7 text-xs font-mono flex-1"
          type={valueType === 'number' ? 'number' : 'text'}
          value={newVal}
          onChange={(e) => setNewVal(e.target.value)}
          placeholder={valuePlaceholder}
          onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); handleAdd(); } }}
        />
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="h-7 px-2"
          onClick={handleAdd}
          disabled={!newKey.trim()}
        >
          <Plus className="w-3 h-3" />
        </Button>
      </div>
    </div>
  );
}
