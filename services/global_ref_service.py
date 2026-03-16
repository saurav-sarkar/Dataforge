"""
GlobalRefService — Platform DB service for global reference data.

Provides read access and regex-based validation against the 9 ref_global_* tables.
Write access is via Alembic seed scripts or DFMiner file import.
"""

import re
from typing import Any, Optional

import structlog
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session

from src.models.ref_global_models import (
    RefGlobalCountry,
    RefGlobalCurrency,
    RefGlobalIndustryCode,
    RefGlobalLanguage,
    RefGlobalPhoneFormat,
    RefGlobalPostalFormat,
    RefGlobalSubdivision,
    RefGlobalTaxIdFormat,
    RefGlobalUom,
)

logger = structlog.get_logger(__name__)

# Table registry: maps table_name → (model, natural_key, display_name, description)
TABLE_REGISTRY: dict[str, dict[str, Any]] = {
    "ref_global_country": {
        "model": RefGlobalCountry,
        "natural_key": "country_code_a2",
        "display_name": "Countries (ISO 3166-1)",
        "description": "ISO 3166-1 country codes with Oracle Fusion mapping",
        "search_columns": ["country_code_a2", "country_code_a3", "country_name", "official_name", "capital", "region"],
    },
    "ref_global_currency": {
        "model": RefGlobalCurrency,
        "natural_key": "currency_code",
        "display_name": "Currencies (ISO 4217)",
        "description": "ISO 4217 active currency codes",
        "search_columns": ["currency_code", "currency_name", "symbol"],
    },
    "ref_global_language": {
        "model": RefGlobalLanguage,
        "natural_key": "language_code",
        "display_name": "Languages (ISO 639-1)",
        "description": "ISO 639-1 language codes",
        "search_columns": ["language_code", "language_name", "native_name"],
    },
    "ref_global_subdivision": {
        "model": RefGlobalSubdivision,
        "natural_key": "subdivision_code",
        "display_name": "Subdivisions (ISO 3166-2)",
        "description": "ISO 3166-2 state/province codes",
        "search_columns": ["subdivision_code", "country_code_a2", "subdivision_name", "subdivision_type"],
    },
    "ref_global_phone_format": {
        "model": RefGlobalPhoneFormat,
        "natural_key": "country_code_a2",
        "display_name": "Phone Formats (ITU-T E.164)",
        "description": "Country-specific phone number formats and validation patterns",
        "search_columns": ["country_code_a2", "country_name", "dialing_code"],
    },
    "ref_global_postal_format": {
        "model": RefGlobalPostalFormat,
        "natural_key": "country_code_a2",
        "display_name": "Postal Code Formats (UPU S42)",
        "description": "Country-specific postal/ZIP/PIN code formats",
        "search_columns": ["country_code_a2", "country_name", "postal_code_name"],
    },
    "ref_global_tax_id_format": {
        "model": RefGlobalTaxIdFormat,
        "natural_key": "country_code_a2,tax_id_type",
        "display_name": "Tax ID Formats",
        "description": "Country-specific tax identification number formats (PAN, SSN, TIN, VAT, etc.)",
        "search_columns": ["country_code_a2", "country_name", "tax_id_type", "tax_id_name"],
    },
    "ref_global_uom": {
        "model": RefGlobalUom,
        "natural_key": "uom_code",
        "display_name": "Units of Measure (UNECE Rec 20)",
        "description": "UNECE Rec 20 / ISO 80000 units of measure",
        "search_columns": ["uom_code", "uom_symbol", "uom_name", "uom_category"],
    },
    "ref_global_industry_code": {
        "model": RefGlobalIndustryCode,
        "natural_key": "scheme,code",
        "display_name": "Industry Codes (UNSPSC/NAICS/HS/SIC)",
        "description": "Industry classification codes",
        "search_columns": ["scheme", "code", "description"],
    },
}


class GlobalRefService:
    """Service for querying and validating against global reference data."""

    def __init__(self, db: Session):
        self.db = db

    # ── Table discovery ─────────────────────────────────────────────────

    def list_tables(self) -> list[dict[str, Any]]:
        """List all available global reference tables with row counts."""
        result = []
        for table_name, info in TABLE_REGISTRY.items():
            model = info["model"]
            count = self.db.query(func.count(model.id)).scalar() or 0
            result.append({
                "table_name": table_name,
                "display_name": info["display_name"],
                "row_count": count,
                "natural_key": info["natural_key"],
                "description": info["description"],
            })
        return result

    # ── Generic data access ─────────────────────────────────────────────

    def get_table_data(
        self,
        table_name: str,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = True,
        filters: Optional[dict[str, str]] = None,
    ) -> tuple[list[dict], int, list[str]]:
        """
        Get paginated data from any ref_global_* table.

        Returns: (rows, total_count, column_names)
        """
        info = TABLE_REGISTRY.get(table_name)
        if not info:
            raise ValueError(f"Unknown table: {table_name}")

        model = info["model"]
        query = self.db.query(model)

        # Active filter (only for tables that have is_active)
        if active_only and hasattr(model, "is_active"):
            query = query.filter(model.is_active == True)

        # Apply column filters
        if filters:
            for col_name, col_val in filters.items():
                col = getattr(model, col_name, None)
                if col is not None:
                    query = query.filter(col.ilike(f"%{col_val}%"))

        total = query.count()
        rows = query.offset(skip).limit(limit).all()

        # Get column names from model (exclude SA internals)
        columns = [
            c.key for c in model.__table__.columns
            if c.key not in ("created_by", "updated_by")
        ]

        row_dicts = []
        for row in rows:
            d = {}
            for col in columns:
                val = getattr(row, col, None)
                if isinstance(val, bool):
                    d[col] = val
                elif val is None:
                    d[col] = None
                else:
                    d[col] = str(val)
            row_dicts.append(d)

        return row_dicts, total, columns

    def search_table(
        self,
        table_name: str,
        query_str: str,
        limit: int = 50,
    ) -> tuple[list[dict], int, list[str]]:
        """Full-text search across searchable columns of a table."""
        info = TABLE_REGISTRY.get(table_name)
        if not info:
            raise ValueError(f"Unknown table: {table_name}")

        model = info["model"]
        search_cols = info["search_columns"]
        pattern = f"%{query_str}%"

        q = self.db.query(model)

        # Active filter
        if hasattr(model, "is_active"):
            q = q.filter(model.is_active == True)

        # OR across searchable columns
        conditions = []
        for col_name in search_cols:
            col = getattr(model, col_name, None)
            if col is not None:
                conditions.append(col.ilike(pattern))
        if conditions:
            q = q.filter(or_(*conditions))

        total = q.count()
        rows = q.limit(limit).all()

        columns = [
            c.key for c in model.__table__.columns
            if c.key not in ("created_by", "updated_by")
        ]

        row_dicts = []
        for row in rows:
            d = {}
            for col in columns:
                val = getattr(row, col, None)
                d[col] = val if isinstance(val, (bool, type(None))) else str(val)
            row_dicts.append(d)

        return row_dicts, total, columns

    # ── Specific lookups ────────────────────────────────────────────────

    def get_country(self, code: str) -> Optional[RefGlobalCountry]:
        """Get country by ISO alpha-2 code."""
        return (
            self.db.query(RefGlobalCountry)
            .filter(RefGlobalCountry.country_code_a2 == code.upper())
            .first()
        )

    def get_currency(self, code: str) -> Optional[RefGlobalCurrency]:
        """Get currency by ISO 4217 code."""
        return (
            self.db.query(RefGlobalCurrency)
            .filter(RefGlobalCurrency.currency_code == code.upper())
            .first()
        )

    def get_subdivisions_by_country(self, country_code: str) -> list[RefGlobalSubdivision]:
        """Get all subdivisions for a country."""
        return (
            self.db.query(RefGlobalSubdivision)
            .filter(
                RefGlobalSubdivision.country_code_a2 == country_code.upper(),
                RefGlobalSubdivision.is_active == True,
            )
            .order_by(RefGlobalSubdivision.subdivision_code)
            .all()
        )

    # ── Validation helpers ──────────────────────────────────────────────

    def validate_postal_code(
        self, country_code: str, postal_code: str
    ) -> dict[str, Any]:
        """Validate a postal code against the country's regex pattern."""
        fmt = (
            self.db.query(RefGlobalPostalFormat)
            .filter(RefGlobalPostalFormat.country_code_a2 == country_code.upper())
            .first()
        )
        if not fmt:
            return {
                "valid": False,
                "country_code": country_code.upper(),
                "value": postal_code,
                "expected_format": None,
                "regex_used": None,
                "message": f"No postal format defined for country {country_code.upper()}",
            }

        regex = fmt.regex
        if not regex:
            return {
                "valid": True,
                "country_code": country_code.upper(),
                "value": postal_code,
                "expected_format": fmt.format,
                "regex_used": None,
                "message": "No regex pattern available; format check skipped",
            }

        matched = bool(re.fullmatch(regex, postal_code.strip()))
        return {
            "valid": matched,
            "country_code": country_code.upper(),
            "value": postal_code,
            "expected_format": fmt.format,
            "regex_used": regex,
            "message": (
                f"Valid {fmt.postal_code_name or 'postal code'} for {country_code.upper()}"
                if matched
                else f"Does not match expected format: {fmt.format}"
            ),
        }

    def validate_tax_id(
        self, country_code: str, tax_id_type: str, tax_id_value: str
    ) -> dict[str, Any]:
        """Validate a tax ID against the country/type regex pattern."""
        fmt = (
            self.db.query(RefGlobalTaxIdFormat)
            .filter(
                RefGlobalTaxIdFormat.country_code_a2 == country_code.upper(),
                RefGlobalTaxIdFormat.tax_id_type == tax_id_type.upper(),
            )
            .first()
        )
        if not fmt:
            return {
                "valid": False,
                "country_code": country_code.upper(),
                "value": tax_id_value,
                "expected_format": None,
                "regex_used": None,
                "message": f"No {tax_id_type.upper()} format defined for {country_code.upper()}",
            }

        regex = fmt.regex
        if not regex:
            return {
                "valid": True,
                "country_code": country_code.upper(),
                "value": tax_id_value,
                "expected_format": fmt.format,
                "regex_used": None,
                "message": "No regex pattern available; format check skipped",
            }

        matched = bool(re.fullmatch(regex, tax_id_value.strip()))
        return {
            "valid": matched,
            "country_code": country_code.upper(),
            "value": tax_id_value,
            "expected_format": fmt.format,
            "regex_used": regex,
            "message": (
                f"Valid {fmt.tax_id_name} for {country_code.upper()}"
                if matched
                else f"Does not match expected {fmt.tax_id_name} format: {fmt.format}"
            ),
        }

    def validate_phone(
        self, country_code: str, phone_number: str
    ) -> dict[str, Any]:
        """Validate a phone number against the country's regex pattern."""
        fmt = (
            self.db.query(RefGlobalPhoneFormat)
            .filter(RefGlobalPhoneFormat.country_code_a2 == country_code.upper())
            .first()
        )
        if not fmt:
            return {
                "valid": False,
                "country_code": country_code.upper(),
                "value": phone_number,
                "expected_format": None,
                "regex_used": None,
                "message": f"No phone format defined for country {country_code.upper()}",
            }

        # Try phone_regex first, then mobile_regex
        regex = fmt.phone_regex or fmt.mobile_regex
        if not regex:
            return {
                "valid": True,
                "country_code": country_code.upper(),
                "value": phone_number,
                "expected_format": fmt.phone_format,
                "regex_used": None,
                "message": "No regex pattern available; format check skipped",
            }

        # Strip spaces, dashes, parens for matching
        cleaned = re.sub(r"[\s\-\(\)]+", "", phone_number.strip())
        matched = bool(re.fullmatch(regex, cleaned))

        return {
            "valid": matched,
            "country_code": country_code.upper(),
            "value": phone_number,
            "expected_format": fmt.phone_format,
            "regex_used": regex,
            "message": (
                f"Valid phone number for {country_code.upper()}"
                if matched
                else f"Does not match expected format: {fmt.phone_format}"
            ),
        }
