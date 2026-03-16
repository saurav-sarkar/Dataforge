"""
Pydantic schemas for Fusion Instance & Snapshot infrastructure.

Phase 2 of Reference Data Framework — Client Data DB.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Fusion Instance schemas
# ============================================================================

class FusionInstanceCreate(BaseModel):
    """Create a new Fusion Cloud instance."""

    project_id: str = Field(..., description="DASM project UUID")
    instance_name: str = Field(..., max_length=200, description="e.g. ACME Corp DEV")
    instance_code: str = Field(..., max_length=50, description="Short code e.g. ACME_DEV")
    environment_type: str = Field(
        "DEV", max_length=20,
        description="DEV, SIT, UAT, PROD, SANDBOX",
    )
    pod_url: Optional[str] = Field(None, max_length=500, description="Fusion pod URL")
    fusion_release: Optional[str] = Field(None, max_length=50, description="e.g. 24B, 25A")
    bip_service: Optional[str] = Field(None, max_length=20, description="BIP pod: FSCM, HCM, CRM")
    dfminer_connection_id: Optional[str] = Field(None, description="DFMiner connection UUID")
    description: Optional[str] = Field(None, description="Notes")


class FusionInstanceUpdate(BaseModel):
    """Update a Fusion Cloud instance. All fields optional."""

    instance_name: Optional[str] = Field(None, max_length=200)
    instance_code: Optional[str] = Field(None, max_length=50)
    environment_type: Optional[str] = Field(None, max_length=20)
    pod_url: Optional[str] = Field(None, max_length=500)
    fusion_release: Optional[str] = Field(None, max_length=50)
    bip_service: Optional[str] = Field(None, max_length=20)
    dfminer_connection_id: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class FusionInstanceResponse(BaseModel):
    """Full Fusion instance with timestamps."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    instance_name: str
    instance_code: str
    environment_type: str
    pod_url: Optional[str] = None
    fusion_release: Optional[str] = None
    bip_service: Optional[str] = None
    dfminer_connection_id: Optional[str] = None
    description: Optional[str] = None
    is_active: bool
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    snapshot_count: int = Field(0, description="Number of snapshots for this instance")


class FusionInstanceListResponse(BaseModel):
    """Paginated list of Fusion instances."""

    items: list[FusionInstanceResponse]
    total: int


# ============================================================================
# Snapshot schemas
# ============================================================================

class RefSnapshotCreate(BaseModel):
    """Create a new snapshot."""

    instance_id: str = Field(..., description="Fusion instance UUID")
    snapshot_label: str = Field(..., max_length=200, description="e.g. 2026-03-03 Full Extract")
    snapshot_type: str = Field(
        "FULL", max_length=20,
        description="FULL, INCREMENTAL, SELECTIVE",
    )
    extracted_by: Optional[str] = Field(None, max_length=100, description="User who triggered")


class RefSnapshotObjectResponse(BaseModel):
    """Per-object extraction status within a snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    snapshot_id: str
    object_name: str
    object_category: Optional[str] = None
    record_count: int = 0
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    dfminer_query_id: Optional[str] = None
    bip_sql_hash: Optional[str] = None
    target_table: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class RefSnapshotResponse(BaseModel):
    """Full snapshot with nested object list."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    instance_id: str
    snapshot_label: str
    snapshot_type: str
    status: str
    extracted_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    extracted_by: Optional[str] = None
    object_count: int = 0
    total_rows: int = 0
    checksum: Optional[str] = None
    error_message: Optional[str] = None
    metadata_: Optional[dict[str, Any]] = Field(None, alias="metadata_")
    created_at: datetime
    updated_at: datetime
    objects: list[RefSnapshotObjectResponse] = Field(default_factory=list)


class RefSnapshotListResponse(BaseModel):
    """Paginated list of snapshots."""

    items: list[RefSnapshotResponse]
    total: int


# ============================================================================
# Snapshot object registration
# ============================================================================

class RefSnapshotObjectCreate(BaseModel):
    """Register a new object in a snapshot."""

    object_name: str = Field(..., max_length=100, description="e.g. BUSINESS_UNIT, LEDGER")
    object_category: Optional[str] = Field(
        None, max_length=50,
        description="ENTERPRISE_STRUCTURE, FINANCIALS, HCM, INVENTORY, LOOKUP, VALUE_SET, HIERARCHY",
    )
    dfminer_query_id: Optional[str] = Field(None, description="DFMiner saved query UUID")


class RefSnapshotObjectUpdate(BaseModel):
    """Update object status."""

    status: str = Field(..., max_length=20, description="PENDING, RUNNING, SUCCESS, FAILED, SKIPPED")
    record_count: Optional[int] = None
    error_message: Optional[str] = None
    bip_sql_hash: Optional[str] = Field(None, max_length=64)
    target_table: Optional[str] = Field(None, max_length=200)


# ============================================================================
# Project summary
# ============================================================================

class InstanceSummary(BaseModel):
    """Instance with latest snapshot info."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    instance_name: str
    instance_code: str
    environment_type: str
    is_active: bool
    snapshot_count: int = 0
    latest_snapshot_label: Optional[str] = None
    latest_snapshot_status: Optional[str] = None
    latest_snapshot_date: Optional[datetime] = None
    total_objects: int = 0


class ProjectInstancesSummaryResponse(BaseModel):
    """All instances for a project with summary info."""

    project_id: str
    instances: list[InstanceSummary]
    total: int
