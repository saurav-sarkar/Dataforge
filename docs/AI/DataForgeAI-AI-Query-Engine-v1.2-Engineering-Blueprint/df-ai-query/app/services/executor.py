from sqlalchemy.orm import Session
from sqlalchemy import text

def execute_sql(db: Session, sql: str):
    """Execute SELECT safely. v1.2 uses direct DB execution.
    For production, prefer routing to DFMiner executor or a dedicated read-only replica.
    """
    result = db.execute(text(sql))
    rows = result.fetchall()
    cols = list(result.keys())
    # Convert to plain lists for JSON
    return cols, [list(r) for r in rows]
