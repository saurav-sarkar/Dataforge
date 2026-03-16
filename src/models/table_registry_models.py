"""
AI Provider Configuration Models (Platform DB)

Stays in Platform DB — Super User management of AI providers,
use cases, and usage tracking.

The 5 table registry models (SourceTableDefinition, LoadTableDefinition,
ReferenceTableDefinition, SourceToLoadMapping, FieldMappingDetail)
have been moved to table_registry_clientdata_models.py (ClientDataBase).

File Location: src/models/table_registry_models.py
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    text,
    Index,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


# =============================================================================
# AI PROVIDER CONFIGURATION MODELS (Super User Only)
# =============================================================================

class AIProviderConfig(Base):
    """
    AI Provider Configuration

    Stores configuration for AI providers (OpenAI, Anthropic, etc.).
    Super User only - controls AI-assisted mapping features.
    """
    __tablename__ = "ai_provider_configs"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Provider Identification
    provider_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    provider_name: Mapped[str] = mapped_column(String(100), nullable=False)

    # API Configuration (encrypted)
    api_endpoint: Mapped[str] = mapped_column(String(500), nullable=False)
    api_key_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    api_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Model Configuration
    default_model: Mapped[str] = mapped_column(String(100), nullable=False)
    available_models: Mapped[dict] = mapped_column(JSONB, nullable=False)

    # Rate Limits
    requests_per_minute: Mapped[int] = mapped_column(Integer, nullable=False, server_default="60")
    tokens_per_minute: Mapped[int] = mapped_column(Integer, nullable=False, server_default="90000")

    # Cost Tracking
    cost_per_1k_input_tokens: Mapped[Optional[float]] = mapped_column(Numeric(10, 6), nullable=True)
    cost_per_1k_output_tokens: Mapped[Optional[float]] = mapped_column(Numeric(10, 6), nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )

    # Relationships
    use_cases: Mapped[List["AIUseCaseConfig"]] = relationship(
        "AIUseCaseConfig", back_populates="provider", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<AIProviderConfig(provider='{self.provider_code}', active={self.is_active})>"


class AIUseCaseConfig(Base):
    """
    AI Use Case Configuration

    Maps AI providers to specific use cases with custom prompts.
    Allows fine-tuning AI behavior for different scenarios.
    """
    __tablename__ = "ai_use_case_configs"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Provider Association
    provider_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ai_provider_configs.id"),
        nullable=False
    )

    # Use Case Identification
    use_case_code: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    use_case_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Model Override
    model_override: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Prompt Configuration
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    user_prompt_template: Mapped[str] = mapped_column(Text, nullable=False)

    # Parameters
    temperature: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False, server_default="0.3")
    max_tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default="2000")

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )

    # Relationships
    provider: Mapped["AIProviderConfig"] = relationship(
        "AIProviderConfig", back_populates="use_cases"
    )

    def __repr__(self) -> str:
        return f"<AIUseCaseConfig(use_case='{self.use_case_code}')>"


class AIUsageLog(Base):
    """
    AI Usage Log

    Tracks AI API usage for cost monitoring and auditing.
    Records every AI request with token counts and costs.

    mapping_id is a cross-DB UUID reference (no FK constraint)
    because source_to_load_mappings is now in Client Data DB.
    """
    __tablename__ = "ai_usage_logs"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Provider Reference (same DB — Platform)
    provider_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ai_provider_configs.id"),
        nullable=False
    )
    use_case_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ai_use_case_configs.id"),
        nullable=True
    )

    # Context — project_id stays as FK (same DB)
    project_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("projects.id"),
        nullable=True
    )

    # mapping_id — cross-DB UUID (source_to_load_mappings is in Client Data DB)
    mapping_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True
    )

    # Request Details
    model_used: Mapped[str] = mapped_column(String(100), nullable=False)
    request_timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # Token Usage
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False)

    # Cost
    estimated_cost: Mapped[Optional[float]] = mapped_column(Numeric(10, 6), nullable=True)

    # Performance
    response_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Status
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Audit
    requested_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )

    # Indexes
    __table_args__ = (
        Index('ix_ai_usage_provider_date', 'provider_id', 'request_timestamp'),
        Index('ix_ai_usage_project', 'project_id', 'request_timestamp'),
    )

    def __repr__(self) -> str:
        return f"<AIUsageLog(provider='{self.provider_id}', tokens={self.total_tokens})>"
