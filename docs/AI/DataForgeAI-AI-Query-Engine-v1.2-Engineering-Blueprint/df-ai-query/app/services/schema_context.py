from __future__ import annotations
from sqlalchemy.orm import Session
from sqlalchemy import text

def build_schema_context(db: Session, question: str, user_id: str | None) -> dict:
    """Build a minimal context bundle.

    v1.2 blueprint:
    - Pulls top N embedding docs by keyword match (fallback)
    - In production: hybrid vector + keyword retrieval with RBAC filtering.
    """
    # Simple heuristic: pick likely identifiers from question
    tokens = [t.strip(",.()").lower() for t in question.split() if len(t) > 2]
    like = None
    if tokens:
        like = f"%{tokens[0]}%"
    docs = []
    try:
        if like:
            rows = db.execute(text(
                """SELECT doc_type, doc_id, text, metadata
                     FROM df_ai_embeddings
                    WHERE lower(text) LIKE :like
                    ORDER BY id DESC
                    LIMIT 8"""
            ), {"like": like}).mappings().all()
            docs = [dict(r) for r in rows]
    except Exception:
        # Context is optional; generator can still work in mock mode
        docs = []

    return {
        "user_id": user_id,
        "question": question,
        "retrieved_docs": docs,
        "constraints": {
            "select_only": True,
            "default_limit": 5000,
        },
    }
