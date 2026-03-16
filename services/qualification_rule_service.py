"""
Qualification Rule Service — CRUD for qualification scoring rules.

Rules are GLOBAL (per entity type, like EntityType itself).
Each rule defines a scoring dimension with configurable weight and parameters.
"""
import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from src.models.qualification_models import QualificationRule

logger = logging.getLogger(__name__)


class QualificationRuleService:
    """CRUD service for qualification scoring rules."""

    def __init__(self, db: Session):
        self.db = db

    def list_rules(
        self,
        entity_type_id: Optional[str] = None,
        load_method: Optional[str] = None,
        is_active: Optional[bool] = True,
        skip: int = 0,
        limit: int = 100,
    ) -> list:
        """List rules with optional filters."""
        query = self.db.query(QualificationRule)

        if entity_type_id:
            query = query.filter(QualificationRule.entity_type_id == entity_type_id)
        if load_method:
            query = query.filter(QualificationRule.load_method == load_method)
        if is_active is not None:
            query = query.filter(QualificationRule.is_active == is_active)

        query = query.order_by(
            QualificationRule.entity_type_id,
            QualificationRule.dimension_code,
        )
        return query.offset(skip).limit(limit).all()

    def get_rules_for_entity(
        self, entity_type_id: str, load_method: Optional[str] = None,
    ) -> list:
        """Get all active rules for an entity type, optionally filtered by load method."""
        query = (
            self.db.query(QualificationRule)
            .filter(
                QualificationRule.entity_type_id == entity_type_id,
                QualificationRule.is_active == True,
            )
        )
        if load_method:
            query = query.filter(QualificationRule.load_method == load_method)
        return query.order_by(QualificationRule.dimension_code).all()

    def get_rule(self, rule_id: str) -> Optional[QualificationRule]:
        """Get a single rule by ID."""
        return self.db.query(QualificationRule).filter(
            QualificationRule.id == rule_id
        ).first()

    def create_rule(self, data: dict) -> QualificationRule:
        """Create a new qualification rule."""
        rule = QualificationRule(
            entity_type_id=data['entity_type_id'],
            load_method=data.get('load_method', 'REST_API'),
            dimension_code=data['dimension_code'],
            dimension_name=data['dimension_name'],
            weight=data['weight'],
            is_active=data.get('is_active', True),
            is_stub=data.get('is_stub', False),
            config=data.get('config', {}),
            description=data.get('description'),
            version=data.get('version', 1),
            created_by=data.get('created_by'),
        )
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def update_rule(self, rule_id: str, data: dict) -> Optional[QualificationRule]:
        """Update an existing rule."""
        rule = self.get_rule(rule_id)
        if not rule:
            return None

        for field in [
            'dimension_name', 'weight', 'is_active', 'is_stub',
            'config', 'description',
        ]:
            if field in data:
                setattr(rule, field, data[field])

        if 'updated_by' in data:
            rule.updated_by = data['updated_by']

        self.db.commit()
        self.db.refresh(rule)
        return rule

    def delete_rule(self, rule_id: str) -> bool:
        """Soft-delete a rule by setting is_active=False."""
        rule = self.get_rule(rule_id)
        if not rule:
            return False
        rule.is_active = False
        self.db.commit()
        return True

    def clone_rules(
        self, source_entity_id: str, target_entity_id: str,
        target_load_method: Optional[str] = None,
    ) -> list:
        """Clone all active rules from one entity to another."""
        source_rules = self.get_rules_for_entity(source_entity_id)
        cloned = []

        for src in source_rules:
            clone = QualificationRule(
                entity_type_id=target_entity_id,
                load_method=target_load_method or src.load_method,
                dimension_code=src.dimension_code,
                dimension_name=src.dimension_name,
                weight=src.weight,
                is_active=True,
                is_stub=src.is_stub,
                config=src.config,
                description=src.description,
                version=1,
            )
            self.db.add(clone)
            cloned.append(clone)

        self.db.commit()
        for c in cloned:
            self.db.refresh(c)
        return cloned

    def validate_weights(
        self, entity_type_id: str, load_method: Optional[str] = None,
    ) -> dict:
        """Validate that active non-stub weights sum to approximately 1.0."""
        rules = self.get_rules_for_entity(entity_type_id, load_method=load_method)
        active_non_stub = [r for r in rules if r.is_active and not r.is_stub]
        total_weight = sum(float(r.weight) for r in active_non_stub)

        return {
            'entity_type_id': entity_type_id,
            'total_weight': round(total_weight, 4),
            'is_valid': abs(total_weight - 1.0) < 0.01,
            'active_dimensions': len(active_non_stub),
            'stub_dimensions': len([r for r in rules if r.is_stub]),
            'dimensions': [
                {
                    'dimension_code': r.dimension_code,
                    'weight': float(r.weight),
                    'is_stub': r.is_stub,
                }
                for r in rules
            ],
        }
