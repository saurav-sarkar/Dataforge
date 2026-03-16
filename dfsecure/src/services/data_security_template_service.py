"""
DFSecure — Data Security Policy Template Service
Provides reusable templates for Oracle Fusion data security policies.
Templates are loaded from seed data JSON — no DB table needed since they're reference-only.
"""
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

SEED_DIR = Path(__file__).parent.parent.parent / "seed_data"


class DataSecurityTemplateService:
    """Service for data security policy templates (read-only, from JSON seed)."""

    _cache: list[dict] | None = None

    @classmethod
    def list_templates(cls, module: str | None = None, security_context: str | None = None) -> list[dict]:
        """List all data security templates with optional filters."""
        templates = cls._load()
        if module:
            templates = [t for t in templates if t.get("module", "").lower() == module.lower()]
        if security_context:
            templates = [t for t in templates if t.get("security_context", "").lower() == security_context.lower()]
        return templates

    @classmethod
    def get_template(cls, name: str) -> dict | None:
        """Get a single template by name."""
        templates = cls._load()
        for t in templates:
            if t["name"] == name:
                return t
        return None

    @classmethod
    def get_for_role(cls, role_code: str) -> list[dict]:
        """Get all templates applicable to a specific role code."""
        templates = cls._load()
        return [t for t in templates if role_code in t.get("applicable_roles", [])]

    @classmethod
    def get_security_contexts(cls) -> list[str]:
        """Get distinct security context types."""
        templates = cls._load()
        return sorted({t.get("security_context", "") for t in templates if t.get("security_context")})

    @classmethod
    def _load(cls) -> list[dict]:
        """Load templates from JSON seed file (cached)."""
        if cls._cache is not None:
            return cls._cache

        seed_file = SEED_DIR / "data_security_templates.json"
        if not seed_file.exists():
            logger.warning("Data security templates seed file not found: %s", seed_file)
            cls._cache = []
            return cls._cache

        cls._cache = json.loads(seed_file.read_text(encoding="utf-8"))
        return cls._cache

    @classmethod
    def clear_cache(cls):
        """Clear the template cache (useful for testing)."""
        cls._cache = None
