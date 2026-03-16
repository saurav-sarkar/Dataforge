"""
Tests for source_table_generator — DDL generation, naming, column inference.
"""
import pytest
from src.services.source_table_generator import (
    sanitize_column_name,
    sanitize_source_table_name,
    generate_source_table_name,
    infer_column_definitions,
    generate_source_table_ddl,
    SOURCE_STANDARD_COLUMNS,
    DFMINER_TRACKING_COLUMNS,
)


# ─── Column Name Sanitization ───────────────────────────────────────────────

class TestSanitizeColumnName:
    def test_basic(self):
        assert sanitize_column_name("FirstName") == "firstname"

    def test_special_chars(self):
        assert sanitize_column_name("Col Name!@#") == "col_name___"

    def test_leading_digit(self):
        assert sanitize_column_name("123abc") == "_123abc"

    def test_spaces(self):
        assert sanitize_column_name("first name") == "first_name"

    def test_empty(self):
        assert sanitize_column_name("") == "_col"

    def test_truncation(self):
        long_name = "a" * 100
        result = sanitize_column_name(long_name)
        assert len(result) <= 63  # PostgreSQL identifier limit


# ─── Table Name Sanitization ────────────────────────────────────────────────

class TestSanitizeSourceTableName:
    def test_adds_prefix(self):
        result = sanitize_source_table_name("my_table")
        assert result.startswith("src_dfm_")

    def test_already_prefixed(self):
        result = sanitize_source_table_name("src_dfm_suppliers")
        assert result == "src_dfm_suppliers"
        assert not result.startswith("src_dfm_src_dfm_")

    def test_lowercase(self):
        result = sanitize_source_table_name("MY_TABLE")
        assert result == "src_dfm_my_table"

    def test_special_chars_removed(self):
        result = sanitize_source_table_name("My Table! (v2)")
        assert "!" not in result
        assert "(" not in result
        assert result.startswith("src_dfm_")


# ─── Table Name Generation ──────────────────────────────────────────────────

class TestGenerateSourceTableName:
    def test_basic_generation(self):
        name = generate_source_table_name("PROJ01", "SUPPLIER_MASTER")
        assert name == "src_dfm_proj01_supplier_master"

    def test_with_version(self):
        name = generate_source_table_name("PROJ01", "SUPPLIER_MASTER", version=2)
        assert name == "src_dfm_proj01_supplier_master_v2"

    def test_special_chars_in_codes(self):
        name = generate_source_table_name("PRJ-01", "Entity Type")
        assert "src_dfm_" in name
        # No special characters
        for ch in name:
            assert ch.isalnum() or ch == "_"


# ─── Column Definition Inference ─────────────────────────────────────────────

class TestInferColumnDefinitions:
    def test_basic_columns(self):
        columns = ["ID", "Name", "Amount"]
        defs = infer_column_definitions(columns)
        assert len(defs) == 3
        for d in defs:
            assert d["data_type"] == "TEXT"
            assert d["nullable"] is True

    def test_sanitizes_names(self):
        columns = ["First Name", "123Col"]
        defs = infer_column_definitions(columns)
        assert defs[0]["column_name"] == "first_name"
        assert defs[1]["column_name"] == "_123col"

    def test_preserves_original_name(self):
        columns = ["SourceColumn"]
        defs = infer_column_definitions(columns)
        assert defs[0]["original_name"] == "SourceColumn"

    def test_empty_columns(self):
        defs = infer_column_definitions([])
        assert defs == []


# ─── Standard Columns ───────────────────────────────────────────────────────

class TestStandardColumns:
    def test_standard_columns_defined(self):
        assert len(SOURCE_STANDARD_COLUMNS) >= 9
        std_names = [c["name"] for c in SOURCE_STANDARD_COLUMNS]
        assert "_src_id" in std_names
        assert "_src_row_num" in std_names
        assert "_src_hash" in std_names
        assert "_src_created_at" in std_names
        assert "_src_updated_at" in std_names

    def test_tracking_columns_defined(self):
        assert len(DFMINER_TRACKING_COLUMNS) == 2
        track_names = [c["name"] for c in DFMINER_TRACKING_COLUMNS]
        assert "_src_connector_id" in track_names
        assert "_src_extraction_job_id" in track_names


# ─── DDL Generation ─────────────────────────────────────────────────────────

class TestGenerateSourceTableDdl:
    def test_basic_ddl(self):
        column_defs = [
            {"column_name": "supplier_id", "data_type": "TEXT", "nullable": True},
            {"column_name": "name", "data_type": "TEXT", "nullable": True},
        ]
        ddl = generate_source_table_ddl("src_dfm_proj_supplier", column_defs)
        assert "CREATE TABLE" in ddl
        assert "src_dfm_proj_supplier" in ddl
        assert "supplier_id" in ddl
        assert "name TEXT" in ddl

    def test_includes_standard_columns(self):
        column_defs = [
            {"column_name": "col1", "data_type": "TEXT", "nullable": True},
        ]
        ddl = generate_source_table_ddl("src_dfm_test", column_defs)
        assert "_src_id" in ddl
        assert "_src_row_num" in ddl
        assert "_src_hash" in ddl
        assert "_src_created_at" in ddl

    def test_includes_tracking_columns(self):
        column_defs = [
            {"column_name": "col1", "data_type": "TEXT", "nullable": True},
        ]
        ddl = generate_source_table_ddl("src_dfm_test", column_defs)
        assert "_src_connector_id" in ddl
        assert "_src_extraction_job_id" in ddl

    def test_includes_indexes(self):
        column_defs = [
            {"column_name": "col1", "data_type": "TEXT", "nullable": True},
        ]
        ddl = generate_source_table_ddl("src_dfm_test", column_defs)
        assert "CREATE INDEX" in ddl

    def test_empty_columns(self):
        """DDL should still generate with standard columns even if no data columns."""
        ddl = generate_source_table_ddl("src_dfm_empty", [])
        assert "CREATE TABLE" in ddl
        assert "_src_id" in ddl

    def test_if_not_exists(self):
        ddl = generate_source_table_ddl("src_dfm_test", [])
        assert "IF NOT EXISTS" in ddl
