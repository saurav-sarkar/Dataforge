"""
AI Deduplication Service

Uses AI Gateway for intelligent record matching and
deduplication assistance.

Location: services/ai_dedup_service.py
"""

import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field

from services.ai_gateway_client import (
    AIGatewayClient,
    get_ai_gateway_client,
    AIUseCase,
    AIGatewayError,
)

logger = logging.getLogger(__name__)


# =============================================================================
# MODELS
# =============================================================================

class RecordPair(BaseModel):
    """A pair of records to evaluate for matching"""
    record_a_id: str
    record_b_id: str
    record_a_data: Dict[str, Any]
    record_b_data: Dict[str, Any]


class MatchResult(BaseModel):
    """Result of matching two records"""
    record_a_id: str
    record_b_id: str
    is_match: bool
    confidence: float = Field(ge=0.0, le=1.0)
    match_type: str  # exact, fuzzy, probable, unlikely
    reasoning: str
    field_comparisons: Dict[str, Dict[str, Any]]
    suggested_golden_record: Optional[Dict[str, Any]] = None


class MatchingConfig(BaseModel):
    """Configuration for matching algorithm"""
    entity_type: str
    key_fields: List[str]
    fuzzy_fields: List[str]
    ignore_fields: List[str] = []
    threshold: float = 0.8


# =============================================================================
# SERVICE
# =============================================================================

class AIDedupService:
    """
    Service for AI-assisted record deduplication and matching.
    """
    
    SYSTEM_PROMPT = """You are an expert at identifying duplicate records in enterprise data.

MATCHING GUIDELINES:
1. Consider semantic equivalence, not just exact matches
2. Account for variations: Robert/Bob, Inc/Incorporated, St/Street
3. Weight key identifiers heavily (tax ID, email, phone)
4. Be lenient with formatting, strict with substance

MATCH TYPES:
- "exact": All key fields match exactly
- "fuzzy": High similarity with minor variations
- "probable": Likely match but needs review
- "unlikely": Probably not a match

CONFIDENCE:
- 0.95+: Definite match
- 0.85-0.94: Very likely
- 0.70-0.84: Probable, review
- 0.50-0.69: Possible, manual review
- Below 0.50: Unlikely

Respond ONLY with valid JSON."""

    def __init__(self, client: Optional[AIGatewayClient] = None):
        self.client = client or get_ai_gateway_client(AIUseCase.DEDUP)
    
    async def evaluate_match(
        self,
        record_a: Dict[str, Any],
        record_b: Dict[str, Any],
        record_a_id: str,
        record_b_id: str,
        config: Optional[MatchingConfig] = None,
        model: str = "claude-sonnet-4-20250514",
    ) -> MatchResult:
        """Evaluate if two records are duplicates."""
        prompt = self._build_match_prompt(record_a, record_b, config)
        messages = [{"role": "user", "content": prompt}]
        
        try:
            result = await self.client.chat_completion_json(
                messages=messages,
                model=model,
                max_tokens=2000,
                temperature=0.2,
                system_prompt=self.SYSTEM_PROMPT,
            )
            
            return MatchResult(
                record_a_id=record_a_id,
                record_b_id=record_b_id,
                is_match=result.get("is_match", False),
                confidence=result.get("confidence", 0.0),
                match_type=result.get("match_type", "unlikely"),
                reasoning=result.get("reasoning", ""),
                field_comparisons=result.get("field_comparisons", {}),
                suggested_golden_record=result.get("suggested_golden_record"),
            )
            
        except AIGatewayError as e:
            logger.error(f"AI Gateway error: {e.message}")
            raise
    
    async def evaluate_match_batch(
        self,
        pairs: List[RecordPair],
        config: Optional[MatchingConfig] = None,
        model: str = "claude-sonnet-4-20250514",
    ) -> List[MatchResult]:
        """Evaluate multiple record pairs."""
        results = []
        
        batch_size = 5
        for i in range(0, len(pairs), batch_size):
            batch = pairs[i:i + batch_size]
            
            prompt = self._build_batch_match_prompt(batch, config)
            messages = [{"role": "user", "content": prompt}]
            
            try:
                result = await self.client.chat_completion_json(
                    messages=messages,
                    model=model,
                    max_tokens=4000,
                    temperature=0.2,
                    system_prompt=self.SYSTEM_PROMPT,
                )
                
                for match_data in result.get("matches", []):
                    results.append(MatchResult(**match_data))
                    
            except AIGatewayError as e:
                logger.error(f"AI Gateway error: {e.message}")
                break
        
        return results
    
    async def suggest_golden_record(
        self,
        records: List[Dict[str, Any]],
        record_ids: List[str],
        entity_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Suggest the best golden record from duplicates."""
        prompt = f"""Create a golden record from these duplicates:

Entity Type: {entity_type or 'Unknown'}

Records:
{json.dumps([{"id": rid, "data": rec} for rid, rec in zip(record_ids, records)], indent=2)}

For each field, choose the most complete/accurate value.

Respond with JSON:
{{
  "golden_record": {{...}},
  "source_mapping": {{"field": "record_id"}},
  "merge_notes": ["note"]
}}"""
        
        messages = [{"role": "user", "content": prompt}]
        
        return await self.client.chat_completion_json(
            messages=messages,
            model="claude-sonnet-4-20250514",
            max_tokens=2000,
            temperature=0.2,
        )
    
    async def identify_match_keys(
        self,
        sample_records: List[Dict[str, Any]],
        entity_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Identify the best fields to use for matching."""
        fields = list(sample_records[0].keys()) if sample_records else []
        
        prompt = f"""Recommend deduplication matching fields:

Entity Type: {entity_type or 'Unknown'}
Fields: {json.dumps(fields)}

Sample Records:
{json.dumps(sample_records[:5], indent=2)}

Respond with JSON:
{{
  "key_fields": ["exact match fields"],
  "fuzzy_fields": ["similarity fields"],
  "ignore_fields": ["fields to ignore"],
  "blocking_fields": ["grouping fields"],
  "reasoning": "explanation"
}}"""
        
        messages = [{"role": "user", "content": prompt}]
        
        return await self.client.chat_completion_json(
            messages=messages,
            model="claude-3-5-haiku-20241022",
            max_tokens=1000,
            temperature=0.3,
        )
    
    def _build_match_prompt(
        self,
        record_a: Dict[str, Any],
        record_b: Dict[str, Any],
        config: Optional[MatchingConfig] = None,
    ) -> str:
        parts = []
        
        if config:
            parts.append(f"Entity Type: {config.entity_type}")
            parts.append(f"Key Fields: {', '.join(config.key_fields)}")
            parts.append(f"Threshold: {config.threshold}")
            parts.append("")
        
        parts.append("## Record A")
        parts.append(json.dumps(record_a, indent=2))
        parts.append("\n## Record B")
        parts.append(json.dumps(record_b, indent=2))
        parts.append("""
Respond with JSON:
{
  "is_match": true/false,
  "confidence": 0.0-1.0,
  "match_type": "exact|fuzzy|probable|unlikely",
  "reasoning": "explanation",
  "field_comparisons": {"field": {"match": true, "confidence": 0.9, "reason": "why"}},
  "suggested_golden_record": {...best values...}
}""")
        
        return "\n".join(parts)
    
    def _build_batch_match_prompt(
        self,
        pairs: List[RecordPair],
        config: Optional[MatchingConfig] = None,
    ) -> str:
        parts = []
        
        if config:
            parts.append(f"Entity Type: {config.entity_type}")
            parts.append(f"Threshold: {config.threshold}")
            parts.append("")
        
        parts.append("## Record Pairs")
        for i, pair in enumerate(pairs):
            parts.append(f"\n### Pair {i + 1}")
            parts.append(f"A ({pair.record_a_id}): {json.dumps(pair.record_a_data)}")
            parts.append(f"B ({pair.record_b_id}): {json.dumps(pair.record_b_data)}")
        
        parts.append("""
Respond with JSON:
{
  "matches": [
    {
      "record_a_id": "id",
      "record_b_id": "id",
      "is_match": true/false,
      "confidence": 0.0-1.0,
      "match_type": "exact|fuzzy|probable|unlikely",
      "reasoning": "brief explanation",
      "field_comparisons": {...}
    }
  ]
}""")
        
        return "\n".join(parts)
    
    async def close(self):
        await self.client.close()


# =============================================================================
# CONVENIENCE FUNCTION
# =============================================================================

async def quick_match_check(
    record_a: Dict[str, Any],
    record_b: Dict[str, Any],
    entity_type: Optional[str] = None,
) -> Tuple[bool, float, str]:
    """Quick check if two records are duplicates."""
    service = AIDedupService()
    try:
        result = await service.evaluate_match(
            record_a, record_b, "a", "b",
            MatchingConfig(
                entity_type=entity_type or "Unknown",
                key_fields=[],
                fuzzy_fields=list(record_a.keys()),
            ) if entity_type else None
        )
        return result.is_match, result.confidence, result.reasoning
    finally:
        await service.close()
