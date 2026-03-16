"""
Pydantic schemas for Global Reference Data endpoints.

Read-heavy API — most operations are lookups and validations.
"""

import re
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


# ============================================================================
# Table metadata
# ============================================================================

class GlobalRefTableInfo(BaseModel):
    """Metadata for a single global reference table."""

    table_name: str = Field(..., description="Physical table name (ref_global_*)")
    display_name: str = Field(..., description="Human-friendly label")
    row_count: int = Field(..., description="Current row count")
    natural_key: str = Field(..., description="Unique business key column(s)")
    description: str = Field("", description="Table purpose")


class GlobalRefTablesResponse(BaseModel):
    """List of all available global reference tables."""

    tables: list[GlobalRefTableInfo]


# ============================================================================
# Generic data response (any table)
# ============================================================================

class GlobalRefDataResponse(BaseModel):
    """Paginated data from any ref_global_* table."""

    table_name: str
    total: int
    skip: int
    limit: int
    columns: list[str]
    rows: list[dict[str, Any]]


class GlobalRefSearchResponse(BaseModel):
    """Search results across a global reference table."""

    table_name: str
    query: str
    total: int
    columns: list[str]
    rows: list[dict[str, Any]]


# ============================================================================
# Specific entity responses
# ============================================================================

class CountryResponse(BaseModel):
    """Single country record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    country_code_a2: str
    country_code_a3: str
    numeric_code: Optional[str] = None
    country_name: str
    official_name: Optional[str] = None
    region: Optional[str] = None
    sub_region: Optional[str] = None
    intermediate_region: Optional[str] = None
    capital: Optional[str] = None
    currency_code: Optional[str] = None
    dialing_code: Optional[str] = None
    tld: Optional[str] = None
    oracle_territory_code: Optional[str] = None
    address_style: Optional[str] = None
    is_eu_member: bool = False
    is_un_member: bool = True
    is_independent: bool = True
    developed_status: Optional[str] = None
    primary_language_code: Optional[str] = None
    is_active: bool = True


class CurrencyResponse(BaseModel):
    """Single currency record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    currency_code: str
    numeric_code: Optional[str] = None
    currency_name: str
    minor_unit: Optional[int] = None
    symbol: Optional[str] = None
    used_by_countries: Optional[str] = None
    is_active: bool = True


class SubdivisionResponse(BaseModel):
    """Single subdivision record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    subdivision_code: str
    country_code_a2: str
    subdivision_name: str
    subdivision_type: Optional[str] = None
    oracle_state_code: Optional[str] = None
    is_active: bool = True


class SubdivisionListResponse(BaseModel):
    """List of subdivisions for a country."""

    country_code: str
    total: int
    items: list[SubdivisionResponse]


# ============================================================================
# Validation requests / responses
# ============================================================================

class ValidatePostalCodeRequest(BaseModel):
    """Request to validate a postal code against country format."""

    country_code: str = Field(..., min_length=2, max_length=2, description="ISO alpha-2")
    postal_code: str = Field(..., min_length=1, description="Postal code to validate")


class ValidateTaxIdRequest(BaseModel):
    """Request to validate a tax ID against country format."""

    country_code: str = Field(..., min_length=2, max_length=2, description="ISO alpha-2")
    tax_id_type: str = Field(..., description="Type code (TIN, VAT, PAN, SSN, etc.)")
    tax_id_value: str = Field(..., min_length=1, description="Tax ID to validate")


class ValidatePhoneRequest(BaseModel):
    """Request to validate a phone number against country format."""

    country_code: str = Field(..., min_length=2, max_length=2, description="ISO alpha-2")
    phone_number: str = Field(..., min_length=1, description="Phone number to validate")


class ValidationResponse(BaseModel):
    """Validation result."""

    valid: bool = Field(..., description="Whether the value matches the expected format")
    country_code: str
    value: str = Field(..., description="The value that was validated")
    expected_format: Optional[str] = Field(None, description="Expected format pattern")
    regex_used: Optional[str] = Field(None, description="Regex pattern applied")
    message: str = Field("", description="Human-readable result")
