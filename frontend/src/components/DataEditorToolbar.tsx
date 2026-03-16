/**
 * DataEditorToolbar — Toolbar above the AG Grid editor.
 *
 * Layout: [Column selector] [Format ▾] [Find & Replace] | [Undo] [Redo] | [N rows x M cols] | [Save]
 */
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Undo2, Redo2, Save, Search, Loader2 } from 'lucide-react';
import ColumnFormatMenu from './ColumnFormatMenu';
import type { FormatOperation } from './ColumnFormatMenu';

interface DataEditorToolbarProps {
  columns: string[];
  selectedColumn: string | null;
  onColumnSelect: (col: string | null) => void;
  onFormat: (op: FormatOperation) => void;
  onFindReplace: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onSave: () => void;
  isDirty: boolean;
  isSaving: boolean;
  rowCount: number;
  colCount: number;
}

export default function DataEditorToolbar({
  columns,
  selectedColumn,
  onColumnSelect,
  onFormat,
  onFindReplace,
  onUndo,
  onRedo,
  onSave,
  isDirty,
  isSaving,
  rowCount,
  colCount,
}: DataEditorToolbarProps) {
  return (
    <div className="flex items-center gap-2 px-1 py-1.5 border-b border-border bg-card/50">
      {/* Column selector */}
      <Select
        value={selectedColumn ?? '__none__'}
        onValueChange={(v) => onColumnSelect(v === '__none__' ? null : v)}
      >
        <SelectTrigger className="h-7 w-44 text-xs">
          <SelectValue placeholder="Select column..." />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="__none__">All columns</SelectItem>
          {columns.map((col) => (
            <SelectItem key={col} value={col}>
              {col}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {/* Format menu */}
      <ColumnFormatMenu
        column={selectedColumn}
        onFormat={onFormat}
        disabled={!selectedColumn}
      />

      {/* Find & Replace */}
      <Button
        variant="outline"
        size="sm"
        className="gap-1.5 text-xs"
        onClick={onFindReplace}
      >
        <Search className="w-3.5 h-3.5" />
        Find & Replace
      </Button>

      {/* Separator */}
      <div className="w-px h-5 bg-border mx-1" />

      {/* Undo / Redo */}
      <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onUndo} title="Undo (Ctrl+Z)">
        <Undo2 className="w-3.5 h-3.5" />
      </Button>
      <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onRedo} title="Redo (Ctrl+Y)">
        <Redo2 className="w-3.5 h-3.5" />
      </Button>

      {/* Spacer */}
      <div className="flex-1" />

      {/* Row/col count */}
      <span className="text-[11px] text-muted-foreground font-mono">
        {rowCount.toLocaleString()} rows &times; {colCount} cols
      </span>

      {/* Dirty badge */}
      {isDirty && (
        <Badge variant="outline" className="text-[10px] text-amber-400 border-amber-400/40">
          Unsaved changes
        </Badge>
      )}

      {/* Save button */}
      <Button
        size="sm"
        className="gap-1.5 text-xs"
        onClick={onSave}
        disabled={!isDirty || isSaving}
      >
        {isSaving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
        Save
      </Button>
    </div>
  );
}
