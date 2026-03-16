"""
Unit tests for QualificationRuleService.

Tests CRUD, cloning, weight validation.
"""
import pytest
from unittest.mock import MagicMock, patch
from decimal import Decimal


class MockRule:
    """Mock QualificationRule."""
    def __init__(self, **kwargs):
        defaults = {
            'id': 'rule-001',
            'entity_type_id': 'entity-001',
            'load_method': 'REST_API',
            'dimension_code': 'D1',
            'dimension_name': 'Structural Integrity',
            'weight': Decimal('0.15'),
            'is_active': True,
            'is_stub': False,
            'config': {},
            'description': 'Test rule',
            'version': 1,
        }
        defaults.update(kwargs)
        for k, v in defaults.items():
            setattr(self, k, v)


class TestQualificationRuleService:

    def _make_service(self, rules=None):
        from services.qualification_rule_service import QualificationRuleService

        db = MagicMock()

        # Setup query chain
        query_mock = MagicMock()
        filter_mock = MagicMock()
        order_mock = MagicMock()

        db.query.return_value = query_mock
        query_mock.filter.return_value = filter_mock
        filter_mock.filter.return_value = filter_mock
        filter_mock.order_by.return_value = order_mock
        order_mock.offset.return_value = order_mock
        order_mock.limit.return_value = order_mock
        order_mock.all.return_value = rules or []

        # For get_rule
        filter_mock.first.return_value = rules[0] if rules else None

        return QualificationRuleService(db), db

    def test_list_rules_by_entity(self):
        rules = [
            MockRule(dimension_code='D1'),
            MockRule(dimension_code='D2', id='rule-002'),
        ]
        svc, db = self._make_service(rules)
        result = svc.list_rules(entity_type_id='entity-001')
        assert len(result) == 2

    def test_get_rules_for_entity(self):
        rules = [MockRule()]
        svc, db = self._make_service(rules)
        result = svc.get_rules_for_entity('entity-001')
        assert len(result) == 1

    def test_validate_weights_valid(self):
        rules = [
            MockRule(dimension_code='D1', weight=Decimal('0.30')),
            MockRule(dimension_code='D2', weight=Decimal('0.30'), id='rule-002'),
            MockRule(dimension_code='D3', weight=Decimal('0.40'), id='rule-003'),
        ]
        svc, _ = self._make_service(rules)
        # Override get_rules_for_entity to return our rules
        svc.get_rules_for_entity = MagicMock(return_value=rules)
        result = svc.validate_weights('entity-001')
        assert result['is_valid'] == True
        assert abs(result['total_weight'] - 1.0) < 0.01

    def test_validate_weights_with_stubs(self):
        rules = [
            MockRule(dimension_code='D1', weight=Decimal('0.50')),
            MockRule(dimension_code='D4', weight=Decimal('0.20'), is_stub=True, id='rule-002'),
            MockRule(dimension_code='D5', weight=Decimal('0.50'), id='rule-003'),
        ]
        svc, _ = self._make_service(rules)
        svc.get_rules_for_entity = MagicMock(return_value=rules)
        result = svc.validate_weights('entity-001')
        # Only D1 (0.50) + D5 (0.50) = 1.0
        assert result['is_valid'] == True
        assert result['stub_dimensions'] == 1

    def test_validate_weights_invalid(self):
        rules = [
            MockRule(dimension_code='D1', weight=Decimal('0.30')),
            MockRule(dimension_code='D2', weight=Decimal('0.20'), id='rule-002'),
        ]
        svc, _ = self._make_service(rules)
        svc.get_rules_for_entity = MagicMock(return_value=rules)
        result = svc.validate_weights('entity-001')
        assert result['is_valid'] == False
        assert result['total_weight'] == 0.5

    def test_create_rule(self):
        svc, db = self._make_service()
        data = {
            'entity_type_id': 'entity-001',
            'dimension_code': 'D8',
            'dimension_name': 'Custom Check',
            'weight': 0.10,
            'is_stub': False,
            'config': {'key': 'value'},
            'description': 'Test',
        }
        svc.create_rule(data)
        db.add.assert_called_once()
        db.commit.assert_called_once()

    def test_delete_rule_sets_inactive(self):
        rule = MockRule()
        svc, db = self._make_service([rule])
        svc.get_rule = MagicMock(return_value=rule)
        result = svc.delete_rule('rule-001')
        assert result == True
        assert rule.is_active == False

    def test_clone_rules(self):
        source_rules = [
            MockRule(dimension_code='D1', weight=Decimal('0.30')),
            MockRule(dimension_code='D2', weight=Decimal('0.70'), id='rule-002'),
        ]
        svc, db = self._make_service()
        svc.get_rules_for_entity = MagicMock(return_value=source_rules)
        result = svc.clone_rules('entity-001', 'entity-002')
        assert db.add.call_count == 2
        db.commit.assert_called_once()
