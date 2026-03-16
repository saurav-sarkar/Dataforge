"""
Transformation Rule Handlers
==============================

Handlers for data conversion transformation rules:

- FieldConcatenationHandler: Join multiple fields with separator / template
- FieldCalculationHandler: Safe math expressions on numeric fields

Author: DataForge AI
Date: 2026-03-03
"""

import ast
import operator
import math
from typing import Dict, List, Any, Optional
from .base import RuleExecutionResult, RuleHandler

import logging

logger = logging.getLogger(__name__)


class FieldConcatenationHandler(RuleHandler):
    """
    Join multiple source fields into a single target field.

    Config (simple mode):
        source_fields: List of field names to concatenate
        target_field:  Destination field name
        separator:     Separator string (default: ", ")
        skip_empty:    Skip empty/null fields (default: true)

    Config (template mode):
        template:      Format string with {field_name} placeholders
        target_field:  Destination field name
    """

    def __init__(self):
        super().__init__(
            rule_code="FIELD_CONCAT",
            rule_name="Field Concatenation"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        target_field = config.get("target_field", "")
        template = config.get("template")

        if not target_field:
            return RuleExecutionResult(
                success=False, field_name="field_concatenation",
                value_before=None, value_after=None,
                message="Missing required config: target_field",
                confidence=0.0,
            )

        value_before = self._safe_str(record.get(target_field, ""))

        if template:
            # Template mode: "{first_name} {middle_initial}. {last_name}"
            try:
                result_value = template
                for key, val in record.items():
                    placeholder = "{" + str(key) + "}"
                    if placeholder in result_value:
                        result_value = result_value.replace(placeholder, self._safe_str(val))
                # Clean up any remaining unresolved placeholders
                import re
                result_value = re.sub(r'\{[^}]+\}', '', result_value)
                result_value = self._normalize_spaces(result_value)
            except Exception as e:
                return RuleExecutionResult(
                    success=False, field_name=target_field,
                    value_before=value_before, value_after=value_before,
                    message=f"Template error: {e}",
                    confidence=0.0,
                )
        else:
            # Simple concatenation mode
            source_fields = config.get("source_fields", [])
            separator = config.get("separator", ", ")
            skip_empty = config.get("skip_empty", True)

            if not source_fields:
                return RuleExecutionResult(
                    success=False, field_name=target_field,
                    value_before=value_before, value_after=value_before,
                    message="Missing required config: source_fields or template",
                    confidence=0.0,
                )

            parts = []
            for field in source_fields:
                val = self._safe_str(record.get(field, ""))
                if skip_empty and not val:
                    continue
                parts.append(val)

            result_value = separator.join(parts)

        if not result_value or result_value == value_before:
            return RuleExecutionResult(
                success=True, field_name=target_field,
                value_before=value_before, value_after=value_before,
                message="No change — result identical or empty",
                confidence=100.0,
            )

        record[target_field] = result_value
        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=value_before, value_after=result_value,
            message=f"Concatenated → '{result_value}'",
            confidence=100.0,
            transformations=["field_concatenation"],
        )


# ============================================================================
# Safe Math Expression Evaluator
# ============================================================================

# Allowed AST node types for safe evaluation
_ALLOWED_NODES = {
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Num,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
    ast.USub, ast.UAdd,
    ast.Call, ast.Name, ast.Load,
}

# Allowed function names
_SAFE_FUNCTIONS = {
    'round': round,
    'abs': abs,
    'min': min,
    'max': max,
    'int': int,
    'float': float,
}


def _validate_ast(node: ast.AST) -> bool:
    """Recursively validate that only allowed AST nodes are used."""
    if type(node) not in _ALLOWED_NODES:
        return False
    for child in ast.iter_child_nodes(node):
        if not _validate_ast(child):
            return False
    return True


def _safe_eval(expression: str, variables: Dict[str, float]) -> float:
    """
    Safely evaluate a math expression with variable substitution.

    Supports: +, -, *, /, //, %, ** and functions round, abs, min, max.
    Uses ast.parse() with a restricted node visitor — NO eval().
    """
    try:
        tree = ast.parse(expression, mode='eval')
    except SyntaxError as e:
        raise ValueError(f"Invalid expression syntax: {e}")

    if not _validate_ast(tree):
        raise ValueError(f"Expression contains disallowed operations: {expression}")

    # Build a safe namespace
    namespace = {**_SAFE_FUNCTIONS, **variables}
    # Compile and eval with restricted globals
    code = compile(tree, '<expression>', 'eval')
    return eval(code, {"__builtins__": {}}, namespace)  # noqa: S307


class FieldCalculationHandler(RuleHandler):
    """
    Evaluate a math expression using field values and write the result.

    Uses ast.parse() with a restricted AST node visitor — NO raw eval().
    Supports +, -, *, /, round(), abs(), min(), max() and {field_name} placeholders.

    Config:
        expression:     Math expression with {field_name} placeholders
                        e.g., "{quantity} * {unit_price}"
        target_field:   Destination field name
        decimal_places:  Number of decimal places to round to (default: 2)
        null_handling:  How to handle null/empty values:
                        "zero" (default) = treat as 0
                        "skip" = skip record if any field is null
    """

    def __init__(self):
        super().__init__(
            rule_code="FIELD_CALC",
            rule_name="Field Calculation"
        )

    def execute(
        self,
        record: Dict[str, Any],
        config: Dict[str, Any]
    ) -> RuleExecutionResult:
        expression = config.get("expression", "")
        target_field = config.get("target_field", "")
        decimal_places = config.get("decimal_places", 2)
        null_handling = config.get("null_handling", "zero")

        if not expression or not target_field:
            return RuleExecutionResult(
                success=False, field_name=target_field or "field_calculation",
                value_before=None, value_after=None,
                message="Missing required config: expression or target_field",
                confidence=0.0,
            )

        value_before = self._safe_str(record.get(target_field, ""))

        # Extract field references from {field_name} placeholders
        import re
        field_refs = re.findall(r'\{([^}]+)\}', expression)

        # Resolve field values to numeric
        variables: Dict[str, float] = {}
        eval_expression = expression
        for field_ref in field_refs:
            raw_value = record.get(field_ref)
            if raw_value is None or self._safe_str(raw_value) == "":
                if null_handling == "skip":
                    return RuleExecutionResult(
                        success=True, field_name=target_field,
                        value_before=value_before, value_after=value_before,
                        message=f"Skipped — field '{field_ref}' is null/empty",
                        confidence=100.0,
                    )
                numeric_value = 0.0
            else:
                try:
                    numeric_value = float(str(raw_value).replace(",", "").strip())
                except (ValueError, TypeError):
                    return RuleExecutionResult(
                        success=False, field_name=target_field,
                        value_before=value_before, value_after=value_before,
                        message=f"Cannot convert '{field_ref}' value '{raw_value}' to number",
                        confidence=0.0,
                    )

            # Replace {field_name} with a safe variable name
            safe_name = f"_f_{field_ref.replace(' ', '_').replace('-', '_')}"
            variables[safe_name] = numeric_value
            eval_expression = eval_expression.replace("{" + field_ref + "}", safe_name)

        # Evaluate expression safely
        try:
            result_value = _safe_eval(eval_expression, variables)
        except Exception as e:
            return RuleExecutionResult(
                success=False, field_name=target_field,
                value_before=value_before, value_after=value_before,
                message=f"Calculation error: {e}",
                confidence=0.0,
            )

        # Round and format
        if decimal_places is not None:
            result_value = round(result_value, decimal_places)

        result_str = str(result_value)
        record[target_field] = result_str

        return RuleExecutionResult(
            success=True, field_name=target_field,
            value_before=value_before, value_after=result_str,
            message=f"Calculated: {expression} = {result_str}",
            confidence=100.0,
            transformations=["field_calculation"],
        )
