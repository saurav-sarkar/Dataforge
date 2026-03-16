"""
Dataset Service
Business logic for dataset management including versioning, hierarchies, and multiple relationships.
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from fastapi import HTTPException, status

from src.models.dataset_models import Dataset, DatasetVersion
from src.models.platform_models import Project
from src.models.organization_models import OperatingCompany, ERPSystem, ERPModule, EntityType
from schemas.dataset import DatasetCreate, DatasetUpdate, DatasetTreeNode


class DatasetService:
    """Service for managing datasets."""
    
    @staticmethod
    def create_dataset(
        db: Session,
        dataset: DatasetCreate,
        user_id: str
    ) -> Dataset:
        """
        Create a new dataset.
        
        Args:
            db: Database session
            dataset: Dataset creation data
            user_id: ID of user creating the dataset
            
        Returns:
            Created dataset
            
        Raises:
            HTTPException: If project not found, foreign keys invalid, or code already exists
        """
        # Validate project exists
        project = db.query(Project).filter(Project.id == dataset.project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project with ID '{dataset.project_id}' not found"
            )
        
        # Check for duplicate dataset_code within project
        existing = db.query(Dataset).filter(
            Dataset.project_id == dataset.project_id,
            Dataset.dataset_code == dataset.dataset_code
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Dataset with code '{dataset.dataset_code}' already exists in this project"
            )
        
        # Validate operating company if provided
        if dataset.operating_company_id:
            opco = db.query(OperatingCompany).filter(
                OperatingCompany.id == dataset.operating_company_id
            ).first()
            if not opco:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Operating company with ID '{dataset.operating_company_id}' not found"
                )
            if opco.project_id != dataset.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operating company does not belong to project '{dataset.project_id}'"
                )
        
        # Validate ERP system if provided
        if dataset.erp_system_id:
            erp_system = db.query(ERPSystem).filter(
                ERPSystem.id == dataset.erp_system_id
            ).first()
            if not erp_system:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"ERP system with ID '{dataset.erp_system_id}' not found"
                )
        
        # Validate ERP module if provided
        if dataset.erp_module_id:
            erp_module = db.query(ERPModule).filter(
                ERPModule.id == dataset.erp_module_id
            ).first()
            if not erp_module:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"ERP module with ID '{dataset.erp_module_id}' not found"
                )
            # If both system and module specified, ensure module belongs to system
            if dataset.erp_system_id and erp_module.erp_system_id != dataset.erp_system_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"ERP module does not belong to specified ERP system"
                )
        
        # Validate entity type if provided
        if dataset.entity_type_id:
            entity_type = db.query(EntityType).filter(
                EntityType.id == dataset.entity_type_id
            ).first()
            if not entity_type:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Entity type with ID '{dataset.entity_type_id}' not found"
                )
        
        # Validate parent dataset if provided
        if dataset.parent_dataset_id:
            parent = db.query(Dataset).filter(
                Dataset.id == dataset.parent_dataset_id
            ).first()
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent dataset with ID '{dataset.parent_dataset_id}' not found"
                )
            if parent.project_id != dataset.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Parent dataset does not belong to the same project"
                )
        
        # Create dataset
        db_dataset = Dataset(
            **dataset.model_dump(exclude_unset=True),
            created_by=user_id,
            updated_by=user_id
        )
        
        db.add(db_dataset)
        db.commit()
        db.refresh(db_dataset)
        
        return db_dataset
    
    @staticmethod
    def get_dataset(db: Session, dataset_id: str) -> Optional[Dataset]:
        """
        Get dataset by ID.
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            
        Returns:
            Dataset or None if not found
        """
        return db.query(Dataset).filter(Dataset.id == dataset_id).first()
    
    @staticmethod
    def get_dataset_by_code(db: Session, project_id: str, dataset_code: str) -> Optional[Dataset]:
        """
        Get dataset by project and code.
        
        Args:
            db: Database session
            project_id: Project ID
            dataset_code: Dataset code
            
        Returns:
            Dataset or None if not found
        """
        return db.query(Dataset).filter(
            Dataset.project_id == project_id,
            Dataset.dataset_code == dataset_code
        ).first()
    
    @staticmethod
    def get_dataset_or_404(db: Session, dataset_id: str) -> Dataset:
        """
        Get dataset by ID or raise 404.
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            
        Returns:
            Dataset
            
        Raises:
            HTTPException: 404 if dataset not found
        """
        dataset = DatasetService.get_dataset(db, dataset_id)
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset with ID '{dataset_id}' not found"
            )
        return dataset
    
    @staticmethod
    def list_datasets(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        project_id: Optional[str] = None,
        operating_company_id: Optional[str] = None,
        erp_system_id: Optional[str] = None,
        erp_module_id: Optional[str] = None,
        entity_type_id: Optional[str] = None,
        parent_dataset_id: Optional[str] = None,
        domain: Optional[str] = None
    ) -> tuple[List[Dataset], int]:
        """
        List datasets with optional filtering.
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Maximum number of records to return
            project_id: Filter by project ID
            operating_company_id: Filter by operating company ID
            erp_system_id: Filter by ERP system ID
            erp_module_id: Filter by ERP module ID
            entity_type_id: Filter by entity type ID
            parent_dataset_id: Filter by parent dataset ID
            domain: Filter by domain
            
        Returns:
            Tuple of (datasets list, total count)
        """
        query = db.query(Dataset)
        
        # Apply filters
        if project_id:
            query = query.filter(Dataset.project_id == project_id)
        
        if operating_company_id is not None:
            if isinstance(operating_company_id, str) and (operating_company_id.lower() == "null" or operating_company_id == ""):
                query = query.filter(Dataset.operating_company_id.is_(None))
            else:
                query = query.filter(Dataset.operating_company_id == operating_company_id)
        
        if erp_system_id:
            query = query.filter(Dataset.erp_system_id == erp_system_id)
        
        if erp_module_id:
            query = query.filter(Dataset.erp_module_id == erp_module_id)
        
        if entity_type_id:
            query = query.filter(Dataset.entity_type_id == entity_type_id)
        
        if parent_dataset_id is not None:
            if isinstance(parent_dataset_id, str) and (parent_dataset_id.lower() == "null" or parent_dataset_id == ""):
                query = query.filter(Dataset.parent_dataset_id.is_(None))
            else:
                query = query.filter(Dataset.parent_dataset_id == parent_dataset_id)
        
        if domain:
            query = query.filter(Dataset.domain == domain)
        
        # Get total count
        total = query.count()
        
        # Get paginated results ordered by dataset_code
        datasets = query.order_by(Dataset.dataset_code).offset(skip).limit(limit).all()
        
        return datasets, total
    
    @staticmethod
    def update_dataset(
        db: Session,
        dataset_id: str,
        dataset_update: DatasetUpdate,
        user_id: str
    ) -> Dataset:
        """
        Update an existing dataset.
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            dataset_update: Update data
            user_id: ID of user updating the dataset
            
        Returns:
            Updated dataset
            
        Raises:
            HTTPException: 404 if dataset not found, 400 if validation fails
        """
        dataset = DatasetService.get_dataset_or_404(db, dataset_id)
        
        # Check for duplicate dataset_code if being updated
        if dataset_update.dataset_code and dataset_update.dataset_code != dataset.dataset_code:
            existing = db.query(Dataset).filter(
                Dataset.project_id == dataset.project_id,
                Dataset.dataset_code == dataset_update.dataset_code,
                Dataset.id != dataset_id
            ).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Dataset with code '{dataset_update.dataset_code}' already exists in this project"
                )
        
        # Validate operating company if being updated
        if dataset_update.operating_company_id is not None and dataset_update.operating_company_id != "":
            opco = db.query(OperatingCompany).filter(
                OperatingCompany.id == dataset_update.operating_company_id
            ).first()
            if not opco:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Operating company with ID '{dataset_update.operating_company_id}' not found"
                )
            if opco.project_id != dataset.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operating company does not belong to dataset's project"
                )
        
        # Validate ERP system if being updated
        if dataset_update.erp_system_id is not None and dataset_update.erp_system_id != "":
            erp_system = db.query(ERPSystem).filter(
                ERPSystem.id == dataset_update.erp_system_id
            ).first()
            if not erp_system:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"ERP system with ID '{dataset_update.erp_system_id}' not found"
                )
        
        # Validate ERP module if being updated
        if dataset_update.erp_module_id is not None and dataset_update.erp_module_id != "":
            erp_module = db.query(ERPModule).filter(
                ERPModule.id == dataset_update.erp_module_id
            ).first()
            if not erp_module:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"ERP module with ID '{dataset_update.erp_module_id}' not found"
                )
        
        # Validate entity type if being updated
        if dataset_update.entity_type_id is not None and dataset_update.entity_type_id != "":
            entity_type = db.query(EntityType).filter(
                EntityType.id == dataset_update.entity_type_id
            ).first()
            if not entity_type:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Entity type with ID '{dataset_update.entity_type_id}' not found"
                )
        
        # Validate parent dataset if being updated
        if dataset_update.parent_dataset_id is not None and dataset_update.parent_dataset_id != "":
            if dataset_update.parent_dataset_id == dataset_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Dataset cannot be its own parent"
                )
            
            parent = db.query(Dataset).filter(
                Dataset.id == dataset_update.parent_dataset_id
            ).first()
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent dataset with ID '{dataset_update.parent_dataset_id}' not found"
                )
            if parent.project_id != dataset.project_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Parent dataset does not belong to the same project"
                )
            
            # Check for circular reference
            if DatasetService._would_create_circular_reference(db, dataset_id, dataset_update.parent_dataset_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This would create a circular reference in the dataset hierarchy"
                )
        
        # Validate ready_version_id if being updated
        if dataset_update.ready_version_id is not None and dataset_update.ready_version_id != "":
            version = db.query(DatasetVersion).filter(
                DatasetVersion.id == dataset_update.ready_version_id,
                DatasetVersion.dataset_id == dataset_id
            ).first()
            if not version:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Version with ID '{dataset_update.ready_version_id}' not found for this dataset"
                )
        
        # Update fields
        update_data = dataset_update.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in update_data.items():
            setattr(dataset, field, value)
        
        dataset.updated_by = user_id
        
        db.commit()
        db.refresh(dataset)
        
        return dataset
    
    @staticmethod
    def delete_dataset(db: Session, dataset_id: str) -> bool:
        """
        Delete a dataset.
        
        Note: Cannot delete if has child datasets or versions.
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            
        Returns:
            True if deleted
            
        Raises:
            HTTPException: 404 if not found, 400 if has dependencies
        """
        dataset = DatasetService.get_dataset_or_404(db, dataset_id)
        
        # Check for child datasets
        child_count = db.query(func.count(Dataset.id)).filter(
            Dataset.parent_dataset_id == dataset_id
        ).scalar() or 0
        
        if child_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete dataset with {child_count} child datasets. Delete or reassign children first."
            )
        
        # Check for versions
        version_count = db.query(func.count(DatasetVersion.id)).filter(
            DatasetVersion.dataset_id == dataset_id
        ).scalar() or 0
        
        if version_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete dataset with {version_count} versions. Delete versions first."
            )
        
        db.delete(dataset)
        db.commit()
        
        return True
    
    @staticmethod
    def get_dataset_children(db: Session, dataset_id: str) -> List[Dataset]:
        """
        Get all direct children of a dataset.
        
        Args:
            db: Database session
            dataset_id: Parent dataset ID
            
        Returns:
            List of child datasets
        """
        return db.query(Dataset).filter(
            Dataset.parent_dataset_id == dataset_id
        ).order_by(Dataset.dataset_code).all()
    
    @staticmethod
    def get_dataset_tree(db: Session, project_id: Optional[str] = None) -> List[DatasetTreeNode]:
        """
        Get hierarchical tree of all datasets.
        
        Args:
            db: Database session
            project_id: Optional project ID to filter by
            
        Returns:
            List of root dataset tree nodes
        """
        # Get all datasets
        query = db.query(Dataset)
        if project_id:
            query = query.filter(Dataset.project_id == project_id)
        
        all_datasets = query.all()
        
        # Build dataset map
        dataset_map = {ds.id: ds for ds in all_datasets}
        
        # Build tree
        def build_tree_node(dataset: Dataset) -> DatasetTreeNode:
            node = DatasetTreeNode(
                id=dataset.id,
                dataset_code=dataset.dataset_code,
                dataset_name=dataset.dataset_name,
                parent_dataset_id=dataset.parent_dataset_id,
                current_version_number=dataset.current_version_number,
                entity_type_name=dataset.entity_type_ref.entity_type_name if dataset.entity_type_ref else None,
                children=[]
            )
            
            # Find and add children
            children = [ds for ds in all_datasets if ds.parent_dataset_id == dataset.id]
            for child in children:
                node.children.append(build_tree_node(child))
            
            return node
        
        # Get root datasets (no parent)
        root_datasets = [ds for ds in all_datasets if ds.parent_dataset_id is None]
        
        return [build_tree_node(ds) for ds in root_datasets]
    
    @staticmethod
    def get_dataset_statistics(db: Session, dataset_id: str) -> dict:
        """
        Get dataset statistics including version counts.
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            
        Returns:
            Dictionary with dataset statistics
        """
        dataset = DatasetService.get_dataset_or_404(db, dataset_id)
        
        # Count versions
        version_count = db.query(func.count(DatasetVersion.id)).filter(
            DatasetVersion.dataset_id == dataset_id
        ).scalar() or 0
        
        # Get ready version number
        ready_version_number = None
        if dataset.ready_version_id:
            ready_version = db.query(DatasetVersion).filter(
                DatasetVersion.id == dataset.ready_version_id
            ).first()
            if ready_version:
                ready_version_number = ready_version.version_number
        
        # Count child datasets
        child_count = db.query(func.count(Dataset.id)).filter(
            Dataset.parent_dataset_id == dataset_id
        ).scalar() or 0
        
        # Count total records across all versions
        from src.models.platform_models import VersionStatus
        total_records = db.query(func.sum(DatasetVersion.record_count)).filter(
            DatasetVersion.dataset_id == dataset_id
        ).scalar() or 0
        
        # Count versions by status
        versions_summary = {}
        for vstatus in VersionStatus:
            count = db.query(func.count(DatasetVersion.id)).filter(
                DatasetVersion.dataset_id == dataset_id,
                DatasetVersion.status == vstatus
            ).scalar() or 0
            versions_summary[vstatus.value] = count
        
        return {
            "dataset_code": dataset.dataset_code,
            "dataset_name": dataset.dataset_name,
            "current_version_number": dataset.current_version_number,
            "version_count": version_count,
            "ready_version_number": ready_version_number,
            "child_dataset_count": child_count,
            "total_records": total_records,
            "versions_summary": versions_summary
        }
    
    @staticmethod
    def _would_create_circular_reference(db: Session, dataset_id: str, new_parent_id: str) -> bool:
        """
        Check if setting a new parent would create a circular reference.
        
        Args:
            db: Database session
            dataset_id: Dataset being updated
            new_parent_id: Proposed new parent ID
            
        Returns:
            True if this would create a circular reference
        """
        # Walk up the parent chain from new_parent_id
        current_id = new_parent_id
        visited = set()
        
        while current_id:
            if current_id == dataset_id:
                return True  # Circular reference detected
            
            if current_id in visited:
                return True  # Already visited, circular reference
            
            visited.add(current_id)
            
            parent = db.query(Dataset).filter(Dataset.id == current_id).first()
            if not parent:
                break
            
            current_id = parent.parent_dataset_id
        
        return False
