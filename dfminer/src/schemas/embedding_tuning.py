"""
DFMiner — Embedding Tuning Schemas (Week 23 — Task 23.4)

Schemas for batch embedding operations and index tuning.

Location: dfminer/src/schemas/embedding_tuning.py
"""
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class EmbeddingItem(BaseModel):
    """Single item for batch embedding creation."""
    doc_type: str
    doc_id: str
    text: str


class BatchEmbeddingRequest(BaseModel):
    """Request to batch-create embeddings."""
    items: List[EmbeddingItem]


class BatchEmbeddingResponse(BaseModel):
    """Result of a batch embedding operation."""
    total: int
    created: int
    updated: int
    failed: int
    errors: List[str] = []


class EmbeddingIndexInfo(BaseModel):
    """PGVector index metadata."""
    index_name: Optional[str] = None
    lists_param: Optional[int] = None
    estimated_rows: int = 0
    definition: Optional[str] = None


class EmbeddingTuningStatsResponse(BaseModel):
    """Comprehensive embedding statistics including index info and cache."""
    model_config = ConfigDict(from_attributes=True)

    total_embeddings: int = 0
    by_doc_type: List[Dict[str, object]] = []
    index_info: Optional[EmbeddingIndexInfo] = None
    cache_stats: Dict[str, object] = {}
