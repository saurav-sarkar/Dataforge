"""
DFMiner — Vanna AI Engine
Custom Vanna subclass that routes LLM calls through AI Gateway
and uses existing PGVector table (dfminer_ai_embeddings) for RAG storage.

Architecture:
  DFMinerLLMAdapter(VannaBase)       -> Routes LLM calls through AI Gateway
  DFMinerPGVectorStore(VannaBase)    -> Uses existing PGVector table
  DFMinerVanna(LLMAdapter, PGVectorStore) -> Combined engine

No new microservice, no ChromaDB — integrates into DFMiner's existing service layer.
Feature-flagged via VANNA_ENABLED.
"""
from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

import httpx
from sqlalchemy.orm import Session
from vanna.base import VannaBase

from src.core.config import settings
from src.services.embedding_service import EmbeddingService
from src.services.ai_dialect_prompts import get_generate_prompt

logger = logging.getLogger(__name__)

# Embedding model (must match EmbeddingService)
_EMBEDDING_MODEL = "openai/text-embedding-3-large"


# ── Known Supplier Columns (from oracle-data-export.csv) ─────────────────────
# These are real column names from Oracle Fusion POZ_SUPPLIERS / POZ_SUPPLIER_SITES.
# Embedded as a constant so Vanna training can inject accurate DDL
# even before BIP schema refresh populates the column cache.
SUPPLIER_COLUMNS: list[str] = [
    "SITE_ATTRIBUTE16", "SITE_ATTRIBUTE17", "SITE_ATTRIBUTE18",
    "SITE_ATTRIBUTE19", "SITE_ATTRIBUTE20",
    "FAX_NUMBER", "EMAIL_ADDRESS", "CORPORATE_WEBSITE",
    "VENDOR_NUMBER", "VENDOR_ALT_NAME", "VENDOR_INDEX",
    "VENDOR_ID", "VENDOR_NAME", "VENDOR_SITE_ID", "VENDOR_SITE_CODE",
    "ADDRESS1", "ADDRESS2", "ADDRESS3", "ADDRESS4",
    "CITY", "POSTAL_CODE", "STATE", "COUNTRY",
    "CURRENCY_CODE", "PHONE_NUMBER", "VENDOR_TYPE", "UTILITY_FLAG",
    "VENDOR_VAT_REGISTRATION_NUM", "SITE_VAT_REGISTRATION_NUM",
    "VENDOR_ATTRIBUTE_CATEGORY", "SITE_ATTRIBUTE_CATEGORY",
    "VENDOR_ATTRIBUTE1", "VENDOR_ATTRIBUTE2", "VENDOR_ATTRIBUTE3",
    "VENDOR_ATTRIBUTE4", "VENDOR_ATTRIBUTE5", "VENDOR_ATTRIBUTE6",
    "VENDOR_ATTRIBUTE7", "VENDOR_ATTRIBUTE8", "VENDOR_ATTRIBUTE9",
    "VENDOR_ATTRIBUTE10", "VENDOR_ATTRIBUTE11", "VENDOR_ATTRIBUTE12",
    "VENDOR_ATTRIBUTE13", "VENDOR_ATTRIBUTE14", "VENDOR_ATTRIBUTE15",
    "VENDOR_ATTRIBUTE16", "VENDOR_ATTRIBUTE17", "VENDOR_ATTRIBUTE18",
    "VENDOR_ATTRIBUTE19",
]


# ── Oracle DDL Builders ──────────────────────────────────────────────────────

def build_oracle_table_ddl(
    table_name: str,
    module: str,
    description: str,
    columns: list[dict[str, str]] | None = None,
) -> str:
    """Build pseudo-DDL for Vanna training from Oracle Fusion table metadata.

    If columns are available, includes column definitions.
    Otherwise creates a minimal DDL with table name + comment.
    """
    lines = [f"-- Module: {module} | {description}"]
    if columns:
        col_defs = []
        for col in columns:
            cname = col.get("column_name", col.get("name", "UNKNOWN"))
            ctype = col.get("data_type", "VARCHAR2(240)")
            nullable = "NULL" if col.get("is_nullable", True) else "NOT NULL"
            col_defs.append(f"    {cname} {ctype} {nullable}")
        lines.append(f"CREATE TABLE {table_name} (")
        lines.append(",\n".join(col_defs))
        lines.append(");")
    else:
        lines.append(f"CREATE TABLE {table_name} (")
        lines.append(f"    -- columns not yet cached, use SELECT * FROM {table_name} WHERE ROWNUM <= 5 to discover")
        lines.append(");")
    return "\n".join(lines)


def build_oracle_module_doc(module: str, tables: list[tuple[str, str]]) -> str:
    """Build natural language module documentation for Vanna training.

    Args:
        module: Module code (e.g. "PO", "AP", "GL")
        tables: List of (table_name, description) tuples
    """
    module_names = {
        "PO": "Procurement", "AP": "Payables", "AR": "Receivables",
        "GL": "General Ledger", "FA": "Fixed Assets", "CE": "Cash Management",
        "PAY": "Payments", "HCM": "Human Capital Management",
        "TAX": "Tax", "INV": "Inventory", "PIM": "Product Information",
        "OM": "Order Management", "OKC": "Contracts", "FND": "Foundation/Setup",
        "FUN": "Intercompany", "RCV": "Receiving", "COST": "Costing",
    }
    full_name = module_names.get(module, module)

    lines = [
        f"Oracle Fusion Cloud — {full_name} ({module}) Module",
        f"This module contains {len(tables)} tables:",
    ]
    for tname, desc in tables:
        lines.append(f"  - {tname}: {desc}")

    # Add common join patterns for well-known modules
    if module == "PO":
        lines.append("\nCommon joins:")
        lines.append("  - POZ_SUPPLIERS.VENDOR_ID = PO_HEADERS_ALL.VENDOR_ID")
        lines.append("  - PO_HEADERS_ALL.PO_HEADER_ID = PO_LINES_ALL.PO_HEADER_ID")
        lines.append("  - PO_LINES_ALL.PO_LINE_ID = PO_LINE_LOCATIONS_ALL.PO_LINE_ID")
    elif module == "AP":
        lines.append("\nCommon joins:")
        lines.append("  - AP_INVOICES_ALL.INVOICE_ID = AP_INVOICE_LINES_ALL.INVOICE_ID")
        lines.append("  - AP_INVOICES_ALL.VENDOR_ID = POZ_SUPPLIERS.VENDOR_ID")
        lines.append("  - AP_INVOICES_ALL.INVOICE_ID = AP_INVOICE_DISTRIBUTIONS_ALL.INVOICE_ID")
    elif module == "AR":
        lines.append("\nCommon joins:")
        lines.append("  - RA_CUSTOMER_TRX_ALL.CUSTOMER_TRX_ID = RA_CUSTOMER_TRX_LINES_ALL.CUSTOMER_TRX_ID")
        lines.append("  - HZ_CUST_ACCOUNTS.CUST_ACCOUNT_ID = RA_CUSTOMER_TRX_ALL.BILL_TO_CUSTOMER_ID")
    elif module == "GL":
        lines.append("\nCommon joins:")
        lines.append("  - GL_JE_HEADERS.JE_HEADER_ID = GL_JE_LINES.JE_HEADER_ID")
        lines.append("  - GL_JE_LINES.CODE_COMBINATION_ID = GL_CODE_COMBINATIONS.CODE_COMBINATION_ID")
    elif module == "HCM":
        lines.append("\nCommon joins:")
        lines.append("  - PER_ALL_PEOPLE_F.PERSON_ID = PER_ALL_ASSIGNMENTS_M.PERSON_ID")
        lines.append("  - PER_ALL_PEOPLE_F.PERSON_ID = PER_PERSON_NAMES_F.PERSON_ID")
        lines.append("  - Effective-dated tables: add WHERE SYSDATE BETWEEN EFFECTIVE_START_DATE AND EFFECTIVE_END_DATE")

    return "\n".join(lines)


# ── LLM Adapter ──────────────────────────────────────────────────────────────

class DFMinerLLMAdapter(VannaBase):
    """Routes Vanna's LLM calls through the AI Gateway."""

    def __init__(self, config=None):
        super().__init__(config=config)
        self._gateway_url = f"{settings.AI_GATEWAY_BASE_URL}/{settings.AI_GATEWAY_API_VERSION}"
        self._model = settings.VANNA_MODEL
        self._api_key = settings.AI_GATEWAY_VK_DFMINER
        self._embeddings_api_key = settings.AI_GATEWAY_VK_EMBEDDINGS
        self._timeout = settings.AI_GATEWAY_TIMEOUT

    def submit_prompt(self, prompt: str, **kwargs) -> str:
        """Send a prompt to the LLM via AI Gateway chat completions."""
        url = f"{self._gateway_url}/chat/completions"

        # Vanna passes the full prompt as a string; we wrap it as a user message
        # with our dialect-aware system prompt injected by get_sql_prompt override
        messages = kwargs.get("messages")
        if not messages:
            messages = [{"role": "user", "content": prompt}]

        payload = {
            "model": self._model,
            "max_tokens": 2000,
            "messages": messages,
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self._api_key,
        }

        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "")
            logger.warning("AI Gateway returned no choices")
            return ""
        except Exception as exc:
            logger.error("Vanna LLM call failed: %s", exc)
            raise

    def generate_embedding(self, data: str, **kwargs) -> list[float]:
        """Generate embedding vector via AI Gateway embeddings endpoint."""
        url = f"{self._gateway_url}/embeddings"
        payload = {
            "model": _EMBEDDING_MODEL,
            "input": data,
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self._embeddings_api_key,
        }

        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
            result = resp.json()
            embeddings = result.get("data", [])
            if embeddings:
                return embeddings[0].get("embedding", [])
            return []
        except Exception as exc:
            logger.warning("Vanna embedding call failed: %s", exc)
            return []

    def system_message(self, message: str) -> dict:
        return {"role": "system", "content": message}

    def user_message(self, message: str) -> dict:
        return {"role": "user", "content": message}

    def assistant_message(self, message: str) -> dict:
        return {"role": "assistant", "content": message}


# ── PGVector Store ───────────────────────────────────────────────────────────

class DFMinerPGVectorStore(VannaBase):
    """Wraps EmbeddingService as Vanna's vector store.

    Uses the existing dfminer_ai_embeddings table with doc_type prefixed
    'vanna_ddl', 'vanna_doc', 'vanna_qsql' to separate from non-Vanna embeddings.
    """

    def __init__(self, config=None):
        super().__init__(config=config)
        self._db: Session | None = None
        self._embedding_svc: EmbeddingService | None = None

    def _init_store(self, db: Session) -> None:
        """Initialize with a DB session (called by factory)."""
        self._db = db
        self._embedding_svc = EmbeddingService(db)

    @staticmethod
    def _make_doc_id(content: str) -> str:
        """Generate a stable doc_id from content hash."""
        return hashlib.sha256(content.encode()).hexdigest()[:32]

    def add_ddl(self, ddl: str, **kwargs) -> str:
        """Store a DDL training document."""
        doc_id = f"vanna_ddl:{self._make_doc_id(ddl)}"
        if self._embedding_svc:
            self._embedding_svc.upsert_embedding(
                doc_type="vanna_ddl",
                doc_id=doc_id,
                doc_text=ddl,
                metadata=kwargs.get("metadata"),
            )
        return doc_id

    def add_documentation(self, documentation: str, **kwargs) -> str:
        """Store a documentation training document."""
        doc_id = f"vanna_doc:{self._make_doc_id(documentation)}"
        if self._embedding_svc:
            self._embedding_svc.upsert_embedding(
                doc_type="vanna_doc",
                doc_id=doc_id,
                doc_text=documentation,
                metadata=kwargs.get("metadata"),
            )
        return doc_id

    def add_question_sql(self, question: str, sql: str, **kwargs) -> str:
        """Store a question-SQL pair for training."""
        combined = f"Question: {question}\nSQL: {sql}"
        doc_id = f"vanna_qsql:{self._make_doc_id(combined)}"
        if self._embedding_svc:
            self._embedding_svc.upsert_embedding(
                doc_type="vanna_qsql",
                doc_id=doc_id,
                doc_text=combined,
                metadata={"question": question, "sql": sql},
            )
        return doc_id

    def get_related_ddl(self, question: str, **kwargs) -> list[str]:
        """Retrieve DDL documents relevant to the question."""
        if not self._embedding_svc:
            return []
        top_k = settings.VANNA_TOP_K_DDL
        results = self._embedding_svc.search_similar(
            query_text=question,
            top_k=top_k,
            doc_type="vanna_ddl",
        )
        return [r["text"] for r in results if r.get("text")]

    def get_related_documentation(self, question: str, **kwargs) -> list[str]:
        """Retrieve documentation relevant to the question."""
        if not self._embedding_svc:
            return []
        top_k = settings.VANNA_TOP_K_DOC
        results = self._embedding_svc.search_similar(
            query_text=question,
            top_k=top_k,
            doc_type="vanna_doc",
        )
        return [r["text"] for r in results if r.get("text")]

    def get_similar_question_sql(self, question: str, **kwargs) -> list[str]:
        """Retrieve similar question-SQL pairs."""
        if not self._embedding_svc:
            return []
        top_k = settings.VANNA_TOP_K_SQL
        results = self._embedding_svc.search_similar(
            query_text=question,
            top_k=top_k,
            doc_type="vanna_qsql",
        )
        return [r["text"] for r in results if r.get("text")]

    def get_training_data(self, **kwargs) -> list[dict]:
        """Return all Vanna training data for management UI."""
        if not self._embedding_svc:
            return []
        stats = self._embedding_svc.get_embedding_stats()
        return [
            entry for entry in stats.get("by_type", [])
            if entry.get("doc_type", "").startswith("vanna_")
        ]

    def remove_training_data(self, id: str, **kwargs) -> bool:
        """Remove a training document by ID."""
        if not self._db:
            return False
        from src.models.ai_embedding import DFMinerAIEmbedding
        row = (
            self._db.query(DFMinerAIEmbedding)
            .filter(DFMinerAIEmbedding.doc_id == id)
            .first()
        )
        if row:
            self._db.delete(row)
            self._db.flush()
            return True
        return False


# ── Combined Vanna Engine ────────────────────────────────────────────────────

class DFMinerVanna(DFMinerLLMAdapter, DFMinerPGVectorStore):
    """Combined Vanna engine: AI Gateway LLM + PGVector store.

    Overrides get_sql_prompt to inject dialect-aware system prompt
    and JSON response format instructions.
    """

    def __init__(self, config=None):
        super().__init__(config=config)
        self._connector_type: str | None = None

    def get_sql_prompt(
        self,
        initial_prompt: str,
        question: str,
        question_sql_list: list[str],
        ddl_list: list[str],
        doc_list: list[str],
        **kwargs,
    ) -> list[dict]:
        """Build the LLM prompt with dialect-aware system context.

        Injects our existing Oracle/PostgreSQL/MSSQL system prompts
        plus RAG-retrieved DDL, docs, and similar queries.
        """
        # Use our dialect-aware system prompt
        system_prompt = get_generate_prompt(self._connector_type)

        # Build RAG context sections
        context_parts: list[str] = []

        if ddl_list:
            context_parts.append("Relevant table definitions (DDL):")
            for ddl in ddl_list:
                context_parts.append(ddl)

        if doc_list:
            context_parts.append("\nRelevant documentation:")
            for doc in doc_list:
                context_parts.append(doc)

        if question_sql_list:
            context_parts.append("\nSimilar question-SQL examples:")
            for qsql in question_sql_list:
                context_parts.append(qsql)

        rag_context = "\n\n".join(context_parts) if context_parts else ""

        # Build user message
        user_parts = [f"Generate SQL for: {question}"]
        if rag_context:
            user_parts.append(f"\n{rag_context}")

        # Build messages array for chat completions API
        messages = [
            self.system_message(system_prompt),
            self.user_message("\n".join(user_parts)),
        ]
        return messages

    def generate_sql(self, question: str, allow_llm_to_see_data: bool = False, **kwargs) -> str:
        """Override generate_sql to pass messages through submit_prompt.

        Vanna's default generate_sql calls get_sql_prompt() then submit_prompt().
        We override to ensure our messages array flows through correctly.
        """
        # Get RAG context
        question_sql_list = self.get_similar_question_sql(question)
        ddl_list = self.get_related_ddl(question)
        doc_list = self.get_related_documentation(question)

        logger.info(
            "Vanna RAG context: %d DDLs, %d docs, %d Q-SQL pairs",
            len(ddl_list), len(doc_list), len(question_sql_list),
        )

        # Build prompt
        messages = self.get_sql_prompt(
            initial_prompt="",
            question=question,
            question_sql_list=question_sql_list,
            ddl_list=ddl_list,
            doc_list=doc_list,
        )

        # Call LLM with messages
        response = self.submit_prompt("", messages=messages)
        return response


# ── Factory ──────────────────────────────────────────────────────────────────

class VannaEngineFactory:
    """Creates DFMinerVanna instances scoped to a DB session + connection."""

    @staticmethod
    def create(
        db: Session,
        connection_id: str | None = None,
        connector_type: str | None = None,
    ) -> DFMinerVanna:
        """Create a configured DFMinerVanna instance.

        Args:
            db: Platform DB session (for embedding reads/writes)
            connection_id: Optional connection ID for scoped context
            connector_type: Dialect (ORACLE_FUSION, POSTGRESQL, etc.)
        """
        config = {
            "model": settings.VANNA_MODEL,
            "connection_id": connection_id,
        }
        vn = DFMinerVanna(config=config)
        vn._connector_type = connector_type
        # Initialize PGVector store with DB session
        vn._init_store(db)
        return vn
