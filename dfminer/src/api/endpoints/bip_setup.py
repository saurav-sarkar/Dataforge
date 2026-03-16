"""
DFMiner — BIP Setup Endpoints
Auto-provision BIP report on Oracle Fusion pods via CatalogService.
Includes verify endpoint to test an already-deployed report.
"""
import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.core.encryption import decrypt_value
from src.schemas.bip_setup import (
    BIPSetupRequest,
    BIPSetupResponse,
    BIPSetupStatusResponse,
)
from src.services.audit_service import AuditService
from src.services.bip_adapter import (
    get_session_or_authenticate,
    execute_bip_sql,
    BIPAuthError,
    BIPAdapterError,
)
from src.services.bip_catalog_service import auto_setup_bip, BIPCatalogError
from src.services.connection_service import ConnectionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/connections", tags=["bip-setup"])


@router.post("/{connection_id}/bip-setup", response_model=BIPSetupResponse)
async def setup_bip(
    connection_id: str,
    req: BIPSetupRequest,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Auto-provision the DFMiner BIP report on the connection's Oracle pod.

    This deploys the DFMiner_SQL data model and report to the pod's
    BI Publisher catalog, enabling arbitrary SQL execution via BIP SOAP.
    """
    svc = ConnectionService(db)
    conn = svc.get(connection_id, user_id)
    audit = AuditService(db)

    # Authenticate to get a token
    password = decrypt_value(conn.password_encrypted)
    try:
        token = get_session_or_authenticate(
            conn.id, conn.pod_url, conn.username, password
        )
    except BIPAuthError as e:
        audit.log(
            user_id=user_id,
            action="bip.setup",
            resource_type="bip",
            resource_id=connection_id,
            connection_id=connection_id,
            details={"data_source": req.data_source, "error": str(e)},
            request=request,
            status="failed",
            error_message=str(e),
        )
        return BIPSetupResponse(
            success=False,
            message=f"Authentication failed: {e}",
            bip_status="setup_failed",
        )

    # Run auto-setup
    try:
        result = auto_setup_bip(
            pod_url=conn.pod_url,
            auth_token=token,
            data_source=req.data_source,
            folder_path=req.folder_path,
            force=req.force,
        )
    except BIPCatalogError as e:
        audit.log(
            user_id=user_id,
            action="bip.setup",
            resource_type="bip",
            resource_id=connection_id,
            connection_id=connection_id,
            details={"data_source": req.data_source, "error": str(e)},
            request=request,
            status="failed",
            error_message=str(e),
        )
        return BIPSetupResponse(
            success=False,
            message=str(e),
            bip_status="setup_failed",
        )

    # Update connection BIP status
    conn.bip_setup_status = result["bip_status"]
    conn.bip_report_path = result.get("report_path")
    conn.bip_data_source = result.get("data_source")
    conn.bip_last_setup_at = datetime.now(timezone.utc)
    conn.bip_last_setup_message = result["message"]
    db.flush()

    # Audit log
    audit.log(
        user_id=user_id,
        action="bip.setup",
        resource_type="bip",
        resource_id=connection_id,
        connection_id=connection_id,
        details={
            "data_source": req.data_source,
            "folder_path": req.folder_path,
            "report_path": result.get("report_path"),
            "force": req.force,
            "duration_ms": result.get("duration_ms"),
        },
        request=request,
        status="success" if result["success"] else "failed",
        error_message=result["message"] if not result["success"] else None,
    )

    return BIPSetupResponse(**result)


@router.get("/{connection_id}/bip-status", response_model=BIPSetupStatusResponse)
async def get_bip_status(
    connection_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Get the current BIP setup status for a connection."""
    svc = ConnectionService(db)
    conn = svc.get(connection_id, user_id)

    return BIPSetupStatusResponse(
        connection_id=conn.id,
        bip_setup_status=conn.bip_setup_status or "pending",
        bip_report_path=conn.bip_report_path,
        bip_data_source=conn.bip_data_source,
        last_setup_at=conn.bip_last_setup_at,
        last_setup_message=conn.bip_last_setup_message,
    )


@router.post("/{connection_id}/bip-verify", response_model=BIPSetupResponse)
async def verify_bip(
    connection_id: str,
    request: Request,
    report_path: str = "/Custom/DFMiner/DFMiner_SQL.xdo",
    data_source: str = "ApplicationDB_FSCM",
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """
    Verify a manually-deployed BIP report by running SELECT 1 FROM DUAL.

    Use this after creating the DFMiner_SQL report manually in Oracle BI Publisher.
    If the test query succeeds, the connection is marked as BIP available.
    """
    svc = ConnectionService(db)
    conn = svc.get(connection_id, user_id)
    audit = AuditService(db)

    # Authenticate
    password = decrypt_value(conn.password_encrypted)
    try:
        token = get_session_or_authenticate(
            conn.id, conn.pod_url, conn.username, password
        )
    except BIPAuthError as e:
        audit.log(
            user_id=user_id,
            action="bip.verify",
            resource_type="bip",
            resource_id=connection_id,
            connection_id=connection_id,
            details={"error": str(e)},
            request=request,
            status="failed",
            error_message=str(e),
        )
        return BIPSetupResponse(
            success=False,
            message=f"Authentication failed: {e}",
            bip_status="setup_failed",
        )

    # Test the report with SELECT 1 FROM DUAL
    start = time.time()
    try:
        columns, rows, duration_ms = execute_bip_sql(
            pod_url=conn.pod_url,
            auth_token=token,
            sql="SELECT 1 AS TEST_OK FROM DUAL",
            report_path=report_path,
            max_rows=1,
            timeout=60,
        )
    except BIPAdapterError as e:
        duration_ms = int((time.time() - start) * 1000)
        logger.warning("BIP verify failed for %s: %s", connection_id, e)
        audit.log(
            user_id=user_id,
            action="bip.verify",
            resource_type="bip",
            resource_id=connection_id,
            connection_id=connection_id,
            details={"report_path": report_path, "error": str(e)},
            request=request,
            status="failed",
            error_message=str(e),
        )
        conn.bip_setup_status = "setup_failed"
        conn.bip_last_setup_at = datetime.now(timezone.utc)
        conn.bip_last_setup_message = f"Verify failed: {e}"
        db.flush()
        return BIPSetupResponse(
            success=False,
            message=f"BIP report test failed: {e}",
            bip_status="setup_failed",
            report_path=report_path,
            duration_ms=duration_ms,
        )

    # Success — mark connection as available
    duration_ms = int((time.time() - start) * 1000)
    logger.info(
        "BIP verify success for %s: %d cols, %d rows in %dms",
        connection_id, len(columns), len(rows), duration_ms,
    )

    conn.bip_setup_status = "available"
    conn.bip_report_path = report_path
    conn.bip_data_source = data_source
    conn.bip_last_setup_at = datetime.now(timezone.utc)
    conn.bip_last_setup_message = f"Verified OK — SELECT 1 FROM DUAL returned in {duration_ms}ms"
    db.flush()

    audit.log(
        user_id=user_id,
        action="bip.verify",
        resource_type="bip",
        resource_id=connection_id,
        connection_id=connection_id,
        details={
            "report_path": report_path,
            "data_source": data_source,
            "duration_ms": duration_ms,
            "columns": columns,
            "row_count": len(rows),
        },
        request=request,
        status="success",
    )

    return BIPSetupResponse(
        success=True,
        message=f"BIP report verified — query returned in {duration_ms}ms",
        bip_status="available",
        report_path=report_path,
        data_source=data_source,
        duration_ms=duration_ms,
    )
