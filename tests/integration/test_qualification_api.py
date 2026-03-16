"""
Integration tests for Qualification API endpoints.

Run against Docker stack:
  docker exec -it df-dasm-api python -m pytest tests/integration/test_qualification_api.py -v
"""
import pytest
import requests
from uuid import uuid4

BASE_URL = "http://localhost:8000/api/v1"
QUAL_URL = f"{BASE_URL}/qualification"


class TestQualificationRulesAPI:
    """Test CRUD operations on qualification rules."""

    def test_list_rules(self):
        """GET /qualification/rules should return seeded rules."""
        resp = requests.get(f"{QUAL_URL}/rules")
        assert resp.status_code == 200
        rules = resp.json()
        assert isinstance(rules, list)
        # Should have seeded rules for at least one entity
        if len(rules) > 0:
            rule = rules[0]
            assert 'dimension_code' in rule
            assert 'weight' in rule
            assert 'entity_type_id' in rule

    def test_list_rules_by_entity(self):
        """GET /qualification/rules?entity_type_id=... should filter."""
        # First get all rules
        resp = requests.get(f"{QUAL_URL}/rules")
        assert resp.status_code == 200
        rules = resp.json()
        if len(rules) == 0:
            pytest.skip("No seeded rules found")

        entity_id = rules[0]['entity_type_id']
        resp = requests.get(f"{QUAL_URL}/rules", params={'entity_type_id': entity_id})
        assert resp.status_code == 200
        filtered = resp.json()
        assert all(r['entity_type_id'] == entity_id for r in filtered)

    def test_get_single_rule(self):
        """GET /qualification/rules/{id} should return a rule."""
        resp = requests.get(f"{QUAL_URL}/rules")
        rules = resp.json()
        if not rules:
            pytest.skip("No rules available")

        rule_id = rules[0]['id']
        resp = requests.get(f"{QUAL_URL}/rules/{rule_id}")
        assert resp.status_code == 200
        assert resp.json()['id'] == rule_id

    def test_get_nonexistent_rule(self):
        """GET /qualification/rules/{fake-id} should return 404."""
        resp = requests.get(f"{QUAL_URL}/rules/{uuid4()}")
        assert resp.status_code == 404

    def test_validate_weights(self):
        """GET /qualification/rules/validate-weights should return weight info."""
        resp = requests.get(f"{QUAL_URL}/rules")
        rules = resp.json()
        if not rules:
            pytest.skip("No rules available")

        entity_id = rules[0]['entity_type_id']
        resp = requests.get(f"{QUAL_URL}/rules/validate-weights",
                            params={'entity_type_id': entity_id})
        assert resp.status_code == 200
        data = resp.json()
        assert 'total_weight' in data
        assert 'is_valid' in data
        assert 'dimensions' in data


class TestQualificationScoresAPI:
    """Test score listing and retrieval."""

    def test_list_scores_empty(self):
        """GET /qualification/scores should return paginated empty list initially."""
        resp = requests.get(f"{QUAL_URL}/scores")
        assert resp.status_code == 200
        data = resp.json()
        assert 'items' in data
        assert 'total' in data

    def test_get_score_nonexistent(self):
        """GET /qualification/score/{fake-id} should return 404."""
        resp = requests.get(f"{QUAL_URL}/score/{uuid4()}")
        assert resp.status_code == 404

    def test_get_profile_nonexistent(self):
        """GET /qualification/profile/{fake-id} should return 404."""
        resp = requests.get(f"{QUAL_URL}/profile/{uuid4()}")
        assert resp.status_code == 404


class TestQualificationSummaryAPI:
    """Test summary/dashboard endpoint."""

    def test_summary_with_project(self):
        """GET /qualification/summary/{project_id} should return stats."""
        # Get a project ID first
        resp = requests.get(f"{BASE_URL}/projects")
        if resp.status_code != 200:
            pytest.skip("Projects API not available")
        projects = resp.json()
        items = projects.get('items', projects) if isinstance(projects, dict) else projects
        if not items:
            pytest.skip("No projects available")

        pid = items[0]['id']
        resp = requests.get(f"{QUAL_URL}/summary/{pid}")
        assert resp.status_code == 200
        data = resp.json()
        assert data['project_id'] == pid
        assert 'total_files' in data
        assert 'blocked_count' in data
        assert 'ready_for_load_count' in data


class TestQualifyFileAPI:
    """Test qualification trigger endpoint."""

    def test_qualify_nonexistent_file(self):
        """POST /qualification/qualify with fake file_id should return 404."""
        resp = requests.post(f"{QUAL_URL}/qualify", json={
            'file_id': str(uuid4()),
        })
        assert resp.status_code == 404

    def test_task_status_nonexistent(self):
        """GET /qualification/status/{fake-task-id} should return PENDING status."""
        resp = requests.get(f"{QUAL_URL}/status/nonexistent-task-id")
        assert resp.status_code == 200
        data = resp.json()
        assert data['status'] == 'PENDING'
