"""
Week 26 — Users & Roles Page: Wire to Backend Unit Tests

~10 tests across 3 classes:
- TestUserRoutes (5): Key user endpoints registered (list, create, login, me, statistics)
- TestRoleRoutes (3): Key role endpoints registered (list, create, statistics)
- TestRouterIntegration (2): Users + Roles routers included in api/v1/router.py

Pattern: AST parsing for routes, no Docker deps.
"""
import ast
from pathlib import Path

import pytest

# ── Helpers ──────────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent.parent


def _parse_decorators(filepath: Path) -> list[str]:
    """Extract route decorator strings from a FastAPI endpoint file via AST."""
    source = filepath.read_text(encoding="utf-8")
    tree = ast.parse(source)
    routes = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                    method = dec.func.attr
                    if method in ("get", "post", "put", "delete", "patch"):
                        if dec.args and isinstance(dec.args[0], ast.Constant):
                            routes.append(f"{method.upper()} {dec.args[0].value}")
    return routes


def _parse_router_includes(filepath: Path) -> list[str]:
    """Extract module names from include_router() calls in router.py via AST."""
    source = filepath.read_text(encoding="utf-8")
    tree = ast.parse(source)
    includes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and node.func.attr == "include_router":
                if node.args:
                    arg = node.args[0]
                    if isinstance(arg, ast.Attribute):
                        includes.append(arg.value.id if isinstance(arg.value, ast.Name) else "")
    return includes


# ═══════════════════════════════════════════════════════════════════════════════
# 1. TestUserRoutes (5 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestUserRoutes:
    """Test key user endpoints are registered."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "users.py"
        )

    def test_list_users_route(self):
        assert "GET " in self.routes

    def test_create_user_route(self):
        assert "POST " in self.routes

    def test_login_route(self):
        assert "POST /login" in self.routes

    def test_me_route(self):
        assert "GET /me" in self.routes

    def test_statistics_route(self):
        assert "GET /statistics/overview" in self.routes


# ═══════════════════════════════════════════════════════════════════════════════
# 2. TestRoleRoutes (3 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestRoleRoutes:
    """Test key role endpoints are registered."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.routes = _parse_decorators(
            ROOT / "api" / "v1" / "endpoints" / "roles.py"
        )

    def test_list_roles_route(self):
        assert "GET " in self.routes

    def test_create_role_route(self):
        assert "POST " in self.routes

    def test_statistics_route(self):
        assert "GET /statistics/overview" in self.routes


# ═══════════════════════════════════════════════════════════════════════════════
# 3. TestRouterIntegration (2 tests)
# ═══════════════════════════════════════════════════════════════════════════════


class TestRouterIntegration:
    """Test Users + Roles routers are included in the main api/v1/router.py."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.includes = _parse_router_includes(
            ROOT / "api" / "v1" / "router.py"
        )

    def test_users_router_included(self):
        assert "users" in self.includes, f"users not in includes: {self.includes}"

    def test_roles_router_included(self):
        assert "roles" in self.includes, f"roles not in includes: {self.includes}"
