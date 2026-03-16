"""
DFMiner — PGP Key Management Schemas (Pydantic v2).
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PGPKeyUpload(BaseModel):
    key_label: str = Field(..., min_length=1, max_length=200)
    public_key_armor: str = Field(..., min_length=50)
    is_default: bool = False


class PGPKeyGenerate(BaseModel):
    key_label: str = Field(..., min_length=1, max_length=200)
    name: str = Field(..., min_length=1, max_length=200)
    email: str = Field(..., min_length=3, max_length=200)
    algorithm: str = Field("RSA", pattern="^(RSA|ECDSA)$")
    key_size: int = Field(4096, ge=2048, le=8192)
    passphrase: Optional[str] = None
    is_default: bool = False


class PGPKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    key_label: str
    fingerprint: str
    key_id: str
    algorithm: str
    key_size: int
    uid_name: Optional[str] = None
    uid_email: Optional[str] = None
    expires_at: Optional[datetime] = None
    is_default: bool
    is_active: bool
    created_at: datetime


class PGPKeyGenerateResponse(PGPKeyResponse):
    private_key_armor: str


class PGPKeyListResponse(BaseModel):
    keys: list[PGPKeyResponse]
    total: int
