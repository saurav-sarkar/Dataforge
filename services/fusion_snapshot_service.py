"""
FusionSnapshotService — Client Data DB service for Fusion instance & snapshot management.

Phase 2 of Reference Data Framework.
Manages Fusion Cloud instances, point-in-time snapshots, and per-object extraction tracking.
"""

import hashlib
import json
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

import structlog
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.ref_fusion_models import (
    FusionInstance,
    RefSnapshot,
    RefSnapshotObject,
)

logger = structlog.get_logger(__name__)

# Valid enum values
VALID_ENV_TYPES = {"DEV", "SIT", "UAT", "PROD", "SANDBOX"}
VALID_SNAPSHOT_TYPES = {"FULL", "INCREMENTAL", "SELECTIVE"}
VALID_SNAPSHOT_STATUSES = {"PENDING", "RUNNING", "SUCCESS", "PARTIAL", "FAILED"}
VALID_OBJECT_STATUSES = {"PENDING", "RUNNING", "SUCCESS", "FAILED", "SKIPPED"}
VALID_OBJECT_CATEGORIES = {
    "ENTERPRISE_STRUCTURE", "FINANCIALS", "HCM", "INVENTORY",
    "LOOKUP", "VALUE_SET", "HIERARCHY",
}


class FusionSnapshotService:
    """Service for managing Fusion instances and snapshots in Client Data DB."""

    def __init__(self, clientdata_db: Session):
        self.db = clientdata_db

    # ── Fusion Instance CRUD ─────────────────────────────────────────────

    def create_instance(
        self,
        project_id: str,
        instance_name: str,
        instance_code: str,
        environment_type: str = "DEV",
        pod_url: Optional[str] = None,
        fusion_release: Optional[str] = None,
        bip_service: Optional[str] = None,
        dfminer_connection_id: Optional[str] = None,
        description: Optional[str] = None,
        created_by: Optional[str] = None,
    ) -> FusionInstance:
        """Create a new Fusion Cloud instance."""
        env = environment_type.upper()
        if env not in VALID_ENV_TYPES:
            raise ValueError(f"Invalid environment_type: {env}. Must be one of {VALID_ENV_TYPES}")

        instance = FusionInstance(
            project_id=UUID(project_id),
            instance_name=instance_name,
            instance_code=instance_code,
            environment_type=env,
            pod_url=pod_url,
            fusion_release=fusion_release,
            bip_service=bip_service.upper() if bip_service else None,
            dfminer_connection_id=UUID(dfminer_connection_id) if dfminer_connection_id else None,
            description=description,
            created_by=created_by,
        )
        self.db.add(instance)
        self.db.flush()

        logger.info(
            "fusion_instance_created",
            instance_id=str(instance.id),
            instance_code=instance_code,
            project_id=project_id,
            environment_type=env,
        )
        return instance

    def get_instance(self, instance_id: str) -> Optional[FusionInstance]:
        """Get instance by ID."""
        return (
            self.db.query(FusionInstance)
            .filter(FusionInstance.id == UUID(instance_id))
            .first()
        )

    def list_instances(
        self,
        project_id: str,
        environment_type: Optional[str] = None,
        active_only: bool = True,
    ) -> list[FusionInstance]:
        """List instances for a project."""
        q = self.db.query(FusionInstance).filter(
            FusionInstance.project_id == UUID(project_id),
        )
        if active_only:
            q = q.filter(FusionInstance.is_active == True)
        if environment_type:
            q = q.filter(FusionInstance.environment_type == environment_type.upper())
        return q.order_by(FusionInstance.instance_code).all()

    def update_instance(
        self,
        instance_id: str,
        **kwargs: Any,
    ) -> Optional[FusionInstance]:
        """Update instance fields."""
        instance = self.get_instance(instance_id)
        if not instance:
            return None

        for key, val in kwargs.items():
            if val is None:
                continue
            if key == "environment_type":
                val = val.upper()
                if val not in VALID_ENV_TYPES:
                    raise ValueError(f"Invalid environment_type: {val}")
            if key == "bip_service" and val:
                val = val.upper()
            if key == "dfminer_connection_id" and val:
                val = UUID(val)
            if key == "project_id" and val:
                val = UUID(val)
            if hasattr(instance, key):
                setattr(instance, key, val)

        instance.updated_at = datetime.utcnow()
        self.db.flush()

        logger.info("fusion_instance_updated", instance_id=instance_id)
        return instance

    def deactivate_instance(self, instance_id: str) -> bool:
        """Soft-deactivate an instance."""
        instance = self.get_instance(instance_id)
        if not instance:
            return False
        instance.is_active = False
        instance.updated_at = datetime.utcnow()
        self.db.flush()
        logger.info("fusion_instance_deactivated", instance_id=instance_id)
        return True

    # ── Snapshot Operations ──────────────────────────────────────────────

    def create_snapshot(
        self,
        instance_id: str,
        snapshot_label: str,
        snapshot_type: str = "FULL",
        extracted_by: Optional[str] = None,
    ) -> RefSnapshot:
        """Create a new snapshot (status=PENDING)."""
        stype = snapshot_type.upper()
        if stype not in VALID_SNAPSHOT_TYPES:
            raise ValueError(f"Invalid snapshot_type: {stype}. Must be one of {VALID_SNAPSHOT_TYPES}")

        # Verify instance exists
        instance = self.get_instance(instance_id)
        if not instance:
            raise ValueError(f"Fusion instance not found: {instance_id}")

        snapshot = RefSnapshot(
            instance_id=UUID(instance_id),
            snapshot_label=snapshot_label,
            snapshot_type=stype,
            status="PENDING",
            extracted_by=extracted_by,
        )
        self.db.add(snapshot)
        self.db.flush()

        logger.info(
            "ref_snapshot_created",
            snapshot_id=str(snapshot.id),
            instance_id=instance_id,
            snapshot_label=snapshot_label,
            snapshot_type=stype,
        )
        return snapshot

    def get_snapshot(self, snapshot_id: str) -> Optional[RefSnapshot]:
        """Get snapshot by ID (objects loaded via selectin)."""
        return (
            self.db.query(RefSnapshot)
            .filter(RefSnapshot.id == UUID(snapshot_id))
            .first()
        )

    def list_snapshots(
        self,
        instance_id: str,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[RefSnapshot], int]:
        """List snapshots for an instance."""
        q = self.db.query(RefSnapshot).filter(
            RefSnapshot.instance_id == UUID(instance_id),
        )
        if status:
            q = q.filter(RefSnapshot.status == status.upper())

        total = q.count()
        items = (
            q.order_by(RefSnapshot.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return items, total

    def update_snapshot_status(
        self,
        snapshot_id: str,
        status: str,
        error_message: Optional[str] = None,
    ) -> Optional[RefSnapshot]:
        """Update snapshot status."""
        s = status.upper()
        if s not in VALID_SNAPSHOT_STATUSES:
            raise ValueError(f"Invalid status: {s}")

        snapshot = self.get_snapshot(snapshot_id)
        if not snapshot:
            return None

        snapshot.status = s
        if error_message:
            snapshot.error_message = error_message
        if s == "RUNNING":
            snapshot.extracted_at = datetime.utcnow()
        if s in ("SUCCESS", "PARTIAL", "FAILED"):
            snapshot.completed_at = datetime.utcnow()

        snapshot.updated_at = datetime.utcnow()
        self.db.flush()

        logger.info("ref_snapshot_status_updated", snapshot_id=snapshot_id, status=s)
        return snapshot

    def complete_snapshot(self, snapshot_id: str) -> Optional[RefSnapshot]:
        """Finalize snapshot — compute object_count, total_rows, checksum."""
        snapshot = self.get_snapshot(snapshot_id)
        if not snapshot:
            return None

        # Aggregate from objects
        obj_count = (
            self.db.query(func.count(RefSnapshotObject.id))
            .filter(RefSnapshotObject.snapshot_id == UUID(snapshot_id))
            .scalar()
            or 0
        )
        total_rows = (
            self.db.query(func.coalesce(func.sum(RefSnapshotObject.record_count), 0))
            .filter(
                RefSnapshotObject.snapshot_id == UUID(snapshot_id),
                RefSnapshotObject.status == "SUCCESS",
            )
            .scalar()
            or 0
        )

        # Compute content checksum from object names + record counts
        obj_data = (
            self.db.query(
                RefSnapshotObject.object_name,
                RefSnapshotObject.record_count,
            )
            .filter(RefSnapshotObject.snapshot_id == UUID(snapshot_id))
            .order_by(RefSnapshotObject.object_name)
            .all()
        )
        hash_input = json.dumps(
            [{"name": o.object_name, "count": o.record_count} for o in obj_data],
            sort_keys=True,
        )
        checksum = hashlib.sha256(hash_input.encode()).hexdigest()

        # Determine status based on object statuses
        failed_count = (
            self.db.query(func.count(RefSnapshotObject.id))
            .filter(
                RefSnapshotObject.snapshot_id == UUID(snapshot_id),
                RefSnapshotObject.status == "FAILED",
            )
            .scalar()
            or 0
        )
        success_count = (
            self.db.query(func.count(RefSnapshotObject.id))
            .filter(
                RefSnapshotObject.snapshot_id == UUID(snapshot_id),
                RefSnapshotObject.status == "SUCCESS",
            )
            .scalar()
            or 0
        )

        if failed_count == 0 and success_count > 0:
            final_status = "SUCCESS"
        elif failed_count > 0 and success_count > 0:
            final_status = "PARTIAL"
        elif failed_count > 0 and success_count == 0:
            final_status = "FAILED"
        else:
            final_status = "PENDING"

        snapshot.object_count = obj_count
        snapshot.total_rows = total_rows
        snapshot.checksum = checksum
        snapshot.status = final_status
        snapshot.completed_at = datetime.utcnow()
        snapshot.updated_at = datetime.utcnow()
        self.db.flush()

        logger.info(
            "ref_snapshot_completed",
            snapshot_id=snapshot_id,
            status=final_status,
            object_count=obj_count,
            total_rows=total_rows,
        )
        return snapshot

    def delete_snapshot(self, snapshot_id: str) -> bool:
        """Delete a snapshot (only FAILED or PENDING)."""
        snapshot = self.get_snapshot(snapshot_id)
        if not snapshot:
            return False
        if snapshot.status not in ("FAILED", "PENDING"):
            raise ValueError(
                f"Cannot delete snapshot with status {snapshot.status}. "
                "Only FAILED or PENDING snapshots can be deleted."
            )
        self.db.delete(snapshot)
        self.db.flush()
        logger.info("ref_snapshot_deleted", snapshot_id=snapshot_id)
        return True

    # ── Object Registry ──────────────────────────────────────────────────

    def register_object(
        self,
        snapshot_id: str,
        object_name: str,
        object_category: Optional[str] = None,
        dfminer_query_id: Optional[str] = None,
    ) -> RefSnapshotObject:
        """Register a new object in a snapshot."""
        # Verify snapshot exists
        snapshot = self.get_snapshot(snapshot_id)
        if not snapshot:
            raise ValueError(f"Snapshot not found: {snapshot_id}")

        obj = RefSnapshotObject(
            snapshot_id=UUID(snapshot_id),
            object_name=object_name,
            object_category=object_category.upper() if object_category else None,
            dfminer_query_id=UUID(dfminer_query_id) if dfminer_query_id else None,
            status="PENDING",
        )
        self.db.add(obj)
        self.db.flush()

        logger.info(
            "ref_snapshot_object_registered",
            snapshot_id=snapshot_id,
            object_name=object_name,
            category=object_category,
        )
        return obj

    def update_object_status(
        self,
        object_id: str,
        status: str,
        record_count: Optional[int] = None,
        error_message: Optional[str] = None,
        bip_sql_hash: Optional[str] = None,
        target_table: Optional[str] = None,
    ) -> Optional[RefSnapshotObject]:
        """Update object extraction status."""
        s = status.upper()
        if s not in VALID_OBJECT_STATUSES:
            raise ValueError(f"Invalid status: {s}")

        obj = (
            self.db.query(RefSnapshotObject)
            .filter(RefSnapshotObject.id == UUID(object_id))
            .first()
        )
        if not obj:
            return None

        obj.status = s
        if record_count is not None:
            obj.record_count = record_count
        if error_message is not None:
            obj.error_message = error_message
        if bip_sql_hash is not None:
            obj.bip_sql_hash = bip_sql_hash
        if target_table is not None:
            obj.target_table = target_table

        if s == "RUNNING":
            obj.started_at = datetime.utcnow()
        if s in ("SUCCESS", "FAILED", "SKIPPED"):
            obj.completed_at = datetime.utcnow()

        obj.updated_at = datetime.utcnow()
        self.db.flush()

        logger.info(
            "ref_snapshot_object_updated",
            object_id=object_id,
            status=s,
            record_count=record_count,
        )
        return obj

    def list_snapshot_objects(self, snapshot_id: str) -> list[RefSnapshotObject]:
        """List all objects in a snapshot."""
        return (
            self.db.query(RefSnapshotObject)
            .filter(RefSnapshotObject.snapshot_id == UUID(snapshot_id))
            .order_by(RefSnapshotObject.object_category, RefSnapshotObject.object_name)
            .all()
        )

    # ── Summary ──────────────────────────────────────────────────────────

    def get_instance_summary(self, instance_id: str) -> dict[str, Any]:
        """Get instance with snapshot count and latest snapshot info."""
        instance = self.get_instance(instance_id)
        if not instance:
            return {}

        snapshot_count = (
            self.db.query(func.count(RefSnapshot.id))
            .filter(RefSnapshot.instance_id == UUID(instance_id))
            .scalar()
            or 0
        )

        latest_snapshot = (
            self.db.query(RefSnapshot)
            .filter(RefSnapshot.instance_id == UUID(instance_id))
            .order_by(RefSnapshot.created_at.desc())
            .first()
        )

        total_objects = 0
        latest_label = None
        latest_status = None
        latest_date = None
        if latest_snapshot:
            latest_label = latest_snapshot.snapshot_label
            latest_status = latest_snapshot.status
            latest_date = latest_snapshot.created_at
            total_objects = latest_snapshot.object_count

        return {
            "id": str(instance.id),
            "instance_name": instance.instance_name,
            "instance_code": instance.instance_code,
            "environment_type": instance.environment_type,
            "is_active": instance.is_active,
            "snapshot_count": snapshot_count,
            "latest_snapshot_label": latest_label,
            "latest_snapshot_status": latest_status,
            "latest_snapshot_date": latest_date,
            "total_objects": total_objects,
        }

    def get_project_instances(self, project_id: str) -> list[dict[str, Any]]:
        """All instances for a project with latest snapshot info."""
        instances = self.list_instances(project_id, active_only=False)
        result = []
        for inst in instances:
            summary = self.get_instance_summary(str(inst.id))
            if summary:
                result.append(summary)
        return result
