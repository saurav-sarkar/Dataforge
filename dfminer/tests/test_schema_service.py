"""
Tests for DFMiner Schema Service + Cache.
"""
import time
import pytest
from unittest.mock import patch, MagicMock

from src.services.schema_cache import SchemaCache
from src.services.schema_service import (
    detect_module,
    _format_row_count,
    _safe_int,
)


# ─── Module Detection ────────────────────────────────────────────────────────


class TestDetectModule:
    def test_ap_tables(self):
        assert detect_module("AP_SUPPLIERS") == "AP"
        assert detect_module("AP_INVOICES_ALL") == "AP"

    def test_po_tables(self):
        assert detect_module("PO_HEADERS_ALL") == "PO"
        assert detect_module("POZ_SUPPLIERS") == "PO"
        assert detect_module("POR_REQUISITION_HEADERS_ALL") == "PO"

    def test_gl_tables(self):
        assert detect_module("GL_JE_HEADERS") == "GL"
        assert detect_module("XLA_AE_HEADERS") == "GL"

    def test_ar_tables(self):
        assert detect_module("HZ_PARTIES") == "AR"
        assert detect_module("RA_CUSTOMER_TRX_ALL") == "AR"
        assert detect_module("AR_PAYMENT_SCHEDULES_ALL") == "AR"

    def test_hcm_tables(self):
        assert detect_module("PER_ALL_PEOPLE_F") == "HCM"
        assert detect_module("PAY_ELEMENT_TYPES_F") == "HCM"
        assert detect_module("HR_ALL_ORGANIZATION_UNITS") == "HCM"

    def test_fa_tables(self):
        assert detect_module("FA_ADDITIONS_B") == "FA"

    def test_tax_tables(self):
        assert detect_module("ZX_LINES") == "TAX"

    def test_unknown_prefix(self):
        assert detect_module("CUSTOM_TABLE_1") is None
        assert detect_module("MY_TABLE") is None

    def test_case_insensitive(self):
        assert detect_module("ap_suppliers") == "AP"
        assert detect_module("Hz_Parties") == "AR"


# ─── Schema Cache ────────────────────────────────────────────────────────────


class TestSchemaCache:
    """Tests SchemaCache using in-memory fallback (no Redis in test env)."""

    def setup_method(self):
        self.cache = SchemaCache()
        # Force in-memory mode for these tests
        self.cache._redis_available = False

    def test_tables_miss(self):
        tables, age = self.cache.get_tables("conn-1")
        assert tables is None
        assert age == 0

    def test_tables_put_and_get(self):
        data = [{"table_name": "AP_SUPPLIERS", "table_type": "TABLE", "num_rows": 100, "module": "AP"}]
        self.cache.put_tables("conn-1", data)
        tables, age = self.cache.get_tables("conn-1")
        assert tables is not None
        assert len(tables) == 1
        assert tables[0]["table_name"] == "AP_SUPPLIERS"
        assert age >= 0

    def test_tables_expiry(self):
        data = [{"table_name": "T1", "table_type": "TABLE", "num_rows": None, "module": None}]
        self.cache.put_tables("conn-1", data)
        # Manually expire via in-memory structure
        self.cache._mem_tables["conn-1"] = (data, time.time() - 3600)
        tables, age = self.cache.get_tables("conn-1")
        assert tables is None

    def test_columns_miss(self):
        result = self.cache.get_columns("conn-1", "AP_SUPPLIERS")
        assert result is None

    def test_columns_put_and_get(self):
        cols = [{"column_name": "VENDOR_ID", "data_type": "NUMBER", "data_length": 22, "nullable": "N"}]
        self.cache.put_columns("conn-1", "AP_SUPPLIERS", cols)
        result = self.cache.get_columns("conn-1", "AP_SUPPLIERS")
        assert result is not None
        assert len(result) == 1
        assert result[0]["column_name"] == "VENDOR_ID"

    def test_columns_expiry(self):
        cols = [{"column_name": "COL1", "data_type": "VARCHAR2"}]
        self.cache.put_columns("conn-1", "T1", cols)
        # Manually expire via in-memory structure
        self.cache._mem_columns["conn-1:T1"] = (cols, time.time() - 7200)
        result = self.cache.get_columns("conn-1", "T1")
        assert result is None

    def test_invalidate(self):
        data = [{"table_name": "T1", "table_type": "TABLE", "num_rows": None, "module": None}]
        self.cache.put_tables("conn-1", data)
        self.cache.put_columns("conn-1", "T1", [{"column_name": "C1"}])
        self.cache.put_columns("conn-1", "T2", [{"column_name": "C2"}])
        self.cache.put_columns("conn-2", "T1", [{"column_name": "C3"}])

        self.cache.invalidate("conn-1")
        assert self.cache.get_tables("conn-1")[0] is None
        assert self.cache.get_columns("conn-1", "T1") is None
        assert self.cache.get_columns("conn-1", "T2") is None
        # conn-2 should survive
        assert self.cache.get_columns("conn-2", "T1") is not None

    def test_clear(self):
        self.cache.put_tables("conn-1", [])
        self.cache.put_columns("conn-1", "T1", [])
        self.cache.clear()
        assert self.cache.get_tables("conn-1")[0] is None
        assert self.cache.get_columns("conn-1", "T1") is None

    def test_multiple_connections(self):
        self.cache.put_tables("conn-1", [{"table_name": "T1"}])
        self.cache.put_tables("conn-2", [{"table_name": "T2"}, {"table_name": "T3"}])
        t1, _ = self.cache.get_tables("conn-1")
        t2, _ = self.cache.get_tables("conn-2")
        assert len(t1) == 1
        assert len(t2) == 2


# ─── Helper Functions ────────────────────────────────────────────────────────


class TestHelperFunctions:
    def test_safe_int_normal(self):
        assert _safe_int([10, 20, 30], 0) == 10
        assert _safe_int([10, 20, 30], 2) == 30

    def test_safe_int_none(self):
        assert _safe_int([None], 0) is None

    def test_safe_int_out_of_bounds(self):
        assert _safe_int([10], 5) is None

    def test_safe_int_string_number(self):
        assert _safe_int(["42"], 0) == 42

    def test_safe_int_invalid_string(self):
        assert _safe_int(["abc"], 0) is None

    def test_format_row_count(self):
        assert _format_row_count(500) == "500"
        assert _format_row_count(1000) == "1K"
        assert _format_row_count(50000) == "50K"
        assert _format_row_count(1500000) == "1.5M"

    def test_format_row_count_edge_cases(self):
        assert _format_row_count(0) == "0"
        assert _format_row_count(999) == "999"
        assert _format_row_count(1000000) == "1.0M"
