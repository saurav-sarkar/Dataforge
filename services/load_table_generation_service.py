"""
Load Table Generation Service

This service handles the generation of load tables in the clientdata database
from Oracle Fusion endpoint schemas. It:

1. Retrieves the extracted schema for an endpoint
2. Converts API field definitions to PostgreSQL column definitions
3. Generates and executes DDL to create the table
4. Registers the table definition in platformdb

Location: services/load_table_generation_service.py
"""
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from uuid import UUID
from sqlalchemy import text
from sqlalchemy.orm import Session

from services.ddl_generator_service import ddl_generator_service

logger = logging.getLogger(__name__)


class LoadTableGenerationService:
    """Service for generating load tables from Oracle API schemas"""
    
    # Standard naming pattern for load tables
    TABLE_NAME_PATTERN = "load_{endpoint_code}_v{version}"
    
    def __init__(self, platform_db: Session, clientdata_db: Session):
        """
        Initialize the service with database connections
        
        Args:
            platform_db: Session for platformdb (metadata)
            clientdata_db: Session for clientdata (actual tables)
        """
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
    
    def generate_load_table_from_endpoint(
        self,
        endpoint_id: UUID,
        project_id: Optional[UUID] = None,
        table_name_override: Optional[str] = None,
        include_standard_columns: bool = True,
        created_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate a load table for an Oracle Fusion endpoint
        
        Args:
            endpoint_id: ID of the oracle_fusion_endpoints record
            project_id: Optional project ID
            table_name_override: Custom table name (otherwise auto-generated)
            include_standard_columns: Whether to include tracking columns
            created_by: User creating the table
            
        Returns:
            Dict with success status, table ID, and metadata
        """
        try:
            # 1. Get endpoint configuration
            endpoint = self._get_endpoint(endpoint_id)
            if not endpoint:
                return {
                    "success": False,
                    "error_message": f"Endpoint {endpoint_id} not found"
                }
            
            # 2. Get the latest extracted schema for this endpoint
            schema = self._get_latest_schema(endpoint['endpoint_code'])
            if not schema:
                return {
                    "success": False,
                    "error_message": f"No schema found for endpoint {endpoint['endpoint_code']}. Please extract schema first."
                }
            
            # 3. Determine table name
            version = self._get_next_version(endpoint_id)
            if table_name_override:
                table_name = table_name_override
            else:
                table_name = self.TABLE_NAME_PATTERN.format(
                    endpoint_code=endpoint['endpoint_code'].lower().replace('-', '_'),
                    version=version
                )
            
            # 4. Convert API schema to column definitions
            # Prefer writable_fields (POST-insertable) when available (Phase 1)
            column_definitions = self._convert_schema_to_columns(schema, use_writable=True)
            
            # 5. Separate required and optional columns
            required_columns = [c['name'] for c in column_definitions if c.get('is_required')]
            optional_columns = [c['name'] for c in column_definitions if not c.get('is_required')]
            
            # 6. Generate DDL
            ddl, indexes = ddl_generator_service.generate_load_table_ddl(
                table_name=table_name,
                schema_name="public",
                column_definitions=column_definitions,
                include_standard_columns=include_standard_columns,
                api_field_info=schema.get('fields', {})
            )
            
            # 7. Check if table already exists in clientdata
            table_exists = self._check_table_exists(table_name, "public")

            if table_exists:
                # DDL table exists — check if a registry entry already exists
                # for THIS project + endpoint combination
                existing_entry = self._find_registry_entry(
                    project_id=project_id,
                    endpoint_id=endpoint_id,
                    table_name=table_name,
                )
                if existing_entry:
                    return {
                        "success": False,
                        "error_message": (
                            f"Load table {table_name} already registered "
                            f"for this project"
                        ),
                    }
                # Physical table exists but no registry entry for this project
                # — skip DDL creation, just register a new entry below
            else:
                # 8. Execute DDL in clientdata
                self._execute_ddl(ddl)

                # 9. Create indexes
                for index_ddl in indexes:
                    self._execute_ddl(index_ddl)
            
            # 10. Register in platformdb load_table_definitions
            load_table_id = self._register_load_table(
                endpoint_id=endpoint_id,
                project_id=project_id,
                table_name=table_name,
                schema_name="public",
                source_schema_id=schema.get('id'),
                column_definitions=column_definitions,
                required_columns=required_columns,
                optional_columns=optional_columns,
                standard_columns_included=include_standard_columns,
                generated_ddl=ddl,
                api_endpoint_url=endpoint.get('rest_endpoint_url'),
                api_protocol=endpoint.get('protocol'),
                version=f"v{version}",
                created_by=created_by
            )
            
            # 11. Get row count (should be 0 for new table)
            row_count = self._get_row_count(table_name, "public")
            
            return {
                "success": True,
                "load_table_id": str(load_table_id),
                "table_name": table_name,
                "schema_name": "public",
                "column_count": len(column_definitions),
                "required_column_count": len(required_columns),
                "optional_column_count": len(optional_columns),
                "generated_ddl": ddl,
                "row_count": row_count,
                "version": f"v{version}"
            }
            
        except Exception as e:
            logger.error(f"Error generating load table: {str(e)}")
            return {
                "success": False,
                "error_message": str(e)
            }
    
    def preview_load_table_ddl(
        self,
        endpoint_id: UUID,
        table_name_override: Optional[str] = None,
        include_standard_columns: bool = True
    ) -> Dict[str, Any]:
        """Preview DDL without creating the table"""
        try:
            endpoint = self._get_endpoint(endpoint_id)
            if not endpoint:
                return {"success": False, "error_message": f"Endpoint {endpoint_id} not found"}
            
            schema = self._get_latest_schema(endpoint['endpoint_code'])
            if not schema:
                return {"success": False, "error_message": "No schema found"}
            
            version = self._get_next_version(endpoint_id)
            table_name = table_name_override or self.TABLE_NAME_PATTERN.format(
                endpoint_code=endpoint['endpoint_code'].lower().replace('-', '_'),
                version=version
            )
            
            column_definitions = self._convert_schema_to_columns(schema)
            ddl, indexes = ddl_generator_service.generate_load_table_ddl(
                table_name=table_name,
                schema_name="public",
                column_definitions=column_definitions,
                include_standard_columns=include_standard_columns
            )
            
            return {
                "success": True,
                "table_name": table_name,
                "ddl": ddl,
                "indexes": indexes,
                "column_count": len(column_definitions)
            }
            
        except Exception as e:
            return {"success": False, "error_message": str(e)}
    
    def regenerate_load_table(
        self,
        load_table_id: UUID,
        drop_existing: bool = False,
        created_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """Regenerate a load table with fresh schema"""
        try:
            # Get existing load table definition
            existing = self._get_load_table_definition(load_table_id)
            if not existing:
                return {"success": False, "error_message": "Load table definition not found"}
            
            if drop_existing:
                # Drop the existing table
                drop_ddl = ddl_generator_service.generate_drop_table_ddl(
                    existing['table_name'], existing['schema_name']
                )
                self._execute_ddl(drop_ddl)
                
                # Deactivate the old definition
                self._deactivate_load_table(load_table_id)
            
            # Generate new table
            return self.generate_load_table_from_endpoint(
                endpoint_id=existing['endpoint_id'],
                project_id=existing.get('project_id'),
                include_standard_columns=bool(existing.get('standard_columns_included')),
                created_by=created_by
            )
            
        except Exception as e:
            return {"success": False, "error_message": str(e)}
    
    def get_load_table_columns(self, load_table_id: UUID) -> List[Dict]:
        """Get column definitions for a load table"""
        definition = self._get_load_table_definition(load_table_id)
        if definition:
            return definition.get('column_definitions', [])
        return []
    
    # =========================================================================
    # Private Methods
    # =========================================================================
    
    def _convert_schema_to_columns(self, schema: Dict, use_writable: bool = False) -> List[Dict]:
        """Convert oracle_fusion_schemas.fields to column definitions.

        Args:
            schema: The OracleFusionSchema row dict.
            use_writable: If True, prefer writable_fields (POST-insertable fields)
                          over the full fields list. Falls back to fields if
                          writable_fields is empty or absent.
        """
        columns = []
        # Phase 1: Use writable_fields for load tables (POST-insertable only)
        fields = schema.get('fields', {})
        if use_writable:
            writable = schema.get('writable_fields')
            if writable:
                fields = writable
        
        if isinstance(fields, list):
            for idx, field in enumerate(fields):
                field_name = field.get('name', f'field_{idx}')
                field_type = field.get('type', 'string')
                is_required = field.get('required', False)

                # Nested objects/arrays → JSONB column (flat pilot, full nesting later)
                if field_type in ('object', 'array'):
                    col_type = 'JSONB'
                else:
                    col_type = self._map_json_type(field_type)
                    # Apply maxLength for VARCHAR types
                    max_len = field.get('maxLength') or field.get('max_length')
                    if max_len and col_type.startswith('VARCHAR'):
                        col_type = f'VARCHAR({max_len})'

                columns.append({
                    'name': self._sanitize_column_name(field_name),
                    'data_type': col_type,
                    'max_length': field.get('maxLength') or field.get('max_length'),
                    'is_required': is_required,
                    'nullable': not is_required,
                    'api_field_name': field_name,
                    'api_field_path': field.get('path'),
                    'description': field.get('description') or field.get('title')
                })
        elif isinstance(fields, dict):
            for name, field_info in fields.items():
                if isinstance(field_info, dict):
                    field_type = field_info.get('type', 'string')
                    is_required = field_info.get('required', False)

                    if field_type in ('object', 'array'):
                        col_type = 'JSONB'
                    else:
                        col_type = self._map_json_type(field_type)
                        max_len = field_info.get('maxLength') or field_info.get('max_length')
                        if max_len and col_type.startswith('VARCHAR'):
                            col_type = f'VARCHAR({max_len})'

                    columns.append({
                        'name': self._sanitize_column_name(name),
                        'data_type': col_type,
                        'max_length': field_info.get('maxLength') or field_info.get('max_length'),
                        'is_required': is_required,
                        'nullable': not is_required,
                        'api_field_name': name,
                        'api_field_path': field_info.get('path'),
                        'description': field_info.get('description')
                    })
                else:
                    columns.append({
                        'name': self._sanitize_column_name(name),
                        'data_type': 'VARCHAR(255)',
                        'is_required': False,
                        'nullable': True,
                        'api_field_name': name
                    })
        
        return columns
    
    def _sanitize_column_name(self, name: str) -> str:
        """Sanitize column name for PostgreSQL"""
        import re
        # Convert to lowercase, replace special chars with underscore
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', name.lower())
        # Ensure doesn't start with number
        if sanitized and sanitized[0].isdigit():
            sanitized = 'col_' + sanitized
        # Truncate to PostgreSQL limit
        return sanitized[:63]
    
    def _map_json_type(self, json_type: str) -> str:
        """Map JSON schema type to PostgreSQL type"""
        type_map = {
            'string': 'VARCHAR(255)',
            'integer': 'INTEGER',
            'number': 'NUMERIC',
            'boolean': 'BOOLEAN',
            'array': 'JSONB',
            'object': 'JSONB',
            'date': 'DATE',
            'datetime': 'TIMESTAMP',
            'date-time': 'TIMESTAMP'
        }
        return type_map.get(json_type.lower(), 'TEXT')
    
    def _get_endpoint(self, endpoint_id: UUID) -> Optional[Dict]:
        """Get endpoint configuration"""
        query = text("SELECT * FROM oracle_fusion_endpoints WHERE id = :id")
        result = self.platform_db.execute(query, {'id': str(endpoint_id)})
        row = result.mappings().first()
        return dict(row) if row else None
    
    def _get_latest_schema(self, endpoint_code: str) -> Optional[Dict]:
        """Get the latest extracted schema for an endpoint"""
        query = text("""
            SELECT * FROM oracle_fusion_schemas 
            WHERE endpoint_code = :code 
              AND is_latest = true 
              AND extraction_success = true
            ORDER BY extraction_timestamp DESC
            LIMIT 1
        """)
        result = self.platform_db.execute(query, {'code': endpoint_code})
        row = result.mappings().first()
        return dict(row) if row else None
    
    def _get_next_version(self, endpoint_id: UUID) -> int:
        """Get next version number for load table by counting existing tables for this endpoint"""
        query = text("""
            SELECT COUNT(*) + 1 as next_version
            FROM load_table_definitions
            WHERE endpoint_id = :endpoint_id
        """)
        result = self.clientdata_db.execute(query, {'endpoint_id': str(endpoint_id)})
        row = result.fetchone()
        return row[0] if row else 1

    def _check_table_exists(self, table_name: str, schema_name: str) -> bool:
        """Check if table exists in clientdata"""
        query = text("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_schema = :schema AND table_name = :table
            )
        """)
        result = self.clientdata_db.execute(query, {'schema': schema_name, 'table': table_name})
        return result.scalar()
    
    def _execute_ddl(self, ddl: str) -> None:
        """Execute DDL in clientdata"""
        self.clientdata_db.execute(text(ddl))
        self.clientdata_db.commit()
    
    def _get_row_count(self, table_name: str, schema_name: str) -> int:
        """Get row count from table"""
        try:
            query = text(f'SELECT COUNT(*) FROM "{schema_name}"."{table_name}"')
            result = self.clientdata_db.execute(query)
            return result.scalar() or 0
        except:
            return 0
    
    def _find_registry_entry(
        self,
        project_id: Optional[UUID],
        endpoint_id: UUID,
        table_name: str,
    ) -> Optional[Dict]:
        """Check if a load_table_definitions entry already exists for this
        project + endpoint + table_name combination."""
        query = text("""
            SELECT id FROM load_table_definitions
            WHERE table_name = :table_name
              AND endpoint_id = :endpoint_id
              AND project_id = :project_id
              AND is_active = true
            LIMIT 1
        """)
        result = self.clientdata_db.execute(query, {
            'table_name': table_name,
            'endpoint_id': str(endpoint_id),
            'project_id': str(project_id) if project_id else None,
        })
        row = result.mappings().first()
        return dict(row) if row else None

    def _register_load_table(
        self,
        endpoint_id: UUID,
        project_id: Optional[UUID],
        table_name: str,
        schema_name: str,
        source_schema_id: Optional[str],
        column_definitions: List[Dict],
        required_columns: List[str],
        optional_columns: List[str],
        standard_columns_included: bool,
        generated_ddl: str,
        api_endpoint_url: Optional[str],
        api_protocol: Optional[str],
        version: str,
        created_by: Optional[str]
    ) -> UUID:
        """Register load table in clientdata DB"""
        import json

        # Build required_fields JSONB from required_columns list
        required_fields = [{'field_name': col} for col in (required_columns or [])]

        query = text("""
            INSERT INTO load_table_definitions (
                project_id, endpoint_id, table_name, display_name, description,
                oracle_object_name, oracle_api_name,
                column_definitions, required_fields,
                is_active, created_by, created_at, updated_at
            ) VALUES (
                :project_id, :endpoint_id, :table_name, :display_name, :description,
                :oracle_object_name, :oracle_api_name,
                :column_definitions, :required_fields,
                true, :created_by, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            ) RETURNING id
        """)

        result = self.clientdata_db.execute(query, {
            'project_id': str(project_id) if project_id else None,
            'endpoint_id': str(endpoint_id),
            'table_name': table_name,
            'display_name': table_name.replace('_', ' ').title(),
            'description': f'Generated from {api_endpoint_url or "endpoint"} ({api_protocol or "REST"}) v{version}',
            'oracle_object_name': api_endpoint_url,
            'oracle_api_name': api_protocol,
            'column_definitions': json.dumps(column_definitions),
            'required_fields': json.dumps(required_fields),
            'created_by': created_by,
        })
        self.clientdata_db.commit()
        
        row = result.fetchone()
        return UUID(str(row[0]))
    
    def _get_load_table_definition(self, load_table_id: UUID) -> Optional[Dict]:
        """Get load table definition by ID"""
        query = text("SELECT * FROM load_table_definitions WHERE id = :id")
        result = self.clientdata_db.execute(query, {'id': str(load_table_id)})
        row = result.mappings().first()
        return dict(row) if row else None

    def _deactivate_load_table(self, load_table_id: UUID) -> None:
        """Mark load table as inactive"""
        query = text("""
            UPDATE load_table_definitions
            SET is_active = false, updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
        """)
        self.clientdata_db.execute(query, {'id': str(load_table_id)})
        self.clientdata_db.commit()
