"""
Governance Label Service - CRUD for labels and item-label assignments.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func

from src.models.governance_models import (
    GovernanceLabel, GovernanceItemLabel, GovernanceItemType, LabelCategory
)


class GovernanceLabelService:
    """Service for managing governance labels"""

    def __init__(self, db: Session):
        self.db = db

    # ========================================================================
    # Label CRUD
    # ========================================================================

    def create_label(
        self,
        project_id: UUID,
        name: str,
        created_by: str,
        color_hex: str = "#6B7280",
        category: LabelCategory = LabelCategory.CUSTOM,
        icon: Optional[str] = None,
        description: Optional[str] = None,
        sort_order: int = 0
    ) -> GovernanceLabel:
        """Create a new governance label"""
        label = GovernanceLabel(
            project_id=project_id,
            name=name,
            color_hex=color_hex,
            category=category,
            icon=icon,
            description=description,
            sort_order=sort_order,
            created_by=created_by,
        )

        self.db.add(label)
        self.db.commit()
        self.db.refresh(label)

        return label

    def get_label(self, label_id: UUID) -> Optional[GovernanceLabel]:
        """Get label by ID"""
        return self.db.query(GovernanceLabel).filter(
            GovernanceLabel.id == label_id
        ).first()

    def list_labels(
        self,
        project_id: UUID,
        category: Optional[LabelCategory] = None,
        is_active: Optional[bool] = None
    ) -> List[GovernanceLabel]:
        """List labels for a project"""
        query = self.db.query(GovernanceLabel).filter(
            GovernanceLabel.project_id == project_id
        )

        if category:
            query = query.filter(GovernanceLabel.category == category)
        if is_active is not None:
            query = query.filter(GovernanceLabel.is_active == is_active)

        return query.order_by(GovernanceLabel.sort_order, GovernanceLabel.name).all()

    def update_label(self, label_id: UUID, **kwargs) -> GovernanceLabel:
        """Update a label"""
        label = self.get_label(label_id)
        if not label:
            raise ValueError(f"Label {label_id} not found")

        for field, value in kwargs.items():
            if value is not None and hasattr(label, field):
                setattr(label, field, value)

        label.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(label)

        return label

    def delete_label(self, label_id: UUID) -> bool:
        """Delete a label (and cascade to item_labels)"""
        label = self.get_label(label_id)
        if not label:
            return False

        self.db.delete(label)
        self.db.commit()
        return True

    # ========================================================================
    # Item-Label Assignments
    # ========================================================================

    def assign_label(
        self,
        item_type: GovernanceItemType,
        item_id: UUID,
        label_id: UUID,
        assigned_by: str
    ) -> GovernanceItemLabel:
        """Assign a label to a governance item"""
        assignment = GovernanceItemLabel(
            item_type=item_type,
            item_id=item_id,
            label_id=label_id,
            assigned_by=assigned_by,
        )

        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)

        return assignment

    def remove_label(
        self,
        item_type: GovernanceItemType,
        item_id: UUID,
        label_id: UUID
    ) -> bool:
        """Remove a label from a governance item"""
        assignment = self.db.query(GovernanceItemLabel).filter(
            GovernanceItemLabel.item_type == item_type,
            GovernanceItemLabel.item_id == item_id,
            GovernanceItemLabel.label_id == label_id
        ).first()

        if not assignment:
            return False

        self.db.delete(assignment)
        self.db.commit()
        return True

    def list_labels_for_item(
        self,
        item_type: GovernanceItemType,
        item_id: UUID
    ) -> List[GovernanceLabel]:
        """List all labels assigned to a governance item"""
        return self.db.query(GovernanceLabel).join(
            GovernanceItemLabel, GovernanceItemLabel.label_id == GovernanceLabel.id
        ).filter(
            GovernanceItemLabel.item_type == item_type,
            GovernanceItemLabel.item_id == item_id
        ).all()
