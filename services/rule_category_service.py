"""
Rule Category Service
Handles all business logic for rule categories
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, func

from src.models.rule_category_model import RuleCategory
from src.models.rule_model import Rule
from schemas.rules_engine_schemas import (
    RuleCategoryCreate,
    RuleCategoryUpdate,
    RuleCategoryResponse
)


class RuleCategoryService:
    """Service for managing rule categories"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Read Operations
    # ========================================================================
    
    def list_categories(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        module: Optional[str] = None
    ) -> List[RuleCategory]:
        """
        List all rule categories with optional filters
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            is_active: Filter by active status
            module: Filter by module name
            
        Returns:
            List of RuleCategory objects
        """
        query = select(RuleCategory)
        
        # Apply filters
        if is_active is not None:
            query = query.where(RuleCategory.is_active == is_active)
        
        if module:
            query = query.where(RuleCategory.module == module)
        
        # Order by display order
        query = query.order_by(RuleCategory.display_order, RuleCategory.category_name)
        
        # Apply pagination
        query = query.offset(skip).limit(limit)
        
        result = self.db.execute(query)
        return result.scalars().all()
    
    def get_category(self, category_id: UUID) -> Optional[RuleCategory]:
        """
        Get a single rule category by ID
        
        Args:
            category_id: UUID of the category
            
        Returns:
            RuleCategory object or None if not found
        """
        return self.db.query(RuleCategory).filter(
            RuleCategory.id == category_id
        ).first()
    
    def get_category_by_code(self, category_code: str) -> Optional[RuleCategory]:
        """
        Get a rule category by code
        
        Args:
            category_code: Category code (e.g., 'ADDR', 'CUST')
            
        Returns:
            RuleCategory object or None if not found
        """
        return self.db.query(RuleCategory).filter(
            RuleCategory.category_code == category_code
        ).first()
    
    def get_categories_by_module(self, module: str) -> List[RuleCategory]:
        """
        Get all categories for a specific module
        
        Args:
            module: Module name (e.g., 'AddrAI', 'CustomerAI')
            
        Returns:
            List of RuleCategory objects
        """
        return self.db.query(RuleCategory).filter(
            RuleCategory.module == module,
            RuleCategory.is_active == True
        ).order_by(RuleCategory.display_order).all()
    
    def get_category_with_rule_count(self, category_id: UUID) -> Dict[str, Any]:
        """
        Get category with rule count
        
        Args:
            category_id: UUID of the category
            
        Returns:
            Dictionary with category and rule count
        """
        category = self.get_category(category_id)
        if not category:
            return None
        
        rule_count = self.db.query(func.count(Rule.id)).filter(
            Rule.category_id == category_id
        ).scalar()
        
        result = category.to_dict()
        result['rule_count'] = rule_count
        
        return result
    
    # ========================================================================
    # Create Operations
    # ========================================================================
    
    def create_category(
        self,
        category_data: RuleCategoryCreate,
        created_by: Optional[str] = None
    ) -> RuleCategory:
        """
        Create a new rule category
        
        Args:
            category_data: Category creation data
            created_by: Username of creator
            
        Returns:
            Created RuleCategory object
            
        Raises:
            IntegrityError: If category code already exists
        """
        # Check if category code already exists
        existing = self.get_category_by_code(category_data.category_code)
        if existing:
            raise IntegrityError(
                f"Category with code '{category_data.category_code}' already exists",
                None,
                None
            )
        
        # Create new category
        category = RuleCategory(
            category_code=category_data.category_code,
            category_name=category_data.category_name,
            module=category_data.module,
            description=category_data.description,
            display_order=category_data.display_order,
            is_active=category_data.is_active,
            created_by=created_by,
            updated_by=created_by
        )
        
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        
        return category
    
    # ========================================================================
    # Update Operations
    # ========================================================================
    
    def update_category(
        self,
        category_id: UUID,
        category_data: RuleCategoryUpdate,
        updated_by: Optional[str] = None
    ) -> Optional[RuleCategory]:
        """
        Update an existing rule category
        
        Args:
            category_id: UUID of the category
            category_data: Update data
            updated_by: Username of updater
            
        Returns:
            Updated RuleCategory object or None if not found
        """
        category = self.get_category(category_id)
        if not category:
            return None
        
        # Update fields if provided
        update_data = category_data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(category, field, value)
        
        category.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(category)
        
        return category
    
    def activate_category(
        self,
        category_id: UUID,
        updated_by: Optional[str] = None
    ) -> Optional[RuleCategory]:
        """
        Activate a category
        
        Args:
            category_id: UUID of the category
            updated_by: Username of updater
            
        Returns:
            Updated RuleCategory object or None if not found
        """
        category = self.get_category(category_id)
        if not category:
            return None
        
        category.is_active = True
        category.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(category)
        
        return category
    
    def deactivate_category(
        self,
        category_id: UUID,
        updated_by: Optional[str] = None
    ) -> Optional[RuleCategory]:
        """
        Deactivate a category
        
        Args:
            category_id: UUID of the category
            updated_by: Username of updater
            
        Returns:
            Updated RuleCategory object or None if not found
        """
        category = self.get_category(category_id)
        if not category:
            return None
        
        category.is_active = False
        category.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(category)
        
        return category
    
    # ========================================================================
    # Delete Operations
    # ========================================================================
    
    def delete_category(self, category_id: UUID) -> bool:
        """
        Delete a rule category
        
        Args:
            category_id: UUID of the category
            
        Returns:
            True if deleted, False if not found
            
        Note:
            This will cascade delete all rules in this category
        """
        category = self.get_category(category_id)
        if not category:
            return False
        
        # Check if category has rules
        rule_count = self.db.query(func.count(Rule.id)).filter(
            Rule.category_id == category_id
        ).scalar()
        
        if rule_count > 0:
            raise IntegrityError(
                f"Cannot delete category with {rule_count} rules. Delete rules first or use CASCADE.",
                None,
                None
            )
        
        self.db.delete(category)
        self.db.commit()
        
        return True
    
    # ========================================================================
    # Utility Operations
    # ========================================================================
    
    def get_category_rules(
        self,
        category_id: UUID,
        status: Optional[str] = None
    ) -> List[Rule]:
        """
        Get all rules for a category
        
        Args:
            category_id: UUID of the category
            status: Optional status filter (ACTIVE, DRAFT, etc.)
            
        Returns:
            List of Rule objects
        """
        query = self.db.query(Rule).filter(Rule.category_id == category_id)
        
        if status:
            query = query.filter(Rule.status == status)
        
        return query.order_by(Rule.priority).all()
    
    def reorder_categories(
        self,
        category_orders: Dict[UUID, int],
        updated_by: Optional[str] = None
    ) -> List[RuleCategory]:
        """
        Reorder categories by updating display_order
        
        Args:
            category_orders: Dict mapping category_id to new display_order
            updated_by: Username of updater
            
        Returns:
            List of updated RuleCategory objects
        """
        updated_categories = []
        
        for category_id, new_order in category_orders.items():
            category = self.get_category(category_id)
            if category:
                category.display_order = new_order
                category.updated_by = updated_by
                updated_categories.append(category)
        
        self.db.commit()
        
        for category in updated_categories:
            self.db.refresh(category)
        
        return updated_categories
    
    def get_category_statistics(self) -> List[Dict[str, Any]]:
        """
        Get statistics for all categories
        
        Returns:
            List of dicts with category stats
        """
        from sqlalchemy import case
        
        query = self.db.query(
            RuleCategory,
            func.count(Rule.id).label('total_rules'),
            func.count(case((Rule.status == 'ACTIVE', 1))).label('active_rules'),
            func.count(case((Rule.status == 'DRAFT', 1))).label('draft_rules')
        ).outerjoin(
            Rule, RuleCategory.id == Rule.category_id
        ).group_by(
            RuleCategory.id
        ).order_by(
            RuleCategory.display_order
        )
        
        results = []
        for category, total, active, draft in query.all():
            results.append({
                'category': category.to_dict(),
                'total_rules': total,
                'active_rules': active,
                'draft_rules': draft
            })
        
        return results
