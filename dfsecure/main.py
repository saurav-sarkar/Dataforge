"""
DFSecure — FastAPI Application Entry Point
Secure Your Fusion Access
"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from src.core.config import settings
from src.core.logging_config import setup_logging
from src.core.middleware import (
    CorrelationIDMiddleware,
    RequestLoggingMiddleware,
    MetricsMiddleware,
)
from src.api.router import router

# 7.7 — Structured logging (JSON in production, human-readable in dev)
setup_logging()

logger = logging.getLogger(__name__)

OPENAPI_TAGS = [
    {
        "name": "health",
        "description": "Service health checks and readiness probes.",
    },
    {
        "name": "connections",
        "description": "Manage Oracle Fusion Cloud connections for security operations.",
    },
    {
        "name": "users",
        "description": "Discover and manage Oracle Fusion users.",
    },
    {
        "name": "roles",
        "description": "Oracle Fusion role catalog — seeded and discovered.",
    },
    {
        "name": "role-assignments",
        "description": "Assign and remove roles for Oracle Fusion users.",
    },
    {
        "name": "data-access",
        "description": "Configure data security (Business Unit, Ledger, Org access).",
    },
    {
        "name": "requirements",
        "description": "Entity-role requirements matrix — which roles each FBDI entity needs.",
    },
    {
        "name": "scans",
        "description": "Security compliance scans — verify user access against requirements.",
    },
    {
        "name": "ess-jobs",
        "description": "Submit and monitor Oracle Fusion ESS jobs (Import Roles, Sync, etc.).",
    },
    {
        "name": "railguard",
        "description": "Railguard policy configuration for high-risk operations.",
    },
    {
        "name": "approvals",
        "description": "Approval workflow for railguarded operations.",
    },
    {
        "name": "audit",
        "description": "Read-only access to the DFSecure audit trail.",
    },
    {
        "name": "role-profiles",
        "description": "Named role profile bundles for quick provisioning.",
    },
    {
        "name": "sod",
        "description": "Segregation of Duties rules and violation tracking.",
    },
    {
        "name": "bulk-operations",
        "description": "Bulk role assignment via XLSX upload with progress tracking.",
    },
    {
        "name": "environment-comparison",
        "description": "Compare role assignments between Oracle Fusion environments.",
    },
    {
        "name": "access-reviews",
        "description": "Periodic access recertification campaigns.",
    },
    {
        "name": "data-security-templates",
        "description": "Reference templates for Oracle Fusion data security policies.",
    },
    {
        "name": "projects",
        "description": "Read-only DASM project listing for context selection.",
    },
]

app = FastAPI(
    title="DFSecure",
    description=(
        "**Secure Your Fusion Access** — Oracle Fusion Security Manager.\n\n"
        "DFSecure verifies, assigns, and manages Oracle Fusion roles and data access "
        "to ensure users have the exact security setup required for FBDI data loading.\n\n"
        "**Features:** Entity-role matrix, compliance scanning, role assignment, "
        "data access setup, ESS job orchestration, approval workflows (Railguard), "
        "role profiles, SoD conflict detection, bulk XLSX operations, "
        "environment comparison, access reviews (recertification), "
        "and data security policy templates.\n\n"
        "**Authentication:** All endpoints require a valid JWT Bearer token "
        "(shared with DASM platform)."
    ),
    version=settings.APP_VERSION,
    docs_url="/api/dfsecure/docs",
    redoc_url="/api/dfsecure/redoc",
    openapi_url="/api/dfsecure/openapi.json",
    openapi_tags=OPENAPI_TAGS,
    license_info={"name": "Proprietary", "identifier": "LicenseRef-DataForgeAI"},
    contact={"name": "DataForge AI", "url": "https://dataforgeai.com"},
)

app.add_middleware(GZipMiddleware, minimum_size=settings.GZIP_MINIMUM_SIZE)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

# 7.8 — Correlation ID (outermost so all middleware/handlers see it)
app.add_middleware(CorrelationIDMiddleware)
# 7.9 — Metrics collection
app.add_middleware(MetricsMiddleware)
# 7.7 — Structured request logging
app.add_middleware(RequestLoggingMiddleware)

app.include_router(router)

logger.info("DFSecure %s started (env=%s)", settings.APP_VERSION, settings.APP_ENV)
