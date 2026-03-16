"""
DFMiner — Saved Query Service
CRUD for user-saved SQL queries.
"""
import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.models.saved_query import DFMinerSavedQuery
from src.schemas.saved_query import SavedQueryCreate, SavedQueryUpdate

logger = logging.getLogger(__name__)


class SavedQueryService:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: SavedQueryCreate, user_id: str) -> DFMinerSavedQuery:
        query = DFMinerSavedQuery(
            name=data.name,
            description=data.description,
            sql_text=data.sql_text,
            user_id=user_id,
            connection_id=data.connection_id,
            folder=data.folder or "General",
            is_shared=data.is_shared,
        )
        self.db.add(query)
        self.db.flush()
        logger.info("Created saved query %s (%s) for user %s", query.id, query.name, user_id)
        return query

    def list(
        self,
        user_id: str,
        folder: str | None = None,
        connection_id: str | None = None,
        include_shared: bool = False,
    ) -> list[DFMinerSavedQuery]:
        from sqlalchemy import or_

        if include_shared:
            q = self.db.query(DFMinerSavedQuery).filter(
                or_(
                    DFMinerSavedQuery.user_id == user_id,
                    DFMinerSavedQuery.is_shared.is_(True),
                )
            )
        else:
            q = self.db.query(DFMinerSavedQuery).filter(
                DFMinerSavedQuery.user_id == user_id,
            )
        if folder:
            q = q.filter(DFMinerSavedQuery.folder == folder)
        if connection_id:
            q = q.filter(DFMinerSavedQuery.connection_id == connection_id)
        return q.order_by(
            DFMinerSavedQuery.folder,
            DFMinerSavedQuery.sort_order,
            DFMinerSavedQuery.name,
        ).all()

    def get(self, query_id: str, user_id: str) -> DFMinerSavedQuery:
        record = (
            self.db.query(DFMinerSavedQuery)
            .filter(DFMinerSavedQuery.id == query_id)
            .filter(DFMinerSavedQuery.user_id == user_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Saved query not found",
            )
        return record

    def update(
        self, query_id: str, data: SavedQueryUpdate, user_id: str
    ) -> DFMinerSavedQuery:
        record = self.get(query_id, user_id)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(record, key, value)
        self.db.flush()
        logger.info("Updated saved query %s", query_id)
        return record

    def delete(self, query_id: str, user_id: str) -> None:
        record = self.get(query_id, user_id)
        self.db.delete(record)
        logger.info("Deleted saved query %s", query_id)
