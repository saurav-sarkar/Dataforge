"""
ERP Module Service
Business logic for ERP module management including hierarchies.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from src.models.organization_models import ERPSystem, ERPModule
from schemas.erp_module import ERPModuleCreate, ERPModuleUpdate, ERPModuleTreeNode


class ERPModuleService:
    """Service for managing ERP modules."""
    
    @staticmethod
    def create_module(
        db: Session,
        module: ERPModuleCreate
    ) -> ERPModule:
        """Create a new ERP module."""
        # Validate ERP system exists
        system = db.query(ERPSystem).filter(ERPSystem.id == module.erp_system_id).first()
        if not system:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"ERP system with ID '{module.erp_system_id}' not found"
            )
        
        # Validate parent module if provided
        if module.parent_module_id:
            parent = db.query(ERPModule).filter(
                ERPModule.id == module.parent_module_id
            ).first()
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent module with ID '{module.parent_module_id}' not found"
                )
            # Ensure parent belongs to same ERP system
            if parent.erp_system_id != module.erp_system_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Parent module does not belong to the same ERP system"
                )
        
        # Create module
        db_module = ERPModule(**module.model_dump(exclude_unset=True))
        
        db.add(db_module)
        db.commit()
        db.refresh(db_module)
        
        return db_module
    
    @staticmethod
    def get_module(db: Session, module_id: str) -> Optional[ERPModule]:
        """Get ERP module by ID."""
        return db.query(ERPModule).filter(ERPModule.id == module_id).first()
    
    @staticmethod
    def get_module_or_404(db: Session, module_id: str) -> ERPModule:
        """Get ERP module by ID or raise 404."""
        module = ERPModuleService.get_module(db, module_id)
        if not module:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"ERP module with ID '{module_id}' not found"
            )
        return module
    
    @staticmethod
    def list_modules(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        erp_system_id: Optional[str] = None,
        parent_module_id: Optional[str] = None,
        functional_area: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> tuple[List[ERPModule], int]:
        """List ERP modules with optional filtering."""
        query = db.query(ERPModule)
        
        # Apply filters
        if erp_system_id:
            query = query.filter(ERPModule.erp_system_id == erp_system_id)
        
        if parent_module_id is not None:
            if isinstance(parent_module_id, str) and (parent_module_id.lower() == "null" or parent_module_id == ""):
                query = query.filter(ERPModule.parent_module_id.is_(None))
            else:
                query = query.filter(ERPModule.parent_module_id == parent_module_id)
        
        if functional_area:
            query = query.filter(ERPModule.functional_area == functional_area)
        
        if is_active is not None:
            query = query.filter(ERPModule.is_active == is_active)
        
        # Get total count
        total = query.count()
        
        # Get paginated results ordered by module_code
        modules = query.order_by(ERPModule.module_code).offset(skip).limit(limit).all()
        
        return modules, total
    
    @staticmethod
    def update_module(
        db: Session,
        module_id: str,
        module_update: ERPModuleUpdate
    ) -> ERPModule:
        """Update an existing ERP module."""
        module = ERPModuleService.get_module_or_404(db, module_id)
        
        # Validate parent module if being updated
        if module_update.parent_module_id is not None and module_update.parent_module_id != "":
            if module_update.parent_module_id == module_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Module cannot be its own parent"
                )
            
            parent = db.query(ERPModule).filter(
                ERPModule.id == module_update.parent_module_id
            ).first()
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent module with ID '{module_update.parent_module_id}' not found"
                )
            if parent.erp_system_id != module.erp_system_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Parent module does not belong to the same ERP system"
                )
            
            # Check for circular reference
            if ERPModuleService._would_create_circular_reference(db, module_id, module_update.parent_module_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This would create a circular reference in the module hierarchy"
                )
        
        # Update fields
        update_data = module_update.model_dump(exclude_unset=True, exclude_none=True)
        for field, value in update_data.items():
            setattr(module, field, value)
        
        db.commit()
        db.refresh(module)
        
        return module
    
    @staticmethod
    def delete_module(db: Session, module_id: str) -> bool:
        """Delete an ERP module."""
        module = ERPModuleService.get_module_or_404(db, module_id)
        
        # Check for child modules
        child_count = db.query(func.count(ERPModule.id)).filter(
            ERPModule.parent_module_id == module_id
        ).scalar() or 0
        
        if child_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete module with {child_count} child modules. Delete or reassign children first."
            )
        
        db.delete(module)
        db.commit()
        
        return True
    
    @staticmethod
    def get_module_children(db: Session, module_id: str) -> List[ERPModule]:
        """Get all direct children of a module."""
        return db.query(ERPModule).filter(
            ERPModule.parent_module_id == module_id
        ).order_by(ERPModule.module_code).all()
    
    @staticmethod
    def get_module_tree(db: Session, erp_system_id: Optional[str] = None) -> List[ERPModuleTreeNode]:
        """Get hierarchical tree of modules."""
        query = db.query(ERPModule)
        if erp_system_id:
            query = query.filter(ERPModule.erp_system_id == erp_system_id)
        
        all_modules = query.all()
        
        def build_tree_node(module: ERPModule) -> ERPModuleTreeNode:
            node = ERPModuleTreeNode(
                id=module.id,
                module_code=module.module_code,
                module_name=module.module_name,
                functional_area=module.functional_area,
                parent_module_id=module.parent_module_id,
                level=module.level,
                children=[]
            )
            
            children = [m for m in all_modules if m.parent_module_id == module.id]
            for child in children:
                node.children.append(build_tree_node(child))
            
            return node
        
        root_modules = [m for m in all_modules if m.parent_module_id is None]
        return [build_tree_node(m) for m in root_modules]
    
    @staticmethod
    def get_module_statistics(db: Session, module_id: str) -> dict:
        """Get ERP module statistics."""
        module = ERPModuleService.get_module_or_404(db, module_id)
        
        # Count child modules
        child_count = db.query(func.count(ERPModule.id)).filter(
            ERPModule.parent_module_id == module_id
        ).scalar() or 0
        
        return {
            "module_code": module.module_code,
            "module_name": module.module_name,
            "erp_system_name": module.erp_system.system_name if module.erp_system else None,
            "child_module_count": child_count,
            "is_active": module.is_active,
            "level": module.level
        }
    
    @staticmethod
    def _would_create_circular_reference(db: Session, module_id: str, new_parent_id: str) -> bool:
        """Check if setting a new parent would create a circular reference."""
        current_id = new_parent_id
        visited = set()
        
        while current_id:
            if current_id == module_id:
                return True
            
            if current_id in visited:
                return True
            
            visited.add(current_id)
            
            parent = db.query(ERPModule).filter(ERPModule.id == current_id).first()
            if not parent:
                break
            
            current_id = parent.parent_module_id
        
        return False
