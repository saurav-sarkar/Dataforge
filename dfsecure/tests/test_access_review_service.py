"""
DFSecure — Access Review Service Integration Tests (7.15)
"""
from unittest.mock import MagicMock

import pytest

from src.services.access_review_service import AccessReviewService


class TestAccessReviewCreate:
    def test_create_review(self, mock_db):
        svc = AccessReviewService(mock_db)
        svc.create(
            connection_id="conn-1",
            name="Q1 2026 Review",
            user_id="admin",
            notes="Quarterly access review",
        )
        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        review = mock_db.add.call_args[0][0]
        assert review.name == "Q1 2026 Review"
        assert review.connection_id == "conn-1"
        assert review.status == "DRAFT"


class TestAccessReviewList:
    def test_list_all(self, mock_db):
        mock_db.query.return_value.count.return_value = 2
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = AccessReviewService(mock_db)
        items, total = svc.list()
        assert total == 2

    def test_list_with_filters(self, mock_db):
        mock_db.query.return_value.filter.return_value = mock_db.query.return_value
        mock_db.query.return_value.count.return_value = 1
        mock_db.query.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []

        svc = AccessReviewService(mock_db)
        items, total = svc.list(connection_id="conn-1", status="OPEN")
        assert total == 1


class TestAccessReviewGet:
    def test_get_existing(self, mock_db):
        review = MagicMock()
        review.id = "r1"
        mock_db.query.return_value.filter_by.return_value.first.return_value = review

        svc = AccessReviewService(mock_db)
        result = svc.get("r1")
        assert result is not None

    def test_get_nonexistent(self, mock_db):
        mock_db.query.return_value.filter_by.return_value.first.return_value = None

        svc = AccessReviewService(mock_db)
        result = svc.get("bad-id")
        assert result is None
