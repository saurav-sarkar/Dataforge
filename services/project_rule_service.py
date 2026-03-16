"""
Project Rule Service
Handles project-specific rule configurations and overrides
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select, func, and_, or_

from src.models.rules_engine_models import ProjectRule
from src.models.rule_model import Rule
from src.models.rule_category_model import RuleCategory
from src.models.rule_scope_model import RuleScope
from schemas.rules_engine_schemas import (
    ProjectRuleCreate,
    ProjectRuleUpdate,
    ProjectRuleResponse
)


class ProjectRuleService:
    """Service for managing project-specific rule configurations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Read Operations
    # ========================================================================
    
    def get_project_rules(
        self,
        project_id: UUID,
        is_enabled: Optional[bool] = None,
        include_rules: bool = True
    ) -> List[ProjectRule]:
        """
        Get all rules configured for a project
        
        Args:
            project_id: UUID of the project
            is_enabled: Filter by enabled status
            include_rules: Include full rule details
            
        Returns:
            List of ProjectRule objects
        """
        query = self.db.query(ProjectRule).filter(
            ProjectRule.project_id == project_id
        )
        
        if is_enabled is not None:
            query = query.filter(ProjectRule.is_enabled == is_enabled)
        
        if include_rules:
            query = query.options(joinedload(ProjectRule.rule))
        
        return query.all()
    
    def get_project_rule(
        self,
        project_id: UUID,
        rule_id: UUID
    ) -> Optional[ProjectRule]:
        """
        Get a specific project rule configuration
        
        Args:
            project_id: UUID of the project
            rule_id: UUID of the rule
            
        Returns:
            ProjectRule object or None
        """
        return self.db.query(ProjectRule).filter(
            ProjectRule.project_id == project_id,
            ProjectRule.rule_id == rule_id
        ).first()
    
    def get_association(
        self,
        project_id: UUID,
        rule_id: UUID,
    ) -> Optional[ProjectRule]:
        """Alias for get_project_rule — used by endpoint layer."""
        return self.get_project_rule(project_id, rule_id)

    def get_association_by_id(self, association_id: UUID) -> Optional[ProjectRule]:
        """Get a project rule association by its primary key."""
        return self.db.query(ProjectRule).filter(
            ProjectRule.id == association_id
        ).first()

    def create_association(
        self,
        project_id: UUID,
        rule_id: UUID,
        execution_order: Optional[int] = None,
        is_mandatory: bool = True,
        configuration: Optional[Dict[str, Any]] = None,
    ) -> ProjectRule:
        """Create a project-rule association."""
        project_rule = ProjectRule(
            project_id=project_id,
            rule_id=rule_id,
            is_enabled=True,
            override_priority=execution_order,
            override_config=configuration,
        )
        self.db.add(project_rule)
        self.db.commit()
        self.db.refresh(project_rule)
        return project_rule

    def update_association(
        self,
        association_id: UUID,
        execution_order: Optional[int] = None,
        is_mandatory: Optional[bool] = None,
        is_active: Optional[bool] = None,
        configuration: Optional[Dict[str, Any]] = None,
    ) -> Optional[ProjectRule]:
        """Update a project-rule association by ID."""
        pr = self.get_association_by_id(association_id)
        if not pr:
            return None
        if execution_order is not None:
            pr.override_priority = execution_order
        if is_active is not None:
            pr.is_enabled = is_active
        if configuration is not None:
            pr.override_config = configuration
        self.db.commit()
        self.db.refresh(pr)
        return pr

    def delete_association(self, association_id: UUID) -> bool:
        """Delete a project-rule association by ID."""
        pr = self.get_association_by_id(association_id)
        if not pr:
            return False
        self.db.delete(pr)
        self.db.commit()
        return True

    def get_rule_projects(
        self,
        rule_id: UUID,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[ProjectRule]:
        """Get all projects that use a specific rule."""
        query = self.db.query(ProjectRule).filter(ProjectRule.rule_id == rule_id)
        if filters and filters.get('is_active') is not None:
            query = query.filter(ProjectRule.is_enabled == filters['is_active'])
        return query.offset(skip).limit(limit).all()

    def count_rule_projects(
        self,
        rule_id: UUID,
        filters: Optional[Dict[str, Any]] = None,
    ) -> int:
        """Count projects using a specific rule."""
        query = self.db.query(func.count(ProjectRule.id)).filter(
            ProjectRule.rule_id == rule_id
        )
        if filters and filters.get('is_active') is not None:
            query = query.filter(ProjectRule.is_enabled == filters['is_active'])
        return query.scalar() or 0

    def get_project_summary(self, project_id: UUID) -> Dict[str, Any]:
        """Get summary statistics for project rules."""
        rules = self.get_project_rules(project_id, include_rules=True)
        categories: Dict[str, int] = {}
        for pr in rules:
            cat = pr.rule.category.category_name if pr.rule and pr.rule.category else 'Uncategorized'
            categories[cat] = categories.get(cat, 0) + 1
        active = sum(1 for pr in rules if pr.is_enabled)
        return {
            'total_rules': len(rules),
            'active_rules': active,
            'inactive_rules': len(rules) - active,
            'mandatory_rules': len(rules),
            'optional_rules': 0,
            'categories': categories,
        }

    def get_rule_summary(self, rule_id: UUID) -> Dict[str, Any]:
        """Get summary of how a rule is used across projects."""
        from src.models.platform_models import Project
        associations = self.db.query(ProjectRule).filter(
            ProjectRule.rule_id == rule_id
        ).all()
        active = sum(1 for a in associations if a.is_enabled)
        project_ids = [a.project_id for a in associations]
        project_names = []
        if project_ids:
            projects = self.db.query(Project).filter(Project.id.in_(project_ids)).all()
            project_names = [p.project_name for p in projects]
        return {
            'total_projects': len(associations),
            'active_associations': active,
            'mandatory_in_projects': len(associations),
            'project_names': project_names,
        }

    def get_effective_rules(
        self,
        project_id: UUID,
        category_code: Optional[str] = None,
        scope_code: Optional[str] = None,
        entity_type: Optional[str] = None
    ) -> List[Rule]:
        """
        Get all effective rules for a project considering overrides
        
        Args:
            project_id: UUID of the project
            category_code: Optional category filter
            scope_code: Optional scope filter
            entity_type: Optional entity type filter
            
        Returns:
            List of Rule objects with project configurations applied
        """
        # Start with project rules
        query = self.db.query(Rule).join(
            ProjectRule,
            and_(
                ProjectRule.rule_id == Rule.id,
                ProjectRule.project_id == project_id,
                ProjectRule.is_enabled == True
            )
        )
        
        # Apply filters
        if category_code:
            query = query.join(RuleCategory).filter(
                RuleCategory.category_code == category_code
            )
        
        if scope_code:
            query = query.join(RuleScope).filter(
                RuleScope.scope_code == scope_code
            )
        
        if entity_type:
            query = query.filter(
                or_(
                    Rule.applicable_entity_types == None,
                    Rule.applicable_entity_types.contains([entity_type])
                )
            )
        
        # Only active rules
        query = query.filter(Rule.status == 'ACTIVE')
        
        # Order by priority (considering overrides)
        # This would need a more complex ordering to include override_priority
        query = query.order_by(Rule.priority, Rule.execution_order)
        
        return query.all()
    
    # ========================================================================
    # Create Operations
    # ========================================================================
    
    def add_rule_to_project(
        self,
        project_id: UUID,
        rule_data: ProjectRuleCreate,
        created_by: Optional[str] = None
    ) -> ProjectRule:
        """
        Add a rule to a project with optional configuration
        
        Args:
            project_id: UUID of the project
            rule_data: Rule configuration data
            created_by: Username of creator
            
        Returns:
            Created ProjectRule object
            
        Raises:
            IntegrityError: If rule already configured for project
        """
        # Check if rule exists
        rule = self.db.query(Rule).filter(Rule.id == rule_data.rule_id).first()
        if not rule:
            raise ValueError(f"Rule with ID {rule_data.rule_id} not found")
        
        # Check if already configured
        existing = self.get_project_rule(project_id, rule_data.rule_id)
        if existing:
            raise IntegrityError(
                f"Rule {rule.rule_code} already configured for project",
                None,
                None
            )
        
        # Create project rule configuration
        project_rule = ProjectRule(
            project_id=project_id,
            rule_id=rule_data.rule_id,
            is_enabled=rule_data.is_enabled,
            override_priority=rule_data.override_priority,
            override_config=rule_data.override_config,
            excluded_datasets=rule_data.excluded_datasets,
            excluded_batches=rule_data.excluded_batches,
            created_by=created_by,
            updated_by=created_by
        )
        
        self.db.add(project_rule)
        self.db.commit()
        self.db.refresh(project_rule)
        
        return project_rule
    
    def bulk_add_rules_to_project(
        self,
        project_id: UUID,
        rule_ids: List[UUID],
        is_enabled: bool = True,
        created_by: Optional[str] = None
    ) -> List[ProjectRule]:
        """
        Add multiple rules to a project at once
        
        Args:
            project_id: UUID of the project
            rule_ids: List of rule UUIDs to add
            is_enabled: Whether rules should be enabled
            created_by: Username of creator
            
        Returns:
            List of created ProjectRule objects
        """
        project_rules = []
        
        for rule_id in rule_ids:
            # Check if already exists
            existing = self.get_project_rule(project_id, rule_id)
            if existing:
                continue
            
            # Create project rule
            project_rule = ProjectRule(
                project_id=project_id,
                rule_id=rule_id,
                is_enabled=is_enabled,
                created_by=created_by,
                updated_by=created_by
            )
            
            self.db.add(project_rule)
            project_rules.append(project_rule)
        
        self.db.commit()
        
        for pr in project_rules:
            self.db.refresh(pr)
        
        return project_rules
    
    def add_category_rules_to_project(
        self,
        project_id: UUID,
        category_code: str,
        scope_code: Optional[str] = None,
        created_by: Optional[str] = None
    ) -> List[ProjectRule]:
        """
        Add all rules from a category to a project
        
        Args:
            project_id: UUID of the project
            category_code: Category code (e.g., 'ADDR')
            scope_code: Optional scope filter (e.g., 'US')
            created_by: Username of creator
            
        Returns:
            List of created ProjectRule objects
        """
        # Get category
        category = self.db.query(RuleCategory).filter(
            RuleCategory.category_code == category_code
        ).first()
        
        if not category:
            raise ValueError(f"Category '{category_code}' not found")
        
        # Build query for rules
        query = self.db.query(Rule).filter(
            Rule.category_id == category.id,
            Rule.status == 'ACTIVE'
        )
        
        # Apply scope filter if provided
        if scope_code:
            scope = self.db.query(RuleScope).filter(
                RuleScope.scope_code == scope_code
            ).first()
            
            if scope:
                query = query.filter(Rule.scope_id == scope.id)
        
        rules = query.all()
        rule_ids = [rule.id for rule in rules]
        
        return self.bulk_add_rules_to_project(
            project_id=project_id,
            rule_ids=rule_ids,
            created_by=created_by
        )
    
    # ========================================================================
    # Update Operations
    # ========================================================================
    
    def update_project_rule(
        self,
        project_id: UUID,
        rule_id: UUID,
        rule_data: ProjectRuleUpdate,
        updated_by: Optional[str] = None
    ) -> Optional[ProjectRule]:
        """
        Update project rule configuration
        
        Args:
            project_id: UUID of the project
            rule_id: UUID of the rule
            rule_data: Update data
            updated_by: Username of updater
            
        Returns:
            Updated ProjectRule object or None
        """
        project_rule = self.get_project_rule(project_id, rule_id)
        if not project_rule:
            return None
        
        # Update fields if provided
        update_data = rule_data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(project_rule, field, value)
        
        project_rule.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(project_rule)
        
        return project_rule
    
    def enable_project_rule(
        self,
        project_id: UUID,
        rule_id: UUID,
        updated_by: Optional[str] = None
    ) -> Optional[ProjectRule]:
        """Enable a rule for a project"""
        project_rule = self.get_project_rule(project_id, rule_id)
        if not project_rule:
            return None
        
        project_rule.is_enabled = True
        project_rule.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(project_rule)
        
        return project_rule
    
    def disable_project_rule(
        self,
        project_id: UUID,
        rule_id: UUID,
        updated_by: Optional[str] = None
    ) -> Optional[ProjectRule]:
        """Disable a rule for a project"""
        project_rule = self.get_project_rule(project_id, rule_id)
        if not project_rule:
            return None
        
        project_rule.is_enabled = False
        project_rule.updated_by = updated_by
        
        self.db.commit()
        self.db.refresh(project_rule)
        
        return project_rule
    
    def approve_project_rule(
        self,
        project_id: UUID,
        rule_id: UUID,
        approved_by: str,
        approval_notes: Optional[str] = None
    ) -> Optional[ProjectRule]:
        """
        Approve a rule configuration for a project
        
        Args:
            project_id: UUID of the project
            rule_id: UUID of the rule
            approved_by: Username of approver
            approval_notes: Optional approval notes
            
        Returns:
            Updated ProjectRule object or None
        """
        project_rule = self.get_project_rule(project_id, rule_id)
        if not project_rule:
            return None
        
        project_rule.approved_by = approved_by
        project_rule.approved_at = datetime.now()
        project_rule.approval_notes = approval_notes
        
        self.db.commit()
        self.db.refresh(project_rule)
        
        return project_rule
    
    # ========================================================================
    # Delete Operations
    # ========================================================================
    
    def remove_rule_from_project(
        self,
        project_id: UUID,
        rule_id: UUID
    ) -> bool:
        """
        Remove a rule from a project
        
        Args:
            project_id: UUID of the project
            rule_id: UUID of the rule
            
        Returns:
            True if removed, False if not found
        """
        project_rule = self.get_project_rule(project_id, rule_id)
        if not project_rule:
            return False
        
        self.db.delete(project_rule)
        self.db.commit()
        
        return True
    
    def remove_all_project_rules(self, project_id: UUID) -> int:
        """
        Remove all rules from a project
        
        Args:
            project_id: UUID of the project
            
        Returns:
            Number of rules removed
        """
        count = self.db.query(ProjectRule).filter(
            ProjectRule.project_id == project_id
        ).delete()
        
        self.db.commit()
        
        return count
    
    # ========================================================================
    # Utility Operations
    # ========================================================================
    
    def get_project_rule_statistics(
        self,
        project_id: UUID
    ) -> Dict[str, Any]:
        """
        Get statistics for project rules
        
        Args:
            project_id: UUID of the project
            
        Returns:
            Dictionary with statistics
        """
        from sqlalchemy import case
        
        stats = self.db.query(
            func.count(ProjectRule.id).label('total'),
            func.count(case((ProjectRule.is_enabled == True, 1))).label('enabled'),
            func.count(case((ProjectRule.is_enabled == False, 1))).label('disabled'),
            func.count(case((ProjectRule.approved_by != None, 1))).label('approved')
        ).filter(
            ProjectRule.project_id == project_id
        ).first()
        
        return {
            'total_rules': stats.total,
            'enabled_rules': stats.enabled,
            'disabled_rules': stats.disabled,
            'approved_rules': stats.approved,
            'pending_approval': stats.total - stats.approved
        }
    
    def compare_projects_rules(
        self,
        project_id_1: UUID,
        project_id_2: UUID
    ) -> Dict[str, Any]:
        """
        Compare rule configurations between two projects
        
        Args:
            project_id_1: First project UUID
            project_id_2: Second project UUID
            
        Returns:
            Dictionary with comparison results
        """
        # Get rules for both projects
        rules_1 = set(pr.rule_id for pr in self.get_project_rules(project_id_1))
        rules_2 = set(pr.rule_id for pr in self.get_project_rules(project_id_2))
        
        return {
            'project_1_only': list(rules_1 - rules_2),
            'project_2_only': list(rules_2 - rules_1),
            'common_rules': list(rules_1 & rules_2),
            'total_project_1': len(rules_1),
            'total_project_2': len(rules_2)
        }
