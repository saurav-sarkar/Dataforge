"""
DataForgeAI — Global Search Endpoint
GET /api/v1/search/global?q=<query>&limit=20
Searches across all platform metadata tables.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_platform_db
from api.dependencies.auth import get_current_active_user
from schemas.search_schemas import GlobalSearchResponse, SearchResultItem
from services.global_search_service import global_search

router = APIRouter(prefix="/search", tags=["Search"])


# ── Static navigation pages ─────────────────────────────
_NAV_PAGES: list[dict] = [
    {"id": "dashboard",      "title": "Dashboard",              "subtitle": "Overview & metrics",                      "icon": "LayoutDashboard", "page": "dashboard"},
    {"id": "projects",       "title": "Projects & Waves",       "subtitle": "Data Pipeline · Manage projects",         "icon": "FolderKanban",    "page": "projects"},
    {"id": "files",          "title": "File Management",        "subtitle": "Data Pipeline · Upload & manage files",   "icon": "Upload",          "page": "files"},
    {"id": "profiling",      "title": "Data Profiling",         "subtitle": "Data Pipeline · Column analysis",         "icon": "BarChart3",       "page": "profiling"},
    {"id": "cleaning",       "title": "Cleansing & Rules",      "subtitle": "Data Pipeline · Clean data",              "icon": "Sparkles",        "page": "cleaning"},
    {"id": "enrichment",     "title": "Enrichment",             "subtitle": "Data Pipeline · Address validation",      "icon": "Layers",          "page": "enrichment"},
    {"id": "dedup",          "title": "Deduplication",          "subtitle": "Data Pipeline · Find duplicates",         "icon": "GitBranch",       "page": "dedup"},
    {"id": "mapping",        "title": "Schema Mapping",         "subtitle": "Transform & Load · Field mapping",        "icon": "Columns3",        "page": "mapping"},
    {"id": "transformations", "title": "Transformations",       "subtitle": "Transform & Load · Data transforms",      "icon": "Workflow",        "page": "transformations"},
    {"id": "oracle",         "title": "Oracle Fusion",          "subtitle": "Transform & Load · ERP integration",      "icon": "Globe",           "page": "oracle"},
    {"id": "loading",        "title": "Load Orchestration",     "subtitle": "Transform & Load · FBDI loads",           "icon": "Truck",           "page": "loading"},
    {"id": "governance",     "title": "Issues & Decisions",     "subtitle": "Governance · Track issues",               "icon": "AlertTriangle",   "page": "governance"},
    {"id": "signoffs",       "title": "Sign-offs",              "subtitle": "Governance · Stage approvals",            "icon": "Stamp",           "page": "signoffs"},
    {"id": "reconciliation", "title": "Reconciliation",         "subtitle": "Governance · Data reconciliation",        "icon": "Scale",           "page": "reconciliation"},
    {"id": "audit",          "title": "Audit Trail",            "subtitle": "Governance · Activity log",               "icon": "ClipboardList",   "page": "audit"},
    {"id": "ai",             "title": "AI Assistant",           "subtitle": "Intelligence · Ask AI",                   "icon": "Brain",           "page": "ai"},
    {"id": "reports",        "title": "Reports & Analytics",    "subtitle": "Intelligence · Generate reports",         "icon": "FileText",        "page": "reports"},
    {"id": "quality",        "title": "Quality Scores",         "subtitle": "Intelligence · Data quality metrics",     "icon": "Target",          "page": "quality"},
    {"id": "users",          "title": "Users & Roles",          "subtitle": "Administration · Manage users",           "icon": "Users",           "page": "users"},
    {"id": "organizations",  "title": "Organizations",          "subtitle": "Administration · Org management",         "icon": "Building2",       "page": "organizations"},
    {"id": "rulesadmin",     "title": "Rules Catalog",          "subtitle": "Administration · Rule definitions",       "icon": "BookOpen",        "page": "rulesadmin"},
    {"id": "settings",       "title": "Settings",               "subtitle": "Administration · System settings",        "icon": "Settings",        "page": "settings"},
]

# ── Quick actions ────────────────────────────────────────
_QUICK_ACTIONS: list[dict] = [
    {"id": "action:new-project",     "title": "Create New Project",      "subtitle": "Quick action", "icon": "Plus",         "page": "projects"},
    {"id": "action:upload-file",     "title": "Upload File",             "subtitle": "Quick action", "icon": "Upload",       "page": "files"},
    {"id": "action:new-user",        "title": "Create New User",         "subtitle": "Quick action", "icon": "UserPlus",     "page": "settings"},
    {"id": "action:run-profiling",   "title": "Run Data Profiling",      "subtitle": "Quick action", "icon": "BarChart3",    "page": "profiling"},
    {"id": "action:run-cleansing",   "title": "Run Cleansing",           "subtitle": "Quick action", "icon": "Sparkles",     "page": "cleaning"},
    {"id": "action:create-mapping",  "title": "Create Schema Mapping",   "subtitle": "Quick action", "icon": "Columns3",     "page": "mapping"},
    {"id": "action:create-issue",    "title": "Create Issue",            "subtitle": "Quick action", "icon": "AlertTriangle","page": "governance"},
    {"id": "action:toggle-theme",    "title": "Toggle Dark/Light Mode",  "subtitle": "Quick action", "icon": "Sun",          "page": "__toggle_theme__"},
]


def _search_static(query: str) -> list[SearchResultItem]:
    """Search static navigation pages and quick actions."""
    q = query.lower()
    results = []

    for page in _NAV_PAGES:
        if q in page["title"].lower() or q in (page.get("subtitle") or "").lower():
            results.append(SearchResultItem(
                id=page["id"],
                category="page",
                title=page["title"],
                subtitle=page.get("subtitle"),
                icon=page.get("icon"),
                page=page.get("page"),
            ))

    for action in _QUICK_ACTIONS:
        if q in action["title"].lower() or q in (action.get("subtitle") or "").lower():
            results.append(SearchResultItem(
                id=action["id"],
                category="action",
                title=action["title"],
                subtitle=action.get("subtitle"),
                icon=action.get("icon"),
                page=action.get("page"),
            ))

    return results


@router.get("/global", response_model=GlobalSearchResponse)
def search_global(
    q: str = Query(..., min_length=1, max_length=200, description="Search query"),
    limit: int = Query(default=20, ge=1, le=50, description="Max results per category"),
    db: Session = Depends(get_platform_db),
    current_user=Depends(get_current_active_user),
):
    """
    Global search across the platform.

    Searches:
    - Navigation pages (client-side static)
    - Quick actions (client-side static)
    - Projects, Waves, Files (metadata only)
    - Users, Roles
    - Rules, Issues, Decisions
    - Oracle configs, ERP modules

    Does NOT search actual data records.
    """
    # Static results (pages + actions)
    static_results = _search_static(q)

    # Database results
    db_results = global_search(db=db, query=q, limit=limit)

    all_results = static_results + db_results

    return GlobalSearchResponse(
        query=q,
        total=len(all_results),
        results=all_results,
    )
