"""
DFMiner — Auth Endpoints (MFA Setup / Verify)
"""
import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.connection import MFASetupResponse, MFAVerifyRequest
from src.services.connection_service import ConnectionService
from src.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/connections", tags=["auth"])


@router.post("/{connection_id}/mfa/setup", response_model=MFASetupResponse)
async def setup_mfa(
    connection_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Generate TOTP secret and return provisioning URI for QR code display."""
    svc = ConnectionService(db)
    result = svc.setup_mfa(connection_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="mfa.setup",
        resource_type="connection",
        resource_id=connection_id,
        details={"mfa_enabled": True},
        ip_address=request.headers.get("x-forwarded-for", request.client.host if request.client else None),
        status="success",
    )

    return MFASetupResponse(**result)


@router.post("/{connection_id}/mfa/verify")
async def verify_mfa(
    connection_id: str,
    body: MFAVerifyRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Verify a TOTP code against the connection's MFA secret."""
    svc = ConnectionService(db)
    result = svc.verify_mfa(connection_id, user_id, body.code)

    AuditService(db).log(
        user_id=user_id,
        action="mfa.verify",
        resource_type="connection",
        resource_id=connection_id,
        details={"success": result["success"]},
        ip_address=request.headers.get("x-forwarded-for", request.client.host if request.client else None),
        status="success" if result["success"] else "failure",
    )

    return result


@router.delete("/{connection_id}/mfa")
async def disable_mfa(
    connection_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Disable MFA for a connection."""
    svc = ConnectionService(db)
    result = svc.disable_mfa(connection_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="mfa.disable",
        resource_type="connection",
        resource_id=connection_id,
        details={"mfa_enabled": False},
        ip_address=request.headers.get("x-forwarded-for", request.client.host if request.client else None),
        status="success",
    )

    return result
