"""
DFSecure — Webhook Configuration Endpoints
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.services.webhook_service import WebhookService, EVENT_TYPES
from src.services.audit_service import AuditService

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


class WebhookCreateInput(BaseModel):
    name: str
    url: str
    secret: Optional[str] = None
    event_types: list[str]
    headers: Optional[dict] = None
    is_active: bool = True


class WebhookUpdateInput(BaseModel):
    name: Optional[str] = None
    url: Optional[str] = None
    secret: Optional[str] = None
    event_types: Optional[list[str]] = None
    headers: Optional[dict] = None
    is_active: Optional[bool] = None


class WebhookResponse(BaseModel):
    id: str
    name: str
    url: str
    event_types: list[str]
    headers: Optional[dict]
    is_active: bool
    last_triggered_at: Optional[str]
    last_status_code: Optional[int]
    failure_count: int
    created_at: Optional[str]


def _to_response(w) -> dict:
    return {
        "id": w.id,
        "name": w.name,
        "url": w.url,
        "event_types": w.event_types or [],
        "headers": w.headers,
        "is_active": w.is_active,
        "last_triggered_at": w.last_triggered_at.isoformat() if w.last_triggered_at else None,
        "last_status_code": w.last_status_code,
        "failure_count": w.failure_count,
        "created_at": w.created_at.isoformat() if w.created_at else None,
    }


@router.get("")
def list_webhooks(db: Session = Depends(get_db)):
    """List all webhook configurations."""
    svc = WebhookService(db)
    items, total = svc.list()
    return {"items": [_to_response(w) for w in items], "total": total}


@router.post("", response_model=WebhookResponse)
def create_webhook(data: WebhookCreateInput, db: Session = Depends(get_db)):
    """Create a webhook configuration."""
    svc = WebhookService(db)
    webhook = svc.create(data.model_dump())

    AuditService(db).log(
        user_id=None,
        action="WEBHOOK_CREATED",
        resource_type="webhook_config",
        resource_id=webhook.id,
        detail={"name": webhook.name, "url": webhook.url, "event_types": webhook.event_types},
    )
    db.commit()
    return _to_response(webhook)


@router.patch("/{webhook_id}", response_model=WebhookResponse)
def update_webhook(webhook_id: str, data: WebhookUpdateInput, db: Session = Depends(get_db)):
    """Update a webhook configuration."""
    svc = WebhookService(db)
    webhook = svc.update(webhook_id, data.model_dump(exclude_unset=True))
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")

    AuditService(db).log(
        user_id=None,
        action="WEBHOOK_UPDATED",
        resource_type="webhook_config",
        resource_id=webhook_id,
    )
    db.commit()
    return _to_response(webhook)


@router.delete("/{webhook_id}")
def delete_webhook(webhook_id: str, db: Session = Depends(get_db)):
    """Delete a webhook configuration."""
    svc = WebhookService(db)
    if not svc.delete(webhook_id):
        raise HTTPException(status_code=404, detail="Webhook not found")

    AuditService(db).log(
        user_id=None,
        action="WEBHOOK_DELETED",
        resource_type="webhook_config",
        resource_id=webhook_id,
    )
    db.commit()
    return {"status": "deleted"}


@router.post("/{webhook_id}/test")
def test_webhook(webhook_id: str, db: Session = Depends(get_db)):
    """Send a test event to verify webhook connectivity."""
    svc = WebhookService(db)
    result = svc.test(webhook_id)
    db.commit()
    return result


@router.get("/event-types")
def list_event_types():
    """List all supported webhook event types."""
    return {"event_types": EVENT_TYPES}
