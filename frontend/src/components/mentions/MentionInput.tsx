// ============================================================================
// MentionInput — Textarea with @mention trigger + autocomplete dropdown
//
// Usage:
//   <MentionInput
//     value={text}
//     onChange={setText}
//     projectId={selectedProjectId}
//     placeholder="Add a comment... use @ to mention"
//   />
//
// The component:
//   1. Detects "@" followed by 2+ chars in a textarea
//   2. Opens a fuzzy autocomplete dropdown
//   3. On selection, replaces the @token with @username
//   4. Returns the raw text (with @tokens) via onChange
// ============================================================================

import { useState, useRef, useCallback, useEffect } from 'react';
import { Textarea } from '@/components/ui/textarea';
import MentionAutocomplete from './MentionAutocomplete';
import { useMentionAutocomplete } from '@/hooks/useMentions';
import type { MentionAutocompleteResult } from '@/lib/mentions-types';

// ─── Regex to detect the @token being typed at cursor ────────────────────────

const MENTION_REGEX = /@([a-zA-Z0-9._-]{2,})$/;

// ─── Props ───────────────────────────────────────────────────────────────────

interface MentionInputProps {
  value: string;
  onChange: (value: string) => void;
  projectId?: string;
  placeholder?: string;
  rows?: number;
  className?: string;
  disabled?: boolean;
}

// ─── Component ───────────────────────────────────────────────────────────────

export default function MentionInput({
  value,
  onChange,
  projectId,
  placeholder = 'Type here... use @ to mention someone',
  rows = 3,
  className,
  disabled,
}: MentionInputProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const [query, setQuery] = useState('');
  const [showDropdown, setShowDropdown] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);
  const [tokenStart, setTokenStart] = useState(0);

  // Debounced autocomplete query
  const [debouncedQuery, setDebouncedQuery] = useState('');
  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(query), 200);
    return () => clearTimeout(timer);
  }, [query]);

  const { data: autocompleteData, isLoading } = useMentionAutocomplete(
    debouncedQuery,
    projectId,
  );
  const items = autocompleteData?.items ?? [];

  // ── Detect @token at cursor ────────────────────────────────────────────

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLTextAreaElement>) => {
      const newValue = e.target.value;
      onChange(newValue);

      const cursorPos = e.target.selectionStart ?? newValue.length;
      const textBeforeCursor = newValue.slice(0, cursorPos);
      const match = textBeforeCursor.match(MENTION_REGEX);

      if (match) {
        setQuery(match[1]);
        setTokenStart(cursorPos - match[0].length);
        setShowDropdown(true);
        setActiveIndex(0);
      } else {
        setShowDropdown(false);
        setQuery('');
      }
    },
    [onChange],
  );

  // ── Handle user selection from autocomplete ────────────────────────────

  const handleSelect = useCallback(
    (user: MentionAutocompleteResult) => {
      const handle = user.mention_handle ?? user.username;
      const before = value.slice(0, tokenStart);
      const after = value.slice(tokenStart + query.length + 1); // +1 for the @
      const newValue = `${before}@${handle} ${after}`;

      onChange(newValue);
      setShowDropdown(false);
      setQuery('');

      // Restore focus and cursor position
      requestAnimationFrame(() => {
        if (textareaRef.current) {
          const newPos = tokenStart + handle.length + 2; // @ + handle + space
          textareaRef.current.focus();
          textareaRef.current.setSelectionRange(newPos, newPos);
        }
      });
    },
    [value, tokenStart, query, onChange],
  );

  // ── Keyboard navigation ────────────────────────────────────────────────

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
      if (!showDropdown || items.length === 0) return;

      switch (e.key) {
        case 'ArrowDown':
          e.preventDefault();
          setActiveIndex(prev => (prev + 1) % items.length);
          break;
        case 'ArrowUp':
          e.preventDefault();
          setActiveIndex(prev => (prev - 1 + items.length) % items.length);
          break;
        case 'Enter':
        case 'Tab':
          e.preventDefault();
          handleSelect(items[activeIndex]);
          break;
        case 'Escape':
          e.preventDefault();
          setShowDropdown(false);
          break;
      }
    },
    [showDropdown, items, activeIndex, handleSelect],
  );

  // ── Close dropdown on outside click ────────────────────────────────────

  useEffect(() => {
    if (!showDropdown) return;
    const handleClick = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, [showDropdown]);

  return (
    <div className="relative" ref={containerRef}>
      <Textarea
        ref={textareaRef}
        value={value}
        onChange={handleInputChange}
        onKeyDown={handleKeyDown}
        placeholder={placeholder}
        rows={rows}
        className={className}
        disabled={disabled}
      />
      <MentionAutocomplete
        items={items}
        loading={isLoading}
        activeIndex={activeIndex}
        onSelect={handleSelect}
        visible={showDropdown}
        position={{ top: (rows + 1) * 24, left: 0 }}
      />
    </div>
  );
}
