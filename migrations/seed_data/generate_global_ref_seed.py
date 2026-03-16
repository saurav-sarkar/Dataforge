"""
Generate seed SQL for ref_global_* tables from the reference data arrays.

Reads data from tests/test_data/generate_iso3166_countries.py and produces
idempotent INSERT ... ON CONFLICT DO UPDATE SET statements.

Usage:
    python migrations/seed_data/generate_global_ref_seed.py

Output:
    migrations/seed_data/30-seed-global-reference-data.sql
"""

import os
import sys

# Add project root to path so we can import the data module
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "tests", "test_data"))

# Import all data arrays from the generator
from generate_iso3166_countries import (
    COUNTRIES,
    SUBDIVISIONS,
    CURRENCIES,
    LANGUAGES,
    PHONE_FORMATS,
    POSTAL_CODES,
    TAX_ID_FORMATS,
    UOM_STANDARDS,
)


def sql_val(v):
    """Escape a value for SQL INSERT."""
    if v is None or v == "":
        return "NULL"
    if isinstance(v, bool):
        return "true" if v else "false"
    s = str(v).replace("'", "''")
    return f"'{s}'"


def yn_to_bool(v):
    """Convert Y/N string to SQL boolean."""
    if v in ("Y", "y", "Yes", "yes", True):
        return "true"
    return "false"


def generate_countries_sql(rows):
    """Generate INSERT for ref_global_country."""
    lines = []
    cols = (
        "country_code_a2, country_code_a3, numeric_code, country_name, official_name, "
        "region, sub_region, intermediate_region, capital, currency_code, "
        "dialing_code, tld, oracle_territory_code, address_style, "
        "is_eu_member, is_un_member, is_independent, developed_status, primary_language_code, is_active"
    )
    lines.append(f"INSERT INTO ref_global_country (id, {cols}, created_at, updated_at)")
    lines.append("VALUES")

    vals = []
    for r in rows:
        # r = (a2, a3, num, name, official, region, sub, inter, capital, ccy, dial, tld, oracle, addr, eu, un, indep, dev, lang)
        v = (
            f"(gen_random_uuid(), {sql_val(r[0])}, {sql_val(r[1])}, {sql_val(r[2])}, "
            f"{sql_val(r[3])}, {sql_val(r[4])}, {sql_val(r[5])}, {sql_val(r[6])}, "
            f"{sql_val(r[7])}, {sql_val(r[8])}, {sql_val(r[9])}, {sql_val(r[10])}, "
            f"{sql_val(r[11])}, {sql_val(r[12])}, {sql_val(r[13])}, "
            f"{yn_to_bool(r[14])}, {yn_to_bool(r[15])}, {yn_to_bool(r[16])}, "
            f"{sql_val(r[17])}, {sql_val(r[18])}, true, NOW(), NOW())"
        )
        vals.append(v)

    lines.append(",\n".join(vals))
    lines.append("ON CONFLICT (country_code_a2) DO UPDATE SET")
    lines.append("  country_code_a3 = EXCLUDED.country_code_a3,")
    lines.append("  numeric_code = EXCLUDED.numeric_code,")
    lines.append("  country_name = EXCLUDED.country_name,")
    lines.append("  official_name = EXCLUDED.official_name,")
    lines.append("  region = EXCLUDED.region,")
    lines.append("  sub_region = EXCLUDED.sub_region,")
    lines.append("  intermediate_region = EXCLUDED.intermediate_region,")
    lines.append("  capital = EXCLUDED.capital,")
    lines.append("  currency_code = EXCLUDED.currency_code,")
    lines.append("  dialing_code = EXCLUDED.dialing_code,")
    lines.append("  tld = EXCLUDED.tld,")
    lines.append("  oracle_territory_code = EXCLUDED.oracle_territory_code,")
    lines.append("  address_style = EXCLUDED.address_style,")
    lines.append("  is_eu_member = EXCLUDED.is_eu_member,")
    lines.append("  is_un_member = EXCLUDED.is_un_member,")
    lines.append("  is_independent = EXCLUDED.is_independent,")
    lines.append("  developed_status = EXCLUDED.developed_status,")
    lines.append("  primary_language_code = EXCLUDED.primary_language_code,")
    lines.append("  updated_at = NOW();")
    return "\n".join(lines)


def generate_currencies_sql(rows):
    """Generate INSERT for ref_global_currency."""
    lines = []
    cols = "currency_code, numeric_code, currency_name, minor_unit, symbol, used_by_countries, is_active"
    lines.append(f"INSERT INTO ref_global_currency (id, {cols}, created_at, updated_at)")
    lines.append("VALUES")

    vals = []
    for r in rows:
        # r = (code, num, name, minor, symbol, countries)
        minor = r[3] if r[3] != "" else None
        try:
            minor_sql = str(int(minor)) if minor is not None else "NULL"
        except (ValueError, TypeError):
            minor_sql = "NULL"
        v = (
            f"(gen_random_uuid(), {sql_val(r[0])}, {sql_val(r[1])}, {sql_val(r[2])}, "
            f"{minor_sql}, {sql_val(r[4])}, {sql_val(r[5])}, true, NOW(), NOW())"
        )
        vals.append(v)

    lines.append(",\n".join(vals))
    lines.append("ON CONFLICT (currency_code) DO UPDATE SET")
    lines.append("  numeric_code = EXCLUDED.numeric_code,")
    lines.append("  currency_name = EXCLUDED.currency_name,")
    lines.append("  minor_unit = EXCLUDED.minor_unit,")
    lines.append("  symbol = EXCLUDED.symbol,")
    lines.append("  used_by_countries = EXCLUDED.used_by_countries,")
    lines.append("  updated_at = NOW();")
    return "\n".join(lines)


def generate_languages_sql(rows):
    """Generate INSERT for ref_global_language."""
    lines = []
    cols = "language_code, language_code_3, language_name, native_name, script_direction, used_by_countries, is_active"
    lines.append(f"INSERT INTO ref_global_language (id, {cols}, created_at, updated_at)")
    lines.append("VALUES")

    vals = []
    for r in rows:
        # r = (code, code3, name, native, direction, countries)
        v = (
            f"(gen_random_uuid(), {sql_val(r[0])}, {sql_val(r[1])}, {sql_val(r[2])}, "
            f"{sql_val(r[3])}, {sql_val(r[4])}, {sql_val(r[5])}, true, NOW(), NOW())"
        )
        vals.append(v)

    lines.append(",\n".join(vals))
    lines.append("ON CONFLICT (language_code) DO UPDATE SET")
    lines.append("  language_code_3 = EXCLUDED.language_code_3,")
    lines.append("  language_name = EXCLUDED.language_name,")
    lines.append("  native_name = EXCLUDED.native_name,")
    lines.append("  script_direction = EXCLUDED.script_direction,")
    lines.append("  used_by_countries = EXCLUDED.used_by_countries,")
    lines.append("  updated_at = NOW();")
    return "\n".join(lines)


def generate_subdivisions_sql(rows):
    """Generate INSERT for ref_global_subdivision."""
    lines = []
    cols = "subdivision_code, country_code_a2, subdivision_name, subdivision_type, oracle_state_code, is_active"
    lines.append(f"INSERT INTO ref_global_subdivision (id, {cols}, created_at, updated_at)")
    lines.append("VALUES")

    vals = []
    for r in rows:
        # r = (sub_code, country_a2, name, type, oracle_code)
        v = (
            f"(gen_random_uuid(), {sql_val(r[0])}, {sql_val(r[1])}, {sql_val(r[2])}, "
            f"{sql_val(r[3])}, {sql_val(r[4])}, true, NOW(), NOW())"
        )
        vals.append(v)

    lines.append(",\n".join(vals))
    lines.append("ON CONFLICT (subdivision_code) DO UPDATE SET")
    lines.append("  country_code_a2 = EXCLUDED.country_code_a2,")
    lines.append("  subdivision_name = EXCLUDED.subdivision_name,")
    lines.append("  subdivision_type = EXCLUDED.subdivision_type,")
    lines.append("  oracle_state_code = EXCLUDED.oracle_state_code,")
    lines.append("  updated_at = NOW();")
    return "\n".join(lines)


def generate_phone_formats_sql(rows):
    """Generate INSERT for ref_global_phone_format."""
    lines = []
    cols = (
        "country_code_a2, country_name, dialing_code, phone_format, phone_regex, "
        "mobile_format, mobile_regex, landline_format, total_digits, trunk_prefix, "
        "example_mobile, example_landline, notes"
    )
    lines.append(f"INSERT INTO ref_global_phone_format (id, {cols}, created_at, updated_at)")
    lines.append("VALUES")

    vals = []
    for r in rows:
        # r = (a2, name, dial, fmt, regex, mob_fmt, mob_regex, land_fmt, digits, trunk, ex_mob, ex_land, notes)
        v = (
            f"(gen_random_uuid(), {sql_val(r[0])}, {sql_val(r[1])}, {sql_val(r[2])}, "
            f"{sql_val(r[3])}, {sql_val(r[4])}, {sql_val(r[5])}, {sql_val(r[6])}, "
            f"{sql_val(r[7])}, {sql_val(r[8])}, {sql_val(r[9])}, {sql_val(r[10])}, "
            f"{sql_val(r[11])}, {sql_val(r[12])}, NOW(), NOW())"
        )
        vals.append(v)

    lines.append(",\n".join(vals))
    lines.append("ON CONFLICT (country_code_a2) DO UPDATE SET")
    lines.append("  country_name = EXCLUDED.country_name,")
    lines.append("  dialing_code = EXCLUDED.dialing_code,")
    lines.append("  phone_format = EXCLUDED.phone_format,")
    lines.append("  phone_regex = EXCLUDED.phone_regex,")
    lines.append("  mobile_format = EXCLUDED.mobile_format,")
    lines.append("  mobile_regex = EXCLUDED.mobile_regex,")
    lines.append("  landline_format = EXCLUDED.landline_format,")
    lines.append("  total_digits = EXCLUDED.total_digits,")
    lines.append("  trunk_prefix = EXCLUDED.trunk_prefix,")
    lines.append("  example_mobile = EXCLUDED.example_mobile,")
    lines.append("  example_landline = EXCLUDED.example_landline,")
    lines.append("  notes = EXCLUDED.notes,")
    lines.append("  updated_at = NOW();")
    return "\n".join(lines)


def generate_postal_formats_sql(rows):
    """Generate INSERT for ref_global_postal_format."""
    lines = []
    cols = (
        "country_code_a2, country_name, postal_code_name, format, regex, "
        "length, example, has_subdivision_prefix, oracle_address_field, notes"
    )
    lines.append(f"INSERT INTO ref_global_postal_format (id, {cols}, created_at, updated_at)")
    lines.append("VALUES")

    vals = []
    for r in rows:
        # r = (a2, name, postal_name, fmt, regex, length, example, has_sub, oracle_field, notes)
        has_sub = yn_to_bool(r[7])
        v = (
            f"(gen_random_uuid(), {sql_val(r[0])}, {sql_val(r[1])}, {sql_val(r[2])}, "
            f"{sql_val(r[3])}, {sql_val(r[4])}, {sql_val(r[5])}, {sql_val(r[6])}, "
            f"{has_sub}, {sql_val(r[8])}, {sql_val(r[9])}, NOW(), NOW())"
        )
        vals.append(v)

    lines.append(",\n".join(vals))
    lines.append("ON CONFLICT (country_code_a2) DO UPDATE SET")
    lines.append("  country_name = EXCLUDED.country_name,")
    lines.append("  postal_code_name = EXCLUDED.postal_code_name,")
    lines.append("  format = EXCLUDED.format,")
    lines.append("  regex = EXCLUDED.regex,")
    lines.append("  length = EXCLUDED.length,")
    lines.append("  example = EXCLUDED.example,")
    lines.append("  has_subdivision_prefix = EXCLUDED.has_subdivision_prefix,")
    lines.append("  oracle_address_field = EXCLUDED.oracle_address_field,")
    lines.append("  notes = EXCLUDED.notes,")
    lines.append("  updated_at = NOW();")
    return "\n".join(lines)


def generate_tax_id_formats_sql(rows):
    """Generate INSERT for ref_global_tax_id_format."""
    lines = []
    cols = (
        "country_code_a2, country_name, tax_id_type, tax_id_name, issued_to, "
        "format, regex, length, has_check_digit, example, oracle_field, notes"
    )
    lines.append(f"INSERT INTO ref_global_tax_id_format (id, {cols}, created_at, updated_at)")
    lines.append("VALUES")

    vals = []
    for r in rows:
        # r = (a2, name, type, id_name, issued_to, fmt, regex, length, check_digit, example, oracle_field, notes)
        check = yn_to_bool(r[8])
        v = (
            f"(gen_random_uuid(), {sql_val(r[0])}, {sql_val(r[1])}, {sql_val(r[2])}, "
            f"{sql_val(r[3])}, {sql_val(r[4])}, {sql_val(r[5])}, {sql_val(r[6])}, "
            f"{sql_val(r[7])}, {check}, {sql_val(r[9])}, {sql_val(r[10])}, "
            f"{sql_val(r[11])}, NOW(), NOW())"
        )
        vals.append(v)

    lines.append(",\n".join(vals))
    lines.append("ON CONFLICT (country_code_a2, tax_id_type) DO UPDATE SET")
    lines.append("  country_name = EXCLUDED.country_name,")
    lines.append("  tax_id_name = EXCLUDED.tax_id_name,")
    lines.append("  issued_to = EXCLUDED.issued_to,")
    lines.append("  format = EXCLUDED.format,")
    lines.append("  regex = EXCLUDED.regex,")
    lines.append("  length = EXCLUDED.length,")
    lines.append("  has_check_digit = EXCLUDED.has_check_digit,")
    lines.append("  example = EXCLUDED.example,")
    lines.append("  oracle_field = EXCLUDED.oracle_field,")
    lines.append("  notes = EXCLUDED.notes,")
    lines.append("  updated_at = NOW();")
    return "\n".join(lines)


def generate_uom_sql(rows):
    """Generate INSERT for ref_global_uom."""
    lines = []
    cols = (
        "uom_code, uom_symbol, uom_name, uom_category, is_si_base, "
        "conversion_factor, base_uom, oracle_uom_code, iso_standard, notes, is_active"
    )
    lines.append(f"INSERT INTO ref_global_uom (id, {cols}, created_at, updated_at)")
    lines.append("VALUES")

    vals = []
    for r in rows:
        # r = (code, symbol, name, category, si_base, conv, base, oracle, iso, notes)
        si = yn_to_bool(r[4])
        v = (
            f"(gen_random_uuid(), {sql_val(r[0])}, {sql_val(r[1])}, {sql_val(r[2])}, "
            f"{sql_val(r[3])}, {si}, {sql_val(r[5])}, {sql_val(r[6])}, "
            f"{sql_val(r[7])}, {sql_val(r[8])}, {sql_val(r[9])}, true, NOW(), NOW())"
        )
        vals.append(v)

    lines.append(",\n".join(vals))
    lines.append("ON CONFLICT (uom_code) DO UPDATE SET")
    lines.append("  uom_symbol = EXCLUDED.uom_symbol,")
    lines.append("  uom_name = EXCLUDED.uom_name,")
    lines.append("  uom_category = EXCLUDED.uom_category,")
    lines.append("  is_si_base = EXCLUDED.is_si_base,")
    lines.append("  conversion_factor = EXCLUDED.conversion_factor,")
    lines.append("  base_uom = EXCLUDED.base_uom,")
    lines.append("  oracle_uom_code = EXCLUDED.oracle_uom_code,")
    lines.append("  iso_standard = EXCLUDED.iso_standard,")
    lines.append("  notes = EXCLUDED.notes,")
    lines.append("  updated_at = NOW();")
    return "\n".join(lines)


def main():
    output_path = os.path.join(
        PROJECT_ROOT, "migrations", "seed_data", "30-seed-global-reference-data.sql"
    )

    header = """-- ============================================================================
-- DataForge AI - DASM Module
-- Seed Data: Global Reference Tables (Platform DB)
-- ============================================================================
-- IDEMPOTENT: Safe to run multiple times (ON CONFLICT DO UPDATE)
-- Source: tests/test_data/generate_iso3166_countries.py
-- Generated by: migrations/seed_data/generate_global_ref_seed.py
-- ============================================================================

\\echo 'Loading Global Reference Data...'

"""

    sections = []

    # 1. Countries
    sections.append("-- ========================================")
    sections.append(f"-- 1. COUNTRIES ({len(COUNTRIES)} records)")
    sections.append("-- ========================================\n")
    sections.append(generate_countries_sql(COUNTRIES))

    # 2. Currencies
    sections.append("\n\n-- ========================================")
    sections.append(f"-- 2. CURRENCIES ({len(CURRENCIES)} records)")
    sections.append("-- ========================================\n")
    sections.append(generate_currencies_sql(CURRENCIES))

    # 3. Languages
    sections.append("\n\n-- ========================================")
    sections.append(f"-- 3. LANGUAGES ({len(LANGUAGES)} records)")
    sections.append("-- ========================================\n")
    sections.append(generate_languages_sql(LANGUAGES))

    # 4. Subdivisions
    sections.append("\n\n-- ========================================")
    sections.append(f"-- 4. SUBDIVISIONS ({len(SUBDIVISIONS)} records)")
    sections.append("-- ========================================\n")
    sections.append(generate_subdivisions_sql(SUBDIVISIONS))

    # 5. Phone Formats
    sections.append("\n\n-- ========================================")
    sections.append(f"-- 5. PHONE FORMATS ({len(PHONE_FORMATS)} records)")
    sections.append("-- ========================================\n")
    sections.append(generate_phone_formats_sql(PHONE_FORMATS))

    # 6. Postal Formats
    sections.append("\n\n-- ========================================")
    sections.append(f"-- 6. POSTAL CODE FORMATS ({len(POSTAL_CODES)} records)")
    sections.append("-- ========================================\n")
    sections.append(generate_postal_formats_sql(POSTAL_CODES))

    # 7. Tax ID Formats
    sections.append("\n\n-- ========================================")
    sections.append(f"-- 7. TAX ID FORMATS ({len(TAX_ID_FORMATS)} records)")
    sections.append("-- ========================================\n")
    sections.append(generate_tax_id_formats_sql(TAX_ID_FORMATS))

    # 8. UOM Standards
    sections.append("\n\n-- ========================================")
    sections.append(f"-- 8. UNITS OF MEASURE ({len(UOM_STANDARDS)} records)")
    sections.append("-- ========================================\n")
    sections.append(generate_uom_sql(UOM_STANDARDS))

    # Summary
    total = (
        len(COUNTRIES) + len(CURRENCIES) + len(LANGUAGES) + len(SUBDIVISIONS)
        + len(PHONE_FORMATS) + len(POSTAL_CODES) + len(TAX_ID_FORMATS) + len(UOM_STANDARDS)
    )
    sections.append(f"\n\n\\echo 'Global Reference Data loaded: {total} total records'")
    sections.append(f"\\echo '  Countries:     {len(COUNTRIES)}'")
    sections.append(f"\\echo '  Currencies:    {len(CURRENCIES)}'")
    sections.append(f"\\echo '  Languages:     {len(LANGUAGES)}'")
    sections.append(f"\\echo '  Subdivisions:  {len(SUBDIVISIONS)}'")
    sections.append(f"\\echo '  Phone Formats: {len(PHONE_FORMATS)}'")
    sections.append(f"\\echo '  Postal Formats:{len(POSTAL_CODES)}'")
    sections.append(f"\\echo '  Tax ID Formats:{len(TAX_ID_FORMATS)}'")
    sections.append(f"\\echo '  UOM Standards: {len(UOM_STANDARDS)}'")

    content = header + "\n".join(sections) + "\n"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Generated: {output_path}")
    print(f"Total records: {total}")


if __name__ == "__main__":
    main()
