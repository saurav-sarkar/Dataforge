"""
Global Reference Data API endpoints.

Read-only access to platform-wide reference tables (ISO countries, currencies,
languages, subdivisions, phone/postal/tax ID formats, UOM, industry codes).
Plus regex-based validation endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

import structlog

from api.dependencies.auth import get_current_user
from schemas.global_reference_schemas import (
    CountryResponse,
    CurrencyResponse,
    GlobalRefDataResponse,
    GlobalRefSearchResponse,
    GlobalRefTablesResponse,
    GlobalRefTableInfo,
    SubdivisionListResponse,
    SubdivisionResponse,
    ValidatePhoneRequest,
    ValidatePostalCodeRequest,
    ValidateTaxIdRequest,
    ValidationResponse,
)
from services.global_ref_service import GlobalRefService
from src.core.database import get_db

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/global-references", tags=["Global References"])


# ── Table discovery ─────────────────────────────────────────────────────

@router.get(
    "/tables",
    response_model=GlobalRefTablesResponse,
    summary="List global reference tables",
    description="Returns metadata for all available ref_global_* tables including row counts.",
)
def list_tables(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    tables = service.list_tables()
    return GlobalRefTablesResponse(
        tables=[GlobalRefTableInfo(**t) for t in tables]
    )


# ── Generic data access ─────────────────────────────────────────────────

@router.get(
    "/{table_name}/data",
    response_model=GlobalRefDataResponse,
    summary="Get paginated data from a global reference table",
)
def get_table_data(
    table_name: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    active_only: bool = Query(True),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    try:
        rows, total, columns = service.get_table_data(
            table_name=table_name,
            skip=skip,
            limit=limit,
            active_only=active_only,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    return GlobalRefDataResponse(
        table_name=table_name,
        total=total,
        skip=skip,
        limit=limit,
        columns=columns,
        rows=rows,
    )


@router.get(
    "/{table_name}/search",
    response_model=GlobalRefSearchResponse,
    summary="Search a global reference table",
)
def search_table(
    table_name: str,
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    try:
        rows, total, columns = service.search_table(
            table_name=table_name,
            query_str=q,
            limit=limit,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    return GlobalRefSearchResponse(
        table_name=table_name,
        query=q,
        total=total,
        columns=columns,
        rows=rows,
    )


# ── Specific lookups ────────────────────────────────────────────────────

@router.get(
    "/countries/{code}",
    response_model=CountryResponse,
    summary="Get country by ISO alpha-2 code",
)
def get_country(
    code: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    country = service.get_country(code)
    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country not found: {code.upper()}",
        )
    return CountryResponse.model_validate(country)


@router.get(
    "/currencies/{code}",
    response_model=CurrencyResponse,
    summary="Get currency by ISO 4217 code",
)
def get_currency(
    code: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    currency = service.get_currency(code)
    if not currency:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Currency not found: {code.upper()}",
        )
    return CurrencyResponse.model_validate(currency)


@router.get(
    "/subdivisions/{country_code}",
    response_model=SubdivisionListResponse,
    summary="Get all subdivisions for a country",
)
def get_subdivisions(
    country_code: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    subdivisions = service.get_subdivisions_by_country(country_code)
    return SubdivisionListResponse(
        country_code=country_code.upper(),
        total=len(subdivisions),
        items=[SubdivisionResponse.model_validate(s) for s in subdivisions],
    )


# ── Validation endpoints ────────────────────────────────────────────────

@router.post(
    "/validate/postal-code",
    response_model=ValidationResponse,
    summary="Validate postal code for a country",
    description="Checks the postal code against the country's regex pattern from ref_global_postal_format.",
)
def validate_postal_code(
    request: ValidatePostalCodeRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    result = service.validate_postal_code(request.country_code, request.postal_code)
    return ValidationResponse(**result)


@router.post(
    "/validate/tax-id",
    response_model=ValidationResponse,
    summary="Validate tax ID for a country and type",
    description="Checks the tax ID against the country/type regex from ref_global_tax_id_format.",
)
def validate_tax_id(
    request: ValidateTaxIdRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    result = service.validate_tax_id(
        request.country_code, request.tax_id_type, request.tax_id_value
    )
    return ValidationResponse(**result)


@router.post(
    "/validate/phone",
    response_model=ValidationResponse,
    summary="Validate phone number for a country",
    description="Checks the phone number against the country's regex from ref_global_phone_format.",
)
def validate_phone(
    request: ValidatePhoneRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = GlobalRefService(db)
    result = service.validate_phone(request.country_code, request.phone_number)
    return ValidationResponse(**result)
