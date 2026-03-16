"""
Governance Link Service - Cross-linking between Issues, Decisions, and Tasks.
Handles creating, listing, and removing polymorphic links.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_

from src.models.governance_models import (
    GovernanceItemLink, GovernanceItemType, LinkType,
    Issue, Decision, Task
)


# Mapping from GovernanceItemType to SQLAlchemy model
_ITEM_MODEL_MAP = {
    GovernanceItemType.ISSUE: Issue,
    GovernanceItemType.DECISION: Decision,
    GovernanceItemType.TASK: Task,
}

# Mapping from GovernanceItemType to the "number" and "title" field names
_ITEM_NUMBER_FIELD = {
    GovernanceItemType.ISSUE: "issue_number",
    GovernanceItemType.DECISION: "decision_number",
    GovernanceItemType.TASK: "task_number",
}


class GovernanceLinkService:
    """Service for managing cross-links between governance items"""

    def __init__(self, db: Session):
        self.db = db

    def create_link(
        self,
        source_type: GovernanceItemType,
        source_id: UUID,
        target_type: GovernanceItemType,
        target_id: UUID,
        link_type: LinkType,
        created_by: str,
        notes: Optional[str] = None
    ) -> GovernanceItemLink:
        """Create a cross-link between two governance items"""
        # Validate source exists
        source_model = _ITEM_MODEL_MAP[source_type]
        source = self.db.query(source_model).filter(source_model.id == source_id).first()
        if not source:
            raise ValueError(f"{source_type.value} {source_id} not found")

        # Validate target exists
        target_model = _ITEM_MODEL_MAP[target_type]
        target = self.db.query(target_model).filter(target_model.id == target_id).first()
        if not target:
            raise ValueError(f"{target_type.value} {target_id} not found")

        # Prevent self-links
        if source_type == target_type and source_id == target_id:
            raise ValueError("Cannot link an item to itself")

        link = GovernanceItemLink(
            source_type=source_type,
            source_id=source_id,
            target_type=target_type,
            target_id=target_id,
            link_type=link_type,
            notes=notes,
            created_by=created_by,
        )

        self.db.add(link)
        self.db.commit()
        self.db.refresh(link)

        return link

    def list_links_for_item(
        self,
        item_type: GovernanceItemType,
        item_id: UUID
    ) -> List[GovernanceItemLink]:
        """List all links where this item is source or target"""
        return self.db.query(GovernanceItemLink).filter(
            or_(
                and_(
                    GovernanceItemLink.source_type == item_type,
                    GovernanceItemLink.source_id == item_id
                ),
                and_(
                    GovernanceItemLink.target_type == item_type,
                    GovernanceItemLink.target_id == item_id
                )
            )
        ).order_by(GovernanceItemLink.created_at.desc()).all()

    def delete_link(self, link_id: UUID) -> bool:
        """Delete a governance link"""
        link = self.db.query(GovernanceItemLink).filter(
            GovernanceItemLink.id == link_id
        ).first()

        if not link:
            return False

        self.db.delete(link)
        self.db.commit()
        return True

    def get_link(self, link_id: UUID) -> Optional[GovernanceItemLink]:
        """Get a link by ID"""
        return self.db.query(GovernanceItemLink).filter(
            GovernanceItemLink.id == link_id
        ).first()

    def enrich_link_response(self, link: GovernanceItemLink) -> Dict[str, Any]:
        """Enrich a link with source/target title and number info"""
        result = {
            'id': link.id,
            'source_type': link.source_type,
            'source_id': link.source_id,
            'target_type': link.target_type,
            'target_id': link.target_id,
            'link_type': link.link_type,
            'notes': link.notes,
            'created_by': link.created_by,
            'created_at': link.created_at,
            'source_title': None,
            'source_number': None,
            'target_title': None,
            'target_number': None,
        }

        # Enrich source
        source_model = _ITEM_MODEL_MAP[link.source_type]
        source = self.db.query(source_model).filter(source_model.id == link.source_id).first()
        if source:
            result['source_title'] = source.title
            number_field = _ITEM_NUMBER_FIELD[link.source_type]
            result['source_number'] = getattr(source, number_field, None)

        # Enrich target
        target_model = _ITEM_MODEL_MAP[link.target_type]
        target = self.db.query(target_model).filter(target_model.id == link.target_id).first()
        if target:
            result['target_title'] = target.title
            number_field = _ITEM_NUMBER_FIELD[link.target_type]
            result['target_number'] = getattr(target, number_field, None)

        return result
