"""
Dataset Version Service
Business logic for dataset version management including version lifecycle and locking.
"""

from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from src.models.dataset_models import Dataset, DatasetVersion
from src.models.platform_models import Batch, VersionStatus
from src.models.dataset_models import File
from schemas.dataset_version import DatasetVersionCreate, DatasetVersionUpdate, VersionLockRequest, VersionStatusUpdate


class DatasetVersionService:
    """Service for managing dataset versions."""
    
    @staticmethod
    def create_version(
        db: Session,
        version: DatasetVersionCreate,
        user_id: str
    ) -> DatasetVersion:
        """
        Create a new dataset version.
        
        Args:
            db: Database session
            version: Version creation data
            user_id: ID of user creating the version
            
        Returns:
            Created dataset version
            
        Raises:
            HTTPException: If dataset not found or foreign keys invalid
        """
        # Validate dataset exists
        dataset = db.query(Dataset).filter(Dataset.id == version.dataset_id).first()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset with ID '{version.dataset_id}' not found"
            )
        
        # Validate batch if provided
        if version.batch_id:
            batch = db.query(Batch).filter(Batch.id == version.batch_id).first()
            if not batch:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Batch with ID '{version.batch_id}' not found"
                )
            # Ensure batch belongs to same project as dataset
            if batch.project_id != dataset.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Batch does not belong to dataset's project"
                )
        
        # Validate file if provided
        if version.file_id:
            file = db.query(File).filter(File.id == version.file_id).first()
            if not file:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"File with ID '{version.file_id}' not found"
                )
            # If batch specified, ensure file belongs to that batch
            if version.batch_id and file.batch_id != version.batch_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File does not belong to specified batch"
                )
        
        # Validate parent version if provided
        if version.parent_version_id:
            parent = db.query(DatasetVersion).filter(
                DatasetVersion.id == version.parent_version_id
            ).first()
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent version with ID '{version.parent_version_id}' not found"
                )
            # Ensure parent belongs to same dataset
            if parent.dataset_id != version.dataset_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Parent version does not belong to the same dataset"
                )
        
        # Auto-increment version number
        max_version = db.query(func.max(DatasetVersion.version_number)).filter(
            DatasetVersion.dataset_id == version.dataset_id
        ).scalar() or 0
        
        new_version_number = max_version + 1
        
        # Create version
        db_version = DatasetVersion(
            **version.model_dump(exclude_unset=True, exclude={'version_number'}),
            version_number=new_version_number,
            created_by=user_id,
            updated_by=user_id
        )
        
        db.add(db_version)
        db.commit()
        db.refresh(db_version)
        
        # Update dataset's current_version_number
        dataset.current_version_number = new_version_number
        db.commit()
        
        return db_version
    
    @staticmethod
    def get_version(db: Session, version_id: str) -> Optional[DatasetVersion]:
        """
        Get dataset version by ID.
        
        Args:
            db: Database session
            version_id: Version ID
            
        Returns:
            DatasetVersion or None if not found
        """
        return db.query(DatasetVersion).filter(DatasetVersion.id == version_id).first()
    
    @staticmethod
    def get_version_or_404(db: Session, version_id: str) -> DatasetVersion:
        """
        Get dataset version by ID or raise 404.
        
        Args:
            db: Database session
            version_id: Version ID
            
        Returns:
            DatasetVersion
            
        Raises:
            HTTPException: 404 if version not found
        """
        version = DatasetVersionService.get_version(db, version_id)
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset version with ID '{version_id}' not found"
            )
        return version
    
    @staticmethod
    def list_versions(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        dataset_id: Optional[str] = None,
        batch_id: Optional[str] = None,
        file_id: Optional[str] = None,
        status: Optional[VersionStatus] = None,
        project_id: Optional[str] = None
    ) -> tuple[List[DatasetVersion], int]:
        """
        List dataset versions with optional filtering.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            dataset_id: Filter by dataset ID
            batch_id: Filter by batch ID
            file_id: Filter by file ID
            status: Filter by version status
            project_id: Filter by project ID (via dataset)
            
        Returns:
            Tuple of (versions list, total count)
        """
        query = db.query(DatasetVersion)
        
        # Apply filters
        if dataset_id:
            query = query.filter(DatasetVersion.dataset_id == dataset_id)
        
        if batch_id:
            query = query.filter(DatasetVersion.batch_id == batch_id)
        
        if file_id:
            query = query.filter(DatasetVersion.file_id == file_id)
        
        if status:
            query = query.filter(DatasetVersion.status == status)
        
        if project_id:
            # Join with Dataset to filter by project
            query = query.join(Dataset).filter(Dataset.project_id == project_id)
        
        # Get total count
        total = query.count()
        
        # Get paginated results ordered by version_number descending (newest first)
        versions = query.order_by(DatasetVersion.version_number.desc()).offset(skip).limit(limit).all()
        
        return versions, total
    
    @staticmethod
    def get_dataset_versions(
        db: Session,
        dataset_id: str,
        skip: int = 0,
        limit: int = 100,
        status: Optional[VersionStatus] = None
    ) -> tuple[List[DatasetVersion], int]:
        """
        Get all versions for a specific dataset.
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            skip: Number of records to skip
            limit: Maximum number of records to return
            status: Optional status filter
            
        Returns:
            Tuple of (versions list, total count)
        """
        # Verify dataset exists
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset with ID '{dataset_id}' not found"
            )
        
        return DatasetVersionService.list_versions(
            db, skip=skip, limit=limit, dataset_id=dataset_id, status=status
        )
    
    @staticmethod
    def update_version(
        db: Session,
        version_id: str,
        version_update: DatasetVersionUpdate,
        user_id: str
    ) -> DatasetVersion:
        """
        Update an existing dataset version.
        
        Args:
            db: Database session
            version_id: Version ID
            version_update: Update data
            user_id: ID of user updating the version
            
        Returns:
            Updated dataset version
            
        Raises:
            HTTPException: 404 if version not found, 400 if version is locked
        """
        version = DatasetVersionService.get_version_or_404(db, version_id)
        
        # Cannot update locked or archived versions
        if version.status in [VersionStatus.LOCKED, VersionStatus.ARCHIVED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot update version with status '{version.status.value}'. Only DRAFT and READY versions can be updated."
            )
        
        # Update fields
        update_data = version_update.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in update_data.items():
            setattr(version, field, value)
        
        version.updated_by = user_id
        
        db.commit()
        db.refresh(version)
        
        return version
    
    @staticmethod
    def update_version_status(
        db: Session,
        version_id: str,
        status_update: VersionStatusUpdate,
        user_id: str
    ) -> DatasetVersion:
        """
        Update version status.
        
        Args:
            db: Database session
            version_id: Version ID
            status_update: Status update data
            user_id: ID of user updating the status
            
        Returns:
            Updated dataset version
            
        Raises:
            HTTPException: If invalid status transition
        """
        version = DatasetVersionService.get_version_or_404(db, version_id)
        
        old_status = version.status
        new_status = status_update.status
        
        # Validate status transitions
        valid_transitions = {
            VersionStatus.DRAFT: [VersionStatus.READY, VersionStatus.ARCHIVED],
            VersionStatus.READY: [VersionStatus.LOCKED, VersionStatus.DRAFT, VersionStatus.ARCHIVED],
            VersionStatus.LOCKED: [VersionStatus.ARCHIVED],
            VersionStatus.ARCHIVED: []  # Cannot transition from ARCHIVED
        }
        
        if new_status not in valid_transitions.get(old_status, []):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status transition: {old_status.value} → {new_status.value}"
            )
        
        # Update status
        version.status = new_status
        
        # Handle LOCKED status
        if new_status == VersionStatus.LOCKED and old_status != VersionStatus.LOCKED:
            version.locked_at = datetime.now(timezone.utc)
            version.locked_by = user_id
        
        # Add notes if provided
        if status_update.notes:
            current_notes = version.notes or ""
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            version.notes = f"{current_notes}\n[{timestamp}] Status changed to {new_status.value}: {status_update.notes}".strip()
        
        version.updated_by = user_id
        
        db.commit()
        db.refresh(version)
        
        return version
    
    @staticmethod
    def lock_version(
        db: Session,
        version_id: str,
        lock_request: VersionLockRequest,
        user_id: str
    ) -> DatasetVersion:
        """
        Lock a version (READY → LOCKED).
        
        Args:
            db: Database session
            version_id: Version ID
            lock_request: Lock request data
            user_id: ID of user locking the version
            
        Returns:
            Locked dataset version
            
        Raises:
            HTTPException: If version is not READY
        """
        version = DatasetVersionService.get_version_or_404(db, version_id)
        
        if version.status != VersionStatus.READY:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Can only lock READY versions. Current status: {version.status.value}"
            )
        
        # Lock the version
        version.status = VersionStatus.LOCKED
        version.locked_at = datetime.now(timezone.utc)
        version.locked_by = user_id
        
        # Add lock notes
        if lock_request.notes:
            current_notes = version.notes or ""
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            version.notes = f"{current_notes}\n[{timestamp}] Version locked: {lock_request.notes}".strip()
        
        version.updated_by = user_id
        
        db.commit()
        db.refresh(version)
        
        # Update dataset's ready_version_id if this is the ready version
        dataset = version.dataset
        if dataset.ready_version_id == version_id:
            dataset.ready_version_id = None
            db.commit()
        
        return version
    
    @staticmethod
    def archive_version(
        db: Session,
        version_id: str,
        user_id: str,
        notes: Optional[str] = None
    ) -> DatasetVersion:
        """
        Archive a version.
        
        Args:
            db: Database session
            version_id: Version ID
            user_id: ID of user archiving the version
            notes: Optional notes about archiving
            
        Returns:
            Archived dataset version
        """
        version = DatasetVersionService.get_version_or_404(db, version_id)
        
        # Archive the version
        version.status = VersionStatus.ARCHIVED
        
        # Add archive notes
        if notes:
            current_notes = version.notes or ""
            timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            version.notes = f"{current_notes}\n[{timestamp}] Version archived: {notes}".strip()
        
        version.updated_by = user_id
        
        db.commit()
        db.refresh(version)
        
        # Update dataset's ready_version_id if this is the ready version
        dataset = version.dataset
        if dataset.ready_version_id == version_id:
            dataset.ready_version_id = None
            db.commit()
        
        return version
    
    @staticmethod
    def delete_version(db: Session, version_id: str) -> bool:
        """
        Delete a dataset version.
        
        Note: Cannot delete if version is locked or has child versions.
        
        Args:
            db: Database session
            version_id: Version ID
            
        Returns:
            True if deleted
            
        Raises:
            HTTPException: 404 if not found, 400 if locked or has dependencies
        """
        version = DatasetVersionService.get_version_or_404(db, version_id)
        
        # Cannot delete locked or archived versions
        if version.status in [VersionStatus.LOCKED, VersionStatus.ARCHIVED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete version with status '{version.status.value}'. Only DRAFT and READY versions can be deleted."
            )
        
        # Check for child versions (versions that have this as parent)
        child_count = db.query(func.count(DatasetVersion.id)).filter(
            DatasetVersion.parent_version_id == version_id
        ).scalar() or 0
        
        if child_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete version with {child_count} child versions. Delete child versions first."
            )
        
        dataset_id = version.dataset_id
        
        db.delete(version)
        db.commit()
        
        # Update dataset's current_version_number if needed
        max_version = db.query(func.max(DatasetVersion.version_number)).filter(
            DatasetVersion.dataset_id == dataset_id
        ).scalar() or 0
        
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        if dataset:
            dataset.current_version_number = max_version
            db.commit()
        
        return True
    
    @staticmethod
    def get_version_statistics(db: Session, version_id: str) -> dict:
        """
        Get dataset version statistics.
        
        Args:
            db: Database session
            version_id: Version ID
            
        Returns:
            Dictionary with version statistics
        """
        version = DatasetVersionService.get_version_or_404(db, version_id)
        
        # Count column definitions
        from src.models.dataset_models import VersionColumn
        column_schema_count = db.query(func.count(VersionColumn.id)).filter(
            VersionColumn.version_id == version_id
        ).scalar() or 0
        
        return {
            "version_number": version.version_number,
            "dataset_code": version.dataset.dataset_code if version.dataset else None,
            "dataset_name": version.dataset.dataset_name if version.dataset else None,
            "status": version.status.value,
            "record_count": version.record_count,
            "column_count": version.column_count,
            "column_schema_count": column_schema_count,
            "has_parent": version.parent_version_id is not None,
            "is_locked": version.status == VersionStatus.LOCKED,
            "locked_at": version.locked_at,
            "locked_by": version.locked_by
        }
