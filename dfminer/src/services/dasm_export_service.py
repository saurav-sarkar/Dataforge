"""
DFMiner — DASM Export Service
Exports query results to DASM file catalog via MinIO + Platform DB insert.
"""
import csv
import hashlib
import io
import json
import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.models.dasm_file_catalog import DASMFileCatalog
from src.models.query_history import DFMinerQueryHistory
from src.core.minio_client import minio_client
from src.schemas.export import SendToDASMRequest, SendToDASMResponse

logger = logging.getLogger(__name__)


class DASMExportService:
    """Exports DFMiner query results to DASM's file catalog."""

    def __init__(self, db: Session):
        self.db = db

    def send_to_dasm(
        self,
        req: SendToDASMRequest,
        user_id: str,
        username: str | None = None,
    ) -> SendToDASMResponse:
        """
        Export a completed query's results to DASM.

        Flow:
        1. Load query history record (validate ownership + completed status)
        2. Convert result_data to CSV bytes
        3. Upload to MinIO: dataforge-files/dfminer-exports/{project_code}/{uuid}.csv
        4. Create file_catalog entry in Platform DB
        5. Return file_id for DASM
        """
        # 1. Load and validate query
        record = (
            self.db.query(DFMinerQueryHistory)
            .filter(DFMinerQueryHistory.id == req.query_id)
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

        # 2. Convert to CSV bytes
        csv_bytes = self._to_csv_bytes(columns, rows)
        sha256 = hashlib.sha256(csv_bytes).hexdigest()

        # 3. Upload to MinIO
        now = datetime.now(timezone.utc)
        file_id = str(uuid4())
        timestamp_str = now.strftime("%Y%m%d_%H%M%S")
        object_key = (
            f"dfminer-exports/{req.project_code}/{timestamp_str}/"
            f"dfminer-{req.query_id[:8]}.csv"
        )
        filename = f"dfminer-{req.query_id[:8]}.csv"

        try:
            upload_result = minio_client.upload_bytes(
                object_name=object_key,
                data=csv_bytes,
                content_type="text/csv",
            )
        except Exception as e:
            logger.error("MinIO upload failed: %s", e)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to upload to object storage: {e}",
            )

        # 4. Create FileCatalog entry
        tags = json.dumps({
            "source": "dfminer",
            "query_id": req.query_id,
            "connection_id": record.connection_id,
            "row_count": len(rows),
            "column_count": len(columns),
        })

        file_size = upload_result["file_size_bytes"]
        file_entry = DASMFileCatalog(
            file_id=file_id,
            project_id=req.project_id,
            project_code=req.project_code,
            wave_id=req.wave_id,
            entity_type_id=req.entity_type_id,
            original_filename=filename,
            stored_filename=filename,
            file_path=object_key,
            minio_bucket=upload_result["bucket"],
            minio_object_key=object_key,
            file_size_bytes=file_size,
            file_size_mb=f"{file_size / (1024 * 1024):.2f}",
            mime_type="text/csv",
            file_extension=".csv",
            sha256_hash=sha256,
            processing_status="uploaded",
            is_validated=False,
            uploaded_by=user_id,
            uploaded_by_username=username,
            upload_timestamp=now,
            file_purpose="data_extraction",
            file_category="dfminer_export",
            file_description=req.description or f"DFMiner query export ({len(rows)} rows)",
            file_tags=tags,
            is_deleted=False,
            created_at=now,
            created_by=user_id,
        )
        self.db.add(file_entry)
        self.db.flush()

        logger.info(
            "Exported query %s to DASM: file_id=%s, object_key=%s, rows=%d",
            req.query_id, file_id, object_key, len(rows),
        )

        return SendToDASMResponse(
            success=True,
            file_id=file_id,
            rows_exported=len(rows),
            file_size_bytes=file_size,
            minio_object_key=object_key,
            message=f"Exported {len(rows)} rows to DASM project {req.project_code}",
        )

    @staticmethod
    def _to_csv_bytes(columns: list[str], rows: list[list]) -> bytes:
        """Convert columns + rows to CSV bytes."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(columns)
        writer.writerows(rows)
        return buffer.getvalue().encode("utf-8")
