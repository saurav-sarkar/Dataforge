"""
Shoutout API Endpoints — team recognition system.

8 endpoints for shoutout CRUD, reactions, leaderboard, and Teams webhook.

Endpoints:
  POST   /shoutouts                    — Create new shoutout
  GET    /shoutouts                    — List shoutouts with filters
  GET    /shoutouts/leaderboard        — Recognition leaderboard
  GET    /shoutouts/{id}               — Get shoutout with reactions
  POST   /shoutouts/{id}/react         — Toggle reaction
  PUT    /shoutouts/{id}/pin           — Pin/unpin shoutout
  DELETE /shoutouts/{id}               — Delete shoutout
  POST   /shoutouts/teams-webhook      — Incoming Teams bot shoutout
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_id

from schemas.shoutout_schemas import (
    ShoutoutCreate,
    ShoutoutResponse,
    ShoutoutListResponse,
    ShoutoutReactionCreate,
    ShoutoutReactionResponse,
    ShoutoutLeaderboardResponse,
    TeamsWebhookShoutoutRequest,
)

router = APIRouter(prefix="/shoutouts", tags=["Shoutouts"])


# ============================================================================
# CREATE
# ============================================================================

@router.post(
    "",
    response_model=ShoutoutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new shoutout",
)
async def create_shoutout(
    payload: ShoutoutCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.shoutout_service import ShoutoutService

    svc = ShoutoutService(db)
    shoutout = svc.create_shoutout(payload.model_dump(), current_user_id)
    db.commit()
    return svc._to_response(shoutout, current_user_id)


# ============================================================================
# LIST
# ============================================================================

@router.get(
    "",
    response_model=ShoutoutListResponse,
    summary="List shoutouts with filters",
)
async def list_shoutouts(
    project_id: Optional[str] = Query(None),
    sender_id: Optional[str] = Query(None),
    recipient_id: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    visibility: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.shoutout_service import ShoutoutService

    svc = ShoutoutService(db)
    return svc.list_shoutouts(
        project_id=project_id,
        sender_id=sender_id,
        recipient_id=recipient_id,
        category=category,
        visibility=visibility,
        skip=skip,
        limit=limit,
        current_user_id=current_user_id,
    )


# ============================================================================
# LEADERBOARD (must be before /{id} to avoid path conflict)
# ============================================================================

@router.get(
    "/leaderboard",
    response_model=ShoutoutLeaderboardResponse,
    summary="Recognition leaderboard",
)
async def get_leaderboard(
    project_id: Optional[str] = Query(None),
    period: str = Query("month", pattern=r"^(week|month|all_time)$"),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.shoutout_service import ShoutoutService

    svc = ShoutoutService(db)
    return svc.get_leaderboard(
        project_id=project_id,
        period=period,
        limit=limit,
    )


# ============================================================================
# GET SINGLE
# ============================================================================

@router.get(
    "/{shoutout_id}",
    response_model=ShoutoutResponse,
    summary="Get shoutout with reactions",
)
async def get_shoutout(
    shoutout_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.shoutout_service import ShoutoutService

    svc = ShoutoutService(db)
    return svc.get_shoutout(shoutout_id, current_user_id)


# ============================================================================
# REACTIONS
# ============================================================================

@router.post(
    "/{shoutout_id}/react",
    response_model=ShoutoutReactionResponse,
    summary="Toggle reaction on shoutout",
)
async def toggle_reaction(
    shoutout_id: str,
    payload: ShoutoutReactionCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.shoutout_service import ShoutoutService

    svc = ShoutoutService(db)
    result = svc.add_reaction(
        shoutout_id=shoutout_id,
        user_id=current_user_id,
        reaction_type=payload.reaction_type,
    )
    db.commit()
    return result


# ============================================================================
# PIN / UNPIN
# ============================================================================

@router.put(
    "/{shoutout_id}/pin",
    summary="Pin or unpin a shoutout",
)
async def toggle_pin(
    shoutout_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.shoutout_service import ShoutoutService

    svc = ShoutoutService(db)
    result = svc.toggle_pin(shoutout_id, current_user_id)
    db.commit()
    return result


# ============================================================================
# DELETE
# ============================================================================

@router.delete(
    "/{shoutout_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a shoutout",
)
async def delete_shoutout(
    shoutout_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.shoutout_service import ShoutoutService

    svc = ShoutoutService(db)
    svc.delete_shoutout(shoutout_id, current_user_id)
    db.commit()


# ============================================================================
# TEAMS WEBHOOK (incoming from bot command)
# ============================================================================

@router.post(
    "/teams-webhook",
    response_model=ShoutoutResponse,
    summary="Incoming shoutout from Teams bot command",
)
async def teams_webhook_shoutout(
    payload: TeamsWebhookShoutoutRequest,
    db: Session = Depends(get_db),
):
    from services.shoutout_service import ShoutoutService

    svc = ShoutoutService(db)
    shoutout = svc.handle_teams_webhook(payload.model_dump())
    db.commit()
    return svc._to_response(shoutout)
