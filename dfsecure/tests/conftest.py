"""
DFSecure — Test Configuration
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Ensure dfsecure package is importable
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def mock_db():
    """Mock SQLAlchemy session."""
    db = MagicMock()
    db.query.return_value = db
    db.filter.return_value = db
    db.filter_by.return_value = db
    db.order_by.return_value = db
    db.offset.return_value = db
    db.limit.return_value = db
    db.first.return_value = None
    db.all.return_value = []
    db.count.return_value = 0
    db.scalar.return_value = 0
    return db
