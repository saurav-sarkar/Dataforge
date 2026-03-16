"""
DFSecure — Config Tests (7.14)
"""
from src.core.config import Settings


class TestSettings:
    def test_defaults(self):
        s = Settings()
        assert s.APP_NAME == "DFSecure"
        assert s.APP_VERSION == "1.0.0"
        assert s.HTTP_TIMEOUT == 60
        assert s.HTTP_MAX_RETRIES == 3
        assert s.REDIS_CACHE_DB == 8
        assert s.DB_POOL_SIZE == 5
        assert s.GZIP_MINIMUM_SIZE == 1000

    def test_redis_cache_url_no_auth(self):
        s = Settings()
        s.REDIS_PASSWORD = ""
        url = s.redis_cache_url
        assert "redis://" in url
        assert "/8" in url

    def test_redis_cache_url_with_auth(self):
        s = Settings()
        s.REDIS_PASSWORD = "secret"
        url = s.redis_cache_url
        assert ":secret@" in url
        assert "/8" in url

    def test_celery_broker_default(self):
        s = Settings()
        s.CELERY_BROKER_URL = ""
        url = s.celery_broker
        assert "/6" in url

    def test_celery_backend_default(self):
        s = Settings()
        s.CELERY_RESULT_BACKEND = ""
        url = s.celery_backend
        assert "/7" in url

    def test_celery_broker_override(self):
        s = Settings()
        s.CELERY_BROKER_URL = "redis://custom:6379/0"
        assert s.celery_broker == "redis://custom:6379/0"

    def test_cors_origins(self):
        s = Settings()
        assert "http://localhost:3001" in s.CORS_ORIGINS
        assert "http://localhost:8002" in s.CORS_ORIGINS
