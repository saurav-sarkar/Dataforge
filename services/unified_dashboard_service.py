"""
Unified AI Dashboard Service (Week 23 — Task 23.2)

Aggregates AI metrics from both DFMiner (raw SQL on Platform DB tables)
and DASM (ORM queries on MappingAISuggestion).

No cross-module imports — DFMiner tables accessed via text() SQL.

Location: services/unified_dashboard_service.py
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy import func, text
from sqlalchemy.orm import Session

from src.models.mapping_ai_suggestion import MappingAISuggestion
from src.models.table_registry_clientdata_models import ReferenceTableDefinition

logger = logging.getLogger(__name__)


class UnifiedDashboardService:
    """
    Unified AI dashboard spanning DFMiner + DASM mapping AI.

    Platform DB primary (DFMiner tables + MappingAISuggestion).
    Client Data DB optional (reference table counts).
    """

    def __init__(self, db: Session, clientdata_db: Session = None):
        self.db = db
        self.clientdata_db = clientdata_db or db

    def get_dashboard(self, days: int = 30) -> Dict[str, Any]:
        """Aggregate all AI metrics into a unified dashboard."""
        dfminer = self._get_dfminer_metrics(days)
        dasm = self._get_dasm_metrics(days)
        ref_count = self._get_cross_system_ref_count()

        combined_requests = dfminer["total_queries"] + dasm["total_suggestions"]
        combined_correct = dfminer["successful"] + dasm["accepted"]
        combined_accuracy = (
            combined_correct / combined_requests if combined_requests > 0 else 0.0
        )

        return {
            "period_days": days,
            "dfminer": dfminer,
            "dasm_mapping": dasm,
            "combined_ai_requests": combined_requests,
            "combined_accuracy": round(combined_accuracy, 4),
            "cross_system_ref_tables": ref_count,
            "generated_at": datetime.now(timezone.utc),
        }

    def _get_dfminer_metrics(self, days: int) -> Dict[str, Any]:
        """
        Query DFMiner AI tables via raw SQL (no model imports).

        Tables: dfminer_ai_queries, dfminer_ai_feedback (both in Platform DB).
        """
        since = datetime.now(timezone.utc) - timedelta(days=days)

        # Query metrics
        try:
            qr = self.db.execute(
                text("""
                    SELECT
                        COUNT(*) AS total,
                        COUNT(*) FILTER (WHERE status = 'success') AS successful,
                        COUNT(*) FILTER (WHERE status = 'error') AS failed,
                        COALESCE(AVG(confidence), 0) AS avg_confidence,
                        COALESCE(AVG(execution_time_ms), 0) AS avg_exec_ms,
                        COUNT(DISTINCT user_id) AS unique_users
                    FROM dfminer_ai_queries
                    WHERE created_at >= :since
                """),
                {"since": since},
            ).fetchone()
        except Exception as e:
            logger.warning("DFMiner AI queries table not available: %s", e)
            qr = None

        # Feedback metrics
        try:
            fr = self.db.execute(
                text("""
                    SELECT
                        COUNT(*) AS total_feedback,
                        COUNT(*) FILTER (WHERE rating > 3) AS positive,
                        COUNT(*) FILTER (WHERE rating < 3) AS negative,
                        COUNT(corrected_sql) AS corrections
                    FROM dfminer_ai_feedback
                    WHERE created_at >= :since
                """),
                {"since": since},
            ).fetchone()
        except Exception as e:
            logger.warning("DFMiner AI feedback table not available: %s", e)
            fr = None

        # Queries by day
        queries_by_day: List[Dict[str, object]] = []
        try:
            day_rows = self.db.execute(
                text("""
                    SELECT DATE(created_at) AS day, COUNT(*) AS count
                    FROM dfminer_ai_queries
                    WHERE created_at >= :since
                    GROUP BY DATE(created_at)
                    ORDER BY day
                """),
                {"since": since},
            ).fetchall()
            queries_by_day = [
                {"date": str(r.day), "count": r.count} for r in day_rows
            ]
        except Exception:
            pass

        total_feedback = fr.total_feedback if fr else 0
        corrections = fr.corrections if fr else 0
        correction_rate = corrections / total_feedback if total_feedback > 0 else 0.0

        return {
            "total_queries": qr.total if qr else 0,
            "successful": qr.successful if qr else 0,
            "failed": qr.failed if qr else 0,
            "avg_confidence": round(float(qr.avg_confidence), 4) if qr else 0.0,
            "avg_execution_time_ms": round(float(qr.avg_exec_ms), 2) if qr else 0.0,
            "total_feedback": total_feedback,
            "positive_feedback": fr.positive if fr else 0,
            "negative_feedback": fr.negative if fr else 0,
            "correction_rate": round(correction_rate, 4),
            "unique_users": qr.unique_users if qr else 0,
            "queries_by_day": queries_by_day,
        }

    def _get_dasm_metrics(self, days: int) -> Dict[str, Any]:
        """Query MappingAISuggestion for DASM AI mapping metrics."""
        since = datetime.now(timezone.utc) - timedelta(days=days)

        base_q = self.db.query(MappingAISuggestion).filter(
            MappingAISuggestion.created_at >= since
        )

        total = base_q.count()
        accepted = base_q.filter(MappingAISuggestion.status == "accepted").count()
        rejected = base_q.filter(MappingAISuggestion.status == "rejected").count()
        modified = base_q.filter(MappingAISuggestion.status == "modified").count()
        pending = base_q.filter(MappingAISuggestion.status == "pending").count()

        avg_confidence = (
            self.db.query(func.avg(MappingAISuggestion.confidence))
            .filter(MappingAISuggestion.created_at >= since)
            .scalar()
        ) or 0.0

        thesaurus_count = base_q.filter(
            MappingAISuggestion.suggestion_source == "thesaurus"
        ).count()
        ai_count = base_q.filter(
            MappingAISuggestion.suggestion_source == "ai"
        ).count()

        unique_mappings = (
            self.db.query(func.count(func.distinct(MappingAISuggestion.mapping_id)))
            .filter(MappingAISuggestion.created_at >= since)
            .scalar()
        ) or 0

        decided = accepted + rejected + modified
        acceptance_rate = accepted / decided if decided > 0 else 0.0

        # Suggestions by day
        day_rows = (
            self.db.query(
                func.date(MappingAISuggestion.created_at).label("day"),
                func.count().label("count"),
            )
            .filter(MappingAISuggestion.created_at >= since)
            .group_by(func.date(MappingAISuggestion.created_at))
            .order_by(func.date(MappingAISuggestion.created_at))
            .all()
        )
        suggestions_by_day = [
            {"date": str(r.day), "count": r.count} for r in day_rows
        ]

        return {
            "total_suggestions": total,
            "accepted": accepted,
            "rejected": rejected,
            "modified": modified,
            "pending": pending,
            "avg_confidence": round(float(avg_confidence), 4),
            "thesaurus_count": thesaurus_count,
            "ai_count": ai_count,
            "acceptance_rate": round(acceptance_rate, 4),
            "unique_mappings": unique_mappings,
            "suggestions_by_day": suggestions_by_day,
        }

    def _get_cross_system_ref_count(self) -> int:
        """Count active DFMiner reference tables in Client Data DB."""
        try:
            return (
                self.clientdata_db.query(func.count(ReferenceTableDefinition.id))
                .filter(
                    ReferenceTableDefinition.reference_type == "dfminer_query",
                    ReferenceTableDefinition.is_active.is_(True),
                )
                .scalar()
            ) or 0
        except Exception as e:
            logger.warning("Could not count DFMiner ref tables: %s", e)
            return 0
