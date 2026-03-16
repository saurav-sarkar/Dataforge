"""
Mention Deep Link Service — frontend URL generation for @mention navigation.

Generates deep-link URLs that navigate the DataForge frontend directly to
the exact location of an @mention across all 18 module/entity combinations.

Stateless — no DB dependency, can be used as a plain class.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════
# ROUTING TABLE — (module, entity_type) → URL template
# ════════════════════════════════════════════════════════════════

DEEP_LINK_ROUTES: dict[tuple[str, str], str] = {
    # Files module
    ("files", "file"):
        "/projects/{project_id}/files/{entity_id}"
        "?highlight=comment_{field_id}",
    ("files", "profiling"):
        "/projects/{project_id}/files/{entity_id}/profiling",

    # Cleansing module
    ("cleansing", "rule"):
        "/projects/{project_id}/cleansing/rules/{entity_id}",
    ("cleansing", "job"):
        "/projects/{project_id}/cleansing/jobs/{entity_id}",

    # Mapping module
    ("mapping", "mapping"):
        "/projects/{project_id}/mapping/{entity_id}",
    ("mapping", "execution"):
        "/projects/{project_id}/mapping/{parent_id}"
        "/executions/{entity_id}",

    # Oracle Fusion module
    ("oracle", "config"):
        "/settings/oracle/{entity_id}",
    ("oracle", "load_job"):
        "/projects/{project_id}/loads/{entity_id}",
    ("oracle", "reconciliation"):
        "/projects/{project_id}/loads/{parent_id}/reconciliation",

    # Governance module
    ("governance", "decision"):
        "/projects/{project_id}/governance/decisions/{entity_id}",
    ("governance", "issue"):
        "/projects/{project_id}/governance/issues/{entity_id}",
    ("governance", "sign_off"):
        "/projects/{project_id}/governance/sign-offs/{entity_id}",

    # Project module
    ("project", "project"):
        "/projects/{entity_id}?tab=comments",
    ("project", "wave"):
        "/projects/{project_id}/waves/{entity_id}",

    # Shoutouts module
    ("shoutouts", "shoutout"):
        "/shoutouts/{entity_id}",

    # Users module
    ("users", "user"):
        "/admin/users/{entity_id}",

    # Reports module
    ("reports", "report"):
        "/projects/{project_id}/reports/{entity_id}",

    # Dashboard module
    ("dashboard", "widget"):
        "/dashboard?project={project_id}&widget={entity_id}",
}


class MentionDeepLinkService:
    """Generates deep-link URLs for @mention navigation."""

    def generate_link(
        self,
        source_module: str,
        source_entity_type: str,
        project_id: Optional[str] = None,
        entity_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        field_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Generate a frontend deep-link URL for the given source context.

        Returns None if no route matches or required params are missing.
        """
        key = (source_module, source_entity_type)
        template = DEEP_LINK_ROUTES.get(key)

        if not template:
            logger.debug("No deep-link route for %s", key)
            return None

        # Build substitution map
        params = {
            "project_id": project_id or "",
            "entity_id": entity_id or "",
            "parent_id": parent_id or "",
            "field_id": field_id or "",
        }

        try:
            url = template.format(**params)
        except KeyError as e:
            logger.warning("Deep-link template missing param %s for %s", e, key)
            return None

        # Strip empty path segments that result from missing optional params
        url = url.replace("//", "/").rstrip("/")
        return url

    @staticmethod
    def list_routes() -> list[dict]:
        """List all available deep-link routes (for admin/debug)."""
        return [
            {
                "source_module": mod,
                "source_entity_type": etype,
                "url_template": tmpl,
            }
            for (mod, etype), tmpl in DEEP_LINK_ROUTES.items()
        ]
