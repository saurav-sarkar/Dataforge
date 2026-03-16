"""
DFSecure — Cache Tests (7.14)
Tests for Redis cache utility functions.
"""
from unittest.mock import patch, MagicMock

from src.core.cache import cache_get, cache_set, cache_delete, cache_invalidate_pattern


class TestCacheGet:
    @patch("src.core.cache._get_client")
    def test_cache_hit(self, mock_client_fn):
        client = MagicMock()
        client.get.return_value = '{"items": [1, 2, 3]}'
        mock_client_fn.return_value = client

        result = cache_get("test_key")
        assert result == {"items": [1, 2, 3]}
        client.get.assert_called_once_with("dfs:test_key")

    @patch("src.core.cache._get_client")
    def test_cache_miss(self, mock_client_fn):
        client = MagicMock()
        client.get.return_value = None
        mock_client_fn.return_value = client

        result = cache_get("missing_key")
        assert result is None

    @patch("src.core.cache._get_client")
    def test_cache_error_returns_none(self, mock_client_fn):
        mock_client_fn.side_effect = Exception("Connection refused")
        result = cache_get("any_key")
        assert result is None


class TestCacheSet:
    @patch("src.core.cache._get_client")
    def test_set_with_ttl(self, mock_client_fn):
        client = MagicMock()
        mock_client_fn.return_value = client

        cache_set("my_key", {"data": "value"}, ttl=60)
        client.setex.assert_called_once()
        args = client.setex.call_args[0]
        assert args[0] == "dfs:my_key"
        assert args[1] == 60

    @patch("src.core.cache._get_client")
    def test_set_error_is_silent(self, mock_client_fn):
        mock_client_fn.side_effect = Exception("Connection refused")
        # Should not raise
        cache_set("key", "value")


class TestCacheDelete:
    @patch("src.core.cache._get_client")
    def test_delete(self, mock_client_fn):
        client = MagicMock()
        mock_client_fn.return_value = client

        cache_delete("some_key")
        client.delete.assert_called_once_with("dfs:some_key")

    @patch("src.core.cache._get_client")
    def test_delete_error_is_silent(self, mock_client_fn):
        mock_client_fn.side_effect = Exception("Connection refused")
        cache_delete("key")


class TestCacheInvalidatePattern:
    @patch("src.core.cache._get_client")
    def test_invalidate_deletes_matching(self, mock_client_fn):
        client = MagicMock()
        client.scan.return_value = (0, [b"dfs:roles:all", b"dfs:roles:module1"])
        mock_client_fn.return_value = client

        cache_invalidate_pattern("roles:*")
        client.scan.assert_called_once()
        client.delete.assert_called_once()

    @patch("src.core.cache._get_client")
    def test_invalidate_no_matches(self, mock_client_fn):
        client = MagicMock()
        client.scan.return_value = (0, [])
        mock_client_fn.return_value = client

        cache_invalidate_pattern("nothing:*")
        client.delete.assert_not_called()
