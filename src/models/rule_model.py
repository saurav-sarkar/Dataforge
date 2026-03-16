"""
Rule Model
Core rules table with complete rule definition
"""
from sqlalchemy import Column, String, Text, Integer, Boolean, Date, TIMESTAMP, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, JSON, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from .base import Base


class Rule(Base):
    __tablename__ = "rules"

    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Rule Identification
    rule_code = Column(String(100), unique=True, nullable=False, index=True)
    rule_name = Column(String(255), nullable=False)
    
    # Foreign Keys
    category_id = Column(UUID(as_uuid=True), ForeignKey("rule_categories.id"), nullable=False, index=True)
    scope_id = Column(UUID(as_uuid=True), ForeignKey("rule_scopes.id"), nullable=False, index=True)

    # Rule Details
    description = Column(Text, nullable=False)
    example_before = Column(Text, nullable=True)
    example_after = Column(Text, nullable=True)
    reason = Column(Text, nullable=True)

    # Technical Implementation
    rule_type = Column(String(50), nullable=False)  # REGEX, FUNCTION, VALIDATION, etc.
    rule_definition = Column(JSON, nullable=False)

    # Execution
    priority = Column(Integer, default=100, index=True)
    execution_order = Column(Integer, default=0, index=True)
    is_blocking = Column(Boolean, default=False)

    # Pipeline stage (which page: CLEANSING or TRANSFORMATION)
    pipeline_stage = Column(String(20), default="CLEANSING", nullable=False, index=True)

    # Status & Lifecycle
    status = Column(String(50), default="DRAFT", index=True)
    version = Column(String(50), default="1.0")
    effective_from = Column(Date, nullable=True)
    effective_to = Column(Date, nullable=True)

    # Applicability
    applicable_erp_systems = Column(JSON(String(255)), nullable=True)
    applicable_entity_types = Column(JSON(String(255)), nullable=True)

    # Metadata
    tags = Column(JSON(String(100)), nullable=True)
    business_owner = Column(String(255), nullable=True)
    technical_owner = Column(String(255), nullable=True)

    # Audit Fields
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    created_by = Column(String(255), nullable=True)
    updated_by = Column(String(255), nullable=True)

    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('DRAFT', 'ACTIVE', 'PAUSED', 'INACTIVE', 'REVIEW', 'DEPRECATED')", name='chk_rule_status'),
        {'extend_existing': True}
    )

    # Relationships
    category = relationship("RuleCategory", back_populates="rules")
    scope = relationship("RuleScope", back_populates="rules")
    dependencies = relationship(
        "RuleDependency",
        foreign_keys="RuleDependency.rule_id",
        back_populates="rule",
        cascade="all, delete-orphan"
    )
    dependent_on = relationship(
        "RuleDependency",
        foreign_keys="RuleDependency.depends_on_rule_id",
        back_populates="depends_on_rule"
    )
    project_rules = relationship("ProjectRule", back_populates="rule", cascade="all, delete-orphan")
    executions = relationship("RuleExecution", back_populates="rule", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Rule(code={self.rule_code}, name={self.rule_name}, status={self.status})>"

    def to_dict(self, include_category=True, include_scope=True):
        """Convert to dictionary"""
        data = {
            "id": str(self.id),
            "rule_code": self.rule_code,
            "rule_name": self.rule_name,
            "description": self.description,
            "example_before": self.example_before,
            "example_after": self.example_after,
            "reason": self.reason,
            "rule_type": self.rule_type,
            "rule_definition": self.rule_definition,
            "pipeline_stage": self.pipeline_stage,
            "priority": self.priority,
            "execution_order": self.execution_order,
            "is_blocking": self.is_blocking,
            "status": self.status,
            "version": self.version,
            "effective_from": self.effective_from.isoformat() if self.effective_from else None,
            "effective_to": self.effective_to.isoformat() if self.effective_to else None,
            "applicable_erp_systems": self.applicable_erp_systems,
            "applicable_entity_types": self.applicable_entity_types,
            "tags": self.tags,
            "business_owner": self.business_owner,
            "technical_owner": self.technical_owner,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "created_by": self.created_by,
            "updated_by": self.updated_by
        }
        
        if include_category and self.category:
            data["category"] = self.category.to_dict()
        else:
            data["category_id"] = str(self.category_id) if self.category_id else None
            
        if include_scope and self.scope:
            data["scope"] = self.scope.to_dict()
        else:
            data["scope_id"] = str(self.scope_id) if self.scope_id else None
        
        return data

    def is_applicable_to_erp(self, erp_system: str) -> bool:
        """Check if rule applies to given ERP system"""
        if not self.applicable_erp_systems:
            return True  # No restriction means applies to all
        return erp_system in self.applicable_erp_systems

    def is_applicable_to_entity(self, entity_type: str) -> bool:
        """Check if rule applies to given entity type"""
        if not self.applicable_entity_types:
            return True  # No restriction means applies to all
        return entity_type in self.applicable_entity_types

    def is_active(self) -> bool:
        """Check if rule is currently active"""
        from datetime import date
        
        if self.status != "ACTIVE":
            return False
        
        today = date.today()
        
        if self.effective_from and today < self.effective_from:
            return False
        
        if self.effective_to and today > self.effective_to:
            return False
        
        return True



