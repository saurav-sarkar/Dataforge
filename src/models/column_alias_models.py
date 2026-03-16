"""
Column Alias Models — Equivalence groups for column name mapping.

Two tables:
- ColumnAliasGroup: Named group (e.g. "Supplier Name Variants")
- ColumnAliasEntry: Individual column name within a group (e.g. "vendor_name")

Used by D2 scoring to resolve aliases when checking mandatory columns.
"""
from sqlalchemy import Column, String, Text, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PostgreSQL_UUID
from sqlalchemy.orm import relationship

from src.models.base import Base, TimestampMixin, UUIDMixin


class ColumnAliasGroup(UUIDMixin, TimestampMixin, Base):
    """Named equivalence group for column aliases."""
    __tablename__ = 'column_alias_groups'

    group_name = Column(String(200), unique=True, nullable=False)
    description = Column(Text, nullable=True)

    entries = relationship(
        'ColumnAliasEntry',
        back_populates='group',
        cascade='all, delete-orphan',
        lazy='selectin',
    )

    def __repr__(self):
        return f"<ColumnAliasGroup(id={self.id}, name={self.group_name!r})>"


class ColumnAliasEntry(UUIDMixin, TimestampMixin, Base):
    """Individual column name within an alias group."""
    __tablename__ = 'column_alias_entries'
    __table_args__ = (
        UniqueConstraint('group_id', 'col_name', name='uq_alias_entry_group_col'),
    )

    group_id = Column(
        PostgreSQL_UUID(as_uuid=False),
        ForeignKey('column_alias_groups.id', ondelete='CASCADE'),
        nullable=False, index=True,
    )
    col_name = Column(String(200), nullable=False)

    group = relationship('ColumnAliasGroup', back_populates='entries')

    def __repr__(self):
        return f"<ColumnAliasEntry(id={self.id}, col={self.col_name!r}, group={self.group_id})>"
