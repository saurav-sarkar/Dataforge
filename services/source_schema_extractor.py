"""
Source Schema Extractor Service

Extracts column schemas from transformed files in MinIO.
Supports Excel (.xlsx) and CSV (.csv) files.

Location: services/source_schema_extractor.py
"""

import io
import re
import hashlib
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from uuid import UUID

import pandas as pd
from sqlalchemy.orm import Session

from src.core.logging import get_logger
from services.minio_service import MinIOService

logger = get_logger(__name__)


class SourceSchemaExtractor:
    """
    Extracts schema information from source files stored in MinIO.
    
    Capabilities:
    - Read Excel/CSV files from MinIO
    - Infer column data types from content
    - Detect nullable columns
    - Calculate column statistics (max length, patterns)
    - Generate PostgreSQL-compatible column definitions
    """
    
    # Data type inference priorities (checked in order)
    TYPE_PATTERNS = {
        'uuid': r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$',
        'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
        'phone': r'^[\+]?[(]?[0-9]{1,4}[)]?[-\s\./0-9]*$',
        'url': r'^https?://[^\s]+$',
        'date_iso': r'^\d{4}-\d{2}-\d{2}$',
        'datetime_iso': r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}',
        'date_us': r'^\d{1,2}/\d{1,2}/\d{2,4}$',
        'postal_code_us': r'^\d{5}(-\d{4})?$',
        'postal_code_uk': r'^[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}$',
    }
    
    # PostgreSQL type mapping
    PG_TYPE_MAP = {
        'string': 'VARCHAR',
        'text': 'TEXT',
        'integer': 'INTEGER',
        'bigint': 'BIGINT',
        'decimal': 'NUMERIC',
        'boolean': 'BOOLEAN',
        'date': 'DATE',
        'datetime': 'TIMESTAMP',
        'uuid': 'UUID',
        'json': 'JSONB',
    }
    
    def __init__(self, minio_service: Optional[MinIOService] = None):
        """
        Initialize the schema extractor.
        
        Args:
            minio_service: Optional MinIO service instance
        """
        self.minio_service = minio_service or MinIOService()
    
    def extract_schema_from_file(
        self,
        file_path: str,
        file_type: str = 'xlsx',
        sheet_name: Optional[str] = None,
        sample_rows: int = 1000,
        header_row: int = 0
    ) -> Dict[str, Any]:
        """
        Extract schema from a file in MinIO.
        
        Args:
            file_path: Path to file in MinIO bucket
            file_type: File type ('xlsx' or 'csv')
            sheet_name: Excel sheet name (optional, defaults to first sheet)
            sample_rows: Number of rows to sample for type inference
            header_row: Row index containing headers (0-based)
            
        Returns:
            Dictionary containing:
            - columns: List of column definitions
            - row_count: Total rows in file
            - sample_data: Sample rows for preview
            - file_hash: SHA256 hash of file content
        """
        try:
            logger.info(f"Extracting schema from {file_path}")
            
            # Get file content from MinIO
            file_stream = self.minio_service.download_file(object_name=file_path)
            file_content = file_stream.read()

            if file_content is None or len(file_content) == 0:
                return {
                    'success': False,
                    'error_message': f'File not found or empty: {file_path}'
                }
            
            # Calculate file hash
            file_hash = hashlib.sha256(file_content).hexdigest()
            
            # Read file into DataFrame
            df = self._read_file_to_dataframe(
                file_content, 
                file_type, 
                sheet_name, 
                header_row
            )
            
            if df is None or df.empty:
                return {
                    'success': False,
                    'error_message': 'File is empty or could not be read'
                }
            
            # Clean column names
            df = self._clean_column_names(df)
            
            # Sample rows for type inference
            sample_df = df.head(sample_rows) if len(df) > sample_rows else df
            
            # Extract column definitions
            columns = self._extract_columns(df, sample_df)
            
            # Get sample data for preview
            sample_data = df.head(10).to_dict(orient='records')
            
            return {
                'success': True,
                'columns': columns,
                'row_count': len(df),
                'column_count': len(df.columns),
                'sample_data': sample_data,
                'file_hash': file_hash,
                'original_headers': list(df.columns),
                'extracted_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error extracting schema from {file_path}: {str(e)}")
            return {
                'success': False,
                'error_message': str(e)
            }
    
    def extract_schema_from_dataframe(
        self,
        df: pd.DataFrame,
        sample_rows: int = 1000
    ) -> Dict[str, Any]:
        """
        Extract schema from an existing DataFrame.
        
        Args:
            df: Pandas DataFrame
            sample_rows: Number of rows to sample for type inference
            
        Returns:
            Schema extraction result
        """
        try:
            if df is None or df.empty:
                return {
                    'success': False,
                    'error_message': 'DataFrame is empty'
                }
            
            # Clean column names
            df = self._clean_column_names(df)
            
            # Sample rows for type inference
            sample_df = df.head(sample_rows) if len(df) > sample_rows else df
            
            # Extract column definitions
            columns = self._extract_columns(df, sample_df)
            
            # Get sample data for preview
            sample_data = df.head(10).to_dict(orient='records')
            
            return {
                'success': True,
                'columns': columns,
                'row_count': len(df),
                'column_count': len(df.columns),
                'sample_data': sample_data,
                'original_headers': list(df.columns),
                'extracted_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error extracting schema from DataFrame: {str(e)}")
            return {
                'success': False,
                'error_message': str(e)
            }
    
    def _read_file_to_dataframe(
        self,
        file_content: bytes,
        file_type: str,
        sheet_name: Optional[str],
        header_row: int
    ) -> Optional[pd.DataFrame]:
        """Read file content into a DataFrame."""
        try:
            buffer = io.BytesIO(file_content)
            
            if file_type.lower() in ['xlsx', 'xls', 'excel']:
                # Read Excel file
                if sheet_name:
                    df = pd.read_excel(buffer, sheet_name=sheet_name, header=header_row)
                else:
                    df = pd.read_excel(buffer, header=header_row)
            elif file_type.lower() == 'csv':
                # Try to detect encoding
                df = pd.read_csv(buffer, header=header_row, encoding='utf-8')
            else:
                logger.error(f"Unsupported file type: {file_type}")
                return None
            
            return df
            
        except Exception as e:
            logger.error(f"Error reading file: {str(e)}")
            return None
    
    def _clean_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and normalize column names for PostgreSQL compatibility.
        """
        new_columns = []
        seen_columns = set()
        
        for col in df.columns:
            # Convert to string and clean
            clean_name = str(col).strip()
            
            # Replace special characters with underscores
            clean_name = re.sub(r'[^a-zA-Z0-9_]', '_', clean_name)
            
            # Remove consecutive underscores
            clean_name = re.sub(r'_+', '_', clean_name)
            
            # Remove leading/trailing underscores
            clean_name = clean_name.strip('_')
            
            # Convert to lowercase
            clean_name = clean_name.lower()
            
            # Ensure it starts with a letter
            if clean_name and not clean_name[0].isalpha():
                clean_name = 'col_' + clean_name
            
            # Handle empty names
            if not clean_name:
                clean_name = 'unnamed_column'
            
            # Handle duplicates
            original_name = clean_name
            counter = 1
            while clean_name in seen_columns:
                clean_name = f"{original_name}_{counter}"
                counter += 1
            
            seen_columns.add(clean_name)
            new_columns.append(clean_name)
        
        df.columns = new_columns
        return df
    
    def _extract_columns(
        self,
        full_df: pd.DataFrame,
        sample_df: pd.DataFrame
    ) -> List[Dict[str, Any]]:
        """
        Extract column definitions with inferred types.
        """
        columns = []
        
        for idx, col_name in enumerate(full_df.columns):
            col_data = sample_df[col_name]
            full_col_data = full_df[col_name]
            
            # Calculate statistics
            null_count = full_col_data.isna().sum()
            non_null_count = len(full_col_data) - null_count
            is_nullable = null_count > 0
            null_percentage = (null_count / len(full_col_data) * 100) if len(full_col_data) > 0 else 0
            
            # Infer data type
            inferred_type, type_confidence, type_details = self._infer_column_type(col_data)
            
            # Calculate max length for string columns
            max_length = None
            if inferred_type in ['string', 'text']:
                max_length = self._calculate_max_length(full_col_data)
            
            # Detect patterns
            patterns = self._detect_patterns(col_data)
            
            # Get sample values
            sample_values = col_data.dropna().head(5).tolist()
            
            # Unique value count (for small datasets)
            unique_count = full_col_data.nunique() if len(full_col_data) < 100000 else None
            
            column_def = {
                'position': idx + 1,
                'name': col_name,
                'original_name': col_name,
                'inferred_type': inferred_type,
                'pg_type': self._get_pg_type(inferred_type, max_length),
                'type_confidence': type_confidence,
                'type_details': type_details,
                'is_nullable': is_nullable,
                'null_count': int(null_count),
                'null_percentage': round(null_percentage, 2),
                'non_null_count': int(non_null_count),
                'max_length': max_length,
                'unique_count': unique_count,
                'patterns_detected': patterns,
                'sample_values': [str(v) for v in sample_values]
            }
            
            columns.append(column_def)
        
        return columns
    
    def _infer_column_type(
        self,
        col_data: pd.Series
    ) -> Tuple[str, float, Dict[str, Any]]:
        """
        Infer the data type of a column.
        
        Returns:
            Tuple of (type_name, confidence, details)
        """
        # Remove nulls for analysis
        non_null = col_data.dropna()
        
        if len(non_null) == 0:
            return 'string', 0.0, {'reason': 'all_null'}
        
        # Check pandas dtype first
        pandas_dtype = str(col_data.dtype)
        
        # Integer check
        if pandas_dtype in ['int64', 'int32', 'Int64', 'Int32']:
            max_val = non_null.max()
            if max_val > 2147483647 or non_null.min() < -2147483648:
                return 'bigint', 1.0, {'pandas_dtype': pandas_dtype}
            return 'integer', 1.0, {'pandas_dtype': pandas_dtype}
        
        # Float/Decimal check
        if pandas_dtype in ['float64', 'float32', 'Float64']:
            # Check if actually integers stored as floats
            if non_null.apply(lambda x: float(x).is_integer()).all():
                return 'integer', 0.9, {'pandas_dtype': pandas_dtype, 'note': 'integers_as_floats'}
            return 'decimal', 1.0, {'pandas_dtype': pandas_dtype}
        
        # Boolean check
        if pandas_dtype == 'bool':
            return 'boolean', 1.0, {'pandas_dtype': pandas_dtype}
        
        # Datetime check
        if pandas_dtype.startswith('datetime'):
            return 'datetime', 1.0, {'pandas_dtype': pandas_dtype}
        
        # For object/string types, do deeper analysis
        if pandas_dtype == 'object':
            return self._infer_object_type(non_null)
        
        # Default to string
        return 'string', 0.5, {'pandas_dtype': pandas_dtype, 'note': 'unknown_dtype'}
    
    def _infer_object_type(
        self,
        non_null: pd.Series
    ) -> Tuple[str, float, Dict[str, Any]]:
        """
        Infer type for object/string columns by examining content.
        """
        sample = non_null.head(100).astype(str)
        total = len(sample)
        if total == 0:
            return 'text', 0.0, {}

        # Check for UUID pattern
        uuid_matches = sample.str.match(self.TYPE_PATTERNS['uuid']).sum()
        if uuid_matches / total > 0.9:
            return 'uuid', uuid_matches / total, {'pattern': 'uuid'}
        
        # Check for date patterns
        date_iso_matches = sample.str.match(self.TYPE_PATTERNS['date_iso']).sum()
        if date_iso_matches / total > 0.8:
            return 'date', date_iso_matches / total, {'pattern': 'date_iso'}
        
        datetime_matches = sample.str.match(self.TYPE_PATTERNS['datetime_iso']).sum()
        if datetime_matches / total > 0.8:
            return 'datetime', datetime_matches / total, {'pattern': 'datetime_iso'}
        
        date_us_matches = sample.str.match(self.TYPE_PATTERNS['date_us']).sum()
        if date_us_matches / total > 0.8:
            return 'date', date_us_matches / total, {'pattern': 'date_us'}
        
        # Check for boolean-like values
        bool_values = {'true', 'false', 'yes', 'no', 'y', 'n', '1', '0', 't', 'f'}
        bool_matches = sample.str.lower().isin(bool_values).sum()
        if bool_matches / total > 0.9:
            return 'boolean', bool_matches / total, {'pattern': 'boolean_string'}
        
        # Check for numeric values stored as strings
        numeric_count = 0
        decimal_count = 0
        for val in sample:
            try:
                parsed = Decimal(str(val).replace(',', ''))
                numeric_count += 1
                if '.' in str(val):
                    decimal_count += 1
            except (InvalidOperation, ValueError):
                pass
        
        if numeric_count / total > 0.9:
            if decimal_count / numeric_count > 0.5:
                return 'decimal', numeric_count / total, {'pattern': 'numeric_string'}
            return 'integer', numeric_count / total, {'pattern': 'integer_string'}
        
        # Check for email pattern
        email_matches = sample.str.match(self.TYPE_PATTERNS['email'], na=False).sum()
        if email_matches / total > 0.7:
            return 'string', 1.0, {'pattern': 'email', 'semantic_type': 'email'}
        
        # Default to string, check if TEXT is needed
        max_len = sample.str.len().max()
        if max_len > 500:
            return 'text', 0.8, {'max_length': int(max_len)}
        
        return 'string', 0.8, {'max_length': int(max_len) if pd.notna(max_len) else 255}
    
    def _calculate_max_length(self, col_data: pd.Series) -> int:
        """Calculate maximum string length in column."""
        try:
            max_len = col_data.astype(str).str.len().max()
            if pd.isna(max_len):
                return 255
            # Round up to nearest 50 for cleaner DDL
            return min(int(((max_len + 49) // 50) * 50), 4000)
        except Exception:
            return 255
    
    def _detect_patterns(self, col_data: pd.Series) -> List[str]:
        """Detect common patterns in column data."""
        patterns = []
        sample = col_data.dropna().head(100).astype(str)
        total = len(sample)
        
        if total == 0:
            return patterns
        
        for pattern_name, pattern_regex in self.TYPE_PATTERNS.items():
            try:
                matches = sample.str.match(pattern_regex, na=False).sum()
                if matches / total > 0.5:
                    patterns.append(pattern_name)
            except Exception:
                pass
        
        return patterns
    
    def _get_pg_type(self, inferred_type: str, max_length: Optional[int]) -> str:
        """Get PostgreSQL column type definition."""
        if inferred_type == 'string':
            length = max_length or 255
            return f"VARCHAR({length})"
        elif inferred_type == 'decimal':
            return "NUMERIC(18,4)"
        elif inferred_type in self.PG_TYPE_MAP:
            return self.PG_TYPE_MAP[inferred_type]
        else:
            return "TEXT"
    
    def generate_ddl_columns(self, columns: List[Dict[str, Any]]) -> str:
        """
        Generate DDL column definitions from extracted schema.
        
        Args:
            columns: List of column definitions from extract_schema
            
        Returns:
            DDL string for column definitions
        """
        ddl_parts = []
        
        for col in columns:
            col_name = col['name']
            pg_type = col['pg_type']
            nullable = "NULL" if col['is_nullable'] else "NOT NULL"
            
            ddl_parts.append(f'    "{col_name}" {pg_type} {nullable}')
        
        return ",\n".join(ddl_parts)
