"""
SQLAlchemy models for DataForge AI DASM module - Organization & ERP Classification.

NEW MODELS to support:
- Operating Companies (OpCos) - Multi-tenant organization structure
- ERP Systems & Modules - Target system classification
- Entity Type Catalog - Business entity definitions
- Entity Relationships - Parent-child hierarchies

These tables enable proper organization of client data by OpCo and ERP module.
Stored in Platform DB.
"""

from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, UUIDMixin, AuditMixin

# TYPE_CHECKING imports - only used by Pylance/mypy, not at runtime
# This prevents circular imports while allowing type hints to work
if TYPE_CHECKING:
    from .platform_models import Project, Batch
    from .dataset_models import Dataset
    from .file_model import FileCatalog
    from .mapping_governance_models import DeploymentEnvironment


# ==================== OPERATING COMPANIES ====================

class OperatingCompany(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Operating Company (OpCo) table - Organizational structure for multi-tenant clients.
    
    Supports:
    - Multiple OpCos within a single client
    - Hierarchical OpCo structure (parent-child)
    - OpCo-specific data segregation
    
    Examples:
    - Client "Acme Corp" has OpCos: "Acme North America", "Acme Europe", "Acme APAC"
    - Each OpCo has its own datasets, batches, and conversion waves
    
    Stored in Platform DB.
    """
    __tablename__ = "operating_companies"
    
    # Foreign keys
    project_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    parent_opco_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("operating_companies.id", ondelete="SET NULL"),
        index=True
    )
    
    # OpCo identification
    opco_code: Mapped[str] = mapped_column(String(50), nullable=False)
    """Unique code for OpCo (e.g., 'ACME-NA', 'ACME-EU')"""
    
    opco_name: Mapped[str] = mapped_column(String(255), nullable=False)
    """Full name (e.g., 'Acme North America')"""
    
    short_name: Mapped[str | None] = mapped_column(String(100))
    """Short/display name (e.g., 'NA', 'Europe')"""
    
    # OpCo details
    legal_entity_name: Mapped[str | None] = mapped_column(String(255))
    """Legal entity name if different from opco_name"""
    
    country: Mapped[str | None] = mapped_column(String(100))
    region: Mapped[str | None] = mapped_column(String(100))
    currency: Mapped[str | None] = mapped_column(String(10))
    
    # Hierarchy
    level: Mapped[int] = mapped_column(Integer, default=1)
    """Hierarchy level (1=top, 2=child, 3=grandchild, etc.)"""
    
    path: Mapped[str | None] = mapped_column(String(500))
    """Materialized path for efficient hierarchy queries (e.g., '/1/5/12')"""
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Business context
    business_unit: Mapped[str | None] = mapped_column(String(100))
    """Business unit or division"""
    
    ledger_name: Mapped[str | None] = mapped_column(String(100))
    """Primary ledger in target ERP"""
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    """Custom attributes, contact info, etc."""
    
    # Relationships
    project: Mapped["Project"] = relationship("Project")
    parent_opco: Mapped["OperatingCompany | None"] = relationship(
        "OperatingCompany", remote_side="OperatingCompany.id", foreign_keys=[parent_opco_id]
    )
    
    # Child relationships
    datasets: Mapped[List["Dataset"]] = relationship(
        "Dataset", back_populates="operating_company"
    )
    batches: Mapped[List["Batch"]] = relationship(
        "Batch", back_populates="operating_company"
    )
    # FileCatalog relationship
    files: Mapped[List["FileCatalog"]] = relationship(
        "FileCatalog", back_populates="operating_company"
    )
    
    # NOTE: deployment_environments relationship belongs on Project model, not here
    # See mapping_governance_models.py DeploymentEnvironment.project_id
    
    __table_args__ = (
        UniqueConstraint('project_id', 'opco_code', name='uq_opco_code_per_project'),
        Index('idx_operating_companies_active', 'is_active'),
        Index('idx_operating_companies_level', 'level'),
    )
    
    def __repr__(self):
        return f"<OperatingCompany(code='{self.opco_code}', name='{self.opco_name}')>"


# ==================== ERP SYSTEMS & MODULES ====================

class ERPSystem(Base, UUIDMixin, TimestampMixin):
    """
    ERP System table - Catalog of supported ERP systems.
    
    Examples:
    - Oracle Fusion Cloud
    - SAP S/4HANA
    - Workday
    - Microsoft Dynamics 365
    - NetSuite
    
    Stored in Platform DB.
    """
    __tablename__ = "erp_systems"
    
    # System identification
    system_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    """Unique code (e.g., 'ORACLE_FUSION', 'SAP_S4HANA', 'WORKDAY')"""
    
    system_name: Mapped[str] = mapped_column(String(255), nullable=False)
    """Display name (e.g., 'Oracle Fusion Cloud', 'SAP S/4HANA')"""
    
    vendor: Mapped[str] = mapped_column(String(100), nullable=False)
    """Vendor name (e.g., 'Oracle', 'SAP', 'Workday')"""
    
    # System details
    version: Mapped[str | None] = mapped_column(String(50))
    """Version/release (e.g., '23D', 'S/4HANA 2022')"""
    
    description: Mapped[str | None] = mapped_column(Text)
    
    # Capabilities
    supports_fbdi: Mapped[bool] = mapped_column(Boolean, default=False)
    """Supports File-Based Data Import"""
    
    supports_rest_api: Mapped[bool] = mapped_column(Boolean, default=False)
    """Supports REST API integration"""
    
    supports_soap_api: Mapped[bool] = mapped_column(Boolean, default=False)
    """Supports SOAP/Web Services"""
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_supported: Mapped[bool] = mapped_column(Boolean, default=True)
    """Whether DASM currently supports this system"""
    
    # Metadata
    documentation_url: Mapped[str | None] = mapped_column(String(500))
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    modules: Mapped[List["ERPModule"]] = relationship(
        "ERPModule", back_populates="erp_system", cascade="all, delete-orphan"
    )
    # FileCatalog relationship
    files: Mapped[List["FileCatalog"]] = relationship(
        "FileCatalog", back_populates="erp_system"
    )
    
    __table_args__ = (
        Index('idx_erp_systems_active', 'is_active'),
        Index('idx_erp_systems_supported', 'is_supported'),
    )
    
    def __repr__(self):
        return f"<ERPSystem(code='{self.system_code}', name='{self.system_name}')>"



class ERPModule(Base, UUIDMixin, TimestampMixin):
    """
    ERP Module table - Modules/applications within each ERP system.
    
    Examples for Oracle Fusion:
    - Financials (GL, AP, AR, CM, FA)
    - Procurement (PO, Sourcing, Supplier Portal)
    - Supply Chain (INV, OM, WMS)
    - HCM (Core HR, Payroll, Recruiting)
    
    Examples for SAP:
    - FI (Financial Accounting)
    - CO (Controlling)
    - MM (Materials Management)
    - SD (Sales & Distribution)
    
    Stored in Platform DB.
    """
    __tablename__ = "erp_modules"
    
    # Foreign keys
    erp_system_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("erp_systems.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    parent_module_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("erp_modules.id", ondelete="SET NULL"),
        index=True
    )
    
    # Module identification
    module_code: Mapped[str] = mapped_column(String(50), nullable=False)
    """ "Module code (e.g., 'GL', 'AP', 'HCM')"""
    
    module_name: Mapped[str] = mapped_column(String(255), nullable=False)
    """Display name (e.g., 'General Ledger', 'Accounts Payable')"""
    
    # Classification - MUST MATCH DATABASE SCHEMA
    functional_area: Mapped[str | None] = mapped_column(String(100))
    """Functional area (e.g., 'Finance', 'Procurement', 'HCM', 'SCM')"""
    
    sub_area: Mapped[str | None] = mapped_column(String(100))
    """Sub-area within functional area"""
    
    # Module details
    description: Mapped[str | None] = mapped_column(Text)
    
    # Hierarchy
    level: Mapped[int] = mapped_column(Integer, default=1)
    """1=top-level module, 2=sub-module"""
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    erp_system: Mapped["ERPSystem"] = relationship("ERPSystem", back_populates="modules")
    parent_module: Mapped["ERPModule | None"] = relationship(
        "ERPModule", remote_side="ERPModule.id", foreign_keys=[parent_module_id]
    )
    entity_types: Mapped[List["EntityType"]] = relationship(
        "EntityType", back_populates="erp_module"
    )
    # FileCatalog relationship - linked via erp_module_id FK in file_catalog table
    files: Mapped[List["FileCatalog"]] = relationship(
        "FileCatalog", 
        back_populates="erp_module",
        foreign_keys="FileCatalog.erp_module_id"
    )
    
    __table_args__ = (
        UniqueConstraint('erp_system_id', 'module_code', name='uq_module_code_per_system'),
        Index('idx_erp_modules_functional_area', 'functional_area'),
        Index('idx_erp_modules_active', 'is_active'),
    )
    
    def __repr__(self):
        return f"<ERPModule(code='{self.module_code}', name='{self.module_name}')>"

# ==================== ENTITY TYPES & RELATIONSHIPS ====================

class EntityType(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """
    Entity Type table - Catalog of business entity types.
    
    Supports:
    - Predefined entity types (Supplier, Customer, Employee, etc.)
    - Custom entity types defined by clients
    - Entity hierarchies (Supplier → Supplier-Sites → Supplier-Contacts)
    - ERP module association
    
    Examples:
    - Supplier Master (top-level)
      ├─ Supplier Sites (child)
      └─ Supplier Contacts (child)
    
    - Employee Master (top-level)
      ├─ Employee Salary (child)
      └─ Employee Jobs (child)
    
    Stored in Platform DB.
    """
    __tablename__ = "entity_types"
    
    # Foreign keys
    erp_module_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("erp_modules.id", ondelete="SET NULL"),
        index=True
    )
    parent_entity_type_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("entity_types.id", ondelete="SET NULL"),
        index=True
    )
    
    # Entity identification
    entity_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    """Unique code (e.g., 'SUPPLIER_MASTER', 'EMP_SALARY', 'CUSTOMER_CONTACTS')"""
    
    entity_name: Mapped[str] = mapped_column(String(255), nullable=False)
    """Display name (e.g., 'Supplier Master Data', 'Employee Salary')"""
    
    # Classification
    category: Mapped[str | None] = mapped_column(String(100))
    """Category (e.g., 'MASTER', 'TRANSACTION', 'REFERENCE', 'SETUP')"""
    
    domain: Mapped[str | None] = mapped_column(String(100))
    """Business domain (e.g., 'PROCUREMENT', 'HCM', 'FINANCE', 'SUPPLY_CHAIN')"""
    
    # Hierarchy
    level: Mapped[int] = mapped_column(Integer, default=1)
    """1=top-level entity, 2=child, 3=grandchild"""
    
    is_standalone: Mapped[bool] = mapped_column(Boolean, default=True)
    """Can exist independently (True) or requires parent (False)"""
    
    # Details
    description: Mapped[str | None] = mapped_column(Text)
    
    # ERP mapping
    erp_object_name: Mapped[str | None] = mapped_column(String(255))
    """Object name in target ERP (e.g., 'POZ_SUPPLIERS', 'PER_ALL_PEOPLE_F')"""
    
    fbdi_template_name: Mapped[str | None] = mapped_column(String(255))
    """FBDI template name if applicable"""
    
    api_endpoint: Mapped[str | None] = mapped_column(String(500))
    """REST API endpoint if applicable"""
    
    # Data characteristics
    expected_row_count_range: Mapped[str | None] = mapped_column(String(50))
    """Expected volume (e.g., '1K-10K', '10K-100K', '100K+')"""
    
    typical_columns: Mapped[list | None] = mapped_column(JSON)
    """List of typical column names for this entity"""
    
    required_columns: Mapped[list | None] = mapped_column(JSON)
    """List of required/mandatory columns"""
    
    # Load method configuration fields
    default_load_method: Mapped[str | None] = mapped_column(
        String(50), nullable=True,
        comment="Default load method for this entity (FBDI, REST_API, etc.)"
    )
    
    supported_load_methods: Mapped[list | None] = mapped_column(
        JSON, nullable=True,
        comment="Array of supported load methods"
    )
    
    load_method_configs: Mapped[dict | None] = mapped_column(
        JSON, nullable=True,
        comment="Configuration for each supported load method"
    )
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_system_defined: Mapped[bool] = mapped_column(Boolean, default=False)
    """System-defined (True) or custom client-defined (False)"""
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)

    # Discovery columns (added by migration 0033)
    discovery_run_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("discovery_runs.id", ondelete="SET NULL"),
        nullable=True
    )
    is_discovered: Mapped[bool] = mapped_column(Boolean, default=False)
    """True if this entity type was auto-discovered (vs manually seeded)"""

    oracle_resource_name: Mapped[str | None] = mapped_column(String(500))
    """Oracle REST resource path (e.g. 'invoices', 'suppliers')"""

    # Relationships
    erp_module: Mapped["ERPModule | None"] = relationship("ERPModule", back_populates="entity_types")
    parent_entity_type: Mapped["EntityType | None"] = relationship(
        "EntityType", remote_side="EntityType.id", foreign_keys=[parent_entity_type_id]
    )
    
    relationships_as_parent: Mapped[List["EntityRelationship"]] = relationship(
        "EntityRelationship", 
        foreign_keys="EntityRelationship.parent_entity_type_id",
        back_populates="parent_entity_type"
    )
    
    relationships_as_child: Mapped[List["EntityRelationship"]] = relationship(
        "EntityRelationship",
        foreign_keys="EntityRelationship.child_entity_type_id",
        back_populates="child_entity_type"
    )
    
    # FileCatalog relationship
    files: Mapped[List["FileCatalog"]] = relationship(
        "FileCatalog", back_populates="entity_type"
    )
    
    __table_args__ = (
        Index('idx_entity_types_category', 'category'),
        Index('idx_entity_types_domain', 'domain'),
        Index('idx_entity_types_level', 'level'),
        Index('idx_entity_types_system_defined', 'is_system_defined'),
    )
    
    def __repr__(self):
        return f"<EntityType(code='{self.entity_code}', name='{self.entity_name}')>"


class EntityRelationship(Base, UUIDMixin, TimestampMixin):
    """
    Entity Relationship table - Defines parent-child relationships between entity types.
    
    Examples:
    - Supplier Master (parent) → Supplier Sites (child)
    - Supplier Sites (parent) → Supplier Contacts (child)
    - Employee Master (parent) → Employee Jobs (child)
    - Customer Master (parent) → Customer Addresses (child)
    
    Enables:
    - Dependency tracking
    - Load order determination
    - Data validation (child requires parent)
    
    Stored in Platform DB.
    """
    __tablename__ = "entity_relationships"
    
    # Foreign keys
    parent_entity_type_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("entity_types.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    child_entity_type_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("entity_types.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Relationship details
    relationship_type: Mapped[str] = mapped_column(String(50), nullable=False)
    """
    Relationship type:
    - ONE_TO_MANY (e.g., Supplier → Sites)
    - ONE_TO_ONE (e.g., Employee → Salary)
    - MANY_TO_MANY (rare in master data)
    """
    
    cardinality: Mapped[str | None] = mapped_column(String(20))
    """Cardinality (e.g., '1:N', '1:1', 'N:M')"""
    
    # Dependency
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=False)
    """Child MUST have parent (True) or optional (False)"""
    
    load_order_priority: Mapped[int] = mapped_column(Integer, default=100)
    """Lower number = load earlier (e.g., parent=10, child=20)"""
    
    # Join/linking
    parent_key_column: Mapped[str | None] = mapped_column(String(100))
    """Parent key column name"""
    
    child_foreign_key_column: Mapped[str | None] = mapped_column(String(100))
    """Child foreign key column name"""
    
    # Description
    description: Mapped[str | None] = mapped_column(Text)
    
    # Metadata
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON)
    
    # Relationships
    parent_entity_type: Mapped["EntityType"] = relationship(
        "EntityType",
        foreign_keys=[parent_entity_type_id],
        back_populates="relationships_as_parent"
    )
    child_entity_type: Mapped["EntityType"] = relationship(
        "EntityType",
        foreign_keys=[child_entity_type_id],
        back_populates="relationships_as_child"
    )
    
    __table_args__ = (
        UniqueConstraint(
            'parent_entity_type_id', 'child_entity_type_id',
            name='uq_entity_relationship'
        ),
        Index('idx_entity_relationships_type', 'relationship_type'),
        Index('idx_entity_relationships_load_order', 'load_order_priority'),
    )
    
    def __repr__(self):
        return f"<EntityRelationship(parent→child, type='{self.relationship_type}')>"
