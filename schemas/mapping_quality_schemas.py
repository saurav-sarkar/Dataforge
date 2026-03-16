"""
Mapping Quality Score Schemas (Phase 5B — Week 22)

Pydantic schemas for the six-dimension mapping quality scoring system.
Used by MappingQualityService and the quality-score endpoint.

Location: schemas/mapping_quality_schemas.py
"""
from datetime import datetime
from typing import Dict, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class QualityDimension(BaseModel):
    """A single quality dimension score."""

    model_config = ConfigDict(from_attributes=True)

    code: str = Field(..., description="Dimension code (MQ1-MQ6)")
    name: str = Field(..., description="Human-readable dimension name")
    score: float = Field(..., ge=0, le=100, description="Raw score 0-100")
    weight: int = Field(..., description="Weight in overall calculation")
    weighted_contribution: float = Field(
        ..., ge=0, description="score * weight / 100"
    )
    detail: str = Field(..., description="Human-readable explanation")
    numerator: int = Field(..., ge=0, description="Count of satisfied items")
    denominator: int = Field(..., ge=0, description="Count of total items")


class MappingQualityScoreResponse(BaseModel):
    """Full quality score for a mapping."""

    model_config = ConfigDict(from_attributes=True)

    mapping_id: UUID
    mapping_name: str
    mapping_status: str
    overall_score: float = Field(..., ge=0, le=100)
    grade: str = Field(..., pattern=r"^[A-F]$", description="A/B/C/D/F")
    ready_for_approval: bool
    dimensions: Dict[str, QualityDimension]
    total_fields: int = Field(..., ge=0)
    mapped_fields: int = Field(..., ge=0)
    required_fields: int = Field(..., ge=0)
    computed_at: datetime
