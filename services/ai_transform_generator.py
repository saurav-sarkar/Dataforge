"""
AI Transform Generator (Phase 5B — Week 21)

Generates transformation rules for source→target field mappings.
Tries deterministic patterns first (free), falls back to AI Gateway.

Location: services/ai_transform_generator.py
"""
import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from services.ai_gateway_client import AIGatewayClient, AIUseCase
from services.field_transform_service import FieldTransformService

logger = logging.getLogger(__name__)


class AITransformGenerator:
    """
    Stateless generator for transformation rules.

    Flow:
    1. Try deterministic pattern matching (zero cost)
    2. Fall back to AI Gateway if no deterministic match
    3. Validate result against sample data
    """

    def __init__(self):
        self._transform_service = FieldTransformService()

    async def generate(
        self,
        source_field: str,
        target_field: str,
        source_type: str = "VARCHAR2",
        target_type: str = "VARCHAR2",
        sample_data: Optional[List[str]] = None,
        model: str = "claude-sonnet-4-20250514",
    ) -> Dict[str, Any]:
        """
        Generate a transformation rule for a field pair.

        Returns dict matching TransformGenerateResponse schema.
        """
        samples = sample_data or []

        # 1. Try deterministic rules (free, fast)
        det_result = self._try_deterministic(
            source_field, target_field, source_type, target_type, samples
        )
        if det_result:
            validated, sample_results = self._validate_transform(
                det_result["transformation_rule"], samples
            )
            return {
                **det_result,
                "validated": validated,
                "sample_results": sample_results,
                "used_ai": False,
            }

        # 2. Fall back to AI
        ai_result = await self._generate_via_ai(
            source_field, target_field, source_type, target_type, samples, model
        )
        validated, sample_results = self._validate_transform(
            ai_result["transformation_rule"], samples
        )
        return {
            **ai_result,
            "validated": validated,
            "sample_results": sample_results,
            "used_ai": True,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Deterministic matching
    # ─────────────────────────────────────────────────────────────────────────

    def _try_deterministic(
        self,
        source_field: str,
        target_field: str,
        source_type: str,
        target_type: str,
        sample_data: List[str],
    ) -> Optional[Dict[str, Any]]:
        """Try deterministic rules. Returns None if no pattern matches."""

        # Date format detection
        date_rule = self._detect_date_format(source_type, target_type, sample_data)
        if date_rule:
            return date_rule

        # Type conversion (TEXT→NUMBER)
        type_rule = self._detect_type_conversion(source_type, target_type)
        if type_rule:
            return type_rule

        # Trim (leading/trailing spaces in samples) — check before case
        trim_rule = self._detect_trim(sample_data)
        if trim_rule:
            return trim_rule

        # Case change (all-upper samples → uppercase)
        case_rule = self._detect_case_change(source_field, target_field, sample_data)
        if case_rule:
            return case_rule

        # Padding (fixed-length target)
        pad_rule = self._detect_padding(target_field, target_type, sample_data)
        if pad_rule:
            return pad_rule

        return None

    def _detect_date_format(
        self, source_type: str, target_type: str, samples: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Detect date format conversion needs."""
        date_patterns = [
            (r"^\d{2}/\d{2}/\d{4}$", "%d/%m/%Y"),
            (r"^\d{2}-\d{2}-\d{4}$", "%d-%m-%Y"),
            (r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d"),
            (r"^\d{4}/\d{2}/\d{2}$", "%Y/%m/%d"),
            (r"^\d{2}\.\d{2}\.\d{4}$", "%d.%m.%Y"),
            (r"^\d{1,2}/\d{1,2}/\d{2}$", "%m/%d/%y"),
        ]

        if not samples:
            return None

        detected_format = None
        for sample in samples[:5]:
            s = str(sample).strip()
            if not s:
                continue
            for pattern, fmt in date_patterns:
                if re.match(pattern, s):
                    detected_format = fmt
                    break
            if detected_format:
                break

        if not detected_format:
            return None

        oracle_format = "%Y/%m/%d"  # Oracle Fusion standard
        if detected_format == oracle_format:
            return None  # No conversion needed

        return {
            "transformation_rule": {
                "type": "format_date",
                "input_format": detected_format,
                "output_format": oracle_format,
            },
            "transform_type": "format_date",
            "confidence": 0.90,
            "reasoning": (
                f"Detected date format '{detected_format}' in sample data. "
                f"Converting to Oracle Fusion standard '{oracle_format}'."
            ),
        }

    def _detect_type_conversion(
        self, source_type: str, target_type: str
    ) -> Optional[Dict[str, Any]]:
        """Detect type conversion needs."""
        src = source_type.upper()
        tgt = target_type.upper()

        text_types = {"VARCHAR2", "VARCHAR", "TEXT", "STRING", "CHAR", "NVARCHAR2"}
        num_types = {"NUMBER", "INTEGER", "INT", "FLOAT", "DECIMAL", "NUMERIC"}

        if src in text_types and tgt in num_types:
            if tgt in {"FLOAT", "DECIMAL", "NUMERIC"}:
                return {
                    "transformation_rule": {"type": "to_float"},
                    "transform_type": "to_float",
                    "confidence": 0.85,
                    "reasoning": f"Type conversion from {src} to {tgt} requires to_float.",
                }
            return {
                "transformation_rule": {"type": "to_integer"},
                "transform_type": "to_integer",
                "confidence": 0.85,
                "reasoning": f"Type conversion from {src} to {tgt} requires to_integer.",
            }

        if src in num_types and tgt in text_types:
            return {
                "transformation_rule": {"type": "to_string"},
                "transform_type": "to_string",
                "confidence": 0.85,
                "reasoning": f"Type conversion from {src} to {tgt} requires to_string.",
            }

        return None

    def _detect_case_change(
        self, source_field: str, target_field: str, samples: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Detect if samples need case conversion."""
        if not samples:
            return None

        non_empty = [s for s in samples if s and str(s).strip()]
        if not non_empty:
            return None

        # Check if all samples are lowercase but target expects uppercase
        all_lower = all(str(s).strip() == str(s).strip().lower() for s in non_empty)
        all_upper = all(str(s).strip() == str(s).strip().upper() for s in non_empty)

        if all_lower and not all_upper:
            return {
                "transformation_rule": {"type": "uppercase"},
                "transform_type": "uppercase",
                "confidence": 0.80,
                "reasoning": "All sample values are lowercase. Converting to uppercase for standardisation.",
            }

        return None

    def _detect_trim(self, samples: List[str]) -> Optional[Dict[str, Any]]:
        """Detect if samples have leading/trailing whitespace."""
        if not samples:
            return None

        has_whitespace = any(
            s and str(s) != str(s).strip()
            for s in samples
        )
        if has_whitespace:
            return {
                "transformation_rule": {"type": "trim"},
                "transform_type": "trim",
                "confidence": 0.95,
                "reasoning": "Sample data contains leading/trailing whitespace. Applying trim.",
            }
        return None

    def _detect_padding(
        self, target_field: str, target_type: str, samples: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Detect if target requires fixed-length padding."""
        # Check for CHAR(N) type pattern — fixed-length columns
        match = re.match(r"CHAR\((\d+)\)", target_type.upper())
        if not match:
            return None

        target_len = int(match.group(1))
        if target_len <= 0:
            return None

        # Check if samples are shorter
        if samples and all(len(str(s).strip()) < target_len for s in samples if s):
            return {
                "transformation_rule": {
                    "type": "pad_left",
                    "length": target_len,
                    "char": "0",
                },
                "transform_type": "pad_left",
                "confidence": 0.75,
                "reasoning": (
                    f"Target field uses CHAR({target_len}). "
                    f"Sample values are shorter — applying zero-pad."
                ),
            }
        return None

    # ─────────────────────────────────────────────────────────────────────────
    # AI-based generation
    # ─────────────────────────────────────────────────────────────────────────

    async def _generate_via_ai(
        self,
        source_field: str,
        target_field: str,
        source_type: str,
        target_type: str,
        samples: List[str],
        model: str,
    ) -> Dict[str, Any]:
        """Generate transformation rule via AI Gateway."""
        available = self._transform_service.get_available_transforms()
        transform_list = "\n".join(
            f"- {t['type']}: {t['description']} (params: {t['params']})"
            for t in available
        )

        system_prompt = (
            "You are a data transformation expert for Oracle Fusion ERP migrations.\n"
            "Given a source and target field, suggest the best transformation rule.\n\n"
            "Available transform types:\n"
            f"{transform_list}\n\n"
            "Respond with JSON only:\n"
            '{"transformation_rule": {"type": "...", ...params}, '
            '"transform_type": "...", "confidence": 0.0-1.0, "reasoning": "..."}'
        )

        user_msg = (
            f"Source field: {source_field} (type: {source_type})\n"
            f"Target field: {target_field} (type: {target_type})\n"
        )
        if samples:
            sample_str = ", ".join(f'"{s}"' for s in samples[:10])
            user_msg += f"Sample values: [{sample_str}]\n"

        user_msg += "\nSuggest the transformation rule."

        client = AIGatewayClient(use_case=AIUseCase.FIELD_MAPPING)
        try:
            result = await client.chat_completion_json(
                messages=[{"role": "user", "content": user_msg}],
                model=model,
                system_prompt=system_prompt,
                temperature=0.2,
            )
            return {
                "transformation_rule": result.get("transformation_rule", {}),
                "transform_type": result.get("transform_type", "unknown"),
                "confidence": float(result.get("confidence", 0.5)),
                "reasoning": result.get("reasoning", "AI-generated transformation rule"),
            }
        except Exception as e:
            logger.error(f"AI transform generation failed: {e}")
            return {
                "transformation_rule": {},
                "transform_type": "unknown",
                "confidence": 0.0,
                "reasoning": f"AI generation failed: {str(e)}",
            }
        finally:
            await client.close()

    # ─────────────────────────────────────────────────────────────────────────
    # Validation
    # ─────────────────────────────────────────────────────────────────────────

    def _validate_transform(
        self,
        transform_rule: Dict[str, Any],
        sample_data: List[str],
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Validate a transformation rule against sample data.

        Returns (all_succeeded, [{input, output}, ...])
        """
        if not sample_data or not transform_rule:
            return True, []

        results = []
        all_ok = True
        for sample in sample_data[:10]:
            try:
                output = self._transform_service.apply_rules(sample, transform_rule)
                results.append({"input": sample, "output": str(output)})
            except Exception as e:
                results.append({"input": sample, "output": None, "error": str(e)})
                all_ok = False

        return all_ok, results
