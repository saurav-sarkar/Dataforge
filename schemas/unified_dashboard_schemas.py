"""
Unified AI Dashboard Schemas (Week 23 — Task 23.2)

Combined DFMiner + DASM AI analytics schemas.

Location: schemas/unified_dashboard_schemas.py
"""
from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class DFMinerAIMetrics(BaseModel):
    """DFMiner AI query engine metrics."""
    model_config = ConfigDict(from_attributes=True)

    total_queries: int = 0
    successful: int = 0
    failed: int = 0
    avg_confidence: float = 0.0
    avg_execution_time_ms: float = 0.0
    total_feedback: int = 0
    positive_feedback: int = 0
    negative_feedback: int = 0
    correction_rate: float = 0.0
    unique_users: int = 0
    queries_by_day: List[Dict[str, object]] = []


class DASMAIMappingMetrics(BaseModel):
    """DASM AI mapping suggestion metrics."""
    model_config = ConfigDict(from_attributes=True)

    total_suggestions: int = 0
    accepted: int = 0
    rejected: int = 0
    modified: int = 0
    pending: int = 0
    avg_confidence: float = 0.0
    thesaurus_count: int = 0
    ai_count: int = 0
    acceptance_rate: float = 0.0
    unique_mappings: int = 0
    suggestions_by_day: List[Dict[str, object]] = []


class UnifiedAIDashboardResponse(BaseModel):
    """Combined AI dashboard response spanning DFMiner + DASM."""
    period_days: int = 30
    dfminer: DFMinerAIMetrics
    dasm_mapping: DASMAIMappingMetrics
    combined_ai_requests: int = 0
    combined_accuracy: float = 0.0
    cross_system_ref_tables: int = 0
    generated_at: datetime
