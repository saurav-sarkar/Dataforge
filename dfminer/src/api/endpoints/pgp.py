"""
DFMiner — PGP Key Management Endpoints
Per-user PGP public key CRUD for encrypted data exports.
Private keys are NEVER stored — returned once on generation.
"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.schemas.pgp import (
    PGPKeyUpload,
    PGPKeyGenerate,
    PGPKeyResponse,
    PGPKeyGenerateResponse,
    PGPKeyListResponse,
)
from src.services.audit_service import AuditService
from src.services.pgp_service import PGPKeyService

router = APIRouter(prefix="/pgp", tags=["pgp"])


@router.post("/keys", response_model=PGPKeyResponse, status_code=201)
async def upload_pgp_key(
    data: PGPKeyUpload,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Upload an existing PGP public key."""
    svc = PGPKeyService(db)
    result = svc.upload_key(data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="pgp.key_upload",
        resource_type="pgp_key",
        resource_id=result.id,
        details={
            "key_label": result.key_label,
            "fingerprint": result.fingerprint,
            "algorithm": result.algorithm,
        },
        request=request,
    )

    return result


@router.post("/keys/generate", response_model=PGPKeyGenerateResponse, status_code=201)
async def generate_pgp_key(
    data: PGPKeyGenerate,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Generate a new PGP key pair. Private key is returned ONCE and never stored."""
    svc = PGPKeyService(db)
    result = svc.generate_key_pair(data, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="pgp.key_generate",
        resource_type="pgp_key",
        resource_id=result.id,
        details={
            "key_label": result.key_label,
            "fingerprint": result.fingerprint,
            "algorithm": result.algorithm,
            "key_size": result.key_size,
        },
        request=request,
    )

    return result


@router.get("/keys", response_model=PGPKeyListResponse)
async def list_pgp_keys(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """List the current user's PGP keys."""
    svc = PGPKeyService(db)
    return svc.list_keys(user_id)


@router.get("/keys/{key_id}", response_model=PGPKeyResponse)
async def get_pgp_key(
    key_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get details of a specific PGP key."""
    svc = PGPKeyService(db)
    return svc.get_key(key_id, user_id)


@router.delete("/keys/{key_id}", status_code=204)
async def delete_pgp_key(
    key_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Delete a PGP key."""
    svc = PGPKeyService(db)
    key = svc.get_key(key_id, user_id)
    svc.delete_key(key_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="pgp.key_delete",
        resource_type="pgp_key",
        resource_id=key_id,
        details={"fingerprint": key.fingerprint, "key_label": key.key_label},
        request=request,
    )


@router.patch("/keys/{key_id}/default", response_model=PGPKeyResponse)
async def set_default_pgp_key(
    key_id: str,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Set a PGP key as the default for exports."""
    svc = PGPKeyService(db)
    result = svc.set_default(key_id, user_id)

    AuditService(db).log(
        user_id=user_id,
        action="pgp.key_set_default",
        resource_type="pgp_key",
        resource_id=key_id,
        details={"fingerprint": result.fingerprint},
        request=request,
    )

    return result
