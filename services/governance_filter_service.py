"""
Governance Saved Filter Service — CRUD for user-saved filter presets.
Supports default filters per user+item_type, and project-scoped filter lists.
"""
import logging
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session

from src.models.governance_models import GovernanceSavedFilter, GovernanceItemType

logger = logging.getLogger(__name__)


class GovernanceFilterService:
    """Manages saved filter presets for governance items."""

    def __init__(self, db: Session):
        self.db = db

    def create_filter(
        self,
        project_id: UUID,
        user_id: str,
        filter_name: str,
        item_type: GovernanceItemType,
        filter_config: dict,
        is_default: bool = False,
    ) -> GovernanceSavedFilter:
        """Create a saved filter. If is_default=True, unset other defaults for same user+type."""
        if is_default:
            self._unset_defaults(project_id, user_id, item_type)

        saved_filter = GovernanceSavedFilter(
            project_id=project_id,
            user_id=user_id,
            filter_name=filter_name,
            item_type=item_type,
            filter_config=filter_config,
            is_default=is_default,
        )
        self.db.add(saved_filter)
        self.db.commit()
        self.db.refresh(saved_filter)

        logger.info(f"Created saved filter '{filter_name}' for user={user_id}, type={item_type.value}")
        return saved_filter

    def update_filter(
        self,
        filter_id: UUID,
        filter_name: Optional[str] = None,
        filter_config: Optional[dict] = None,
        is_default: Optional[bool] = None,
    ) -> GovernanceSavedFilter:
        """Update a saved filter."""
        saved_filter = self.db.query(GovernanceSavedFilter).filter(
            GovernanceSavedFilter.id == filter_id
        ).first()
        if not saved_filter:
            raise ValueError(f"Saved filter {filter_id} not found")

        if is_default is True:
            self._unset_defaults(
                saved_filter.project_id, saved_filter.user_id, saved_filter.item_type
            )

        if filter_name is not None:
            saved_filter.filter_name = filter_name
        if filter_config is not None:
            saved_filter.filter_config = filter_config
        if is_default is not None:
            saved_filter.is_default = is_default

        self.db.commit()
        self.db.refresh(saved_filter)
        return saved_filter

    def delete_filter(self, filter_id: UUID) -> None:
        """Delete a saved filter."""
        saved_filter = self.db.query(GovernanceSavedFilter).filter(
            GovernanceSavedFilter.id == filter_id
        ).first()
        if not saved_filter:
            raise ValueError(f"Saved filter {filter_id} not found")

        self.db.delete(saved_filter)
        self.db.commit()

    def list_filters(
        self,
        project_id: UUID,
        user_id: Optional[str] = None,
        item_type: Optional[GovernanceItemType] = None,
    ) -> List[GovernanceSavedFilter]:
        """List saved filters for a project, optionally filtered by user and item type."""
        query = self.db.query(GovernanceSavedFilter).filter(
            GovernanceSavedFilter.project_id == project_id
        )
        if user_id:
            query = query.filter(GovernanceSavedFilter.user_id == user_id)
        if item_type:
            query = query.filter(GovernanceSavedFilter.item_type == item_type)

        return query.order_by(GovernanceSavedFilter.filter_name).all()

    def get_default_filter(
        self,
        project_id: UUID,
        user_id: str,
        item_type: GovernanceItemType,
    ) -> Optional[GovernanceSavedFilter]:
        """Get the default filter for a user+item_type combination."""
        return self.db.query(GovernanceSavedFilter).filter(
            GovernanceSavedFilter.project_id == project_id,
            GovernanceSavedFilter.user_id == user_id,
            GovernanceSavedFilter.item_type == item_type,
            GovernanceSavedFilter.is_default == True,  # noqa: E712
        ).first()

    def _unset_defaults(
        self,
        project_id: UUID,
        user_id: str,
        item_type: GovernanceItemType,
    ) -> None:
        """Unset all default flags for a user+item_type combination."""
        self.db.query(GovernanceSavedFilter).filter(
            GovernanceSavedFilter.project_id == project_id,
            GovernanceSavedFilter.user_id == user_id,
            GovernanceSavedFilter.item_type == item_type,
            GovernanceSavedFilter.is_default == True,  # noqa: E712
        ).update({"is_default": False})
