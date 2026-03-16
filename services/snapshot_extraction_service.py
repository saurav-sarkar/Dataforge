"""
SnapshotExtractionService — Orchestrates Fusion reference data extraction.

Phase 7 of Reference Data Framework.
Reads extraction templates (Platform DB), calls DFMiner BIP execution (HTTP),
maps columns, and inserts into ref_fusion_* target tables (Client Data DB).
Tracks progress via RefSnapshotObject status updates.
"""

import hashlib
import time
from datetime import datetime
from typing import Any, Callable, Optional
from uuid import UUID

import httpx
import structlog
from sqlalchemy import text
from sqlalchemy.orm import Session

from services.fusion_extraction_template_service import FusionExtractionTemplateService
from services.fusion_snapshot_service import FusionSnapshotService
from src.models.fusion_extraction_template import FusionExtractionTemplate
from src.models.ref_fusion_models import FusionInstance, RefSnapshotObject

logger = structlog.get_logger(__name__)

# Batch size for bulk inserts
INSERT_BATCH_SIZE = 500

# DFMiner HTTP timeout (seconds)
DFMINER_TIMEOUT = 300.0


class SnapshotExtractionService:
    """Orchestrate full or selective Fusion reference data extraction."""

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
        self.snapshot_svc = FusionSnapshotService(clientdata_db)
        self.template_svc = FusionExtractionTemplateService(platform_db)

    def extract_snapshot(
        self,
        snapshot_id: str,
        object_names: Optional[list[str]] = None,
        dfminer_base_url: str = "http://dfminer:8001/api/dfminer",
        progress_callback: Optional[Callable] = None,
    ) -> dict[str, Any]:
        """
        Orchestrate full or selective extraction for a snapshot.

        Steps:
        1. Load snapshot + instance from Client Data DB
        2. Load active templates from Platform DB (filter by bip_service)
        3. Register RefSnapshotObject per template (PENDING)
        4. For each template: call DFMiner, map columns, insert, track status
        5. Finalize snapshot via complete_snapshot()
        """
        start_time = time.time()

        # 1. Load snapshot + instance
        snapshot = self.snapshot_svc.get_snapshot(snapshot_id)
        if not snapshot:
            raise ValueError(f"Snapshot not found: {snapshot_id}")

        instance = self.snapshot_svc.get_instance(str(snapshot.instance_id))
        if not instance:
            raise ValueError(f"Fusion instance not found: {snapshot.instance_id}")

        if not instance.dfminer_connection_id:
            raise ValueError(
                f"Fusion instance '{instance.instance_code}' has no DFMiner connection configured"
            )

        connection_id = str(instance.dfminer_connection_id)

        # Mark snapshot RUNNING
        self.snapshot_svc.update_snapshot_status(snapshot_id, "RUNNING")
        self.clientdata_db.commit()

        # 2. Load active templates (filter by instance's bip_service if set)
        templates = self.template_svc.list_templates(
            active_only=True,
            bip_service=instance.bip_service,
        )

        # Apply selective filter if object_names provided
        if object_names:
            name_set = set(object_names)
            templates = [t for t in templates if t.object_name in name_set]

        if not templates:
            self.snapshot_svc.update_snapshot_status(
                snapshot_id, "FAILED",
                error_message="No active templates found for extraction",
            )
            self.clientdata_db.commit()
            return {
                "success": False,
                "snapshot_id": snapshot_id,
                "error": "No active templates found",
                "total_objects": 0,
                "rows_extracted": 0,
            }

        total = len(templates)

        # 3. Register snapshot objects (PENDING)
        object_map: dict[str, str] = {}  # object_name -> object_id
        for tmpl in templates:
            obj = self.snapshot_svc.register_object(
                snapshot_id=snapshot_id,
                object_name=tmpl.object_name,
                object_category=tmpl.object_category,
            )
            object_map[tmpl.object_name] = str(obj.id)
        self.clientdata_db.commit()

        # 4. Execute each template
        completed = 0
        cumulative_rows = 0
        errors: list[dict] = []

        for idx, tmpl in enumerate(templates):
            object_id = object_map[tmpl.object_name]

            # Report progress
            if progress_callback:
                elapsed = int(time.time() - start_time)
                progress_callback({
                    "step": f"Extracting {tmpl.display_name}...",
                    "progress": int(completed / total * 100),
                    "objects_completed": completed,
                    "total_objects": total,
                    "current_object": tmpl.object_name,
                    "current_category": tmpl.object_category,
                    "rows_extracted": cumulative_rows,
                    "elapsed_secs": elapsed,
                })

            # Mark object RUNNING
            self.snapshot_svc.update_object_status(object_id, "RUNNING")
            self.clientdata_db.commit()

            try:
                row_count, error_msg = self._execute_template(
                    template=tmpl,
                    snapshot_id=UUID(snapshot_id),
                    connection_id=connection_id,
                    dfminer_base_url=dfminer_base_url,
                )

                if error_msg:
                    self.snapshot_svc.update_object_status(
                        object_id, "FAILED",
                        error_message=error_msg,
                        target_table=tmpl.target_table,
                    )
                    self.clientdata_db.commit()
                    errors.append({"object": tmpl.object_name, "error": error_msg})
                    logger.warning(
                        "snapshot_object_failed",
                        snapshot_id=snapshot_id,
                        object_name=tmpl.object_name,
                        error=error_msg,
                    )
                else:
                    # Compute BIP SQL hash
                    sql_hash = hashlib.sha256(
                        tmpl.bip_sql_template.encode()
                    ).hexdigest()[:16]

                    self.snapshot_svc.update_object_status(
                        object_id, "SUCCESS",
                        record_count=row_count,
                        bip_sql_hash=sql_hash,
                        target_table=tmpl.target_table,
                    )
                    self.clientdata_db.commit()
                    cumulative_rows += row_count

                    logger.info(
                        "snapshot_object_extracted",
                        snapshot_id=snapshot_id,
                        object_name=tmpl.object_name,
                        row_count=row_count,
                    )

            except Exception as exc:
                self.clientdata_db.rollback()
                error_msg = f"Unexpected error: {str(exc)[:500]}"
                self.snapshot_svc.update_object_status(
                    object_id, "FAILED",
                    error_message=error_msg,
                    target_table=tmpl.target_table,
                )
                self.clientdata_db.commit()
                errors.append({"object": tmpl.object_name, "error": error_msg})
                logger.exception(
                    "snapshot_object_exception",
                    snapshot_id=snapshot_id,
                    object_name=tmpl.object_name,
                )

            completed += 1

        # 5. Finalize snapshot
        self.snapshot_svc.complete_snapshot(snapshot_id)
        self.clientdata_db.commit()

        elapsed = int(time.time() - start_time)

        # Final progress
        if progress_callback:
            snapshot = self.snapshot_svc.get_snapshot(snapshot_id)
            progress_callback({
                "step": f"Extraction complete — {snapshot.status}",
                "progress": 100,
                "objects_completed": total,
                "total_objects": total,
                "current_object": None,
                "current_category": None,
                "rows_extracted": cumulative_rows,
                "elapsed_secs": elapsed,
            })

        result = {
            "success": len(errors) == 0,
            "snapshot_id": snapshot_id,
            "total_objects": total,
            "objects_succeeded": total - len(errors),
            "objects_failed": len(errors),
            "rows_extracted": cumulative_rows,
            "elapsed_secs": elapsed,
            "errors": errors if errors else None,
        }

        logger.info("snapshot_extraction_complete", **result)
        return result

    def _execute_template(
        self,
        template: FusionExtractionTemplate,
        snapshot_id: UUID,
        connection_id: str,
        dfminer_base_url: str,
    ) -> tuple[int, Optional[str]]:
        """
        Execute one template: DFMiner call -> column map -> insert.
        Returns (row_count, error_message). error_message is None on success.
        """
        # Prepare SQL — substitute {snapshot_date} placeholder
        snapshot_date = datetime.utcnow().strftime("%Y-%m-%d")
        sql = template.bip_sql_template.replace("{snapshot_date}", snapshot_date)

        # Call DFMiner
        result = self._call_dfminer(
            connection_id=connection_id,
            sql=sql,
            max_rows=100000,
            dfminer_base_url=dfminer_base_url,
        )

        if "error" in result:
            return 0, f"DFMiner error: {result['error']}"

        columns = result.get("columns", [])
        rows = result.get("rows", [])

        if not rows:
            return 0, None  # success with 0 rows

        # Map columns and insert
        row_count = self._map_and_insert(
            template=template,
            snapshot_id=snapshot_id,
            columns=columns,
            rows=rows,
        )

        return row_count, None

    def _call_dfminer(
        self,
        connection_id: str,
        sql: str,
        max_rows: int,
        dfminer_base_url: str,
    ) -> dict[str, Any]:
        """HTTP call to DFMiner execute endpoint via httpx."""
        try:
            response = httpx.post(
                f"{dfminer_base_url}/execute",
                json={
                    "connection_id": connection_id,
                    "sql": sql,
                    "max_rows": max_rows,
                    "background": False,
                },
                headers={"X-User-Id": "system-extraction"},
                timeout=DFMINER_TIMEOUT,
            )

            if response.status_code != 200:
                return {
                    "error": f"DFMiner returned HTTP {response.status_code}: "
                             f"{response.text[:500]}"
                }

            return response.json()

        except httpx.TimeoutException:
            return {"error": f"DFMiner request timed out after {DFMINER_TIMEOUT}s"}
        except httpx.ConnectError:
            return {"error": "Cannot connect to DFMiner service"}
        except Exception as exc:
            return {"error": f"DFMiner HTTP error: {str(exc)[:500]}"}

    def _map_and_insert(
        self,
        template: FusionExtractionTemplate,
        snapshot_id: UUID,
        columns: list[str],
        rows: list[list],
    ) -> int:
        """
        Map BIP columns -> ref_fusion_* columns, bulk insert with ON CONFLICT.
        Returns number of rows inserted/updated.
        """
        column_mapping = template.column_mapping or {}
        target_table = template.target_table
        conflict_columns = template.conflict_columns or []

        # Build mapped rows
        mapped_rows = []
        for row in rows:
            record: dict[str, Any] = {"snapshot_id": str(snapshot_id)}
            for i, col_name in enumerate(columns):
                if i >= len(row):
                    break
                target_col = column_mapping.get(col_name)
                if target_col and not target_col.startswith("_lookup_"):
                    record[target_col] = row[i]
            mapped_rows.append(record)

        if not mapped_rows:
            return 0

        # Determine columns for INSERT
        insert_cols = list(mapped_rows[0].keys())
        update_cols = [
            c for c in insert_cols
            if c not in conflict_columns and c != "id"
        ]

        # Build parameterized SQL
        col_list = ", ".join(insert_cols)
        param_list = ", ".join(f":{c}" for c in insert_cols)
        conflict_list = ", ".join(conflict_columns)
        update_set = ", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)

        if update_cols:
            upsert_sql = text(f"""
                INSERT INTO {target_table} (id, {col_list})
                VALUES (gen_random_uuid(), {param_list})
                ON CONFLICT ({conflict_list})
                DO UPDATE SET {update_set}, updated_at = NOW()
            """)
        else:
            # No columns to update — just skip conflicts
            upsert_sql = text(f"""
                INSERT INTO {target_table} (id, {col_list})
                VALUES (gen_random_uuid(), {param_list})
                ON CONFLICT ({conflict_list}) DO NOTHING
            """)

        # Execute in batches
        total_inserted = 0
        for batch_start in range(0, len(mapped_rows), INSERT_BATCH_SIZE):
            batch = mapped_rows[batch_start:batch_start + INSERT_BATCH_SIZE]
            self.clientdata_db.execute(upsert_sql, batch)
            self.clientdata_db.commit()
            total_inserted += len(batch)

        logger.info(
            "snapshot_data_inserted",
            target_table=target_table,
            rows=total_inserted,
            batch_count=(total_inserted + INSERT_BATCH_SIZE - 1) // INSERT_BATCH_SIZE,
        )

        return total_inserted
