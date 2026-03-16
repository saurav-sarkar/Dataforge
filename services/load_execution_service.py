"""
Load Execution Service — Phase 5B: Oracle POST Execution + Response Capture

Orchestrates per-row POST to Oracle Fusion using OracleHTTPClient.
For each pending row in a load table:
1. Build POST payload from load table row (column_definitions.api_field_name)
2. POST to Oracle Fusion endpoint
3. Capture response immediately:
   - Store full response → _oracle_response
   - Extract primary Oracle ID → _oracle_id
   - Update _load_status, _load_timestamp, _error_message
4. Save audit in OracleFusionLoadDetail (Platform DB)
5. Delegate response capture to ResponseCaptureService
"""
import re
import time
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.models.oracle_fusion_models import (
    OracleFusionEndpoint,
    OracleFusionLoadExecution,
    OracleFusionLoadDetail,
)
from src.models.table_registry_clientdata_models import LoadTableDefinition
from src.models.oracle_models import OracleAPIConfig
from services.oracle_auth_handler import OracleAuthHandler
from services.oracle_http_client import OracleHTTPClient
from services.payload_builder_service import PayloadBuilderService

logger = logging.getLogger(__name__)


# Standard load table columns — skip these when building POST payload
STANDARD_COLUMN_PREFIXES = ('_load_', '_src_', '_oracle_', '_error_', '_retry_',
                            '_created_', '_updated_', '_validation_', '_execution_',
                            '_parent_')


class LoadExecutionService:
    """Service for executing Oracle POST loads from load table data."""

    def __init__(self, platform_db: Session, clientdata_db: Session):
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db

    # ─── Execution Lifecycle ─────────────────────────────────────────────

    def create_execution(
        self,
        endpoint_id: UUID,
        load_table_id: UUID,
        project_id: UUID,
        user_id: str,
        execution_mode: str = "serial",
        batch_size: int = 50,
        dry_run: bool = False,
        record_filter: Optional[Dict[str, Any]] = None,
        mapping_id: Optional[UUID] = None,
    ) -> OracleFusionLoadExecution:
        """Create a load execution record and count pending rows."""
        # Validate endpoint exists
        endpoint = self.platform_db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == endpoint_id,
            OracleFusionEndpoint.is_active == True,
        ).first()
        if not endpoint:
            raise ValueError(f"Endpoint {endpoint_id} not found or inactive")

        # Validate load table exists in Client Data DB
        load_table = self.clientdata_db.query(LoadTableDefinition).filter(
            LoadTableDefinition.id == load_table_id,
            LoadTableDefinition.is_active == True,
        ).first()
        if not load_table:
            raise ValueError(f"Load table {load_table_id} not found or inactive")

        # Count pending records
        count_sql = text(
            f'SELECT COUNT(*) FROM "public"."{load_table.table_name}" '
            f"WHERE _load_status = 'pending'"
        )
        total_records = self.clientdata_db.execute(count_sql).scalar() or 0
        if total_records == 0 and not dry_run:
            raise ValueError("No pending records in load table")
        # Apply record_filter limit to total_records for accurate progress
        if record_filter and record_filter.get("limit"):
            total_records = min(total_records, int(record_filter["limit"]))

        # Get Oracle API config for the endpoint's project
        api_config = self.platform_db.query(OracleAPIConfig).filter(
            OracleAPIConfig.project_id == project_id,
            OracleAPIConfig.is_active == True,
        ).first()

        execution = OracleFusionLoadExecution(
            id=uuid4(),
            endpoint_id=endpoint_id,
            project_id=project_id,
            execution_mode=execution_mode,
            total_records=total_records,
            status="pending",
            oracle_environment=api_config.environment if api_config else None,
            oracle_pod_url=api_config.instance_url if api_config else None,
            oracle_username=api_config.username if api_config else None,
            initiated_by=user_id,
            load_table_id=str(load_table_id),
            mapping_id=mapping_id,
            record_filter=record_filter,
        )
        self.platform_db.add(execution)
        self.platform_db.commit()
        self.platform_db.refresh(execution)
        return execution

    def get_execution(self, execution_id: UUID) -> Optional[OracleFusionLoadExecution]:
        return self.platform_db.query(OracleFusionLoadExecution).filter(
            OracleFusionLoadExecution.id == execution_id
        ).first()

    def list_executions(
        self,
        project_id: Optional[UUID] = None,
        endpoint_id: Optional[UUID] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[OracleFusionLoadExecution], int]:
        q = self.platform_db.query(OracleFusionLoadExecution)
        if project_id:
            q = q.filter(OracleFusionLoadExecution.project_id == project_id)
        if endpoint_id:
            q = q.filter(OracleFusionLoadExecution.endpoint_id == endpoint_id)
        if status:
            q = q.filter(OracleFusionLoadExecution.status == status)
        total = q.count()
        items = q.order_by(OracleFusionLoadExecution.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def cancel_execution(self, execution_id: UUID, user_id: str, reason: Optional[str] = None):
        execution = self.get_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")
        if execution.status not in ("pending", "queued", "running"):
            raise ValueError(f"Cannot cancel execution in status '{execution.status}'")
        execution.status = "cancelled"
        execution.completed_at = datetime.utcnow()
        self.platform_db.commit()
        return execution

    # ─── Load Execution Core ─────────────────────────────────────────────

    def execute_load(
        self,
        execution_id: UUID,
        batch_size: int = 50,
        dry_run: bool = False,
        progress_callback: Optional[callable] = None,
    ) -> Dict[str, Any]:
        """
        Execute the Oracle POST load.
        Called from Celery task — runs synchronously within the worker.

        Args:
            progress_callback: Optional callable(records_processed, total, status)
                               for Celery progress state updates.
        """
        execution = self.get_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        # Mark as running
        execution.status = "running"
        execution.started_at = datetime.utcnow()
        self.platform_db.commit()

        # Load endpoint config
        endpoint = self.platform_db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == execution.endpoint_id
        ).first()
        if not endpoint:
            raise ValueError(f"Endpoint {execution.endpoint_id} not found")

        # Load table definition from Client Data DB
        # Prefer load_table_id stored on execution; fallback to endpoint lookup
        load_table = None
        if execution.load_table_id:
            load_table = self.clientdata_db.query(LoadTableDefinition).filter(
                LoadTableDefinition.id == execution.load_table_id,
                LoadTableDefinition.is_active == True,
            ).first()
        if not load_table:
            load_table = self.clientdata_db.query(LoadTableDefinition).filter(
                LoadTableDefinition.endpoint_id == endpoint.id,
                LoadTableDefinition.is_active == True,
            ).first()
        if not load_table:
            raise ValueError(f"Load table for endpoint {endpoint.endpoint_code} not found")

        # Build column → api_field_name map from column_definitions
        col_to_api = self._build_column_api_map(load_table.column_definitions)

        # Initialize PayloadBuilderService for nested payload construction
        payload_builder = PayloadBuilderService(self.platform_db, self.clientdata_db)

        # Initialize response capture services (reuse across rows for caching)
        from services.response_capture_service import ResponseCaptureService
        from services.response_table_service import ResponseTableService
        capture_svc = ResponseCaptureService(self.platform_db, self.clientdata_db)
        resp_table_svc = ResponseTableService(self.platform_db, self.clientdata_db)

        # Set up Oracle HTTP client (modern auth stack)
        api_config = self.platform_db.query(OracleAPIConfig).filter(
            OracleAPIConfig.project_id == execution.project_id,
            OracleAPIConfig.is_active == True,
        ).first()
        if not api_config:
            raise ValueError("No active Oracle API config for project")

        auth_handler = OracleAuthHandler(api_config)
        http_client = OracleHTTPClient(api_config, auth_handler)

        # Build POST URL from endpoint — resolve template variables
        post_url = endpoint.rest_endpoint_url
        if post_url and '{pod_base_url}' in post_url:
            pod_url = (api_config.instance_url or '').rstrip('/')
            rest_ver = api_config.api_version_path or api_config.rest_api_version or '11.13.18.05'
            post_url = post_url.replace('{pod_base_url}', pod_url).replace('{rest_version}', rest_ver)
        # If URL is a relative path (no scheme), prepend the instance base URL
        if post_url and post_url.startswith('/') and api_config.instance_url:
            post_url = api_config.instance_url.rstrip('/') + post_url

        # Check for remaining template variables (e.g., {SupplierId}) — child endpoints
        # These will be resolved per-row from _parent_oracle_id
        has_parent_id_template = bool(post_url and re.search(r'\{[^}]+\}', post_url))
        post_url_template = post_url if has_parent_id_template else None

        if not has_parent_id_template and (not post_url or '{' in post_url):
            post_url = http_client._build_api_url()

        # Get response capture config
        response_id_field = endpoint.response_id_field or "Id"

        # Build optional record_filter WHERE clause
        record_filter_clause = ""
        record_filter_params: Dict[str, Any] = {}
        max_records = 0  # 0 = unlimited
        if execution.record_filter:
            src_ids = execution.record_filter.get("_src_ids") or execution.record_filter.get("src_ids")
            if src_ids and isinstance(src_ids, list):
                placeholders = ", ".join([f":rf_{i}" for i in range(len(src_ids))])
                record_filter_clause = f" AND CAST(_src_id AS text) IN ({placeholders})"
                for i, sid in enumerate(src_ids):
                    record_filter_params[f"rf_{i}"] = str(sid)
            # Support limit in record_filter to cap total records processed
            if execution.record_filter.get("limit"):
                max_records = int(execution.record_filter["limit"])

        # Process in batches (status-based pagination — pending rows change status after processing)
        records_succeeded = 0
        records_failed = 0
        records_skipped = 0
        records_processed = 0

        try:
            while True:
                # Fetch batch of pending rows
                batch_sql = text(
                    f'SELECT * FROM "public"."{load_table.table_name}" '
                    f"WHERE _load_status = 'pending'"
                    f"{record_filter_clause} "
                    f"ORDER BY _created_at "
                    f"LIMIT :limit OFFSET :offset"
                )
                result = self.clientdata_db.execute(
                    batch_sql, {"limit": batch_size, "offset": 0, **record_filter_params}
                )
                rows = result.mappings().all()
                if not rows:
                    break

                for row in rows:
                    # Check max_records limit from record_filter
                    if max_records > 0 and records_processed >= max_records:
                        break

                    row_data = dict(row)
                    load_id = row_data.get("_load_id")
                    src_id = row_data.get("_src_id")

                    # Check cancellation
                    self.platform_db.refresh(execution)
                    if execution.status == "cancelled":
                        break

                    records_processed += 1

                    # Build nested POST payload (dynamic, entity-agnostic)
                    payload = payload_builder.build_payload(
                        endpoint, row_data, col_to_api,
                        include_children=True, writable_only=True, trim=True,
                    )

                    if dry_run:
                        # Dry run — validate only, don't POST
                        self._update_load_row(
                            load_table.table_name, load_id,
                            status="validated",
                            oracle_response={"dry_run": True, "payload": payload},
                        )
                        records_succeeded += 1
                        continue

                    # Resolve per-row URL for child endpoints with parent ID template
                    row_post_url = post_url
                    if post_url_template:
                        parent_oracle_id = row_data.get("_parent_oracle_id")

                        # Auto-resolve parent Oracle ID if not pre-injected
                        if not parent_oracle_id and src_id and endpoint.rest_parent_endpoint_id:
                            try:
                                from services.parent_id_resolver_service import ParentIdResolverService
                                resolver = ParentIdResolverService(self.platform_db, self.clientdata_db)
                                parent_ep = self.platform_db.query(OracleFusionEndpoint).filter(
                                    OracleFusionEndpoint.id == endpoint.rest_parent_endpoint_id,
                                ).first()
                                if parent_ep:
                                    parent_oracle_id = resolver.resolve_parent_oracle_id(
                                        parent_ep, str(src_id),
                                    )
                                    if parent_oracle_id:
                                        # Inject into load table row for future reference
                                        self._update_parent_oracle_id(
                                            load_table.table_name, load_id, parent_oracle_id,
                                        )
                            except Exception as resolve_err:
                                logger.warning(
                                    "Parent Oracle ID auto-resolve failed",
                                    extra={"error": str(resolve_err), "src_id": str(src_id)},
                                )

                        if parent_oracle_id:
                            row_post_url = re.sub(
                                r'\{[^}]+\}', str(parent_oracle_id),
                                post_url_template, count=1,
                            )
                        else:
                            # No parent Oracle ID — skip this row
                            self._update_load_row(
                                load_table.table_name, load_id,
                                status="failed",
                                error_message="Missing _parent_oracle_id for child endpoint — parent not loaded or response not captured",
                            )
                            self._save_load_detail(
                                execution_id=execution.id,
                                endpoint_id=endpoint.id,
                                source_record_id=str(src_id) if src_id else None,
                                request_payload=payload,
                                load_status="failed",
                                error_message="Missing _parent_oracle_id for child endpoint",
                            )
                            records_failed += 1
                            execution.records_processed = records_processed
                            execution.records_succeeded = records_succeeded
                            execution.records_failed = records_failed
                            self.platform_db.commit()
                            continue

                    # POST to Oracle
                    start_time = time.time()
                    try:
                        response_data = http_client.post(row_post_url, data=payload)
                        processing_time_ms = int((time.time() - start_time) * 1000)

                        # Extract Oracle ID from response
                        oracle_id = self._extract_oracle_id(response_data, response_id_field)

                        # Update load table row
                        self._update_load_row(
                            load_table.table_name, load_id,
                            status="success",
                            oracle_id=oracle_id,
                            oracle_response=response_data,
                        )

                        # Save audit detail in Platform DB
                        self._save_load_detail(
                            execution_id=execution.id,
                            endpoint_id=endpoint.id,
                            source_record_id=str(src_id) if src_id else None,
                            request_payload=payload,
                            response_status_code=200,
                            response_body=response_data,
                            oracle_ids={response_id_field: oracle_id} if oracle_id else None,
                            load_status="success",
                            processing_time_ms=processing_time_ms,
                        )

                        # Response capture — always capture, even when oracle_id is None
                        # (response data is still valuable for audit and debugging)
                        try:
                            capture_svc.capture_post_response(
                                endpoint=endpoint,
                                response_data=response_data,
                                src_id=str(src_id) if src_id else None,
                                load_id=str(load_id) if load_id else None,
                                oracle_environment=execution.oracle_environment,
                            )
                        except Exception as cap_err:
                            logger.warning(
                                "Response capture (config-based) failed (non-fatal)",
                                extra={"error": str(cap_err), "load_id": str(load_id)},
                            )

                        # Dynamic response table — captures full response into
                        # resp_{endpoint_code}_{exec_short_id} with schema inferred from JSON
                        try:
                            resp_table_svc.capture_response(
                                endpoint_code=endpoint.endpoint_code,
                                execution_id=str(execution.id),
                                response_data=response_data,
                                src_id=str(src_id) if src_id else None,
                                load_id=str(load_id) if load_id else None,
                                http_status_code=200,
                                oracle_environment=execution.oracle_environment,
                                project_id=str(execution.project_id) if execution.project_id else None,
                                endpoint_name=endpoint.endpoint_name,
                            )
                        except Exception as resp_err:
                            logger.warning(
                                "Dynamic response table capture failed (non-fatal)",
                                extra={"error": str(resp_err), "load_id": str(load_id)},
                            )

                        records_succeeded += 1

                    except Exception as post_err:
                        processing_time_ms = int((time.time() - start_time) * 1000)
                        error_msg = str(post_err)

                        self._update_load_row(
                            load_table.table_name, load_id,
                            status="failed",
                            error_message=error_msg,
                        )

                        self._save_load_detail(
                            execution_id=execution.id,
                            endpoint_id=endpoint.id,
                            source_record_id=str(src_id) if src_id else None,
                            request_payload=payload,
                            load_status="failed",
                            error_message=error_msg,
                            processing_time_ms=processing_time_ms,
                        )
                        records_failed += 1

                    # Update progress
                    execution.records_processed = records_processed
                    execution.records_succeeded = records_succeeded
                    execution.records_failed = records_failed
                    execution.records_skipped = records_skipped
                    self.platform_db.commit()

                    # Notify Celery of progress
                    if progress_callback:
                        total = execution.total_records or 0
                        progress_callback(records_processed, total, execution.status)

                if execution.status == "cancelled":
                    break
                # Stop if max_records limit reached
                if max_records > 0 and records_processed >= max_records:
                    break

        except Exception as e:
            logger.error(f"Load execution {execution_id} failed: {e}")
            execution.status = "failed"
            execution.error_summary = {"error": str(e)}
            execution.completed_at = datetime.utcnow()
            self.platform_db.commit()
            raise
        finally:
            http_client.close()

        # Finalize
        execution.records_processed = records_processed
        execution.records_succeeded = records_succeeded
        execution.records_failed = records_failed
        execution.records_skipped = records_skipped
        execution.completed_at = datetime.utcnow()
        if execution.started_at:
            execution.duration_seconds = int(
                (execution.completed_at - execution.started_at).total_seconds()
            )

        if execution.status != "cancelled":
            if records_failed == 0:
                execution.status = "completed"
            elif records_succeeded > 0:
                execution.status = "completed_with_errors"
            else:
                execution.status = "failed"

        self.platform_db.commit()

        return {
            "execution_id": str(execution.id),
            "status": execution.status,
            "total_records": execution.total_records,
            "records_succeeded": records_succeeded,
            "records_failed": records_failed,
            "duration_seconds": execution.duration_seconds,
        }

    # ─── Helpers ─────────────────────────────────────────────────────────

    def _build_column_api_map(self, column_definitions: Any) -> Dict[str, str]:
        """
        Build mapping: load table column name → Oracle API field name.
        Skips standard tracking columns.
        """
        col_map = {}
        if isinstance(column_definitions, list):
            for col_def in column_definitions:
                col_name = col_def.get("name", "")
                api_name = col_def.get("api_field_name")
                if api_name and not any(col_name.startswith(p) for p in STANDARD_COLUMN_PREFIXES):
                    col_map[col_name] = api_name
        elif isinstance(column_definitions, dict):
            for col_name, col_def in column_definitions.items():
                if isinstance(col_def, dict):
                    api_name = col_def.get("api_field_name")
                    if api_name and not any(col_name.startswith(p) for p in STANDARD_COLUMN_PREFIXES):
                        col_map[col_name] = api_name
        return col_map

    def _build_payload(
        self, row_data: Dict[str, Any], col_to_api: Dict[str, str]
    ) -> Dict[str, Any]:
        """Build Oracle POST JSON payload from a load table row."""
        payload = {}
        for col_name, api_field in col_to_api.items():
            value = row_data.get(col_name)
            if value is not None:
                payload[api_field] = value
        return payload

    def _extract_oracle_id(
        self, response_data: Dict[str, Any], id_field: str
    ) -> Optional[str]:
        """Extract the primary Oracle ID from the POST response."""
        if not response_data:
            return None
        val = response_data.get(id_field)
        return str(val) if val is not None else None

    def _update_load_row(
        self,
        table_name: str,
        load_id: Any,
        status: str,
        oracle_id: Optional[str] = None,
        oracle_response: Optional[Dict] = None,
        error_message: Optional[str] = None,
    ):
        """Update a load table row with POST result."""
        set_parts = [
            "_load_status = :status",
            "_load_timestamp = NOW()",
            "_updated_at = NOW()",
        ]
        params: Dict[str, Any] = {"status": status, "load_id": str(load_id)}

        if oracle_id is not None:
            set_parts.append("_oracle_id = :oracle_id")
            params["oracle_id"] = oracle_id
        if oracle_response is not None:
            set_parts.append("_oracle_response = CAST(:oracle_response AS jsonb)")
            params["oracle_response"] = json.dumps(oracle_response, default=str)
        if error_message is not None:
            set_parts.append("_error_message = :error_message")
            params["error_message"] = error_message[:4000]
        if status == "failed":
            set_parts.append("_retry_count = _retry_count + 1")

        sql = text(
            f'UPDATE "public"."{table_name}" '
            f"SET {', '.join(set_parts)} "
            f"WHERE _load_id = CAST(:load_id AS uuid)"
        )
        self.clientdata_db.execute(sql, params)
        self.clientdata_db.commit()

    def _update_parent_oracle_id(
        self,
        table_name: str,
        load_id: Any,
        parent_oracle_id: str,
    ):
        """Inject resolved parent Oracle ID into a child load table row."""
        sql = text(
            f'UPDATE "public"."{table_name}" '
            f'SET "_parent_oracle_id" = :parent_oracle_id, '
            f'    "_updated_at" = NOW() '
            f'WHERE "_load_id" = CAST(:load_id AS uuid)'
        )
        self.clientdata_db.execute(sql, {
            "parent_oracle_id": parent_oracle_id,
            "load_id": str(load_id),
        })
        self.clientdata_db.commit()

    def _save_load_detail(
        self,
        execution_id: UUID,
        endpoint_id: UUID,
        source_record_id: Optional[str],
        request_payload: Optional[Dict] = None,
        response_status_code: Optional[int] = None,
        response_body: Optional[Dict] = None,
        oracle_ids: Optional[Dict] = None,
        load_status: str = "success",
        error_message: Optional[str] = None,
        processing_time_ms: Optional[int] = None,
    ):
        """Save per-record audit trail in Platform DB."""
        detail = OracleFusionLoadDetail(
            id=uuid4(),
            execution_id=execution_id,
            endpoint_id=endpoint_id,
            source_record_id=source_record_id,
            request_payload=request_payload,
            response_status_code=response_status_code,
            response_body=response_body,
            oracle_ids_captured=oracle_ids,
            load_status=load_status,
            error_message=error_message,
            processing_time_ms=processing_time_ms,
        )
        self.platform_db.add(detail)
        self.platform_db.commit()
