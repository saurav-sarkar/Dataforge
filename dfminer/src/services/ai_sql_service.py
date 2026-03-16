"""
DFMiner — AI SQL Service
Generates and fixes SQL using LLM via AI Gateway.
Uses hybrid context: embedding-based RAG + schema cache for accurate SQL generation.
Dialect-aware: dynamically selects prompts based on connection's connector_type.
Tracks all queries in AI history for learning loop.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.core.config import settings
from src.models.ai_query import DFMinerAIQuery
from src.models.connection import DFMinerConnection
from src.services.schema_cache import schema_cache
from src.services.ai_dialect_prompts import (
    get_generate_prompt,
    get_fix_prompt,
    get_explain_prompt,
    get_dialect_label,
)
from src.services.vanna_engine import VannaEngineFactory

logger = logging.getLogger(__name__)


class AISQLService:
    """AI-powered SQL generation and fixing via AI Gateway."""

    def __init__(self, db: Session):
        self.db = db
        self._context_builder = None

    @property
    def context_builder(self):
        """Lazy-load SchemaContextBuilder to avoid circular imports."""
        if self._context_builder is None:
            from src.services.schema_context_builder import SchemaContextBuilder
            self._context_builder = SchemaContextBuilder(self.db)
        return self._context_builder

    def generate_sql(
        self,
        prompt: str,
        connection_id: str,
        user_id: str,
        table_hint: str | None = None,
    ) -> dict[str, Any]:
        """Generate SQL from a natural language prompt.

        When VANNA_ENABLED=true, uses Vanna's RAG pipeline (retrieve DDL/docs/Q-SQL
        pairs, then call LLM with rich context). Falls back to direct LLM on failure.
        When VANNA_ENABLED=false, uses the original direct LLM path.
        """
        if settings.VANNA_ENABLED:
            try:
                return self._generate_sql_vanna(prompt, connection_id, user_id, table_hint)
            except Exception as exc:
                logger.warning(
                    "Vanna SQL generation failed, falling back to direct LLM: %s", exc
                )
                # Fallback to direct LLM
        return self._generate_sql_direct(prompt, connection_id, user_id, table_hint)

    def _generate_sql_vanna(
        self,
        prompt: str,
        connection_id: str,
        user_id: str,
        table_hint: str | None = None,
    ) -> dict[str, Any]:
        """Generate SQL via Vanna's RAG pipeline.

        1. Create DFMinerVanna instance with connection context
        2. Call vn.generate_sql() — Vanna internally retrieves DDL/docs/Q-SQL, calls LLM
        3. Parse JSON response
        4. Record in AI query history
        """
        connector_type = self._get_connector_type(connection_id)

        vn = VannaEngineFactory.create(
            db=self.db,
            connection_id=connection_id,
            connector_type=connector_type,
        )

        response = vn.generate_sql(question=prompt)

        # Parse JSON from response (same handling as direct path)
        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            result = self._extract_json(response)
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI returned an unexpected response — please rephrase your question and try again",
                )

        parsed = {
            "sql": result.get("sql", ""),
            "explanation": result.get("explanation", ""),
            "tables_used": result.get("tables_used", []),
            "confidence": result.get("confidence", "medium"),
            "source": "vanna",
        }

        query_record = self._record_query(
            user_id=user_id,
            connection_id=connection_id,
            question=prompt,
            result=parsed,
            embedding_context="vanna_rag",
        )
        parsed["query_id"] = query_record.id

        return parsed

    def _generate_sql_direct(
        self,
        prompt: str,
        connection_id: str,
        user_id: str,
        table_hint: str | None = None,
    ) -> dict[str, Any]:
        """Generate SQL via direct LLM call (original path).

        Uses hybrid context: embedding-based RAG for relevant schema docs,
        plus direct schema cache for table hints.
        Dialect-aware: selects prompt based on connection's connector_type.
        """
        # Resolve dialect
        connector_type = self._get_connector_type(connection_id)
        dialect_label = get_dialect_label(connector_type)

        # Build context: try embedding-based first, fallback to schema cache
        embedding_context = self.context_builder.get_relevant_context(
            question=prompt,
            connection_id=connection_id,
            top_k=8,
        )
        schema_context = self._build_schema_context(connection_id, table_hint)

        # Combine both contexts
        if embedding_context:
            full_context = f"""Relevant schema documentation:
{embedding_context}

Available tables and columns:
{schema_context}"""
        else:
            full_context = f"""Available tables and columns:
{schema_context}"""

        user_message = f"""Generate a {dialect_label} SQL query for the following request:

{prompt}

{full_context}"""

        response = self._call_llm(get_generate_prompt(connector_type), user_message)

        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            result = self._extract_json(response)
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI returned an unexpected response — please rephrase your question and try again",
                )

        parsed = {
            "sql": result.get("sql", ""),
            "explanation": result.get("explanation", ""),
            "tables_used": result.get("tables_used", []),
            "confidence": result.get("confidence", "medium"),
            "source": "direct",
        }

        # Record in AI query history
        query_record = self._record_query(
            user_id=user_id,
            connection_id=connection_id,
            question=prompt,
            result=parsed,
            embedding_context=embedding_context,
        )
        parsed["query_id"] = query_record.id

        return parsed

    def fix_sql(
        self,
        sql: str,
        error_message: str,
        connection_id: str,
        user_id: str,
    ) -> dict[str, Any]:
        """Suggest a fix for a failed SQL query (dialect-aware)."""
        connector_type = self._get_connector_type(connection_id)
        dialect_label = get_dialect_label(connector_type)
        schema_context = self._build_schema_context(connection_id)

        user_message = f"""Fix this {dialect_label} SQL query that failed:

SQL:
{sql}

Error:
{error_message}

Available tables and columns:
{schema_context}"""

        response = self._call_llm(get_fix_prompt(connector_type), user_message)

        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            result = self._extract_json(response)
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI returned an unexpected response — please rephrase your question and try again",
                )

        return {
            "original_sql": sql,
            "fixed_sql": result.get("fixed_sql", ""),
            "explanation": result.get("explanation", ""),
            "changes_made": result.get("changes_made", []),
        }

    def explain_sql(
        self,
        sql: str,
        connection_id: str,
        user_id: str,
    ) -> dict[str, Any]:
        """Explain a SQL query in plain language (dialect-aware)."""
        connector_type = self._get_connector_type(connection_id)
        dialect_label = get_dialect_label(connector_type)
        schema_context = self._build_schema_context(connection_id)

        user_message = f"""Explain this {dialect_label} SQL query:

{sql}

Schema context:
{schema_context}"""

        response = self._call_llm(get_explain_prompt(connector_type), user_message)

        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            result = self._extract_json(response)
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI returned an unexpected response — please rephrase your question and try again",
                )

        return {
            "explanation": result.get("explanation", ""),
            "tables_referenced": result.get("tables_referenced", []),
            "operations": result.get("operations", []),
        }

    def _build_schema_context(
        self,
        connection_id: str,
        table_hint: str | None = None,
    ) -> str:
        """Build schema context string from cached schema metadata."""
        lines: list[str] = []

        # Get cached tables
        tables_data, _ = schema_cache.get_tables(connection_id)
        if not tables_data:
            return "(No schema metadata available — generating best-effort SQL)"

        tables = tables_data

        # If there's a table hint, prioritize matching tables
        if table_hint:
            hint_upper = table_hint.upper()
            tables = sorted(
                tables,
                key=lambda t: (0 if hint_upper in t.get("table_name", "").upper() else 1),
            )

        # Limit context to top 50 tables to avoid token limits
        for table in tables[:50]:
            tname = table.get("table_name", "?")
            module = table.get("module", "")
            lines.append(f"- {tname} ({module})")

            # Include columns if we have them cached
            cols_data = schema_cache.get_columns(connection_id, tname)
            if cols_data:
                for col in cols_data[:20]:
                    cname = col.get("column_name", "?")
                    ctype = col.get("data_type", "?")
                    lines.append(f"    {cname} {ctype}")

        return "\n".join(lines) if lines else "(No tables found)"

    def _record_query(
        self,
        user_id: str,
        connection_id: str,
        question: str,
        result: dict[str, Any],
        embedding_context: str | None = None,
    ) -> DFMinerAIQuery:
        """Record an AI query in the history table."""
        context_docs = None
        if embedding_context:
            context_docs = {"embedding_context_length": len(embedding_context)}

        record = DFMinerAIQuery(
            user_id=user_id,
            connection_id=connection_id,
            question=question,
            generated_sql=result.get("sql"),
            explanation=result.get("explanation"),
            tables_used=result.get("tables_used"),
            confidence=result.get("confidence", "medium"),
            status="generated",
            context_docs=context_docs,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def update_query_execution(
        self,
        query_id: str,
        executed_sql: str | None = None,
        rows_returned: int | None = None,
        execution_time_ms: int | None = None,
        query_status: str = "executed",
    ) -> None:
        """Update a query record after execution."""
        record = self.db.query(DFMinerAIQuery).get(query_id)
        if record:
            if executed_sql:
                record.executed_sql = executed_sql
            if rows_returned is not None:
                record.rows_returned = rows_returned
            if execution_time_ms is not None:
                record.execution_time_ms = execution_time_ms
            record.status = query_status
            self.db.flush()

    def _call_llm(self, system_prompt: str, user_message: str) -> str:
        """Call the AI Gateway with a chat completion request."""
        url = f"{settings.AI_GATEWAY_BASE_URL}/{settings.AI_GATEWAY_API_VERSION}/chat/completions"

        payload = {
            "model": "openai/gpt-4o",
            "max_tokens": 2000,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        }

        headers = {
            "Content-Type": "application/json",
            "x-api-key": settings.AI_GATEWAY_VK_DFMINER,
        }

        try:
            with httpx.Client(timeout=settings.AI_GATEWAY_TIMEOUT) as client:
                resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
        except httpx.TimeoutException:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="AI request timed out — try a simpler question or try again shortly",
            )
        except httpx.HTTPStatusError as e:
            sc = e.response.status_code
            logger.error("AI Gateway error: %s %s", sc, e.response.text[:500])
            if sc == 401 or sc == 403:
                detail = "AI service authentication failed — API key may be expired or invalid"
            elif sc == 429:
                detail = "AI service rate limit reached — please wait a moment and try again"
            elif sc >= 500:
                detail = "AI service is temporarily unavailable — please try again in a moment"
            else:
                detail = f"AI service returned an error ({sc}) — please try again"
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=detail,
            )
        except httpx.ConnectError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI service is not reachable — ensure the AI Gateway is running",
            )

        data = resp.json()
        choices = data.get("choices", [])
        if not choices:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI returned an empty response — please try again",
            )

        return choices[0].get("message", {}).get("content", "")

    def _get_connector_type(self, connection_id: str) -> str | None:
        """Look up the connector_type for a connection."""
        conn = self.db.query(DFMinerConnection).filter(
            DFMinerConnection.id == connection_id
        ).first()
        return conn.connector_type if conn else None

    @staticmethod
    def parse_sql_structure(sql: str, connector_type: str | None = None) -> dict[str, Any]:
        """Parse SQL into a structured representation.

        Extracts tables, columns, joins, filters, group by, order by, etc.
        Used by the /ai/explain endpoint for structured explanation.
        """
        clean = re.sub(r"--[^\n]*", "", sql)
        clean = re.sub(r"/\*.*?\*/", "", clean, flags=re.DOTALL)
        clean_upper = clean.upper()
        normalized = " ".join(clean.split())

        structure: dict[str, Any] = {
            "tables": [],
            "columns": [],
            "joins": [],
            "filters": [],
            "group_by": [],
            "order_by": [],
            "has_subquery": False,
            "has_aggregation": False,
            "row_limit": None,
        }

        # Tables (FROM + JOIN)
        tables: list[str] = []
        for m in re.finditer(r"\bFROM\s+(\w+)|\bJOIN\s+(\w+)", normalized, re.IGNORECASE):
            t = (m.group(1) or m.group(2)).upper()
            if t not in tables:
                tables.append(t)
        structure["tables"] = tables

        # SELECT columns
        sel_match = re.search(r"\bSELECT\s+(.*?)\bFROM\b", normalized, re.IGNORECASE | re.DOTALL)
        if sel_match:
            cols_text = sel_match.group(1).strip()
            if cols_text != "*":
                cols = [c.strip() for c in cols_text.split(",")]
                structure["columns"] = [c for c in cols if c]

        # JOIN conditions
        for m in re.finditer(
            r"((?:LEFT|RIGHT|INNER|OUTER|FULL|CROSS)?\s*JOIN\s+\w+(?:\s+\w+)?\s+ON\s+[^)]+?)(?=\s+(?:LEFT|RIGHT|INNER|OUTER|FULL|CROSS|WHERE|GROUP|ORDER|HAVING|$))",
            normalized, re.IGNORECASE,
        ):
            structure["joins"].append(m.group(1).strip())

        # WHERE filters
        where_match = re.search(
            r"\bWHERE\s+(.*?)(?:\bGROUP\b|\bORDER\b|\bHAVING\b|\bUNION\b|$)",
            normalized, re.IGNORECASE | re.DOTALL,
        )
        if where_match:
            where_text = where_match.group(1).strip()
            # Split on AND (top-level only)
            conditions = re.split(r"\bAND\b", where_text, flags=re.IGNORECASE)
            structure["filters"] = [c.strip() for c in conditions if c.strip()]

        # GROUP BY
        group_match = re.search(
            r"\bGROUP\s+BY\s+(.*?)(?:\bHAVING\b|\bORDER\b|\bUNION\b|$)",
            normalized, re.IGNORECASE,
        )
        if group_match:
            structure["group_by"] = [
                g.strip() for g in group_match.group(1).split(",") if g.strip()
            ]

        # ORDER BY
        order_match = re.search(
            r"\bORDER\s+BY\s+(.*?)(?:\bUNION\b|$)",
            normalized, re.IGNORECASE,
        )
        if order_match:
            structure["order_by"] = [
                o.strip() for o in order_match.group(1).split(",") if o.strip()
            ]

        # Subquery detection
        structure["has_subquery"] = "SELECT" in clean_upper[clean_upper.find("FROM") + 4:] if "FROM" in clean_upper else False

        # Aggregation detection
        agg_funcs = ["COUNT(", "SUM(", "AVG(", "MIN(", "MAX("]
        structure["has_aggregation"] = any(f in clean_upper for f in agg_funcs)

        # Row limit detection (all dialects)
        # Oracle: ROWNUM <= N
        rownum_match = re.search(r"ROWNUM\s*<=?\s*(\d+)", clean_upper)
        if rownum_match:
            structure["row_limit"] = int(rownum_match.group(1))
        # PostgreSQL/MySQL: LIMIT N
        if not structure["row_limit"]:
            limit_match = re.search(r"\bLIMIT\s+(\d+)", clean_upper)
            if limit_match:
                structure["row_limit"] = int(limit_match.group(1))
        # MSSQL: TOP N
        if not structure["row_limit"]:
            top_match = re.search(r"\bTOP\s+(\d+)", clean_upper)
            if top_match:
                structure["row_limit"] = int(top_match.group(1))
        # ANSI/Db2: FETCH FIRST N ROWS ONLY
        if not structure["row_limit"]:
            fetch_match = re.search(r"FETCH\s+FIRST\s+(\d+)\s+ROW", clean_upper)
            if fetch_match:
                structure["row_limit"] = int(fetch_match.group(1))

        return structure

    @staticmethod
    def _extract_json(text: str) -> dict | None:
        """Try to extract a JSON object from text that may contain markdown."""
        import re
        # Try to find JSON in code blocks
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        # Try to find raw JSON
        match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        return None
