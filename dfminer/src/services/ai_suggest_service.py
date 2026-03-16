"""
DFMiner — AI Suggest Service
Generates follow-up query suggestions using hybrid approach:
1. Rule-based: detect tables used → suggest related tables/patterns
2. Corpus-based: find similar queries from training corpus
3. LLM-powered: creative suggestions from context

Returns a ranked list of suggestions with SQL snippets.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx
from sqlalchemy.orm import Session

from src.core.config import settings
from src.models.ai_training_corpus import DFMinerAITrainingCorpus
from src.services.fusion_catalog import detect_module, get_catalog_tables
from src.services.schema_cache import schema_cache

logger = logging.getLogger(__name__)

# Common Oracle Fusion related-table patterns
_RELATED_TABLES: dict[str, list[dict[str, str]]] = {
    "PO_HEADERS_ALL": [
        {"table": "PO_LINES_ALL", "hint": "Get line items for purchase orders",
         "join": "PO_HEADERS_ALL.PO_HEADER_ID = PO_LINES_ALL.PO_HEADER_ID"},
        {"table": "PO_DISTRIBUTIONS_ALL", "hint": "Get distributions for PO lines"},
        {"table": "AP_INVOICES_ALL", "hint": "Find invoices matched to these POs"},
    ],
    "AP_INVOICES_ALL": [
        {"table": "AP_INVOICE_LINES_ALL", "hint": "Get invoice line details",
         "join": "AP_INVOICES_ALL.INVOICE_ID = AP_INVOICE_LINES_ALL.INVOICE_ID"},
        {"table": "AP_SUPPLIERS", "hint": "Get supplier details for these invoices"},
        {"table": "AP_INVOICE_PAYMENTS_ALL", "hint": "Get payment details"},
    ],
    "HZ_PARTIES": [
        {"table": "HZ_PARTY_SITES", "hint": "Get party site addresses"},
        {"table": "HZ_CUST_ACCOUNTS", "hint": "Get customer accounts for parties"},
        {"table": "HZ_RELATIONSHIPS", "hint": "Get party relationships"},
    ],
    "PER_ALL_PEOPLE_F": [
        {"table": "PER_ALL_ASSIGNMENTS_F", "hint": "Get assignment details (job, department)",
         "join": "PER_ALL_PEOPLE_F.PERSON_ID = PER_ALL_ASSIGNMENTS_F.PERSON_ID"},
        {"table": "PER_ADDRESSES_F", "hint": "Get employee addresses"},
        {"table": "PAY_PAYROLL_ASSIGNMENTS", "hint": "Get payroll assignments"},
    ],
    "GL_BALANCES": [
        {"table": "GL_CODE_COMBINATIONS", "hint": "Get account segment details",
         "join": "GL_BALANCES.CODE_COMBINATION_ID = GL_CODE_COMBINATIONS.CODE_COMBINATION_ID"},
        {"table": "GL_JE_LINES", "hint": "Get journal entry line details"},
        {"table": "GL_PERIODS", "hint": "Get period details for balances"},
    ],
}

# Module-level common patterns
_MODULE_PATTERNS: dict[str, list[dict[str, str]]] = {
    "PO": [
        {"title": "PO Summary by Supplier", "sql": "SELECT poh.VENDOR_NAME, COUNT(*) AS PO_COUNT, SUM(poh.AMOUNT) AS TOTAL_AMOUNT FROM PO_HEADERS_ALL poh GROUP BY poh.VENDOR_NAME ORDER BY TOTAL_AMOUNT DESC"},
        {"title": "Open Purchase Orders", "sql": "SELECT * FROM PO_HEADERS_ALL WHERE CLOSED_CODE = 'OPEN' AND ROWNUM <= 100"},
    ],
    "AP": [
        {"title": "Unpaid Invoices", "sql": "SELECT * FROM AP_INVOICES_ALL WHERE PAYMENT_STATUS_FLAG != 'Y' AND ROWNUM <= 100"},
        {"title": "Invoice Aging Summary", "sql": "SELECT VENDOR_NAME, COUNT(*) AS INVOICE_COUNT, SUM(INVOICE_AMOUNT) AS TOTAL_AMOUNT FROM AP_INVOICES_ALL WHERE PAYMENT_STATUS_FLAG != 'Y' GROUP BY VENDOR_NAME ORDER BY TOTAL_AMOUNT DESC"},
    ],
    "GL": [
        {"title": "Trial Balance", "sql": "SELECT gcc.SEGMENT1, gcc.SEGMENT2, SUM(gb.BEGIN_BALANCE_DR - gb.BEGIN_BALANCE_CR) AS OPENING, SUM(gb.PERIOD_NET_DR - gb.PERIOD_NET_CR) AS MOVEMENT FROM GL_BALANCES gb JOIN GL_CODE_COMBINATIONS gcc ON gb.CODE_COMBINATION_ID = gcc.CODE_COMBINATION_ID GROUP BY gcc.SEGMENT1, gcc.SEGMENT2"},
    ],
    "HCM": [
        {"title": "Active Employees", "sql": "SELECT * FROM PER_ALL_PEOPLE_F WHERE EFFECTIVE_START_DATE <= SYSDATE AND EFFECTIVE_END_DATE >= SYSDATE AND ROWNUM <= 100"},
        {"title": "Employee Count by Department", "sql": "SELECT DEPARTMENT_NAME, COUNT(*) AS EMP_COUNT FROM PER_ALL_ASSIGNMENTS_F WHERE EFFECTIVE_START_DATE <= SYSDATE AND EFFECTIVE_END_DATE >= SYSDATE GROUP BY DEPARTMENT_NAME ORDER BY EMP_COUNT DESC"},
    ],
}


class AISuggestService:
    """Generates follow-up query suggestions."""

    def __init__(self, db: Session):
        self.db = db

    def suggest(
        self,
        sql: str,
        connection_id: str,
        question: str | None = None,
        max_suggestions: int = 6,
    ) -> list[dict[str, Any]]:
        """Generate follow-up query suggestions (hybrid approach).

        1. Rule-based: related tables and module patterns
        2. Corpus-based: similar queries from training corpus
        3. LLM-powered: creative suggestions (if enabled)

        Returns list of suggestion dicts.
        """
        suggestions: list[dict[str, Any]] = []

        # Extract tables from current SQL
        tables = self._extract_tables(sql)
        modules = {detect_module(t) for t in tables if detect_module(t)}

        # 1. Rule-based: related tables
        rule_suggestions = self._rule_based_suggestions(tables, modules)
        suggestions.extend(rule_suggestions)

        # 2. Corpus-based: find similar queries in training corpus
        corpus_suggestions = self._corpus_suggestions(question or sql)
        suggestions.extend(corpus_suggestions)

        # 3. LLM-powered: creative suggestions (if we have room)
        if len(suggestions) < max_suggestions and question:
            llm_suggestions = self._llm_suggestions(sql, question, tables)
            suggestions.extend(llm_suggestions)

        # Deduplicate and limit
        seen_titles: set[str] = set()
        unique: list[dict[str, Any]] = []
        for s in suggestions:
            title = s.get("title", "")
            if title not in seen_titles:
                seen_titles.add(title)
                unique.append(s)
            if len(unique) >= max_suggestions:
                break

        return unique

    def _rule_based_suggestions(
        self,
        tables: list[str],
        modules: set[str | None],
    ) -> list[dict[str, Any]]:
        """Generate suggestions from related table patterns."""
        suggestions: list[dict[str, Any]] = []

        # Related tables
        for table in tables:
            related = _RELATED_TABLES.get(table.upper(), [])
            for rel in related[:2]:  # Max 2 per table
                join_hint = f" -- Join: {rel['join']}" if "join" in rel else ""
                suggestions.append({
                    "title": f"Explore {rel['table']}",
                    "description": rel["hint"],
                    "sql": f"SELECT * FROM {rel['table']} WHERE ROWNUM <= 100{join_hint}",
                    "source": "rule",
                })

        # Module patterns
        for mod in modules:
            if mod and mod in _MODULE_PATTERNS:
                for pattern in _MODULE_PATTERNS[mod][:1]:  # Max 1 per module
                    suggestions.append({
                        "title": pattern["title"],
                        "description": f"Common {mod} query pattern",
                        "sql": pattern["sql"],
                        "source": "rule",
                    })

        return suggestions

    def _corpus_suggestions(self, query_text: str) -> list[dict[str, Any]]:
        """Find similar queries from training corpus (query_pair + template_doc)."""
        suggestions: list[dict[str, Any]] = []

        # Search approved query pairs and templates
        words = query_text.split()[:3]
        if not words:
            return suggestions

        query = (
            self.db.query(DFMinerAITrainingCorpus)
            .filter(
                DFMinerAITrainingCorpus.is_approved.is_(True),
                DFMinerAITrainingCorpus.doc_type.in_(["query_pair", "template_doc"]),
            )
        )

        # Simple keyword search on text
        for word in words:
            if len(word) >= 3:
                query = query.filter(DFMinerAITrainingCorpus.text.ilike(f"%{word}%"))

        results = query.limit(3).all()

        for doc in results:
            # Extract SQL from corpus text
            sql_match = re.search(r"SQL:\s*(.+?)(?:\n|$)", doc.text, re.DOTALL)
            sql = sql_match.group(1).strip() if sql_match else None

            suggestions.append({
                "title": doc.title or f"Similar: {doc.doc_id}",
                "description": f"From training corpus ({doc.doc_type})",
                "sql": sql,
                "source": "corpus",
            })

        return suggestions

    def _llm_suggestions(
        self,
        sql: str,
        question: str,
        tables: list[str],
    ) -> list[dict[str, Any]]:
        """Generate creative suggestions via LLM."""
        url = f"{settings.AI_GATEWAY_BASE_URL}/{settings.AI_GATEWAY_API_VERSION}/chat/completions"

        prompt = f"""Given this Oracle Fusion SQL query and context, suggest 2 follow-up queries.

Current query: {sql[:500]}
Original question: {question[:200]}
Tables used: {', '.join(tables)}

Return ONLY a JSON array of objects:
[{{"title": "...", "description": "...", "sql": "SELECT ..."}}]"""

        headers = {
            "Content-Type": "application/json",
            "x-custom-api-key": settings.AI_GATEWAY_VK_DFMINER,
        }
        payload = {
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 1000,
            "messages": [
                {"role": "system", "content": "You suggest follow-up Oracle Fusion SQL queries. Return only valid JSON arrays."},
                {"role": "user", "content": prompt},
            ],
        }

        try:
            with httpx.Client(timeout=15) as client:
                resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
        except Exception as exc:
            logger.debug("LLM suggestion call failed: %s", exc)
            return []

        try:
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            # Parse JSON from response
            items = json.loads(content)
            if isinstance(items, list):
                return [
                    {
                        "title": item.get("title", "Suggestion"),
                        "description": item.get("description", ""),
                        "sql": item.get("sql"),
                        "source": "llm",
                    }
                    for item in items[:2]
                ]
        except (json.JSONDecodeError, KeyError, IndexError):
            pass

        return []

    @staticmethod
    def _extract_tables(sql: str) -> list[str]:
        """Extract table names from SQL (simplified)."""
        tables: list[str] = []
        seen: set[str] = set()
        clean = re.sub(r"--[^\n]*", "", sql)
        clean = re.sub(r"/\*.*?\*/", "", clean, flags=re.DOTALL)

        for match in re.finditer(r"\bFROM\s+(\w+)|\bJOIN\s+(\w+)", clean, re.IGNORECASE):
            tname = (match.group(1) or match.group(2)).upper()
            if tname not in seen and re.match(r"^[A-Z_]\w*$", tname):
                tables.append(tname)
                seen.add(tname)

        return tables
