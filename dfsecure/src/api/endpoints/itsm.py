"""
DFSecure — External ITSM Integration Endpoints
ServiceNow / Jira connector CRUD + test.
"""

import uuid
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.models.itsm_integration import DFSecureITSMIntegration
from src.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/itsm", tags=["ITSM"])


class ITSMCreateInput(BaseModel):
    connection_id: str
    itsm_type: str  # SERVICENOW, JIRA, AZURE_DEVOPS
    base_url: str
    api_key: Optional[str] = None
    project_key: Optional[str] = None
    create_ticket_on_approval: bool = False
    sync_ticket_status: bool = False


class ITSMUpdateInput(BaseModel):
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    project_key: Optional[str] = None
    create_ticket_on_approval: Optional[bool] = None
    sync_ticket_status: Optional[bool] = None
    is_active: Optional[bool] = None


class ITSMResponse(BaseModel):
    id: str
    connection_id: str
    itsm_type: str
    base_url: str
    project_key: Optional[str]
    create_ticket_on_approval: bool
    sync_ticket_status: bool
    is_active: bool
    created_at: Optional[str]


def _to_response(i: DFSecureITSMIntegration) -> dict:
    return {
        "id": i.id,
        "connection_id": i.connection_id,
        "itsm_type": i.itsm_type,
        "base_url": i.base_url,
        "project_key": i.project_key,
        "create_ticket_on_approval": i.create_ticket_on_approval,
        "sync_ticket_status": i.sync_ticket_status,
        "is_active": i.is_active,
        "created_at": i.created_at.isoformat() if i.created_at else None,
    }


@router.get("/integrations")
def list_itsm(
    connection_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List ITSM integrations."""
    query = db.query(DFSecureITSMIntegration)
    if connection_id:
        query = query.filter_by(connection_id=connection_id)
    items = query.order_by(DFSecureITSMIntegration.created_at.desc()).all()
    return {"items": [_to_response(i) for i in items], "total": len(items)}


@router.post("/integrations", response_model=ITSMResponse)
def create_itsm(data: ITSMCreateInput, db: Session = Depends(get_db)):
    """Create an ITSM integration."""
    integration = DFSecureITSMIntegration(
        id=str(uuid.uuid4()),
        connection_id=data.connection_id,
        itsm_type=data.itsm_type,
        base_url=data.base_url,
        api_key_encrypted=data.api_key,  # TODO: encrypt with Fernet
        project_key=data.project_key,
        create_ticket_on_approval=data.create_ticket_on_approval,
        sync_ticket_status=data.sync_ticket_status,
    )
    db.add(integration)

    AuditService(db).log(
        user_id=None,
        action="ITSM_INTEGRATION_CREATED",
        resource_type="itsm_integration",
        resource_id=integration.id,
        detail={"itsm_type": data.itsm_type, "base_url": data.base_url},
    )
    db.commit()
    return _to_response(integration)


@router.patch("/integrations/{integration_id}", response_model=ITSMResponse)
def update_itsm(integration_id: str, data: ITSMUpdateInput, db: Session = Depends(get_db)):
    """Update an ITSM integration."""
    integration = db.query(DFSecureITSMIntegration).filter_by(id=integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="ITSM integration not found")

    updates = data.model_dump(exclude_unset=True)
    if "api_key" in updates:
        integration.api_key_encrypted = updates.pop("api_key")  # TODO: encrypt
    for key, val in updates.items():
        setattr(integration, key, val)

    db.commit()
    return _to_response(integration)


@router.delete("/integrations/{integration_id}")
def delete_itsm(integration_id: str, db: Session = Depends(get_db)):
    """Delete an ITSM integration."""
    integration = db.query(DFSecureITSMIntegration).filter_by(id=integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="ITSM integration not found")
    db.delete(integration)
    db.commit()
    return {"status": "deleted"}


@router.post("/integrations/{integration_id}/test")
async def test_itsm(integration_id: str, db: Session = Depends(get_db)):
    """Test ITSM connectivity."""
    integration = db.query(DFSecureITSMIntegration).filter_by(id=integration_id).first()
    if not integration:
        raise HTTPException(status_code=404, detail="ITSM integration not found")

    api_key = integration.api_key_encrypted or ""

    if integration.itsm_type == "SERVICENOW":
        from src.services.itsm_servicenow_service import ServiceNowService
        svc = ServiceNowService(integration.base_url, api_key)
        return await svc.test_connection()

    elif integration.itsm_type == "JIRA":
        from src.services.itsm_jira_service import JiraService
        svc = JiraService(integration.base_url, api_key, integration.project_key or "SEC")
        return await svc.test_connection()

    return {"success": False, "error": f"Unsupported ITSM type: {integration.itsm_type}"}
