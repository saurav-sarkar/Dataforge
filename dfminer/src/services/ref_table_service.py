"""
DFMiner — Reference Table Service
Creates reference tables in the Client Data DB from DFMiner query results.
Registers metadata in the reference_table_definitions table.
"""
import json
import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.query_history import DFMinerQueryHistory
from src.services.ref_table_generator import (
    generate_reference_table_ddl,
    infer_column_definitions,
    sanitize_table_name,
)

logger = logging.getLogger(__name__)


class RefTableService:
    """Creates and manages reference tables in Client Data DB."""

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db  # Platform DB (query history, connections)
        self.clientdata_db = clientdata_db  # Client Data DB (reference tables)

    def create_reference_table(
        self,
        query_id: str,
        table_name: str,
        user_id: str,
        project_id: str | None = None,
        display_name: str | None = None,
        description: str | None = None,
        key_columns: list[str] | None = None,
        oracle_environment: str | None = None,
        # Organizational metadata (FileCatalog-aligned)
        wave_id: str | None = None,
        operating_company_id: str | None = None,
        batch_id: str | None = None,
        sub_entity_id: str | None = None,
        entity_type_id: str | None = None,
        erp_system_id: str | None = None,
        connector_type: str | None = None,
        source_system_name: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a reference table from a completed query's results.

        Flow:
        1. Load query history record (validate ownership + completed status)
        2. Infer column definitions from result data
        3. Generate and execute DDL (drop-and-recreate)
        4. Insert data rows
        5. Register in reference_table_definitions
        6. Return metadata
        """
        # 1. Load and validate query
        record = (
            self.db.query(DFMinerQueryHistory)
            .filter(DFMinerQueryHistory.id == query_id)
            .filter(DFMinerQueryHistory.executed_by == user_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Query not found",
            )
        if record.status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Query is not completed (status: {record.status})",
            )
        if not record.result_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query has no result data",
            )

        columns = record.result_data.get("columns", [])
        rows = record.result_data.get("rows", [])

        if not columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query has no columns in result data",
            )

        # 2. Sanitize table name and infer column definitions
        safe_table_name = sanitize_table_name(table_name)
        col_defs = infer_column_definitions(columns, rows)

        # 3. Generate DDL
        ddl, index_stmts = generate_reference_table_ddl(
            safe_table_name, col_defs, key_columns
        )

        # 4. Execute DDL on Client Data DB (drop-and-recreate)
        try:
            self.clientdata_db.execute(
                text(f"DROP TABLE IF EXISTS public.{safe_table_name} CASCADE")
            )
            self.clientdata_db.execute(text(ddl))
            for idx_stmt in index_stmts:
                self.clientdata_db.execute(text(idx_stmt))
            self.clientdata_db.flush()
        except Exception as e:
            logger.error("DDL execution failed for %s: %s", safe_table_name, e)
            self.clientdata_db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create reference table: {e}",
            )

        # 5. Insert data rows
        inserted = 0
        if rows:
            try:
                inserted = self._insert_rows(
                    safe_table_name, col_defs, rows, oracle_environment
                )
                self.clientdata_db.flush()
            except Exception as e:
                logger.error("Data insert failed for %s: %s", safe_table_name, e)
                self.clientdata_db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Table created but data insert failed: {e}",
                )

        # 6. Register in reference_table_definitions
        ref_id = str(uuid4())
        now = datetime.now(timezone.utc)

        # Build column_definitions JSONB
        col_defs_jsonb = [
            {
                "name": cd["name"],
                "original_name": cd["original_name"],
                "data_type": cd["data_type"],
                "max_length": cd["max_length"],
                "nullable": cd["nullable"],
            }
            for cd in col_defs
        ]

        key_columns_jsonb = key_columns or []

        try:
            self.clientdata_db.execute(
                text("""
                    INSERT INTO reference_table_definitions (
                        id, table_name, display_name, description,
                        reference_type, source_object_name,
                        project_id, column_definitions, key_columns,
                        column_count, row_count,
                        extraction_status, extraction_query,
                        last_extracted_at, table_version,
                        is_active, is_system,
                        wave_id, operating_company_id, batch_id,
                        sub_entity_id, erp_system_id,
                        connector_type, source_system_name,
                        created_by, created_at, updated_at
                    ) VALUES (
                        :id, :table_name, :display_name, :description,
                        'dfminer_query', :source_object_name,
                        :project_id, CAST(:column_definitions AS jsonb), CAST(:key_columns AS jsonb),
                        :column_count, :row_count,
                        'completed', :extraction_query,
                        :last_extracted_at, 'v1',
                        true, false,
                        :wave_id, :operating_company_id, :batch_id,
                        :sub_entity_id, :erp_system_id,
                        :connector_type, :source_system_name,
                        :created_by, :created_at, :updated_at
                    )
                    ON CONFLICT (table_name) DO UPDATE SET
                        display_name = EXCLUDED.display_name,
                        description = EXCLUDED.description,
                        column_definitions = EXCLUDED.column_definitions,
                        key_columns = EXCLUDED.key_columns,
                        column_count = EXCLUDED.column_count,
                        row_count = EXCLUDED.row_count,
                        extraction_status = EXCLUDED.extraction_status,
                        extraction_query = EXCLUDED.extraction_query,
                        last_extracted_at = EXCLUDED.last_extracted_at,
                        wave_id = EXCLUDED.wave_id,
                        operating_company_id = EXCLUDED.operating_company_id,
                        batch_id = EXCLUDED.batch_id,
                        sub_entity_id = EXCLUDED.sub_entity_id,
                        erp_system_id = EXCLUDED.erp_system_id,
                        connector_type = EXCLUDED.connector_type,
                        source_system_name = EXCLUDED.source_system_name,
                        updated_at = EXCLUDED.updated_at
                """),
                {
                    "id": ref_id,
                    "table_name": safe_table_name,
                    "display_name": display_name or table_name,
                    "description": description or f"DFMiner query export ({inserted} rows)",
                    "source_object_name": self._extract_source_table(record.sql_text),
                    "project_id": project_id,
                    "column_definitions": json.dumps(col_defs_jsonb),
                    "key_columns": json.dumps(key_columns_jsonb),
                    "column_count": len(col_defs),
                    "row_count": inserted,
                    "extraction_query": record.sql_text,
                    "last_extracted_at": now,
                    "wave_id": wave_id,
                    "operating_company_id": operating_company_id,
                    "batch_id": batch_id,
                    "sub_entity_id": sub_entity_id,
                    "erp_system_id": erp_system_id,
                    "connector_type": connector_type,
                    "source_system_name": source_system_name,
                    "created_by": user_id,
                    "created_at": now,
                    "updated_at": now,
                },
            )
            self.clientdata_db.flush()
        except Exception as e:
            logger.error("Registration failed for %s: %s", safe_table_name, e)
            # Table and data exist, just registration failed — log but don't rollback table
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Table created with data but registration failed: {e}",
            )

        logger.info(
            "Created reference table %s: %d columns, %d rows (query=%s)",
            safe_table_name, len(col_defs), inserted, query_id[:8],
        )

        return {
            "ref_table_id": ref_id,
            "table_name": safe_table_name,
            "display_name": display_name or table_name,
            "column_count": len(col_defs),
            "row_count": inserted,
            "column_definitions": col_defs_jsonb,
            "message": f"Created reference table '{safe_table_name}' with {inserted} rows",
        }

    def create_reference_table_from_data(
        self,
        columns: list[str],
        rows: list[list],
        table_name: str,
        user_id: str,
        project_id: str | None = None,
        display_name: str | None = None,
        description: str | None = None,
        key_columns: list[str] | None = None,
        oracle_environment: str | None = None,
        wave_id: str | None = None,
        operating_company_id: str | None = None,
        batch_id: str | None = None,
        sub_entity_id: str | None = None,
        entity_type_id: str | None = None,
        erp_system_id: str | None = None,
        connector_type: str | None = None,
        source_system_name: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a reference table from raw data (columns + rows).
        Used by file imports — no query_id needed.
        Same DDL → insert → register flow as create_reference_table().
        """
        if not columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No columns provided",
            )

        safe_table_name = sanitize_table_name(table_name)
        col_defs = infer_column_definitions(columns, rows)

        ddl, index_stmts = generate_reference_table_ddl(
            safe_table_name, col_defs, key_columns
        )

        try:
            self.clientdata_db.execute(
                text(f"DROP TABLE IF EXISTS public.{safe_table_name} CASCADE")
            )
            self.clientdata_db.execute(text(ddl))
            for idx_stmt in index_stmts:
                self.clientdata_db.execute(text(idx_stmt))
            self.clientdata_db.flush()
        except Exception as e:
            logger.error("DDL execution failed for %s: %s", safe_table_name, e)
            self.clientdata_db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create reference table: {e}",
            )

        inserted = 0
        if rows:
            try:
                inserted = self._insert_rows(
                    safe_table_name, col_defs, rows, oracle_environment
                )
                self.clientdata_db.flush()
            except Exception as e:
                logger.error("Data insert failed for %s: %s", safe_table_name, e)
                self.clientdata_db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Table created but data insert failed: {e}",
                )

        # Register in reference_table_definitions
        ref_id = str(uuid4())
        now = datetime.now(timezone.utc)
        col_defs_jsonb = [
            {
                "name": cd["name"],
                "original_name": cd["original_name"],
                "data_type": cd["data_type"],
                "max_length": cd["max_length"],
                "nullable": cd["nullable"],
            }
            for cd in col_defs
        ]

        try:
            self.clientdata_db.execute(
                text("""
                    INSERT INTO reference_table_definitions (
                        id, table_name, display_name, description,
                        reference_type, source_object_name,
                        project_id, column_definitions, key_columns,
                        column_count, row_count,
                        extraction_status, extraction_query,
                        last_extracted_at, table_version,
                        is_active, is_system,
                        wave_id, operating_company_id, batch_id,
                        sub_entity_id, erp_system_id,
                        connector_type, source_system_name,
                        created_by, created_at, updated_at
                    ) VALUES (
                        :id, :table_name, :display_name, :description,
                        'file_import', NULL,
                        :project_id, CAST(:column_definitions AS jsonb), CAST(:key_columns AS jsonb),
                        :column_count, :row_count,
                        'completed', NULL,
                        :last_extracted_at, 'v1',
                        true, false,
                        :wave_id, :operating_company_id, :batch_id,
                        :sub_entity_id, :erp_system_id,
                        :connector_type, :source_system_name,
                        :created_by, :created_at, :updated_at
                    )
                    ON CONFLICT (table_name) DO UPDATE SET
                        display_name = EXCLUDED.display_name,
                        description = EXCLUDED.description,
                        column_definitions = EXCLUDED.column_definitions,
                        key_columns = EXCLUDED.key_columns,
                        column_count = EXCLUDED.column_count,
                        row_count = EXCLUDED.row_count,
                        extraction_status = EXCLUDED.extraction_status,
                        last_extracted_at = EXCLUDED.last_extracted_at,
                        wave_id = EXCLUDED.wave_id,
                        operating_company_id = EXCLUDED.operating_company_id,
                        batch_id = EXCLUDED.batch_id,
                        sub_entity_id = EXCLUDED.sub_entity_id,
                        erp_system_id = EXCLUDED.erp_system_id,
                        connector_type = EXCLUDED.connector_type,
                        source_system_name = EXCLUDED.source_system_name,
                        updated_at = EXCLUDED.updated_at
                """),
                {
                    "id": ref_id,
                    "table_name": safe_table_name,
                    "display_name": display_name or table_name,
                    "description": description or f"File import ({inserted} rows)",
                    "project_id": project_id,
                    "column_definitions": json.dumps(col_defs_jsonb),
                    "key_columns": json.dumps(key_columns or []),
                    "column_count": len(col_defs),
                    "row_count": inserted,
                    "last_extracted_at": now,
                    "wave_id": wave_id,
                    "operating_company_id": operating_company_id,
                    "batch_id": batch_id,
                    "sub_entity_id": sub_entity_id,
                    "erp_system_id": erp_system_id,
                    "connector_type": connector_type,
                    "source_system_name": source_system_name,
                    "created_by": user_id,
                    "created_at": now,
                    "updated_at": now,
                },
            )
            self.clientdata_db.flush()
        except Exception as e:
            logger.error("Registration failed for %s: %s", safe_table_name, e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Table created with data but registration failed: {e}",
            )

        logger.info(
            "Created reference table %s from file import: %d columns, %d rows",
            safe_table_name, len(col_defs), inserted,
        )

        return {
            "ref_table_id": ref_id,
            "table_name": safe_table_name,
            "display_name": display_name or table_name,
            "column_count": len(col_defs),
            "row_count": inserted,
            "column_definitions": col_defs_jsonb,
            "message": f"Created reference table '{safe_table_name}' with {inserted} rows",
        }

    def _insert_rows(
        self,
        table_name: str,
        col_defs: list[dict],
        rows: list[list],
        oracle_environment: str | None,
    ) -> int:
        """Insert data rows into the reference table using batch inserts."""
        col_names = [cd["name"] for cd in col_defs]
        # Standard columns + data columns
        all_cols = ["_extracted_at", "_oracle_environment", "_is_active"] + col_names
        placeholders = ", ".join(f":{c}" for c in all_cols)
        col_list = ", ".join(all_cols)

        insert_sql = text(
            f"INSERT INTO public.{table_name} ({col_list}) VALUES ({placeholders})"
        )

        now = datetime.now(timezone.utc)
        batch_size = 500
        inserted = 0

        for batch_start in range(0, len(rows), batch_size):
            batch = rows[batch_start : batch_start + batch_size]
            params_list = []
            for row in batch:
                params: dict[str, Any] = {
                    "_extracted_at": now,
                    "_oracle_environment": oracle_environment,
                    "_is_active": True,
                }
                for i, col_name in enumerate(col_names):
                    params[col_name] = row[i] if i < len(row) else None
                params_list.append(params)

            self.clientdata_db.execute(insert_sql, params_list)
            inserted += len(batch)

        return inserted

    @staticmethod
    def _extract_source_table(sql: str) -> str | None:
        """Extract the main table name from a SQL query (best-effort)."""
        import re
        match = re.search(r"\bFROM\s+([A-Za-z_][A-Za-z0-9_.]*)", sql, re.IGNORECASE)
        if match:
            return match.group(1).upper()
        return None
