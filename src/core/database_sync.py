"""
DataForge AI - Synchronous Database Sessions for Celery
Celery tasks require synchronous database sessions
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
import os

# Get database URLs from environment variables (same as database.py)
PLATFORM_DATABASE_URL = os.getenv(
    "PLATFORM_DATABASE_URL",
    "postgresql://dataforge:dataforge_secure_password_change_me@localhost:5432/dataforge_platform"
)

CLIENT_DATA_DATABASE_URL = os.getenv(
    "CLIENT_DATA_DATABASE_URL",
    "postgresql://dataforge_client:client_secure_password_change_me@localhost:5433/dataforge_clientdata"
)

# Create synchronous engines
# Remove +asyncpg if present (for async compatibility)
sync_platform_engine = create_engine(
    PLATFORM_DATABASE_URL.replace('+asyncpg', '').replace('postgresql+asyncpg', 'postgresql'),
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    echo=False
)

sync_clientdata_engine = create_engine(
    CLIENT_DATA_DATABASE_URL.replace('+asyncpg', '').replace('postgresql+asyncpg', 'postgresql'),
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    echo=False
)

# Create session factories
SyncPlatformSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=sync_platform_engine
)

SyncClientDataSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=sync_clientdata_engine
)


def get_sync_platform_db() -> Generator[Session, None, None]:
    """
    Get synchronous platform database session for Celery tasks
    
    Usage in Celery tasks:
        db = next(get_sync_platform_db())
        try:
            # Your database operations
            db.commit()
        finally:
            db.close()
    """
    db = SyncPlatformSessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_sync_clientdata_db() -> Generator[Session, None, None]:
    """
    Get synchronous client data database session for Celery tasks
    
    Usage in Celery tasks:
        db = next(get_sync_clientdata_db())
        try:
            # Your database operations
            db.commit()
        finally:
            db.close()
    """
    db = SyncClientDataSessionLocal()
    try:
        yield db
    finally:
        db.close()