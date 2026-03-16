"""
Wave Service
Business logic for wave management.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from src.models.platform_models import Wave, Batch
from src.models.dataset_models import Dataset
from schemas.wave import WaveCreate, WaveUpdate


class WaveService:
    """Service for managing waves."""
    
    @staticmethod
    def create_wave(db: Session, wave: WaveCreate, user_id: str) -> Wave:
        """
        Create a new wave.
        
        Args:
            db: Database session
            wave: Wave creation data
            user_id: ID of user creating the wave
            
        Returns:
            Created wave
            
        Raises:
            HTTPException: If wave code already exists in project
        """
        # Check if wave code already exists in this project
        existing = db.query(Wave).filter(
            Wave.project_id == wave.project_id,
            Wave.wave_code == wave.wave_code
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Wave with code '{wave.wave_code}' already exists in this project"
            )
        
        # Create wave
        db_wave = Wave(
            **wave.model_dump(exclude_unset=True),
            created_by=user_id,
            updated_by=user_id
        )
        
        db.add(db_wave)
        db.commit()
        db.refresh(db_wave)
        
        return db_wave
    
    @staticmethod
    def get_wave(db: Session, wave_id: str) -> Optional[Wave]:
        """
        Get wave by ID.
        
        Args:
            db: Database session
            wave_id: Wave ID
            
        Returns:
            Wave or None if not found
        """
        return db.query(Wave).filter(Wave.id == wave_id).first()
    
    @staticmethod
    def get_wave_or_404(db: Session, wave_id: str) -> Wave:
        """
        Get wave by ID or raise 404.
        
        Args:
            db: Database session
            wave_id: Wave ID
            
        Returns:
            Wave
            
        Raises:
            HTTPException: 404 if wave not found
        """
        wave = WaveService.get_wave(db, wave_id)
        if not wave:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Wave with ID '{wave_id}' not found"
            )
        return wave
    
    @staticmethod
    def get_wave_by_code(db: Session, project_id: str, wave_code: str) -> Optional[Wave]:
        """
        Get wave by code within a project.
        
        Args:
            db: Database session
            project_id: Project ID
            wave_code: Wave code
            
        Returns:
            Wave or None if not found
        """
        return db.query(Wave).filter(
            Wave.project_id == project_id,
            Wave.wave_code == wave_code
        ).first()
    
    @staticmethod
    def list_waves(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        project_id: Optional[str] = None,
        status_filter: Optional[str] = None
    ) -> tuple[List[Wave], int]:
        """
        List waves with optional filtering.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            project_id: Filter by project ID
            status_filter: Filter by status
            
        Returns:
            Tuple of (waves list, total count)
        """
        query = db.query(Wave)
        
        # Apply filters
        if project_id:
            query = query.filter(Wave.project_id == project_id)
        
        if status_filter:
            query = query.filter(Wave.status == status_filter)
        
        # Get total count
        total = query.count()
        
        # Get paginated results
        waves = query.order_by(Wave.created_at.desc()).offset(skip).limit(limit).all()
        
        return waves, total
    
    @staticmethod
    def update_wave(
        db: Session,
        wave_id: str,
        wave_update: WaveUpdate,
        user_id: str
    ) -> Wave:
        """
        Update an existing wave.
        
        Args:
            db: Database session
            wave_id: Wave ID
            wave_update: Update data
            user_id: ID of user updating the wave
            
        Returns:
            Updated wave
            
        Raises:
            HTTPException: 404 if wave not found
        """
        wave = WaveService.get_wave_or_404(db, wave_id)
        
        # Update fields
        update_data = wave_update.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in update_data.items():
            setattr(wave, field, value)
        
        wave.updated_by = user_id
        
        db.commit()
        db.refresh(wave)
        
        return wave
    
    @staticmethod
    def delete_wave(db: Session, wave_id: str) -> bool:
        """
        Delete a wave.
        
        Note: This will cascade delete all related entities (batches, datasets, etc.)
        due to foreign key constraints.
        
        Args:
            db: Database session
            wave_id: Wave ID
            
        Returns:
            True if deleted
            
        Raises:
            HTTPException: 404 if wave not found
        """
        wave = WaveService.get_wave_or_404(db, wave_id)
        
        db.delete(wave)
        db.commit()
        
        return True
    
    @staticmethod
    def get_wave_statistics(db: Session, wave_id: str) -> dict:
        """
        Get wave statistics.
        
        Args:
            db: Database session
            wave_id: Wave ID
            
        Returns:
            Dictionary with wave statistics
        """
        wave = WaveService.get_wave_or_404(db, wave_id)
        
        # Count batches
        batch_count = db.query(func.count(Batch.id)).filter(
            Batch.wave_id == wave_id
        ).scalar() or 0
        
        # Count datasets
        dataset_count = db.query(func.count(Dataset.id)).filter(
            Dataset.project_id == wave.project_id
        ).scalar() or 0
        
        return {
            "batch_count": batch_count,
            "dataset_count": dataset_count
        }
