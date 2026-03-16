"""
DFSecure — Webhook Service

Delivers events to registered webhook endpoints with HMAC-SHA256 signature verification.
"""

import hashlib
import hmac
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from src.models.webhook_config import DFSecureWebhookConfig

logger = logging.getLogger(__name__)

# Supported event types
EVENT_TYPES = [
    "approval.pending",
    "approval.decided",
    "scan.completed",
    "sod.violation",
    "monitoring.alert",
    "assignment.expired",
    "leaver.detected",
    "elevated.activated",
    "elevated.expired",
    "risk.assessed",
]


class WebhookService:
    """Manages webhook configurations and event delivery."""

    def __init__(self, db: Session):
        self.db = db

    def list(self) -> tuple[list[DFSecureWebhookConfig], int]:
        query = self.db.query(DFSecureWebhookConfig).order_by(DFSecureWebhookConfig.created_at.desc())
        total = query.count()
        return query.all(), total

    def get(self, webhook_id: str) -> DFSecureWebhookConfig | None:
        return self.db.query(DFSecureWebhookConfig).filter_by(id=webhook_id).first()

    def create(self, data: dict[str, Any]) -> DFSecureWebhookConfig:
        webhook = DFSecureWebhookConfig(
            id=str(uuid.uuid4()),
            name=data["name"],
            url=data["url"],
            secret=data.get("secret"),
            event_types=data.get("event_types", []),
            headers=data.get("headers"),
            is_active=data.get("is_active", True),
            created_by=data.get("created_by"),
        )
        self.db.add(webhook)
        self.db.flush()
        return webhook

    def update(self, webhook_id: str, data: dict[str, Any]) -> DFSecureWebhookConfig | None:
        webhook = self.get(webhook_id)
        if not webhook:
            return None
        for key in ["name", "url", "secret", "event_types", "headers", "is_active"]:
            if key in data:
                setattr(webhook, key, data[key])
        self.db.flush()
        return webhook

    def delete(self, webhook_id: str) -> bool:
        webhook = self.get(webhook_id)
        if not webhook:
            return False
        self.db.delete(webhook)
        self.db.flush()
        return True

    def _sign_payload(self, payload: str, secret: str) -> str:
        """Generate HMAC-SHA256 signature."""
        return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

    def deliver(self, event_type: str, payload: dict[str, Any]) -> int:
        """Deliver event to all active webhooks subscribed to this event type."""
        webhooks = (
            self.db.query(DFSecureWebhookConfig)
            .filter(
                DFSecureWebhookConfig.is_active.is_(True),
                DFSecureWebhookConfig.event_types.any(event_type),
            )
            .all()
        )

        delivered = 0
        now = datetime.now(timezone.utc)

        for webhook in webhooks:
            try:
                body = json.dumps({
                    "event_type": event_type,
                    "timestamp": now.isoformat(),
                    "data": payload,
                })

                headers: dict[str, str] = {
                    "Content-Type": "application/json",
                    "X-DFSecure-Event": event_type,
                    "X-DFSecure-Delivery": str(uuid.uuid4()),
                }

                if webhook.secret:
                    headers["X-DFSecure-Signature"] = f"sha256={self._sign_payload(body, webhook.secret)}"

                if webhook.headers:
                    headers.update(webhook.headers)

                with httpx.Client(timeout=10.0) as client:
                    resp = client.post(webhook.url, content=body, headers=headers)

                webhook.last_triggered_at = now
                webhook.last_status_code = resp.status_code

                if resp.is_success:
                    webhook.failure_count = 0
                    delivered += 1
                else:
                    webhook.failure_count += 1
                    logger.warning(
                        "Webhook %s returned %d: %s",
                        webhook.name, resp.status_code, resp.text[:200],
                    )

            except Exception as e:
                webhook.last_triggered_at = now
                webhook.failure_count += 1
                logger.warning("Webhook %s delivery failed: %s", webhook.name, e)

        self.db.flush()
        return delivered

    def test(self, webhook_id: str) -> dict[str, Any]:
        """Send a test event to a webhook."""
        webhook = self.get(webhook_id)
        if not webhook:
            return {"error": "Webhook not found"}

        test_payload = {
            "event_type": "test",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {"message": "DFSecure webhook test event", "webhook_id": webhook_id},
        }

        body = json.dumps(test_payload)
        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "X-DFSecure-Event": "test",
            "X-DFSecure-Delivery": str(uuid.uuid4()),
        }

        if webhook.secret:
            headers["X-DFSecure-Signature"] = f"sha256={self._sign_payload(body, webhook.secret)}"

        if webhook.headers:
            headers.update(webhook.headers)

        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.post(webhook.url, content=body, headers=headers)

            webhook.last_triggered_at = datetime.now(timezone.utc)
            webhook.last_status_code = resp.status_code
            self.db.flush()

            return {
                "success": resp.is_success,
                "status_code": resp.status_code,
                "response_body": resp.text[:500],
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
