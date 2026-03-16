"""
AI Reference Resolver (Phase 5B — Week 21)

Resolves reference/lookup tables for target fields.
Scores candidate reference tables deterministically, falls back to AI.

Location: services/ai_reference_resolver.py
"""
import logging
import re
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.orm import Session

from services.ai_gateway_client import AIGatewayClient, AIUseCase
from src.models.table_registry_clientdata_models import ReferenceTableDefinition

logger = logging.getLogger(__name__)


class AIReferenceResolver:
    """
    Dual-DB service that resolves reference table lookups for target fields.

    Flow:
    1. Load active reference tables from Client Data DB
    2. Score candidates deterministically (fuzzy match)
    3. If top score > 0.7, return without AI
    4. If ambiguous, call AI Gateway for resolution
    """

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db
        self.clientdata_db = clientdata_db

    async def resolve(
        self,
        target_field_name: str,
        target_field_type: str = "VARCHAR2",
        mapping_id: Optional[UUID] = None,
        model: str = "claude-sonnet-4-20250514",
    ) -> Dict[str, Any]:
        """
        Resolve the best reference table for a target field.

        Returns dict matching ReferenceResolveResponse schema.
        """
        ref_tables = self._load_reference_tables(mapping_id)

        if not ref_tables:
            return {
                "lookup_config": None,
                "reference_table_name": None,
                "confidence": 0.0,
                "reasoning": "No active reference tables available.",
                "used_ai": False,
                "candidates_evaluated": 0,
            }

        scored = self._score_tables(target_field_name, target_field_type, ref_tables)

        if not scored:
            return {
                "lookup_config": None,
                "reference_table_name": None,
                "confidence": 0.0,
                "reasoning": "No reference tables matched the target field.",
                "used_ai": False,
                "candidates_evaluated": len(ref_tables),
            }

        top_table, top_score, top_reason, top_lookup_key, top_return_field = scored[0]

        # High confidence — return deterministic result
        if top_score > 0.7:
            config = self._build_lookup_config(
                top_table, top_lookup_key, top_return_field
            )
            return {
                "lookup_config": config,
                "reference_table_name": top_table["table_name"],
                "confidence": top_score,
                "reasoning": top_reason,
                "used_ai": False,
                "candidates_evaluated": len(ref_tables),
            }

        # Ambiguous — use AI
        candidates = [
            {
                "table_name": t["table_name"],
                "columns": [c.get("name", "") for c in t.get("columns", [])[:20]],
                "score": s,
                "reason": r,
            }
            for t, s, r, _, _ in scored[:5]
        ]
        ai_result = await self._resolve_via_ai(
            target_field_name, target_field_type, candidates, model
        )

        # Map AI result back to table info
        chosen_name = ai_result.get("table_name")
        for t, s, r, lk, rf in scored:
            if t["table_name"] == chosen_name:
                config = self._build_lookup_config(
                    t,
                    ai_result.get("lookup_key", lk),
                    ai_result.get("return_field", rf),
                )
                return {
                    "lookup_config": config,
                    "reference_table_name": chosen_name,
                    "confidence": float(ai_result.get("confidence", 0.6)),
                    "reasoning": ai_result.get("reasoning", "AI-resolved reference table."),
                    "used_ai": True,
                    "candidates_evaluated": len(ref_tables),
                }

        # AI chose unknown table — return top deterministic
        config = self._build_lookup_config(
            top_table, top_lookup_key, top_return_field
        )
        return {
            "lookup_config": config,
            "reference_table_name": top_table["table_name"],
            "confidence": top_score,
            "reasoning": f"AI result did not match candidates. Using top deterministic: {top_reason}",
            "used_ai": True,
            "candidates_evaluated": len(ref_tables),
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Internal methods
    # ─────────────────────────────────────────────────────────────────────────

    def _load_reference_tables(
        self, mapping_id: Optional[UUID] = None
    ) -> List[Dict[str, Any]]:
        """Load active reference tables from Client Data DB."""
        query = self.clientdata_db.query(ReferenceTableDefinition).filter(
            ReferenceTableDefinition.is_active.is_(True)
        )
        refs = query.all()

        results = []
        for ref in refs:
            cols = ref.column_definitions if isinstance(ref.column_definitions, list) else []
            key_cols = ref.key_columns if isinstance(ref.key_columns, list) else []
            results.append({
                "id": str(ref.id),
                "table_name": ref.table_name,
                "display_name": ref.display_name,
                "columns": cols,
                "key_columns": key_cols,
                "row_count": ref.row_count or 0,
            })
        return results

    def _score_tables(
        self,
        target_field_name: str,
        target_field_type: str,
        ref_tables: List[Dict[str, Any]],
    ) -> List[Tuple[Dict, float, str, str, str]]:
        """
        Score each reference table for relevance to the target field.

        Returns sorted list of (table_dict, score, reasoning, lookup_key, return_field).
        """
        norm_target = self._normalize(target_field_name)
        results = []

        for table in ref_tables:
            best_score = 0.0
            best_reason = ""
            best_lookup_key = ""
            best_return_field = ""

            # 1. Table name relevance
            table_norm = self._normalize(table["table_name"])
            # Strip common prefixes
            for prefix in ("REF_", "REF_DFM_", "LKP_", "LOOKUP_"):
                if table_norm.startswith(prefix):
                    table_norm = table_norm[len(prefix):]
                    break

            table_name_score = SequenceMatcher(
                None, norm_target, table_norm
            ).ratio() * 0.3

            # 2. Column name matching
            columns = table.get("columns", [])
            for col in columns:
                col_name = col.get("name", "")
                col_norm = self._normalize(col_name)

                col_score = SequenceMatcher(
                    None, norm_target, col_norm
                ).ratio()

                # Boost for key columns
                key_cols = table.get("key_columns", [])
                is_key = col_name in key_cols or col_norm in [
                    self._normalize(k) for k in key_cols
                ]
                if is_key:
                    col_score *= 1.2

                total = min(col_score * 0.7 + table_name_score, 1.0)

                if total > best_score:
                    best_score = total
                    best_lookup_key = col_name
                    # Return field: prefer a "name" or "description" column
                    best_return_field = self._pick_return_field(columns, col_name)
                    best_reason = (
                        f"Column '{col_name}' in '{table['table_name']}' "
                        f"matches target '{target_field_name}' "
                        f"(score: {total:.2f})"
                    )

            if best_score > 0.2:
                results.append(
                    (table, best_score, best_reason, best_lookup_key, best_return_field)
                )

        results.sort(key=lambda x: x[1], reverse=True)

        # DFMiner tables represent live Oracle data — priority boost
        for i, (table, score, reason, lk, rf) in enumerate(results):
            if table["table_name"].startswith("ref_dfm_"):
                boosted = min(score + 0.1, 1.0)
                results[i] = (table, boosted, reason + " [DFMiner live data +0.1]", lk, rf)
        results.sort(key=lambda x: x[1], reverse=True)

        return results

    def _pick_return_field(
        self, columns: List[Dict], lookup_key: str
    ) -> str:
        """Pick the best return field (prefer name/description over code/id)."""
        col_names = [c.get("name", "") for c in columns]

        # Prefer columns with NAME, DESCRIPTION, VALUE
        for suffix in ("NAME", "DESCRIPTION", "VALUE", "LABEL", "DISPLAY"):
            for name in col_names:
                if name != lookup_key and suffix in self._normalize(name):
                    return name

        # Fall back to lookup key itself
        return lookup_key

    async def _resolve_via_ai(
        self,
        target_field: str,
        target_type: str,
        candidates: List[Dict],
        model: str,
    ) -> Dict[str, Any]:
        """Use AI Gateway to resolve ambiguous reference table matching."""
        system_prompt = (
            "You are a data mapping expert for Oracle Fusion ERP migrations.\n"
            "Given a target field and candidate reference tables, choose the best match.\n\n"
            "Respond with JSON only:\n"
            '{"table_name": "...", "lookup_key": "...", "return_field": "...", '
            '"confidence": 0.0-1.0, "reasoning": "..."}'
        )

        candidates_str = "\n".join(
            f"- {c['table_name']}: columns={c['columns'][:10]}, "
            f"deterministic_score={c['score']:.2f}"
            for c in candidates
        )

        user_msg = (
            f"Target field: {target_field} (type: {target_type})\n\n"
            f"Candidate reference tables:\n{candidates_str}\n\n"
            f"Which table and column should be used for lookup?"
        )

        client = AIGatewayClient(use_case=AIUseCase.FIELD_MAPPING)
        try:
            return await client.chat_completion_json(
                messages=[{"role": "user", "content": user_msg}],
                model=model,
                system_prompt=system_prompt,
                temperature=0.2,
            )
        except Exception as e:
            logger.error(f"AI reference resolution failed: {e}")
            return {
                "table_name": candidates[0]["table_name"] if candidates else "",
                "confidence": 0.3,
                "reasoning": f"AI resolution failed ({e}), using top deterministic match.",
            }
        finally:
            await client.close()

    def _build_lookup_config(
        self,
        ref_table: Dict[str, Any],
        lookup_key: str,
        return_field: str,
    ) -> Dict[str, Any]:
        """Build standardised lookup config dict."""
        return {
            "reference_table_id": ref_table["id"],
            "reference_table_name": ref_table["table_name"],
            "lookup_key": lookup_key,
            "return_field": return_field,
            "no_match_action": "keep_original",
        }

    @staticmethod
    def _normalize(field_name: str) -> str:
        """Normalize field name for comparison (same as ThesaurusMappingService)."""
        name = re.sub(r'(?<=[a-z])(?=[A-Z])', '_', field_name)
        name = re.sub(r'(?<=[A-Z])(?=[A-Z][a-z])', '_', name)
        name = re.sub(r'[^A-Za-z0-9]', '_', name)
        name = re.sub(r'_+', '_', name)
        return name.strip('_').upper()
