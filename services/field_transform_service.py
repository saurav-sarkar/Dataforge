"""
Field Transform Service - Phase 5: Data Transform & Load

Applies transformation rules to field values during mapping execution.
"""

from typing import Any, Dict, List, Optional, Union
from datetime import datetime
import re

import structlog

logger = structlog.get_logger(__name__)


class TransformError(Exception):
    """Custom exception for transformation failures."""
    
    def __init__(
        self,
        message: str,
        rule_type: Optional[str] = None,
        field: Optional[str] = None,
        value: Optional[Any] = None,
        original_error: Optional[Exception] = None
    ):
        self.message = message
        self.rule_type = rule_type
        self.field = field
        self.value = value
        self.original_error = original_error
        super().__init__(self.message)
    
    def __str__(self):
        parts = [self.message]
        if self.rule_type:
            parts.append(f"rule_type={self.rule_type}")
        if self.field:
            parts.append(f"field={self.field}")
        return " | ".join(parts)


class FieldTransformService:
    """
    Service for applying transformation rules to field values.
    
    Supported transformations:
    - uppercase: Convert to uppercase
    - lowercase: Convert to lowercase
    - trim: Remove leading/trailing whitespace
    - trim_all: Remove all whitespace
    - left(n): Take first n characters
    - right(n): Take last n characters
    - replace(old, new): Replace substring
    - default(value): Set default if null/empty
    - format_date(input_fmt, output_fmt): Reformat date
    - concat(fields...): Concatenate multiple fields
    - split(delimiter, index): Split and take index
    - regex_extract(pattern, group): Extract via regex
    - coalesce(fields...): First non-null value
    - map(mapping_dict): Value mapping
    - round(decimals): Round number
    - pad_left(length, char): Left pad
    - pad_right(length, char): Right pad
    """
    
    def apply_rules(
        self,
        value: Any,
        rules: Union[List[Dict[str, Any]], Dict[str, Any], str]
    ) -> Any:
        """
        Apply transformation rules to a value.
        
        Args:
            value: The input value to transform
            rules: Either a list of rule dicts, a single rule dict, or a rule name string
        
        Returns:
            The transformed value
        """
        if value is None:
            return value
        
        # Normalize rules to a list
        if isinstance(rules, str):
            rules = [{"type": rules}]
        elif isinstance(rules, dict):
            rules = [rules]
        
        result = value
        for rule in rules:
            if isinstance(rule, str):
                rule = {"type": rule}
            
            rule_type = rule.get("type", "")
            try:
                result = self._apply_single_rule(result, rule_type, rule)
            except Exception as e:
                logger.warning(
                    "Transform rule failed",
                    rule_type=rule_type,
                    value=str(value)[:100],
                    error=str(e)
                )
                # Continue with current value on error
        
        return result
    
    def _apply_single_rule(
        self,
        value: Any,
        rule_type: str,
        rule: Dict[str, Any]
    ) -> Any:
        """Apply a single transformation rule."""
        if value is None:
            # Handle default rule even for None values
            if rule_type == "default":
                return rule.get("value")
            return value
        
        # String transformations
        if rule_type == "uppercase":
            return str(value).upper()
        
        elif rule_type == "lowercase":
            return str(value).lower()
        
        elif rule_type == "trim":
            return str(value).strip()
        
        elif rule_type == "trim_all":
            return re.sub(r'\s+', '', str(value))
        
        elif rule_type == "left":
            n = rule.get("length", rule.get("n", 0))
            return str(value)[:n]
        
        elif rule_type == "right":
            n = rule.get("length", rule.get("n", 0))
            return str(value)[-n:] if n > 0 else ""
        
        elif rule_type == "replace":
            old = rule.get("old", "")
            new = rule.get("new", "")
            return str(value).replace(old, new)
        
        elif rule_type == "default":
            return value if value not in [None, "", []] else rule.get("value")
        
        elif rule_type == "format_date":
            input_fmt = rule.get("input_format", "%Y-%m-%d")
            output_fmt = rule.get("output_format", "%Y-%m-%d")
            try:
                dt = datetime.strptime(str(value), input_fmt)
                return dt.strftime(output_fmt)
            except ValueError:
                return value
        
        elif rule_type == "split":
            delimiter = rule.get("delimiter", ",")
            index = rule.get("index", 0)
            parts = str(value).split(delimiter)
            return parts[index] if 0 <= index < len(parts) else value
        
        elif rule_type == "regex_extract":
            pattern = rule.get("pattern", "")
            group = rule.get("group", 0)
            match = re.search(pattern, str(value))
            if match:
                if group == 0:
                    return match.group(0)
                elif group <= len(match.groups()):
                    return match.group(group)
            return value
        
        elif rule_type == "map":
            mapping = rule.get("mapping", {})
            return mapping.get(str(value), rule.get("default", value))
        
        elif rule_type == "round":
            decimals = rule.get("decimals", 0)
            try:
                return round(float(value), decimals)
            except (ValueError, TypeError):
                return value
        
        elif rule_type == "pad_left":
            length = rule.get("length", 0)
            char = rule.get("char", " ")
            return str(value).rjust(length, char)
        
        elif rule_type == "pad_right":
            length = rule.get("length", 0)
            char = rule.get("char", " ")
            return str(value).ljust(length, char)
        
        elif rule_type == "to_integer":
            try:
                return int(float(value))
            except (ValueError, TypeError):
                return value
        
        elif rule_type == "to_float":
            try:
                return float(value)
            except (ValueError, TypeError):
                return value
        
        elif rule_type == "to_string":
            return str(value)
        
        elif rule_type == "to_boolean":
            if isinstance(value, bool):
                return value
            str_val = str(value).lower()
            if str_val in ("true", "yes", "1", "y", "t"):
                return True
            elif str_val in ("false", "no", "0", "n", "f"):
                return False
            return value
        
        elif rule_type == "null_if":
            null_values = rule.get("values", ["", "NULL", "null", "N/A", "n/a", "NA", "na"])
            return None if str(value) in null_values else value
        
        elif rule_type == "prefix":
            prefix = rule.get("value", "")
            return f"{prefix}{value}"
        
        elif rule_type == "suffix":
            suffix = rule.get("value", "")
            return f"{value}{suffix}"
        
        elif rule_type == "remove_prefix":
            prefix = rule.get("value", "")
            s = str(value)
            return s[len(prefix):] if s.startswith(prefix) else s
        
        elif rule_type == "remove_suffix":
            suffix = rule.get("value", "")
            s = str(value)
            return s[:-len(suffix)] if suffix and s.endswith(suffix) else s
        
        elif rule_type == "title_case":
            return str(value).title()
        
        elif rule_type == "sentence_case":
            s = str(value)
            return s[0].upper() + s[1:].lower() if s else s
        
        # Unknown rule type - return unchanged
        logger.debug("Unknown transform rule type", rule_type=rule_type)
        return value
    
    def get_available_transforms(self) -> List[Dict[str, Any]]:
        """
        Get list of available transformation types with descriptions.
        
        Returns:
            List of transform type definitions
        """
        return [
            {"type": "uppercase", "description": "Convert to uppercase", "params": []},
            {"type": "lowercase", "description": "Convert to lowercase", "params": []},
            {"type": "trim", "description": "Remove leading/trailing whitespace", "params": []},
            {"type": "trim_all", "description": "Remove all whitespace", "params": []},
            {"type": "left", "description": "Take first N characters", "params": ["length"]},
            {"type": "right", "description": "Take last N characters", "params": ["length"]},
            {"type": "replace", "description": "Replace substring", "params": ["old", "new"]},
            {"type": "default", "description": "Set default value if null/empty", "params": ["value"]},
            {"type": "format_date", "description": "Reformat date", "params": ["input_format", "output_format"]},
            {"type": "split", "description": "Split by delimiter and take index", "params": ["delimiter", "index"]},
            {"type": "regex_extract", "description": "Extract using regex", "params": ["pattern", "group"]},
            {"type": "map", "description": "Map value using dictionary", "params": ["mapping", "default"]},
            {"type": "round", "description": "Round number", "params": ["decimals"]},
            {"type": "pad_left", "description": "Left-pad to length", "params": ["length", "char"]},
            {"type": "pad_right", "description": "Right-pad to length", "params": ["length", "char"]},
            {"type": "to_integer", "description": "Convert to integer", "params": []},
            {"type": "to_float", "description": "Convert to float", "params": []},
            {"type": "to_string", "description": "Convert to string", "params": []},
            {"type": "to_boolean", "description": "Convert to boolean", "params": []},
            {"type": "null_if", "description": "Set to null if matches values", "params": ["values"]},
            {"type": "prefix", "description": "Add prefix", "params": ["value"]},
            {"type": "suffix", "description": "Add suffix", "params": ["value"]},
            {"type": "remove_prefix", "description": "Remove prefix", "params": ["value"]},
            {"type": "remove_suffix", "description": "Remove suffix", "params": ["value"]},
            {"type": "title_case", "description": "Convert to Title Case", "params": []},
            {"type": "sentence_case", "description": "Convert to Sentence case", "params": []},
        ]
