"""
Database configuration for DataForge AI DASM module.

Implements dual database strategy:
- Platform DB: Metadata, configurations, audit, governance
- Client Data DB: Actual customer data (isolated)

FIXED VERSION:
- Removed duplicate get_db() function
- Single, clean implementation
"""

import os
from contextlib import asynccontextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from src.models.base import Base, ClientDataBase


class DatabaseConfig:
    """Database configuration and session management."""
    
    def __init__(self):
        # Platform Database (metadata, configs, rules, users, audit)
        self.platform_db_url = os.getenv(
            "PLATFORM_DATABASE_URL",
            "postgresql://dataforge:dataforge_secure_password_change_me@localhost:5432/dataforge_platform"
        )
        
        # Client Data Database (customer data - isolated)
        self.client_data_db_url = os.getenv(
            "CLIENT_DATA_DATABASE_URL",
            "postgresql://dataforge_client:client_secure_password_change_me@localhost:5433/dataforge_clientdata"
        )
        
        # Create engines
        self.platform_engine = self._create_engine(self.platform_db_url)
        self.client_data_engine = self._create_engine(self.client_data_db_url)
        
        # Create session factories
        self.PlatformSession = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.platform_engine
        )
        
        self.ClientDataSession = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.client_data_engine
        )
    
    def _create_engine(self, url: str) -> Engine:
        """Create SQLAlchemy engine with proper configuration."""
        return create_engine(
            url,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
            echo=os.getenv("SQL_ECHO", "false").lower() == "true"
        )
    
    def get_platform_session(self) -> Generator[Session, None, None]:
        """Get platform database session (context manager)."""
        session = self.PlatformSession()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def get_client_data_session(self) -> Generator[Session, None, None]:
        """Get client data database session (context manager)."""
        session = self.ClientDataSession()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def _make_async_url(self, url: str) -> str:
        """Convert sync DB URL to async (postgresql+asyncpg://)."""
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)

    def create_all_tables(self):
        """Create all tables in both databases."""
        from . import models  # noqa
        Base.metadata.create_all(bind=self.platform_engine)
        ClientDataBase.metadata.create_all(bind=self.client_data_engine)
    
    def drop_all_tables(self):
        """Drop all tables (use with caution!)."""
        Base.metadata.drop_all(bind=self.platform_engine)
        ClientDataBase.metadata.drop_all(bind=self.client_data_engine)


# Global database instance
db_config = DatabaseConfig()


# Dependency injection helpers for FastAPI
def get_platform_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency for platform database.
    
    Usage:
        from fastapi import Depends
        from src.core.database import get_platform_db
        
        @router.get("/items")
        async def get_items(db: Session = Depends(get_platform_db)):
            return db.query(Item).all()
    """
    yield from db_config.get_platform_session()


def get_client_data_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency for client data database.
    
    Usage:
        from fastapi import Depends
        from src.core.database import get_client_data_db
        
        @router.get("/records")
        async def get_records(db: Session = Depends(get_client_data_db)):
            return db.query(CustomerRecord).all()
    """
    yield from db_config.get_client_data_session()


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency for database (defaults to platform DB).

    This is an alias for get_platform_db() for convenience.
    Most endpoints use the platform database for:
    - User management
    - Projects, Waves, Batches, Datasets
    - Files metadata (stored in platform DB)
    - Rules and governance
    - Audit logs
    - ERP configurations

    For client data operations (actual customer records),
    use get_client_data_db() instead.

    Usage:
        from fastapi import Depends
        from sqlalchemy.orm import Session
        from src.core.database import get_db

        @router.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()

    Yields:
        Session: Platform database session with auto-commit/rollback
    """
    yield from db_config.get_platform_session()


# ============================================================================
# Async session factories (for Celery workers / async tasks)
# ============================================================================

@asynccontextmanager
async def get_platform_session_sync():
    """
    Async context manager for platform DB sessions in Celery workers.

    Usage:
        async with get_platform_session_sync() as db:
            result = await db.execute(select(Model))
    """
    async_url = db_config._make_async_url(db_config.platform_db_url)
    engine = create_async_engine(async_url, pool_pre_ping=True)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
    await engine.dispose()


@asynccontextmanager
async def get_clientdata_session_sync():
    """
    Async context manager for client data DB sessions in Celery workers.

    Usage:
        async with get_clientdata_session_sync() as db:
            result = await db.execute(select(Model))
    """
    async_url = db_config._make_async_url(db_config.client_data_db_url)
    engine = create_async_engine(async_url, pool_pre_ping=True)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
    await engine.dispose()
