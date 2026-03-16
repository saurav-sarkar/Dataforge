/**
 * FindReplaceDialog — Find & Replace dialog for the data editor.
 *
 * Supports:
 * - Global or column-scoped search
 * - Regex and case-sensitive toggles
 * - Match count display
 * - Replace All
 */
import { useState, useCallback } from 'react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import type { GridApi } from 'ag-grid-community';

interface FindReplaceDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  columns: string[];
  gridApi: GridApi | null;
  onDataChanged: () => void;
}

export default function FindReplaceDialog({
  open,
  onOpenChange,
  columns,
  gridApi,
  onDataChanged,
}: FindReplaceDialogProps) {
  const [findText, setFindText] = useState('');
  const [replaceText, setReplaceText] = useState('');
  const [scope, setScope] = useState('__all__');
  const [useRegex, setUseRegex] = useState(false);
  const [caseSensitive, setCaseSensitive] = useState(false);
  const [matchCount, setMatchCount] = useState<number | null>(null);

  const buildMatcher = useCallback(() => {
    if (!findText) return null;
    if (useRegex) {
      try {
        return new RegExp(findText, caseSensitive ? 'g' : 'gi');
      } catch {
        return null;
      }
    }
    const escaped = findText.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return new RegExp(escaped, caseSensitive ? 'g' : 'gi');
  }, [findText, useRegex, caseSensitive]);

  const countMatches = useCallback(() => {
    if (!gridApi || !findText) {
      setMatchCount(0);
      return;
    }
    const regex = buildMatcher();
    if (!regex) {
      setMatchCount(0);
      return;
    }

    const targetCols = scope === '__all__' ? columns : [scope];
    let count = 0;

    gridApi.forEachNode((node) => {
      if (!node.data) return;
      for (const col of targetCols) {
        const val = node.data[col];
        if (val == null) continue;
        const str = String(val);
        const matches = str.match(regex);
        if (matches) count += matches.length;
      }
    });

    setMatchCount(count);
  }, [gridApi, findText, buildMatcher, columns, scope]);

  const replaceAll = useCallback(() => {
    if (!gridApi || !findText) return;
    const regex = buildMatcher();
    if (!regex) return;

    const targetCols = scope === '__all__' ? columns : [scope];
    let replacements = 0;

    gridApi.forEachNode((node) => {
      if (!node.data) return;
      for (const col of targetCols) {
        const val = node.data[col];
        if (val == null) continue;
        const str = String(val);
        // Reset regex lastIndex for global flag
        regex.lastIndex = 0;
        if (regex.test(str)) {
          regex.lastIndex = 0;
          const newVal = str.replace(regex, replaceText);
          node.setDataValue(col, newVal);
          replacements++;
        }
      }
    });

    if (replacements > 0) {
      onDataChanged();
    }
    setMatchCount(0);
  }, [gridApi, findText, replaceText, buildMatcher, columns, scope, onDataChanged]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="text-sm">Find & Replace</DialogTitle>
        </DialogHeader>

        <div className="space-y-3">
          {/* Find */}
          <div className="space-y-1.5">
            <Label className="text-xs">Find</Label>
            <Input
              value={findText}
              onChange={(e) => { setFindText(e.target.value); setMatchCount(null); }}
              placeholder="Search text..."
              className="h-8 text-xs"
              autoFocus
            />
          </div>

          {/* Replace */}
          <div className="space-y-1.5">
            <Label className="text-xs">Replace with</Label>
            <Input
              value={replaceText}
              onChange={(e) => setReplaceText(e.target.value)}
              placeholder="Replacement text..."
              className="h-8 text-xs"
            />
          </div>

          {/* Scope */}
          <div className="space-y-1.5">
            <Label className="text-xs">Scope</Label>
            <Select value={scope} onValueChange={setScope}>
              <SelectTrigger className="h-8 text-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="__all__">All Columns</SelectItem>
                {columns.map((col) => (
                  <SelectItem key={col} value={col}>
                    {col}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Options */}
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-1.5">
              <Checkbox
                id="regex"
                checked={useRegex}
                onCheckedChange={(v) => { setUseRegex(!!v); setMatchCount(null); }}
              />
              <Label htmlFor="regex" className="text-xs">Regex</Label>
            </div>
            <div className="flex items-center gap-1.5">
              <Checkbox
                id="case"
                checked={caseSensitive}
                onCheckedChange={(v) => { setCaseSensitive(!!v); setMatchCount(null); }}
              />
              <Label htmlFor="case" className="text-xs">Case sensitive</Label>
            </div>
            {matchCount !== null && (
              <Badge variant="outline" className="text-[10px] ml-auto">
                {matchCount} match{matchCount !== 1 ? 'es' : ''}
              </Badge>
            )}
          </div>

          {/* Actions */}
          <div className="flex items-center gap-2 pt-1">
            <Button
              variant="outline"
              size="sm"
              className="text-xs"
              onClick={countMatches}
              disabled={!findText}
            >
              Count Matches
            </Button>
            <Button
              size="sm"
              className="text-xs"
              onClick={replaceAll}
              disabled={!findText}
            >
              Replace All
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
