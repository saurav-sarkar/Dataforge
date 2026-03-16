"""
DFMiner -- Source Extraction Service
Core orchestration for extracting data from any source system
and creating source tables in the Client Data DB.
Dual-DB pattern (same as RefTableService).
"""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.extraction_job import DFMinerExtractionJob
from src.models.source_connector import DFMinerSourceConnector
from src.services.source_table_generator import (
    generate_source_table_ddl,
    generate_source_table_name,
    infer_column_definitions,
    sanitize_source_table_name,
)

logger = logging.getLogger(__name__)


class SourceExtractionService:
    """Creates source tables in Client Data DB from any source system."""

    def __init__(self, db: Session, clientdata_db: Session):
        self.db = db  # Platform DB (connectors, jobs, audit)
        self.clientdata_db = clientdata_db  # Client Data DB (source tables)

    def extract_to_source_table(
        self,
        connector_id: str,
        project_id: str,
        entity_type_id: str | None,
        entity_code: str,
        user_id: str,
        extraction_query: str | None = None,
        source_object: str | None = None,
        extraction_filters: dict | None = None,
        seed_pack_mapping_id: str | None = None,
        table_name_override: str | None = None,
        max_rows: int | None = None,
        on_progress: Any = None,
        existing_job_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Full extraction flow:
        1. Validate connector + project
        2. Create or reuse extraction job record
        3. Resolve adapter via registry
        4. Extract data
        5. Create source table DDL in Client Data DB
        6. Load data rows
        7. Register in source_table_definitions
        8. Update job status
        """
        start_time = time.monotonic()

        # 1. Validate connector
        connector = (
            self.db.query(DFMinerSourceConnector)
            .filter(DFMinerSourceConnector.id == connector_id)
            .first()
        )
        if not connector:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source connector not found",
            )
        if not connector.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Source connector is inactive",
            )

        # Validate project exists (Platform DB)
        project_row = self.db.execute(
            text("SELECT id, project_code, project_name FROM projects WHERE id = :pid"),
            {"pid": project_id},
        ).mappings().first()
        if not project_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )
        project_code = project_row["project_code"]

        # 2. Reuse existing job (from Celery task) or create new one
        if existing_job_id:
            job = (
                self.db.query(DFMinerExtractionJob)
                .filter(DFMinerExtractionJob.id == existing_job_id)
                .first()
            )
            if not job:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Extraction job not found",
                )
        else:
            job = DFMinerExtractionJob(
                id=str(uuid4()),
                connector_id=connector_id,
                project_id=project_id,
                entity_type_id=entity_type_id,
                entity_code=entity_code,
                extraction_type="query" if extraction_query else "entity_extract",
                source_object=source_object,
                extraction_query=extraction_query,
                extraction_filters=extraction_filters,
                seed_pack_mapping_id=seed_pack_mapping_id,
                status="running",
                progress_pct=0,
                progress_detail="Initializing extraction",
                is_background=False,
                created_by=user_id,
                updated_by=user_id,
            )
            self.db.add(job)
            self.db.flush()

        try:
            self._update_progress(job, 5, "Connecting to source system")
            if on_progress:
                on_progress(5, "Connecting to source system")

            # 3. Resolve adapter
            from src.adapters import get_adapter
            from src.services.source_connector_service import SourceConnectorService

            svc = SourceConnectorService(self.db)
            params = svc._build_adapter_params(connector)
            adapter = get_adapter(connector.connector_type, params)

            # 4. Extract data
            self._update_progress(job, 15, "Extracting data")
            if on_progress:
                on_progress(15, "Extracting data")

            effective_max = max_rows or connector.max_rows
            if extraction_query:
                result = adapter.execute_query(extraction_query, max_rows=effective_max)
            elif source_object:
                result = adapter.extract_table(
                    table_name=source_object,
                    filters=list(extraction_filters.values()) if extraction_filters else None,
                    max_rows=effective_max,
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Either extraction_query or source_object is required",
                )

            adapter.close()

            if not result.columns:
                raise ValueError("Extraction returned no columns")

            self._update_progress(job, 40, f"Extracted {result.row_count} rows")
            if on_progress:
                on_progress(40, f"Extracted {result.row_count} rows")

            # 5. Create source table DDL
            self._update_progress(job, 50, "Creating source table")
            if on_progress:
                on_progress(50, "Creating source table")

            col_defs = infer_column_definitions(result.columns, result.rows)

            if table_name_override:
                table_name = sanitize_source_table_name(table_name_override)
            else:
                table_name = generate_source_table_name(project_code, entity_code)

            # Auto-increment version if table exists
            if self._table_exists(table_name):
                for v_num in range(2, 100):
                    candidate = generate_source_table_name(project_code, entity_code, f"v{v_num}")
                    if not self._table_exists(candidate):
                        table_name = candidate
                        break

            ddl, index_stmts = generate_source_table_ddl(table_name, col_defs)

            # Drop if exists (re-extract overwrites)
            self.clientdata_db.execute(
                text(f'DROP TABLE IF EXISTS public."{table_name}" CASCADE')
            )
            self.clientdata_db.execute(text(ddl))
            for idx_stmt in index_stmts:
                self.clientdata_db.execute(text(idx_stmt))
            self.clientdata_db.flush()

            # 6. Load data rows
            self._update_progress(job, 60, "Loading data rows")
            if on_progress:
                on_progress(60, "Loading data rows")

            inserted = self._insert_rows(
                table_name, col_defs, result.rows,
                connector_id=connector_id, job_id=job.id,
                on_progress=on_progress, job=job,
            )

            # 7. Register in source_table_definitions
            self._update_progress(job, 90, "Registering source table")
            if on_progress:
                on_progress(90, "Registering source table")

            source_table_id = self._register_source_table(
                table_name=table_name,
                project_id=project_id,
                entity_type_id=entity_type_id,
                entity_code=entity_code,
                col_defs=col_defs,
                row_count=inserted,
                extraction_query=extraction_query,
                source_object=source_object,
                user_id=user_id,
            )

            # 8. Update job status
            duration_ms = int((time.monotonic() - start_time) * 1000)
            job.status = "completed"
            job.target_table_name = table_name
            job.source_table_def_id = source_table_id
            job.row_count = inserted
            job.column_count = len(col_defs)
            job.duration_ms = duration_ms
            job.progress_pct = 100
            job.progress_detail = f"Completed: {inserted} rows in {table_name}"
            self.db.flush()

            logger.info(
                "Extraction complete: %s (%d rows, %d cols, %dms)",
                table_name, inserted, len(col_defs), duration_ms,
            )

            return {
                "success": True,
                "job_id": job.id,
                "source_table_def_id": source_table_id,
                "table_name": table_name,
                "row_count": inserted,
                "column_count": len(col_defs),
                "duration_ms": duration_ms,
                "column_definitions": col_defs,
                "message": f"Created source table '{table_name}' with {inserted} rows",
            }

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            job.status = "failed"
            job.error_message = str(e)[:2000]
            job.duration_ms = duration_ms
            job.progress_detail = f"Failed: {str(e)[:200]}"
            self.db.flush()
            logger.error("Extraction failed for job %s: %s", job.id, e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Extraction failed: {e}",
            )

    # -- From Query Result --------------------------------------------------

    def extract_from_query_result(
        self,
        query_id: str,
        project_id: str,
        entity_type_id: str | None,
        entity_code: str,
        user_id: str,
        table_name_override: str | None = None,
        connector_id: str | None = None,
        display_name: str | None = None,
        description: str | None = None,
        # Organizational metadata (FileCatalog-aligned)
        wave_id: str | None = None,
        operating_company_id: str | None = None,
        batch_id: str | None = None,
        sub_entity_id: str | None = None,
        erp_system_id: str | None = None,
        connector_type: str | None = None,
        source_system_name: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a source table from an existing DFMiner query result.
        This is the primary flow for DFMiner universal IDE:
        Query → Results → Save as Source Table.
        """
        from src.models.query_history import DFMinerQueryHistory

        record = (
            self.db.query(DFMinerQueryHistory)
            .filter(DFMinerQueryHistory.id == query_id)
            .filter(DFMinerQueryHistory.executed_by == user_id)
            .first()
        )
        if not record:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Query not found")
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

        # Get project code
        project_row = self.db.execute(
            text("SELECT project_code FROM projects WHERE id = :pid"),
            {"pid": project_id},
        ).mappings().first()
        if not project_row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        project_code = project_row["project_code"]

        col_defs = infer_column_definitions(columns, rows)

        if table_name_override:
            table_name = sanitize_source_table_name(table_name_override)
        else:
            table_name = generate_source_table_name(project_code, entity_code)

        if self._table_exists(table_name):
            for v_num in range(2, 100):
                candidate = generate_source_table_name(project_code, entity_code, f"v{v_num}")
                if not self._table_exists(candidate):
                    table_name = candidate
                    break

        ddl, index_stmts = generate_source_table_ddl(table_name, col_defs)

        self.clientdata_db.execute(
            text(f'DROP TABLE IF EXISTS public."{table_name}" CASCADE')
        )
        self.clientdata_db.execute(text(ddl))
        for idx_stmt in index_stmts:
            self.clientdata_db.execute(text(idx_stmt))
        self.clientdata_db.flush()

        inserted = self._insert_rows(
            table_name, col_defs, rows,
            connector_id=connector_id, job_id=None,
        )

        source_table_id = self._register_source_table(
            table_name=table_name,
            project_id=project_id,
            entity_type_id=entity_type_id,
            entity_code=entity_code,
            col_defs=col_defs,
            row_count=inserted,
            extraction_query=record.sql_text,
            source_object=None,
            user_id=user_id,
            display_name=display_name,
            description=description,
            wave_id=wave_id,
            operating_company_id=operating_company_id,
            batch_id=batch_id,
            sub_entity_id=sub_entity_id,
            erp_system_id=erp_system_id,
            connector_type=connector_type,
            source_system_name=source_system_name,
        )

        return {
            "success": True,
            "source_table_def_id": source_table_id,
            "table_name": table_name,
            "row_count": inserted,
            "column_count": len(col_defs),
            "column_definitions": col_defs,
            "message": f"Created source table '{table_name}' with {inserted} rows",
        }

    # -- From Raw Data (File Import) ----------------------------------------

    def create_source_table_from_data(
        self,
        columns: list[str],
        rows: list[list],
        project_id: str,
        entity_code: str,
        user_id: str,
        entity_type_id: str | None = None,
        table_name_override: str | None = None,
        display_name: str | None = None,
        description: str | None = None,
        wave_id: str | None = None,
        operating_company_id: str | None = None,
        batch_id: str | None = None,
        sub_entity_id: str | None = None,
        erp_system_id: str | None = None,
        connector_type: str | None = None,
        source_system_name: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a source table from raw data (columns + rows).
        Used by file imports — no query_id or connector needed.
        Same DDL → insert → register flow as extract_from_query_result().
        """
        if not columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No columns provided",
            )

        # Get project code
        project_row = self.db.execute(
            text("SELECT project_code FROM projects WHERE id = :pid"),
            {"pid": project_id},
        ).mappings().first()
        if not project_row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        project_code = project_row["project_code"]

        col_defs = infer_column_definitions(columns, rows)

        if table_name_override:
            table_name = sanitize_source_table_name(table_name_override)
        else:
            table_name = generate_source_table_name(project_code, entity_code)

        if self._table_exists(table_name):
            for v_num in range(2, 100):
                candidate = generate_source_table_name(project_code, entity_code, f"v{v_num}")
                if not self._table_exists(candidate):
                    table_name = candidate
                    break

        ddl, index_stmts = generate_source_table_ddl(table_name, col_defs)

        self.clientdata_db.execute(
            text(f'DROP TABLE IF EXISTS public."{table_name}" CASCADE')
        )
        self.clientdata_db.execute(text(ddl))
        for idx_stmt in index_stmts:
            self.clientdata_db.execute(text(idx_stmt))
        self.clientdata_db.flush()

        inserted = self._insert_rows(
            table_name, col_defs, rows,
            connector_id=None, job_id=None,
        )

        source_table_id = self._register_source_table(
            table_name=table_name,
            project_id=project_id,
            entity_type_id=entity_type_id,
            entity_code=entity_code,
            col_defs=col_defs,
            row_count=inserted,
            extraction_query=None,
            source_object=None,
            user_id=user_id,
            display_name=display_name,
            description=description,
            wave_id=wave_id,
            operating_company_id=operating_company_id,
            batch_id=batch_id,
            sub_entity_id=sub_entity_id,
            erp_system_id=erp_system_id,
            connector_type=connector_type,
            source_system_name=source_system_name,
        )

        return {
            "success": True,
            "source_table_def_id": source_table_id,
            "table_name": table_name,
            "row_count": inserted,
            "column_count": len(col_defs),
            "column_definitions": col_defs,
            "message": f"Created source table '{table_name}' with {inserted} rows",
        }

    # -- Internal -----------------------------------------------------------

    def _update_progress(
        self, job: DFMinerExtractionJob, pct: int, detail: str,
    ) -> None:
        job.progress_pct = pct
        job.progress_detail = detail
        self.db.flush()

    def _table_exists(self, table_name: str) -> bool:
        result = self.clientdata_db.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = 'public'
                      AND table_name = :table_name
                )
            """),
            {"table_name": table_name},
        )
        return result.scalar()

    def _insert_rows(
        self,
        table_name: str,
        col_defs: list[dict],
        rows: list[list],
        connector_id: str | None = None,
        job_id: str | None = None,
        on_progress: Any = None,
        job: DFMinerExtractionJob | None = None,
    ) -> int:
        """Insert data rows into source table using batch inserts."""
        col_names = [cd["name"] for cd in col_defs]
        std_cols = [
            "_src_row_num", "_src_transform_status",
            "_src_connector_id", "_src_extraction_job_id",
        ]
        all_cols = std_cols + col_names
        placeholders = ", ".join(f":{c}" for c in all_cols)
        col_list = ", ".join(f'"{c}"' for c in all_cols)

        insert_sql = text(
            f'INSERT INTO public."{table_name}" ({col_list}) VALUES ({placeholders})'
        )

        batch_size = 5000
        inserted = 0
        total_rows = len(rows)

        for batch_start in range(0, total_rows, batch_size):
            batch = rows[batch_start: batch_start + batch_size]
            params_list = []
            for row_idx, row in enumerate(batch):
                params: dict[str, Any] = {
                    "_src_row_num": batch_start + row_idx + 1,
                    "_src_transform_status": "raw",
                    "_src_connector_id": connector_id,
                    "_src_extraction_job_id": job_id,
                }
                for i, col_name in enumerate(col_names):
                    val = row[i] if i < len(row) else None
                    params[col_name] = str(val) if val is not None else None
                params_list.append(params)

            self.clientdata_db.execute(insert_sql, params_list)
            inserted += len(batch)

            if on_progress and job and total_rows > 0:
                pct = 60 + int((inserted / total_rows) * 30)
                on_progress(pct, f"Loaded {inserted}/{total_rows} rows")
                self._update_progress(job, pct, f"Loaded {inserted}/{total_rows} rows")

        self.clientdata_db.flush()
        return inserted

    def _register_source_table(
        self,
        table_name: str,
        project_id: str,
        entity_type_id: str | None,
        entity_code: str,
        col_defs: list[dict],
        row_count: int,
        extraction_query: str | None,
        source_object: str | None,
        user_id: str,
        display_name: str | None = None,
        description: str | None = None,
        wave_id: str | None = None,
        operating_company_id: str | None = None,
        batch_id: str | None = None,
        sub_entity_id: str | None = None,
        erp_system_id: str | None = None,
        connector_type: str | None = None,
        source_system_name: str | None = None,
    ) -> str:
        """Register source table in source_table_definitions (Client Data DB)."""
        source_table_id = str(uuid4())

        default_display = display_name or f"DFMiner: {entity_code} ({source_object or 'query'})"
        default_desc = description or (
            f"Extracted from {source_object or 'SQL query'} via DFMiner. "
            f"{row_count} rows, {len(col_defs)} columns."
        )

        self.clientdata_db.execute(
            text("""
                INSERT INTO source_table_definitions (
                    id, project_id, file_catalog_id,
                    table_name, display_name, description,
                    entity_type_id,
                    column_definitions, total_columns, row_count,
                    version, is_active,
                    wave_id, operating_company_id, batch_id,
                    sub_entity_id, erp_system_id,
                    connector_type, source_system_name,
                    extraction_query, extraction_source,
                    created_at, created_by
                ) VALUES (
                    :id, :project_id, NULL,
                    :table_name, :display_name, :description,
                    :entity_type_id,
                    :column_definitions, :total_columns, :row_count,
                    1, true,
                    :wave_id, :operating_company_id, :batch_id,
                    :sub_entity_id, :erp_system_id,
                    :connector_type, :source_system_name,
                    :extraction_query, 'dfminer_query',
                    CURRENT_TIMESTAMP, :created_by
                )
            """),
            {
                "id": source_table_id,
                "project_id": project_id,
                "table_name": table_name,
                "display_name": default_display,
                "description": default_desc,
                "entity_type_id": entity_type_id,
                "column_definitions": json.dumps(col_defs),
                "total_columns": len(col_defs),
                "row_count": row_count,
                "wave_id": wave_id,
                "operating_company_id": operating_company_id,
                "batch_id": batch_id,
                "sub_entity_id": sub_entity_id,
                "erp_system_id": erp_system_id,
                "connector_type": connector_type,
                "source_system_name": source_system_name,
                "extraction_query": extraction_query,
                "created_by": user_id,
            },
        )
        self.clientdata_db.flush()
        return source_table_id
