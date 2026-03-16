"""
Entity Type Service
Business logic for entity type management including hierarchies.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from src.models.organization_models import EntityType, ERPModule
from schemas.entity_type import EntityTypeCreate, EntityTypeUpdate, EntityTypeTreeNode


class EntityTypeService:
    """Service for managing entity types."""
    
    @staticmethod
    def create_entity_type(
        db: Session,
        entity_type: EntityTypeCreate,
        user_id: str
    ) -> EntityType:
        """Create a new entity type."""
        # Check for duplicate entity_code
        existing = db.query(EntityType).filter(
            EntityType.entity_code == entity_type.entity_type_code
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Entity type with code '{entity_type.entity_type_code}' already exists"
            )
        
        # Validate ERP module if provided
        if entity_type.erp_module_id:
            module = db.query(ERPModule).filter(
                ERPModule.id == entity_type.erp_module_id
            ).first()
            if not module:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"ERP module with ID '{entity_type.erp_module_id}' not found"
                )
        
        # Validate parent entity type if provided
        if entity_type.parent_entity_type_id:
            parent = db.query(EntityType).filter(
                EntityType.id == entity_type.parent_entity_type_id
            ).first()
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent entity type with ID '{entity_type.parent_entity_type_id}' not found"
                )
        
        # Create entity type
        db_entity_type = EntityType(
            entity_code=entity_type.entity_type_code,
            entity_name=entity_type.entity_type_name,
            erp_module_id=entity_type.erp_module_id,
            parent_entity_type_id=entity_type.parent_entity_type_id,
            category=entity_type.category,
            domain=entity_type.domain,
            level=entity_type.level or 1,
            is_standalone=entity_type.is_standalone if entity_type.is_standalone is not None else True,
            description=entity_type.description,
            erp_object_name=entity_type.erp_object_name,
            fbdi_template_name=entity_type.fbdi_template_name,
            api_endpoint=entity_type.api_endpoint,
            expected_row_count_range=entity_type.expected_row_count_range,
            created_by=user_id,
            updated_by=user_id
        )
        
        db.add(db_entity_type)
        db.commit()
        db.refresh(db_entity_type)
        
        return db_entity_type
    
    @staticmethod
    def get_entity_type(db: Session, entity_type_id: str) -> Optional[EntityType]:
        """Get entity type by ID."""
        return db.query(EntityType).filter(EntityType.id == entity_type_id).first()
    
    @staticmethod
    def get_entity_type_by_code(db: Session, entity_code: str) -> Optional[EntityType]:
        """Get entity type by code."""
        return db.query(EntityType).filter(EntityType.entity_code == entity_code).first()
    
    @staticmethod
    def get_entity_type_or_404(db: Session, entity_type_id: str) -> EntityType:
        """Get entity type by ID or raise 404."""
        entity_type = EntityTypeService.get_entity_type(db, entity_type_id)
        if not entity_type:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Entity type with ID '{entity_type_id}' not found"
            )
        return entity_type
    
    @staticmethod
    def list_entity_types(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        erp_module_id: Optional[str] = None,
        parent_entity_type_id: Optional[str] = None,
        category: Optional[str] = None,
        domain: Optional[str] = None,
        level: Optional[int] = None,
        erp_system_id: Optional[str] = None
    ) -> tuple[List[EntityType], int]:
        """List entity types with optional filtering."""
        query = db.query(EntityType)

        # Filter by ERP system (join through erp_modules)
        if erp_system_id:
            query = query.join(ERPModule, EntityType.erp_module_id == ERPModule.id).filter(
                ERPModule.erp_system_id == erp_system_id
            )

        # Apply filters
        if erp_module_id:
            query = query.filter(EntityType.erp_module_id == erp_module_id)

        if parent_entity_type_id is not None:
            if isinstance(parent_entity_type_id, str) and (parent_entity_type_id.lower() == "null" or parent_entity_type_id == ""):
                query = query.filter(EntityType.parent_entity_type_id.is_(None))
            else:
                query = query.filter(EntityType.parent_entity_type_id == parent_entity_type_id)

        if category:
            query = query.filter(EntityType.category == category)

        if domain:
            query = query.filter(EntityType.domain == domain)

        if level is not None:
            query = query.filter(EntityType.level == level)
        
        # Get total count
        total = query.count()
        
        # Get paginated results ordered by entity_code
        entity_types = query.order_by(EntityType.entity_code).offset(skip).limit(limit).all()
        
        return entity_types, total
    
    @staticmethod
    def update_entity_type(
        db: Session,
        entity_type_id: str,
        entity_type_update: EntityTypeUpdate,
        user_id: str
    ) -> EntityType:
        """Update an existing entity type."""
        entity_type = EntityTypeService.get_entity_type_or_404(db, entity_type_id)
        
        # Check for duplicate entity_code if being updated
        if entity_type_update.entity_type_code and entity_type_update.entity_type_code != entity_type.entity_code:
            existing = db.query(EntityType).filter(
                EntityType.entity_code == entity_type_update.entity_type_code,
                EntityType.id != entity_type_id
            ).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Entity type with code '{entity_type_update.entity_type_code}' already exists"
                )
        
        # Validate ERP module if being updated
        if entity_type_update.erp_module_id is not None and entity_type_update.erp_module_id != "":
            module = db.query(ERPModule).filter(
                ERPModule.id == entity_type_update.erp_module_id
            ).first()
            if not module:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"ERP module with ID '{entity_type_update.erp_module_id}' not found"
                )
        
        # Validate parent entity type if being updated
        if entity_type_update.parent_entity_type_id is not None and entity_type_update.parent_entity_type_id != "":
            if entity_type_update.parent_entity_type_id == entity_type_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Entity type cannot be its own parent"
                )
            
            parent = db.query(EntityType).filter(
                EntityType.id == entity_type_update.parent_entity_type_id
            ).first()
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Parent entity type with ID '{entity_type_update.parent_entity_type_id}' not found"
                )
            
            # Check for circular reference
            if EntityTypeService._would_create_circular_reference(db, entity_type_id, entity_type_update.parent_entity_type_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This would create a circular reference in the entity type hierarchy"
                )
        
        # Update fields - handle entity_code and entity_name aliases
        update_data = entity_type_update.model_dump(exclude_unset=True, exclude_none=True)
        if 'entity_type_code' in update_data:
            entity_type.entity_code = update_data.pop('entity_type_code')
        if 'entity_type_name' in update_data:
            entity_type.entity_name = update_data.pop('entity_type_name')
        
        for field, value in update_data.items():
            setattr(entity_type, field, value)
        
        entity_type.updated_by = user_id
        
        db.commit()
        db.refresh(entity_type)
        
        return entity_type
    
    @staticmethod
    def delete_entity_type(db: Session, entity_type_id: str) -> bool:
        """Delete an entity type."""
        entity_type = EntityTypeService.get_entity_type_or_404(db, entity_type_id)
        
        # Check for child entity types
        child_count = db.query(func.count(EntityType.id)).filter(
            EntityType.parent_entity_type_id == entity_type_id
        ).scalar() or 0
        
        if child_count > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete entity type with {child_count} child entity types. Delete or reassign children first."
            )
        
        db.delete(entity_type)
        db.commit()
        
        return True
    
    @staticmethod
    def get_entity_type_children(db: Session, entity_type_id: str) -> List[EntityType]:
        """Get all direct children of an entity type."""
        return db.query(EntityType).filter(
            EntityType.parent_entity_type_id == entity_type_id
        ).order_by(EntityType.entity_code).all()
    
    @staticmethod
    def get_entity_type_tree(
        db: Session,
        erp_module_id: Optional[str] = None,
        erp_system_id: Optional[str] = None
    ) -> List[EntityTypeTreeNode]:
        """Get hierarchical tree of entity types."""
        query = db.query(EntityType)
        if erp_system_id:
            query = query.join(ERPModule, EntityType.erp_module_id == ERPModule.id).filter(
                ERPModule.erp_system_id == erp_system_id
            )
        if erp_module_id:
            query = query.filter(EntityType.erp_module_id == erp_module_id)
        
        all_entity_types = query.all()
        
        def build_tree_node(entity_type: EntityType) -> EntityTypeTreeNode:
            node = EntityTypeTreeNode(
                id=entity_type.id,
                entity_code=entity_type.entity_code,
                entity_name=entity_type.entity_name,
                category=entity_type.category,
                domain=entity_type.domain,
                parent_entity_type_id=entity_type.parent_entity_type_id,
                level=entity_type.level,
                children=[]
            )
            
            children = [et for et in all_entity_types if et.parent_entity_type_id == entity_type.id]
            for child in children:
                node.children.append(build_tree_node(child))
            
            return node
        
        root_entity_types = [et for et in all_entity_types if et.parent_entity_type_id is None]
        return [build_tree_node(et) for et in root_entity_types]
    
    @staticmethod
    def get_entity_type_statistics(db: Session, entity_type_id: str) -> dict:
        """Get entity type statistics."""
        entity_type = EntityTypeService.get_entity_type_or_404(db, entity_type_id)
        
        # Count child entity types
        child_count = db.query(func.count(EntityType.id)).filter(
            EntityType.parent_entity_type_id == entity_type_id
        ).scalar() or 0
        
        return {
            "entity_code": entity_type.entity_code,
            "entity_name": entity_type.entity_name,
            "category": entity_type.category,
            "domain": entity_type.domain,
            "child_entity_count": child_count,
            "is_standalone": entity_type.is_standalone,
            "level": entity_type.level
        }
    
    @staticmethod
    def _would_create_circular_reference(db: Session, entity_type_id: str, new_parent_id: str) -> bool:
        """Check if setting a new parent would create a circular reference."""
        current_id = new_parent_id
        visited = set()
        
        while current_id:
            if current_id == entity_type_id:
                return True
            
            if current_id in visited:
                return True
            
            visited.add(current_id)
            
            parent = db.query(EntityType).filter(EntityType.id == current_id).first()
            if not parent:
                break
            
            current_id = parent.parent_entity_type_id
        
        return False
