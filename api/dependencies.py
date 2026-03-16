"""
API Dependencies
Provides database session dependencies and authentication.
"""

import os
from typing import Generator, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from dotenv import load_dotenv

from src.core.database import get_platform_db, get_client_data_db

# Load environment variables
load_dotenv()

# JWT Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "default-dev-secret-key-change-in-production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "3600"))


# Database dependencies
def get_db() -> Generator[Session, None, None]:
    """
    Get Platform database session.
    This is an alias for get_platform_db for convenience.
    """
    yield from get_platform_db()


def get_platform_session() -> Generator[Session, None, None]:
    """Get Platform database session."""
    yield from get_platform_db()


def get_client_data_session() -> Generator[Session, None, None]:
    """Get Client Data database session."""
    yield from get_client_data_db()


# Authentication
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[str]:
    """
    Get current authenticated user by validating JWT token.
    
    Returns:
        User ID as string, or None if no valid token
    """
    if not credentials:
        return None
    
    token = credentials.credentials
    
    try:
        # Decode JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("user_id")
        
        if user_id is None:
            return None
            
        return str(user_id)  # ✅ Return user ID as string
        
    except JWTError as e:
        print(f"JWT decode error: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error decoding token: {e}")
        return None


async def get_current_user_required(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> str:
    """
    Get current authenticated user (required).
    Raises 401 if no user is authenticated.
    Returns user ID as string.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = await get_current_user(credentials)
    
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user_id 


# Pagination dependencies
class PaginationParams:
    """Pagination parameters."""
    
    def __init__(self, skip: int = 0, limit: int = 100):
        self.skip = skip
        self.limit = min(limit, 1000)  # Max 1000 records per page


def get_pagination(skip: int = 0, limit: int = 100) -> PaginationParams:
    """Get pagination parameters."""
    return PaginationParams(skip=skip, limit=limit)