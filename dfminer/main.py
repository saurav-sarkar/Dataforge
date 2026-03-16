"""
DFMiner — FastAPI Application Entry Point
Unearth Your Fusion Data
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from src.core.config import settings
from src.api.router import router

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)

# OpenAPI tag metadata — groups endpoints in Swagger UI
OPENAPI_TAGS = [
    {
        "name": "health",
        "description": "Service health checks and readiness probes.",
    },
    {
        "name": "connections",
        "description": "Manage Oracle Fusion Cloud connections. "
        "Supports Basic, OAuth2, and MFA authentication.",
    },
    {
        "name": "queries",
        "description": "Execute SQL queries against Oracle Fusion Cloud via BIP SOAP or REST API. "
        "Supports synchronous and background (Celery) execution.",
    },
    {
        "name": "schema",
        "description": "Browse Oracle Fusion schema metadata — tables, columns, data types.",
    },
    {
        "name": "saved-queries",
        "description": "Save, share, and reuse SQL queries.",
    },
    {
        "name": "export",
        "description": "Export query results to DASM (MinIO) or Client Data DB reference tables.",
    },
    {
        "name": "audit",
        "description": "Read-only access to the DFMiner audit trail. "
        "All mutations are automatically logged.",
    },
    {
        "name": "admin",
        "description": "Admin dashboard — query analytics, connection health, "
        "table access rules, and data masking configuration.",
    },
    {
        "name": "ai",
        "description": "AI-powered SQL generation and error fix suggestions.",
    },
    {
        "name": "auth",
        "description": "Connection-level MFA (TOTP) setup and verification.",
    },
    {
        "name": "bip-setup",
        "description": "Auto-provision BIP reports on Oracle Fusion pods.",
    },
    {
        "name": "projects",
        "description": "Read-only DASM project listing for context selection.",
    },
    {
        "name": "events",
        "description": "Server-Sent Events (SSE) for real-time query notifications.",
    },
]

app = FastAPI(
    title="DFMiner",
    description=(
        "**Unearth Your Fusion Data** — Oracle Fusion Cloud SQL query tool.\n\n"
        "DFMiner provides secure, audited access to Oracle Fusion Cloud data "
        "through BIP SOAP passthrough and REST API translation. Features include "
        "connection management, query execution, schema browsing, AI-assisted SQL, "
        "data masking, table access control, and export to DASM.\n\n"
        "**Authentication:** All endpoints require a valid JWT Bearer token "
        "(shared with DASM platform)."
    ),
    version=settings.APP_VERSION,
    docs_url="/api/dfminer/docs",
    redoc_url="/api/dfminer/redoc",
    openapi_url="/api/dfminer/openapi.json",
    openapi_tags=OPENAPI_TAGS,
    license_info={"name": "Proprietary", "identifier": "LicenseRef-DataForgeAI"},
    contact={"name": "DataForge AI", "url": "https://dataforgeai.com"},
)

# GZip compression — reduces payload size for large query results
app.add_middleware(GZipMiddleware, minimum_size=settings.GZIP_MINIMUM_SIZE)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all routes
app.include_router(router)

logger.info("DFMiner %s started (env=%s)", settings.APP_VERSION, settings.APP_ENV)
