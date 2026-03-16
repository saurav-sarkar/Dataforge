"""
DFMiner — DML Guard (Dialect-Aware)
Validates that SQL is SELECT-only. Blocks INSERT, UPDATE, DELETE, DROP, etc.
Supports Oracle 12c+ WITH FUNCTION ... SELECT syntax for inline PL/SQL.
Supports Oracle BEGIN...END and PostgreSQL DO $$ blocks with interior DML scanning.
"""
import re
import logging

logger = logging.getLogger(__name__)

# ─── Oracle Fusion connector types ───────────────────────────────────────────

_ORACLE_TYPES = {"ORACLE_FUSION", "ORACLE_DB", "ORACLE_EBS"}

# Statements that MUST always be blocked (standalone DML/DDL)
_BLOCKED_STANDALONE = [
    r"\bINSERT\b",
    r"\bUPDATE\b",
    r"\bDELETE\b",
    r"\bDROP\b",
    r"\bCREATE\b",
    r"\bALTER\b",
    r"\bTRUNCATE\b",
    r"\bMERGE\b",
    r"\bGRANT\b",
    r"\bREVOKE\b",
    r"\bEXEC\b",
    r"\bEXECUTE\b",
    r"\bCALL\b",
    r"\bCOMMIT\b",
    r"\bROLLBACK\b",
    r"\bSAVEPOINT\b",
    r"\bLOCK\b",
    r"\bSET\b",
]

_BLOCKED_STANDALONE_PATTERN = re.compile("|".join(_BLOCKED_STANDALONE), re.IGNORECASE)

# Dangerous DML/DDL — blocked even inside procedural blocks
_DANGEROUS_PATTERNS = [
    r"\bDROP\b", r"\bCREATE\b", r"\bALTER\b", r"\bTRUNCATE\b",
    r"\bGRANT\b", r"\bREVOKE\b", r"\bINSERT\b", r"\bUPDATE\b",
    r"\bDELETE\b", r"\bMERGE\b",
]

# Detect WITH FUNCTION ... pattern (Oracle 12c+)
_WITH_FUNCTION_RE = re.compile(r"^\s*WITH\s+FUNCTION\b", re.IGNORECASE)

# Detect Oracle BEGIN...END blocks
_BEGIN_END_RE = re.compile(r"\bBEGIN\b([\s\S]*)\bEND\b", re.IGNORECASE)

# Detect PostgreSQL DO $$ ... $$ blocks
_DO_BLOCK_RE = re.compile(r"\bDO\b\s*\$\$?([\s\S]*?)\$\$?", re.IGNORECASE)


class DMLGuardError(Exception):
    """Raised when SQL contains blocked DML/DDL statements."""

    def __init__(self, blocked_keyword: str):
        self.blocked_keyword = blocked_keyword
        super().__init__(
            f"SQL contains blocked statement: {blocked_keyword}. "
            "Only SELECT queries are allowed."
        )


def _strip_comments(sql: str) -> str:
    """Remove SQL comments (single-line and multi-line)."""
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    sql = re.sub(r"--.*$", " ", sql, flags=re.MULTILINE)
    return sql


def _strip_string_literals(sql: str) -> str:
    """Replace string literals with placeholders so keywords inside strings are ignored."""
    return re.sub(r"'[^']*'", "''", sql)


def _scan_block_interior(body: str) -> str | None:
    """Check if a procedural block body contains dangerous DML/DDL."""
    for pattern in _DANGEROUS_PATTERNS:
        m = re.search(pattern, body, re.IGNORECASE)
        if m:
            return m.group(0).upper()
    return None


def validate_sql(sql: str, connector_type: str | None = None) -> None:
    """
    Validate that SQL is a SELECT query.

    Raises DMLGuardError if the SQL contains any blocked keyword
    outside of comments and string literals.

    Dialect-aware handling:
    - WITH FUNCTION ... SELECT (Oracle 12c+) is allowed
    - BEGIN...END blocks (Oracle): allowed if interior is read-only
    - DO $$ ... $$ blocks (PostgreSQL): allowed if interior is read-only
    - All dialects: standalone DML/DDL is always blocked
    """
    if not sql or not sql.strip():
        raise DMLGuardError("EMPTY")

    cleaned = _strip_comments(sql)
    cleaned = _strip_string_literals(cleaned)
    stripped = cleaned.strip()
    ct = connector_type or "ORACLE_FUSION"

    # ─── Allow WITH FUNCTION ... SELECT (Oracle 12c+ inline PL/SQL) ────────
    if _WITH_FUNCTION_RE.match(stripped):
        if not re.search(r"\bSELECT\b", stripped, re.IGNORECASE):
            raise DMLGuardError(
                "WITH_FUNCTION_NO_SELECT — WITH FUNCTION must end with a SELECT statement"
            )
        blocked = _scan_block_interior(stripped)
        if blocked:
            logger.warning("DML Guard blocked WITH FUNCTION containing: %s", blocked)
            raise DMLGuardError(blocked)
        logger.debug("DML Guard: WITH FUNCTION query passed validation")
        return

    # ─── Oracle: Allow BEGIN...END blocks with read-only interior ──────────
    if ct in _ORACLE_TYPES:
        begin_match = _BEGIN_END_RE.search(stripped)
        if begin_match:
            interior_blocked = _scan_block_interior(begin_match.group(1))
            if interior_blocked:
                logger.warning(
                    "DML Guard blocked Oracle BEGIN...END containing: %s",
                    interior_blocked,
                )
                raise DMLGuardError(interior_blocked)
            # Block is read-only — allow. Check rest outside the block.
            outside = _BEGIN_END_RE.sub(" ", stripped)
            outside_match = _BLOCKED_STANDALONE_PATTERN.search(outside)
            if outside_match:
                keyword = outside_match.group(0).upper()
                logger.warning("DML Guard blocked SQL outside BEGIN...END: %s", keyword)
                raise DMLGuardError(keyword)
            logger.debug("DML Guard: Oracle BEGIN...END block passed validation")
            return

    # ─── PostgreSQL: Allow DO $$ blocks with read-only interior ───────────
    if ct == "POSTGRESQL":
        do_match = _DO_BLOCK_RE.search(stripped)
        if do_match:
            interior_blocked = _scan_block_interior(do_match.group(1))
            if interior_blocked:
                logger.warning(
                    "DML Guard blocked PostgreSQL DO block containing: %s",
                    interior_blocked,
                )
                raise DMLGuardError(interior_blocked)
            # Block is read-only — allow. Check rest outside the block.
            outside = _DO_BLOCK_RE.sub(" ", stripped)
            outside_match = _BLOCKED_STANDALONE_PATTERN.search(outside)
            if outside_match:
                keyword = outside_match.group(0).upper()
                logger.warning("DML Guard blocked SQL outside DO block: %s", keyword)
                raise DMLGuardError(keyword)
            logger.debug("DML Guard: PostgreSQL DO block passed validation")
            return

    # ─── Standard validation (all dialects) ───────────────────────────────
    # Block BEGIN for non-Oracle (no procedural block support)
    if ct not in _ORACLE_TYPES and re.search(r"\bBEGIN\b", stripped, re.IGNORECASE):
        raise DMLGuardError("BEGIN")

    match = _BLOCKED_STANDALONE_PATTERN.search(cleaned)
    if match:
        keyword = match.group(0).upper()
        logger.warning("DML Guard blocked SQL containing: %s", keyword)
        raise DMLGuardError(keyword)

    # Must start with SELECT or WITH (CTEs)
    if not re.match(r"^\s*(SELECT|WITH)\b", stripped, re.IGNORECASE):
        # Allow EXPLAIN for PostgreSQL / MySQL / MSSQL
        if ct != "ORACLE_FUSION" and re.match(r"^\s*EXPLAIN\b", stripped, re.IGNORECASE):
            logger.debug("DML Guard: EXPLAIN query passed validation")
            return
        raise DMLGuardError("NON-SELECT")

    logger.debug("DML Guard: SQL passed validation")
