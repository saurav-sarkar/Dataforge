"""
AI Services Endpoints (User-Facing)

User-accessible endpoints for AI-assisted features:
- Field mapping suggestions
- Data profiling analysis
- Deduplication assistance

Location: api/v1/endpoints/ai_services.py
"""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import get_current_user
from src.core.database import get_platform_db
from schemas.ai_schemas import (
    FieldMappingRequest,
    FieldMappingResponse,
    FieldMappingSuggestionResponse,
    DataProfilingRequest,
    DataProfilingResponse,
    DedupMatchRequest,
    DedupMatchResponse,
    MatchResultResponse,
    GoldenRecordRequest,
    GoldenRecordResponse,
    AIServiceError,
    MappingType,
    MatchType,
)
from services.ai_field_mapping_service import (
    AIFieldMappingService,
    MappingContext,
)
from services.ai_profiling_service import (
    AIProfilingService,
    ColumnProfile,
)
from services.ai_dedup_service import (
    AIDedupService,
    RecordPair,
    MatchingConfig,
)
from services.ai_gateway_client import (
    AIGatewayError,
    AIGatewayRateLimitError,
    AIGatewayBudgetExceededError,
    AIGatewayConnectionError,
    check_ai_gateway_available,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI Services"])


# =============================================================================
# HEALTH CHECK
# =============================================================================

@router.get("/status", summary="Check AI Service Status")
async def check_ai_status():
    """Check if AI services are available."""
    available = await check_ai_gateway_available()
    return {
        "ai_available": available,
        "message": "AI services available" if available else "AI services unavailable",
    }


# =============================================================================
# FIELD MAPPING
# =============================================================================

@router.post(
    "/mappings/suggest",
    response_model=FieldMappingResponse,
    summary="Get AI Field Mapping Suggestions",
    responses={
        429: {"model": AIServiceError, "description": "Rate limit exceeded"},
        503: {"model": AIServiceError, "description": "AI unavailable"},
    },
)
async def suggest_field_mappings(
    request: FieldMappingRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_platform_db),
):
    """Get AI-suggested field mappings between source and target schemas."""
    source_schema = {
        f["name"]: {
            "type": f.get("type", "string"),
            "sample": f.get("sample"),
            "max_length": f.get("max_length"),
        }
        for f in request.source_fields
    }
    
    target_schema = {
        f["name"]: {
            "type": f.get("type", "string"),
            "required": f.get("required", False),
            "description": f.get("description"),
        }
        for f in request.target_fields
    }
    
    context = MappingContext(
        entity_type=request.entity_type,
        source_system=request.source_system,
        existing_mappings=request.existing_mappings,
        business_rules=request.business_rules,
    )
    
    service = AIFieldMappingService()
    
    try:
        result = await service.suggest_mappings(
            source_schema=source_schema,
            target_schema=target_schema,
            context=context,
        )
        
        suggestions = [
            FieldMappingSuggestionResponse(
                source_field=s.source_field,
                target_field=s.target_field,
                confidence=s.confidence,
                reasoning=s.reasoning,
                mapping_type=MappingType(s.mapping_type),
                transformation=s.transformation,
                transform_rule=s.transform_rule,
            )
            for s in result.suggestions
        ]
        
        return FieldMappingResponse(
            suggestions=suggestions,
            unmapped_source_fields=result.unmapped_source_fields,
            unmapped_target_fields=result.unmapped_target_fields,
            ai_model_used="AI Assistant",  # Hide actual model
            total_tokens_used=result.total_tokens_used,
            request_id=result.request_id,
            cached=result.cached,
        )
        
    except AIGatewayRateLimitError:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="AI rate limit exceeded. Try again later.",
        )
    except AIGatewayBudgetExceededError:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="AI budget limit reached. Contact admin.",
        )
    except AIGatewayConnectionError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service temporarily unavailable.",
        )
    except AIGatewayError as e:
        logger.error(f"AI error: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI service error.",
        )
    finally:
        await service.close()


# =============================================================================
# DATA PROFILING
# =============================================================================

@router.post(
    "/profiling/analyze",
    response_model=DataProfilingResponse,
    summary="AI Data Profile Analysis",
    responses={
        429: {"model": AIServiceError, "description": "Rate limit exceeded"},
        503: {"model": AIServiceError, "description": "AI unavailable"},
    },
)
async def analyze_data_profile(
    request: DataProfilingRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_platform_db),
):
    """Get AI analysis of data quality and column semantics."""
    profiles = [
        ColumnProfile(
            column_name=c.column_name,
            data_type=c.data_type,
            total_count=c.total_count,
            null_count=c.null_count,
            unique_count=c.unique_count,
            sample_values=c.sample_values,
            min_length=c.min_length,
            max_length=c.max_length,
            patterns_detected=c.patterns_detected,
        )
        for c in request.columns
    ]
    
    service = AIProfilingService()
    
    try:
        result = await service.analyze_data_profile(
            column_profiles=profiles,
            total_rows=request.total_rows,
            entity_type=request.entity_type,
            additional_context=request.additional_context,
        )
        
        return DataProfilingResponse(
            summary=result.summary,
            overall_quality_score=result.overall_quality_score,
            total_columns=result.total_columns,
            total_rows=result.total_rows,
            issues=[i.model_dump() for i in result.issues],
            insights=[i.model_dump() for i in result.insights],
            recommendations=result.recommendations,
            ai_model_used="AI Assistant",
            analysis_timestamp=result.analysis_timestamp,
        )
        
    except AIGatewayRateLimitError:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    except AIGatewayConnectionError:
        raise HTTPException(status_code=503, detail="AI unavailable")
    except AIGatewayError as e:
        logger.error(f"AI profiling error: {e.message}")
        raise HTTPException(status_code=500, detail="AI error")
    finally:
        await service.close()


@router.post("/profiling/semantic-types", summary="Detect Semantic Types")
async def detect_semantic_types(
    columns: List[dict],
    current_user=Depends(get_current_user),
):
    """Quick semantic type detection for columns."""
    service = AIProfilingService()
    
    try:
        result = await service.detect_semantic_types(columns)
        return {"semantic_types": result}
    except AIGatewayError as e:
        raise HTTPException(status_code=500, detail="Detection failed")
    finally:
        await service.close()


# =============================================================================
# DEDUPLICATION
# =============================================================================

@router.post(
    "/dedup/match",
    response_model=DedupMatchResponse,
    summary="AI Deduplication Matching",
    responses={
        429: {"model": AIServiceError, "description": "Rate limit exceeded"},
        503: {"model": AIServiceError, "description": "AI unavailable"},
    },
)
async def evaluate_duplicates(
    request: DedupMatchRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_platform_db),
):
    """Evaluate potential duplicate record pairs using AI."""
    pairs = [
        RecordPair(
            record_a_id=p.record_a_id,
            record_b_id=p.record_b_id,
            record_a_data=p.record_a_data,
            record_b_data=p.record_b_data,
        )
        for p in request.pairs
    ]
    
    config = None
    if request.entity_type or request.key_fields:
        config = MatchingConfig(
            entity_type=request.entity_type or "Unknown",
            key_fields=request.key_fields or [],
            fuzzy_fields=request.fuzzy_fields or [],
            threshold=request.threshold,
        )
    
    service = AIDedupService()
    
    try:
        results = await service.evaluate_match_batch(pairs, config)
        
        matches_found = sum(1 for r in results if r.is_match)
        high_conf = sum(1 for r in results if r.is_match and r.confidence >= 0.85)
        
        return DedupMatchResponse(
            results=[
                MatchResultResponse(
                    record_a_id=r.record_a_id,
                    record_b_id=r.record_b_id,
                    is_match=r.is_match,
                    confidence=r.confidence,
                    match_type=MatchType(r.match_type),
                    reasoning=r.reasoning,
                    field_comparisons=r.field_comparisons,
                    suggested_golden_record=r.suggested_golden_record,
                )
                for r in results
            ],
            total_pairs_evaluated=len(pairs),
            matches_found=matches_found,
            high_confidence_matches=high_conf,
            ai_model_used="AI Assistant",
        )
        
    except AIGatewayRateLimitError:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    except AIGatewayConnectionError:
        raise HTTPException(status_code=503, detail="AI unavailable")
    except AIGatewayError as e:
        logger.error(f"AI dedup error: {e.message}")
        raise HTTPException(status_code=500, detail="AI error")
    finally:
        await service.close()


@router.post(
    "/dedup/golden-record",
    response_model=GoldenRecordResponse,
    summary="Suggest Golden Record",
)
async def suggest_golden_record(
    request: GoldenRecordRequest,
    current_user=Depends(get_current_user),
):
    """Get AI suggestion for best golden record from duplicates."""
    if len(request.records) < 2:
        raise HTTPException(status_code=400, detail="Need 2+ records")
    
    if len(request.records) != len(request.record_ids):
        raise HTTPException(status_code=400, detail="IDs must match records")
    
    service = AIDedupService()
    
    try:
        result = await service.suggest_golden_record(
            records=request.records,
            record_ids=request.record_ids,
            entity_type=request.entity_type,
        )
        
        return GoldenRecordResponse(
            golden_record=result.get("golden_record", {}),
            source_mapping=result.get("source_mapping", {}),
            merge_notes=result.get("merge_notes", []),
        )
        
    except AIGatewayError as e:
        logger.error(f"Golden record error: {e.message}")
        raise HTTPException(status_code=500, detail="Failed to generate")
    finally:
        await service.close()


@router.post("/dedup/identify-keys", summary="Identify Match Keys")
async def identify_match_keys(
    sample_records: List[dict],
    entity_type: Optional[str] = None,
    current_user=Depends(get_current_user),
):
    """Get AI recommendation for deduplication key fields."""
    if len(sample_records) < 3:
        raise HTTPException(status_code=400, detail="Need 3+ samples")
    
    service = AIDedupService()
    
    try:
        return await service.identify_match_keys(sample_records, entity_type)
    except AIGatewayError as e:
        raise HTTPException(status_code=500, detail="Failed to identify keys")
    finally:
        await service.close()
