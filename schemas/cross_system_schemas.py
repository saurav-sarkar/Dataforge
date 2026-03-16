"""
Cross-System Integration Schemas (Week 23 — Task 23.1)

Schemas for DFMiner ↔ DASM bridge status and reference table summaries.

Location: schemas/cross_system_schemas.py
"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class DFMinerRefTableSummary(BaseModel):
    """Summary of a DFMiner-exported reference table in Client Data DB."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    table_name: str
    display_name: Optional[str] = None
    reference_type: str
    row_count: Optional[int] = 0
    column_count: int = 0
    key_columns: Optional[List[str]] = None
    extraction_status: Optional[str] = None
    is_active: bool = True
    created_at: Optional[datetime] = None


class DFMinerRefTableListResponse(BaseModel):
    """Response listing DFMiner reference tables."""
    total: int
    tables: List[DFMinerRefTableSummary]


class CrossSystemBridgeStatusResponse(BaseModel):
    """Aggregate status of the DFMiner ↔ DASM integration bridge."""
    dfminer_ref_tables_count: int = 0
    dfminer_ref_tables_active: int = 0
    dasm_mappings_using_dfminer_refs: int = 0
    ai_suggestions_using_dfminer_refs: int = 0
    bridge_healthy: bool = True
