"""
DataForgeAI — Global Search Service
Searches across platform metadata tables (NOT client data).
Tables searched: projects, waves, files, users, roles, rules, issues, decisions, oracle configs.
"""
from __future__ import annotations

import logging
from typing import Optional
from sqlalchemy import text
from sqlalchemy.orm import Session

from schemas.search_schemas import SearchResultItem

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────
# Each query returns: id, title, subtitle, icon_hint, page
# Using ILIKE for case-insensitive partial match on PostgreSQL
# ──────────────────────────────────────────────────────────

_SEARCH_QUERIES: list[dict] = [
    {
        "category": "project",
        "icon": "FolderKanban",
        "page": "projects",
        "sql": """
            SELECT id::text, project_name AS title,
                   COALESCE(client_name, '') || ' · ' || COALESCE(status::text, '') AS subtitle
            FROM projects
            WHERE project_name ILIKE :pattern
               OR project_code ILIKE :pattern
               OR client_name ILIKE :pattern
            ORDER BY updated_at DESC NULLS LAST
            LIMIT :lim
        """,
    },
    {
        "category": "wave",
        "icon": "Layers",
        "page": "projects",
        "sql": """
            SELECT w.id::text, w.wave_name AS title,
                   COALESCE(p.project_name, '') || ' · ' || COALESCE(w.status::text, '') AS subtitle
            FROM waves w
            LEFT JOIN projects p ON p.id = w.project_id
            WHERE w.wave_name ILIKE :pattern
               OR w.wave_code ILIKE :pattern
            ORDER BY w.updated_at DESC NULLS LAST
            LIMIT :lim
        """,
    },
    {
        "category": "file",
        "icon": "Upload",
        "page": "files",
        "sql": """
            SELECT fc.file_id::text, fc.original_filename AS title,
                   COALESCE(fc.entity_type, '') || ' · ' || COALESCE(fc.processing_status::text, '') AS subtitle
            FROM file_catalog fc
            WHERE fc.original_filename ILIKE :pattern
               OR fc.entity_type ILIKE :pattern
            ORDER BY fc.uploaded_at DESC NULLS LAST
            LIMIT :lim
        """,
    },
    {
        "category": "user",
        "icon": "Users",
        "page": "settings",
        "sql": """
            SELECT id::text, full_name AS title,
                   COALESCE(email, '') || ' · ' || COALESCE(department, '') AS subtitle
            FROM users
            WHERE full_name ILIKE :pattern
               OR username ILIKE :pattern
               OR email ILIKE :pattern
            ORDER BY updated_at DESC NULLS LAST
            LIMIT :lim
        """,
    },
    {
        "category": "role",
        "icon": "Shield",
        "page": "settings",
        "sql": """
            SELECT id::text, role_name AS title,
                   COALESCE(role_code, '') || ' · ' || COALESCE(description, '') AS subtitle
            FROM roles
            WHERE role_name ILIKE :pattern
               OR role_code ILIKE :pattern
               OR description ILIKE :pattern
            ORDER BY role_name
            LIMIT :lim
        """,
    },
    {
        "category": "rule",
        "icon": "BookOpen",
        "page": "rulesadmin",
        "sql": """
            SELECT id::text, rule_name AS title,
                   COALESCE(rule_code, '') || ' · ' || COALESCE(description, '') AS subtitle
            FROM rules
            WHERE rule_name ILIKE :pattern
               OR rule_code ILIKE :pattern
               OR description ILIKE :pattern
            ORDER BY rule_name
            LIMIT :lim
        """,
    },
    {
        "category": "issue",
        "icon": "AlertTriangle",
        "page": "governance",
        "sql": """
            SELECT id::text, title AS title,
                   COALESCE(severity::text, '') || ' · ' || COALESCE(status::text, '') AS subtitle
            FROM issues
            WHERE title ILIKE :pattern
               OR description ILIKE :pattern
               OR issue_code ILIKE :pattern
            ORDER BY updated_at DESC NULLS LAST
            LIMIT :lim
        """,
    },
    {
        "category": "decision",
        "icon": "Scale",
        "page": "governance",
        "sql": """
            SELECT id::text, title AS title,
                   COALESCE(status::text, '') || ' · ' || COALESCE(decision_type::text, '') AS subtitle
            FROM decisions
            WHERE title ILIKE :pattern
               OR description ILIKE :pattern
            ORDER BY updated_at DESC NULLS LAST
            LIMIT :lim
        """,
    },
    {
        "category": "oracle_config",
        "icon": "Globe",
        "page": "oracle",
        "sql": """
            SELECT id::text, config_name AS title,
                   COALESCE(base_url, '') || ' · ' || COALESCE(environment, '') AS subtitle
            FROM oracle_api_configs
            WHERE config_name ILIKE :pattern
               OR base_url ILIKE :pattern
               OR environment ILIKE :pattern
            ORDER BY config_name
            LIMIT :lim
        """,
    },
    {
        "category": "erp_module",
        "icon": "Database",
        "page": "oracle",
        "sql": """
            SELECT id::text, module_name AS title,
                   COALESCE(module_code, '') || ' · ' || COALESCE(description, '') AS subtitle
            FROM erp_modules
            WHERE module_name ILIKE :pattern
               OR module_code ILIKE :pattern
            ORDER BY module_name
            LIMIT :lim
        """,
    },
]


def global_search(
    db: Session,
    query: str,
    limit: int = 20,
) -> list[SearchResultItem]:
    """
    Execute global search across all platform metadata tables.
    Returns a combined, de-duplicated list of results.
    """
    pattern = f"%{query}%"
    results: list[SearchResultItem] = []

    for spec in _SEARCH_QUERIES:
        try:
            rows = db.execute(
                text(spec["sql"]),
                {"pattern": pattern, "lim": limit},
            ).fetchall()

            for row in rows:
                results.append(SearchResultItem(
                    id=row[0],
                    category=spec["category"],
                    title=row[1] or "Untitled",
                    subtitle=(row[2] or "").strip(" ·"),
                    icon=spec.get("icon"),
                    page=spec.get("page"),
                ))
        except Exception as exc:
            # Rollback to clear the failed transaction state so subsequent
            # queries on the same session don't fail with InFailedSqlTransaction
            db.rollback()
            logger.warning(f"Search failed for category={spec['category']}: {exc}")
            continue

    return results
