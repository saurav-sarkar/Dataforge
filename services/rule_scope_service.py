"""
Rule Scope Service
Handles all business logic for rule scopes (GLOBAL, COUNTRY, REGION, OPCO)
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, func

from src.models.rule_scope_model import RuleScope
from src.models.rule_model import Rule
from schemas.rules_engine_schemas import (
    RuleScopeCreate,
    RuleScopeUpdate,
    RuleScopeResponse
)


class RuleScopeService:
    """Service for managing rule scopes"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Read Operations
    # ========================================================================
    
    def list_scopes(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        scope_type: Optional[str] = None,
        country_code: Optional[str] = None
    ) -> List[RuleScope]:
        """
        List all rule scopes with optional filters
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            is_active: Filter by active status
            scope_type: Filter by scope type (GLOBAL, COUNTRY, REGION, OPCO)
            country_code: Filter by country code
            
        Returns:
            List of RuleScope objects
        """
        query = select(RuleScope)
        
        # Apply filters
        if is_active is not None:
            query = query.where(RuleScope.is_active == is_active)
        
        if scope_type:
            query = query.where(RuleScope.scope_type == scope_type)
        
        if country_code:
            query = query.where(RuleScope.country_code == country_code)
        
        # Order: GLOBAL first, then by country code
        query = query.order_by(
            RuleScope.scope_type.desc(),  # GLOBAL first (G > C alphabetically)
            RuleScope.scope_code
        )
        
        # Apply pagination
        query = query.offset(skip).limit(limit)
        
        result = self.db.execute(query)
        return result.scalars().all()
    
    def get_scope(self, scope_id: UUID) -> Optional[RuleScope]:
        """
        Get a single rule scope by ID
        
        Args:
            scope_id: UUID of the scope
            
        Returns:
            RuleScope object or None if not found
        """
        return self.db.query(RuleScope).filter(
            RuleScope.id == scope_id
        ).first()
    
    def get_scope_by_code(self, scope_code: str) -> Optional[RuleScope]:
        """
        Get a rule scope by code
        
        Args:
            scope_code: Scope code (e.g., 'GLOBAL', 'US', 'CA')
            
        Returns:
            RuleScope object or None if not found
        """
        return self.db.query(RuleScope).filter(
            RuleScope.scope_code == scope_code
        ).first()
    
    def get_global_scope(self) -> Optional[RuleScope]:
        """
        Get the GLOBAL scope
        
        Returns:
            GLOBAL RuleScope object or None if not found
        """
        return self.db.query(RuleScope).filter(
            RuleScope.scope_type == 'GLOBAL'
        ).first()
    
    def get_country_scopes(self) -> List[RuleScope]:
        """
        Get all country-level scopes
        
        Returns:
            List of COUNTRY RuleScope objects
        """
        return self.db.query(RuleScope).filter(
            RuleScope.scope_type == 'COUNTRY',
            RuleScope.is_active == True
        ).order_by(RuleScope.scope_code).all()
    
    def get_scope_by_country(self, country_code: str) -> Optional[RuleScope]:
        """
        Get scope for a specific country
        
        Args:
            country_code: 2-letter country code (e.g., 'US', 'CA')
            
        Returns:
            RuleScope object or None if not found
        """
        return self.db.query(RuleScope).filter(
            RuleScope.country_code == country_code,
            RuleScope.is_active == True
        ).first()
    
    def get_scope_with_rule_count(self, scope_id: UUID) -> Dict[str, Any]:
        """
        Get scope with rule count
        
        Args:
            scope_id: UUID of the scope
            
        Returns:
            Dictionary with scope and rule count
        """
        scope = self.get_scope(scope_id)
        if not scope:
            return None
        
        rule_count = self.db.query(func.count(Rule.id)).filter(
            Rule.scope_id == scope_id
        ).scalar()
        
        result = scope.to_dict()
        result['rule_count'] = rule_count
        
        return result
    
    # ========================================================================
    # Create Operations
    # ========================================================================
    
    def create_scope(
        self,
        scope_data: RuleScopeCreate
    ) -> RuleScope:
        """
        Create a new rule scope
        
        Args:
            scope_data: Scope creation data
            
        Returns:
            Created RuleScope object
            
        Raises:
            IntegrityError: If scope code already exists
            ValueError: If validation fails
        """
        # Check if scope code already exists
        existing = self.get_scope_by_code(scope_data.scope_code)
        if existing:
            raise IntegrityError(
                f"Scope with code '{scope_data.scope_code}' already exists",
                None,
                None
            )
        
        # Validate scope type and country code
        if scope_data.scope_type == 'COUNTRY' and not scope_data.country_code:
            raise ValueError("Country code is required for COUNTRY scope type")
        
        if scope_data.scope_type == 'GLOBAL' and scope_data.country_code:
            raise ValueError("Country code should not be set for GLOBAL scope type")
        
        # Create new scope
        scope = RuleScope(
            scope_code=scope_data.scope_code,
            scope_name=scope_data.scope_name,
            scope_type=scope_data.scope_type,
            country_code=scope_data.country_code,
            description=scope_data.description,
            is_active=scope_data.is_active
        )
        
        self.db.add(scope)
        self.db.commit()
        self.db.refresh(scope)
        
        return scope
    
    # ========================================================================
    # Update Operations
    # ========================================================================
    
    def update_scope(
        self,
        scope_id: UUID,
        scope_data: RuleScopeUpdate
    ) -> Optional[RuleScope]:
        """
        Update an existing rule scope
        
        Args:
            scope_id: UUID of the scope
            scope_data: Update data
            
        Returns:
            Updated RuleScope object or None if not found
        """
        scope = self.get_scope(scope_id)
        if not scope:
            return None
        
        # Update fields if provided
        update_data = scope_data.model_dump(exclude_unset=True)
        
        # Validate if scope_type or country_code is being updated
        new_scope_type = update_data.get('scope_type', scope.scope_type)
        new_country_code = update_data.get('country_code', scope.country_code)
        
        if new_scope_type == 'COUNTRY' and not new_country_code:
            raise ValueError("Country code is required for COUNTRY scope type")
        
        if new_scope_type == 'GLOBAL' and new_country_code:
            raise ValueError("Country code should not be set for GLOBAL scope type")
        
        for field, value in update_data.items():
            setattr(scope, field, value)
        
        self.db.commit()
        self.db.refresh(scope)
        
        return scope
    
    def activate_scope(self, scope_id: UUID) -> Optional[RuleScope]:
        """
        Activate a scope
        
        Args:
            scope_id: UUID of the scope
            
        Returns:
            Updated RuleScope object or None if not found
        """
        scope = self.get_scope(scope_id)
        if not scope:
            return None
        
        scope.is_active = True
        
        self.db.commit()
        self.db.refresh(scope)
        
        return scope
    
    def deactivate_scope(self, scope_id: UUID) -> Optional[RuleScope]:
        """
        Deactivate a scope
        
        Args:
            scope_id: UUID of the scope
            
        Returns:
            Updated RuleScope object or None if not found
        """
        scope = self.get_scope(scope_id)
        if not scope:
            return None
        
        scope.is_active = False
        
        self.db.commit()
        self.db.refresh(scope)
        
        return scope
    
    # ========================================================================
    # Delete Operations
    # ========================================================================
    
    def delete_scope(self, scope_id: UUID) -> bool:
        """
        Delete a rule scope
        
        Args:
            scope_id: UUID of the scope
            
        Returns:
            True if deleted, False if not found
            
        Note:
            This will cascade delete all rules in this scope
        """
        scope = self.get_scope(scope_id)
        if not scope:
            return False
        
        # Check if scope has rules
        rule_count = self.db.query(func.count(Rule.id)).filter(
            Rule.scope_id == scope_id
        ).scalar()
        
        if rule_count > 0:
            raise IntegrityError(
                f"Cannot delete scope with {rule_count} rules. Delete rules first or use CASCADE.",
                None,
                None
            )
        
        self.db.delete(scope)
        self.db.commit()
        
        return True
    
    # ========================================================================
    # Utility Operations
    # ========================================================================
    
    def get_scope_rules(
        self,
        scope_id: UUID,
        status: Optional[str] = None
    ) -> List[Rule]:
        """
        Get all rules for a scope
        
        Args:
            scope_id: UUID of the scope
            status: Optional status filter (ACTIVE, DRAFT, etc.)
            
        Returns:
            List of Rule objects
        """
        query = self.db.query(Rule).filter(Rule.scope_id == scope_id)
        
        if status:
            query = query.filter(Rule.status == status)
        
        return query.order_by(Rule.priority).all()
    
    def get_applicable_scopes_for_country(
        self,
        country_code: str
    ) -> List[RuleScope]:
        """
        Get all applicable scopes for a country (GLOBAL + country-specific)
        
        Args:
            country_code: 2-letter country code
            
        Returns:
            List of RuleScope objects (GLOBAL + country-specific)
        """
        scopes = self.db.query(RuleScope).filter(
            RuleScope.is_active == True,
            (
                (RuleScope.scope_type == 'GLOBAL') |
                (RuleScope.country_code == country_code)
            )
        ).order_by(RuleScope.scope_type.desc(),  # GLOBAL first (desc: G > C)
            RuleScope.scope_code
        ).all()
        
        return scopes
    
    def get_scope_statistics(self) -> List[Dict[str, Any]]:
        """
        Get statistics for all scopes
        
        Returns:
            List of dicts with scope stats
        """
        from sqlalchemy import case
        
        query = self.db.query(
            RuleScope,
            func.count(Rule.id).label('total_rules'),
            func.count(case((Rule.status == 'ACTIVE', 1))).label('active_rules'),
            func.count(case((Rule.status == 'DRAFT', 1))).label('draft_rules')
        ).outerjoin(
            Rule, RuleScope.id == Rule.scope_id
        ).group_by(
            RuleScope.id
        ).order_by(
            RuleScope.scope_type,
            RuleScope.scope_code
        )
        
        results = []
        for scope, total, active, draft in query.all():
            results.append({
                'scope': scope.to_dict(),
                'total_rules': total,
                'active_rules': active,
                'draft_rules': draft
            })
        
        return results
    
    def get_scopes_by_type(self, scope_type: str) -> List[RuleScope]:
        """
        Get all scopes of a specific type
        
        Args:
            scope_type: GLOBAL, COUNTRY, REGION, or OPCO
            
        Returns:
            List of RuleScope objects
        """
        return self.db.query(RuleScope).filter(
            RuleScope.scope_type == scope_type,
            RuleScope.is_active == True
        ).order_by(RuleScope.scope_code).all()





