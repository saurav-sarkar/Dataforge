"""
Reference Data Extraction Service

This service handles extraction of reference data from Oracle Fusion
and loading into reference tables in the clientdata database.

Supports extractable objects like:
- HZ_PARTIES (Trading Partners)
- HZ_PARTY_SITES (Party Sites)
- HZ_CUST_ACCOUNTS (Customer Accounts)
- AP_SUPPLIERS (Suppliers)
- AP_SUPPLIER_SITES (Supplier Sites)
- FND_TERRITORIES (Countries)
- FND_LOOKUP_VALUES (Lookup Values)
- AP_TERMS (Payment Terms)

Location: services/reference_data_extraction_service.py
"""
import logging
import requests
import base64
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from uuid import UUID
import json
from sqlalchemy import text
from sqlalchemy.orm import Session

from services.ddl_generator_service import ddl_generator_service

logger = logging.getLogger(__name__)


# Extractable Oracle objects with their common fields
EXTRACTABLE_OBJECTS = {
    'HZ_PARTIES': {
        'description': 'Trading Partners (Customers, Suppliers, etc.)',
        'api_endpoint': '/fscmRestApi/resources/latest/tradingCommunityParties',
        'common_fields': ['PartyId', 'PartyNumber', 'PartyName', 'PartyType', 'Status'],
        'primary_key': 'PartyId'
    },
    'HZ_PARTY_SITES': {
        'description': 'Party Site Addresses',
        'api_endpoint': '/fscmRestApi/resources/latest/tradingCommunityPartySites',
        'common_fields': ['PartySiteId', 'PartySiteNumber', 'LocationId', 'Status'],
        'primary_key': 'PartySiteId'
    },
    'HZ_CUST_ACCOUNTS': {
        'description': 'Customer Accounts',
        'api_endpoint': '/fscmRestApi/resources/latest/customerAccounts',
        'common_fields': ['CustomerAccountId', 'AccountNumber', 'PartyId', 'AccountName', 'Status'],
        'primary_key': 'CustomerAccountId'
    },
    'AP_SUPPLIERS': {
        'description': 'Suppliers',
        'api_endpoint': '/fscmRestApi/resources/latest/suppliers',
        'common_fields': ['SupplierId', 'Supplier', 'SupplierNumber', 'Status'],
        'primary_key': 'SupplierId'
    },
    'AP_SUPPLIER_SITES': {
        'description': 'Supplier Sites',
        'api_endpoint': '/fscmRestApi/resources/latest/supplierSites',
        'common_fields': ['SupplierSiteId', 'SupplierSite', 'SupplierId', 'Status'],
        'primary_key': 'SupplierSiteId'
    },
    'FND_TERRITORIES': {
        'description': 'Country/Territory Reference',
        'api_endpoint': '/fscmRestApi/resources/latest/territories',
        'common_fields': ['TerritoryCode', 'TerritoryShortName', 'Description'],
        'primary_key': 'TerritoryCode'
    },
    'FND_LOOKUP_VALUES': {
        'description': 'Lookup Values',
        'api_endpoint': '/fscmRestApi/resources/latest/lookups',
        'common_fields': ['LookupType', 'LookupCode', 'Meaning', 'Description', 'EnabledFlag'],
        'primary_key': ['LookupType', 'LookupCode']
    },
    'AP_TERMS': {
        'description': 'Payment Terms',
        'api_endpoint': '/fscmRestApi/resources/latest/paymentTerms',
        'common_fields': ['TermId', 'Name', 'Description', 'StartDateActive', 'EndDateActive'],
        'primary_key': 'TermId'
    }
}


class ReferenceDataExtractionService:
    """Service for extracting reference data from Oracle Fusion"""
    
    TABLE_NAME_PATTERN = "ref_{object_name}_{environment}_{date}"
    
    def __init__(self, platform_db: Optional[Session], clientdata_db: Optional[Session]):
        """
        Initialize the service
        
        Args:
            platform_db: Session for platformdb (can be None for static methods)
            clientdata_db: Session for clientdata
        """
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
    
    def extract_reference_data(
        self,
        oracle_api_config_id: UUID,
        oracle_object_name: str,
        project_id: Optional[UUID] = None,
        extraction_filters: Optional[Dict] = None,
        extraction_fields: Optional[List[str]] = None,
        table_name_override: Optional[str] = None,
        created_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Extract reference data from Oracle Fusion
        
        Args:
            oracle_api_config_id: ID of oracle_api_configs record
            oracle_object_name: Name of Oracle object (e.g., 'HZ_PARTIES')
            project_id: Optional project ID
            extraction_filters: Optional filters for extraction
            extraction_fields: Optional list of fields to extract
            table_name_override: Custom table name
            created_by: User performing extraction
            
        Returns:
            Dict with success status and metadata
        """
        start_time = datetime.utcnow()
        
        try:
            # Validate object name
            if oracle_object_name not in EXTRACTABLE_OBJECTS:
                return {
                    "success": False,
                    "error_message": f"Unknown object: {oracle_object_name}. Valid objects: {list(EXTRACTABLE_OBJECTS.keys())}"
                }
            
            object_config = EXTRACTABLE_OBJECTS[oracle_object_name]
            
            # Get Oracle API configuration
            api_config = self._get_oracle_api_config(oracle_api_config_id)
            if not api_config:
                return {
                    "success": False,
                    "error_message": f"Oracle API config {oracle_api_config_id} not found"
                }
            
            # Determine fields to extract
            fields = extraction_fields or object_config['common_fields']
            
            # Generate table name
            environment = api_config.get('environment', 'unknown')
            date_str = datetime.utcnow().strftime('%Y%m%d')
            
            if table_name_override:
                table_name = table_name_override
            else:
                table_name = self.TABLE_NAME_PATTERN.format(
                    object_name=oracle_object_name.lower(),
                    environment=environment.lower(),
                    date=date_str
                )
            
            # Extract data from Oracle
            api_endpoint = object_config['api_endpoint']
            data, column_info = self._extract_from_oracle(
                api_config=api_config,
                endpoint=api_endpoint,
                fields=fields,
                filters=extraction_filters
            )
            
            if not data:
                return {
                    "success": False,
                    "error_message": "No data returned from Oracle"
                }
            
            # Infer column definitions from data
            column_definitions = self._infer_column_definitions(data, column_info)
            
            # Generate DDL
            primary_key = object_config.get('primary_key')
            pk_columns = [primary_key] if isinstance(primary_key, str) else primary_key
            
            ddl, indexes = ddl_generator_service.generate_reference_table_ddl(
                table_name=table_name,
                schema_name="public",
                column_definitions=column_definitions,
                include_standard_columns=True,
                primary_key_columns=pk_columns
            )
            
            # Drop existing table if exists (reference tables are replaced)
            if self._check_table_exists(table_name, "public"):
                drop_ddl = ddl_generator_service.generate_drop_table_ddl(table_name, "public", cascade=True)
                self._execute_ddl(drop_ddl)
            
            # Create table
            self._execute_ddl(ddl)
            
            # Create indexes
            for index_ddl in indexes:
                self._execute_ddl(index_ddl)
            
            # Load data
            row_count = self._load_reference_data(
                table_name=table_name,
                schema_name="public",
                data=data,
                column_definitions=column_definitions,
                environment=environment
            )
            
            end_time = datetime.utcnow()
            duration_seconds = int((end_time - start_time).total_seconds())
            
            # Register in platformdb
            ref_table_id = self._register_reference_table(
                project_id=project_id,
                table_name=table_name,
                oracle_object_name=oracle_object_name,
                oracle_environment=environment,
                oracle_api_config_id=oracle_api_config_id,
                extraction_api_endpoint=api_endpoint,
                extraction_filters=extraction_filters,
                extraction_fields=fields,
                column_definitions=column_definitions,
                primary_key_columns=pk_columns,
                row_count=row_count,
                duration_seconds=duration_seconds,
                generated_ddl=ddl,
                created_by=created_by
            )
            
            return {
                "success": True,
                "reference_table_id": str(ref_table_id),
                "table_name": table_name,
                "row_count": row_count,
                "column_count": len(column_definitions),
                "extraction_duration_seconds": duration_seconds,
                "oracle_object_name": oracle_object_name,
                "oracle_environment": environment
            }
            
        except Exception as e:
            logger.error(f"Error extracting reference data: {str(e)}")
            return {
                "success": False,
                "error_message": str(e)
            }
    
    def refresh_reference_table(
        self,
        reference_table_id: UUID,
        created_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """Refresh reference table with fresh data from Oracle"""
        try:
            definition = self._get_reference_table_definition(reference_table_id)
            if not definition:
                return {"success": False, "error_message": "Reference table not found"}
            
            return self.extract_reference_data(
                oracle_api_config_id=definition['oracle_api_config_id'],
                oracle_object_name=definition['oracle_object_name'],
                project_id=definition.get('project_id'),
                extraction_filters=definition.get('extraction_filters'),
                extraction_fields=definition.get('extraction_fields'),
                table_name_override=definition['table_name'],  # Reuse same table name
                created_by=created_by
            )
            
        except Exception as e:
            return {"success": False, "error_message": str(e)}
    
    @staticmethod
    def list_extractable_objects() -> List[Dict[str, Any]]:
        """List available Oracle objects for extraction"""
        return [
            {
                'object_name': name,
                'description': config['description'],
                'common_fields': config['common_fields'],
                'api_endpoint': config['api_endpoint']
            }
            for name, config in EXTRACTABLE_OBJECTS.items()
        ]
    
    def get_reference_tables_for_project(self, project_id: UUID) -> List[Dict]:
        """Get all reference tables for a project"""
        query = text("""
            SELECT * FROM reference_table_definitions
            WHERE project_id = :project_id AND is_active = true
            ORDER BY created_at DESC
        """)
        result = self.platform_db.execute(query, {'project_id': str(project_id)})
        return [dict(row) for row in result.mappings()]
    
    # =========================================================================
    # Private Methods
    # =========================================================================
    
    def _get_oracle_api_config(self, config_id: UUID) -> Optional[Dict]:
        """Get Oracle API configuration"""
        query = text("SELECT * FROM oracle_api_configs WHERE id = :id")
        result = self.platform_db.execute(query, {'id': str(config_id)})
        row = result.mappings().first()
        return dict(row) if row else None
    
    def _extract_from_oracle(
        self,
        api_config: Dict,
        endpoint: str,
        fields: List[str],
        filters: Optional[Dict]
    ) -> Tuple[List[Dict], Dict]:
        """Extract data from Oracle via REST API"""
        base_url = api_config.get('instance_url', '').rstrip('/')
        
        # Replace 'latest' in endpoint path with actual API version from config
        # The EXTRACTABLE_OBJECTS dict uses '/resources/latest/' but many Oracle
        # instances require the specific version (e.g. '/resources/11.13.18.05/')
        rest_api_version = api_config.get('rest_api_version')
        if rest_api_version and '/resources/latest/' in endpoint:
            endpoint = endpoint.replace('/resources/latest/', f'/resources/{rest_api_version}/')
            logger.info(f"Resolved API version: latest -> {rest_api_version}")
        
        full_url = f"{base_url}{endpoint}"
        
        # Build query parameters
        params = {
            'limit': 500,
            'offset': 0,
            'onlyData': 'true'
        }
        
        # Add field selection only if fields provided
        if fields:
            params['fields'] = ','.join(fields)
        
        # Add filters using Oracle REST API finder/query syntax
        if filters:
            filter_parts = []
            for key, value in filters.items():
                # Oracle REST API q parameter requires string values in single quotes
                if isinstance(value, str):
                    filter_parts.append(f"{key}='{value}'")
                else:
                    filter_parts.append(f"{key}={value}")
            if filter_parts:
                params['q'] = ';'.join(filter_parts)
        
        # Get auth headers
        headers = self._get_auth_headers(api_config)
        headers['Accept'] = 'application/json'
        
        logger.info(f"Extracting reference data from: {full_url}")
        logger.info(f"Query params: fields={params.get('fields', 'ALL')}, q={params.get('q', 'NONE')}")
        
        all_data = []
        column_info = {}
        
        # Paginate through results
        while True:
            try:
                response = requests.get(
                    full_url,
                    params=params,
                    headers=headers,
                    timeout=120
                )
                response.raise_for_status()
                
                result = response.json()
                items = result.get('items', [])
                
                if not items:
                    break
                
                all_data.extend(items)
                
                # Extract column info from first batch
                if not column_info and items:
                    column_info = self._extract_column_info(items[0])
                
                # Check for more pages
                if len(items) < params['limit']:
                    break
                
                params['offset'] += params['limit']
                
            except requests.RequestException as e:
                # Try to extract Oracle's error response body for better diagnostics
                error_detail = str(e)
                if hasattr(e, 'response') and e.response is not None:
                    try:
                        error_body = e.response.json()
                        error_detail = f"{str(e)} | Oracle response: {json.dumps(error_body)}"
                    except Exception:
                        try:
                            error_detail = f"{str(e)} | Oracle response: {e.response.text[:500]}"
                        except Exception:
                            pass
                logger.error(f"Oracle API request failed: {error_detail}")
                raise Exception(error_detail)
        
        return all_data, column_info
    
    def _get_auth_headers(self, api_config: Dict) -> Dict[str, str]:
        """Build authentication headers"""
        auth_type = api_config.get('auth_type', 'BASIC').upper()
        
        if auth_type == 'BASIC':
            from services.oracle_encryption_utils import decrypt_value
            
            username = api_config.get('username', '')
            password_encrypted = api_config.get('password_encrypted', '')
            
            if not password_encrypted:
                raise ValueError("No encrypted password found in Oracle API config")
            
            # Decrypt the password (stored encrypted via Fernet)
            password = decrypt_value(password_encrypted)
            
            if not username or not password:
                raise ValueError("Missing username or password for Basic authentication")
            
            credentials = f"{username}:{password}"
            encoded = base64.b64encode(credentials.encode()).decode()
            logger.info(f"Basic authentication prepared for user: {username}")
            return {'Authorization': f'Basic {encoded}'}
        
        elif auth_type in ('OAUTH2', 'OAUTH'):
            # TODO: Implement OAuth2 token refresh
            return {'Authorization': f"Bearer {api_config.get('access_token', '')}"}
        
        raise ValueError(f"Unsupported auth type: {auth_type}")
    
    def _extract_column_info(self, sample_row: Dict) -> Dict:
        """Extract column information from sample data"""
        info = {}
        for key, value in sample_row.items():
            if value is None:
                info[key] = {'type': 'string', 'nullable': True}
            elif isinstance(value, bool):
                info[key] = {'type': 'boolean', 'nullable': False}
            elif isinstance(value, int):
                info[key] = {'type': 'integer', 'nullable': False}
            elif isinstance(value, float):
                info[key] = {'type': 'number', 'nullable': False}
            elif isinstance(value, (list, dict)):
                info[key] = {'type': 'object', 'nullable': True}
            else:
                info[key] = {'type': 'string', 'nullable': True}
        return info
    
    def _infer_column_definitions(self, data: List[Dict], column_info: Dict) -> List[Dict]:
        """Infer column definitions from extracted data"""
        columns = []
        
        # Get all unique keys from data
        all_keys = set()
        for row in data[:100]:  # Sample first 100 rows
            all_keys.update(row.keys())
        
        for key in sorted(all_keys):
            info = column_info.get(key, {'type': 'string', 'nullable': True})
            
            # Map type
            type_map = {
                'string': 'VARCHAR(500)',
                'integer': 'BIGINT',
                'number': 'NUMERIC',
                'boolean': 'BOOLEAN',
                'object': 'JSONB',
                'array': 'JSONB'
            }
            
            columns.append({
                'name': self._sanitize_column_name(key),
                'data_type': type_map.get(info['type'], 'TEXT'),
                'is_nullable': info.get('nullable', True),
                'original_name': key
            })
        
        return columns
    
    def _sanitize_column_name(self, name: str) -> str:
        """Sanitize column name for PostgreSQL"""
        import re
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', name.lower())
        if sanitized and sanitized[0].isdigit():
            sanitized = 'col_' + sanitized
        return sanitized[:63]
    
    def _check_table_exists(self, table_name: str, schema_name: str) -> bool:
        """Check if table exists"""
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
    
    def _load_reference_data(
        self,
        table_name: str,
        schema_name: str,
        data: List[Dict],
        column_definitions: List[Dict],
        environment: str
    ) -> int:
        """Load extracted data into reference table"""
        if not data:
            return 0
        
        # Build column mapping
        col_mapping = {col['original_name']: col['name'] for col in column_definitions if 'original_name' in col}
        
        # Get column names (excluding standard columns which are auto-generated)
        data_columns = [col['name'] for col in column_definitions]
        
        row_count = 0
        batch_size = 100
        
        for i in range(0, len(data), batch_size):
            batch = data[i:i + batch_size]
            
            for row in batch:
                # Map row data to column names
                values = {}
                for orig_name, db_name in col_mapping.items():
                    value = row.get(orig_name)
                    if isinstance(value, (dict, list)):
                        values[db_name] = json.dumps(value)
                    else:
                        values[db_name] = value
                
                # Add standard columns
                values['_extracted_at'] = datetime.utcnow()
                values['_oracle_environment'] = environment
                values['_is_active'] = True
                
                # Build insert
                columns = list(values.keys())
                placeholders = [f":{col}" for col in columns]
                
                insert_sql = f"""
                    INSERT INTO "{schema_name}"."{table_name}" 
                    ({', '.join(f'"{c}"' for c in columns)})
                    VALUES ({', '.join(placeholders)})
                """
                
                try:
                    self.clientdata_db.execute(text(insert_sql), values)
                    row_count += 1
                except Exception as e:
                    logger.warning(f"Failed to insert row: {str(e)}")
            
            self.clientdata_db.commit()
        
        return row_count
    
    def _register_reference_table(
        self,
        project_id: Optional[UUID],
        table_name: str,
        oracle_object_name: str,
        oracle_environment: str,
        oracle_api_config_id: UUID,
        extraction_api_endpoint: str,
        extraction_filters: Optional[Dict],
        extraction_fields: List[str],
        column_definitions: List[Dict],
        primary_key_columns: Optional[List[str]],
        row_count: int,
        duration_seconds: int,
        generated_ddl: str,
        created_by: Optional[str]
    ) -> UUID:
        """Register reference table in platformdb"""
        # Check if table already registered (update instead of insert)
        check_query = text("""
            SELECT id FROM reference_table_definitions 
            WHERE table_name = :table_name
        """)
        existing = self.platform_db.execute(check_query, {'table_name': table_name}).fetchone()
        
        if existing:
            # Update existing
            update_query = text("""
                UPDATE reference_table_definitions SET
                    column_definitions = :column_definitions,
                    row_count = :row_count,
                    extraction_status = 'completed',
                    last_extracted_at = CURRENT_TIMESTAMP,
                    extraction_duration_seconds = :duration_seconds,
                    generated_ddl = :generated_ddl,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
            """)
            self.platform_db.execute(update_query, {
                'id': str(existing[0]),
                'column_definitions': json.dumps(column_definitions),
                'row_count': row_count,
                'duration_seconds': duration_seconds,
                'generated_ddl': generated_ddl
            })
            self.platform_db.commit()
            return UUID(str(existing[0]))
        
        # Insert new
        insert_query = text("""
            INSERT INTO reference_table_definitions (
                project_id, table_name, schema_name, oracle_object_name,
                oracle_environment, oracle_api_config_id, extraction_api_endpoint,
                extraction_filters, extraction_fields, column_definitions,
                primary_key_columns, row_count, extraction_status,
                last_extracted_at, extraction_duration_seconds, generated_ddl,
                is_active, created_by, created_at, updated_at
            ) VALUES (
                :project_id, :table_name, 'public', :oracle_object_name,
                :oracle_environment, :oracle_api_config_id, :extraction_api_endpoint,
                :extraction_filters, :extraction_fields, :column_definitions,
                :primary_key_columns, :row_count, 'completed',
                CURRENT_TIMESTAMP, :duration_seconds, :generated_ddl,
                true, :created_by, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            ) RETURNING id
        """)
        
        result = self.platform_db.execute(insert_query, {
            'project_id': str(project_id) if project_id else None,
            'table_name': table_name,
            'oracle_object_name': oracle_object_name,
            'oracle_environment': oracle_environment,
            'oracle_api_config_id': str(oracle_api_config_id),
            'extraction_api_endpoint': extraction_api_endpoint,
            'extraction_filters': json.dumps(extraction_filters) if extraction_filters else None,
            'extraction_fields': extraction_fields,
            'column_definitions': json.dumps(column_definitions),
            'primary_key_columns': primary_key_columns,
            'row_count': row_count,
            'duration_seconds': duration_seconds,
            'generated_ddl': generated_ddl,
            'created_by': created_by
        })
        self.platform_db.commit()
        
        row = result.fetchone()
        return UUID(str(row[0]))
    
    def _get_reference_table_definition(self, ref_table_id: UUID) -> Optional[Dict]:
        """Get reference table definition by ID"""
        query = text("SELECT * FROM reference_table_definitions WHERE id = :id")
        result = self.platform_db.execute(query, {'id': str(ref_table_id)})
        row = result.mappings().first()
        return dict(row) if row else None
