"""
Rule Scope Model
Stores scope levels (Global, Country, Region, OpCo)
"""
from sqlalchemy import Column, String, Text, Boolean, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from .base import Base


class RuleScope(Base):
    __tablename__ = "rule_scopes"
    __table_args__ = ({'extend_existing': True},)
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Scope Information
    scope_code = Column(String(50), unique=True, nullable=False, index=True)
    scope_name = Column(String(255), nullable=False)
    scope_type = Column(String(50), nullable=False, index=True)  # GLOBAL, COUNTRY, REGION, OPCO
    country_code = Column(String(2), nullable=True, index=True)  # ISO 3166-1 alpha-2
    description = Column(Text, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)

    # Audit Fields
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    rules = relationship("Rule", back_populates="scope", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<RuleScope(code={self.scope_code}, type={self.scope_type})>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": str(self.id),
            "scope_code": self.scope_code,
            "scope_name": self.scope_name,
            "scope_type": self.scope_type,
            "country_code": self.country_code,
            "description": self.description,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "rule_count": len(self.rules) if self.rules else 0
        }
