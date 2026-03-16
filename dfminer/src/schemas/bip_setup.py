"""
DFMiner — BIP Setup schemas (Pydantic v2).
Schemas for BIP report auto-provisioning via SOAP CatalogService.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class BIPSetupRequest(BaseModel):
    """Request to auto-provision DFMiner BIP report on a connection's pod."""
    data_source: str = Field(
        "ApplicationDB_FSCM",
        description="Oracle BI Publisher data source name",
        pattern=r"^ApplicationDB_(FSCM|HCM|CRM)$",
    )
    folder_path: str = Field(
        "/Custom/DFMiner",
        description="BIP catalog folder for DFMiner reports",
    )
    force: bool = Field(
        False,
        description="Force re-deploy even if report already exists",
    )


class BIPSetupResponse(BaseModel):
    """Response from BIP auto-setup."""
    success: bool
    message: str
    bip_status: str  # available, unavailable, setup_failed
    report_path: Optional[str] = None
    folder_path: Optional[str] = None
    data_source: Optional[str] = None
    duration_ms: Optional[int] = None


class BIPSetupStatusResponse(BaseModel):
    """Current BIP setup status for a connection."""
    connection_id: str
    bip_setup_status: str  # pending, available, unavailable, setup_failed
    bip_report_path: Optional[str] = None
    bip_data_source: Optional[str] = None
    last_setup_at: Optional[datetime] = None
    last_setup_message: Optional[str] = None
