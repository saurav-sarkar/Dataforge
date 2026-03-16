"""
Cross-System Bridge Service (Week 23 — Task 23.1)

Read-only service for querying DFMiner ↔ DASM integration status.
Dual-DB: queries Client Data DB for reference tables, Platform DB for AI suggestions.

Location: services/cross_system_bridge_service.py
"""
import logging
from typing import Any, Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.mapping_ai_suggestion import MappingAISuggestion
from src.models.table_registry_clientdata_models import (
    FieldMappingDetail,
    ReferenceTableDefinition,
)

logger = logging.getLogger(__name__)


class CrossSystemBridgeService:
    """
    Bridge between DFMiner-exported reference tables and DASM mapping engine.

    DFMiner exports ref tables with reference_type='dfminer_query' and
    table_name prefix 'ref_dfm_'. This service provides visibility into
    how those tables are being used by the DASM mapping engine.
    """

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db
        self.clientdata_db = clientdata_db

    def list_dfminer_ref_tables(
        self, active_only: bool = True
    ) -> List[Dict[str, Any]]:
        """
        List reference tables exported by DFMiner.

        These are identified by reference_type='dfminer_query' in Client Data DB.
        """
        query = self.clientdata_db.query(ReferenceTableDefinition).filter(
            ReferenceTableDefinition.reference_type == "dfminer_query"
        )

        if active_only:
            query = query.filter(ReferenceTableDefinition.is_active.is_(True))

        refs = query.order_by(ReferenceTableDefinition.created_at.desc()).all()

        results = []
        for ref in refs:
            cols = ref.column_definitions if isinstance(ref.column_definitions, list) else []
            key_cols = ref.key_columns if isinstance(ref.key_columns, list) else []
            results.append({
                "id": str(ref.id),
                "table_name": ref.table_name,
                "display_name": ref.display_name,
                "reference_type": ref.reference_type,
                "row_count": ref.row_count or 0,
                "column_count": len(cols),
                "key_columns": key_cols,
                "extraction_status": getattr(ref, "extraction_status", None),
                "is_active": ref.is_active,
                "created_at": ref.created_at,
            })
        return results

    def get_bridge_status(self) -> Dict[str, Any]:
        """
        Aggregate bridge status across both databases.

        Returns counts of DFMiner ref tables, DASM mappings using them,
        and AI suggestions referencing them.
        """
        # Client Data DB: count DFMiner reference tables
        dfminer_total = (
            self.clientdata_db.query(func.count(ReferenceTableDefinition.id))
            .filter(ReferenceTableDefinition.reference_type == "dfminer_query")
            .scalar()
        ) or 0

        dfminer_active = (
            self.clientdata_db.query(func.count(ReferenceTableDefinition.id))
            .filter(
                ReferenceTableDefinition.reference_type == "dfminer_query",
                ReferenceTableDefinition.is_active.is_(True),
            )
            .scalar()
        ) or 0

        # Client Data DB: get IDs of dfminer ref tables
        dfminer_ref_ids = [
            str(r.id)
            for r in self.clientdata_db.query(ReferenceTableDefinition.id)
            .filter(ReferenceTableDefinition.reference_type == "dfminer_query")
            .all()
        ]

        # Client Data DB: count field mappings using dfminer ref tables
        mappings_using_dfminer = 0
        if dfminer_ref_ids:
            mappings_using_dfminer = (
                self.clientdata_db.query(func.count(FieldMappingDetail.id))
                .filter(
                    FieldMappingDetail.reference_table_id.in_(dfminer_ref_ids)
                )
                .scalar()
            ) or 0

        # Platform DB: count AI suggestions with lookup_config referencing dfminer tables
        ai_suggestions_using = 0
        if dfminer_ref_ids:
            # Check suggestions where lookup_config has reference_table_id matching a dfminer table
            all_suggestions = (
                self.db.query(MappingAISuggestion)
                .filter(MappingAISuggestion.lookup_config.isnot(None))
                .all()
            )
            for s in all_suggestions:
                if isinstance(s.lookup_config, dict):
                    ref_id = s.lookup_config.get("reference_table_id", "")
                    if str(ref_id) in dfminer_ref_ids:
                        ai_suggestions_using += 1

        return {
            "dfminer_ref_tables_count": dfminer_total,
            "dfminer_ref_tables_active": dfminer_active,
            "dasm_mappings_using_dfminer_refs": mappings_using_dfminer,
            "ai_suggestions_using_dfminer_refs": ai_suggestions_using,
            "bridge_healthy": True,
        }
