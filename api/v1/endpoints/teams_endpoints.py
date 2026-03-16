"""
Teams Integration API Endpoints.

13 endpoints for Teams config, user sync, role mappings, and channel mappings.

Endpoints:
  POST   /teams/config              — Create/update Teams configuration
  GET    /teams/config              — Get current Teams configuration
  POST   /teams/config/test         — Test Microsoft Graph API connectivity
  POST   /teams/sync/full           — Trigger full Entra ID user sync
  POST   /teams/sync/delta          — Trigger manual delta sync
  GET    /teams/sync/status         — Get sync status dashboard data
  GET    /teams/role-mappings       — List Entra group → role mappings
  POST   /teams/role-mappings       — Create new role mapping
  PUT    /teams/role-mappings/{id}  — Update role mapping
  DELETE /teams/role-mappings/{id}  — Delete role mapping (soft)
  POST   /teams/channel-mappings    — Link project to Teams channel
  GET    /teams/channel-mappings    — List project-channel mappings
  DELETE /teams/channel-mappings/{id} — Unlink project from channel
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_id, get_current_superuser
from src.models.user_models import User

from schemas.teams_schemas import (
    TeamsConfigCreate,
    TeamsConfigResponse,
    TeamsConfigTestResponse,
    TeamsSyncStatusResponse,
    TeamsRoleMappingCreate,
    TeamsRoleMappingUpdate,
    TeamsRoleMappingResponse,
    TeamsRoleMappingListResponse,
    TeamsChannelMappingCreate,
    TeamsChannelMappingResponse,
)

router = APIRouter(prefix="/teams", tags=["Teams Integration"])


# ============================================================================
# CONFIG
# ============================================================================

@router.post(
    "/config",
    response_model=TeamsConfigResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create or update Teams configuration",
)
async def create_or_update_config(
    payload: TeamsConfigCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.teams_service import TeamsService
    from src.models.teams_models import TeamsConfig

    svc = TeamsService(db)

    # Check for existing active config
    existing = (
        db.query(TeamsConfig)
        .filter(TeamsConfig.is_active == True)
        .first()
    )

    # Only encrypt secrets when a new value is actually provided
    has_new_secret = bool(payload.client_secret)
    encrypted_secret = TeamsService.encrypt(payload.client_secret) if has_new_secret else None
    encrypted_bot_secret = (
        TeamsService.encrypt(payload.bot_secret) if payload.bot_secret else None
    )

    if existing:
        existing.tenant_id = payload.tenant_id
        existing.client_id = payload.client_id
        if has_new_secret:
            existing.client_secret_enc = encrypted_secret
        existing.bot_id = payload.bot_id
        if payload.bot_secret:
            existing.bot_secret_enc = encrypted_bot_secret
        existing.sync_scope = payload.sync_scope
        existing.sync_filter = payload.sync_filter
        existing.auto_provision = payload.auto_provision
        existing.deactivation_policy = payload.deactivation_policy
        existing.default_role_code = payload.default_role_code
        existing.mention_handle_strategy = payload.mention_handle_strategy
        existing.sync_schedule = payload.sync_schedule
        existing.updated_by = current_user_id
        config = existing
    else:
        # New config requires a client_secret
        if not has_new_secret:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="client_secret is required for initial configuration",
            )
        config = TeamsConfig(
            tenant_id=payload.tenant_id,
            client_id=payload.client_id,
            client_secret_enc=encrypted_secret,
            bot_id=payload.bot_id,
            bot_secret_enc=encrypted_bot_secret,
            sync_scope=payload.sync_scope,
            sync_filter=payload.sync_filter,
            auto_provision=payload.auto_provision,
            deactivation_policy=payload.deactivation_policy,
            default_role_code=payload.default_role_code,
            mention_handle_strategy=payload.mention_handle_strategy,
            sync_schedule=payload.sync_schedule,
            created_by=current_user_id,
        )
        db.add(config)

    db.commit()
    db.refresh(config)
    return config


@router.get(
    "/config",
    response_model=TeamsConfigResponse,
    summary="Get current Teams configuration",
)
async def get_config(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from src.models.teams_models import TeamsConfig

    config = (
        db.query(TeamsConfig)
        .filter(TeamsConfig.is_active == True)
        .first()
    )
    if not config:
        return {
            "id": "",
            "tenant_id": "",
            "client_id": "",
            "bot_id": None,
            "sync_scope": "all",
            "sync_filter": None,
            "auto_provision": False,
            "deactivation_policy": "flag_for_review",
            "default_role_code": "viewer",
            "mention_handle_strategy": "upn_prefix",
            "sync_schedule": "*/15 * * * *",
            "is_active": False,
            "is_configured": False,
            "created_at": None,
            "updated_at": None,
        }
    return config


@router.post(
    "/config/test",
    response_model=TeamsConfigTestResponse,
    summary="Test Microsoft Graph API connectivity",
)
async def test_connection(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.teams_service import TeamsService

    svc = TeamsService(db)
    result = svc.test_connection()
    return result


# ============================================================================
# SYNC
# ============================================================================

@router.post(
    "/sync/full",
    summary="Trigger full Entra ID user sync",
)
async def trigger_full_sync(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_superuser),
):
    from src.workers.tasks.teams_tasks import full_user_sync

    task = full_user_sync.delay()
    return {
        "status": "queued",
        "task_id": task.id,
        "message": "Full user sync has been queued",
    }


@router.post(
    "/sync/delta",
    summary="Trigger manual delta sync",
)
async def trigger_delta_sync(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_superuser),
):
    from src.workers.tasks.teams_tasks import delta_user_sync

    task = delta_user_sync.delay()
    return {
        "status": "queued",
        "task_id": task.id,
        "message": "Delta user sync has been queued",
    }


@router.get(
    "/sync/status",
    response_model=TeamsSyncStatusResponse,
    summary="Get sync status dashboard data",
)
async def get_sync_status(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from src.models.teams_models import TeamsConfig

    config = (
        db.query(TeamsConfig)
        .filter(TeamsConfig.is_active == True)
        .first()
    )
    if not config:
        return {
            "is_configured": False,
            "sync_enabled": False,
            "last_full_sync_at": None,
            "last_delta_sync_at": None,
            "last_sync_status": None,
            "last_sync_error": None,
            "last_sync_user_count": None,
        }

    from services.teams_user_sync_service import TeamsUserSyncService

    svc = TeamsUserSyncService(db)
    return svc.get_sync_status()


# ============================================================================
# ROLE MAPPINGS
# ============================================================================

@router.get(
    "/role-mappings",
    response_model=TeamsRoleMappingListResponse,
    summary="List Entra group → DataForge role mappings",
)
async def list_role_mappings(
    include_inactive: bool = Query(False),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.teams_role_mapping_service import TeamsRoleMappingService

    svc = TeamsRoleMappingService(db)
    mappings = svc.get_mappings(include_inactive=include_inactive)
    return {"items": mappings, "total": len(mappings)}


@router.post(
    "/role-mappings",
    response_model=TeamsRoleMappingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create new role mapping",
)
async def create_role_mapping(
    payload: TeamsRoleMappingCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.teams_role_mapping_service import TeamsRoleMappingService

    svc = TeamsRoleMappingService(db)
    mapping = svc.create_mapping({
        **payload.model_dump(),
        "created_by": current_user_id,
    })
    db.commit()
    db.refresh(mapping)
    return mapping


@router.put(
    "/role-mappings/{mapping_id}",
    response_model=TeamsRoleMappingResponse,
    summary="Update role mapping",
)
async def update_role_mapping(
    mapping_id: str,
    payload: TeamsRoleMappingUpdate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.teams_role_mapping_service import TeamsRoleMappingService

    svc = TeamsRoleMappingService(db)
    data = payload.model_dump(exclude_unset=True)
    data["updated_by"] = current_user_id
    mapping = svc.update_mapping(mapping_id, data)
    db.commit()
    db.refresh(mapping)
    return mapping


@router.delete(
    "/role-mappings/{mapping_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete role mapping (soft)",
)
async def delete_role_mapping(
    mapping_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from services.teams_role_mapping_service import TeamsRoleMappingService

    svc = TeamsRoleMappingService(db)
    svc.delete_mapping(mapping_id)
    db.commit()


# ============================================================================
# CHANNEL MAPPINGS
# ============================================================================

@router.get(
    "/channel-mappings",
    response_model=list[TeamsChannelMappingResponse],
    summary="List project-channel mappings",
)
async def list_channel_mappings(
    project_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from src.models.teams_models import TeamsChannelMapping

    query = db.query(TeamsChannelMapping).filter(
        TeamsChannelMapping.is_active == True)
    if project_id:
        query = query.filter(TeamsChannelMapping.project_id == project_id)
    return query.all()


@router.post(
    "/channel-mappings",
    response_model=TeamsChannelMappingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Link project to Teams channel",
)
async def create_channel_mapping(
    payload: TeamsChannelMappingCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from src.models.teams_models import TeamsChannelMapping

    mapping = TeamsChannelMapping(
        project_id=payload.project_id,
        channel_type=payload.channel_type,
        teams_team_id=payload.teams_team_id,
        teams_channel_id=payload.teams_channel_id,
        teams_channel_name=payload.teams_channel_name,
        created_by=current_user_id,
    )
    db.add(mapping)
    db.commit()
    db.refresh(mapping)
    return mapping


@router.delete(
    "/channel-mappings/{mapping_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Unlink project from channel",
)
async def delete_channel_mapping(
    mapping_id: str,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id),
):
    from src.models.teams_models import TeamsChannelMapping

    mapping = db.query(TeamsChannelMapping).get(mapping_id)
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel mapping not found",
        )
    mapping.is_active = False
    db.commit()
