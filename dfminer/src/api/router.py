"""
DFMiner — Central Router
All DFMiner endpoints are mounted under /api/dfminer.
"""
from fastapi import APIRouter

from src.api.endpoints import (
    health, connections, queries, audit, bip_setup, saved_queries,
    schema, export, projects, events, ai, auth,
    admin, table_access, data_masking, git, pgp,
    source_connectors, source_extraction, seed_packs,
    file_import,
)

router = APIRouter(prefix="/api/dfminer")

router.include_router(health.router)
router.include_router(connections.router)
router.include_router(queries.router)
router.include_router(audit.router)
router.include_router(bip_setup.router)
router.include_router(saved_queries.router)
router.include_router(schema.router)
router.include_router(export.router)
router.include_router(projects.router)
router.include_router(events.router)
router.include_router(ai.router)
router.include_router(auth.router)
router.include_router(admin.router)
router.include_router(table_access.router)
router.include_router(data_masking.router)
router.include_router(git.router)
router.include_router(pgp.router)
router.include_router(source_connectors.router)
router.include_router(source_extraction.router)
router.include_router(seed_packs.router)
router.include_router(file_import.router)
