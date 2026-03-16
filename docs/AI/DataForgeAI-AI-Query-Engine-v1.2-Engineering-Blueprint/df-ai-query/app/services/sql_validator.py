import re
from typing import Tuple, List, Optional

BLOCKED = [
    "insert", "update", "delete", "merge", "alter", "drop", "truncate", "create", "grant", "revoke"
]

def _has_blocked_keyword(sql: str) -> Optional[str]:
    s = re.sub(r"\s+", " ", sql.strip()).lower()
    for kw in BLOCKED:
        # match word boundary
        if re.search(rf"\b{re.escape(kw)}\b", s):
            return kw
    return None

def _inject_limit(sql: str, max_rows: int) -> str:
    s = sql.strip().rstrip(";")
    lower = s.lower()
    # if LIMIT already present, keep it
    if re.search(r"\blimit\s+\d+\b", lower):
        return s + ";"
    # If it's a SELECT, add LIMIT at end
    return f"{s}\nLIMIT {int(max_rows)};"


def validate_and_sanitize_sql(sql: str, max_rows: Optional[int]) -> Tuple[bool, Optional[str], List[str], List[str]]:
    issues: List[str] = []
    warnings: List[str] = []

    if not sql or not sql.strip():
        return False, None, ["SQL is empty"], warnings

    # Must start with SELECT or WITH (CTE)
    stripped = sql.strip().lower()
    if not (stripped.startswith("select") or stripped.startswith("with")):
        issues.append("Only SELECT queries are allowed.")
        return False, None, issues, warnings

    blocked = _has_blocked_keyword(sql)
    if blocked:
        issues.append(f"Blocked keyword detected: {blocked}")
        return False, None, issues, warnings

    safe_sql = sql.strip()
    limit = max_rows if max_rows is not None else None
    if limit is None:
        # default is injected by policy later; keep query as is
        limit = None

    # Heuristic full scan warning: no WHERE and no LIMIT (before injection)
    if " where " not in " " + safe_sql.lower() + " " and " limit " not in " " + safe_sql.lower() + " ":
        warnings.append("Query has no WHERE/LIMIT; may cause full scan.")

    # Always enforce a limit in this blueprint
    enforced_limit = max_rows if max_rows is not None else 5000
    safe_sql = _inject_limit(safe_sql, enforced_limit)

    return True, safe_sql, issues, warnings
