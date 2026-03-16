"""
Rule Category Model
Stores rule domains (Address, Customer, Supplier, etc.)
"""
from sqlalchemy import Column, String, Text, Integer, Boolean, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from .base import Base


class RuleCategory(Base):
    __tablename__ = "rule_categories"
    __table_args__ = ({'extend_existing': True},)

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Category Information
    category_code = Column(String(50), unique=True, nullable=False, index=True)
    category_name = Column(String(255), nullable=False)
    module = Column(String(100), nullable=True, index=True)
    description = Column(Text, nullable=True)
    
    # Display
    display_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)

    # Audit Fields
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    created_by = Column(String(255), nullable=True)
    updated_by = Column(String(255), nullable=True)

    # Relationships
    rules = relationship("Rule", back_populates="category", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<RuleCategory(code={self.category_code}, name={self.category_name})>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "id": str(self.id),
            "category_code": self.category_code,
            "category_name": self.category_name,
            "module": self.module,
            "description": self.description,
            "display_order": self.display_order,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "created_by": self.created_by,
            "updated_by": self.updated_by,
            "rule_count": len(self.rules) if self.rules else 0
        }
