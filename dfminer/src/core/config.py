"""
DFMiner — Configuration
Reads environment variables for DFMiner settings.
"""
import os


class Settings:
    """DFMiner application settings from environment variables."""

    APP_NAME: str = "DFMiner"
    APP_VERSION: str = "1.1.0"
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    # Database (same Platform DB as DASM)
    PLATFORM_DATABASE_URL: str = os.getenv(
        "PLATFORM_DATABASE_URL",
        "postgresql://dataforge:dataforge_secure_password_change_me@localhost:5432/dataforge_platform",
    )

    # Client Data Database (for reference table creation)
    CLIENT_DATA_DATABASE_URL: str = os.getenv(
        "CLIENT_DATA_DATABASE_URL",
        "postgresql://dataforge_client:client_secure_password_change_me@localhost:5433/dataforge_clientdata",
    )

    # JWT Auth (shared with DASM)
    # Must read the same env var as DASM's user_service.py and auth.py
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")

    # Encryption (shared key with DASM)
    ENCRYPTION_KEY: str | None = os.getenv("DATAFORGE_ENCRYPTION_KEY")
    ENCRYPTION_PASSWORD: str = os.getenv(
        "DATAFORGE_ENCRYPTION_PASSWORD", "default-password-change-me"
    )
    ENCRYPTION_SALT: str = os.getenv(
        "DATAFORGE_ENCRYPTION_SALT", "default-salt-change-me"
    )

    # CORS
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3001,http://localhost:8000,http://localhost:8001",
        ).split(",")
    ]

    # BIP Defaults
    DEFAULT_QUERY_TIMEOUT: int = int(os.getenv("DFMINER_QUERY_TIMEOUT", "300"))
    DEFAULT_MAX_ROWS: int = int(os.getenv("DFMINER_MAX_ROWS", "100000"))

    # Redis (reuses DASM Redis, separate DB numbers)
    REDIS_HOST: str = os.getenv("REDIS_HOST", "redis")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")
    REDIS_CACHE_DB: int = int(os.getenv("DFMINER_REDIS_DB_CACHE", "5"))

    # Celery (broker DB 3, backend DB 4)
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "")

    # Database pool tuning
    DB_POOL_SIZE: int = int(os.getenv("DFMINER_DB_POOL_SIZE", "5"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DFMINER_DB_MAX_OVERFLOW", "10"))
    DB_POOL_TIMEOUT: int = int(os.getenv("DFMINER_DB_POOL_TIMEOUT", "30"))
    CLIENTDATA_DB_POOL_SIZE: int = int(os.getenv("DFMINER_CLIENTDATA_DB_POOL_SIZE", "3"))

    # HTTP session pooling
    HTTP_POOL_CONNECTIONS: int = int(os.getenv("DFMINER_HTTP_POOL_CONNECTIONS", "10"))
    HTTP_POOL_MAXSIZE: int = int(os.getenv("DFMINER_HTTP_POOL_MAXSIZE", "20"))

    # Uvicorn workers (production)
    UVICORN_WORKERS: int = int(os.getenv("DFMINER_UVICORN_WORKERS", "2"))

    # GZip compression
    GZIP_MINIMUM_SIZE: int = int(os.getenv("DFMINER_GZIP_MIN_SIZE", "1000"))

    # Rate limiting
    RATE_LIMIT_PER_HOUR: int = int(os.getenv("DFMINER_RATE_LIMIT_PER_HOUR", "120"))

    # MinIO (S3-compatible object storage, shared with DASM)
    MINIO_ENDPOINT: str = os.getenv("MINIO_ENDPOINT", "minio:9000")
    MINIO_ACCESS_KEY: str = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
    MINIO_SECRET_KEY: str = os.getenv("MINIO_SECRET_KEY", "minioadmin")
    MINIO_BUCKET: str = os.getenv("MINIO_BUCKET", "dataforge-files")
    MINIO_SECURE: bool = os.getenv("MINIO_SECURE", "false").lower() == "true"

    @property
    def redis_cache_url(self) -> str:
        """Redis URL for schema cache (DB 5)."""
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_CACHE_DB}"

    @property
    def celery_broker(self) -> str:
        if self.CELERY_BROKER_URL:
            return self.CELERY_BROKER_URL
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/3"

    @property
    def celery_backend(self) -> str:
        if self.CELERY_RESULT_BACKEND:
            return self.CELERY_RESULT_BACKEND
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/4"

    # HTTP Proxy (global fallback — per-connection proxy takes priority)
    PROXY_URL: str = os.getenv("DFMINER_PROXY_URL", "")
    PROXY_USERNAME: str = os.getenv("DFMINER_PROXY_USERNAME", "")
    PROXY_PASSWORD: str = os.getenv("DFMINER_PROXY_PASSWORD", "")
    PROXY_NO_VERIFY_SSL: bool = os.getenv("DFMINER_PROXY_NO_VERIFY_SSL", "false").lower() == "true"

    # AI Gateway
    AI_GATEWAY_BASE_URL: str = os.getenv("AI_GATEWAY_BASE_URL", "http://ai-gateway:8080")
    AI_GATEWAY_API_VERSION: str = os.getenv("AI_GATEWAY_API_VERSION", "v1")
    AI_GATEWAY_TIMEOUT: int = int(os.getenv("AI_GATEWAY_TIMEOUT_SECONDS", "60"))
    AI_GATEWAY_VK_DFMINER: str = os.getenv("AI_GATEWAY_VK_DFMINER", "vk-dataforge-dfminer-001")
    AI_GATEWAY_VK_EMBEDDINGS: str = os.getenv("AI_GATEWAY_VK_EMBEDDINGS", "vk-dataforge-embeddings-001")

    # Vanna AI (RAG-based SQL generation)
    VANNA_ENABLED: bool = os.getenv("VANNA_ENABLED", "true").lower() == "true"
    VANNA_MODEL: str = os.getenv("VANNA_MODEL", "openai/gpt-4o")
    VANNA_TOP_K_DDL: int = int(os.getenv("VANNA_TOP_K_DDL", "5"))
    VANNA_TOP_K_DOC: int = int(os.getenv("VANNA_TOP_K_DOC", "3"))
    VANNA_TOP_K_SQL: int = int(os.getenv("VANNA_TOP_K_SQL", "3"))

    # SQL Validation
    AI_SQL_BLOCK_THRESHOLD: int = int(os.getenv("AI_SQL_BLOCK_THRESHOLD", "40"))

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # SQL Echo (for debugging)
    SQL_ECHO: bool = os.getenv("SQL_ECHO", "false").lower() == "true"


settings = Settings()
