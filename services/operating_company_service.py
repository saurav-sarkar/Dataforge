"""
Operating Company Service
Business logic for operating company management including hierarchical operations.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status
from uuid import UUID
from src.models.organization_models import OperatingCompany
from src.models.dataset_models import Dataset
from schemas.operating_company import OperatingCompanyCreate, OperatingCompanyUpdate, OperatingCompanyTree


class OperatingCompanyService:
    """Service for managing operating companies."""

    @staticmethod
    def create_operating_company(
        db: Session,
        opco: OperatingCompanyCreate,
        user_id: str
    ) -> OperatingCompany:
        """Create a new operating company."""

        # Check if opco code already exists within the same project
        existing = db.query(OperatingCompany).filter(
            OperatingCompany.project_id == opco.project_id,
            OperatingCompany.opco_code == opco.opco_code
        ).first()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Operating company with code '{opco.opco_code}' already exists in this project"
            )

        # Validate parent exists if provided
        if opco.parent_opco_id:
            parent = db.query(OperatingCompany).filter(
                OperatingCompany.id == opco.parent_opco_id
            ).first()
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent operating company with ID '{opco.parent_opco_id}' not found"
                )

        # Create operating company
        db_opco = OperatingCompany(
            **opco.model_dump(exclude_unset=True),
            created_by=UUID(user_id),  # ✅ Convert string to UUID
            updated_by=UUID(user_id)   # ✅ Convert string to UUID
        )

        db.add(db_opco)
        db.commit()
        db.refresh(db_opco)

        return db_opco
    
    @staticmethod
    def get_operating_company(db: Session, opco_id: str) -> Optional[OperatingCompany]:
        """
        Get operating company by ID.
        
        Args:
            db: Database session
            opco_id: Operating company ID
            
        Returns:
            Operating company or None if not found
        """
        return db.query(OperatingCompany).filter(OperatingCompany.id == opco_id).first()
    
    @staticmethod
    def get_operating_company_or_404(db: Session, opco_id: str) -> OperatingCompany:
        """
        Get operating company by ID or raise 404.
        
        Args:
            db: Database session
            opco_id: Operating company ID
            
        Returns:
            Operating company
            
        Raises:
            HTTPException: 404 if operating company not found
        """
        opco = OperatingCompanyService.get_operating_company(db, opco_id)
        if not opco:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Operating company with ID '{opco_id}' not found"
            )
        return opco
    
    @staticmethod
    def get_operating_company_by_code(db: Session, opco_code: str) -> Optional[OperatingCompany]:
        """
        Get operating company by code.
        
        Args:
            db: Database session
            opco_code: Operating company code
            
        Returns:
            Operating company or None if not found
        """
        return db.query(OperatingCompany).filter(
            OperatingCompany.opco_code == opco_code
        ).first()
    
    @staticmethod
    def list_operating_companies(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        country: Optional[str] = None,
        is_active: Optional[bool] = None,
        parent_id: Optional[str] = None
    ) -> tuple[List[OperatingCompany], int]:
        """
        List operating companies with optional filtering.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            country: Filter by country
            is_active: Filter by active status
            parent_id: Filter by parent operating company ID
            
        Returns:
            Tuple of (operating companies list, total count)
        """
        query = db.query(OperatingCompany)
        
        # Apply filters
        if country:
            query = query.filter(OperatingCompany.country == country)
        
        if is_active is not None:
            query = query.filter(OperatingCompany.is_active == is_active)
        
        if parent_id is not None:
            # Handle "null" string to filter for root companies (no parent)
            if parent_id.lower() == "null" or parent_id == "":
                query = query.filter(OperatingCompany.parent_opco_id.is_(None))
            else:
                query = query.filter(OperatingCompany.parent_opco_id == parent_id)
        
        # Get total count
        total = query.count()
        
        # Get paginated results
        opcos = query.order_by(OperatingCompany.opco_name).offset(skip).limit(limit).all()
        
        return opcos, total

    
    @staticmethod
    def update_operating_company(
        db: Session,
        opco_id: str,
        opco_update: OperatingCompanyUpdate,
        user_id: str
    ) -> OperatingCompany:
        """Update an existing operating company."""

        opco = OperatingCompanyService.get_operating_company_or_404(db, opco_id)

        # Validate parent change doesn't create circular reference
        if opco_update.parent_opco_id is not None:
            if opco_update.parent_opco_id == opco_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Operating company cannot be its own parent"
                )

            # Check if new parent would create a circular reference
            if opco_update.parent_opco_id:
                if OperatingCompanyService._would_create_circular_reference(
                    db, opco_id, opco_update.parent_opco_id
                ):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Parent assignment would create a circular reference"
                    )

        # Update fields
        update_data = opco_update.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in update_data.items():
            setattr(opco, field, value)

        opco.updated_by = UUID(user_id)  # ✅ Convert string to UUID

        db.commit()
        db.refresh(opco)

        return opco
    
    @staticmethod
    def delete_operating_company(db: Session, opco_id: str) -> bool:
        """
        Delete an operating company.
        
        Note: Cannot delete if it has children or is referenced by datasets.
        
        Args:
            db: Database session
            opco_id: Operating company ID
            
        Returns:
            True if deleted
            
        Raises:
            HTTPException: 404 if not found, 400 if has dependencies
        """
        opco = OperatingCompanyService.get_operating_company_or_404(db, opco_id)
        
        # Check for child operating companies
        child_count = db.query(func.count(OperatingCompany.id)).filter(
            OperatingCompany.parent_opco_id == opco_id
        ).scalar() or 0
        
        if child_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete operating company with {child_count} child companies. Delete or reassign children first."
            )
        
        # Check for datasets
        dataset_count = db.query(func.count(Dataset.id)).filter(
            Dataset.operating_company_id == opco_id
        ).scalar() or 0
        
        if dataset_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete operating company with {dataset_count} associated datasets. Reassign datasets first."
            )
        
        db.delete(opco)
        db.commit()
        
        return True
    
    @staticmethod
    def get_operating_company_statistics(db: Session, opco_id: str) -> dict:
        """
        Get operating company statistics.
        
        Args:
            db: Database session
            opco_id: Operating company ID
            
        Returns:
            Dictionary with operating company statistics
        """
        opco = OperatingCompanyService.get_operating_company_or_404(db, opco_id)
        
        # Count child operating companies
        child_count = db.query(func.count(OperatingCompany.id)).filter(
            OperatingCompany.parent_opco_id == opco_id
        ).scalar() or 0
        
        # Count datasets
        dataset_count = db.query(func.count(Dataset.id)).filter(
            Dataset.operating_company_id == opco_id
        ).scalar() or 0
        
        return {
            "child_count": child_count,
            "dataset_count": dataset_count
        }
    
    @staticmethod
    def get_hierarchy_tree(db: Session) -> List[OperatingCompanyTree]:
        """
        Get the complete operating company hierarchy as a tree structure.
        
        Returns root-level operating companies with their nested children.
        
        Args:
            db: Database session
            
        Returns:
            List of root operating companies with nested children
        """
        # Get all operating companies
        all_opcos = db.query(OperatingCompany).order_by(OperatingCompany.opco_name).all()
        
        # Build lookup dictionary
        opco_dict = {opco.id: opco for opco in all_opcos}
        
        # Build tree structure
        def build_tree(opco: OperatingCompany) -> OperatingCompanyTree:
            """Recursively build tree node with children."""
            children = [
                build_tree(child)
                for child in all_opcos
                if child.parent_opco_id == opco.id
            ]
            
            return OperatingCompanyTree(
                id=opco.id,
                opco_code=opco.opco_code,
                opco_name=opco.opco_name,
                country=opco.country,
                level=opco.level,
                is_active=opco.is_active,
                children=children
            )
        
        # Get root nodes (no parent)
        roots = [build_tree(opco) for opco in all_opcos if opco.parent_opco_id is None]
        
        return roots
    
    @staticmethod
    def _would_create_circular_reference(
        db: Session,
        opco_id: str,
        new_parent_id: str
    ) -> bool:
        """
        Check if setting new_parent_id as parent would create a circular reference.
        
        Args:
            db: Database session
            opco_id: Operating company being updated
            new_parent_id: Proposed new parent ID
            
        Returns:
            True if circular reference would be created
        """
        # Walk up the parent chain from new_parent_id
        # If we encounter opco_id, it's circular
        current_id = new_parent_id
        visited = set()
        
        while current_id:
            if current_id == opco_id:
                return True  # Circular reference!
            
            if current_id in visited:
                # Existing circular reference in data
                return True
            
            visited.add(current_id)
            
            parent = db.query(OperatingCompany).filter(
                OperatingCompany.id == current_id
            ).first()
            
            if not parent:
                break
            
            current_id = parent.parent_opco_id
        
        return False
