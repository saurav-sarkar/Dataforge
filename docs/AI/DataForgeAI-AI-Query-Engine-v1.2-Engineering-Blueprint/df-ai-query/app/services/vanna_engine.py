from __future__ import annotations
from typing import Tuple, List, Any, Dict
from app.core.config import settings

# NOTE: This blueprint keeps Vanna integration as a plug-in wrapper.
# If you add `vanna` to requirements, implement real providers here.
#
# Recommended pattern:
# - Create a Vanna instance with your chosen LLM provider
# - Provide schema & training docs
# - Use generate_sql(question) / ask(question) style calls

def generate_sql_with_vanna(question: str, context: Dict[str, Any]) -> Tuple[str, str, float, List[str]]:
    mode = (settings.DF_AI_VANNA_MODE or "mock").lower()

    # v1.2 default: mock mode returns a safe template-like SQL for demonstration.
    if mode == "mock":
        sql = "SELECT 1 AS demo_result"
        explanation = "Mock mode: returns a demo query. Configure DF_AI_VANNA_MODE for real generation."
        return sql, explanation, 0.2, ["Mock mode active"]

    # Placeholders for real integrations (to be implemented in v1.3+):
    # - openai / azure_openai / ollama
    raise NotImplementedError(
        f"Vanna mode '{mode}' is not implemented in this blueprint. Use DF_AI_VANNA_MODE=mock."
    )

def explain_sql(sql: str) -> dict:
    # Lightweight heuristic explainer; replace with SQL parser in v1.3
    s = sql.strip().lower()
    tables = []
    if " from " in s:
        # naive extraction
        after_from = s.split(" from ", 1)[1]
        table_token = after_from.strip().split()[0].strip(",;")
        tables = [table_token]
    summary = "Explainer (heuristic): identifies primary table after FROM."
    return {
        "tables_used": tables,
        "columns_used": [],
        "filters": [],
        "joins": [],
        "summary": summary,
    }
