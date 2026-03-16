"""
Unit tests for OracleResourceClassifier.
"""

import pytest
from services.oracle_classifier import OracleResourceClassifier, ClassificationResult


@pytest.fixture
def classifier():
    return OracleResourceClassifier()


class TestClassifyResource:
    """Test resource classification from URLs."""

    def test_classify_invoices(self, classifier):
        result = classifier.classify_resource(
            "/fscmRestApi/resources/11.13.18.05/invoices"
        )
        assert result.module_code == "FIN"
        assert result.domain == "Financials"
        assert result.category == "AP"
        assert result.level == 1
        assert "INVOICE" in result.entity_code

    def test_classify_suppliers(self, classifier):
        result = classifier.classify_resource(
            "/fscmRestApi/resources/11.13.18.05/suppliers"
        )
        assert result.module_code == "PROC"
        assert result.domain == "Procurement"
        assert result.level == 1
        assert "SUPPLIER" in result.entity_code

    def test_classify_workers_hcm(self, classifier):
        result = classifier.classify_resource(
            "/hcmRestApi/resources/11.13.18.05/workers"
        )
        assert result.module_code == "HCM"
        assert result.domain == "HCM"
        assert result.level == 1
        assert "WORKER" in result.entity_code

    def test_classify_child_resource(self, classifier):
        result = classifier.classify_resource(
            "/fscmRestApi/resources/11.13.18.05/invoices/{InvoiceId}/child/lines"
        )
        assert result.level == 2
        assert result.parent_resource == "invoices"
        assert "LINE" in result.entity_code or "line" in result.entity_code.lower()

    def test_classify_purchase_orders(self, classifier):
        result = classifier.classify_resource(
            "/fscmRestApi/resources/11.13.18.05/purchaseOrders"
        )
        assert result.module_code == "PROC"
        assert "PO" in result.entity_code or "PURCHASE" in result.entity_code

    def test_classify_unknown_resource(self, classifier):
        result = classifier.classify_resource(
            "/fscmRestApi/resources/11.13.18.05/unknownThing"
        )
        assert result.confidence < 0.9
        assert result.entity_code  # Should still generate something

    def test_classify_full_url(self, classifier):
        result = classifier.classify_resource(
            "https://fa-xxxx.oraclecloud.com/fscmRestApi/resources/11.13.18.05/customers"
        )
        assert result.module_code == "FIN"
        assert result.category == "AR"
        assert result.level == 1

    def test_high_confidence_for_known(self, classifier):
        result = classifier.classify_resource(
            "/fscmRestApi/resources/11.13.18.05/invoices"
        )
        assert result.confidence >= 0.9

    def test_low_confidence_for_unknown(self, classifier):
        result = classifier.classify_resource(
            "/fscmRestApi/resources/11.13.18.05/somethingNew"
        )
        assert result.confidence < 0.9


class TestGenerateEntityCode:
    """Test entity code generation."""

    def test_simple_resource(self, classifier):
        code = classifier.generate_entity_code("invoices", "FIN")
        assert code == "FIN_INVOICE"

    def test_camel_case_resource(self, classifier):
        code = classifier.generate_entity_code("purchaseOrders", "PROC")
        assert code == "PROC_PO"

    def test_child_resource(self, classifier):
        code = classifier.generate_entity_code(
            "lines", "FIN", is_child=True, parent_resource="invoices"
        )
        assert "INVOICE" in code
        assert "LINE" in code

    def test_override_resource(self, classifier):
        code = classifier.generate_entity_code("workers", "HCM")
        assert code == "HCM_WORKER"


class TestCamelToSnake:
    """Test camelCase to SNAKE_CASE conversion."""

    def test_simple(self):
        assert OracleResourceClassifier._camel_to_snake("invoices") == "invoices"

    def test_camel_case(self):
        result = OracleResourceClassifier._camel_to_snake("purchaseOrders")
        assert result == "purchase_Orders"

    def test_pascal_case(self):
        result = OracleResourceClassifier._camel_to_snake("PurchaseOrders")
        assert result == "Purchase_Orders"


class TestSingularize:
    """Test naive singularization."""

    def test_plural_s(self):
        assert OracleResourceClassifier._singularize("INVOICES") == "INVOICE"

    def test_plural_ies(self):
        assert OracleResourceClassifier._singularize("ENTRIES") == "ENTRY"

    def test_already_singular(self):
        assert OracleResourceClassifier._singularize("INVOICE") == "INVOICE"

    def test_ending_in_ss(self):
        assert OracleResourceClassifier._singularize("ADDRESS") == "ADDRESS"


class TestBatchClassification:
    """Test batch classification."""

    def test_classify_batch(self, classifier):
        resources = [
            {"url": "/fscmRestApi/resources/11.13.18.05/invoices", "name": "invoices"},
            {"url": "/hcmRestApi/resources/11.13.18.05/workers", "name": "workers"},
        ]
        results = classifier.classify_batch(resources)
        assert len(results) == 2
        assert results[0].module_code == "FIN"
        assert results[1].module_code == "HCM"
