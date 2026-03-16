"""
AI Field Mapping Service

Uses AI Gateway to provide intelligent field mapping suggestions
between source tables and Oracle Fusion target schemas.

Location: services/ai_field_mapping_service.py
"""

import json
import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from services.ai_gateway_client import (
    AIGatewayClient,
    get_ai_gateway_client,
    AIUseCase,
    AIGatewayError,
    compute_request_hash,
)

logger = logging.getLogger(__name__)


# =============================================================================
# MODELS
# =============================================================================

class FieldMappingSuggestion(BaseModel):
    """A single field mapping suggestion from AI"""
    source_field: str
    target_field: str
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    mapping_type: str = "direct"  # direct, transform, lookup, constant, derived
    transformation: Optional[str] = None
    transform_rule: Optional[Dict[str, Any]] = None


class MappingSuggestionsResponse(BaseModel):
    """Response containing all mapping suggestions"""
    suggestions: List[FieldMappingSuggestion]
    unmapped_source_fields: List[str]
    unmapped_target_fields: List[str]
    ai_model_used: str
    total_tokens_used: int = 0
    request_id: Optional[str] = None
    cached: bool = False


class MappingContext(BaseModel):
    """Context for mapping request"""
    entity_type: Optional[str] = None
    source_system: Optional[str] = None
    target_system: str = "Oracle Fusion Cloud"
    existing_mappings: Optional[List[Dict[str, str]]] = None
    business_rules: Optional[List[str]] = None


# =============================================================================
# SERVICE
# =============================================================================

class AIFieldMappingService:
    """
    Service for AI-assisted field mapping suggestions.
    """
    
    SYSTEM_PROMPT = """You are an expert data integration specialist helping map source fields to Oracle Fusion Cloud target fields.

GUIDELINES:
1. Consider field names, data types, and semantic meaning
2. Look for common patterns (e.g., NAME → PartyName, ADDR1 → AddressLine1)
3. Suggest transformations when needed (UPPER, TRIM, CONCAT, etc.)
4. Assign confidence scores:
   - 0.95+ : Exact name match or very obvious semantic match
   - 0.85-0.94 : Strong semantic match
   - 0.70-0.84 : Good semantic match, may need review
   - 0.50-0.69 : Possible match, requires confirmation
   - Below 0.50 : Don't suggest

MAPPING TYPES:
- "direct": Simple one-to-one mapping
- "transform": Requires transformation
- "lookup": Requires reference data lookup
- "constant": Set to a constant value
- "derived": Computed from multiple fields

Respond ONLY with valid JSON:
{
  "suggestions": [
    {
      "source_field": "CUST_NAME",
      "target_field": "PartyName",
      "confidence": 0.95,
      "reasoning": "Direct semantic match",
      "mapping_type": "transform",
      "transformation": "TRIM"
    }
  ],
  "unmapped_source_fields": ["INTERNAL_CODE"],
  "unmapped_target_fields": ["AlternatePartyName"]
}"""

    def __init__(self, client: Optional[AIGatewayClient] = None):
        self.client = client or get_ai_gateway_client(AIUseCase.FIELD_MAPPING)
        self._cache: Dict[str, MappingSuggestionsResponse] = {}
    
    async def suggest_mappings(
        self,
        source_schema: Dict[str, Dict[str, Any]],
        target_schema: Dict[str, Dict[str, Any]],
        context: Optional[MappingContext] = None,
        use_cache: bool = True,
        model: str = "claude-sonnet-4-20250514",
    ) -> MappingSuggestionsResponse:
        """
        Get AI-suggested field mappings.
        
        Args:
            source_schema: Source table schema
            target_schema: Target Oracle Fusion schema
            context: Additional context
            use_cache: Use cached results
            model: AI model to use
        
        Returns:
            MappingSuggestionsResponse with suggestions
        """
        cache_key = compute_request_hash(
            messages=[],
            model=model,
            source=source_schema,
            target=target_schema,
            context=context.model_dump() if context else None
        )
        
        if use_cache and cache_key in self._cache:
            cached = self._cache[cache_key]
            cached.cached = True
            return cached
        
        user_prompt = self._build_mapping_prompt(source_schema, target_schema, context)
        messages = [{"role": "user", "content": user_prompt}]
        
        try:
            result_data = await self.client.chat_completion_json(
                messages=messages,
                model=model,
                max_tokens=4096,
                temperature=0.3,
                system_prompt=self.SYSTEM_PROMPT,
            )
            
            suggestions = [
                FieldMappingSuggestion(**s) 
                for s in result_data.get("suggestions", [])
            ]
            
            response = MappingSuggestionsResponse(
                suggestions=suggestions,
                unmapped_source_fields=result_data.get("unmapped_source_fields", []),
                unmapped_target_fields=result_data.get("unmapped_target_fields", []),
                ai_model_used=model,
                request_id=cache_key[:16],
                cached=False,
            )
            
            if use_cache:
                self._cache[cache_key] = response
            
            logger.info(f"AI mapping: {len(suggestions)} suggestions")
            return response
            
        except AIGatewayError as e:
            logger.error(f"AI Gateway error: {e.message}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            raise ValueError(f"AI returned invalid JSON: {e}")
    
    async def validate_mapping(
        self,
        source_field: str,
        target_field: str,
        source_type: str,
        target_type: str,
        transformation: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Validate a proposed field mapping using AI."""
        prompt = f"""Validate this field mapping:
Source: {source_field} ({source_type})
Target: {target_field} ({target_type})
Transformation: {transformation or 'None'}

Respond with JSON:
{{
  "is_valid": true/false,
  "confidence": 0.0-1.0,
  "issues": ["issue1"],
  "suggestions": ["suggestion1"]
}}"""
        
        messages = [{"role": "user", "content": prompt}]
        
        return await self.client.chat_completion_json(
            messages=messages,
            model="claude-3-5-haiku-20241022",
            max_tokens=500,
            temperature=0.2,
        )
    
    def _build_mapping_prompt(
        self,
        source_schema: Dict[str, Dict[str, Any]],
        target_schema: Dict[str, Dict[str, Any]],
        context: Optional[MappingContext] = None,
    ) -> str:
        """Build the user prompt for mapping request"""
        parts = []
        
        if context:
            parts.append("## Context")
            if context.entity_type:
                parts.append(f"Entity Type: {context.entity_type}")
            if context.source_system:
                parts.append(f"Source System: {context.source_system}")
            parts.append(f"Target System: {context.target_system}")
            parts.append("")
        
        parts.append("## Source Schema:")
        for field_name, field_info in source_schema.items():
            field_type = field_info.get("type", "unknown")
            sample = field_info.get("sample", "")
            line = f"- {field_name} ({field_type})"
            if sample:
                line += f' sample="{sample}"'
            parts.append(line)
        
        parts.append("\n## Target Schema (Oracle Fusion):")
        for field_name, field_info in target_schema.items():
            field_type = field_info.get("type", "unknown")
            required = "REQUIRED" if field_info.get("required") else "optional"
            parts.append(f"- {field_name} ({field_type}, {required})")
        
        parts.append("\nAnalyze and suggest the best field mappings.")
        
        return "\n".join(parts)
    
    async def close(self):
        """Close the underlying client"""
        await self.client.close()
    
    def clear_cache(self):
        """Clear the suggestions cache"""
        self._cache.clear()


# =============================================================================
# CONVENIENCE FUNCTION
# =============================================================================

async def get_ai_mapping_suggestions(
    source_fields: List[Dict[str, Any]],
    target_fields: List[Dict[str, Any]],
    entity_type: Optional[str] = None,
) -> MappingSuggestionsResponse:
    """
    Convenience function for getting AI mapping suggestions.
    """
    source_schema = {
        f["name"]: {
            "type": f.get("type", "string"),
            "sample": f.get("sample"),
        }
        for f in source_fields
    }
    
    target_schema = {
        f["name"]: {
            "type": f.get("type", "string"),
            "required": f.get("required", False),
        }
        for f in target_fields
    }
    
    context = MappingContext(entity_type=entity_type) if entity_type else None
    
    service = AIFieldMappingService()
    try:
        return await service.suggest_mappings(source_schema, target_schema, context)
    finally:
        await service.close()
