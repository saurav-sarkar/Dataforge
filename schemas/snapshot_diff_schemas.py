"""Schemas for Fusion snapshot diff comparison."""

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class SnapshotDiffRequest(BaseModel):
    """Request to compare two snapshots."""

    base_snapshot_id: str
    compare_snapshot_id: str

    model_config = ConfigDict(from_attributes=True)


class ObjectDiffSummary(BaseModel):
    """Per-object diff summary between two snapshots."""

    object_name: str
    object_category: Optional[str] = None
    base_count: int
    compare_count: int
    status: str  # ADDED, REMOVED, CHANGED, UNCHANGED

    model_config = ConfigDict(from_attributes=True)


class SnapshotDiffResponse(BaseModel):
    """Object-level diff between two snapshots."""

    base_snapshot_id: str
    compare_snapshot_id: str
    summary: list[ObjectDiffSummary]
    total_added: int
    total_removed: int
    total_changed: int
    total_unchanged: int

    model_config = ConfigDict(from_attributes=True)


class ObjectRecordDiffRequest(BaseModel):
    """Request for record-level diff of a specific object."""

    base_snapshot_id: str
    compare_snapshot_id: str
    object_name: str

    model_config = ConfigDict(from_attributes=True)


class RecordDiff(BaseModel):
    """A single record difference."""

    natural_key: dict[str, Any]
    status: str  # ADDED, REMOVED, MODIFIED
    changes: Optional[dict[str, dict[str, Any]]] = None  # {column: {old: X, new: Y}}

    model_config = ConfigDict(from_attributes=True)


class ObjectRecordDiffResponse(BaseModel):
    """Record-level diff for a specific object type."""

    object_name: str
    added: int
    removed: int
    modified: int
    records: list[RecordDiff]

    model_config = ConfigDict(from_attributes=True)
