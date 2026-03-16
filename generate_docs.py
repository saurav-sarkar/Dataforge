#!/usr/bin/env python3
"""
DataForge AI - Documentation Generator

Generates project reference docs (overwritten each run) into docs/generated/:
  1. project-structure.md   — File/folder tree
  2. database-schema.json   — Dual-DB schema (Platform + Client Data) as JSON
     database-schema.md     — Dual-DB schema as Markdown
  3. openapi-spec.json      — Live OpenAPI specification

Usage:
    python generate_docs.py              # Generate all
    python generate_docs.py tree         # Project structure only
    python generate_docs.py schema       # Database schema only
    python generate_docs.py api          # OpenAPI spec only
    python generate_docs.py tree api     # Multiple targets
"""

import json
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

# ─── Configuration ──────────────────────────────────────────────────────────

ROOT_DIR = Path(__file__).resolve().parent
DOCS_DIR = ROOT_DIR / "docs" / "generated"

# Output paths (always overwritten)
TREE_OUTPUT = DOCS_DIR / "project-structure.md"
SCHEMA_JSON = DOCS_DIR / "database-schema.json"
SCHEMA_MD = DOCS_DIR / "database-schema.md"
API_OUTPUT = DOCS_DIR / "openapi-spec.json"

# Tree ignore rules
IGNORE_FOLDERS = {
    ".git", ".idea", ".claude", ".vscode",
    "node_modules", "__pycache__", "venv", ".venv",
}
IGNORE_EXTENSIONS = {
    ".zip", ".bak", ".log", ".tmp",
    ".1py", ".2py", ".3py", ".4py",
}

# Dual-database configurations
DATABASES = {
    "platform": {
        "label": "Platform DB",
        "description": "Metadata, configs, users, projects, waves, rules, audit, governance",
        "host_env": "PLATFORM_DB_HOST",
        "port_env": "PLATFORM_DB_PORT",
        "name_env": "PLATFORM_DB_NAME",
        "user_env": "PLATFORM_DB_USER",
        "pass_env": "PLATFORM_DB_PASSWORD",
        "defaults": {
            "host": "localhost",
            "port": 5432,
            "database": "dataforge_platform",
            "user": "dataforge",
            "password": "dataforge_secure_password_change_me",
        },
    },
    "clientdata": {
        "label": "Client Data DB",
        "description": "Customer/vendor/HCM data tables (isolated)",
        "host_env": "CLIENTDATA_DB_HOST",
        "port_env": "CLIENTDATA_DB_PORT",
        "name_env": "CLIENTDATA_DB_NAME",
        "user_env": "CLIENTDATA_DB_USER",
        "pass_env": "CLIENTDATA_DB_PASSWORD",
        "defaults": {
            "host": "localhost",
            "port": 5433,
            "database": "dataforge_clientdata",
            "user": "dataforge_client",
            "password": "client_secure_password_change_me",
        },
    },
}

# ─── Helpers ────────────────────────────────────────────────────────────────


def _load_env() -> None:
    """Load .env file if python-dotenv is available."""
    try:
        from dotenv import load_dotenv
        env_path = ROOT_DIR / ".env"
        if env_path.exists():
            load_dotenv(env_path)
    except ImportError:
        pass


def _db_config(db_key: str) -> dict:
    """Return connection params for a given database key."""
    db = DATABASES[db_key]
    d = db["defaults"]
    return {
        "host": os.environ.get(db["host_env"], d["host"]),
        "port": int(os.environ.get(db["port_env"], str(d["port"]))),
        "database": os.environ.get(db["name_env"], d["database"]),
        "user": os.environ.get(db["user_env"], d["user"]),
        "password": os.environ.get(db["pass_env"], d["password"]),
    }


def _ensure_docs_dir() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)


# ═══════════════════════════════════════════════════════════════════════════
# 1. PROJECT STRUCTURE (replaces generate-tree.ps1)
# ═══════════════════════════════════════════════════════════════════════════


def generate_tree() -> None:
    """Generate a file-tree view of the project and save as markdown."""
    print("[tree] Generating project structure...")

    lines: List[str] = [
        "## Repository Structure",
        "",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "```text",
        ROOT_DIR.name,
    ]

    def _walk(path: Path, prefix: str = "") -> None:
        try:
            entries = sorted(
                path.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower()),
            )
        except PermissionError:
            return

        items = []
        for item in entries:
            if item.name in IGNORE_FOLDERS:
                continue
            if item.is_file() and item.suffix in IGNORE_EXTENSIONS:
                continue
            items.append(item)

        for i, item in enumerate(items):
            is_last = i == len(items) - 1
            connector = "+-- " if is_last else "|-- "
            lines.append(f"{prefix}{connector}{item.name}")

            if item.is_dir():
                extension = "    " if is_last else "|   "
                _walk(item, prefix + extension)

    _walk(ROOT_DIR)
    lines.append("```")

    _ensure_docs_dir()
    TREE_OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"  Saved: {TREE_OUTPUT.relative_to(ROOT_DIR)}")


# ═══════════════════════════════════════════════════════════════════════════
# 2. DATABASE SCHEMA — Dual DB (replaces extract_schema.py)
# ═══════════════════════════════════════════════════════════════════════════


def _extract_one_db(cfg: dict) -> Dict[str, Any]:
    """Connect to a single PostgreSQL database and extract its public schema."""
    import psycopg2

    conn = psycopg2.connect(**cfg)
    cur = conn.cursor()

    schema: Dict[str, Any] = {
        "database": cfg["database"],
        "host": cfg["host"],
        "port": cfg["port"],
        "tables": [],
    }

    cur.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """)
    tables = [row[0] for row in cur.fetchall()]

    for table_name in tables:
        tbl: Dict[str, Any] = {
            "name": table_name,
            "columns": [],
            "indexes": [],
            "foreign_keys": [],
            "primary_key": None,
        }

        # Columns
        cur.execute("""
            SELECT column_name, data_type, character_maximum_length,
                   numeric_precision, numeric_scale, is_nullable,
                   column_default, ordinal_position
            FROM information_schema.columns
            WHERE table_name = %s
            ORDER BY ordinal_position;
        """, (table_name,))
        for c in cur.fetchall():
            tbl["columns"].append({
                "name": c[0], "type": c[1], "max_length": c[2],
                "numeric_precision": c[3], "numeric_scale": c[4],
                "nullable": c[5] == "YES", "default": c[6], "position": c[7],
            })

        # Primary Key
        cur.execute("""
            SELECT a.attname
            FROM pg_index i
            JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
            WHERE i.indrelid = %s::regclass AND i.indisprimary;
        """, (table_name,))
        pk = [row[0] for row in cur.fetchall()]
        if pk:
            tbl["primary_key"] = pk

        # Indexes
        cur.execute("""
            SELECT indexname, indexdef
            FROM pg_indexes
            WHERE tablename = %s AND schemaname = 'public';
        """, (table_name,))
        for idx in cur.fetchall():
            tbl["indexes"].append({"name": idx[0], "definition": idx[1]})

        # Foreign Keys
        cur.execute("""
            SELECT tc.constraint_name, kcu.column_name,
                   ccu.table_name, ccu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
                ON tc.constraint_name = kcu.constraint_name
                AND tc.table_schema = kcu.table_schema
            JOIN information_schema.constraint_column_usage ccu
                ON ccu.constraint_name = tc.constraint_name
                AND ccu.table_schema = tc.table_schema
            WHERE tc.table_name = %s
                AND tc.constraint_type = 'FOREIGN KEY'
                AND tc.table_schema = 'public';
        """, (table_name,))
        for fk in cur.fetchall():
            tbl["foreign_keys"].append({
                "constraint_name": fk[0], "column": fk[1],
                "references_table": fk[2], "references_column": fk[3],
            })

        # Row Count
        try:
            cur.execute(f'SELECT COUNT(*) FROM "{table_name}";')
            tbl["row_count"] = cur.fetchone()[0]
        except Exception:
            conn.rollback()
            tbl["row_count"] = None

        schema["tables"].append(tbl)

    cur.close()
    conn.close()
    return schema


def _db_summary(schema: Dict[str, Any]) -> str:
    """One-line summary of a database schema."""
    t = len(schema["tables"])
    c = sum(len(tbl["columns"]) for tbl in schema["tables"])
    i = sum(len(tbl["indexes"]) for tbl in schema["tables"])
    f = sum(len(tbl["foreign_keys"]) for tbl in schema["tables"])
    return f"{t} tables, {c} columns, {i} indexes, {f} foreign keys"


def _schema_section_md(schema: Dict[str, Any], db_label: str, db_desc: str) -> List[str]:
    """Generate markdown lines for one database's schema."""
    lines: List[str] = [
        f"# {db_label}",
        "",
        f"_{db_desc}_",
        "",
        f"**Database:** {schema['database']}  ",
        f"**Host:** {schema['host']}:{schema['port']}  ",
        f"**Tables:** {len(schema['tables'])}",
        "",
        "---",
        "",
        "## Table of Contents",
        "",
    ]

    for tbl in schema["tables"]:
        anchor = tbl["name"].lower().replace("_", "-")
        lines.append(f"- [{tbl['name']}](#{anchor})")

    lines.extend(["", "---", ""])

    for tbl in schema["tables"]:
        lines.append(f"## {tbl['name']}")
        lines.append("")
        lines.append(f"**Columns:** {len(tbl['columns'])}  ")
        lines.append(f"**Indexes:** {len(tbl['indexes'])}  ")
        lines.append(f"**Foreign Keys:** {len(tbl['foreign_keys'])}  ")
        rc = tbl.get("row_count")
        lines.append(f"**Row Count:** {rc if rc is not None else 'Unknown'}")
        lines.append("")

        if tbl["primary_key"]:
            lines.append(f"**Primary Key:** `{', '.join(tbl['primary_key'])}`")
            lines.append("")

        # Columns
        lines.append("### Columns")
        lines.append("")
        lines.append("| Column | Type | Length | Precision | Scale | Nullable | Default |")
        lines.append("|--------|------|--------|-----------|-------|----------|----------|")
        for col in tbl["columns"]:
            nullable = "YES" if col["nullable"] else "NO"
            lines.append(
                f"| `{col['name']}` "
                f"| {col['type']} "
                f"| {col['max_length'] or '-'} "
                f"| {col['numeric_precision'] or '-'} "
                f"| {col['numeric_scale'] or '-'} "
                f"| {nullable} "
                f"| {col['default'] or '-'} |"
            )
        lines.append("")

        # Foreign Keys
        if tbl["foreign_keys"]:
            lines.append("### Foreign Keys")
            lines.append("")
            lines.append("| Column | References |")
            lines.append("|--------|------------|")
            for fk in tbl["foreign_keys"]:
                lines.append(
                    f"| `{fk['column']}` "
                    f"| `{fk['references_table']}.{fk['references_column']}` |"
                )
            lines.append("")

        # Indexes
        if tbl["indexes"]:
            lines.append("### Indexes")
            lines.append("")
            for idx in tbl["indexes"]:
                lines.append(f"- **{idx['name']}**")
                lines.append(f"  ```sql\n  {idx['definition']}\n  ```")
                lines.append("")

        lines.append("---")
        lines.append("")

    # Summary
    total_cols = sum(len(t["columns"]) for t in schema["tables"])
    total_idx = sum(len(t["indexes"]) for t in schema["tables"])
    total_fks = sum(len(t["foreign_keys"]) for t in schema["tables"])
    total_rows = sum(t.get("row_count", 0) or 0 for t in schema["tables"])

    lines.append("## Summary Statistics")
    lines.append("")
    lines.append(f"- **Total Tables:** {len(schema['tables'])}")
    lines.append(f"- **Total Columns:** {total_cols}")
    lines.append(f"- **Total Indexes:** {total_idx}")
    lines.append(f"- **Total Foreign Keys:** {total_fks}")
    lines.append(f"- **Total Rows:** {total_rows:,}")
    lines.append("")
    lines.append("### Table Sizes")
    lines.append("")
    lines.append("| Table | Columns | Rows |")
    lines.append("|-------|---------|------|")
    for tbl in sorted(schema["tables"], key=lambda t: t.get("row_count", 0) or 0, reverse=True):
        rc = tbl.get("row_count")
        row_str = f"{rc:,}" if isinstance(rc, int) else "Unknown"
        lines.append(f"| {tbl['name']} | {len(tbl['columns'])} | {row_str} |")

    return lines


def generate_schema() -> None:
    """Extract both Platform and Client Data DB schemas, save as JSON + Markdown."""
    print("[schema] Generating dual-database schema...")

    combined: Dict[str, Any] = {
        "extracted_at": datetime.now().isoformat(),
        "databases": {},
    }
    md_lines: List[str] = [
        "# DataForge AI — Database Schema Report",
        "",
        f"**Extracted:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        "**Architecture:** Dual-database (Platform + Client Data)",
        "",
    ]

    for db_key, db_meta in DATABASES.items():
        label = db_meta["label"]
        desc = db_meta["description"]
        cfg = _db_config(db_key)

        print(f"  [{db_key}] Connecting to {cfg['database']} at {cfg['host']}:{cfg['port']}...")

        try:
            schema = _extract_one_db(cfg)
            combined["databases"][db_key] = schema
            summary = _db_summary(schema)
            print(f"  [{db_key}] {summary}")

            md_lines.append("")
            md_lines.append("=" * 80)
            md_lines.append("")
            md_lines.extend(_schema_section_md(schema, label, desc))
        except Exception as e:
            print(f"  [{db_key}] FAILED: {e}")
            combined["databases"][db_key] = {"error": str(e)}
            md_lines.append("")
            md_lines.append(f"# {label}")
            md_lines.append("")
            md_lines.append(f"**ERROR:** Could not connect — {e}")
            md_lines.append("")

    _ensure_docs_dir()

    # JSON
    with open(SCHEMA_JSON, "w", encoding="utf-8") as f:
        json.dump(combined, f, indent=2)
    print(f"  Saved: {SCHEMA_JSON.relative_to(ROOT_DIR)}")

    # Markdown
    SCHEMA_MD.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"  Saved: {SCHEMA_MD.relative_to(ROOT_DIR)}")


# ═══════════════════════════════════════════════════════════════════════════
# 3. OPENAPI SPEC (replaces complete-api-analysis-v2.ps1 + OpenAPIHelper.psm1)
# ═══════════════════════════════════════════════════════════════════════════


def generate_api_spec() -> None:
    """Fetch live OpenAPI spec from the running API server and save."""
    base_url = os.environ.get("API_BASE_URL", "http://localhost:8000")
    url = f"{base_url}/openapi.json"

    print(f"[api] Fetching OpenAPI spec from {url}...")

    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=15) as resp:
            spec = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"  ERROR: {e}")
        print(f"  Make sure the API server is running at {base_url}")
        return

    # Summary
    paths = spec.get("paths", {})
    endpoint_count = sum(
        len([m for m in methods if m in ("get", "post", "put", "patch", "delete")])
        for methods in paths.values()
    )
    info = spec.get("info", {})
    print(f"  OpenAPI {spec.get('openapi', '?')} | {info.get('title', '?')} v{info.get('version', '?')}")
    print(f"  Paths: {len(paths)}, Endpoints: {endpoint_count}")

    _ensure_docs_dir()
    with open(API_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2)
    print(f"  Saved: {API_OUTPUT.relative_to(ROOT_DIR)}")


# ═══════════════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════════════

GENERATORS = {
    "tree": generate_tree,
    "schema": generate_schema,
    "api": generate_api_spec,
}


def main() -> None:
    _load_env()

    print("=" * 60)
    print(" DataForge AI — Documentation Generator")
    print("=" * 60)

    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        sys.exit(0)

    targets = sys.argv[1:] if len(sys.argv) > 1 else list(GENERATORS.keys())

    unknown = [t for t in targets if t not in GENERATORS]
    if unknown:
        print(f"Unknown target(s): {', '.join(unknown)}")
        print(f"Available: {', '.join(GENERATORS.keys())}")
        sys.exit(1)

    print(f"Targets: {', '.join(targets)}")
    print(f"Output:  docs/generated/")
    print()

    results: Dict[str, bool] = {}
    for target in targets:
        try:
            GENERATORS[target]()
            results[target] = True
        except Exception as e:
            print(f"  FAILED: {e}")
            results[target] = False
        print()

    # Final summary
    print("=" * 60)
    for target, ok in results.items():
        status = "OK" if ok else "FAILED"
        print(f"  [{status}] {target}")
    print("=" * 60)


if __name__ == "__main__":
    main()
