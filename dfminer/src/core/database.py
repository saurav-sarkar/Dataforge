"""
DFMiner — Database Configuration
Connects to the Platform DB (same as DASM) and Client Data DB (for reference tables).
DFMiner tables use `dfminer_` prefix in the `public` schema.
"""
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from src.core.config import settings


def _create_engine(url: str, pool_size: int = 5, max_overflow: int = 10) -> Engine:
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        echo=settings.SQL_ECHO,
    )


# Platform DB (configs, users, audit, dfminer_ tables)
engine = _create_engine(
    settings.PLATFORM_DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Client Data DB (reference tables, source tables, customer data)
clientdata_engine = _create_engine(
    settings.CLIENT_DATA_DATABASE_URL,
    pool_size=settings.CLIENTDATA_DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
)
ClientDataSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=clientdata_engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency — yields a Platform DB session."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_client_data_db() -> Generator[Session, None, None]:
    """FastAPI dependency — yields a Client Data DB session."""
    session = ClientDataSessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
