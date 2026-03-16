/**
 * ColumnFormatMenu — Column-level formatting operations dropdown.
 *
 * Used by DataEditorToolbar to apply transformations (trim, case, etc.)
 * to all cells in a selected column.
 */
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Button } from '@/components/ui/button';
import { Wand2 } from 'lucide-react';

export type FormatOperation =
  | 'trim'
  | 'uppercase'
  | 'lowercase'
  | 'titlecase'
  | 'snakecase'
  | 'remove_linebreaks'
  | 'remove_special_chars';

const FORMAT_OPTIONS: { op: FormatOperation; label: string }[] = [
  { op: 'trim', label: 'Trim Whitespace' },
  { op: 'uppercase', label: 'UPPERCASE' },
  { op: 'lowercase', label: 'lowercase' },
  { op: 'titlecase', label: 'Title Case' },
  { op: 'snakecase', label: 'snake_case' },
  { op: 'remove_linebreaks', label: 'Remove Line Breaks' },
  { op: 'remove_special_chars', label: 'Remove Special Characters' },
];

interface ColumnFormatMenuProps {
  column: string | null;
  onFormat: (op: FormatOperation) => void;
  disabled?: boolean;
}

export function applyFormatToValue(value: unknown, op: FormatOperation): unknown {
  if (value == null) return value;
  const s = String(value);
  switch (op) {
    case 'trim':
      return s.trim();
    case 'uppercase':
      return s.toUpperCase();
    case 'lowercase':
      return s.toLowerCase();
    case 'titlecase':
      return s.replace(/\w\S*/g, (t) => t.charAt(0).toUpperCase() + t.slice(1).toLowerCase());
    case 'snakecase':
      return s.trim().replace(/[\s\-]+/g, '_').replace(/([a-z])([A-Z])/g, '$1_$2').toLowerCase();
    case 'remove_linebreaks':
      return s.replace(/[\r\n]+/g, ' ');
    case 'remove_special_chars':
      return s.replace(/[^a-zA-Z0-9\s.,@#\-_/]/g, '');
    default:
      return s;
  }
}

export default function ColumnFormatMenu({ column, onFormat, disabled }: ColumnFormatMenuProps) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="outline"
          size="sm"
          className="gap-1.5 text-xs"
          disabled={disabled || !column}
        >
          <Wand2 className="w-3.5 h-3.5" />
          Format
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start">
        <DropdownMenuLabel className="text-[11px] text-muted-foreground">
          {column ? `Apply to "${column}"` : 'Select a column first'}
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        {FORMAT_OPTIONS.map((opt) => (
          <DropdownMenuItem
            key={opt.op}
            className="text-xs"
            onClick={() => onFormat(opt.op)}
          >
            {opt.label}
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
