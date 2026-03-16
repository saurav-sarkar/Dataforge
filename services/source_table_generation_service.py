"""
Source Table Generation Service

Creates source tables in clientdata database from transformed files in MinIO.
Implements the source table data flow:
  MinIO (Transformed File) → Schema Extract → Create Table → Load Data → Register

Location: services/source_table_generation_service.py
"""

import re
from datetime import datetime
from typing import Dict, List, Any, Optional
from uuid import UUID, uuid4

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from src.core.logging import get_logger
from services.minio_service import MinIOService
from services.source_schema_extractor import SourceSchemaExtractor

logger = get_logger(__name__)


class SourceTableGenerationService:
    """
    Service for generating and managing source tables in the clientdata database.
    
    Source tables hold cleaned/transformed data from uploaded files,
    ready for mapping to Oracle Fusion load tables.
    
    Naming Convention: src_{project_code}_{entity}_{version}
    Example: src_dorse_customers_v1
    """
    
    # Standard columns added to every source table
    STANDARD_COLUMNS = """
    "_src_id" UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    "_src_row_num" INTEGER NOT NULL,
    "_src_file_id" UUID,
    "_src_batch_id" UUID,
    "_src_hash" VARCHAR(64),
    "_src_promotion_id" UUID,
    "_src_transform_status" VARCHAR(20) DEFAULT 'raw',
    "_src_created_at" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    "_src_updated_at" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    """
    
    def __init__(
        self,
        platform_db: Session,
        clientdata_db: Session,
        minio_service: Optional[MinIOService] = None
    ):
        """
        Initialize the source table generation service.
        
        Args:
            platform_db: SQLAlchemy session for platform database
            clientdata_db: SQLAlchemy session for clientdata database
            minio_service: Optional MinIO service instance
        """
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
        self.minio_service = minio_service or MinIOService()
        self.schema_extractor = SourceSchemaExtractor(self.minio_service)
    
    def generate_source_table_from_file(
        self,
        file_id: UUID,
        project_id: UUID,
        entity_name: str,
        table_name_override: Optional[str] = None,
        version: str = "v1",
        load_data: bool = True,
        created_by: Optional[str] = None,
        promotion_id: Optional[UUID] = None,
        on_progress: Optional[Any] = None,
        entity_type_id: Optional[UUID] = None,
        batch_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a source table from a file in MinIO.
        
        Args:
            file_id: UUID of the file in file_catalog
            project_id: UUID of the project
            entity_name: Entity name for table naming (e.g., 'customers', 'suppliers')
            table_name_override: Optional custom table name
            version: Version string (default 'v1')
            load_data: Whether to load data into the created table
            created_by: Username of creator
            
        Returns:
            Dictionary with generation results
        """
        try:
            logger.info(f"Generating source table for file {file_id}")
            
            # 1. Get file information from file_catalog
            file_info = self._get_file_info(file_id)
            if not file_info:
                return {
                    'success': False,
                    'error_message': f'File {file_id} not found in file_catalog'
                }
            
            # 2. Get project information
            project_info = self._get_project_info(project_id)
            if not project_info:
                return {
                    'success': False,
                    'error_message': f'Project {project_id} not found'
                }
            
            # 3. Generate table name (auto-increment version if exists)
            if table_name_override:
                table_name = table_name_override
                if self._table_exists(table_name):
                    return {
                        'success': False,
                        'error_message': f'Table {table_name} already exists in clientdata'
                    }
            else:
                table_name = self._generate_table_name(
                    project_info['project_code'],
                    entity_name,
                    version,
                    batch_name=batch_name,
                )
                # Auto-increment version suffix if table already exists
                if self._table_exists(table_name):
                    for v_num in range(2, 100):
                        candidate = self._generate_table_name(
                            project_info['project_code'],
                            entity_name,
                            f'v{v_num}',
                            batch_name=batch_name,
                        )
                        if not self._table_exists(candidate):
                            table_name = candidate
                            break
                    else:
                        return {
                            'success': False,
                            'error_message': f'Table {table_name} already exists and all versions up to v99 are taken'
                        }
            
            # 5. Extract schema from file
            file_path = file_info.get('minio_object_key') or file_info.get('file_path')
            file_type = file_info.get('file_type') or self._infer_file_type(
                file_info.get('original_filename', ''), file_path or ''
            )
            
            schema_result = self.schema_extractor.extract_schema_from_file(
                file_path=file_path,
                file_type=file_type
            )
            
            if not schema_result.get('success'):
                return {
                    'success': False,
                    'error_message': f"Schema extraction failed: {schema_result.get('error_message')}"
                }
            
            # 6. Generate and execute DDL
            ddl = self._generate_source_table_ddl(table_name, schema_result['columns'])
            
            try:
                self.clientdata_db.execute(text(ddl))
                self.clientdata_db.commit()
                logger.info(f"Created source table: {table_name}")
            except SQLAlchemyError as e:
                self.clientdata_db.rollback()
                logger.error(f"Failed to create table: {str(e)}")
                return {
                    'success': False,
                    'error_message': f'Failed to create table: {str(e)}'
                }
            
            # 7. Create indexes
            self._create_source_table_indexes(table_name)
            
            # 8. Load data if requested (delegates to SourceDataLoaderService)
            rows_loaded = 0
            if load_data:
                load_result = self._load_data_into_table(
                    table_name=table_name,
                    file_path=file_path,
                    file_type=file_type,
                    file_id=file_id,
                    batch_id=file_info.get('batch_id'),
                    columns=schema_result['columns'],
                    promotion_id=promotion_id,
                    on_progress=on_progress,
                )
                
                if not load_result.get('success'):
                    # Table created but data load failed - cleanup
                    logger.warning(f"Data load failed, dropping table {table_name}")
                    self._drop_table(table_name)
                    return {
                        'success': False,
                        'error_message': f"Data load failed: {load_result.get('error_message')}"
                    }
                
                rows_loaded = load_result.get('rows_loaded', 0)
            
            # 9. Register in source_table_definitions
            source_table_id = self._register_source_table(
                table_name=table_name,
                project_id=project_id,
                file_id=file_id,
                entity_name=entity_name,
                version=version,
                columns=schema_result['columns'],
                row_count=rows_loaded,
                created_by=created_by,
                entity_type_id=entity_type_id,
            )
            
            return {
                'success': True,
                'source_table_id': str(source_table_id),
                'table_name': table_name,
                'schema_name': 'public',
                'column_count': len(schema_result['columns']),
                'row_count': rows_loaded,
                'columns': schema_result['columns'],
                'ddl': ddl,
                'generation_status': 'created',
                'created_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error generating source table: {str(e)}")
            return {
                'success': False,
                'error_message': str(e)
            }
    
    def preview_source_table_ddl(
        self,
        file_id: UUID,
        project_id: UUID,
        entity_name: str,
        table_name_override: Optional[str] = None,
        version: str = "v1"
    ) -> Dict[str, Any]:
        """
        Preview the DDL that would be generated without creating the table.
        """
        try:
            # Get file information
            file_info = self._get_file_info(file_id)
            if not file_info:
                return {
                    'success': False,
                    'error_message': f'File {file_id} not found'
                }
            
            # Get project information
            project_info = self._get_project_info(project_id)
            if not project_info:
                return {
                    'success': False,
                    'error_message': f'Project {project_id} not found'
                }
            
            # Generate table name
            table_name = table_name_override or self._generate_table_name(
                project_info['project_code'],
                entity_name,
                version
            )
            
            # Check if table already exists
            table_exists = self._table_exists(table_name)
            
            # Extract schema from file
            file_path = file_info.get('minio_object_key') or file_info.get('file_path')
            file_type = file_info.get('file_type') or self._infer_file_type(
                file_info.get('original_filename', ''), file_path or ''
            )
            
            schema_result = self.schema_extractor.extract_schema_from_file(
                file_path=file_path,
                file_type=file_type
            )
            
            if not schema_result.get('success'):
                return {
                    'success': False,
                    'error_message': f"Schema extraction failed: {schema_result.get('error_message')}"
                }
            
            # Generate DDL
            ddl = self._generate_source_table_ddl(table_name, schema_result['columns'])
            
            return {
                'success': True,
                'table_name': table_name,
                'table_exists': table_exists,
                'ddl': ddl,
                'columns': schema_result['columns'],
                'column_count': len(schema_result['columns']),
                'estimated_row_count': schema_result.get('row_count', 0),
                'sample_data': schema_result.get('sample_data', [])
            }
            
        except Exception as e:
            logger.error(f"Error previewing source table DDL: {str(e)}")
            return {
                'success': False,
                'error_message': str(e)
            }
    
    def reload_source_table_data(
        self,
        source_table_id: UUID,
        truncate_first: bool = True
    ) -> Dict[str, Any]:
        """
        Reload data into an existing source table from its source file.
        
        Args:
            source_table_id: UUID of the source table definition
            truncate_first: Whether to truncate existing data first
            
        Returns:
            Reload result dictionary
        """
        try:
            # Get source table definition (Client Data DB)
            query = text("""
                SELECT * FROM source_table_definitions
                WHERE id = :id AND is_active = true
            """)
            result = self.clientdata_db.execute(query, {'id': str(source_table_id)})
            row = result.mappings().first()

            if not row:
                return {
                    'success': False,
                    'error_message': f'Source table definition {source_table_id} not found'
                }

            table_name = row['table_name']
            file_id = row['file_catalog_id']

            # Get file info
            file_info = self._get_file_info(UUID(file_id))
            if not file_info:
                return {
                    'success': False,
                    'error_message': 'Source file not found'
                }

            # Truncate if requested
            if truncate_first:
                self.clientdata_db.execute(text(f'TRUNCATE TABLE "{table_name}"'))
                self.clientdata_db.commit()

            # Reload data
            file_path = file_info.get('minio_object_key') or file_info.get('file_path')
            file_type = file_info.get('file_type') or self._infer_file_type(
                file_info.get('original_filename', ''), file_path or ''
            )

            # Get column definitions
            columns = row.get('column_definitions', [])
            if isinstance(columns, str):
                import json
                columns = json.loads(columns)

            load_result = self._load_data_into_table(
                table_name=table_name,
                file_path=file_path,
                file_type=file_type,
                file_id=UUID(file_id),
                batch_id=file_info.get('batch_id'),
                columns=columns
            )

            if load_result.get('success'):
                # Update row count in definition (Client Data DB)
                update_query = text("""
                    UPDATE source_table_definitions
                    SET row_count = :row_count,
                        last_refreshed_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                """)
                self.clientdata_db.execute(update_query, {
                    'id': str(source_table_id),
                    'row_count': load_result.get('rows_loaded', 0)
                })
                self.clientdata_db.commit()
            
            return load_result
            
        except Exception as e:
            logger.error(f"Error reloading source table data: {str(e)}")
            return {
                'success': False,
                'error_message': str(e)
            }
    
    def drop_source_table(
        self,
        source_table_id: UUID,
        force: bool = False
    ) -> Dict[str, Any]:
        """
        Drop a source table and its definition.
        
        Args:
            source_table_id: UUID of the source table definition
            force: Force drop even if mappings exist
            
        Returns:
            Drop result dictionary
        """
        try:
            # Get source table definition (Client Data DB)
            query = text("""
                SELECT * FROM source_table_definitions WHERE id = :id
            """)
            result = self.clientdata_db.execute(query, {'id': str(source_table_id)})
            row = result.mappings().first()

            if not row:
                return {
                    'success': False,
                    'error_message': f'Source table definition {source_table_id} not found'
                }

            table_name = row['table_name']

            # Check for active mappings (Client Data DB)
            if not force:
                mapping_query = text("""
                    SELECT COUNT(*) as cnt FROM source_to_load_mappings
                    WHERE source_table_id = :source_table_id
                      AND mapping_status IN ('active', 'approved')
                """)
                mapping_result = self.clientdata_db.execute(mapping_query, {
                    'source_table_id': str(source_table_id)
                })
                mapping_count = mapping_result.scalar()

                if mapping_count and mapping_count > 0:
                    return {
                        'success': False,
                        'error_message': f'Table has {mapping_count} active mappings. Use force=true to override.'
                    }

            # Drop the physical table
            self._drop_table(table_name)

            # Mark definition as inactive (soft delete) (Client Data DB)
            update_query = text("""
                UPDATE source_table_definitions
                SET is_active = false,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
            """)
            self.clientdata_db.execute(update_query, {'id': str(source_table_id)})
            self.clientdata_db.commit()
            
            return {
                'success': True,
                'table_name': table_name,
                'message': f'Source table {table_name} dropped successfully'
            }
            
        except Exception as e:
            logger.error(f"Error dropping source table: {str(e)}")
            return {
                'success': False,
                'error_message': str(e)
            }
    
    def _get_file_info(self, file_id: UUID) -> Optional[Dict[str, Any]]:
        """Get file information from file_catalog."""
        try:
            query = text("""
                SELECT 
                    file_id, original_filename, file_type, mime_type,
                    file_path, minio_object_key, batch_id, project_id,
                    record_count, column_count
                FROM file_catalog
                WHERE file_id = :file_id AND is_deleted = false
            """)
            result = self.platform_db.execute(query, {'file_id': str(file_id)})
            row = result.mappings().first()
            return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting file info: {str(e)}")
            try:
                self.platform_db.rollback()
            except Exception:
                pass
            return None

    def _get_project_info(self, project_id: UUID) -> Optional[Dict[str, Any]]:
        """Get project information."""
        try:
            query = text("""
                SELECT id, project_code, project_name
                FROM projects
                WHERE id = :project_id
            """)
            result = self.platform_db.execute(query, {'project_id': str(project_id)})
            row = result.mappings().first()
            return dict(row) if row else None
        except Exception as e:
            logger.error(f"Error getting project info: {str(e)}")
            return None
    
    @staticmethod
    def _infer_file_type(filename: str, file_path: str) -> str:
        """Infer file type from filename or path extension."""
        import os
        for name in (filename, file_path):
            if name:
                ext = os.path.splitext(name)[1].lstrip('.').lower()
                if ext in ('xlsx', 'xls', 'csv'):
                    return ext
        return 'xlsx'

    def _generate_table_name(
        self,
        project_code: str,
        entity_name: str,
        version: str,
        batch_name: Optional[str] = None,
    ) -> str:
        """Generate source table name following naming convention.

        Format: src_{project}_{entity}_{batch}_{version}
        If no batch_name, omits that segment.
        """
        # Clean and normalize names
        project_code_clean = re.sub(r'[^a-zA-Z0-9]', '_', project_code.lower())
        entity_clean = re.sub(r'[^a-zA-Z0-9]', '_', entity_name.lower())
        version_clean = re.sub(r'[^a-zA-Z0-9]', '', version.lower())

        if batch_name:
            batch_clean = re.sub(r'[^a-zA-Z0-9]', '_', batch_name.lower())
            # Collapse consecutive underscores
            batch_clean = re.sub(r'_+', '_', batch_clean).strip('_')
            return f"src_{project_code_clean}_{entity_clean}_{batch_clean}_{version_clean}"

        return f"src_{project_code_clean}_{entity_clean}_{version_clean}"
    
    def _table_exists(self, table_name: str) -> bool:
        """Check if table exists in clientdata."""
        try:
            query = text("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = 'public'
                      AND table_name = :table_name
                )
            """)
            result = self.clientdata_db.execute(query, {'table_name': table_name})
            return result.scalar()
        except Exception:
            return False
    
    def _generate_source_table_ddl(
        self,
        table_name: str,
        columns: List[Dict[str, Any]]
    ) -> str:
        """Generate CREATE TABLE DDL for source table.

        All data columns use TEXT — source tables hold raw data as-is.
        The inferred ``pg_type`` from the schema extractor is stored in
        ``column_definitions`` for display and downstream load-table
        mapping, but is NOT enforced at the source table level.
        """
        # Generate dynamic column definitions — always TEXT for raw data
        dynamic_columns = []
        for col in columns:
            col_name = col['name']
            dynamic_columns.append(f'    "{col_name}" TEXT NULL')
        
        dynamic_cols_ddl = ",\n".join(dynamic_columns)
        
        ddl = f"""
CREATE TABLE "{table_name}" (
    -- Standard source table columns
{self.STANDARD_COLUMNS},
    
    -- Dynamic columns from source file
{dynamic_cols_ddl}
);

COMMENT ON TABLE "{table_name}" IS 'Source table generated from uploaded file';
"""
        return ddl
    
    def _create_source_table_indexes(self, table_name: str) -> None:
        """Create standard indexes on source table."""
        try:
            indexes = [
                f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_src_id" ON "{table_name}" ("_src_id")',
                f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_src_row_num" ON "{table_name}" ("_src_row_num")',
                f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_src_file_id" ON "{table_name}" ("_src_file_id")',
                f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_src_batch_id" ON "{table_name}" ("_src_batch_id")',
                f'CREATE INDEX IF NOT EXISTS "idx_{table_name}_src_hash" ON "{table_name}" ("_src_hash")',
            ]
            
            for idx_ddl in indexes:
                self.clientdata_db.execute(text(idx_ddl))
            
            self.clientdata_db.commit()
            logger.info(f"Created indexes for table {table_name}")
            
        except Exception as e:
            logger.warning(f"Error creating indexes: {str(e)}")
    
    def _load_data_into_table(
        self,
        table_name: str,
        file_path: str,
        file_type: str,
        file_id: UUID,
        batch_id: Optional[UUID],
        columns: List[Dict[str, Any]],
        promotion_id: Optional[UUID] = None,
        on_progress=None,
    ) -> Dict[str, Any]:
        """
        Load data from file into source table.

        Delegates to SourceDataLoaderService for chunked bulk loading
        that handles up to 100,000 rows efficiently.
        """
        from services.source_data_loader_service import SourceDataLoaderService

        loader = SourceDataLoaderService(
            clientdata_db=self.clientdata_db,
            minio_service=self.minio_service,
        )
        return loader.load_file_into_table(
            table_name=table_name,
            file_path=file_path,
            file_type=file_type,
            file_id=file_id,
            batch_id=batch_id,
            columns=columns,
            promotion_id=promotion_id,
            on_progress=on_progress,
        )
    
    def _clean_dataframe_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean DataFrame column names to match PostgreSQL naming."""
        new_columns = []
        seen = set()
        
        for col in df.columns:
            clean = re.sub(r'[^a-zA-Z0-9_]', '_', str(col).strip().lower())
            clean = re.sub(r'_+', '_', clean).strip('_')
            
            if not clean or not clean[0].isalpha():
                clean = 'col_' + clean
            
            original = clean
            counter = 1
            while clean in seen:
                clean = f"{original}_{counter}"
                counter += 1
            
            seen.add(clean)
            new_columns.append(clean)
        
        df.columns = new_columns
        return df
    
    @staticmethod
    def _sanitize_for_json(obj):
        """Convert numpy/pandas types to native Python for JSON serialization."""
        import numpy as np
        if isinstance(obj, dict):
            return {k: SourceTableGenerationService._sanitize_for_json(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [SourceTableGenerationService._sanitize_for_json(v) for v in obj]
        if isinstance(obj, (np.bool_,)):
            return bool(obj)
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, (np.ndarray,)):
            return obj.tolist()
        return obj

    def _register_source_table(
        self,
        table_name: str,
        project_id: UUID,
        file_id: UUID,
        entity_name: str,
        version: str,
        columns: List[Dict[str, Any]],
        row_count: int,
        created_by: Optional[str],
        entity_type_id: Optional[UUID] = None,
    ) -> UUID:
        """Register source table in Client Data DB."""
        import json

        source_table_id = uuid4()

        insert_query = text("""
            INSERT INTO source_table_definitions (
                id, project_id, file_catalog_id,
                table_name, entity_type_id,
                column_definitions, total_columns, row_count,
                version, is_active,
                created_at, created_by
            ) VALUES (
                :id, :project_id, :file_catalog_id,
                :table_name, :entity_type_id,
                :column_definitions, :total_columns, :row_count,
                :version, :is_active,
                CURRENT_TIMESTAMP, :created_by
            )
        """)

        sanitized_columns = self._sanitize_for_json(columns)

        self.clientdata_db.execute(insert_query, {
            'id': str(source_table_id),
            'project_id': str(project_id),
            'file_catalog_id': str(file_id),
            'table_name': table_name,
            'entity_type_id': str(entity_type_id) if entity_type_id else None,
            'column_definitions': json.dumps(sanitized_columns),
            'total_columns': len(columns),
            'row_count': row_count,
            'version': 1,
            'is_active': True,
            'created_by': created_by
        })

        self.clientdata_db.commit()
        logger.info(f"Registered source table definition: {source_table_id}")

        return source_table_id
    
    def _drop_table(self, table_name: str) -> None:
        """Drop a table from clientdata."""
        try:
            self.clientdata_db.execute(text(f'DROP TABLE IF EXISTS "{table_name}" CASCADE'))
            self.clientdata_db.commit()
            logger.info(f"Dropped table: {table_name}")
        except Exception as e:
            logger.error(f"Error dropping table: {str(e)}")
            self.clientdata_db.rollback()
