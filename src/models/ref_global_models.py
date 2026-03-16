"""
DataForge AI — Global Reference Data Models (Platform DB).

Universal reference tables available across all projects:
- ISO 3166-1 Countries
- ISO 3166-2 Subdivisions (States/Provinces)
- ISO 4217 Currencies
- ISO 639-1 Languages
- ITU-T E.164 Phone Formats
- UPU S42 Postal Code Formats
- Country-specific Tax ID Formats
- UNECE Rec 20 / ISO 80000 Units of Measure
- Industry Classification Codes (UNSPSC, NAICS, HS, SIC)

All models inherit from Platform DB Base — no project_id, globally accessible.
"""

from sqlalchemy import Boolean, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .base import AuditMixin, Base, TimestampMixin, UUIDMixin


class RefGlobalCountry(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """ISO 3166-1 country codes with Oracle Fusion mapping."""

    __tablename__ = "ref_global_country"

    country_code_a2: Mapped[str] = mapped_column(
        String(2), nullable=False, unique=True, index=True
    )
    country_code_a3: Mapped[str] = mapped_column(String(3), nullable=False)
    numeric_code: Mapped[str | None] = mapped_column(String(3))
    country_name: Mapped[str] = mapped_column(String(200), nullable=False)
    official_name: Mapped[str | None] = mapped_column(String(500))
    region: Mapped[str | None] = mapped_column(String(100))
    sub_region: Mapped[str | None] = mapped_column(String(100))
    intermediate_region: Mapped[str | None] = mapped_column(String(100))
    capital: Mapped[str | None] = mapped_column(String(200))
    currency_code: Mapped[str | None] = mapped_column(String(3))
    dialing_code: Mapped[str | None] = mapped_column(String(20))
    tld: Mapped[str | None] = mapped_column(String(10))
    oracle_territory_code: Mapped[str | None] = mapped_column(String(10))
    address_style: Mapped[str | None] = mapped_column(String(20))
    is_eu_member: Mapped[bool] = mapped_column(Boolean, default=False)
    is_un_member: Mapped[bool] = mapped_column(Boolean, default=True)
    is_independent: Mapped[bool] = mapped_column(Boolean, default=True)
    developed_status: Mapped[str | None] = mapped_column(String(20))
    primary_language_code: Mapped[str | None] = mapped_column(String(5))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_ref_global_country_region", "region"),
        Index("ix_ref_global_country_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<RefGlobalCountry({self.country_code_a2} - {self.country_name})>"


class RefGlobalCurrency(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """ISO 4217 currency codes."""

    __tablename__ = "ref_global_currency"

    currency_code: Mapped[str] = mapped_column(
        String(3), nullable=False, unique=True, index=True
    )
    numeric_code: Mapped[str | None] = mapped_column(String(3))
    currency_name: Mapped[str] = mapped_column(String(200), nullable=False)
    minor_unit: Mapped[int | None] = mapped_column(Integer)
    symbol: Mapped[str | None] = mapped_column(String(10))
    used_by_countries: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_ref_global_currency_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<RefGlobalCurrency({self.currency_code} - {self.currency_name})>"


class RefGlobalLanguage(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """ISO 639-1 language codes."""

    __tablename__ = "ref_global_language"

    language_code: Mapped[str] = mapped_column(
        String(5), nullable=False, unique=True, index=True
    )
    language_code_3: Mapped[str | None] = mapped_column(String(5))
    language_name: Mapped[str] = mapped_column(String(200), nullable=False)
    native_name: Mapped[str | None] = mapped_column(String(200))
    script_direction: Mapped[str | None] = mapped_column(String(3))
    used_by_countries: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_ref_global_language_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<RefGlobalLanguage({self.language_code} - {self.language_name})>"


class RefGlobalSubdivision(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """ISO 3166-2 subdivision codes (states, provinces, territories)."""

    __tablename__ = "ref_global_subdivision"

    subdivision_code: Mapped[str] = mapped_column(
        String(10), nullable=False, unique=True, index=True
    )
    country_code_a2: Mapped[str] = mapped_column(
        String(2), nullable=False, index=True
    )
    subdivision_name: Mapped[str] = mapped_column(String(200), nullable=False)
    subdivision_type: Mapped[str | None] = mapped_column(String(50))
    oracle_state_code: Mapped[str | None] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_ref_global_subdivision_country", "country_code_a2"),
        Index("ix_ref_global_subdivision_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<RefGlobalSubdivision({self.subdivision_code} - {self.subdivision_name})>"


class RefGlobalPhoneFormat(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """ITU-T E.164 phone number formats per country."""

    __tablename__ = "ref_global_phone_format"

    country_code_a2: Mapped[str] = mapped_column(
        String(2), nullable=False, unique=True, index=True
    )
    country_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dialing_code: Mapped[str | None] = mapped_column(String(20))
    phone_format: Mapped[str | None] = mapped_column(String(50))
    phone_regex: Mapped[str | None] = mapped_column(String(200))
    mobile_format: Mapped[str | None] = mapped_column(String(50))
    mobile_regex: Mapped[str | None] = mapped_column(String(200))
    landline_format: Mapped[str | None] = mapped_column(String(50))
    total_digits: Mapped[str | None] = mapped_column(String(10))
    trunk_prefix: Mapped[str | None] = mapped_column(String(5))
    example_mobile: Mapped[str | None] = mapped_column(String(30))
    example_landline: Mapped[str | None] = mapped_column(String(30))
    notes: Mapped[str | None] = mapped_column(Text)

    def __repr__(self) -> str:
        return f"<RefGlobalPhoneFormat({self.country_code_a2} - {self.dialing_code})>"


class RefGlobalPostalFormat(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """UPU S42 postal/ZIP/PIN code formats per country."""

    __tablename__ = "ref_global_postal_format"

    country_code_a2: Mapped[str] = mapped_column(
        String(2), nullable=False, unique=True, index=True
    )
    country_name: Mapped[str] = mapped_column(String(200), nullable=False)
    postal_code_name: Mapped[str | None] = mapped_column(String(50))
    format: Mapped[str | None] = mapped_column(String(100))
    regex: Mapped[str | None] = mapped_column(String(200))
    length: Mapped[str | None] = mapped_column(String(20))
    example: Mapped[str | None] = mapped_column(String(30))
    has_subdivision_prefix: Mapped[bool] = mapped_column(Boolean, default=False)
    oracle_address_field: Mapped[str | None] = mapped_column(String(50))
    notes: Mapped[str | None] = mapped_column(Text)

    def __repr__(self) -> str:
        return f"<RefGlobalPostalFormat({self.country_code_a2} - {self.postal_code_name})>"


class RefGlobalTaxIdFormat(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """Country-specific tax identification number formats."""

    __tablename__ = "ref_global_tax_id_format"

    country_code_a2: Mapped[str] = mapped_column(String(2), nullable=False, index=True)
    country_name: Mapped[str] = mapped_column(String(200), nullable=False)
    tax_id_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    tax_id_name: Mapped[str] = mapped_column(String(200), nullable=False)
    issued_to: Mapped[str | None] = mapped_column(String(20))
    format: Mapped[str | None] = mapped_column(String(100))
    regex: Mapped[str | None] = mapped_column(String(200))
    length: Mapped[str | None] = mapped_column(String(20))
    has_check_digit: Mapped[bool] = mapped_column(Boolean, default=False)
    example: Mapped[str | None] = mapped_column(String(50))
    oracle_field: Mapped[str | None] = mapped_column(String(50))
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        UniqueConstraint(
            "country_code_a2", "tax_id_type",
            name="uq_ref_global_tax_id_country_type",
        ),
        Index("ix_ref_global_tax_id_country", "country_code_a2"),
    )

    def __repr__(self) -> str:
        return f"<RefGlobalTaxIdFormat({self.country_code_a2} - {self.tax_id_type})>"


class RefGlobalUom(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """UNECE Rec 20 / ISO 80000 units of measure."""

    __tablename__ = "ref_global_uom"

    uom_code: Mapped[str] = mapped_column(
        String(10), nullable=False, unique=True, index=True
    )
    uom_symbol: Mapped[str | None] = mapped_column(String(10))
    uom_name: Mapped[str] = mapped_column(String(200), nullable=False)
    uom_category: Mapped[str | None] = mapped_column(String(50), index=True)
    is_si_base: Mapped[bool] = mapped_column(Boolean, default=False)
    conversion_factor: Mapped[str | None] = mapped_column(String(50))
    base_uom: Mapped[str | None] = mapped_column(String(10))
    oracle_uom_code: Mapped[str | None] = mapped_column(String(20))
    iso_standard: Mapped[str | None] = mapped_column(String(50))
    notes: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_ref_global_uom_category", "uom_category"),
        Index("ix_ref_global_uom_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<RefGlobalUom({self.uom_code} - {self.uom_name})>"


class RefGlobalIndustryCode(Base, UUIDMixin, TimestampMixin, AuditMixin):
    """Industry classification codes (UNSPSC, NAICS, HS, SIC)."""

    __tablename__ = "ref_global_industry_code"

    scheme: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    parent_code: Mapped[str | None] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint("scheme", "code", name="uq_ref_global_industry_scheme_code"),
        Index("ix_ref_global_industry_scheme", "scheme"),
        Index("ix_ref_global_industry_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<RefGlobalIndustryCode({self.scheme}:{self.code})>"
