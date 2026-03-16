"""
DataForge AI — Fusion Enterprise Structure & Reference Object Models (Client Data DB).

Phase 3 of Reference Data Framework:
31 tables holding extracted Oracle Fusion Cloud configuration data,
scoped to snapshots via snapshot_id FK to ref_snapshots.

Sections:
  4.1  Enterprise Structure (5): ledger, legal_entity, business_unit, bu_le_map, ledger_le_map
  4.2  Code Sets & Values (4): code_set, code_value, code_value_alias, code_value_attr
  4.3  Hierarchies (3): hierarchy, hierarchy_node, hierarchy_edge
  4.4  Chart of Accounts (3): coa, coa_segment, segment_value
  4.5  Geography (1): location
  4.6  Items & Inventory (5): item_org, uom, uom_conversion, category_set, category
  4.7  HCM (4): department, job, grade, position
  4.8  Financial (4): payment_term, tax_code, bank, bank_branch
  4.9  Flexfields (2): flexfield, flexfield_segment

All models use ClientDataBase (Client Data DB) with UUID(as_uuid=True).
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import ClientDataBase


# ============================================================================
# File-local mixin — shared columns for all Fusion reference object tables
# ============================================================================


class _FusionRefBase:
    """Mixin providing PK, snapshot FK, and audit timestamps."""

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    snapshot_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_snapshots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("NOW()")
    )


# ============================================================================
# 4.1  Enterprise Structure (5)
# ============================================================================


class RefFusionLedger(ClientDataBase, _FusionRefBase):
    """Fusion General Ledger definitions."""

    __tablename__ = "ref_fusion_ledger"

    ledger_name: Mapped[str] = mapped_column(String(200), nullable=False)
    ledger_short_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    ledger_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="PRIMARY, SECONDARY, REPORTING"
    )
    currency_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    coa_name: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Chart of Accounts name (soft ref)"
    )
    calendar_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    period_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "ledger_name", name="uq_ref_fusion_ledger_snapshot_name"),
        Index("ix_ref_fusion_ledger_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_ledger_type", "ledger_type"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionLedger({self.ledger_name})>"


class RefFusionLegalEntity(ClientDataBase, _FusionRefBase):
    """Fusion Legal Entity definitions."""

    __tablename__ = "ref_fusion_legal_entity"

    legal_entity_name: Mapped[str] = mapped_column(String(300), nullable=False)
    legal_entity_identifier: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    country_code: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    registration_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    legal_entity_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="LEGAL_EMPLOYER, PAYROLL_STATUTORY_UNIT, etc."
    )
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationships
    business_units: Mapped[List["RefFusionBusinessUnit"]] = relationship(
        "RefFusionBusinessUnit", back_populates="legal_entity",
        cascade="all, delete-orphan", lazy="dynamic",
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "legal_entity_name", name="uq_ref_fusion_le_snapshot_name"),
        Index("ix_ref_fusion_le_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_le_country", "country_code"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionLegalEntity({self.legal_entity_name})>"


class RefFusionBusinessUnit(ClientDataBase, _FusionRefBase):
    """Fusion Business Unit definitions."""

    __tablename__ = "ref_fusion_business_unit"

    bu_name: Mapped[str] = mapped_column(String(300), nullable=False)
    bu_short_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    bu_type: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="e.g. PAYABLES, RECEIVABLES, GENERAL_LEDGER"
    )

    # FK to legal entity within same snapshot
    legal_entity_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_legal_entity.id", ondelete="SET NULL"),
        nullable=True,
    )

    manager_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    status: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="ACTIVE, INACTIVE"
    )
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationship
    legal_entity: Mapped[Optional["RefFusionLegalEntity"]] = relationship(
        "RefFusionLegalEntity", back_populates="business_units"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "bu_name", name="uq_ref_fusion_bu_snapshot_name"),
        Index("ix_ref_fusion_bu_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_bu_le", "legal_entity_id"),
        Index("ix_ref_fusion_bu_type", "bu_type"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionBusinessUnit({self.bu_name})>"


class RefFusionBuLeMap(ClientDataBase, _FusionRefBase):
    """Business Unit ↔ Legal Entity mapping (effective-dated)."""

    __tablename__ = "ref_fusion_bu_le_map"

    bu_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_business_unit.id", ondelete="CASCADE"),
        nullable=False,
    )
    legal_entity_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_legal_entity.id", ondelete="CASCADE"),
        nullable=False,
    )
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_primary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "bu_id", "legal_entity_id", name="uq_ref_fusion_bu_le_map"),
        Index("ix_ref_fusion_bu_le_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_bu_le_bu", "bu_id"),
        Index("ix_ref_fusion_bu_le_le", "legal_entity_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionBuLeMap(bu={self.bu_id}, le={self.legal_entity_id})>"


class RefFusionLedgerLeMap(ClientDataBase, _FusionRefBase):
    """Ledger ↔ Legal Entity mapping (effective-dated)."""

    __tablename__ = "ref_fusion_ledger_le_map"

    ledger_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_ledger.id", ondelete="CASCADE"),
        nullable=False,
    )
    legal_entity_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_legal_entity.id", ondelete="CASCADE"),
        nullable=False,
    )
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("snapshot_id", "ledger_id", "legal_entity_id", name="uq_ref_fusion_ledger_le_map"),
        Index("ix_ref_fusion_ledger_le_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_ledger_le_ledger", "ledger_id"),
        Index("ix_ref_fusion_ledger_le_le", "legal_entity_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionLedgerLeMap(ledger={self.ledger_id}, le={self.legal_entity_id})>"


# ============================================================================
# 4.2  Code Sets & Values (4)
# ============================================================================


class RefFusionCodeSet(ClientDataBase, _FusionRefBase):
    """Fusion Lookup Types, Value Sets, Profile Options."""

    __tablename__ = "ref_fusion_code_set"

    code_set_key: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default="LOOKUP",
        comment="LOOKUP, VALUE_SET, PROFILE_OPTION",
    )
    display_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    module: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="e.g. FND, AP, AR, GL, PO, INV, HCM"
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationships
    values: Mapped[List["RefFusionCodeValue"]] = relationship(
        "RefFusionCodeValue", back_populates="code_set",
        cascade="all, delete-orphan", lazy="dynamic",
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "code_set_key", name="uq_ref_fusion_code_set_key"),
        Index("ix_ref_fusion_code_set_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_code_set_kind", "kind"),
        Index("ix_ref_fusion_code_set_module", "module"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionCodeSet({self.code_set_key} [{self.kind}])>"


class RefFusionCodeValue(ClientDataBase, _FusionRefBase):
    """Individual values within a code set (lookup value, value set value, etc.)."""

    __tablename__ = "ref_fusion_code_value"

    code_set_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_code_set.id", ondelete="CASCADE"),
        nullable=False,
    )

    code: Mapped[str] = mapped_column(String(200), nullable=False)
    meaning: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tag: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Lookup tag for sub-grouping"
    )
    display_sequence: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationships
    code_set: Mapped["RefFusionCodeSet"] = relationship(
        "RefFusionCodeSet", back_populates="values"
    )
    aliases: Mapped[List["RefFusionCodeValueAlias"]] = relationship(
        "RefFusionCodeValueAlias", back_populates="code_value",
        cascade="all, delete-orphan", lazy="selectin",
    )
    attrs: Mapped[List["RefFusionCodeValueAttr"]] = relationship(
        "RefFusionCodeValueAttr", back_populates="code_value",
        cascade="all, delete-orphan", lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("code_set_id", "code", name="uq_ref_fusion_code_value_set_code"),
        Index("ix_ref_fusion_code_value_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_code_value_set", "code_set_id"),
        Index("ix_ref_fusion_code_value_enabled", "is_enabled"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionCodeValue({self.code})>"


class RefFusionCodeValueAlias(ClientDataBase, _FusionRefBase):
    """Alternate names for a code value (synonym, source code, abbreviation)."""

    __tablename__ = "ref_fusion_code_value_alias"

    code_value_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_code_value.id", ondelete="CASCADE"),
        nullable=False,
    )

    alias_text: Mapped[str] = mapped_column(String(500), nullable=False)
    alias_type: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default="SYNONYM",
        comment="SYNONYM, SOURCE_CODE, ABBREVIATION",
    )
    source_system: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Relationship
    code_value: Mapped["RefFusionCodeValue"] = relationship(
        "RefFusionCodeValue", back_populates="aliases"
    )

    __table_args__ = (
        UniqueConstraint("code_value_id", "alias_text", name="uq_ref_fusion_cv_alias_text"),
        Index("ix_ref_fusion_cv_alias_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_cv_alias_value", "code_value_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionCodeValueAlias({self.alias_text} [{self.alias_type}])>"


class RefFusionCodeValueAttr(ClientDataBase, _FusionRefBase):
    """EAV extension attributes on code values."""

    __tablename__ = "ref_fusion_code_value_attr"

    code_value_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_code_value.id", ondelete="CASCADE"),
        nullable=False,
    )

    attr_key: Mapped[str] = mapped_column(String(100), nullable=False)
    attr_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attr_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="STRING, NUMBER, DATE, BOOLEAN"
    )

    # Relationship
    code_value: Mapped["RefFusionCodeValue"] = relationship(
        "RefFusionCodeValue", back_populates="attrs"
    )

    __table_args__ = (
        UniqueConstraint("code_value_id", "attr_key", name="uq_ref_fusion_cv_attr_key"),
        Index("ix_ref_fusion_cv_attr_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_cv_attr_value", "code_value_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionCodeValueAttr({self.attr_key}={self.attr_value})>"


# ============================================================================
# 4.3  Hierarchies (3)
# ============================================================================


class RefFusionHierarchy(ClientDataBase, _FusionRefBase):
    """Fusion hierarchy definitions (org, cost center, account, etc.)."""

    __tablename__ = "ref_fusion_hierarchy"

    hierarchy_key: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default="ORG",
        comment="ORG, COST_CENTER, ACCOUNT, LOCATION, CATEGORY, CUSTOM",
    )
    hierarchy_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    version_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Tree version label"
    )
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationships
    nodes: Mapped[List["RefFusionHierarchyNode"]] = relationship(
        "RefFusionHierarchyNode", back_populates="hierarchy",
        cascade="all, delete-orphan", lazy="dynamic",
    )
    edges: Mapped[List["RefFusionHierarchyEdge"]] = relationship(
        "RefFusionHierarchyEdge", back_populates="hierarchy",
        cascade="all, delete-orphan", lazy="dynamic",
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "hierarchy_key", name="uq_ref_fusion_hierarchy_key"),
        Index("ix_ref_fusion_hierarchy_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_hierarchy_kind", "kind"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionHierarchy({self.hierarchy_key} [{self.kind}])>"


class RefFusionHierarchyNode(ClientDataBase, _FusionRefBase):
    """A node within a hierarchy tree."""

    __tablename__ = "ref_fusion_hierarchy_node"

    hierarchy_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_hierarchy.id", ondelete="CASCADE"),
        nullable=False,
    )

    node_code: Mapped[str] = mapped_column(String(100), nullable=False)
    node_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    node_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="e.g. DETAIL, PARENT, ROOT"
    )
    is_leaf: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationship
    hierarchy: Mapped["RefFusionHierarchy"] = relationship(
        "RefFusionHierarchy", back_populates="nodes"
    )

    __table_args__ = (
        UniqueConstraint("hierarchy_id", "node_code", name="uq_ref_fusion_hier_node_code"),
        Index("ix_ref_fusion_hier_node_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_hier_node_hier", "hierarchy_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionHierarchyNode({self.node_code})>"


class RefFusionHierarchyEdge(ClientDataBase, _FusionRefBase):
    """Parent→child edge within a hierarchy tree."""

    __tablename__ = "ref_fusion_hierarchy_edge"

    hierarchy_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_hierarchy.id", ondelete="CASCADE"),
        nullable=False,
    )
    parent_node_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_hierarchy_node.id", ondelete="CASCADE"),
        nullable=False,
    )
    child_node_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_hierarchy_node.id", ondelete="CASCADE"),
        nullable=False,
    )

    depth: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Relationship
    hierarchy: Mapped["RefFusionHierarchy"] = relationship(
        "RefFusionHierarchy", back_populates="edges"
    )

    __table_args__ = (
        UniqueConstraint(
            "hierarchy_id", "parent_node_id", "child_node_id",
            name="uq_ref_fusion_hier_edge",
        ),
        Index("ix_ref_fusion_hier_edge_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_hier_edge_hier", "hierarchy_id"),
        Index("ix_ref_fusion_hier_edge_parent", "parent_node_id"),
        Index("ix_ref_fusion_hier_edge_child", "child_node_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionHierarchyEdge(parent={self.parent_node_id}, child={self.child_node_id})>"


# ============================================================================
# 4.4  Chart of Accounts (3)
# ============================================================================


class RefFusionCoa(ClientDataBase, _FusionRefBase):
    """Fusion Chart of Accounts structure."""

    __tablename__ = "ref_fusion_coa"

    coa_name: Mapped[str] = mapped_column(String(200), nullable=False)
    coa_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="e.g. GL, COST, BUDGET"
    )
    segment_separator: Mapped[Optional[str]] = mapped_column(
        String(5), nullable=True, server_default="-"
    )
    num_segments: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationships
    segments: Mapped[List["RefFusionCoaSegment"]] = relationship(
        "RefFusionCoaSegment", back_populates="coa",
        cascade="all, delete-orphan", lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "coa_name", name="uq_ref_fusion_coa_snapshot_name"),
        Index("ix_ref_fusion_coa_snapshot", "snapshot_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionCoa({self.coa_name})>"


class RefFusionCoaSegment(ClientDataBase, _FusionRefBase):
    """A segment within a Chart of Accounts."""

    __tablename__ = "ref_fusion_coa_segment"

    coa_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_coa.id", ondelete="CASCADE"),
        nullable=False,
    )

    segment_number: Mapped[int] = mapped_column(Integer, nullable=False)
    segment_name: Mapped[str] = mapped_column(String(100), nullable=False)
    segment_label: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    value_set_key: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Link to code_set_key in ref_fusion_code_set"
    )
    max_length: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_qualifier: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false",
        comment="True if this is the natural account, balancing, cost center, etc. qualifier",
    )
    qualifier_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True,
        comment="NATURAL_ACCOUNT, BALANCING, COST_CENTER, INTERCOMPANY, SECONDARY_TRACKING",
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationship
    coa: Mapped["RefFusionCoa"] = relationship(
        "RefFusionCoa", back_populates="segments"
    )
    values: Mapped[List["RefFusionSegmentValue"]] = relationship(
        "RefFusionSegmentValue", back_populates="segment",
        cascade="all, delete-orphan", lazy="dynamic",
    )

    __table_args__ = (
        UniqueConstraint("coa_id", "segment_number", name="uq_ref_fusion_coa_seg_number"),
        Index("ix_ref_fusion_coa_seg_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_coa_seg_coa", "coa_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionCoaSegment({self.segment_name} #{self.segment_number})>"


class RefFusionSegmentValue(ClientDataBase, _FusionRefBase):
    """Individual values within a COA segment."""

    __tablename__ = "ref_fusion_segment_value"

    segment_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_coa_segment.id", ondelete="CASCADE"),
        nullable=False,
    )

    value: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    account_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="ASSET, LIABILITY, EXPENSE, REVENUE, EQUITY"
    )
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
    is_summary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false",
        comment="True = parent node, False = detail/posting level",
    )

    # Relationship
    segment: Mapped["RefFusionCoaSegment"] = relationship(
        "RefFusionCoaSegment", back_populates="values"
    )

    __table_args__ = (
        UniqueConstraint("segment_id", "value", name="uq_ref_fusion_seg_value"),
        Index("ix_ref_fusion_seg_val_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_seg_val_segment", "segment_id"),
        Index("ix_ref_fusion_seg_val_enabled", "is_enabled"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionSegmentValue({self.value})>"


# ============================================================================
# 4.5  Geography (1)
# ============================================================================


class RefFusionLocation(ClientDataBase, _FusionRefBase):
    """Fusion HR / Inventory locations."""

    __tablename__ = "ref_fusion_location"

    location_code: Mapped[str] = mapped_column(String(100), nullable=False)
    location_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    location_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="OFFICE, WAREHOUSE, PLANT, VIRTUAL"
    )
    address_line_1: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    address_line_2: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    state_province: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    country_iso2: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    region: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    timezone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "location_code", name="uq_ref_fusion_location_code"),
        Index("ix_ref_fusion_location_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_location_country", "country_iso2"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionLocation({self.location_code})>"


# ============================================================================
# 4.6  Items & Inventory (5)
# ============================================================================


class RefFusionItemOrg(ClientDataBase, _FusionRefBase):
    """Fusion Inventory Organizations."""

    __tablename__ = "ref_fusion_item_org"

    org_code: Mapped[str] = mapped_column(String(50), nullable=False)
    org_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    org_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="MASTER, INVENTORY, MANUFACTURING"
    )
    is_master_org: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    legal_entity_name: Mapped[Optional[str]] = mapped_column(
        String(300), nullable=True, comment="Soft ref to legal entity"
    )
    country_code: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "org_code", name="uq_ref_fusion_item_org_code"),
        Index("ix_ref_fusion_item_org_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_item_org_master", "is_master_org"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionItemOrg({self.org_code})>"


class RefFusionUom(ClientDataBase, _FusionRefBase):
    """Fusion Units of Measure."""

    __tablename__ = "ref_fusion_uom"

    uom_code: Mapped[str] = mapped_column(String(30), nullable=False)
    uom_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    uom_class: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="e.g. Weight, Length, Volume, Time, Quantity"
    )
    base_uom_code: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="Base UOM for this class"
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "uom_code", name="uq_ref_fusion_uom_code"),
        Index("ix_ref_fusion_uom_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_uom_class", "uom_class"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionUom({self.uom_code})>"


class RefFusionUomConversion(ClientDataBase, _FusionRefBase):
    """Fusion UOM conversion factors (intra-class and inter-class). [Gap G1]"""

    __tablename__ = "ref_fusion_uom_conversion"

    from_uom: Mapped[str] = mapped_column(String(30), nullable=False)
    to_uom: Mapped[str] = mapped_column(String(30), nullable=False)
    conversion_factor: Mapped[float] = mapped_column(Float, nullable=False)
    uom_class: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="NULL = inter-class conversion"
    )
    conversion_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="INTRA_CLASS, INTER_CLASS, ITEM_SPECIFIC"
    )
    item_number: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Only for item-specific conversions"
    )
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "from_uom", "to_uom", name="uq_ref_fusion_uom_conv"),
        Index("ix_ref_fusion_uom_conv_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_uom_conv_class", "uom_class"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionUomConversion({self.from_uom} -> {self.to_uom})>"


class RefFusionCategorySet(ClientDataBase, _FusionRefBase):
    """Fusion Item Category Sets."""

    __tablename__ = "ref_fusion_category_set"

    category_set_name: Mapped[str] = mapped_column(String(200), nullable=False)
    control_level: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="MASTER, ORG"
    )
    default_category_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    functional_area: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="e.g. PURCHASING, INVENTORY, ORDER_MANAGEMENT"
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationships
    categories: Mapped[List["RefFusionCategory"]] = relationship(
        "RefFusionCategory", back_populates="category_set",
        cascade="all, delete-orphan", lazy="dynamic",
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "category_set_name", name="uq_ref_fusion_cat_set_name"),
        Index("ix_ref_fusion_cat_set_snapshot", "snapshot_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionCategorySet({self.category_set_name})>"


class RefFusionCategory(ClientDataBase, _FusionRefBase):
    """Individual categories within a category set."""

    __tablename__ = "ref_fusion_category"

    category_set_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_category_set.id", ondelete="CASCADE"),
        nullable=False,
    )

    category_code: Mapped[str] = mapped_column(String(100), nullable=False)
    category_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationship
    category_set: Mapped["RefFusionCategorySet"] = relationship(
        "RefFusionCategorySet", back_populates="categories"
    )

    __table_args__ = (
        UniqueConstraint("category_set_id", "category_code", name="uq_ref_fusion_cat_code"),
        Index("ix_ref_fusion_cat_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_cat_set", "category_set_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionCategory({self.category_code})>"


# ============================================================================
# 4.7  HCM (4)
# ============================================================================


class RefFusionDepartment(ClientDataBase, _FusionRefBase):
    """Fusion HCM Departments."""

    __tablename__ = "ref_fusion_department"

    dept_code: Mapped[str] = mapped_column(String(100), nullable=False)
    dept_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    business_unit_name: Mapped[Optional[str]] = mapped_column(
        String(300), nullable=True, comment="Soft ref to business unit"
    )
    location_code: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Soft ref to location"
    )
    manager_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "dept_code", name="uq_ref_fusion_dept_code"),
        Index("ix_ref_fusion_dept_snapshot", "snapshot_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionDepartment({self.dept_code})>"


class RefFusionJob(ClientDataBase, _FusionRefBase):
    """Fusion HCM Jobs."""

    __tablename__ = "ref_fusion_job"

    job_code: Mapped[str] = mapped_column(String(100), nullable=False)
    job_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    job_family: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    job_function: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    regular_temporary: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="REGULAR, TEMPORARY"
    )
    full_part_time: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="FULL_TIME, PART_TIME"
    )
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "job_code", name="uq_ref_fusion_job_code"),
        Index("ix_ref_fusion_job_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_job_family", "job_family"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionJob({self.job_code})>"


class RefFusionGrade(ClientDataBase, _FusionRefBase):
    """Fusion HCM Grades."""

    __tablename__ = "ref_fusion_grade"

    grade_code: Mapped[str] = mapped_column(String(100), nullable=False)
    grade_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    grade_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="e.g. GRADE, GRADE_LADDER"
    )
    set_name: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Grade set/legislative group"
    )
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "grade_code", name="uq_ref_fusion_grade_code"),
        Index("ix_ref_fusion_grade_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_grade_type", "grade_type"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionGrade({self.grade_code})>"


class RefFusionPosition(ClientDataBase, _FusionRefBase):
    """Fusion HCM Positions."""

    __tablename__ = "ref_fusion_position"

    position_code: Mapped[str] = mapped_column(String(100), nullable=False)
    position_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    dept_code: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Soft ref to department"
    )
    job_code: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Soft ref to job"
    )
    grade_code: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Soft ref to grade"
    )
    location_code: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Soft ref to location"
    )
    business_unit_name: Mapped[Optional[str]] = mapped_column(
        String(300), nullable=True, comment="Soft ref to business unit"
    )
    headcount: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fte: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "position_code", name="uq_ref_fusion_position_code"),
        Index("ix_ref_fusion_position_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_position_dept", "dept_code"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionPosition({self.position_code})>"


# ============================================================================
# 4.8  Financial (4)
# ============================================================================


class RefFusionPaymentTerm(ClientDataBase, _FusionRefBase):
    """Fusion Payment Terms."""

    __tablename__ = "ref_fusion_payment_term"

    term_name: Mapped[str] = mapped_column(String(200), nullable=False)
    term_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="IMMEDIATE, NET, DISCOUNT, INSTALLMENT"
    )
    due_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    discount_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    discount_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "term_name", name="uq_ref_fusion_payment_term_name"),
        Index("ix_ref_fusion_payment_term_snapshot", "snapshot_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionPaymentTerm({self.term_name})>"


class RefFusionTaxCode(ClientDataBase, _FusionRefBase):
    """Fusion Tax Codes — expanded with regime hierarchy (Gap G3)."""

    __tablename__ = "ref_fusion_tax_code"

    tax_code: Mapped[str] = mapped_column(String(100), nullable=False)
    tax_regime_code: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Top-level tax regime"
    )
    tax_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    tax_status_code: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="STANDARD, ZERO, EXEMPT, etc."
    )
    tax_jurisdiction: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Jurisdiction name or code"
    )
    tax_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    tax_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="VAT, GST, SALES, WITHHOLDING"
    )
    country_code: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    effective_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    effective_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "tax_code", name="uq_ref_fusion_tax_code"),
        Index("ix_ref_fusion_tax_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_tax_regime", "tax_regime_code"),
        Index("ix_ref_fusion_tax_country", "country_code"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionTaxCode({self.tax_code})>"


class RefFusionBank(ClientDataBase, _FusionRefBase):
    """Fusion Bank definitions."""

    __tablename__ = "ref_fusion_bank"

    bank_name: Mapped[str] = mapped_column(String(300), nullable=False)
    bank_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    bank_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    country_code: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    institution_type: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="BANK, CLEARING_HOUSE, etc."
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationships
    branches: Mapped[List["RefFusionBankBranch"]] = relationship(
        "RefFusionBankBranch", back_populates="bank",
        cascade="all, delete-orphan", lazy="dynamic",
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "bank_name", name="uq_ref_fusion_bank_name"),
        Index("ix_ref_fusion_bank_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_bank_country", "country_code"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionBank({self.bank_name})>"


class RefFusionBankBranch(ClientDataBase, _FusionRefBase):
    """Fusion Bank Branch definitions."""

    __tablename__ = "ref_fusion_bank_branch"

    bank_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_bank.id", ondelete="CASCADE"),
        nullable=False,
    )

    branch_name: Mapped[str] = mapped_column(String(300), nullable=False)
    branch_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    swift_code: Mapped[Optional[str]] = mapped_column(String(11), nullable=True)
    ifsc_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    sort_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    routing_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    address_line_1: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    country_code: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationship
    bank: Mapped["RefFusionBank"] = relationship(
        "RefFusionBank", back_populates="branches"
    )

    __table_args__ = (
        UniqueConstraint("bank_id", "branch_name", name="uq_ref_fusion_bank_branch_name"),
        Index("ix_ref_fusion_bank_branch_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_bank_branch_bank", "bank_id"),
        Index("ix_ref_fusion_bank_branch_swift", "swift_code"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionBankBranch({self.branch_name})>"


# ============================================================================
# 4.9  Flexfields (2) — Gap G2
# ============================================================================


class RefFusionFlexfield(ClientDataBase, _FusionRefBase):
    """Fusion Descriptive/Key Flexfield definitions."""

    __tablename__ = "ref_fusion_flexfield"

    flexfield_code: Mapped[str] = mapped_column(String(200), nullable=False)
    flexfield_name: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    entity_name: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Fusion entity this DFF/KFF extends"
    )
    flexfield_type: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default="DFF",
        comment="DFF = Descriptive, KFF = Key Flexfield",
    )
    module: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="e.g. AP, AR, GL, PO, INV, HCM"
    )
    context_segment_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="Context / structure-determining segment"
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )

    # Relationships
    segments: Mapped[List["RefFusionFlexfieldSegment"]] = relationship(
        "RefFusionFlexfieldSegment", back_populates="flexfield",
        cascade="all, delete-orphan", lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("snapshot_id", "flexfield_code", name="uq_ref_fusion_flexfield_code"),
        Index("ix_ref_fusion_flexfield_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_flexfield_type", "flexfield_type"),
        Index("ix_ref_fusion_flexfield_module", "module"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionFlexfield({self.flexfield_code} [{self.flexfield_type}])>"


class RefFusionFlexfieldSegment(ClientDataBase, _FusionRefBase):
    """Individual segments within a flexfield."""

    __tablename__ = "ref_fusion_flexfield_segment"

    flexfield_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ref_fusion_flexfield.id", ondelete="CASCADE"),
        nullable=False,
    )

    segment_code: Mapped[str] = mapped_column(String(100), nullable=False)
    segment_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    segment_number: Mapped[int] = mapped_column(Integer, nullable=False)
    column_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="DB column (e.g. ATTRIBUTE1)"
    )
    value_set_key: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Link to code_set_key in ref_fusion_code_set"
    )
    data_type: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="VARCHAR2, NUMBER, DATE"
    )
    max_length: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    is_displayed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
    context_value: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="Context code this segment belongs to (NULL = global)"
    )
    default_value: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationship
    flexfield: Mapped["RefFusionFlexfield"] = relationship(
        "RefFusionFlexfield", back_populates="segments"
    )

    __table_args__ = (
        UniqueConstraint("flexfield_id", "segment_code", name="uq_ref_fusion_ff_seg_code"),
        Index("ix_ref_fusion_ff_seg_snapshot", "snapshot_id"),
        Index("ix_ref_fusion_ff_seg_flexfield", "flexfield_id"),
    )

    def __repr__(self) -> str:
        return f"<RefFusionFlexfieldSegment({self.segment_code} #{self.segment_number})>"
