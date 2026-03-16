"""
DFSecure — Environment Comparison Endpoints
Compare role assignments between two Oracle Fusion connections.
"""
import asyncio

from fastapi import APIRouter, Depends, Query

from src.core.database import get_db
from src.services.environment_comparison_service import EnvironmentComparisonService
from src.services.connection_service import ConnectionService
from src.services.audit_service import AuditService
from src.schemas.environment_comparison import CompareRequest, ComparisonResponse

router = APIRouter(prefix="/environment-comparison", tags=["environment-comparison"])


@router.post("", response_model=ComparisonResponse)
def compare_environments(
    req: CompareRequest,
    user_id: str = Query("system"),
    db=Depends(get_db),
):
    """Compare role assignments between two connections."""
    conn_svc = ConnectionService(db)
    source_conn = conn_svc.get(req.source_connection_id)
    target_conn = conn_svc.get(req.target_connection_id)

    if not source_conn or not target_conn:
        from fastapi import HTTPException
        raise HTTPException(404, "One or both connections not found")

    cmp_svc = EnvironmentComparisonService(db)

    if req.live:
        source_client = conn_svc.build_http_client(source_conn)
        target_client = conn_svc.build_http_client(target_conn)
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                cmp_svc.compare_live(
                    source_client, target_client,
                    req.source_connection_id, req.target_connection_id,
                )
            )
        finally:
            loop.close()
    else:
        result = cmp_svc.compare_local(
            req.source_connection_id,
            req.target_connection_id,
            req.username_filter,
        )

    AuditService(db).log(
        user_id=user_id,
        action="ENVIRONMENT_COMPARISON",
        resource_type="comparison",
        detail={
            "source": req.source_connection_id,
            "target": req.target_connection_id,
            "live": req.live,
            "users_compared": result["summary"]["users_compared"],
            "users_different": result["summary"]["users_different"],
        },
    )
    db.commit()

    return result
