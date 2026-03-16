"""
Profiling Service — EDA (Exploratory Data Analysis) for file qualification.

Profiles uploaded files to extract column-level and file-level statistics:
- Null counts, distinct values, data types
- Special characters, multiline data, commas in cells
- Row-shift detection (column count mismatches)
- Encoding errors
- Top values and pattern analysis
"""
import io
import re
import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from src.models.qualification_models import QualificationProfile
from src.models.file_model import FileCatalog

logger = logging.getLogger(__name__)

# Regex for special characters (beyond normal alphanumeric, whitespace, and common punctuation)
SPECIAL_CHAR_REGEX = re.compile(r'[^\w\s.,@\-/()&\'"#+:;]', re.UNICODE)


def _to_native(obj):
    """Convert numpy/pandas types to native Python types for JSON/SQL serialization."""
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_native(i) for i in obj]
    return obj


class ProfilingService:
    """Runs EDA profiling on uploaded files to extract data quality statistics."""

    def __init__(self, db: Session, clientdata_db: Session = None):
        self.db = db
        self.clientdata_db = clientdata_db or db

    def run_profiling(
        self,
        file_id: UUID,
        entity_type_id: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> QualificationProfile:
        """
        Profile a file and persist results.

        1. Load FileCatalog record
        2. Create/update QualificationProfile with status=running
        3. Download file from MinIO
        4. Parse into pandas DataFrame
        5. Profile each column
        6. Compute file-level aggregates
        7. Detect structural issues
        8. Persist and return profile
        """
        start_time = datetime.now(timezone.utc)

        # Load file record
        file_rec = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id
        ).first()
        if not file_rec:
            raise ValueError(f"File {file_id} not found in file_catalog")

        # Resolve project_id and entity_type_id from file if not provided
        resolved_project_id = project_id or str(file_rec.project_id)
        resolved_entity_type_id = entity_type_id or (
            str(file_rec.entity_type_id) if file_rec.entity_type_id else None
        )

        # Create or update profile
        profile = self.db.query(QualificationProfile).filter(
            QualificationProfile.file_id == file_id
        ).first()

        if not profile:
            profile = QualificationProfile(
                file_id=file_id,
                entity_type_id=resolved_entity_type_id,
                project_id=resolved_project_id,
            )
            self.db.add(profile)

        profile.profiling_status = 'running'
        profile.profiling_started_at = start_time
        profile.profiling_error = None
        profile.entity_type_id = resolved_entity_type_id
        profile.project_id = resolved_project_id
        self.db.flush()

        try:
            # Download file from MinIO
            file_bytes = self._download_file(file_rec)

            # Parse into DataFrame
            df, encoding, delimiter, has_header = self._parse_file(
                file_bytes, file_rec.original_filename, file_rec.file_extension
            )

            # Profile each column
            column_profiles = []
            for col_name in df.columns:
                col_profile = self._profile_column(df[col_name], col_name, len(df))
                column_profiles.append(col_profile)

            # Detect structural issues
            structural = self._detect_structural_issues(df, file_bytes, file_rec)

            # Compute file-level aggregates
            total_cells = len(df) * len(df.columns) if len(df.columns) > 0 else 1
            total_nulls = df.isnull().sum().sum()
            total_null_pct = (total_nulls / total_cells * 100) if total_cells > 0 else 0

            # Duplicate detection
            dup_rows = df.duplicated().sum()
            dup_pct = (dup_rows / len(df) * 100) if len(df) > 0 else 0

            # Aggregate special chars, multiline, comma-in-cell across columns
            total_special = sum(cp.get('special_char_count', 0) for cp in column_profiles)
            total_multiline = sum(cp.get('multiline_count', 0) for cp in column_profiles)
            total_comma_in_cell = sum(cp.get('comma_in_cell_count', 0) for cp in column_profiles)
            str_cells = sum(1 for cp in column_profiles if cp.get('dtype_inferred') == 'string') * len(df)
            str_cells = max(str_cells, 1)

            # Count empty columns (all null)
            empty_cols = sum(1 for cp in column_profiles if cp.get('null_pct', 0) >= 100.0)

            # Persist results
            end_time = datetime.now(timezone.utc)
            profile.profiling_status = 'completed'
            profile.profiling_completed_at = end_time
            profile.profiling_duration_ms = int((end_time - start_time).total_seconds() * 1000)
            profile.row_count = len(df)
            profile.column_count = len(df.columns)
            profile.file_encoding = encoding
            profile.has_header = has_header
            profile.delimiter = delimiter
            profile.column_profiles = _to_native(column_profiles)
            profile.total_null_pct = float(round(total_null_pct, 4))
            profile.total_duplicate_pct = float(round(dup_pct, 4))
            profile.total_duplicate_rows = int(dup_rows)
            profile.special_char_pct = float(round(total_special / str_cells * 100, 4)) if str_cells else 0.0
            profile.multiline_pct = float(round(total_multiline / str_cells * 100, 4)) if str_cells else 0.0
            profile.comma_in_cell_pct = float(round(total_comma_in_cell / str_cells * 100, 4)) if str_cells else 0.0
            profile.empty_column_count = int(empty_cols)
            profile.malformed_row_count = int(structural.get('malformed_row_count', 0))
            profile.row_shift_count = int(structural.get('row_shift_count', 0))
            profile.encoding_errors = int(structural.get('encoding_errors', 0))
            profile.raw_profile = {
                'structural': structural,
                'file_info': {
                    'encoding': encoding,
                    'delimiter': delimiter,
                    'has_header': has_header,
                    'extension': file_rec.file_extension,
                }
            }

            # Update file_catalog status
            file_rec.qualification_status = 'profiled'

            # Auto-publish source schema for the mapping phase
            self._publish_source_schema(profile, file_rec)

            self.db.commit()
            self.db.refresh(profile)
            logger.info(f"Profiling completed for file {file_id}: "
                        f"{len(df)} rows, {len(df.columns)} cols")
            return profile

        except Exception as e:
            end_time = datetime.now(timezone.utc)
            profile.profiling_status = 'failed'
            profile.profiling_completed_at = end_time
            profile.profiling_duration_ms = int((end_time - start_time).total_seconds() * 1000)
            profile.profiling_error = str(e)
            file_rec.qualification_status = 'failed'
            self.db.commit()
            logger.error(f"Profiling failed for file {file_id}: {e}", exc_info=True)
            raise

    def get_profile(self, file_id: UUID) -> Optional[QualificationProfile]:
        """Get existing profile for a file."""
        return self.db.query(QualificationProfile).filter(
            QualificationProfile.file_id == file_id
        ).first()

    # =========================================================================
    # Private helpers
    # =========================================================================

    def _download_file(self, file_rec: FileCatalog) -> io.BytesIO:
        """Download file from MinIO."""
        from services.minio_service import minio_service
        return minio_service.download_file(
            file_rec.minio_bucket,
            file_rec.minio_object_key
        )

    def _parse_file(
        self, file_bytes: io.BytesIO, filename: str, extension: str
    ) -> tuple:
        """Parse file bytes into a pandas DataFrame."""
        encoding = 'utf-8'
        delimiter = None
        has_header = True

        ext = (extension or '').lower().lstrip('.')

        if ext in ('xlsx', 'xls'):
            df = pd.read_excel(file_bytes, engine='openpyxl' if ext == 'xlsx' else 'xlrd')
            return df, encoding, None, True

        # CSV/TSV detection
        file_bytes.seek(0)
        raw = file_bytes.read()

        # Try to detect encoding
        for enc in ('utf-8', 'utf-8-sig', 'latin-1', 'cp1252'):
            try:
                text = raw.decode(enc)
                encoding = enc
                break
            except (UnicodeDecodeError, LookupError):
                continue
        else:
            text = raw.decode('utf-8', errors='replace')
            encoding = 'utf-8 (with replacements)'

        # Detect delimiter
        first_lines = text.split('\n')[:5]
        tab_count = sum(line.count('\t') for line in first_lines)
        comma_count = sum(line.count(',') for line in first_lines)
        pipe_count = sum(line.count('|') for line in first_lines)

        if tab_count > comma_count and tab_count > pipe_count:
            delimiter = '\t'
        elif pipe_count > comma_count:
            delimiter = '|'
        else:
            delimiter = ','

        df = pd.read_csv(
            io.StringIO(text),
            sep=delimiter,
            on_bad_lines='warn',
            dtype=str,
            keep_default_na=True,
        )

        return df, encoding, delimiter, True

    def _profile_column(self, series: pd.Series, col_name: str, total_rows: int) -> dict:
        """Profile a single column."""
        null_count = int(series.isnull().sum())
        null_pct = round(null_count / total_rows * 100, 4) if total_rows > 0 else 0
        non_null = series.dropna()
        distinct_count = int(non_null.nunique())
        distinct_pct = round(distinct_count / len(non_null) * 100, 4) if len(non_null) > 0 else 0

        # String analysis
        str_series = non_null.astype(str)
        lengths = str_series.str.len()
        min_length = int(lengths.min()) if len(lengths) > 0 else 0
        max_length = int(lengths.max()) if len(lengths) > 0 else 0
        avg_length = round(float(lengths.mean()), 2) if len(lengths) > 0 else 0

        # Special characters
        special = self._detect_special_chars(str_series)
        # Multiline
        multiline = self._detect_multiline(str_series)
        # Comma in cell
        comma_in_cell = self._detect_comma_in_cell(str_series)

        # Top values (top 10)
        top_values = []
        if len(non_null) > 0:
            vc = non_null.value_counts().head(10)
            top_values = [
                {'val': str(v), 'count': int(c)} for v, c in vc.items()
            ]

        # Infer data type
        dtype = self._infer_data_type(non_null)

        return {
            'col_name': col_name,
            'dtype_inferred': dtype,
            'null_count': null_count,
            'null_pct': null_pct,
            'distinct_count': distinct_count,
            'distinct_pct': distinct_pct,
            'min_length': min_length,
            'max_length': max_length,
            'avg_length': avg_length,
            'special_char_count': special['count'],
            'special_char_pct': special['pct'],
            'multiline_count': multiline['count'],
            'multiline_pct': multiline['pct'],
            'comma_in_cell_count': comma_in_cell['count'],
            'comma_in_cell_pct': comma_in_cell['pct'],
            'top_values': top_values,
        }

    def _detect_special_chars(self, str_series: pd.Series) -> dict:
        """Detect special characters in string series."""
        if len(str_series) == 0:
            return {'count': 0, 'pct': 0.0}
        mask = str_series.str.contains(SPECIAL_CHAR_REGEX, na=False)
        count = int(mask.sum())
        pct = round(count / len(str_series) * 100, 4)
        return {'count': count, 'pct': pct}

    def _detect_multiline(self, str_series: pd.Series) -> dict:
        """Detect multiline values (embedded newlines)."""
        if len(str_series) == 0:
            return {'count': 0, 'pct': 0.0}
        mask = str_series.str.contains(r'[\n\r]', na=False, regex=True)
        count = int(mask.sum())
        pct = round(count / len(str_series) * 100, 4)
        return {'count': count, 'pct': pct}

    def _detect_comma_in_cell(self, str_series: pd.Series) -> dict:
        """Detect commas inside cell values."""
        if len(str_series) == 0:
            return {'count': 0, 'pct': 0.0}
        mask = str_series.str.contains(',', na=False)
        count = int(mask.sum())
        pct = round(count / len(str_series) * 100, 4)
        return {'count': count, 'pct': pct}

    def _detect_structural_issues(self, df: pd.DataFrame, file_bytes: io.BytesIO, file_rec) -> dict:
        """Detect structural issues: malformed rows, row shifts, encoding errors."""
        result = {
            'malformed_row_count': 0,
            'row_shift_count': 0,
            'encoding_errors': 0,
        }

        expected_cols = len(df.columns)
        if expected_cols == 0:
            return result

        # Row-shift detection: rows where most cells are null may indicate column misalignment
        null_per_row = df.isnull().sum(axis=1)
        threshold = expected_cols * 0.8  # >80% null = likely shifted
        result['row_shift_count'] = int((null_per_row >= threshold).sum())

        # Encoding errors: check for replacement characters
        for col in df.columns:
            str_col = df[col].dropna().astype(str)
            replacement_chars = str_col.str.contains('\ufffd', na=False).sum()
            result['encoding_errors'] += int(replacement_chars)

        return result

    def _publish_source_schema(self, profile: QualificationProfile, file_rec: FileCatalog):
        """Auto-publish discovered schema to source_table_definitions for mapping phase.

        Upserts by file_catalog_id — re-profiling updates the existing row.
        Inherits project_id, entity_type_id from the file record.
        """
        from src.models.table_registry_clientdata_models import SourceTableDefinition

        column_defs = []
        for i, cp in enumerate(profile.column_profiles or []):
            col_def = {
                "name": cp.get("col_name", f"column_{i}"),
                "original_name": cp.get("col_name", f"column_{i}"),
                "data_type": cp.get("dtype_inferred", "string"),
                "nullable": cp.get("null_pct", 0) > 0,
                "null_count": cp.get("null_count", 0),
                "null_pct": cp.get("null_pct", 0),
                "distinct_count": cp.get("distinct_count", 0),
                "distinct_pct": cp.get("distinct_pct", 0),
                "max_length": cp.get("max_length", None),
                "min_length": cp.get("min_length", None),
                "avg_length": cp.get("avg_length", None),
                "position": i + 1,
                "sample_values": [tv.get("val") for tv in cp.get("top_values", [])[:5]],
            }
            column_defs.append(col_def)

        existing = self.clientdata_db.query(SourceTableDefinition).filter(
            SourceTableDefinition.file_catalog_id == file_rec.file_id
        ).first()

        # Derive table_name from filename (strip extension, sanitize)
        base_name = (file_rec.original_filename or "unknown").rsplit(".", 1)[0]
        table_name = re.sub(r'[^a-zA-Z0-9_]', '_', base_name).lower().strip('_')

        if existing:
            existing.column_definitions = column_defs
            existing.total_columns = len(column_defs)
            existing.row_count = profile.row_count
            existing.entity_type_id = file_rec.entity_type_id
            existing.is_active = True
            logger.info(f"Updated source schema for file {file_rec.file_id}")
        else:
            source_def = SourceTableDefinition(
                project_id=file_rec.project_id,
                table_name=table_name,
                display_name=file_rec.original_filename,
                description="Auto-discovered schema from profiling",
                entity_type_id=file_rec.entity_type_id,
                column_definitions=column_defs,
                total_columns=len(column_defs),
                row_count=profile.row_count,
                file_catalog_id=file_rec.file_id,
                version=1,
                is_active=True,
            )
            self.clientdata_db.add(source_def)
            logger.info(f"Published source schema for file {file_rec.file_id}: "
                        f"{len(column_defs)} columns")

    def _infer_data_type(self, series: pd.Series) -> str:
        """Infer the most likely data type of a column."""
        if len(series) == 0:
            return 'empty'

        sample = series.head(100).astype(str)

        # Check boolean
        bool_vals = {'true', 'false', 'yes', 'no', '1', '0', 'y', 'n'}
        if all(v.lower().strip() in bool_vals for v in sample if v.strip()):
            return 'boolean'

        # Check integer
        try:
            pd.to_numeric(sample, errors='raise')
            if all('.' not in str(v) for v in sample if str(v).strip()):
                return 'integer'
            return 'decimal'
        except (ValueError, TypeError):
            pass

        # Check date
        try:
            pd.to_datetime(sample, errors='raise', format='mixed')
            return 'date'
        except (ValueError, TypeError):
            pass

        return 'string'
