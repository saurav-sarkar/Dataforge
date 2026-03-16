"""
DFMiner — File Import Service
Upload, parse, and manage file imports (csv, xlsx, xls).
Parsed data stored as JSONB in DFMinerFileImport.result_data
using the same {columns, rows} format as DFMinerQueryHistory.
"""
from __future__ import annotations

import csv
import io
import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.file_import import DFMinerFileImport

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}


class FileImportService:
    """Upload, parse, and manage file imports."""

    def __init__(self, db: Session):
        self.db = db

    async def upload_and_parse(
        self,
        file: UploadFile,
        user_id: str,
        sheet_name: str | None = None,
        display_name: str | None = None,
        description: str | None = None,
        save_to_minio: bool = False,
    ) -> dict[str, Any]:
        """
        Read uploaded file bytes → parse csv/xlsx/xls → store as DFMinerFileImport.
        Optionally upload the raw file to MinIO.
        """
        filename = file.filename or "unknown"
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format: .{ext}. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
            )

        raw_bytes = await file.read()
        file_size = len(raw_bytes)
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File too large ({file_size:,} bytes). Max: {MAX_FILE_SIZE:,} bytes.",
            )
        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File is empty.",
            )

        # Parse
        try:
            columns, rows, parsed_sheet = self._parse_file(raw_bytes, ext, sheet_name)
        except Exception as e:
            record = DFMinerFileImport(
                id=str(uuid4()),
                original_filename=filename,
                file_format=ext,
                file_size_bytes=file_size,
                status="failed",
                error_message=str(e)[:2000],
                row_count=0,
                column_count=0,
                uploaded_by=user_id,
                display_name=display_name,
                description=description,
                created_by=user_id,
                updated_by=user_id,
            )
            self.db.add(record)
            self.db.flush()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to parse file: {e}",
            )

        # Optional MinIO upload (non-fatal)
        minio_key = None
        if save_to_minio:
            minio_key = self._upload_to_minio(raw_bytes, filename, ext)

        record = DFMinerFileImport(
            id=str(uuid4()),
            original_filename=filename,
            file_format=ext,
            file_size_bytes=file_size,
            status="parsed",
            result_data={"columns": columns, "rows": rows},
            row_count=len(rows),
            column_count=len(columns),
            sheet_name=parsed_sheet,
            minio_object_key=minio_key,
            uploaded_by=user_id,
            display_name=display_name,
            description=description,
            created_by=user_id,
            updated_by=user_id,
        )
        self.db.add(record)
        self.db.flush()

        logger.info(
            "Parsed file '%s': %d columns, %d rows (id=%s)",
            filename, len(columns), len(rows), record.id[:8],
        )

        return {
            "id": record.id,
            "original_filename": filename,
            "file_format": ext,
            "file_size_bytes": file_size,
            "status": "parsed",
            "row_count": len(rows),
            "column_count": len(columns),
            "columns": columns,
            "sheet_name": parsed_sheet,
            "minio_object_key": minio_key,
            "display_name": display_name,
            "message": f"Parsed {len(rows)} rows, {len(columns)} columns from '{filename}'",
        }

    def get_import(self, import_id: str, user_id: str) -> DFMinerFileImport:
        """Fetch by ID (validated by user ownership)."""
        record = (
            self.db.query(DFMinerFileImport)
            .filter(DFMinerFileImport.id == import_id)
            .filter(DFMinerFileImport.uploaded_by == user_id)
            .first()
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File import not found",
            )
        return record

    def list_imports(
        self,
        user_id: str,
        status_filter: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Paginated list of user's file imports."""
        q = self.db.query(DFMinerFileImport).filter(
            DFMinerFileImport.uploaded_by == user_id,
        )
        if status_filter:
            q = q.filter(DFMinerFileImport.status == status_filter)

        total = q.with_entities(func.count(DFMinerFileImport.id)).scalar() or 0
        items = q.order_by(DFMinerFileImport.created_at.desc()).offset(skip).limit(limit).all()

        return {
            "items": [
                {
                    "id": r.id,
                    "original_filename": r.original_filename,
                    "file_format": r.file_format,
                    "file_size_bytes": r.file_size_bytes,
                    "status": r.status,
                    "row_count": r.row_count,
                    "column_count": r.column_count,
                    "sheet_name": r.sheet_name,
                    "display_name": r.display_name,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in items
            ],
            "total": total,
            "skip": skip,
            "limit": limit,
        }

    def delete_import(self, import_id: str, user_id: str) -> None:
        """Delete a file import record."""
        record = self.get_import(import_id, user_id)
        self.db.delete(record)
        self.db.flush()
        logger.info("Deleted file import %s (%s)", import_id[:8], record.original_filename)

    # -- Parsing ----------------------------------------------------------------

    def _parse_file(
        self,
        raw_bytes: bytes,
        ext: str,
        sheet_name: str | None,
    ) -> tuple[list[str], list[list], str | None]:
        """Parse raw bytes into (columns, rows, parsed_sheet_name)."""
        if ext == "csv":
            return self._parse_csv(raw_bytes)
        elif ext in ("xlsx", "xls"):
            return self._parse_excel(raw_bytes, ext, sheet_name)
        else:
            raise ValueError(f"Unsupported format: {ext}")

    def _parse_csv(self, raw_bytes: bytes) -> tuple[list[str], list[list], None]:
        """Parse CSV with encoding detection."""
        text_content = None
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                text_content = raw_bytes.decode(encoding)
                break
            except (UnicodeDecodeError, ValueError):
                continue

        if text_content is None:
            raise ValueError("Could not decode CSV file (tried utf-8-sig, utf-8, latin-1)")

        reader = csv.reader(io.StringIO(text_content))
        all_rows = list(reader)
        if not all_rows:
            raise ValueError("CSV file is empty")

        columns = [str(c).strip() for c in all_rows[0]]
        if not any(columns):
            raise ValueError("CSV header row is empty")

        rows = []
        for row in all_rows[1:]:
            # Pad or trim to match column count; convert to string or None
            padded = []
            for i in range(len(columns)):
                val = row[i].strip() if i < len(row) and row[i].strip() else None
                padded.append(val)
            rows.append(padded)

        return columns, rows, None

    def _parse_excel(
        self,
        raw_bytes: bytes,
        ext: str,
        sheet_name: str | None,
    ) -> tuple[list[str], list[list], str | None]:
        """Parse Excel using pandas (all values as strings)."""
        import pandas as pd

        engine = "openpyxl" if ext == "xlsx" else "xlrd"
        try:
            df = pd.read_excel(
                io.BytesIO(raw_bytes),
                engine=engine,
                sheet_name=sheet_name or 0,
                dtype=str,
                na_filter=False,
            )
        except Exception as e:
            raise ValueError(f"Failed to read Excel file: {e}")

        actual_sheet = sheet_name or (df.columns.name if hasattr(df.columns, "name") else None)

        columns = [str(c).strip() for c in df.columns.tolist()]
        if not any(columns):
            raise ValueError("Excel header row is empty")

        rows = []
        for _, row_data in df.iterrows():
            row = []
            for val in row_data:
                s = str(val).strip() if val and str(val).strip() else None
                row.append(s)
            rows.append(row)

        return columns, rows, actual_sheet

    # -- MinIO ------------------------------------------------------------------

    def _upload_to_minio(self, raw_bytes: bytes, filename: str, ext: str) -> str | None:
        """Upload raw file to MinIO (non-fatal)."""
        try:
            from src.core.minio_client import minio_client

            ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            object_key = f"dfminer-file-imports/{ts}/{filename}"
            content_type = {
                "csv": "text/csv",
                "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "xls": "application/vnd.ms-excel",
            }.get(ext, "application/octet-stream")

            result = minio_client.upload_bytes(object_key, raw_bytes, content_type=content_type)
            return result["object_key"]
        except Exception as e:
            logger.warning("MinIO upload failed (non-fatal): %s", e)
            return None
