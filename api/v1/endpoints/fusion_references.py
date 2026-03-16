"""
Fusion Instance & Snapshot API endpoints.

Phase 2 of Reference Data Framework — Client Data DB.
Manages Fusion Cloud instances, point-in-time snapshots, and per-object extraction tracking.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import structlog

from api.dependencies import get_client_data_session, get_db
from api.dependencies.auth import get_current_user
from schemas.ref_fusion_schemas import (
    FusionInstanceCreate,
    FusionInstanceListResponse,
    FusionInstanceResponse,
    FusionInstanceUpdate,
    InstanceSummary,
    ProjectInstancesSummaryResponse,
    RefSnapshotCreate,
    RefSnapshotListResponse,
    RefSnapshotObjectCreate,
    RefSnapshotObjectResponse,
    RefSnapshotObjectUpdate,
    RefSnapshotResponse,
)
from schemas.snapshot_diff_schemas import (
    ObjectRecordDiffRequest,
    ObjectRecordDiffResponse,
    SnapshotDiffRequest,
    SnapshotDiffResponse,
)
from schemas.snapshot_extraction_schemas import (
    SnapshotExtractionProgress,
    SnapshotExtractionRequest,
    SnapshotExtractionResponse,
)
from services.fusion_extraction_template_service import FusionExtractionTemplateService
from services.fusion_snapshot_service import FusionSnapshotService
from services.snapshot_diff_service import SnapshotDiffService

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/fusion-references", tags=["Fusion References"])


def _get_service(clientdata_db: Session = Depends(get_client_data_session)):
    return FusionSnapshotService(clientdata_db)


# ============================================================================
# Fusion Instance endpoints
# ============================================================================

@router.post(
    "/instances",
    response_model=FusionInstanceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a Fusion instance",
)
def create_instance(
    data: FusionInstanceCreate,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    try:
        instance = service.create_instance(
            project_id=data.project_id,
            instance_name=data.instance_name,
            instance_code=data.instance_code,
            environment_type=data.environment_type,
            pod_url=data.pod_url,
            fusion_release=data.fusion_release,
            bip_service=data.bip_service,
            dfminer_connection_id=data.dfminer_connection_id,
            description=data.description,
            created_by=getattr(current_user, "email", None) or str(getattr(current_user, "id", "")),
        )
        return _instance_to_response(instance, service)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get(
    "/instances",
    response_model=FusionInstanceListResponse,
    summary="List Fusion instances for a project",
)
def list_instances(
    project_id: str = Query(..., description="DASM project UUID"),
    environment_type: str = Query(None, description="Filter by env type"),
    active_only: bool = Query(True),
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    instances = service.list_instances(
        project_id=project_id,
        environment_type=environment_type,
        active_only=active_only,
    )
    items = [_instance_to_response(i, service) for i in instances]
    return FusionInstanceListResponse(items=items, total=len(items))


@router.get(
    "/instances/{instance_id}",
    response_model=FusionInstanceResponse,
    summary="Get Fusion instance detail",
)
def get_instance(
    instance_id: str,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    instance = service.get_instance(instance_id)
    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Fusion instance not found: {instance_id}",
        )
    return _instance_to_response(instance, service)


@router.patch(
    "/instances/{instance_id}",
    response_model=FusionInstanceResponse,
    summary="Update a Fusion instance",
)
def update_instance(
    instance_id: str,
    data: FusionInstanceUpdate,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    updates = data.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields to update",
        )
    try:
        instance = service.update_instance(instance_id, **updates)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if not instance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Fusion instance not found: {instance_id}",
        )
    return _instance_to_response(instance, service)


@router.delete(
    "/instances/{instance_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate a Fusion instance",
)
def deactivate_instance(
    instance_id: str,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    if not service.deactivate_instance(instance_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Fusion instance not found: {instance_id}",
        )


# ============================================================================
# Snapshot endpoints
# ============================================================================

@router.post(
    "/snapshots",
    response_model=RefSnapshotResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new snapshot",
)
def create_snapshot(
    data: RefSnapshotCreate,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    try:
        snapshot = service.create_snapshot(
            instance_id=data.instance_id,
            snapshot_label=data.snapshot_label,
            snapshot_type=data.snapshot_type,
            extracted_by=data.extracted_by or getattr(current_user, "email", None),
        )
        return _snapshot_to_response(snapshot)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get(
    "/snapshots",
    response_model=RefSnapshotListResponse,
    summary="List snapshots for an instance",
)
def list_snapshots(
    instance_id: str = Query(..., description="Fusion instance UUID"),
    status_filter: str = Query(None, alias="status", description="Filter by status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    items, total = service.list_snapshots(
        instance_id=instance_id,
        status=status_filter,
        skip=skip,
        limit=limit,
    )
    return RefSnapshotListResponse(
        items=[_snapshot_to_response(s) for s in items],
        total=total,
    )


@router.get(
    "/snapshots/{snapshot_id}",
    response_model=RefSnapshotResponse,
    summary="Get snapshot with object list",
)
def get_snapshot(
    snapshot_id: str,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    snapshot = service.get_snapshot(snapshot_id)
    if not snapshot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Snapshot not found: {snapshot_id}",
        )
    return _snapshot_to_response(snapshot)


@router.delete(
    "/snapshots/{snapshot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a snapshot (only FAILED/PENDING)",
)
def delete_snapshot(
    snapshot_id: str,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    try:
        if not service.delete_snapshot(snapshot_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Snapshot not found: {snapshot_id}",
            )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ============================================================================
# Snapshot Object endpoints
# ============================================================================

@router.get(
    "/snapshots/{snapshot_id}/objects",
    response_model=list[RefSnapshotObjectResponse],
    summary="List objects in a snapshot",
)
def list_snapshot_objects(
    snapshot_id: str,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    return [
        _object_to_response(o)
        for o in service.list_snapshot_objects(snapshot_id)
    ]


@router.post(
    "/snapshots/{snapshot_id}/objects",
    response_model=RefSnapshotObjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new object in a snapshot",
)
def register_snapshot_object(
    snapshot_id: str,
    data: RefSnapshotObjectCreate,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    try:
        obj = service.register_object(
            snapshot_id=snapshot_id,
            object_name=data.object_name,
            object_category=data.object_category,
            dfminer_query_id=data.dfminer_query_id,
        )
        return _object_to_response(obj)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch(
    "/snapshots/{snapshot_id}/objects/{object_id}",
    response_model=RefSnapshotObjectResponse,
    summary="Update object extraction status",
)
def update_snapshot_object(
    snapshot_id: str,
    object_id: str,
    data: RefSnapshotObjectUpdate,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    try:
        obj = service.update_object_status(
            object_id=object_id,
            status=data.status,
            record_count=data.record_count,
            error_message=data.error_message,
            bip_sql_hash=data.bip_sql_hash,
            target_table=data.target_table,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if not obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Snapshot object not found: {object_id}",
        )
    return _object_to_response(obj)


# ============================================================================
# Project summary endpoint
# ============================================================================

@router.get(
    "/project/{project_id}/summary",
    response_model=ProjectInstancesSummaryResponse,
    summary="All instances + latest snapshots for a project",
)
def get_project_summary(
    project_id: str,
    service: FusionSnapshotService = Depends(_get_service),
    current_user=Depends(get_current_user),
):
    summaries = service.get_project_instances(project_id)
    return ProjectInstancesSummaryResponse(
        project_id=project_id,
        instances=[InstanceSummary(**s) for s in summaries],
        total=len(summaries),
    )


# ============================================================================
# Extraction endpoints (Phase 7)
# ============================================================================

@router.post(
    "/snapshots/{snapshot_id}/extract",
    response_model=SnapshotExtractionResponse,
    summary="Trigger Fusion reference data extraction",
)
def trigger_extraction(
    snapshot_id: str,
    data: SnapshotExtractionRequest,
    clientdata_db: Session = Depends(get_client_data_session),
    platform_db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Launch async extraction for a snapshot.
    Reads templates from Platform DB, calls DFMiner to execute BIP SQL,
    maps columns, and inserts into ref_fusion_* tables.
    """
    snapshot_svc = FusionSnapshotService(clientdata_db)
    template_svc = FusionExtractionTemplateService(platform_db)

    # Validate snapshot exists and is PENDING
    snapshot = snapshot_svc.get_snapshot(snapshot_id)
    if not snapshot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Snapshot not found: {snapshot_id}",
        )

    if snapshot.status not in ("PENDING", "FAILED"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Snapshot status is {snapshot.status}; must be PENDING or FAILED to extract",
        )

    # Validate instance has DFMiner connection
    instance = snapshot_svc.get_instance(str(snapshot.instance_id))
    if not instance or not instance.dfminer_connection_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fusion instance has no DFMiner connection configured",
        )

    # Count templates for total_objects
    templates = template_svc.list_templates(
        active_only=True,
        bip_service=instance.bip_service,
    )
    if data.object_names:
        name_set = set(data.object_names)
        templates = [t for t in templates if t.object_name in name_set]

    if not templates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active templates found for extraction",
        )

    # Dispatch Celery task
    from src.workers.tasks.snapshot_extraction_task import extract_fusion_snapshot_task

    task = extract_fusion_snapshot_task.delay(
        snapshot_id=snapshot_id,
        object_names=data.object_names,
        dfminer_base_url=data.dfminer_base_url,
        extracted_by=getattr(current_user, "email", None) or str(getattr(current_user, "id", "")),
    )

    # Store celery_task_id in snapshot metadata
    metadata = snapshot.metadata_ or {}
    metadata["celery_task_id"] = task.id
    snapshot.metadata_ = metadata
    clientdata_db.commit()

    return SnapshotExtractionResponse(
        snapshot_id=snapshot_id,
        celery_task_id=task.id,
        status="RUNNING",
        total_objects=len(templates),
        message=f"Extraction started for {len(templates)} objects",
    )


@router.get(
    "/snapshots/{snapshot_id}/extract/status",
    response_model=SnapshotExtractionProgress,
    summary="Poll extraction progress",
)
def get_extraction_status(
    snapshot_id: str,
    clientdata_db: Session = Depends(get_client_data_session),
    current_user=Depends(get_current_user),
):
    """Get extraction progress by polling Celery task state."""
    snapshot_svc = FusionSnapshotService(clientdata_db)
    snapshot = snapshot_svc.get_snapshot(snapshot_id)
    if not snapshot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Snapshot not found: {snapshot_id}",
        )

    # Get Celery task ID from metadata
    metadata = snapshot.metadata_ or {}
    celery_task_id = metadata.get("celery_task_id")
    if not celery_task_id:
        return SnapshotExtractionProgress(
            snapshot_id=snapshot_id,
            celery_task_id="",
            status=snapshot.status,
            step="No extraction task found",
            progress=0 if snapshot.status == "PENDING" else 100,
            objects_completed=snapshot.object_count or 0,
            total_objects=snapshot.object_count or 0,
            rows_extracted=snapshot.total_rows or 0,
            elapsed_secs=0,
        )

    # Query Celery
    from celery.result import AsyncResult
    from src.workers.celery_app import celery_app

    result = AsyncResult(celery_task_id, app=celery_app)

    if result.state == "PROGRESS":
        meta = result.info or {}
        return SnapshotExtractionProgress(
            snapshot_id=snapshot_id,
            celery_task_id=celery_task_id,
            status="RUNNING",
            step=meta.get("step", ""),
            progress=meta.get("progress", 0),
            objects_completed=meta.get("objects_completed", 0),
            total_objects=meta.get("total_objects", 0),
            current_object=meta.get("current_object"),
            current_category=meta.get("current_category"),
            rows_extracted=meta.get("rows_extracted", 0),
            elapsed_secs=meta.get("elapsed_secs", 0),
        )
    elif result.state == "SUCCESS":
        info = result.result or {}
        return SnapshotExtractionProgress(
            snapshot_id=snapshot_id,
            celery_task_id=celery_task_id,
            status=snapshot.status,
            step="Extraction complete",
            progress=100,
            objects_completed=info.get("total_objects", 0),
            total_objects=info.get("total_objects", 0),
            rows_extracted=info.get("rows_extracted", 0),
            elapsed_secs=info.get("elapsed_secs", 0),
        )
    elif result.state == "FAILURE":
        return SnapshotExtractionProgress(
            snapshot_id=snapshot_id,
            celery_task_id=celery_task_id,
            status="FAILED",
            step=f"Task failed: {str(result.result)[:200]}",
            progress=0,
            objects_completed=0,
            total_objects=0,
            rows_extracted=0,
            elapsed_secs=0,
        )
    else:
        return SnapshotExtractionProgress(
            snapshot_id=snapshot_id,
            celery_task_id=celery_task_id,
            status=result.state,
            step=f"Task state: {result.state}",
            progress=0,
            objects_completed=0,
            total_objects=0,
            rows_extracted=0,
            elapsed_secs=0,
        )


@router.post(
    "/snapshots/{snapshot_id}/extract/cancel",
    summary="Cancel running extraction",
)
def cancel_extraction(
    snapshot_id: str,
    clientdata_db: Session = Depends(get_client_data_session),
    current_user=Depends(get_current_user),
):
    """Revoke the Celery task and mark snapshot as FAILED."""
    snapshot_svc = FusionSnapshotService(clientdata_db)
    snapshot = snapshot_svc.get_snapshot(snapshot_id)
    if not snapshot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Snapshot not found: {snapshot_id}",
        )

    metadata = snapshot.metadata_ or {}
    celery_task_id = metadata.get("celery_task_id")
    if celery_task_id:
        from src.workers.celery_app import celery_app
        celery_app.control.revoke(celery_task_id, terminate=True)

    snapshot_svc.update_snapshot_status(
        snapshot_id, "FAILED",
        error_message="Cancelled by user",
    )
    clientdata_db.commit()

    return {"snapshot_id": snapshot_id, "status": "CANCELLED", "message": "Extraction cancelled"}


# ============================================================================
# Snapshot Diff endpoints (Phase 7)
# ============================================================================

@router.post(
    "/snapshots/diff",
    response_model=SnapshotDiffResponse,
    summary="Compare two snapshots (object-level summary)",
)
def diff_snapshots(
    data: SnapshotDiffRequest,
    clientdata_db: Session = Depends(get_client_data_session),
    platform_db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Object-level diff between two snapshots of the same Fusion instance."""
    try:
        diff_svc = SnapshotDiffService(platform_db, clientdata_db)
        result = diff_svc.diff_snapshots(
            base_snapshot_id=data.base_snapshot_id,
            compare_snapshot_id=data.compare_snapshot_id,
        )
        return SnapshotDiffResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post(
    "/snapshots/diff/records",
    response_model=ObjectRecordDiffResponse,
    summary="Record-level diff for a specific object",
)
def diff_records(
    data: ObjectRecordDiffRequest,
    clientdata_db: Session = Depends(get_client_data_session),
    platform_db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Compare individual records between two snapshots for one object type."""
    try:
        diff_svc = SnapshotDiffService(platform_db, clientdata_db)
        result = diff_svc.diff_records(
            base_snapshot_id=data.base_snapshot_id,
            compare_snapshot_id=data.compare_snapshot_id,
            object_name=data.object_name,
        )
        return ObjectRecordDiffResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ============================================================================
# Response helpers
# ============================================================================

def _instance_to_response(
    instance: object,
    service: FusionSnapshotService,
) -> FusionInstanceResponse:
    """Convert FusionInstance model to response schema."""
    from sqlalchemy import func
    from src.models.ref_fusion_models import RefSnapshot

    snapshot_count = (
        service.db.query(func.count(RefSnapshot.id))
        .filter(RefSnapshot.instance_id == instance.id)
        .scalar()
        or 0
    )
    return FusionInstanceResponse(
        id=str(instance.id),
        project_id=str(instance.project_id),
        instance_name=instance.instance_name,
        instance_code=instance.instance_code,
        environment_type=instance.environment_type,
        pod_url=instance.pod_url,
        fusion_release=instance.fusion_release,
        bip_service=instance.bip_service,
        dfminer_connection_id=str(instance.dfminer_connection_id) if instance.dfminer_connection_id else None,
        description=instance.description,
        is_active=instance.is_active,
        created_by=instance.created_by,
        created_at=instance.created_at,
        updated_at=instance.updated_at,
        snapshot_count=snapshot_count,
    )


def _snapshot_to_response(snapshot: object) -> RefSnapshotResponse:
    """Convert RefSnapshot model to response schema."""
    objects = []
    if hasattr(snapshot, "objects") and snapshot.objects:
        objects = [_object_to_response(o) for o in snapshot.objects]

    return RefSnapshotResponse(
        id=str(snapshot.id),
        instance_id=str(snapshot.instance_id),
        snapshot_label=snapshot.snapshot_label,
        snapshot_type=snapshot.snapshot_type,
        status=snapshot.status,
        extracted_at=snapshot.extracted_at,
        completed_at=snapshot.completed_at,
        extracted_by=snapshot.extracted_by,
        object_count=snapshot.object_count,
        total_rows=snapshot.total_rows,
        checksum=snapshot.checksum,
        error_message=snapshot.error_message,
        metadata_=snapshot.metadata_,
        created_at=snapshot.created_at,
        updated_at=snapshot.updated_at,
        objects=objects,
    )


def _object_to_response(obj: object) -> RefSnapshotObjectResponse:
    """Convert RefSnapshotObject model to response schema."""
    return RefSnapshotObjectResponse(
        id=str(obj.id),
        snapshot_id=str(obj.snapshot_id),
        object_name=obj.object_name,
        object_category=obj.object_category,
        record_count=obj.record_count,
        status=obj.status,
        started_at=obj.started_at,
        completed_at=obj.completed_at,
        error_message=obj.error_message,
        dfminer_query_id=str(obj.dfminer_query_id) if obj.dfminer_query_id else None,
        bip_sql_hash=obj.bip_sql_hash,
        target_table=obj.target_table,
        created_at=obj.created_at,
        updated_at=obj.updated_at,
    )
