"""
AI Mapping Endpoints (Phase 5B — Weeks 20-22)

AI-assisted field mapping suggestions with full lifecycle:
generate → accept/reject/modify → transform → reference → bulk → quality score.

Week 22 additions:
- GET quality-score endpoint
- Governance hooks on accept + bulk-accept

Golden Rule: AI recommends, humans decide.

Location: api/v1/endpoints/ai_mapping.py
"""
import logging
from typing import Optional
from uuid import UUID

from celery.result import AsyncResult
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from api.dependencies.auth import get_current_user_id
from api.dependencies import get_client_data_session
from schemas.ai_mapping_schemas import (
    AIMappingSuggestRequest,
    AIMappingSuggestResponse,
    MappingAISuggestionResponse,
    AIMappingSuggestionListResponse,
)
from schemas.suggestion_lifecycle_schemas import (
    SuggestionAcceptRequest,
    SuggestionAcceptResponse,
    SuggestionRejectRequest,
    SuggestionRejectResponse,
    SuggestionModifyRequest,
    SuggestionModifyResponse,
    BulkAcceptRequest,
    BulkAcceptResponse,
    BulkSuggestRequest,
    BulkSuggestTaskResponse,
    BulkSuggestStatusResponse,
    TransformGenerateRequest,
    TransformGenerateResponse,
    ReferenceResolveRequest,
    ReferenceResolveResponse,
)
from schemas.mapping_quality_schemas import MappingQualityScoreResponse
from services.ai_mapping_service import AIMappingService
from services.suggestion_lifecycle_service import SuggestionLifecycleService
from services.ai_transform_generator import AITransformGenerator
from services.ai_reference_resolver import AIReferenceResolver
from services.mapping_quality_service import MappingQualityService
from services.mapping_governance_integration_service import MappingGovernanceIntegrationService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/mappings/{mapping_id}/ai-suggest",
    response_model=AIMappingSuggestResponse,
    summary="Generate AI mapping suggestions",
    description=(
        "Run thesaurus matching + AI to suggest field mappings for unmapped "
        "target fields. All suggestions are created with status='pending' — "
        "nothing is applied until the user explicitly accepts."
    ),
    tags=["AI Mapping"],
)
async def suggest_mappings(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID (Client Data DB)"),
    request: AIMappingSuggestRequest = AIMappingSuggestRequest(),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: str = Depends(get_current_user_id),
):
    """
    Generate AI mapping suggestions for a source-to-load mapping.

    Process:
    1. Thesaurus matching (free, handles ~60% of obvious matches)
    2. AI Gateway suggestions for remaining unmapped fields
    3. All suggestions persisted as 'pending'
    4. Returns suggestions for user review

    Nothing is applied without explicit user action.
    """
    try:
        service = AIMappingService(db, clientdata_db)
        result = await service.suggest_for_mapping(
            mapping_id=mapping_id,
            target_fields=request.target_fields,
            model=request.model,
            include_low_confidence=request.include_low_confidence,
        )
        return AIMappingSuggestResponse(**result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"AI mapping suggestion failed for {mapping_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI mapping suggestion failed: {str(e)}",
        )


@router.get(
    "/mappings/{mapping_id}/ai-suggestions",
    response_model=AIMappingSuggestionListResponse,
    summary="List AI mapping suggestions",
    description="List all AI mapping suggestions for a mapping, with optional status filter.",
    tags=["AI Mapping"],
)
async def list_suggestions(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    suggestion_status: Optional[str] = Query(
        None,
        alias="status",
        description="Filter by status: pending, accepted, rejected, modified",
    ),
    min_confidence: Optional[float] = Query(
        None,
        ge=0.0,
        le=1.0,
        description="Minimum confidence threshold (0.0-1.0)",
    ),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """List persisted AI mapping suggestions for a mapping."""
    service = AIMappingService(db, clientdata_db)
    suggestions = service.get_suggestions(
        mapping_id=mapping_id,
        status=suggestion_status,
        min_confidence=min_confidence,
    )
    return AIMappingSuggestionListResponse(
        mapping_id=str(mapping_id),
        total=len(suggestions),
        suggestions=[
            MappingAISuggestionResponse.model_validate(s) for s in suggestions
        ],
    )


@router.get(
    "/mappings/{mapping_id}/ai-suggestions/{suggestion_id}",
    response_model=MappingAISuggestionResponse,
    summary="Get AI mapping suggestion detail",
    description="Get detailed information about a specific AI mapping suggestion.",
    tags=["AI Mapping"],
)
async def get_suggestion(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    suggestion_id: UUID = Path(..., description="MappingAISuggestion ID"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Get a single AI mapping suggestion."""
    service = AIMappingService(db, clientdata_db)
    suggestion = service.get_suggestion(suggestion_id)

    if not suggestion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Suggestion {suggestion_id} not found",
        )

    if suggestion.mapping_id != mapping_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Suggestion {suggestion_id} does not belong to mapping {mapping_id}",
        )

    return MappingAISuggestionResponse.model_validate(suggestion)


# =============================================================================
# WEEK 21 — Suggestion Lifecycle Endpoints
# =============================================================================


@router.post(
    "/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/accept",
    response_model=SuggestionAcceptResponse,
    summary="Accept an AI suggestion",
    description=(
        "Accept a pending AI suggestion. Creates a FieldMappingDetail in "
        "Client Data DB and a DRAFT Rule in Platform DB."
    ),
    tags=["AI Mapping"],
)
async def accept_suggestion(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    suggestion_id: UUID = Path(..., description="MappingAISuggestion ID"),
    request: SuggestionAcceptRequest = SuggestionAcceptRequest(),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: str = Depends(get_current_user_id),
):
    """Accept a pending AI mapping suggestion."""
    try:
        service = SuggestionLifecycleService(db, clientdata_db)
        result = service.accept_suggestion(suggestion_id, current_user)

        # Week 22: governance hook (non-fatal)
        try:
            gov = MappingGovernanceIntegrationService(db, clientdata_db)
            gov.tag_mapping_as_ai_generated(mapping_id, current_user)
            gov.check_and_trigger_approval(mapping_id, current_user)
        except Exception as e:
            logger.warning(f"Governance hook failed (non-fatal): {e}")

        return SuggestionAcceptResponse(**result)
    except ValueError as e:
        detail = str(e)
        if "not found" in detail.lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    except Exception as e:
        logger.error(f"Accept suggestion failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Accept failed: {str(e)}",
        )


@router.post(
    "/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/reject",
    response_model=SuggestionRejectResponse,
    summary="Reject an AI suggestion",
    description="Reject a pending AI suggestion with a mandatory reason.",
    tags=["AI Mapping"],
)
async def reject_suggestion(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    suggestion_id: UUID = Path(..., description="MappingAISuggestion ID"),
    request: SuggestionRejectRequest = ...,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: str = Depends(get_current_user_id),
):
    """Reject a pending AI mapping suggestion."""
    try:
        service = SuggestionLifecycleService(db, clientdata_db)
        suggestion = service.reject_suggestion(
            suggestion_id, current_user, request.reason
        )
        return SuggestionRejectResponse(
            suggestion_id=suggestion.id,
            status=suggestion.status,
            rejected_at=suggestion.rejected_at,
        )
    except ValueError as e:
        detail = str(e)
        if "not found" in detail.lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    except Exception as e:
        logger.error(f"Reject suggestion failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Reject failed: {str(e)}",
        )


@router.post(
    "/mappings/{mapping_id}/ai-suggestions/{suggestion_id}/modify",
    response_model=SuggestionModifyResponse,
    summary="Modify and accept an AI suggestion",
    description=(
        "Modify suggestion fields (source, type, transform, lookup, constant) "
        "then accept. Creates FieldMappingDetail + Rule with modified values."
    ),
    tags=["AI Mapping"],
)
async def modify_suggestion(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    suggestion_id: UUID = Path(..., description="MappingAISuggestion ID"),
    request: SuggestionModifyRequest = ...,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: str = Depends(get_current_user_id),
):
    """Modify and accept an AI mapping suggestion."""
    try:
        service = SuggestionLifecycleService(db, clientdata_db)
        result = service.modify_and_accept(
            suggestion_id, request.model_dump(exclude_none=True), current_user
        )
        return SuggestionModifyResponse(**result)
    except ValueError as e:
        detail = str(e)
        if "not found" in detail.lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
    except Exception as e:
        logger.error(f"Modify suggestion failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Modify failed: {str(e)}",
        )


@router.post(
    "/mappings/{mapping_id}/ai-suggestions/bulk-accept",
    response_model=BulkAcceptResponse,
    summary="Bulk accept AI suggestions",
    description="Accept multiple suggestions by IDs, batch, or confidence threshold.",
    tags=["AI Mapping"],
)
async def bulk_accept_suggestions(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    request: BulkAcceptRequest = ...,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: str = Depends(get_current_user_id),
):
    """Bulk accept AI mapping suggestions."""
    try:
        service = SuggestionLifecycleService(db, clientdata_db)
        result = service.bulk_accept(
            mapping_id=mapping_id,
            suggestion_ids=request.suggestion_ids,
            batch_id=request.batch_id,
            min_confidence=request.min_confidence,
            user_id=current_user,
        )

        # Week 22: governance hook (non-fatal)
        try:
            gov = MappingGovernanceIntegrationService(db, clientdata_db)
            gov.tag_mapping_as_ai_generated(mapping_id, current_user)
            gov.check_and_trigger_approval(mapping_id, current_user)
        except Exception as e:
            logger.warning(f"Governance hook failed (non-fatal): {e}")

        return BulkAcceptResponse(**result)
    except Exception as e:
        logger.error(f"Bulk accept failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk accept failed: {str(e)}",
        )


@router.post(
    "/mappings/{mapping_id}/ai-suggest-all",
    response_model=BulkSuggestTaskResponse,
    summary="Bulk suggest all unmapped fields (async)",
    description=(
        "Queue a Celery task to generate AI suggestions for all unmapped "
        "target fields in batches. Poll status via GET .../status."
    ),
    tags=["AI Mapping"],
)
async def bulk_suggest_all(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    request: BulkSuggestRequest = BulkSuggestRequest(),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
    current_user: str = Depends(get_current_user_id),
):
    """Queue bulk AI suggestion generation via Celery."""
    from src.models.table_registry_clientdata_models import SourceToLoadMapping

    # Validate mapping exists
    mapping = clientdata_db.query(SourceToLoadMapping).filter(
        SourceToLoadMapping.id == mapping_id
    ).first()
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mapping {mapping_id} not found",
        )

    total_fields = mapping.total_target_fields or 0

    # Queue Celery task
    from src.workers.tasks.ai_mapping_tasks import bulk_suggest_task

    task = bulk_suggest_task.delay(
        str(mapping_id),
        request.model,
        request.include_low_confidence,
        request.batch_size,
    )

    return BulkSuggestTaskResponse(
        task_id=task.id,
        mapping_id=mapping_id,
        total_target_fields=total_fields,
        status="queued",
    )


@router.get(
    "/mappings/{mapping_id}/ai-suggest-all/{task_id}/status",
    response_model=BulkSuggestStatusResponse,
    summary="Poll bulk suggest task status",
    description="Check progress of a running bulk suggest Celery task.",
    tags=["AI Mapping"],
)
async def bulk_suggest_status(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    task_id: str = Path(..., description="Celery task ID"),
):
    """Get status of a bulk suggest Celery task."""
    result = AsyncResult(task_id)

    response = {
        "task_id": task_id,
        "state": result.state,
        "current": 0,
        "total": 0,
        "percent": 0.0,
        "result": None,
        "error": None,
    }

    if result.state == "PROGRESS":
        meta = result.info or {}
        response["current"] = meta.get("current", 0)
        response["total"] = meta.get("total", 0)
        response["percent"] = meta.get("percent", 0.0)
    elif result.state == "SUCCESS":
        response["result"] = result.result
        response["current"] = response["result"].get("total", 0) if response["result"] else 0
        response["total"] = response["current"]
        response["percent"] = 100.0
    elif result.state == "FAILURE":
        response["error"] = str(result.result) if result.result else "Unknown error"

    return BulkSuggestStatusResponse(**response)


@router.post(
    "/mappings/{mapping_id}/ai-generate-transform",
    response_model=TransformGenerateResponse,
    summary="Generate transformation rule",
    description=(
        "Generate a transformation rule for a source→target field pair. "
        "Tries deterministic patterns first, falls back to AI."
    ),
    tags=["AI Mapping"],
)
async def generate_transform(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    request: TransformGenerateRequest = ...,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Generate a transformation rule for a field pair."""
    try:
        generator = AITransformGenerator()
        result = await generator.generate(
            source_field=request.source_field,
            target_field=request.target_field,
            source_type=request.source_type,
            target_type=request.target_type,
            sample_data=request.sample_data,
        )
        return TransformGenerateResponse(**result)
    except Exception as e:
        logger.error(f"Transform generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transform generation failed: {str(e)}",
        )


@router.post(
    "/mappings/{mapping_id}/ai-resolve-reference",
    response_model=ReferenceResolveResponse,
    summary="Resolve reference table",
    description=(
        "Resolve the best reference/lookup table for a target field. "
        "Scores candidates deterministically, falls back to AI."
    ),
    tags=["AI Mapping"],
)
async def resolve_reference(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    request: ReferenceResolveRequest = ...,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Resolve a reference table for a target field."""
    try:
        resolver = AIReferenceResolver(db, clientdata_db)
        result = await resolver.resolve(
            target_field_name=request.target_field_name,
            target_field_type=request.target_field_type,
            mapping_id=request.mapping_id,
        )
        return ReferenceResolveResponse(**result)
    except Exception as e:
        logger.error(f"Reference resolution failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Reference resolution failed: {str(e)}",
        )


# =============================================================================
# WEEK 22 — Quality Score Endpoint
# =============================================================================


@router.get(
    "/mappings/{mapping_id}/quality-score",
    response_model=MappingQualityScoreResponse,
    summary="Get mapping quality score",
    description=(
        "Compute a six-dimension quality score for a mapping. "
        "Scores field completeness, required coverage, AI confidence, "
        "rule coverage, reference coverage, and transform coverage."
    ),
    tags=["AI Mapping"],
)
async def get_mapping_quality_score(
    mapping_id: UUID = Path(..., description="SourceToLoadMapping ID"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Compute and return the quality score for a mapping."""
    try:
        service = MappingQualityService(db, clientdata_db)
        result = service.compute_quality_score(mapping_id)
        return MappingQualityScoreResponse(**result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Quality score computation failed for {mapping_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Quality score computation failed: {str(e)}",
        )
