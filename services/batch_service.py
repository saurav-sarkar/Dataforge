"""
Batch Service
Business logic for batch management including file tracking and status updates.

ENHANCED: Now includes hierarchy validation for Wave-OpCo and Wave-Entity assignments.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from src.models.platform_models import Batch, Project, Wave, BatchStatus, FileStatus
from src.models.dataset_models import File, Dataset, DatasetVersion
from src.models.organization_models import OperatingCompany, EntityType
from src.models.wave_opco_assignment import WaveOpCoAssignment
from src.models.wave_entity_assignment import WaveEntityAssignment
from schemas.batch import BatchCreate, BatchUpdate


class BatchService:
    """Service for managing batches."""
    
    @staticmethod
    def create_batch(
        db: Session,
        batch: BatchCreate,
        user_id: str
    ) -> Batch:
        """
        Create a new batch.
        
        Args:
            db: Database session
            batch: Batch creation data
            user_id: ID of user creating the batch
            
        Returns:
            Created batch
            
        Raises:
            HTTPException: If project not found or foreign keys invalid
        """
        # Validate project exists
        project = db.query(Project).filter(Project.id == batch.project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project with ID '{batch.project_id}' not found"
            )
        
        # Validate wave exists if provided
        if batch.wave_id:
            wave = db.query(Wave).filter(Wave.id == batch.wave_id).first()
            if not wave:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Wave with ID '{batch.wave_id}' not found"
                )
            # Ensure wave belongs to same project
            if wave.project_id != batch.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Wave does not belong to project '{batch.project_id}'"
                )
        
        # Validate operating company exists if provided
        if batch.operating_company_id:
            opco = db.query(OperatingCompany).filter(
                OperatingCompany.id == batch.operating_company_id
            ).first()
            if not opco:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Operating company with ID '{batch.operating_company_id}' not found"
                )
            # Ensure opco belongs to same project
            if opco.project_id != batch.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operating company does not belong to project '{batch.project_id}'"
                )
        
        # Validate entity type exists if provided
        if batch.entity_type_id:
            entity_type = db.query(EntityType).filter(
                EntityType.id == batch.entity_type_id
            ).first()
            if not entity_type:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Entity type with ID '{batch.entity_type_id}' not found"
                )
        
        # =====================================================================
        # HIERARCHY VALIDATION (Entity Hierarchy Refactoring)
        # Validate that OpCo and Entity are assigned to the wave before allowing
        # batch creation with those references.
        # =====================================================================
        
        # Validate OpCo is assigned to wave (if both wave_id and operating_company_id provided)
        if batch.wave_id and batch.operating_company_id:
            opco_assigned = db.query(WaveOpCoAssignment).filter(
                WaveOpCoAssignment.wave_id == batch.wave_id,
                WaveOpCoAssignment.operating_company_id == batch.operating_company_id,
                WaveOpCoAssignment.is_active == True
            ).first()
            if not opco_assigned:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Operating company '{batch.operating_company_id}' is not assigned to "
                        f"wave '{batch.wave_id}'. Assign the OpCo to the wave first via "
                        f"POST /api/v1/waves/{batch.wave_id}/opcos"
                    )
                )
        
        # Validate Entity is assigned to wave (if both wave_id and entity_type_id provided)
        if batch.wave_id and batch.entity_type_id:
            # Check direct assignment or parent assignment (sub-entities inherit from parent)
            entity_assigned = db.query(WaveEntityAssignment).filter(
                WaveEntityAssignment.wave_id == batch.wave_id,
                WaveEntityAssignment.entity_type_id == batch.entity_type_id,
                WaveEntityAssignment.status == "active"
            ).first()
            
            if not entity_assigned:
                # Check if this is a sub-entity whose parent is assigned
                entity_type = db.query(EntityType).filter(
                    EntityType.id == batch.entity_type_id
                ).first()
                
                if entity_type and entity_type.parent_entity_type_id:
                    parent_assigned = db.query(WaveEntityAssignment).filter(
                        WaveEntityAssignment.wave_id == batch.wave_id,
                        WaveEntityAssignment.entity_type_id == entity_type.parent_entity_type_id,
                        WaveEntityAssignment.status == "active"
                    ).first()
                    if parent_assigned:
                        entity_assigned = True  # Sub-entity inherits from parent
                
            if not entity_assigned:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Entity type '{batch.entity_type_id}' is not assigned to "
                        f"wave '{batch.wave_id}'. Assign the entity to the wave first via "
                        f"POST /api/v1/waves/{batch.wave_id}/entities"
                    )
                )
        
        # Create batch
        db_batch = Batch(
            **batch.model_dump(exclude_unset=True),
            created_by=user_id,
            updated_by=user_id
        )
        
        db.add(db_batch)
        db.commit()
        db.refresh(db_batch)

        from services.notification_helpers import notify_batch_created, resolve_username
        notify_batch_created(db, db_batch, user_id=resolve_username(db, user_id))

        return db_batch
    
    @staticmethod
    def get_batch(db: Session, batch_id: str) -> Optional[Batch]:
        """
        Get batch by ID.
        
        Args:
            db: Database session
            batch_id: Batch ID
            
        Returns:
            Batch or None if not found
        """
        return db.query(Batch).filter(Batch.id == batch_id).first()
    
    @staticmethod
    def get_batch_or_404(db: Session, batch_id: str) -> Batch:
        """
        Get batch by ID or raise 404.
        
        Args:
            db: Database session
            batch_id: Batch ID
            
        Returns:
            Batch
            
        Raises:
            HTTPException: 404 if batch not found
        """
        batch = BatchService.get_batch(db, batch_id)
        if not batch:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Batch with ID '{batch_id}' not found"
            )
        return batch
    
    @staticmethod
    def list_batches(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        project_id: Optional[str] = None,
        wave_id: Optional[str] = None,
        operating_company_id: Optional[str] = None,
        entity_type_id: Optional[str] = None,
        status: Optional[BatchStatus] = None
    ) -> tuple[List[Batch], int]:
        """
        List batches with optional filtering.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            project_id: Filter by project ID
            wave_id: Filter by wave ID
            operating_company_id: Filter by operating company ID
            entity_type_id: Filter by entity type ID
            status: Filter by batch status
            
        Returns:
            Tuple of (batches list, total count)
        """
        query = db.query(Batch)
        
        # Apply filters
        if project_id:
            query = query.filter(Batch.project_id == project_id)
        
        if wave_id is not None:
            # Handle "null" string to filter for batches without wave
            if isinstance(wave_id, str) and (wave_id.lower() == "null" or wave_id == ""):
                query = query.filter(Batch.wave_id.is_(None))
            else:
                query = query.filter(Batch.wave_id == wave_id)
        
        if operating_company_id is not None:
            # Handle "null" string to filter for batches without opco
            if isinstance(operating_company_id, str) and (operating_company_id.lower() == "null" or operating_company_id == ""):
                query = query.filter(Batch.operating_company_id.is_(None))
            else:
                query = query.filter(Batch.operating_company_id == operating_company_id)
        
        if entity_type_id is not None:
            # Handle "null" string to filter for batches without entity type
            if isinstance(entity_type_id, str) and (entity_type_id.lower() == "null" or entity_type_id == ""):
                query = query.filter(Batch.entity_type_id.is_(None))
            else:
                query = query.filter(Batch.entity_type_id == entity_type_id)
        
        if status:
            query = query.filter(Batch.status == status)
        
        # Get total count
        total = query.count()
        
        # Get paginated results ordered by received_date descending (newest first)
        batches = query.order_by(Batch.received_date.desc()).offset(skip).limit(limit).all()
        
        return batches, total
    
    @staticmethod
    def update_batch(
        db: Session,
        batch_id: str,
        batch_update: BatchUpdate,
        user_id: str
    ) -> Batch:
        """
        Update an existing batch.
        
        Args:
            db: Database session
            batch_id: Batch ID
            batch_update: Update data
            user_id: ID of user updating the batch
            
        Returns:
            Updated batch
            
        Raises:
            HTTPException: 404 if batch not found, 400 if validation fails
        """
        batch = BatchService.get_batch_or_404(db, batch_id)
        
        # Validate wave if being updated
        if batch_update.wave_id is not None and batch_update.wave_id != "":
            wave = db.query(Wave).filter(Wave.id == batch_update.wave_id).first()
            if not wave:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Wave with ID '{batch_update.wave_id}' not found"
                )
            if wave.project_id != batch.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Wave does not belong to batch's project"
                )
        
        # Validate operating company if being updated
        if batch_update.operating_company_id is not None and batch_update.operating_company_id != "":
            opco = db.query(OperatingCompany).filter(
                OperatingCompany.id == batch_update.operating_company_id
            ).first()
            if not opco:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Operating company with ID '{batch_update.operating_company_id}' not found"
                )
            if opco.project_id != batch.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operating company does not belong to batch's project"
                )
        
        # Validate entity type if being updated
        if batch_update.entity_type_id is not None and batch_update.entity_type_id != "":
            entity_type = db.query(EntityType).filter(
                EntityType.id == batch_update.entity_type_id
            ).first()
            if not entity_type:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Entity type with ID '{batch_update.entity_type_id}' not found"
                )
        
        # =====================================================================
        # HIERARCHY VALIDATION ON UPDATE
        # =====================================================================
        effective_wave_id = batch_update.wave_id if batch_update.wave_id is not None else batch.wave_id
        effective_opco_id = batch_update.operating_company_id if batch_update.operating_company_id is not None else batch.operating_company_id
        effective_entity_id = batch_update.entity_type_id if batch_update.entity_type_id is not None else batch.entity_type_id
        
        # Validate OpCo assignment if both wave and opco are set
        if effective_wave_id and effective_opco_id and effective_wave_id != "" and effective_opco_id != "":
            opco_assigned = db.query(WaveOpCoAssignment).filter(
                WaveOpCoAssignment.wave_id == effective_wave_id,
                WaveOpCoAssignment.operating_company_id == effective_opco_id,
                WaveOpCoAssignment.is_active == True
            ).first()
            if not opco_assigned:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Operating company '{effective_opco_id}' is not assigned to "
                        f"wave '{effective_wave_id}'. Assign the OpCo to the wave first."
                    )
                )
        
        # Validate Entity assignment if both wave and entity are set
        if effective_wave_id and effective_entity_id and effective_wave_id != "" and effective_entity_id != "":
            entity_assigned = db.query(WaveEntityAssignment).filter(
                WaveEntityAssignment.wave_id == effective_wave_id,
                WaveEntityAssignment.entity_type_id == effective_entity_id,
                WaveEntityAssignment.status == "active"
            ).first()
            
            if not entity_assigned:
                # Check parent entity for sub-entities
                entity_type = db.query(EntityType).filter(
                    EntityType.id == effective_entity_id
                ).first()
                
                if entity_type and entity_type.parent_entity_type_id:
                    parent_assigned = db.query(WaveEntityAssignment).filter(
                        WaveEntityAssignment.wave_id == effective_wave_id,
                        WaveEntityAssignment.entity_type_id == entity_type.parent_entity_type_id,
                        WaveEntityAssignment.status == "active"
                    ).first()
                    if parent_assigned:
                        entity_assigned = True
                
            if not entity_assigned:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Entity type '{effective_entity_id}' is not assigned to "
                        f"wave '{effective_wave_id}'. Assign the entity to the wave first."
                    )
                )
        
        # Update fields
        update_data = batch_update.model_dump(exclude_unset=True, exclude_none=True)
        old_status = getattr(batch, "status", None)
        for field, value in update_data.items():
            setattr(batch, field, value)

        batch.updated_by = user_id

        db.commit()
        db.refresh(batch)

        from services.notification_helpers import notify_batch_status_changed, resolve_username
        new_status = getattr(batch, "status", None)
        if old_status and new_status and str(old_status) != str(new_status):
            notify_batch_status_changed(db, batch, old_status=str(old_status), new_status=str(new_status), user_id=resolve_username(db, user_id))

        return batch
    
    @staticmethod
    def delete_batch(db: Session, batch_id: str) -> bool:
        """
        Delete a batch.
        
        Note: Cascade deletes associated files. Cannot delete if referenced by datasets.
        
        Args:
            db: Database session
            batch_id: Batch ID
            
        Returns:
            True if deleted
            
        Raises:
            HTTPException: 404 if not found, 400 if has dependencies
        """
        batch = BatchService.get_batch_or_404(db, batch_id)
        batch_name = getattr(batch, "batch_name", None) or getattr(batch, "name", "Unknown")
        project_id = batch.project_id

        # Check for dataset versions (datasets are linked to batches via versions)
        dataset_version_count = db.query(func.count(DatasetVersion.id)).filter(
            DatasetVersion.batch_id == batch_id
        ).scalar() or 0

        if dataset_version_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete batch with {dataset_version_count} associated dataset versions. Delete dataset versions first."
            )

        # Files will be cascade deleted
        db.delete(batch)
        db.commit()

        from services.notification_helpers import notify_batch_deleted
        notify_batch_deleted(db, batch_name=batch_name, project_id=project_id, user_id="system")

        return True
    
    @staticmethod
    def get_batch_statistics(db: Session, batch_id: str) -> dict:
        """
        Get batch statistics including file counts and dataset counts.
        
        Args:
            db: Database session
            batch_id: Batch ID
            
        Returns:
            Dictionary with batch statistics
        """
        batch = BatchService.get_batch_or_404(db, batch_id)
        
        # Count files by status
        files_by_status = {}
        for file_status in FileStatus:
            count = db.query(func.count(File.id)).filter(
                File.batch_id == batch_id,
                File.status == file_status
            ).scalar() or 0
            files_by_status[file_status.value] = count
        
        # Count unique datasets that have versions created from this batch
        dataset_count = db.query(func.count(func.distinct(DatasetVersion.dataset_id))).filter(
            DatasetVersion.batch_id == batch_id
        ).scalar() or 0
        
        return {
            "file_count": batch.file_count,
            "total_record_count": batch.total_record_count,
            "status": batch.status.value,
            "files_by_status": files_by_status,
            "dataset_count": dataset_count
        }
    
    @staticmethod
    def update_batch_statistics(db: Session, batch_id: str) -> Batch:
        """
        Recalculate and update batch statistics from actual files.
        
        Args:
            db: Database session
            batch_id: Batch ID
            
        Returns:
            Updated batch
        """
        batch = BatchService.get_batch_or_404(db, batch_id)
        
        # Count files
        file_count = db.query(func.count(File.id)).filter(
            File.batch_id == batch_id
        ).scalar() or 0
        
        # Sum record counts
        total_records = db.query(func.sum(File.row_count)).filter(
            File.batch_id == batch_id
        ).scalar() or 0
        
        # Update batch
        batch.file_count = file_count
        batch.total_record_count = total_records
        
        db.commit()
        db.refresh(batch)
        
        return batch
