"""
DFSecure — Configuration
Reads environment variables for DFSecure settings.
"""
import os


class Settings:
    """DFSecure application settings from environment variables."""

    APP_NAME: str = "DFSecure"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    # Database (same Platform DB as DASM)
    PLATFORM_DATABASE_URL: str = os.getenv(
        "PLATFORM_DATABASE_URL",
        "postgresql://dataforge:dataforge_secure_password_change_me@localhost:5432/dataforge_platform",
    )

    # JWT Auth (shared with DASM + DFMiner)
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")

    # Encryption (shared key with DASM + DFMiner)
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
            "http://localhost:3001,http://localhost:8000,http://localhost:8002",
        ).split(",")
    ]

    # Redis (reuses DASM Redis, DFSecure-specific DB numbers)
    REDIS_HOST: str = os.getenv("REDIS_HOST", "redis")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")
    REDIS_CACHE_DB: int = int(os.getenv("DFSECURE_REDIS_DB_CACHE", "8"))

    # Celery (broker DB 6, backend DB 7)
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "")

    # Database pool tuning
    DB_POOL_SIZE: int = int(os.getenv("DFSECURE_DB_POOL_SIZE", "5"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DFSECURE_DB_MAX_OVERFLOW", "10"))
    DB_POOL_TIMEOUT: int = int(os.getenv("DFSECURE_DB_POOL_TIMEOUT", "30"))

    # HTTP client settings (for Oracle Fusion REST calls)
    HTTP_TIMEOUT: int = int(os.getenv("DFSECURE_HTTP_TIMEOUT", "60"))
    HTTP_MAX_RETRIES: int = int(os.getenv("DFSECURE_HTTP_MAX_RETRIES", "3"))

    # Uvicorn workers (production)
    UVICORN_WORKERS: int = int(os.getenv("DFSECURE_UVICORN_WORKERS", "2"))

    # GZip compression
    GZIP_MINIMUM_SIZE: int = int(os.getenv("DFSECURE_GZIP_MIN_SIZE", "1000"))

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # SQL Echo (for debugging)
    SQL_ECHO: bool = os.getenv("SQL_ECHO", "false").lower() == "true"

    # AI Gateway (shared DataForgeAI AI Gateway)
    AI_GATEWAY_BASE_URL: str = os.getenv("AI_GATEWAY_BASE_URL", "http://ai-gateway:8080")
    AI_GATEWAY_TIMEOUT: int = int(os.getenv("AI_GATEWAY_TIMEOUT_SECONDS", "120"))
    AI_GATEWAY_VK_DFSECURE: str = os.getenv("AI_GATEWAY_VK_DFSECURE", "vk-dataforge-dfsecure-001")

    # SMTP (email notifications)
    SMTP_HOST: str = os.getenv("DFSECURE_SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("DFSECURE_SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("DFSECURE_SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("DFSECURE_SMTP_PASSWORD", "")
    SMTP_FROM: str = os.getenv("DFSECURE_SMTP_FROM", "dfsecure@dataforgeai.com")
    SMTP_USE_TLS: bool = os.getenv("DFSECURE_SMTP_USE_TLS", "true").lower() == "true"

    @property
    def redis_cache_url(self) -> str:
        """Redis URL for cache (DB 8)."""
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_CACHE_DB}"

    @property
    def celery_broker(self) -> str:
        if self.CELERY_BROKER_URL:
            return self.CELERY_BROKER_URL
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/6"

    @property
    def celery_backend(self) -> str:
        if self.CELERY_RESULT_BACKEND:
            return self.CELERY_RESULT_BACKEND
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/7"


settings = Settings()
