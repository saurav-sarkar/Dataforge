"""
Mention API Endpoints — platform-wide @mention system.

9 endpoints for autocomplete, parsing, read tracking, and stats.

Endpoints:
  GET    /mentions/autocomplete   — Fuzzy user search for @mention dropdown
  POST   /mentions/parse          — Parse raw text, return resolved mentions
  GET    /mentions/received       — List mentions received by current user
  GET    /mentions/sent           — List mentions sent by current user
  PUT    /mentions/{id}/read      — Mark a specific mention as read
  PUT    /mentions/read-all       — Mark all unread mentions as read
  GET    /mentions/unread-count   — Unread count for badge
  GET    /mentions/stats          — Mention analytics
  DELETE /mentions/{id}           — Delete mention (admin moderation)
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_id, get_current_superuser
from src.models.user_models import User

from schemas.mention_schemas import (
    MentionAutocompleteResponse,
    MentionParseRequest,
    MentionParseResponse,
    MentionParsedToken,
    MentionResponse,
    MentionListResponse,
    MentionReadRequest,
    MentionMarkAllReadResponse,
    MentionUnreadCountResponse,
    MentionStatsResponse,
)

router = APIRouter(prefix="/mentions", tags=["Mentions"])


# ============================================================================
# AUTOCOMPLETE
# ============================================================================

@router.get(
    "/autocomplete",
    response_model=MentionAutocompleteResponse,
    summary="Fuzzy user search for @mention dropdown",
)
async def autocomplete(
    q: str = Query(..., min_length=2, max_length=100,
                    description="Search query"),
    project_id: Optional[str] = Query(None,
                                       description="Boost project members"),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.mention_service import MentionService

    svc = MentionService(db)
    results = svc.autocomplete(query=q, project_id=project_id, limit=limit)
    return {"items": results, "total": len(results)}


# ============================================================================
# PARSE
# ============================================================================

@router.post(
    "/parse",
    response_model=MentionParseResponse,
    summary="Parse raw text and return resolved mention tokens",
)
async def parse_mentions(
    payload: MentionParseRequest,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.mention_service import MentionService

    svc = MentionService(db)
    result = svc.parse_mentions(
        text_body=payload.text,
        current_user_id=current_user_id,
        source_module=payload.source_module,
        source_entity_type=payload.source_entity_type,
        source_entity_id=payload.source_entity_id,
        source_field=payload.source_field,
        project_id=payload.project_id,
    )
    db.commit()

    tokens = [
        MentionParsedToken(
            raw_token=t.get("token", ""),
            user_id=t.get("user_id"),
            username=t.get("username"),
            full_name=t.get("full_name"),
            resolved=t.get("resolved", False),
            is_group=t.get("is_group", False),
        )
        for t in result.get("tokens", [])
    ]

    return MentionParseResponse(
        tokens=tokens,
        resolved_count=result.get("resolved_count", 0),
        unresolved_count=result.get("unresolved_count", 0),
    )


# ============================================================================
# RECEIVED / SENT
# ============================================================================

@router.get(
    "/received",
    response_model=MentionListResponse,
    summary="List mentions received by current user",
)
async def list_received_mentions(
    source_module: Optional[str] = Query(None),
    is_read: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.mention_service import MentionService

    svc = MentionService(db)
    return svc.get_received_mentions(
        user_id=current_user_id,
        source_module=source_module,
        is_read=is_read,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/sent",
    response_model=MentionListResponse,
    summary="List mentions sent by current user",
)
async def list_sent_mentions(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from src.models.mention_models import Mention
    from src.models.user_models import User as UserModel

    query = db.query(Mention).filter(Mention.mentioner_id == current_user_id)
    total = query.count()
    mentions = (
        query
        .order_by(Mention.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    items = []
    for m in mentions:
        mentioned = db.query(UserModel).get(m.mentioned_user_id)
        items.append({
            "id": m.id,
            "mentioner_id": m.mentioner_id,
            "mentioned_user_id": m.mentioned_user_id,
            "mentioner_username": None,
            "mentioner_full_name": None,
            "mentioner_avatar_url": None,
            "source_module": m.source_module,
            "source_entity_type": m.source_entity_type,
            "source_entity_id": m.source_entity_id,
            "source_field": m.source_field,
            "text_excerpt": m.text_excerpt,
            "deep_link_url": m.deep_link_url,
            "is_read": m.is_read,
            "read_at": m.read_at,
            "created_at": m.created_at,
        })

    return {"items": items, "total": total, "skip": skip, "limit": limit}


# ============================================================================
# READ TRACKING
# ============================================================================

@router.put(
    "/read-all",
    response_model=MentionMarkAllReadResponse,
    summary="Mark all unread mentions as read",
)
async def mark_all_read(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.mention_service import MentionService

    svc = MentionService(db)
    count = svc.mark_all_read(current_user_id)
    db.commit()
    return {"updated_count": count}


@router.put(
    "/{mention_id}/read",
    response_model=MentionMarkAllReadResponse,
    summary="Mark a specific mention as read",
)
async def mark_mention_read(
    mention_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.mention_service import MentionService

    svc = MentionService(db)
    count = svc.mark_as_read([mention_id], current_user_id)
    db.commit()
    return {"updated_count": count}


# ============================================================================
# UNREAD COUNT / STATS
# ============================================================================

@router.get(
    "/unread-count",
    response_model=MentionUnreadCountResponse,
    summary="Unread mention count for badge",
)
async def get_unread_count(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.mention_service import MentionService

    svc = MentionService(db)
    count = svc.get_unread_count(current_user_id)
    return {"unread_count": count}


@router.get(
    "/stats",
    response_model=MentionStatsResponse,
    summary="Mention analytics for current user",
)
async def get_stats(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.mention_service import MentionService

    svc = MentionService(db)
    return svc.get_stats(current_user_id)


# ============================================================================
# DELETE (admin moderation)
# ============================================================================

@router.delete(
    "/{mention_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a mention (admin moderation)",
)
async def delete_mention(
    mention_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_superuser),
):
    from src.models.mention_models import Mention

    mention = db.query(Mention).get(mention_id)
    if not mention:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Mention not found",
        )
    db.delete(mention)
    db.commit()
