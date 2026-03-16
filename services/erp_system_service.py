"""
ERP System Service
Business logic for ERP system management.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from src.models.organization_models import ERPSystem, ERPModule
from schemas.erp_system import ERPSystemCreate, ERPSystemUpdate


class ERPSystemService:
    """Service for managing ERP systems."""
    
    @staticmethod
    def create_system(
        db: Session,
        system: ERPSystemCreate
    ) -> ERPSystem:
        """
        Create a new ERP system.
        
        Args:
            db: Database session
            system: ERP system creation data
            
        Returns:
            Created ERP system
            
        Raises:
            HTTPException: If system_code already exists
        """
        # Check for duplicate system_code
        existing = db.query(ERPSystem).filter(
            ERPSystem.system_code == system.system_code
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"ERP system with code '{system.system_code}' already exists"
            )
        
        # Create system
        db_system = ERPSystem(**system.model_dump(exclude_unset=True))
        
        db.add(db_system)
        db.commit()
        db.refresh(db_system)
        
        return db_system
    
    @staticmethod
    def get_system(db: Session, system_id: str) -> Optional[ERPSystem]:
        """Get ERP system by ID."""
        return db.query(ERPSystem).filter(ERPSystem.id == system_id).first()
    
    @staticmethod
    def get_system_by_code(db: Session, system_code: str) -> Optional[ERPSystem]:
        """Get ERP system by code."""
        return db.query(ERPSystem).filter(ERPSystem.system_code == system_code).first()
    
    @staticmethod
    def get_system_or_404(db: Session, system_id: str) -> ERPSystem:
        """Get ERP system by ID or raise 404."""
        system = ERPSystemService.get_system(db, system_id)
        if not system:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"ERP system with ID '{system_id}' not found"
            )
        return system
    
    @staticmethod
    def list_systems(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        vendor: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_supported: Optional[bool] = None
    ) -> tuple[List[ERPSystem], int]:
        """List ERP systems with optional filtering."""
        query = db.query(ERPSystem)
        
        # Apply filters
        if vendor:
            query = query.filter(ERPSystem.vendor == vendor)
        
        if is_active is not None:
            query = query.filter(ERPSystem.is_active == is_active)
        
        if is_supported is not None:
            query = query.filter(ERPSystem.is_supported == is_supported)
        
        # Get total count
        total = query.count()
        
        # Get paginated results ordered by system_code
        systems = query.order_by(ERPSystem.system_code).offset(skip).limit(limit).all()
        
        return systems, total
    
    @staticmethod
    def update_system(
        db: Session,
        system_id: str,
        system_update: ERPSystemUpdate
    ) -> ERPSystem:
        """Update an existing ERP system."""
        system = ERPSystemService.get_system_or_404(db, system_id)
        
        # Check for duplicate system_code if being updated
        if system_update.system_code and system_update.system_code != system.system_code:
            existing = db.query(ERPSystem).filter(
                ERPSystem.system_code == system_update.system_code,
                ERPSystem.id != system_id
            ).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"ERP system with code '{system_update.system_code}' already exists"
                )
        
        # Update fields
        update_data = system_update.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in update_data.items():
            setattr(system, field, value)
        
        db.commit()
        db.refresh(system)
        
        return system
    
    @staticmethod
    def delete_system(db: Session, system_id: str) -> bool:
        """
        Delete an ERP system.
        
        Note: Cannot delete if has modules.
        """
        system = ERPSystemService.get_system_or_404(db, system_id)
        
        # Check for modules
        module_count = db.query(func.count(ERPModule.id)).filter(
            ERPModule.erp_system_id == system_id
        ).scalar() or 0
        
        if module_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete ERP system with {module_count} modules. Delete modules first."
            )
        
        db.delete(system)
        db.commit()
        
        return True
    
    @staticmethod
    def get_system_statistics(db: Session, system_id: str) -> dict:
        """Get ERP system statistics."""
        system = ERPSystemService.get_system_or_404(db, system_id)
        
        # Count modules
        module_count = db.query(func.count(ERPModule.id)).filter(
            ERPModule.erp_system_id == system_id
        ).scalar() or 0
        
        # Count active modules
        active_module_count = db.query(func.count(ERPModule.id)).filter(
            ERPModule.erp_system_id == system_id,
            ERPModule.is_active == True
        ).scalar() or 0
        
        return {
            "system_code": system.system_code,
            "system_name": system.system_name,
            "vendor": system.vendor,
            "module_count": module_count,
            "active_module_count": active_module_count,
            "supports_fbdi": system.supports_fbdi,
            "supports_rest_api": system.supports_rest_api,
            "supports_soap_api": system.supports_soap_api
        }
