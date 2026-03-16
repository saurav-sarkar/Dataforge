"""
Source Data Loader Service

Streams file data from MinIO into source tables in the Client Data DB.
Handles up to 100,000 rows efficiently with chunked bulk inserts.

Separation of concerns:
  - SourceSchemaExtractor      -> extracts schema / column definitions from files
  - SourceDataLoaderService    -> loads file content (rows) into existing tables
  - SourceTableGenerationService -> orchestrates DDL, indexes, registration

This service is designed to run inside a Celery worker so that the API
process is never burdened with large data transfers.

Location: services/source_data_loader_service.py
"""

import io
import re
import hashlib
from typing import Dict, List, Any, Optional, Callable
from uuid import UUID

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.core.logging import get_logger
from services.minio_service import MinIOService

logger = get_logger(__name__)


class SourceDataLoaderService:
    """
    Loads file data from MinIO into an existing source table in Client Data DB.

    Design:
    - Downloads file from MinIO via ``download_file()``
    - Parses into a pandas DataFrame (Excel or CSV)
    - Adds standard metadata columns (_src_row_num, _src_file_id, etc.)
    - Bulk-inserts rows in chunks using ``executemany`` pattern
    - Reports progress via an optional callback
    - Enforces a configurable MAX_ROWS safety limit (default 100,000)
    """

    CHUNK_SIZE: int = 5_000      # rows per INSERT batch
    MAX_ROWS: int = 100_000      # hard cap — reject larger files

    def __init__(
        self,
        clientdata_db: Session,
        minio_service: Optional[MinIOService] = None,
    ):
        self.clientdata_db = clientdata_db
        self.minio_service = minio_service or MinIOService()

    # ──────────────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────────────

    def load_file_into_table(
        self,
        table_name: str,
        file_path: str,
        file_type: str,
        file_id: UUID,
        batch_id: Optional[UUID],
        columns: List[Dict[str, Any]],
        promotion_id: Optional[UUID] = None,
        on_progress: Optional[Callable[[int, int], None]] = None,
    ) -> Dict[str, Any]:
        """
        Stream file content from MinIO and bulk-load into the source table.

        Args:
            table_name:   Target table in Client Data DB (must already exist)
            file_path:    MinIO object key
            file_type:    File extension — ``xlsx``, ``xls``, ``csv``
            file_id:      UUID from ``file_catalog``
            batch_id:     Optional batch UUID
            columns:      Column definitions from ``SourceSchemaExtractor``
            promotion_id: Optional ``FilePromotion.id`` for ``_src_promotion_id``
            on_progress:  Callback ``(loaded_rows, total_rows)`` for progress

        Returns:
            ``{success, rows_loaded, table_name}`` on success, or
            ``{success: False, error_message}`` on failure.
        """
        try:
            logger.info(f"Loading data into {table_name} from {file_path}")

            # 1. Download file from MinIO ──────────────────────────────────
            file_stream = self.minio_service.download_file(object_name=file_path)
            file_content = file_stream.read()

            if not file_content:
                return {
                    'success': False,
                    'error_message': f'File not found or empty: {file_path}',
                }

            # 2. Parse into DataFrame ──────────────────────────────────────
            df = self._read_file(file_content, file_type)

            if df is None or df.empty:
                return {
                    'success': False,
                    'error_message': 'File is empty or could not be parsed',
                }

            total_rows = len(df)
            logger.info(
                f"File parsed: {total_rows:,} rows, {len(df.columns)} columns"
            )

            # 3. Safety limit ──────────────────────────────────────────────
            if total_rows > self.MAX_ROWS:
                return {
                    'success': False,
                    'error_message': (
                        f'File has {total_rows:,} rows, exceeding the '
                        f'{self.MAX_ROWS:,}-row limit. '
                        f'Split the file and retry.'
                    ),
                }

            # 4. Normalise column names to match table DDL ─────────────────
            df = self._clean_dataframe_columns(df)

            # 5. Keep only columns that exist in the table definition ──────
            col_names = [col['name'] for col in columns]
            available_cols = [c for c in col_names if c in df.columns]

            if not available_cols:
                return {
                    'success': False,
                    'error_message': (
                        'No matching columns between file and table definition'
                    ),
                }

            df = df[available_cols]

            # 6. Add standard metadata columns ─────────────────────────────
            df['_src_row_num'] = range(1, total_rows + 1)
            df['_src_file_id'] = str(file_id)
            df['_src_batch_id'] = str(batch_id) if batch_id else None
            if promotion_id:
                df['_src_promotion_id'] = str(promotion_id)

            # 7. Row hashes for deduplication tracking ─────────────────────
            df['_src_hash'] = df[available_cols].apply(
                lambda row: hashlib.md5(
                    '|'.join(str(v) for v in row.values).encode()
                ).hexdigest(),
                axis=1,
            )

            # 8. Build ordered INSERT column list ──────────────────────────
            std_cols = [
                '_src_row_num', '_src_file_id', '_src_batch_id', '_src_hash',
            ]
            if promotion_id:
                std_cols.append('_src_promotion_id')

            insert_cols = std_cols + available_cols

            # 9. Compile parameterised INSERT statement ────────────────────
            col_quoted = ', '.join(f'"{c}"' for c in insert_cols)
            val_placeholders = ', '.join(
                f':{self._param_key(c)}' for c in insert_cols
            )
            insert_sql = text(
                f'INSERT INTO "{table_name}" ({col_quoted}) '
                f'VALUES ({val_placeholders})'
            )

            # 10. Chunk and bulk-insert ────────────────────────────────────
            rows_loaded = 0

            for chunk_start in range(0, total_rows, self.CHUNK_SIZE):
                chunk_end = min(chunk_start + self.CHUNK_SIZE, total_rows)
                chunk_df = df.iloc[chunk_start:chunk_end]

                records = self._prepare_records(chunk_df, insert_cols)
                if records:
                    self.clientdata_db.execute(insert_sql, records)
                    self.clientdata_db.commit()
                    rows_loaded += len(records)

                if on_progress:
                    on_progress(rows_loaded, total_rows)

                logger.debug(
                    f"Chunk {chunk_start // self.CHUNK_SIZE + 1}: "
                    f"loaded {rows_loaded:,}/{total_rows:,} rows"
                )

            logger.info(f"Loaded {rows_loaded:,} rows into {table_name}")

            return {
                'success': True,
                'rows_loaded': rows_loaded,
                'table_name': table_name,
            }

        except Exception as e:
            try:
                self.clientdata_db.rollback()
            except Exception:
                pass
            logger.error(f"Error loading data into {table_name}: {e}")
            return {
                'success': False,
                'error_message': str(e),
            }

    # ──────────────────────────────────────────────────────────────────────
    # Private helpers
    # ──────────────────────────────────────────────────────────────────────

    @staticmethod
    def _read_file(
        file_content: bytes, file_type: str,
    ) -> Optional[pd.DataFrame]:
        """Read raw bytes into a pandas DataFrame."""
        try:
            buf = io.BytesIO(file_content)
            ft = file_type.lower()
            if ft in ('xlsx', 'xls', 'excel'):
                return pd.read_excel(buf)
            elif ft == 'csv':
                return pd.read_csv(buf)
            else:
                logger.error(f"Unsupported file type: {file_type}")
                return None
        except Exception as e:
            logger.error(f"Failed to parse file ({file_type}): {e}")
            return None

    @staticmethod
    def _clean_dataframe_columns(df: pd.DataFrame) -> pd.DataFrame:
        """Normalise column names to PostgreSQL-safe snake_case."""
        new_columns: List[str] = []
        seen: set = set()

        for col in df.columns:
            clean = re.sub(r'[^a-zA-Z0-9_]', '_', str(col).strip().lower())
            clean = re.sub(r'_+', '_', clean).strip('_')
            if not clean or not clean[0].isalpha():
                clean = 'col_' + clean

            base = clean
            counter = 1
            while clean in seen:
                clean = f"{base}_{counter}"
                counter += 1

            seen.add(clean)
            new_columns.append(clean)

        df.columns = new_columns
        return df

    @staticmethod
    def _param_key(col_name: str) -> str:
        """Convert column name to a valid SQL bind-parameter key."""
        return col_name.replace('-', '_')

    def _prepare_records(
        self,
        chunk_df: pd.DataFrame,
        insert_cols: List[str],
    ) -> List[Dict[str, Any]]:
        """Convert a DataFrame chunk to a list of bind-parameter dicts.

        All data-column values are cast to ``str`` so that PostgreSQL
        handles the type coercion at INSERT time.  This avoids Python-side
        type mismatch errors when the schema extractor's inferred type
        (e.g. INTEGER for a postal-code column) doesn't match every value
        in the file (e.g. ZIP+4 like ``85050-4620``).

        Standard metadata columns (_src_*) keep their native Python types.
        """
        STD_PREFIX = '_src_'
        records = chunk_df.to_dict(orient='records')
        clean: List[Dict[str, Any]] = []

        for rec in records:
            row: Dict[str, Any] = {}
            for col in insert_cols:
                key = self._param_key(col)
                val = rec.get(col)
                # Normalise NaN / NaT / None → SQL NULL
                if val is None or (isinstance(val, float) and pd.isna(val)):
                    row[key] = None
                elif col.startswith(STD_PREFIX):
                    # Keep native type for metadata columns
                    row[key] = val
                else:
                    # Cast data columns to str — let PostgreSQL coerce
                    row[key] = str(val)
            clean.append(row)

        return clean
