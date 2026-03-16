"""
Rule Service
Main service for managing rules - CRUD operations, validation, and bulk import
"""
from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID
from datetime import date, datetime
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, func, or_, and_, String

from src.models.rule_model import Rule
from src.models.rule_category_model import RuleCategory
from src.models.rule_scope_model import RuleScope
from src.models.rules_engine_models import RuleDependency, ProjectRule
from schemas.rules_engine_schemas import (
    RuleCreate,
    RuleUpdate,
    RuleResponse,
    ValidationResult,
    BulkImportRule,
    BulkImportResult
)


class RuleService:
    """Service for managing rules"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Read Operations
    # ========================================================================
    
    def list_rules(
        self,
        skip: int = 0,
        limit: int = 100,
        category_id: Optional[UUID] = None,
        scope_id: Optional[UUID] = None,
        status: Optional[str] = None,
        rule_type: Optional[str] = None,
        erp_system: Optional[str] = None,
        entity_type: Optional[str] = None,
        tags: Optional[List[str]] = None,
        search: Optional[str] = None,
        include_relationships: bool = True,
        pipeline_stage: Optional[str] = None,
        project_id: Optional[UUID] = None,
    ) -> Tuple[List[Rule], int]:
        """
        List all rules with optional filters

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            category_id: Filter by category
            scope_id: Filter by scope
            status: Filter by status (ACTIVE, DRAFT, etc.)
            rule_type: Filter by rule type
            erp_system: Filter by applicable ERP system
            entity_type: Filter by applicable entity type
            tags: Filter by tags
            search: Text search across code, name, description
            include_relationships: Include category and scope in query

        Returns:
            Tuple of (list of Rule objects, total count)
        """
        query = self.db.query(Rule)

        # Include relationships for better performance
        if include_relationships:
            query = query.options(
                joinedload(Rule.category),
                joinedload(Rule.scope)
            )

        # Apply filters
        if category_id:
            query = query.filter(Rule.category_id == category_id)

        if scope_id:
            query = query.filter(Rule.scope_id == scope_id)

        if status:
            query = query.filter(Rule.status == status)

        if rule_type:
            query = query.filter(Rule.rule_type == rule_type)

        if erp_system:
            # JSON-compatible filter: check if value exists in JSON array
            query = query.filter(
                or_(
                    Rule.applicable_erp_systems == None,
                    Rule.applicable_erp_systems.cast(String).like(f'%"{erp_system}"%')
                )
            )

        if entity_type:
            # JSON-compatible filter: check if value exists in JSON array
            query = query.filter(
                or_(
                    Rule.applicable_entity_types == None,
                    Rule.applicable_entity_types.cast(String).like(f'%"{entity_type}"%')
                )
            )

        if tags:
            # JSON-compatible filter: check if value exists in JSON array
            for tag in tags:
                query = query.filter(Rule.tags.cast(String).like(f'%"{tag}"%'))

        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Rule.rule_code.ilike(search_term),
                    Rule.rule_name.ilike(search_term),
                    Rule.description.ilike(search_term),
                )
            )

        if pipeline_stage:
            query = query.filter(Rule.pipeline_stage == pipeline_stage)

        if project_id:
            # Only return rules assigned to this project via project_rules
            query = query.filter(
                Rule.id.in_(
                    self.db.query(ProjectRule.rule_id).filter(
                        ProjectRule.project_id == project_id,
                        ProjectRule.is_enabled == True,
                    )
                )
            )

        # Get total count before pagination
        total = query.count()

        # Order by priority and execution order
        query = query.order_by(Rule.priority, Rule.execution_order)

        # Apply pagination
        query = query.offset(skip).limit(limit)

        return query.all(), total
    
    def get_rule(
        self,
        rule_id: UUID,
        include_relationships: bool = True
    ) -> Optional[Rule]:
        """
        Get a single rule by ID
        
        Args:
            rule_id: UUID of the rule
            include_relationships: Include category and scope
            
        Returns:
            Rule object or None if not found
        """
        query = self.db.query(Rule).filter(Rule.id == rule_id)
        
        if include_relationships:
            query = query.options(
                joinedload(Rule.category),
                joinedload(Rule.scope)
            )
        
        return query.first()
    
    def get_rule_by_code(
        self,
        rule_code: str,
        include_relationships: bool = True
    ) -> Optional[Rule]:
        """
        Get a rule by code
        
        Args:
            rule_code: Rule code (e.g., 'ADDR-G-001')
            include_relationships: Include category and scope
            
        Returns:
            Rule object or None if not found
        """
        query = self.db.query(Rule).filter(Rule.rule_code == rule_code)
        
        if include_relationships:
            query = query.options(
                joinedload(Rule.category),
                joinedload(Rule.scope)
            )
        
        return query.first()
    
    def get_rules_by_category(
        self,
        category_code: str,
        status: Optional[str] = 'ACTIVE'
    ) -> List[Rule]:
        """
        Get all rules for a category
        
        Args:
            category_code: Category code (e.g., 'ADDR')
            status: Filter by status (default: ACTIVE)
            
        Returns:
            List of Rule objects
        """
        category = self.db.query(RuleCategory).filter(
            RuleCategory.category_code == category_code
        ).first()
        
        if not category:
            return []
        
        query = self.db.query(Rule).filter(Rule.category_id == category.id)
        
        if status:
            query = query.filter(Rule.status == status)
        
        return query.order_by(Rule.priority, Rule.execution_order).all()
    
    def get_rules_by_scope(
        self,
        scope_code: str,
        status: Optional[str] = 'ACTIVE'
    ) -> List[Rule]:
        """
        Get all rules for a scope
        
        Args:
            scope_code: Scope code (e.g., 'US', 'GLOBAL')
            status: Filter by status (default: ACTIVE)
            
        Returns:
            List of Rule objects
        """
        scope = self.db.query(RuleScope).filter(
            RuleScope.scope_code == scope_code
        ).first()
        
        if not scope:
            return []
        
        query = self.db.query(Rule).filter(Rule.scope_id == scope.id)
        
        if status:
            query = query.filter(Rule.status == status)
        
        return query.order_by(Rule.priority, Rule.execution_order).all()
    
    def get_applicable_rules(
        self,
        category_code: str,
        country_code: Optional[str] = None,
        erp_system: Optional[str] = None,
        entity_type: Optional[str] = None,
        status: str = 'ACTIVE'
    ) -> List[Rule]:
        """
        Get all applicable rules for a given context
        
        Args:
            category_code: Category code (e.g., 'ADDR')
            country_code: Country code for scope filtering
            erp_system: ERP system filter
            entity_type: Entity type filter
            status: Status filter (default: ACTIVE)
            
        Returns:
            List of applicable Rule objects ordered by priority
        """
        # Get category
        category = self.db.query(RuleCategory).filter(
            RuleCategory.category_code == category_code
        ).first()
        
        if not category:
            return []
        
        # Build query
        query = self.db.query(Rule).join(RuleScope).filter(
            Rule.category_id == category.id,
            Rule.status == status
        )
        
        # Scope filtering: GLOBAL + country-specific
        if country_code:
            query = query.filter(
                or_(
                    RuleScope.scope_type == 'GLOBAL',
                    RuleScope.country_code == country_code
                )
            )
        else:
            query = query.filter(RuleScope.scope_type == 'GLOBAL')
        
        # ERP system filter
        if erp_system:
            # JSON-compatible filter: check if value exists in JSON array
            query = query.filter(
                or_(
                    Rule.applicable_erp_systems == None,
                    Rule.applicable_erp_systems.cast(String).like(f'%"{erp_system}"%')
                )
            )
        
        # Entity type filter
        if entity_type:
            # JSON-compatible filter: check if value exists in JSON array
            query = query.filter(
                or_(
                    Rule.applicable_entity_types == None,
                    Rule.applicable_entity_types.cast(String).like(f'%"{entity_type}"%')
                )
            )
        
        # Check effective dates
        today = date.today()
        query = query.filter(
            or_(
                Rule.effective_from == None,
                Rule.effective_from <= today
            ),
            or_(
                Rule.effective_to == None,
                Rule.effective_to >= today
            )
        )
        
        # Order by priority
        return query.order_by(Rule.priority, Rule.execution_order).all()
    
    # ========================================================================
    # Create Operations
    # ========================================================================
    
    def create_rule(
        self,
        rule_data: RuleCreate,
        created_by: Optional[str] = None,
        validate: bool = True
    ) -> Rule:
        """
        Create a new rule
        
        Args:
            rule_data: Rule creation data
            created_by: Username of creator
            validate: Whether to validate rule definition
            
        Returns:
            Created Rule object
            
        Raises:
            IntegrityError: If rule code already exists
            ValueError: If validation fails
        """
        # Check if rule code already exists
        existing = self.get_rule_by_code(rule_data.rule_code)
        if existing:
            raise IntegrityError(
                f"Rule with code '{rule_data.rule_code}' already exists",
                None,
                None
            )
        
        # Validate category exists
        category = self.db.query(RuleCategory).filter(
            RuleCategory.id == rule_data.category_id
        ).first()
        if not category:
            raise ValueError(f"Category with ID {rule_data.category_id} not found")
        
        # Validate scope exists
        scope = self.db.query(RuleScope).filter(
            RuleScope.id == rule_data.scope_id
        ).first()
        if not scope:
            raise ValueError(f"Scope with ID {rule_data.scope_id} not found")
        
        # Validate rule definition if requested
        if validate:
            validation_result = self.validate_rule_definition(
                rule_data.rule_type,
                rule_data.rule_definition
            )
            if not validation_result.is_valid:
                raise ValueError(f"Rule definition validation failed: {validation_result.errors}")
        
        # Create new rule
        rule = Rule(
            rule_code=rule_data.rule_code,
            rule_name=rule_data.rule_name,
            category_id=rule_data.category_id,
            scope_id=rule_data.scope_id,
            description=rule_data.description,
            example_before=rule_data.example_before,
            example_after=rule_data.example_after,
            reason=rule_data.reason,
            rule_type=rule_data.rule_type,
            rule_definition=rule_data.rule_definition,
            priority=rule_data.priority,
            execution_order=rule_data.execution_order,
            is_blocking=rule_data.is_blocking,
            status=rule_data.status,
            version=rule_data.version,
            effective_from=rule_data.effective_from,
            effective_to=rule_data.effective_to,
            applicable_erp_systems=rule_data.applicable_erp_systems,
            applicable_entity_types=rule_data.applicable_entity_types,
            tags=rule_data.tags,
            business_owner=rule_data.business_owner,
            technical_owner=rule_data.technical_owner,
            created_by=created_by,
            updated_by=created_by
        )
        
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        
        return rule
    
    # ========================================================================
    # Update Operations
    # ========================================================================
    
    def update_rule(
        self,
        rule_id: UUID,
        rule_data: RuleUpdate,
        updated_by: Optional[str] = None,
        validate: bool = True
    ) -> Optional[Rule]:
        """
        Update an existing rule
        
        Args:
            rule_id: UUID of the rule
            rule_data: Update data
            updated_by: Username of updater
            validate: Whether to validate rule definition
            
        Returns:
            Updated Rule object or None if not found
        """
        rule = self.get_rule(rule_id)
        if not rule:
            return None
        
        # Update fields if provided
        update_data = rule_data.model_dump(exclude_unset=True)
        
        # Validate rule definition if changed
        if validate and 'rule_definition' in update_data:
            rule_type = update_data.get('rule_type', rule.rule_type)
            validation_result = self.validate_rule_definition(
                rule_type,
                update_data['rule_definition']
            )
            if not validation_result.is_valid:
                raise ValueError(f"Rule definition validation failed: {validation_result.errors}")
        
        for field, value in update_data.items():
            setattr(rule, field, value)
        
        rule.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(rule)
        
        return rule
    
    def update_rule_status(
        self,
        rule_id: UUID,
        new_status: str,
        updated_by: Optional[str] = None
    ) -> Optional[Rule]:
        """
        Update rule status
        
        Args:
            rule_id: UUID of the rule
            new_status: New status (DRAFT, ACTIVE, INACTIVE, DEPRECATED)
            updated_by: Username of updater
            
        Returns:
            Updated Rule object or None if not found
        """
        if new_status not in ['DRAFT', 'ACTIVE', 'INACTIVE', 'DEPRECATED']:
            raise ValueError(f"Invalid status: {new_status}")
        
        rule = self.get_rule(rule_id)
        if not rule:
            return None
        
        rule.status = new_status
        rule.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(rule)
        
        return rule
    
    def activate_rule(
        self,
        rule_id: UUID,
        updated_by: Optional[str] = None
    ) -> Optional[Rule]:
        """Activate a rule"""
        return self.update_rule_status(rule_id, 'ACTIVE', updated_by)
    
    def deactivate_rule(
        self,
        rule_id: UUID,
        updated_by: Optional[str] = None
    ) -> Optional[Rule]:
        """Deactivate a rule"""
        return self.update_rule_status(rule_id, 'INACTIVE', updated_by)
    
    def draft_rule(
        self,
        rule_id: UUID,
        updated_by: Optional[str] = None
    ) -> Optional[Rule]:
        """Set rule to draft"""
        return self.update_rule_status(rule_id, 'DRAFT', updated_by)
    
    # ========================================================================
    # Delete Operations
    # ========================================================================
    
    def delete_rule(self, rule_id: UUID) -> bool:
        """
        Delete a rule
        
        Args:
            rule_id: UUID of the rule
            
        Returns:
            True if deleted, False if not found
        """
        rule = self.get_rule(rule_id)
        if not rule:
            return False
        
        self.db.delete(rule)
        self.db.commit()
        
        return True
    
    def duplicate_rule(
        self,
        rule_id: UUID,
        new_rule_code: str,
        created_by: Optional[str] = None
    ) -> Optional[Rule]:
        """
        Duplicate an existing rule with a new code
        
        Args:
            rule_id: UUID of the rule to duplicate
            new_rule_code: Code for the new rule
            created_by: Username of creator
            
        Returns:
            New Rule object or None if original not found
        """
        original_rule = self.get_rule(rule_id)
        if not original_rule:
            return None
        
        # Check if new code already exists
        existing = self.get_rule_by_code(new_rule_code)
        if existing:
            raise IntegrityError(
                f"Rule with code '{new_rule_code}' already exists",
                None,
                None
            )
        
        # Create duplicate
        new_rule = Rule(
            rule_code=new_rule_code,
            rule_name=f"{original_rule.rule_name} (Copy)",
            category_id=original_rule.category_id,
            scope_id=original_rule.scope_id,
            description=original_rule.description,
            example_before=original_rule.example_before,
            example_after=original_rule.example_after,
            reason=original_rule.reason,
            rule_type=original_rule.rule_type,
            rule_definition=original_rule.rule_definition.copy(),
            priority=original_rule.priority,
            execution_order=original_rule.execution_order,
            is_blocking=original_rule.is_blocking,
            status='DRAFT',  # New rules start as draft
            version='1.0',
            applicable_erp_systems=original_rule.applicable_erp_systems.copy() if original_rule.applicable_erp_systems else None,
            applicable_entity_types=original_rule.applicable_entity_types.copy() if original_rule.applicable_entity_types else None,
            tags=original_rule.tags.copy() if original_rule.tags else None,
            business_owner=original_rule.business_owner,
            technical_owner=original_rule.technical_owner,
            created_by=created_by,
            updated_by=created_by
        )
        
        self.db.add(new_rule)
        self.db.commit()
        self.db.refresh(new_rule)
        
        return new_rule
    
    # ========================================================================
    # Validation Operations
    # ========================================================================
    
    def validate_rule_definition(
        self,
        rule_type: str,
        rule_definition: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validate rule definition based on rule type
        
        Args:
            rule_type: Type of rule (REGEX, FUNCTION, VALIDATION, etc.)
            rule_definition: Rule definition to validate
            
        Returns:
            ValidationResult object
        """
        errors = []
        warnings = []
        
        # Validate based on rule type
        if rule_type == 'REGEX':
            if 'pattern' not in rule_definition:
                errors.append("REGEX rules must have 'pattern' in definition")
            if 'replacement' not in rule_definition:
                warnings.append("REGEX rules should have 'replacement' in definition")
        
        elif rule_type == 'FUNCTION':
            if 'function_name' not in rule_definition and 'function' not in rule_definition:
                errors.append("FUNCTION rules must have 'function_name' or 'function' in definition")
        
        elif rule_type == 'VALIDATION':
            if 'patterns' not in rule_definition and 'required_fields' not in rule_definition:
                errors.append("VALIDATION rules must have 'patterns' or 'required_fields' in definition")
        
        elif rule_type == 'LOOKUP':
            if 'lookup_table' not in rule_definition:
                errors.append("LOOKUP rules must have 'lookup_table' in definition")
        
        elif rule_type == 'API':
            if 'endpoint' not in rule_definition and 'url' not in rule_definition:
                errors.append("API rules must have 'endpoint' or 'url' in definition")
        
        elif rule_type == 'SQL':
            if 'query' not in rule_definition:
                errors.append("SQL rules must have 'query' in definition")
        
        elif rule_type == 'PYTHON':
            if 'module' not in rule_definition and 'code' not in rule_definition:
                errors.append("PYTHON rules must have 'module' or 'code' in definition")
        
        # General validations
        if not isinstance(rule_definition, dict):
            errors.append("Rule definition must be a dictionary")
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
    
    # ========================================================================
    # Bulk Operations
    # ========================================================================
    
    def bulk_import_rules(
        self,
        rules: List[BulkImportRule],
        overwrite_existing: bool = False,
        created_by: Optional[str] = None
    ) -> BulkImportResult:
        """
        Bulk import rules
        
        Args:
            rules: List of rules to import
            overwrite_existing: Whether to overwrite existing rules
            created_by: Username of creator
            
        Returns:
            BulkImportResult with statistics and errors
        """
        created = 0
        updated = 0
        failed = 0
        errors = []
        
        for idx, rule_data in enumerate(rules):
            try:
                # Get category by code
                category = self.db.query(RuleCategory).filter(
                    RuleCategory.category_code == rule_data.category_code
                ).first()
                if not category:
                    errors.append({
                        'index': idx,
                        'rule_code': rule_data.rule_code,
                        'error': f"Category '{rule_data.category_code}' not found"
                    })
                    failed += 1
                    continue
                
                # Get scope by code
                scope = self.db.query(RuleScope).filter(
                    RuleScope.scope_code == rule_data.scope_code
                ).first()
                if not scope:
                    errors.append({
                        'index': idx,
                        'rule_code': rule_data.rule_code,
                        'error': f"Scope '{rule_data.scope_code}' not found"
                    })
                    failed += 1
                    continue
                
                # Check if rule exists
                existing_rule = self.get_rule_by_code(rule_data.rule_code)
                
                if existing_rule:
                    if overwrite_existing:
                        # Update existing rule
                        for field in ['rule_name', 'description', 'example_before', 'example_after',
                                    'reason', 'rule_type', 'rule_definition', 'priority', 'status']:
                            if hasattr(rule_data, field):
                                setattr(existing_rule, field, getattr(rule_data, field))
                        
                        existing_rule.updated_by = created_by
                        updated += 1
                    else:
                        errors.append({
                            'index': idx,
                            'rule_code': rule_data.rule_code,
                            'error': f"Rule already exists (use overwrite_existing=True to update)"
                        })
                        failed += 1
                        continue
                else:
                    # Create new rule
                    new_rule = Rule(
                        rule_code=rule_data.rule_code,
                        rule_name=rule_data.rule_name,
                        category_id=category.id,
                        scope_id=scope.id,
                        description=rule_data.description,
                        example_before=rule_data.example_before,
                        example_after=rule_data.example_after,
                        reason=rule_data.reason,
                        rule_type=rule_data.rule_type,
                        rule_definition=rule_data.rule_definition,
                        priority=rule_data.priority,
                        status=rule_data.status,
                        created_by=created_by,
                        updated_by=created_by
                    )
                    self.db.add(new_rule)
                    created += 1
                
                # Commit after each rule to avoid losing all on one error
                self.db.commit()
                
            except Exception as e:
                failed += 1
                errors.append({
                    'index': idx,
                    'rule_code': rule_data.rule_code,
                    'error': str(e)
                })
                self.db.rollback()
        
        return BulkImportResult(
            total=len(rules),
            created=created,
            updated=updated,
            failed=failed,
            errors=errors
        )
    
    # ========================================================================
    # Utility Operations
    # ========================================================================
    
    def search_rules(
        self,
        search_term: str,
        search_fields: List[str] = None
    ) -> List[Rule]:
        """
        Search rules by text
        
        Args:
            search_term: Text to search for
            search_fields: Fields to search in (default: rule_code, rule_name, description)
            
        Returns:
            List of matching Rule objects
        """
        if not search_fields:
            search_fields = ['rule_code', 'rule_name', 'description']
        
        search_pattern = f"%{search_term}%"
        
        filters = []
        if 'rule_code' in search_fields:
            filters.append(Rule.rule_code.ilike(search_pattern))
        if 'rule_name' in search_fields:
            filters.append(Rule.rule_name.ilike(search_pattern))
        if 'description' in search_fields:
            filters.append(Rule.description.ilike(search_pattern))
        if 'reason' in search_fields:
            filters.append(Rule.reason.ilike(search_pattern))
        
        return self.db.query(Rule).filter(or_(*filters)).all()
    
    def get_rule_statistics(self) -> Dict[str, Any]:
        """
        Get overall rule statistics
        
        Returns:
            Dictionary with statistics
        """
        from sqlalchemy import case, String
        
        stats = self.db.query(
            func.count(Rule.id).label('total'),
            func.count(case((Rule.status == 'ACTIVE', 1))).label('active'),
            func.count(case((Rule.status == 'DRAFT', 1))).label('draft'),
            func.count(case((Rule.status == 'INACTIVE', 1))).label('inactive'),
            func.count(case((Rule.status == 'DEPRECATED', 1))).label('deprecated'),
            func.count(func.distinct(Rule.category_id)).label('categories_used'),
            func.count(func.distinct(Rule.scope_id)).label('scopes_used')
        ).first()
        
        return {
            'total_rules': stats.total,
            'active_rules': stats.active,
            'draft_rules': stats.draft,
            'inactive_rules': stats.inactive,
            'deprecated_rules': stats.deprecated,
            'categories_used': stats.categories_used,
            'scopes_used': stats.scopes_used
        }

# End of RuleService


