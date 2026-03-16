import json
from __future__ import annotations
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from sqlalchemy import text

def ingest_training_docs(db: Session, docs: List[Dict[str, Any]], mode: str = "upsert") -> int:
    """Ingest training docs into df_ai_embeddings (text + metadata).

    v1.2 blueprint:
    - Stores docs for retrieval
    - Embedding generation is intentionally left as a plug-in (choose your embedding provider)
    """
    if not docs:
        return 0

    if mode == "replace":
        db.execute(text("TRUNCATE TABLE df_ai_embeddings;"))

    ingested = 0
    for d in docs:
        doc_type = (d.get("doc_type") or "template_doc").strip()
        doc_id = (d.get("doc_id") or f"doc:{ingested}").strip()
        txt = (d.get("text") or "").strip()
        if not txt:
            continue
        meta = d.get("metadata") or {}
        db.execute(
            text("""INSERT INTO df_ai_embeddings (doc_type, doc_id, text, metadata)
                    VALUES (:doc_type, :doc_id, :text, :metadata::jsonb)"""),
            {"doc_type": doc_type, "doc_id": doc_id, "text": txt, "metadata": json.dumps(meta)},
        )
        ingested += 1

    db.commit()
    return ingested
