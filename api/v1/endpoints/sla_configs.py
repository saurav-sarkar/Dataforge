"""
SLA Configuration API Endpoints - CRUD and aging reports.
"""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from services.sla_service import SLAService
from schemas import (
    SLAConfigCreate,
    SLAConfigUpdate,
    SLAConfigResponse,
    SLAConfigListResponse,
    AgingItem,
    AgingReport,
    GovernanceItemType,
)


router = APIRouter(prefix="/sla-configs", tags=["Governance - SLA"])


@router.post(
    "",
    response_model=SLAConfigResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create SLA config",
    description="Create an SLA configuration for a project"
)
async def create_sla_config(
    config_data: SLAConfigCreate,
    created_by: str = Query(...),
    db: Session = Depends(get_db)
) -> SLAConfigResponse:
    """Create an SLA configuration."""
    try:
        sla_service = SLAService(db)

        config = sla_service.create_config(
            project_id=config_data.project_id,
            item_type=config_data.item_type,
            created_by=created_by,
            severity=config_data.severity,
            priority=config_data.priority,
            response_time_hours=config_data.response_time_hours,
            resolution_time_hours=config_data.resolution_time_hours
        )

        return SLAConfigResponse.model_validate(config)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create SLA config: {str(e)}"
        )


@router.get(
    "",
    response_model=SLAConfigListResponse,
    summary="List SLA configs",
    description="List SLA configurations for a project"
)
async def list_sla_configs(
    project_id: UUID = Query(...),
    item_type: Optional[GovernanceItemType] = Query(None),
    db: Session = Depends(get_db)
) -> SLAConfigListResponse:
    """List SLA configurations."""
    try:
        sla_service = SLAService(db)

        configs = sla_service.list_configs(project_id, item_type)

        return SLAConfigListResponse(
            items=[SLAConfigResponse.model_validate(c) for c in configs],
            total=len(configs)
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list SLA configs: {str(e)}"
        )


@router.put(
    "/{config_id}",
    response_model=SLAConfigResponse,
    summary="Update SLA config",
    description="Update an SLA configuration"
)
async def update_sla_config(
    config_id: UUID,
    update_data: SLAConfigUpdate,
    db: Session = Depends(get_db)
) -> SLAConfigResponse:
    """Update an SLA configuration."""
    try:
        sla_service = SLAService(db)

        updates = {}
        for field, value in update_data.model_dump(exclude_unset=True).items():
            if value is not None:
                updates[field] = value

        config = sla_service.update_config(config_id=config_id, **updates)
        return SLAConfigResponse.model_validate(config)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update SLA config: {str(e)}"
        )


@router.delete(
    "/{config_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete SLA config",
    description="Delete an SLA configuration"
)
async def delete_sla_config(
    config_id: UUID,
    db: Session = Depends(get_db)
) -> None:
    """Delete an SLA configuration."""
    try:
        sla_service = SLAService(db)

        success = sla_service.delete_config(config_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SLA config {config_id} not found"
            )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete SLA config: {str(e)}"
        )


@router.get(
    "/aging-report",
    response_model=AgingReport,
    summary="Get aging report",
    description="Get aging report with SLA breach detection for all open governance items"
)
async def get_aging_report(
    project_id: UUID = Query(...),
    item_type: Optional[GovernanceItemType] = Query(None),
    db: Session = Depends(get_db)
) -> AgingReport:
    """Get aging report with SLA breach detection."""
    try:
        sla_service = SLAService(db)

        report = sla_service.get_aging_report(project_id, item_type)

        return AgingReport(
            items=[AgingItem(**i) for i in report['items']],
            total=report['total'],
            total_breached=report['total_breached']
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get aging report: {str(e)}"
        )
