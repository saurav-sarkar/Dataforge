"""
DataForge AI - DASM Module
FastAPI Main Application Entry Point

Phase 2: Core API Layer
"""

from sqlalchemy import text
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging
import os
import time
from typing import Dict, Any

from api.v1.router import api_router
from src.core.database import db_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - startup and shutdown events."""
    # Startup
    logger.info("🚀 Starting DataForge AI - DASM API")
    logger.info(f"Platform DB: {db_config.platform_db_url.split('@')[-1]}")
    logger.info(f"Client Data DB: {db_config.client_data_db_url.split('@')[-1]}")
    
    # Test database connections
    try:
        # Test platform DB
        with next(db_config.get_platform_session()) as session:
            session.execute(text("SELECT 1"))
        logger.info("✅ Platform Database connected")
        
        # Test client data DB
        with next(db_config.get_client_data_session()) as session:
            session.execute(text("SELECT 1"))
        logger.info("✅ Client Data Database connected")
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        raise
    
    # Seed system settings (idempotent — only inserts if table is empty)
    try:
        from src.core.database import get_platform_db
        from services.system_settings_service import seed_settings
        db = next(get_platform_db())
        seeded = seed_settings(db)
        if seeded > 0:
            logger.info(f"🌱 Seeded {seeded} system settings")
        else:
            logger.info("✅ System settings already populated")
        db.close()
    except Exception as e:
        logger.warning(f"⚠️  System settings seed skipped: {e}")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down DataForge AI - DASM API")


# Create FastAPI application
app = FastAPI(
    title="DataForge AI - DASM API",
    description="Intelligent Data Conversion & Governance Workbench - Data Acquisition, Storage & Management Module",
    version="1.0.0",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS Configuration — reads CORS_ORIGINS env var (comma-separated), falls back to dev defaults
_default_origins = (
    "http://localhost:5173,"   # Vite React dev server
    "http://localhost:3000,"   # Alternative React port
    "http://localhost:3001,"   # Docker Nginx (frontend)
    "http://localhost:8000,"   # API self-reference
    "http://127.0.0.1:5173,"
    "http://127.0.0.1:3000,"
    "http://127.0.0.1:3001,"
    "http://127.0.0.1:8000"
)
_cors_origins = [
    o.strip() for o in
    os.environ.get("CORS_ORIGINS", _default_origins).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and track response time."""
    start_time = time.time()
    
    # Log request
    logger.info(f"➡️  {request.method} {request.url.path}")
    
    # Process request
    response = await call_next(request)
    
    # Calculate duration
    duration = time.time() - start_time
    
    # Log response
    logger.info(
        f"⬅️  {request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Duration: {duration:.3f}s"
    )
    
    return response


# Exception handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.status_code,
                "message": exc.detail,
                "path": request.url.path
            }
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors."""
    logger.warning("Validation error on %s: %s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": 422,
                "message": "Validation error",
                "path": request.url.path,
                "details": exc.errors()
            }
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle all other exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": 500,
                "message": "Internal server error",
                "path": request.url.path
            }
        }
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    Returns the status of the API and database connections.
    """
    health_status = {
        "status": "healthy",
        "service": "DataForge AI - DASM API",
        "version": "1.0.0",
        "databases": {
            "platform": "unknown",
            "client_data": "unknown"
        }
    }
    
    # Check platform database
    try:
        with next(db_config.get_platform_session()) as session:
            session.execute(text("SELECT 1"))
        health_status["databases"]["platform"] = "connected"
    except Exception as e:
        health_status["databases"]["platform"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"
    
    # Check client data database
    try:
        with next(db_config.get_client_data_session()) as session:
            session.execute(text("SELECT 1"))
        health_status["databases"]["client_data"] = "connected"
    except Exception as e:
        health_status["databases"]["client_data"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"
    
    return health_status


# Root endpoint
@app.get("/", tags=["Root"])
async def root() -> Dict[str, str]:
    """Root endpoint with API information."""
    return {
        "service": "DataForge AI - DASM API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


# Include API router
app.include_router(api_router, prefix="/api/v1")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )