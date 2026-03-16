"""
Dynamic Table DDL Generator Service

This service generates PostgreSQL DDL statements for dynamically creating
tables in the clientdata database based on:
- Source file schemas (from MinIO)
- Load table schemas (from Oracle API endpoints)
- Reference table schemas (from Oracle Fusion extracts)

The generated DDL includes:
- Standard tracking columns (_src_id, _load_id, etc.)
- Proper data type mappings
- Primary keys and indexes
- Foreign key constraints where applicable
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from uuid import UUID
import re

logger = logging.getLogger(__name__)


class DDLGeneratorService:
    """Service for generating PostgreSQL DDL statements"""
    
    # ==========================================================================
    # STANDARD COLUMNS FOR EACH TABLE TYPE
    # ==========================================================================
    
    SOURCE_TABLE_STANDARD_COLUMNS = [
        {"name": "_src_id", "type": "UUID", "nullable": False, "default": "gen_random_uuid()", "is_pk": True},
        {"name": "_src_row_num", "type": "INTEGER", "nullable": True, "default": None, "is_pk": False},
        {"name": "_src_file_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
        {"name": "_src_batch_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
        {"name": "_src_hash", "type": "VARCHAR(64)", "nullable": True, "default": None, "is_pk": False},
        {"name": "_created_at", "type": "TIMESTAMP", "nullable": False, "default": "CURRENT_TIMESTAMP", "is_pk": False},
    ]
    
    LOAD_TABLE_STANDARD_COLUMNS = [
        {"name": "_load_id", "type": "UUID", "nullable": False, "default": "gen_random_uuid()", "is_pk": True},
        {"name": "_src_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
        {"name": "_src_table_name", "type": "VARCHAR(200)", "nullable": True, "default": None, "is_pk": False},
        {"name": "_load_batch_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
        {"name": "_load_status", "type": "VARCHAR(50)", "nullable": False, "default": "'pending'", "is_pk": False},
        {"name": "_validation_errors", "type": "JSONB", "nullable": True, "default": None, "is_pk": False},
        {"name": "_oracle_id", "type": "VARCHAR(200)", "nullable": True, "default": None, "is_pk": False},
        {"name": "_oracle_response", "type": "JSONB", "nullable": True, "default": None, "is_pk": False},
        {"name": "_load_timestamp", "type": "TIMESTAMP", "nullable": True, "default": None, "is_pk": False},
        {"name": "_error_message", "type": "TEXT", "nullable": True, "default": None, "is_pk": False},
        {"name": "_retry_count", "type": "INTEGER", "nullable": False, "default": "0", "is_pk": False},
        {"name": "_execution_id", "type": "UUID", "nullable": True, "default": None, "is_pk": False},
        {"name": "_parent_oracle_id", "type": "VARCHAR(200)", "nullable": True, "default": None, "is_pk": False},
        {"name": "_created_at", "type": "TIMESTAMP", "nullable": False, "default": "CURRENT_TIMESTAMP", "is_pk": False},
        {"name": "_updated_at", "type": "TIMESTAMP", "nullable": False, "default": "CURRENT_TIMESTAMP", "is_pk": False},
    ]
    
    REFERENCE_TABLE_STANDARD_COLUMNS = [
        {"name": "_ref_id", "type": "UUID", "nullable": False, "default": "gen_random_uuid()", "is_pk": True},
        {"name": "_extracted_at", "type": "TIMESTAMP", "nullable": False, "default": "CURRENT_TIMESTAMP", "is_pk": False},
        {"name": "_oracle_environment", "type": "VARCHAR(50)", "nullable": True, "default": None, "is_pk": False},
        {"name": "_is_active", "type": "BOOLEAN", "nullable": False, "default": "true", "is_pk": False},
    ]
    
    # ==========================================================================
    # DATA TYPE MAPPINGS
    # ==========================================================================
    
    # Map from Oracle/source types to PostgreSQL types
    ORACLE_TO_POSTGRES_TYPE_MAP = {
        # String types
        "VARCHAR2": "VARCHAR",
        "NVARCHAR2": "VARCHAR",
        "CHAR": "CHAR",
        "NCHAR": "CHAR",
        "CLOB": "TEXT",
        "NCLOB": "TEXT",
        "LONG": "TEXT",

        # Numeric types
        "NUMBER": "NUMERIC",
        "FLOAT": "DOUBLE PRECISION",
        "BINARY_FLOAT": "REAL",
        "BINARY_DOUBLE": "DOUBLE PRECISION",
        "INTEGER": "INTEGER",
        "INT": "INTEGER",
        "SMALLINT": "SMALLINT",

        # Date/Time types
        "DATE": "TIMESTAMP",
        "TIMESTAMP": "TIMESTAMP",
        "TIMESTAMP WITH TIME ZONE": "TIMESTAMPTZ",
        "TIMESTAMP WITH LOCAL TIME ZONE": "TIMESTAMPTZ",

        # Boolean (Oracle doesn't have native boolean)
        "BOOLEAN": "BOOLEAN",

        # Binary types
        "BLOB": "BYTEA",
        "RAW": "BYTEA",
        "LONG RAW": "BYTEA",

        # Other
        "ROWID": "VARCHAR(18)",
        "UROWID": "VARCHAR(4000)",
        "XMLTYPE": "XML",

        # PostgreSQL passthrough — when input is already a PG type
        # (e.g. from _map_json_type which outputs PG types directly)
        "JSONB": "JSONB",
        "JSON": "JSON",
        "TEXT": "TEXT",
        "NUMERIC": "NUMERIC",
        "BIGINT": "BIGINT",
        "DOUBLE PRECISION": "DOUBLE PRECISION",
        "REAL": "REAL",
        "UUID": "UUID",
        "BYTEA": "BYTEA",
        "TIMESTAMPTZ": "TIMESTAMPTZ",
        "INTERVAL": "INTERVAL",
    }
    
    # Map from Python/Pandas types to PostgreSQL types
    PYTHON_TO_POSTGRES_TYPE_MAP = {
        "str": "VARCHAR",
        "string": "VARCHAR",
        "object": "VARCHAR",
        "int": "INTEGER",
        "int64": "BIGINT",
        "int32": "INTEGER",
        "int16": "SMALLINT",
        "float": "DOUBLE PRECISION",
        "float64": "DOUBLE PRECISION",
        "float32": "REAL",
        "bool": "BOOLEAN",
        "boolean": "BOOLEAN",
        "datetime64": "TIMESTAMP",
        "datetime64[ns]": "TIMESTAMP",
        "date": "DATE",
        "timedelta": "INTERVAL",
        "category": "VARCHAR",
    }
    
    # Map from JSON schema types to PostgreSQL
    JSON_SCHEMA_TO_POSTGRES_MAP = {
        "string": "VARCHAR",
        "integer": "INTEGER",
        "number": "NUMERIC",
        "boolean": "BOOLEAN",
        "array": "JSONB",
        "object": "JSONB",
    }
    
    def __init__(self):
        """Initialize the DDL generator service"""
        pass
    
    # ==========================================================================
    # PUBLIC METHODS
    # ==========================================================================
    
    def generate_source_table_ddl(
        self,
        table_name: str,
        schema_name: str,
        column_definitions: List[Dict[str, Any]],
        include_standard_columns: bool = True,
        primary_key_columns: Optional[List[str]] = None
    ) -> Tuple[str, List[str]]:
        """
        Generate DDL for a source table (from MinIO files)
        
        Args:
            table_name: Name of the table to create
            schema_name: Schema name (usually 'public')
            column_definitions: List of column definitions from file schema
            include_standard_columns: Whether to include standard tracking columns
            primary_key_columns: Custom primary key columns (if not using _src_id)
            
        Returns:
            Tuple of (DDL string, list of index DDL statements)
        """
        full_table_name = f"{schema_name}.{table_name}"
        columns = []
        indexes = []
        
        # Add standard columns first
        if include_standard_columns:
            for std_col in self.SOURCE_TABLE_STANDARD_COLUMNS:
                columns.append(self._format_column_definition(std_col))
        
        # Add dynamic columns from source file
        for col_def in column_definitions:
            pg_type = self._map_python_type_to_postgres(
                col_def.get('data_type', 'string'),
                col_def.get('max_length')
            )
            col = {
                "name": self._sanitize_column_name(col_def['name']),
                "type": pg_type,
                "nullable": col_def.get('nullable', True),
                "default": None,
                "is_pk": False
            }
            columns.append(self._format_column_definition(col))
        
        # Determine primary key
        if primary_key_columns:
            pk_constraint = f"PRIMARY KEY ({', '.join(primary_key_columns)})"
        elif include_standard_columns:
            pk_constraint = "PRIMARY KEY (_src_id)"
        else:
            pk_constraint = None
        
        # Build CREATE TABLE statement
        ddl = self._build_create_table(full_table_name, columns, pk_constraint)
        
        # Generate indexes
        if include_standard_columns:
            indexes.append(f"CREATE INDEX idx_{table_name}_file ON {full_table_name} (_src_file_id);")
            indexes.append(f"CREATE INDEX idx_{table_name}_batch ON {full_table_name} (_src_batch_id);")
            indexes.append(f"CREATE INDEX idx_{table_name}_created ON {full_table_name} (_created_at);")
        
        return ddl, indexes
    
    def generate_load_table_ddl(
        self,
        table_name: str,
        schema_name: str,
        column_definitions: List[Dict[str, Any]],
        include_standard_columns: bool = True,
        api_field_info: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, List[str]]:
        """
        Generate DDL for a load table (from Oracle API schema)
        
        Args:
            table_name: Name of the table to create
            schema_name: Schema name (usually 'public')
            column_definitions: List of column definitions from API schema
            include_standard_columns: Whether to include standard tracking columns
            api_field_info: Additional API field metadata
            
        Returns:
            Tuple of (DDL string, list of index DDL statements)
        """
        full_table_name = f"{schema_name}.{table_name}"
        columns = []
        indexes = []
        
        # Add standard columns first
        if include_standard_columns:
            for std_col in self.LOAD_TABLE_STANDARD_COLUMNS:
                columns.append(self._format_column_definition(std_col))
        
        # Add API field columns
        for col_def in column_definitions:
            pg_type = self._map_oracle_type_to_postgres(
                col_def.get('data_type', 'VARCHAR2'),
                col_def.get('max_length'),
                col_def.get('precision'),
                col_def.get('scale')
            )
            col = {
                "name": self._sanitize_column_name(col_def['name']),
                "type": pg_type,
                "nullable": col_def.get('nullable', True),
                "default": self._format_default_value(col_def.get('default_value')),
                "is_pk": False
            }
            columns.append(self._format_column_definition(col))
        
        # Primary key is always _load_id for load tables
        pk_constraint = "PRIMARY KEY (_load_id)" if include_standard_columns else None
        
        # Build CREATE TABLE statement
        ddl = self._build_create_table(full_table_name, columns, pk_constraint)
        
        # Generate indexes
        if include_standard_columns:
            indexes.append(f"CREATE INDEX idx_{table_name}_src ON {full_table_name} (_src_id);")
            indexes.append(f"CREATE INDEX idx_{table_name}_batch ON {full_table_name} (_load_batch_id);")
            indexes.append(f"CREATE INDEX idx_{table_name}_status ON {full_table_name} (_load_status);")
            indexes.append(f"CREATE INDEX idx_{table_name}_oracle ON {full_table_name} (_oracle_id);")
            indexes.append(f"CREATE INDEX idx_{table_name}_created ON {full_table_name} (_created_at);")

        return ddl, indexes
    
    def generate_reference_table_ddl(
        self,
        table_name: str,
        schema_name: str,
        column_definitions: List[Dict[str, Any]],
        include_standard_columns: bool = True,
        primary_key_columns: Optional[List[str]] = None
    ) -> Tuple[str, List[str]]:
        """
        Generate DDL for a reference table (from Oracle Fusion extracts)
        
        Args:
            table_name: Name of the table to create
            schema_name: Schema name (usually 'public')
            column_definitions: List of column definitions from Oracle
            include_standard_columns: Whether to include standard tracking columns
            primary_key_columns: Oracle primary key columns
            
        Returns:
            Tuple of (DDL string, list of index DDL statements)
        """
        full_table_name = f"{schema_name}.{table_name}"
        columns = []
        indexes = []
        
        # Add standard columns first
        if include_standard_columns:
            for std_col in self.REFERENCE_TABLE_STANDARD_COLUMNS:
                columns.append(self._format_column_definition(std_col))
        
        # Add Oracle columns
        for col_def in column_definitions:
            pg_type = self._map_oracle_type_to_postgres(
                col_def.get('data_type', 'VARCHAR2'),
                col_def.get('max_length'),
                col_def.get('precision'),
                col_def.get('scale')
            )
            col = {
                "name": self._sanitize_column_name(col_def['name']),
                "type": pg_type,
                "nullable": col_def.get('nullable', True),
                "default": None,
                "is_pk": False
            }
            columns.append(self._format_column_definition(col))
        
        # Determine primary key
        if include_standard_columns:
            pk_constraint = "PRIMARY KEY (_ref_id)"
        elif primary_key_columns:
            pk_constraint = f"PRIMARY KEY ({', '.join(primary_key_columns)})"
        else:
            pk_constraint = None
        
        # Build CREATE TABLE statement
        ddl = self._build_create_table(full_table_name, columns, pk_constraint)
        
        # Generate indexes
        if include_standard_columns:
            indexes.append(f"CREATE INDEX idx_{table_name}_extracted ON {full_table_name} (_extracted_at);")
            indexes.append(f"CREATE INDEX idx_{table_name}_active ON {full_table_name} (_is_active);")
        
        # Add indexes for Oracle key columns
        if primary_key_columns:
            for pk_col in primary_key_columns:
                safe_col = self._sanitize_column_name(pk_col)
                indexes.append(f"CREATE INDEX idx_{table_name}_{safe_col} ON {full_table_name} ({safe_col});")
        
        return ddl, indexes
    
    def generate_drop_table_ddl(self, table_name: str, schema_name: str, cascade: bool = False) -> str:
        """Generate DROP TABLE statement"""
        full_table_name = f"{schema_name}.{table_name}"
        cascade_clause = " CASCADE" if cascade else ""
        return f"DROP TABLE IF EXISTS {full_table_name}{cascade_clause};"
    
    def generate_truncate_table_ddl(self, table_name: str, schema_name: str) -> str:
        """Generate TRUNCATE TABLE statement"""
        full_table_name = f"{schema_name}.{table_name}"
        return f"TRUNCATE TABLE {full_table_name};"
    
    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================
    
    def _format_column_definition(self, col: Dict[str, Any]) -> str:
        """Format a single column definition for DDL"""
        parts = [col['name'], col['type']]
        
        if not col.get('nullable', True):
            parts.append("NOT NULL")
        
        if col.get('default') is not None:
            parts.append(f"DEFAULT {col['default']}")
        
        return " ".join(parts)
    
    def _build_create_table(
        self,
        full_table_name: str,
        columns: List[str],
        pk_constraint: Optional[str] = None
    ) -> str:
        """Build the complete CREATE TABLE statement"""
        all_parts = columns.copy()
        if pk_constraint:
            all_parts.append(pk_constraint)
        
        columns_ddl = ",\n    ".join(all_parts)
        
        return f"""CREATE TABLE IF NOT EXISTS {full_table_name} (
    {columns_ddl}
);"""
    
    def _sanitize_column_name(self, name: str) -> str:
        """Sanitize column name for PostgreSQL"""
        # Replace special characters with underscores
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', name)
        # Ensure it doesn't start with a number
        if sanitized and sanitized[0].isdigit():
            sanitized = f"col_{sanitized}"
        # Lowercase for PostgreSQL convention
        sanitized = sanitized.lower()
        # Truncate if too long (PostgreSQL limit is 63 chars)
        if len(sanitized) > 63:
            sanitized = sanitized[:63]
        return sanitized
    
    def _map_oracle_type_to_postgres(
        self,
        oracle_type: str,
        max_length: Optional[int] = None,
        precision: Optional[int] = None,
        scale: Optional[int] = None
    ) -> str:
        """Map Oracle data type to PostgreSQL type.

        Also accepts already-mapped PostgreSQL types (e.g. from
        ``_map_json_type``) and passes them through unchanged.
        """
        # Normalize type name
        oracle_type_upper = oracle_type.upper().strip()

        # Passthrough: already a parameterised PG type like VARCHAR(255)
        if re.match(r'^(VARCHAR|CHAR|NUMERIC)\(\d+', oracle_type_upper):
            return oracle_type

        # Check for parameterized Oracle types
        if oracle_type_upper.startswith('VARCHAR2') or oracle_type_upper.startswith('NVARCHAR2'):
            length = max_length or 255
            return f"VARCHAR({length})"

        if oracle_type_upper.startswith('CHAR') or oracle_type_upper.startswith('NCHAR'):
            length = max_length or 1
            return f"CHAR({length})"

        if oracle_type_upper.startswith('NUMBER'):
            if precision and scale:
                return f"NUMERIC({precision},{scale})"
            elif precision:
                return f"NUMERIC({precision})"
            else:
                return "NUMERIC"

        # Look up in mapping
        pg_type = self.ORACLE_TO_POSTGRES_TYPE_MAP.get(oracle_type_upper, "VARCHAR(255)")

        # Add length for VARCHAR types
        if pg_type == "VARCHAR" and max_length:
            pg_type = f"VARCHAR({max_length})"
        elif pg_type == "VARCHAR":
            pg_type = "VARCHAR(255)"

        return pg_type
    
    def _map_python_type_to_postgres(
        self,
        python_type: str,
        max_length: Optional[int] = None
    ) -> str:
        """Map Python/Pandas data type to PostgreSQL type"""
        python_type_lower = str(python_type).lower().strip()
        
        pg_type = self.PYTHON_TO_POSTGRES_TYPE_MAP.get(python_type_lower, "VARCHAR")
        
        # Add length for VARCHAR types
        if pg_type == "VARCHAR" and max_length:
            pg_type = f"VARCHAR({max_length})"
        elif pg_type == "VARCHAR":
            pg_type = "VARCHAR(500)"  # Default for unknown string types
        
        return pg_type
    
    def _map_json_schema_type_to_postgres(
        self,
        json_type: str,
        format_hint: Optional[str] = None,
        max_length: Optional[int] = None
    ) -> str:
        """Map JSON schema type to PostgreSQL type"""
        pg_type = self.JSON_SCHEMA_TO_POSTGRES_MAP.get(json_type, "VARCHAR")
        
        # Handle format hints
        if format_hint:
            if format_hint == "date":
                return "DATE"
            elif format_hint == "date-time":
                return "TIMESTAMP"
            elif format_hint == "time":
                return "TIME"
            elif format_hint == "email":
                return "VARCHAR(320)"
            elif format_hint == "uri":
                return "VARCHAR(2048)"
            elif format_hint == "uuid":
                return "UUID"
        
        # Add length for VARCHAR types
        if pg_type == "VARCHAR" and max_length:
            pg_type = f"VARCHAR({max_length})"
        elif pg_type == "VARCHAR":
            pg_type = "VARCHAR(255)"
        
        return pg_type
    
    def _format_default_value(self, value: Any) -> Optional[str]:
        """Format a default value for DDL"""
        if value is None:
            return None
        
        if isinstance(value, bool):
            return "true" if value else "false"
        elif isinstance(value, (int, float)):
            return str(value)
        elif isinstance(value, str):
            # Check for special PostgreSQL values
            if value.upper() in ('CURRENT_TIMESTAMP', 'CURRENT_DATE', 'NULL'):
                return value.upper()
            # Escape single quotes
            escaped = value.replace("'", "''")
            return f"'{escaped}'"
        else:
            return None


# Create singleton instance
ddl_generator_service = DDLGeneratorService()
