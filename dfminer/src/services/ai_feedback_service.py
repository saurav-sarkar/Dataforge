"""
DFMiner — AI Feedback Service
Processes user feedback on AI-generated queries and drives the learning loop.

Learning loop:
1. User rates an AI query (-1, 0, +1) with optional corrected SQL
2. If rating is negative AND corrected_sql is provided → auto-create a query_pair
   document in the training corpus (pending approval)
3. Approved query_pairs are embedded and used in future RAG retrieval
"""
from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from src.models.ai_feedback import DFMinerAIFeedback
from src.models.ai_query import DFMinerAIQuery
from src.models.ai_training_corpus import DFMinerAITrainingCorpus

logger = logging.getLogger(__name__)


class AIFeedbackService:
    """Manages feedback lifecycle and the query learning loop."""

    def __init__(self, db: Session):
        self.db = db

    def submit_feedback(
        self,
        ai_query_id: str,
        user_id: str,
        rating: int,
        comment: str | None = None,
        corrected_sql: str | None = None,
    ) -> DFMinerAIFeedback:
        """Submit feedback and trigger learning loop if applicable.

        Returns the created feedback record.
        Raises ValueError if the query does not exist or does not belong to the user.
        """
        ai_query = self.db.query(DFMinerAIQuery).get(ai_query_id)
        if not ai_query or ai_query.user_id != user_id:
            raise ValueError("AI query not found")

        feedback = DFMinerAIFeedback(
            ai_query_id=ai_query_id,
            user_id=user_id,
            rating=rating,
            comment=comment,
            corrected_sql=corrected_sql,
        )
        self.db.add(feedback)

        # Update correctness score on the query
        if rating != 0:
            ai_query.correctness_score = rating

        self.db.flush()

        # Learning loop: negative rating + corrected SQL → query_pair
        if rating < 0 and corrected_sql:
            self._create_query_pair(ai_query, corrected_sql, user_id)

        # Learning loop: positive rating → approved query_pair from original
        if rating > 0 and ai_query.generated_sql:
            self._create_positive_query_pair(ai_query, user_id)

        self.db.commit()
        self.db.refresh(feedback)
        return feedback

    def list_feedback(
        self,
        ai_query_id: str,
        user_id: str,
    ) -> list[DFMinerAIFeedback]:
        """List all feedback for a specific AI query."""
        # Verify query ownership
        ai_query = self.db.query(DFMinerAIQuery).get(ai_query_id)
        if not ai_query or ai_query.user_id != user_id:
            raise ValueError("AI query not found")

        return (
            self.db.query(DFMinerAIFeedback)
            .filter(DFMinerAIFeedback.ai_query_id == ai_query_id)
            .order_by(DFMinerAIFeedback.created_at.desc())
            .all()
        )

    def get_feedback_stats(
        self,
        user_id: str | None = None,
        connection_id: str | None = None,
    ) -> dict[str, Any]:
        """Get feedback statistics.

        Returns counts by rating, average rating, and learning loop metrics.
        """
        from sqlalchemy import func, case

        query = (
            self.db.query(
                func.count(DFMinerAIFeedback.id).label("total"),
                func.count(
                    case(
                        (DFMinerAIFeedback.rating > 0, DFMinerAIFeedback.id),
                    )
                ).label("positive"),
                func.count(
                    case(
                        (DFMinerAIFeedback.rating < 0, DFMinerAIFeedback.id),
                    )
                ).label("negative"),
                func.count(
                    case(
                        (DFMinerAIFeedback.rating == 0, DFMinerAIFeedback.id),
                    )
                ).label("neutral"),
                func.count(DFMinerAIFeedback.corrected_sql).label("with_corrections"),
            )
        )

        if user_id or connection_id:
            query = query.join(
                DFMinerAIQuery,
                DFMinerAIFeedback.ai_query_id == DFMinerAIQuery.id,
            )
            if user_id:
                query = query.filter(DFMinerAIQuery.user_id == user_id)
            if connection_id:
                query = query.filter(DFMinerAIQuery.connection_id == connection_id)

        row = query.first()

        # Count query_pair docs created from learning loop
        query_pairs = (
            self.db.query(func.count(DFMinerAITrainingCorpus.id))
            .filter(DFMinerAITrainingCorpus.doc_type == "query_pair")
            .scalar()
        )
        approved_pairs = (
            self.db.query(func.count(DFMinerAITrainingCorpus.id))
            .filter(
                DFMinerAITrainingCorpus.doc_type == "query_pair",
                DFMinerAITrainingCorpus.is_approved.is_(True),
            )
            .scalar()
        )

        return {
            "total_feedback": row.total if row else 0,
            "positive": row.positive if row else 0,
            "negative": row.negative if row else 0,
            "neutral": row.neutral if row else 0,
            "with_corrections": row.with_corrections if row else 0,
            "query_pairs_created": query_pairs or 0,
            "query_pairs_approved": approved_pairs or 0,
        }

    def _create_query_pair(
        self,
        ai_query: DFMinerAIQuery,
        corrected_sql: str,
        user_id: str,
    ) -> DFMinerAITrainingCorpus | None:
        """Create a query_pair training doc from a negative rating with correction.

        The pair captures the question → corrected SQL for future RAG retrieval.
        Created as unapproved — requires admin approval before embedding.
        """
        doc_id = f"query_pair:correction:{ai_query.id}"

        # Check if already exists
        existing = (
            self.db.query(DFMinerAITrainingCorpus)
            .filter(
                DFMinerAITrainingCorpus.doc_type == "query_pair",
                DFMinerAITrainingCorpus.doc_id == doc_id,
            )
            .first()
        )
        if existing:
            existing.text = self._format_query_pair(
                ai_query.question, corrected_sql, ai_query.generated_sql
            )
            self.db.flush()
            logger.info("Updated existing query_pair for query %s", ai_query.id)
            return existing

        text = self._format_query_pair(
            ai_query.question, corrected_sql, ai_query.generated_sql
        )

        doc = DFMinerAITrainingCorpus(
            doc_type="query_pair",
            doc_id=doc_id,
            title=f"Corrected query: {ai_query.question[:80]}",
            text=text,
            doc_metadata={
                "ai_query_id": str(ai_query.id),
                "connection_id": str(ai_query.connection_id) if ai_query.connection_id else None,
                "source_type": "correction",
                "original_sql": ai_query.generated_sql,
                "corrected_sql": corrected_sql,
            },
            source="approved_query",
            is_approved=False,  # Requires admin approval
            created_by=user_id,
        )
        self.db.add(doc)
        self.db.flush()
        logger.info("Created query_pair from correction for query %s", ai_query.id)
        return doc

    def _create_positive_query_pair(
        self,
        ai_query: DFMinerAIQuery,
        user_id: str,
    ) -> DFMinerAITrainingCorpus | None:
        """Create a query_pair training doc from a positive rating.

        Positive-rated queries are auto-approved since the user confirmed correctness.
        """
        doc_id = f"query_pair:positive:{ai_query.id}"

        existing = (
            self.db.query(DFMinerAITrainingCorpus)
            .filter(
                DFMinerAITrainingCorpus.doc_type == "query_pair",
                DFMinerAITrainingCorpus.doc_id == doc_id,
            )
            .first()
        )
        if existing:
            return existing  # Already captured

        text = self._format_query_pair(ai_query.question, ai_query.generated_sql)

        doc = DFMinerAITrainingCorpus(
            doc_type="query_pair",
            doc_id=doc_id,
            title=f"Approved query: {ai_query.question[:80]}",
            text=text,
            doc_metadata={
                "ai_query_id": str(ai_query.id),
                "connection_id": str(ai_query.connection_id) if ai_query.connection_id else None,
                "source_type": "positive_feedback",
                "tables_used": ai_query.tables_used,
            },
            source="approved_query",
            is_approved=True,  # Auto-approved from positive feedback
            created_by=user_id,
        )
        self.db.add(doc)
        self.db.flush()
        logger.info("Created approved query_pair from positive feedback for query %s", ai_query.id)
        return doc

    @staticmethod
    def _format_query_pair(
        question: str,
        sql: str | None,
        original_sql: str | None = None,
    ) -> str:
        """Format a question→SQL pair for RAG retrieval."""
        lines = [
            f"Question: {question}",
            f"SQL: {sql or '(no SQL)'}",
        ]
        if original_sql and original_sql != sql:
            lines.append(f"Original (incorrect) SQL: {original_sql}")
        return "\n".join(lines)
