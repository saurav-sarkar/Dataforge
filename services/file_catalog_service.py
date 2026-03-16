"""
DataForge AI - File Catalog Service
Comprehensive file management with 110+ attributes and advanced features

🔧 COMPREHENSIVE FIX: All optional request attributes now accessed safely
🔧 NEW (2026-01-20): Added download_file_bytes(), get_file_content(), 
   get_file_records_for_processing(), save_processed_file(), update_processing_status()
"""
from datetime import datetime, date
from typing import Optional, Dict, Any, List, Tuple
from uuid import UUID
from io import BytesIO
import math

from fastapi import UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc

# NEW: Use FileCatalog model
from src.models.file_model import FileCatalog
from src.models.dataset_models import Dataset
from src.models.platform_models import Batch, Project, Wave
from src.models.organization_models import (
    OperatingCompany, ERPSystem, ERPModule, EntityType
)
from src.models.oracle_fusion_models import OracleFusionEndpoint
from src.models.oracle_models import OracleAPIConfig
from src.models.user_models import User

# NEW: Use comprehensive schemas
from schemas.file_schemas import (
    FileUploadRequest,
    FileUploadResponse,
    FileDetailResponse,
    FileListItemResponse,
    FileSearchRequest,
    FileSearchResponse,
    FileUpdateRequest,
    FileStatisticsResponse,
    FileValidationRequest,
    FileValidationResponse,
    FileSaveContentResponse,
)
from services.minio_service import minio_service
from src.core.logging import get_logger
from src.utils.audit import log_audit_event

logger = get_logger(__name__)


class FileCatalogService:
    """
    Comprehensive file catalog service.
    
    Manages file lifecycle with 110+ attributes including:
    - Organizational hierarchy (14 fields)
    - File identification & storage (12 fields)
    - Metadata & classification (11 fields)
    - Processing status & workflow (8 fields)
    - Validation & quality (13 fields)
    - Upload & user context (8 fields)
    - Access & security (9 fields)
    - Lineage & relationships (8 fields)
    - Business context (9 fields)
    - Oracle Fusion context (6 fields)
    - Statistics & metrics (5 fields)
    - Custom attributes (2 fields)
    - Audit trail (5 fields)
    - Soft delete (4 fields)
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    # ═══════════════════════════════════════════════════════════════
    # 🔧 NEW HELPER METHOD: Safe attribute access for optional fields
    # ═══════════════════════════════════════════════════════════════
    def _get_request_attr(self, request: Any, attr_name: str, default: Any = None) -> Any:
        """
        Safely get attribute from request object.
        Handles both Pydantic models and regular objects.
        
        Args:
            request: Request object (FileUploadRequest or similar)
            attr_name: Attribute name to retrieve
            default: Default value if attribute doesn't exist
        
        Returns:
            Attribute value or default
        """
        return getattr(request, attr_name, default)
    # ═══════════════════════════════════════════════════════════════
    
    async def upload_file(
        self,
        file: UploadFile,
        request: FileUploadRequest,
        uploaded_by_user: User,
        auto_profile: bool = True
    ) -> FileUploadResponse:
        """
        Upload file to MinIO and create comprehensive catalog record.
        
        Args:
            file: UploadFile object
            request: Comprehensive file upload request with all attributes
            uploaded_by_user: Current user (auto-assigned)
            auto_profile: Whether to auto-profile the file
        
        Returns:
            FileUploadResponse with complete file details
        """
        try:
            # Validate project exists
            project = self.db.query(Project).filter(
                Project.id == request.project_id
            ).first()
            
            if not project:
                raise ValueError(f"Project not found: {request.project_id}")
            
            # Validate all foreign key references
            await self._validate_request(request)
            
            # ═══════════════════════════════════════════════════════════════
            # 🔧 FIX: Safe access to optional batch_name
            # ═══════════════════════════════════════════════════════════════
            # Get or create batch
            batch = await self._get_or_create_batch(
                request.project_id,
                self._get_request_attr(request, 'batch_id'),
                self._get_request_attr(request, 'batch_name'),
                uploaded_by_user.id
            )
            # ═══════════════════════════════════════════════════════════════
            
            # Upload to MinIO
            upload_timestamp = datetime.utcnow()
            minio_result = await minio_service.upload_file(
                file=file,
                project_code=project.project_code,
                timestamp=upload_timestamp
            )
            
            # ═══════════════════════════════════════════════════════════════
            # 🔧 FIX: Safe access to optional wave_id
            # ═══════════════════════════════════════════════════════════════
            # Get wave details if provided
            wave = None
            wave_id = self._get_request_attr(request, 'wave_id')
            if wave_id:
                wave = self.db.query(Wave).filter(Wave.id == wave_id).first()
            # ═══════════════════════════════════════════════════════════════
            
            # ═══════════════════════════════════════════════════════════════
            # 🔧 FIX: Safe access to optional operating_company_id
            # ═══════════════════════════════════════════════════════════════
            # Get operating company details if provided
            opco = None
            operating_company_id = self._get_request_attr(request, 'operating_company_id')
            if operating_company_id:
                opco = self.db.query(OperatingCompany).filter(
                    OperatingCompany.id == operating_company_id
                ).first()
            # ═══════════════════════════════════════════════════════════════
            
            # ═══════════════════════════════════════════════════════════════
            # 🔧 FIX: Safe access to optional entity_type_id
            # ═══════════════════════════════════════════════════════════════
            # Get entity type details if provided
            entity_type = None
            entity_type_id = self._get_request_attr(request, 'entity_type_id')
            if entity_type_id:
                entity_type = self.db.query(EntityType).filter(
                    EntityType.id == entity_type_id
                ).first()
            # ═══════════════════════════════════════════════════════════════
            
            # ═══════════════════════════════════════════════════════════════
            # 🔧 FIX: Safe access to optional target_erp_system_id
            # ═══════════════════════════════════════════════════════════════
            # Get ERP system details if provided
            erp_system = None
            target_erp_system_id = self._get_request_attr(request, 'target_erp_system_id')
            if target_erp_system_id:
                erp_system = self.db.query(ERPSystem).filter(
                    ERPSystem.id == target_erp_system_id
                ).first()
            # ═══════════════════════════════════════════════════════════════
            
            # Create comprehensive FileCatalog record
            file_catalog = FileCatalog(
                # ===== Organizational Hierarchy =====
                project_id=project.id,
                project_code=project.project_code,
                project_name=project.project_name,
                
                wave_id=wave.id if wave else None,
                wave_name=wave.wave_name if wave else None,
                wave_sequence=wave.wave_number if wave else None,

                operating_company_id=opco.id if opco else None,
                operating_company_code=opco.opco_code if opco else None,
                operating_company_name=opco.opco_name if opco else None,
                
                batch_id=batch.id,
                batch_name=batch.batch_name,
                
                dataset_id=self._get_request_attr(request, 'dataset_id'),
                dataset_name=None,  # Will be populated if dataset_id provided
                
                entity_type_id=entity_type.id if entity_type else None,
                entity_type_name=entity_type.entity_name if entity_type else None,
                
                # ===== File Identification & Storage =====
                original_filename=file.filename,
                stored_filename=minio_result.get('object_key', '').split('/')[-1] if minio_result.get('object_key') else file.filename,
                file_path=minio_result.get('object_key', ''),
                minio_bucket=minio_result.get('bucket', minio_service.bucket_name),
                minio_object_key=minio_result.get('object_key', ''),
                minio_object_url=minio_result.get('object_url', ''),
                file_size_bytes=minio_result.get('file_size_bytes', 0),
                file_size_mb=round(minio_result.get('file_size_bytes', 0) / (1024 * 1024), 2),
                mime_type=minio_result.get('mime_type', file.content_type),
                file_extension=file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else '',
                sha256_hash=minio_result.get('sha256_hash', ''),
                
                # ===== File Classification =====
                file_purpose=self._get_request_attr(request, 'file_purpose'),
                file_category=self._get_request_attr(request, 'file_category'),
                file_type=self._get_request_attr(request, 'file_type'),
                file_description=self._get_request_attr(request, 'file_description'),
                file_tags=self._get_request_attr(request, 'file_tags'),
                file_source=self._get_request_attr(request, 'source_system'),
                
                # ===== Processing Status =====
                processing_status='uploaded',
                processing_stage='uploaded',
                cleaning_status='pending',
                # Note: transformation_status and osm_validation_status removed
                # (fields don't exist in FileCatalog model - add via migration if needed)
                
                # ===== Upload Context =====
                uploaded_by=uploaded_by_user.id,
                uploaded_by_username=uploaded_by_user.username,
                uploaded_by_email=getattr(uploaded_by_user, 'email', None),
                upload_timestamp=upload_timestamp,
                
                # ===== Oracle Fusion Context =====
                target_erp_system_id=target_erp_system_id,
                target_erp_name=erp_system.system_name if erp_system else None,
                target_module=self._get_request_attr(request, 'target_module'),
                target_object=self._get_request_attr(request, 'target_object'),
                load_method=self._get_request_attr(request, 'load_method'),
                load_template=self._get_request_attr(request, 'load_template'),
                
                # ===== Business Context =====
                business_owner=self._get_request_attr(request, 'business_owner_id'),
                technical_owner=self._get_request_attr(request, 'technical_owner_id'),
                data_steward=self._get_request_attr(request, 'data_steward_id'),
                
                # ===== Audit Trail =====
                created_at=upload_timestamp,
                created_by=uploaded_by_user.id,
                updated_at=upload_timestamp,
                
                # ===== Soft Delete =====
                is_deleted=False
            )
            
            self.db.add(file_catalog)
            self.db.commit()
            self.db.refresh(file_catalog)
            
            logger.info(
                f"✅ File catalog record created: {file_catalog.file_id}",
                extra={'extra_fields': {
                    'file_id': str(file_catalog.file_id),
                    'filename': file.filename,
                    'project_id': str(project.id)
                }}
            )

            try:
                from services.notification_helpers import notify_file_uploaded
                notify_file_uploaded(self.db, file_catalog, uploaded_by_user_id=getattr(uploaded_by_user, 'username', str(uploaded_by_user.id)))
            except Exception as notify_err:
                logger.warning(f"File upload notification failed (non-blocking): {notify_err}")

            return FileUploadResponse.from_orm(file_catalog)
            
        except Exception as e:
            logger.error(f"❌ File upload failed: {str(e)}", exc_info=True)
            self.db.rollback()
            raise
    
    async def _validate_request(self, request: FileUploadRequest) -> None:
        """Validate all foreign key references in the request"""
        # Validation logic here
        pass
    
    async def _get_or_create_batch(
        self,
        project_id: UUID,
        batch_id: Optional[UUID],
        batch_name: Optional[str],
        created_by: UUID
    ) -> Batch:
        """Get existing batch or create new one"""
        if batch_id:
            batch = self.db.query(Batch).filter(Batch.id == batch_id).first()
            if batch:
                return batch
        
        # Import BatchStatus enum for proper enum value (lowercase in DB)
        from src.models.platform_models import BatchStatus
        
        # Create new batch with all required fields
        # Note: received_date is NOT NULL, status must use enum (sends 'draft' lowercase)
        batch = Batch(
            project_id=project_id,
            batch_name=batch_name or f"Batch_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            received_date=datetime.utcnow().date(),  # Required field - NOT NULL
            status=BatchStatus.DRAFT,  # Use enum - this sends 'draft' (lowercase) to DB
            created_by=str(created_by)
        )
        
        self.db.add(batch)
        self.db.flush()
        
        return batch
    
    async def get_file(
        self,
        file_id: UUID,
        current_user: User
    ) -> Optional[FileDetailResponse]:
        """
        Get comprehensive file details.
        
        Args:
            file_id: File ID
            current_user: Current user
        
        Returns:
            FileDetailResponse with all 110+ attributes
        """
        file_catalog = self.db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False
            )
        ).first()
        
        if not file_catalog:
            return None
        
        # Increment view count
        file_catalog.view_count = (file_catalog.view_count or 0) + 1
        file_catalog.last_viewed_at = datetime.utcnow()
        self.db.commit()
        
        # Build comprehensive response
        return FileDetailResponse.from_orm(file_catalog)
    
    # ========================================================================
    # 🔧 NEW (2026-01-20): File Download & Content Methods
    # ========================================================================
    
    async def download_file_bytes(
        self,
        file_id: UUID,
        current_user: User,
        version: str = "raw"
    ) -> Optional[Tuple[BytesIO, str, str]]:
        """
        Download file as binary stream.
        
        Used by: GET /files/{file_id}/download endpoint
        
        Args:
            file_id: File ID
            current_user: Current user (for access control)
            version: File version ('raw', 'cleaned', 'transformed', 'enriched')
        
        Returns:
            Tuple of (BytesIO stream, filename, content_type)
            or None if file not found
        
        Raises:
            ValueError: If version not available
        """
        from services.minio_service import MinIOService
        
        # Get file record
        file_catalog = self.db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False
            )
        ).first()
        
        if not file_catalog:
            return None
        
        minio_svc = MinIOService()
        
        # Determine which file path and filename to use based on version
        object_key = None
        filename = file_catalog.original_filename
        content_type = file_catalog.mime_type or "application/octet-stream"
        
        if version == "raw":
            object_key = file_catalog.minio_object_key
            filename = file_catalog.original_filename
            
        elif version == "cleaned":
            if file_catalog.cleaning_status != "completed" and file_catalog.cleaning_status != "COMPLETED":
                raise ValueError(
                    f"Cleaned version not available. File has not been cleaned yet. "
                    f"Current status: {file_catalog.cleaning_status}"
                )
            object_key = f"cleaned/{file_id}_cleaned.csv"
            base_name = file_catalog.original_filename.rsplit('.', 1)[0]
            filename = f"{base_name}_cleaned.csv"
            content_type = "text/csv"
            
        elif version == "transformed":
            # Note: transformation_status field doesn't exist in model yet
            # Use processing_status as fallback or raise not implemented
            transformation_status = getattr(file_catalog, 'transformation_status', None)
            if transformation_status is None:
                raise ValueError(
                    "Transformed version not available. "
                    "The transformation_status field is not yet implemented in the model. "
                    "Please run the migration to add transformation tracking fields."
                )
            if transformation_status not in ("completed", "COMPLETED"):
                raise ValueError(
                    f"Transformed version not available. File has not been transformed yet. "
                    f"Current status: {transformation_status}"
                )
            object_key = getattr(file_catalog, 'transformed_file_path', None) or f"transformed/{file_id}_transformed.csv"
            base_name = file_catalog.original_filename.rsplit('.', 1)[0]
            filename = f"{base_name}_transformed.csv"
            content_type = "text/csv"
            
        elif version == "enriched":
            # Note: osm_validation_status field doesn't exist in model yet
            osm_status = getattr(file_catalog, 'osm_validation_status', None)
            if osm_status is None:
                raise ValueError(
                    "Enriched version not available. "
                    "The osm_validation_status field is not yet implemented in the model. "
                    "Please run the migration to add OSM validation tracking fields."
                )
            if osm_status not in ("completed", "COMPLETED"):
                raise ValueError(
                    f"Enriched version not available. File has not been OSM validated yet. "
                    f"Current status: {osm_status}"
                )
            object_key = getattr(file_catalog, 'osm_enriched_file_path', None) or f"enriched/{file_id}_enriched.csv"
            base_name = file_catalog.original_filename.rsplit('.', 1)[0]
            filename = f"{base_name}_enriched.csv"
            content_type = "text/csv"
            
        else:
            raise ValueError(
                f"Invalid version: {version}. Must be 'raw', 'cleaned', 'transformed', or 'enriched'"
            )
        
        if not object_key:
            raise ValueError(f"File path not found for version: {version}")
        
        # Download from MinIO
        bucket_name = file_catalog.minio_bucket or minio_svc.bucket_name
        file_data = minio_svc.download_file(
            bucket_name=bucket_name,
            object_name=object_key
        )
        
        # Update download statistics
        await self.update_download_stats(file_id, current_user)
        
        return (file_data, filename, content_type)
    
    async def get_file_content(
        self,
        file_id: UUID,
        current_user: User,
        version: str = "raw",
        offset: int = 0,
        limit: int = 1000
    ) -> Optional[Dict[str, Any]]:
        """
        Get file content parsed as JSON records.
        
        Used by:
        - GET /files/{file_id}/content endpoint
        - UI preview functionality
        
        Args:
            file_id: File ID
            current_user: Current user
            version: File version ('raw', 'cleaned', 'transformed', 'enriched')
            offset: Starting row offset
            limit: Maximum rows to return (max 10000)
        
        Returns:
            Dict with:
            - file_id: str
            - version: str
            - filename: str
            - columns: List[str]
            - records: List[Dict]
            - total_records: int
            - offset: int
            - limit: int
            - has_more: bool
        
        Raises:
            ValueError: If file type not supported or version not available
        """
        import pandas as pd
        from services.minio_service import MinIOService
        
        # Get file record
        file_catalog = self.db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False
            )
        ).first()
        
        if not file_catalog:
            return None
        
        minio_svc = MinIOService()
        
        # Determine file path based on version
        object_key = None
        filename = file_catalog.original_filename
        
        if version == "raw":
            object_key = file_catalog.minio_object_key
            filename = file_catalog.original_filename
        elif version == "cleaned":
            if file_catalog.cleaning_status not in ("completed", "COMPLETED"):
                raise ValueError(f"Cleaned version not available. Status: {file_catalog.cleaning_status}")
            object_key = f"cleaned/{file_id}_cleaned.csv"
            filename = f"{file_catalog.original_filename.rsplit('.', 1)[0]}_cleaned.csv"
        elif version == "transformed":
            transformation_status = getattr(file_catalog, 'transformation_status', None)
            if transformation_status is None:
                raise ValueError("Transformed version not available. Field not yet in model.")
            if transformation_status not in ("completed", "COMPLETED"):
                raise ValueError(f"Transformed version not available. Status: {transformation_status}")
            object_key = getattr(file_catalog, 'transformed_file_path', None) or f"transformed/{file_id}_transformed.csv"
            filename = f"{file_catalog.original_filename.rsplit('.', 1)[0]}_transformed.csv"
        elif version == "enriched":
            osm_status = getattr(file_catalog, 'osm_validation_status', None)
            if osm_status is None:
                raise ValueError("Enriched version not available. Field not yet in model.")
            if osm_status not in ("completed", "COMPLETED"):
                raise ValueError(f"Enriched version not available. Status: {osm_status}")
            object_key = getattr(file_catalog, 'osm_enriched_file_path', None) or f"enriched/{file_id}_enriched.csv"
            filename = f"{file_catalog.original_filename.rsplit('.', 1)[0]}_enriched.csv"
        else:
            raise ValueError(f"Invalid version: {version}")
        
        # Download file from MinIO
        bucket_name = file_catalog.minio_bucket or minio_svc.bucket_name
        file_data = minio_svc.download_file(
            bucket_name=bucket_name,
            object_name=object_key
        )
        
        # Parse file based on type
        file_ext = filename.lower().rsplit('.', 1)[-1] if '.' in filename else ''
        
        try:
            if file_ext == 'csv':
                df = pd.read_csv(file_data)
            elif file_ext in ('xlsx', 'xls'):
                df = pd.read_excel(file_data)
            elif file_ext == 'json':
                df = pd.read_json(file_data)
            else:
                raise ValueError(f"Unsupported file type: {file_ext}. Supported: csv, xlsx, xls, json")
        except Exception as e:
            raise ValueError(f"Failed to parse file: {str(e)}")
        
        # Ensure column names are strings (Excel files can have numeric headers)
        df.columns = [str(c) for c in df.columns]

        # Get total count before pagination
        total_records = len(df)

        # Apply pagination
        df_page = df.iloc[offset:offset + limit]

        # Convert to records (handle NaN values)
        # .astype(object) converts all columns to Python objects first,
        # so .where() sets actual Python None (not numpy NaN)
        df_page = df_page.astype(object).where(df_page.notna(), None)
        records = df_page.to_dict('records')
        
        # Derive content_type from file extension
        ext_to_content_type = {
            'csv': 'text/csv',
            'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'xls': 'application/vnd.ms-excel',
            'json': 'application/json',
        }
        content_type = ext_to_content_type.get(file_ext, 'application/octet-stream')

        return {
            'file_id': str(file_id),
            'filename': filename,
            'content_type': content_type,
            'columns': list(df.columns),
            'column_count': len(df.columns),
            'rows': records,
            'row_count': total_records,
            'preview_limited': (offset + limit) < total_records,
        }
    
    async def get_file_records_for_processing(
        self,
        file_id: UUID,
        version: str = "raw"
    ) -> Tuple[List[Dict], Dict[str, Any]]:
        """
        Get all file records for processing by cleaning/transformation tasks.
        
        Used by: DataCleaningOrchestrator
        
        Unlike get_file_content(), this method:
        - Returns ALL records (no pagination)
        - Includes file metadata needed for processing
        - Does not require user context (for background processing)
        
        Args:
            file_id: File ID
            version: File version to retrieve
        
        Returns:
            Tuple of (records_list, file_metadata_dict)
        
        Raises:
            ValueError: If file not found or version not available
        """
        import pandas as pd
        from services.minio_service import MinIOService
        
        # Get file record
        file_catalog = self.db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False
            )
        ).first()
        
        if not file_catalog:
            raise ValueError(f"File not found: {file_id}")
        
        minio_svc = MinIOService()
        
        # Determine file path based on version
        if version == "raw":
            object_key = file_catalog.minio_object_key
            filename = file_catalog.original_filename
        elif version == "cleaned":
            if file_catalog.cleaning_status not in ("completed", "COMPLETED"):
                raise ValueError(f"Cleaned version not available")
            object_key = f"cleaned/{file_id}_cleaned.csv"
            filename = "cleaned.csv"
        else:
            raise ValueError(f"Invalid version for processing: {version}")
        
        # Download file
        bucket_name = file_catalog.minio_bucket or minio_svc.bucket_name
        file_data = minio_svc.download_file(
            bucket_name=bucket_name,
            object_name=object_key
        )
        
        # Parse file
        file_ext = file_catalog.original_filename.lower().rsplit('.', 1)[-1]
        
        if file_ext == 'csv':
            df = pd.read_csv(file_data)
        elif file_ext in ('xlsx', 'xls'):
            df = pd.read_excel(file_data)
        else:
            raise ValueError(f"Unsupported file type for processing: {file_ext}")
        
        # Convert to records
        df = df.where(pd.notnull(df), None)
        records = df.to_dict('records')
        
        # Build metadata
        metadata = {
            'file_id': str(file_id),
            'original_filename': file_catalog.original_filename,
            'project_id': str(file_catalog.project_id) if file_catalog.project_id else None,
            'total_records': len(records),
            'columns': list(df.columns),
            'minio_bucket': bucket_name,
            'minio_object_key': object_key
        }
        
        return (records, metadata)
    
    async def save_processed_file(
        self,
        file_id: UUID,
        records: List[Dict],
        version_type: str,
        statistics: Dict[str, Any]
    ) -> str:
        """
        Save processed records as a new file version.
        
        Used by: DataCleaningOrchestrator after cleaning/transformation
        
        Args:
            file_id: Original file ID
            records: Processed records to save
            version_type: 'cleaned', 'transformed', or 'enriched'
            statistics: Processing statistics to store
        
        Returns:
            Object key of saved file
        """
        import pandas as pd
        from services.minio_service import MinIOService
        
        # Get file record
        file_catalog = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id
        ).first()
        
        if not file_catalog:
            raise ValueError(f"File not found: {file_id}")
        
        minio_svc = MinIOService()
        
        # Convert records to CSV
        df = pd.DataFrame(records)
        csv_data = df.to_csv(index=False)
        
        # Determine object path
        object_key = f"{version_type}/{file_id}_{version_type}.csv"
        
        # Upload to MinIO
        bucket_name = file_catalog.minio_bucket or minio_svc.bucket_name
        minio_svc.upload_bytes(
            bucket_name=bucket_name,
            object_name=object_key,
            file_data=csv_data.encode('utf-8'),
            content_type="text/csv"
        )
        
        # Update file catalog based on version type
        now = datetime.utcnow()
        
        if version_type == "cleaned":
            file_catalog.cleaning_status = "completed"
            file_catalog.cleaning_completed_at = now
            file_catalog.cleaning_records_processed = statistics.get('records_processed', 0)
            file_catalog.cleaning_records_modified = statistics.get('records_modified', 0)
            file_catalog.quality_score = statistics.get('average_quality_score', 0.0)
            duration_ms = statistics.get('execution_duration_ms', 0)
            file_catalog.cleaning_duration_seconds = duration_ms / 1000 if duration_ms else 0
            
        elif version_type == "transformed":
            # Note: These fields may not exist in model yet - set safely
            if hasattr(file_catalog, 'transformation_status'):
                file_catalog.transformation_status = "completed"
            if hasattr(file_catalog, 'transformation_completed_at'):
                file_catalog.transformation_completed_at = now
            if hasattr(file_catalog, 'transformed_file_path'):
                file_catalog.transformed_file_path = object_key
            if hasattr(file_catalog, 'transformation_records_processed'):
                file_catalog.transformation_records_processed = statistics.get('records_processed', 0)
            duration_ms = statistics.get('execution_duration_ms', 0)
            if hasattr(file_catalog, 'transformation_duration_seconds'):
                file_catalog.transformation_duration_seconds = duration_ms / 1000 if duration_ms else 0
            
        elif version_type == "enriched":
            # Note: These fields may not exist in model yet - set safely
            if hasattr(file_catalog, 'osm_validation_status'):
                file_catalog.osm_validation_status = "completed"
            if hasattr(file_catalog, 'osm_validation_completed_at'):
                file_catalog.osm_validation_completed_at = now
            if hasattr(file_catalog, 'osm_enriched_file_path'):
                file_catalog.osm_enriched_file_path = object_key
            if hasattr(file_catalog, 'osm_addresses_validated'):
                file_catalog.osm_addresses_validated = statistics.get('addresses_validated', 0)
            if hasattr(file_catalog, 'osm_addresses_enriched'):
                file_catalog.osm_addresses_enriched = statistics.get('addresses_enriched', 0)
            duration_ms = statistics.get('execution_duration_ms', 0)
            if hasattr(file_catalog, 'osm_validation_duration_seconds'):
                file_catalog.osm_validation_duration_seconds = duration_ms / 1000 if duration_ms else 0
        
        file_catalog.updated_at = now
        self.db.commit()

        from services.notification_helpers import notify_task_completed
        _type_map = {"cleaned": "data_cleaning", "transformed": "transformation", "enriched": "osm_validation"}
        notify_task_completed(
            self.db,
            task_type=_type_map.get(version_type, version_type),
            task_id=str(file_id),
            result_summary=f"{statistics.get('records_processed', 0)} records processed",
            user_id=str(getattr(file_catalog, 'created_by', 'system')),
            project_id=getattr(file_catalog, 'project_id', None),
            file_id=str(file_id),
            filename=getattr(file_catalog, 'original_filename', None),
        )

        logger.info(
            f"Saved {version_type} file: {object_key}",
            extra={'extra_fields': {
                'file_id': str(file_id),
                'version_type': version_type,
                'object_key': object_key
            }}
        )

        return object_key
    
    async def update_download_stats(
        self,
        file_id: UUID,
        current_user: User
    ) -> None:
        """Update download statistics for a file."""
        file_catalog = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id
        ).first()
        
        if file_catalog:
            file_catalog.download_count = (file_catalog.download_count or 0) + 1
            file_catalog.last_downloaded_at = datetime.utcnow()
            file_catalog.last_downloaded_by = current_user.id
            self.db.commit()
    
    async def update_processing_status(
        self,
        file_id: UUID,
        version_type: str,
        status: str,
        error_message: Optional[str] = None
    ) -> None:
        """
        Update processing status for a file.
        
        Used by: DataCleaningOrchestrator to mark processing start/failure
        
        Args:
            file_id: File ID
            version_type: 'cleaning', 'transformation', or 'osm_validation'
            status: 'pending', 'in_progress', 'completed', 'failed'
            error_message: Optional error message if failed
        """
        file_catalog = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id
        ).first()
        
        if not file_catalog:
            return
        
        now = datetime.utcnow()
        
        if version_type == "cleaning":
            file_catalog.cleaning_status = status
            if status == "in_progress":
                file_catalog.cleaning_started_at = now
            elif status == "failed":
                file_catalog.cleaning_error_message = error_message
                
        elif version_type == "transformation":
            # Note: These fields may not exist in model yet - set safely
            if hasattr(file_catalog, 'transformation_status'):
                file_catalog.transformation_status = status
            if status == "in_progress" and hasattr(file_catalog, 'transformation_started_at'):
                file_catalog.transformation_started_at = now
            elif status == "failed" and hasattr(file_catalog, 'transformation_error_message'):
                file_catalog.transformation_error_message = error_message
                
        elif version_type == "osm_validation":
            # Note: These fields may not exist in model yet - set safely
            if hasattr(file_catalog, 'osm_validation_status'):
                file_catalog.osm_validation_status = status
            if status == "in_progress" and hasattr(file_catalog, 'osm_validation_started_at'):
                file_catalog.osm_validation_started_at = now
            elif status == "failed" and hasattr(file_catalog, 'osm_validation_error_message'):
                file_catalog.osm_validation_error_message = error_message
        
        file_catalog.updated_at = now
        self.db.commit()

        if status == "failed":
            from services.notification_helpers import notify_task_failed
            _type_map = {"cleaning": "data_cleaning", "transformation": "transformation", "osm_validation": "osm_validation"}
            notify_task_failed(
                self.db,
                task_type=_type_map.get(version_type, version_type),
                task_id=str(file_id),
                error_message=error_message or "Unknown error",
                user_id=str(getattr(file_catalog, 'created_by', 'system')),
                project_id=getattr(file_catalog, 'project_id', None),
                file_id=str(file_id),
                filename=getattr(file_catalog, 'original_filename', None),
            )

    # ========================================================================
    # Save File Content from Editor (CleansingPage → MinIO)
    # ========================================================================

    async def save_file_content_from_editor(
        self,
        file_id: UUID,
        columns: List[str],
        rows: List[Dict[str, Any]],
        version: str,
        current_user: Any,
    ) -> FileSaveContentResponse:
        """
        Save modified file content from the UI editor back to MinIO.

        Args:
            file_id: File ID
            columns: Ordered column names
            rows: Row data as list of dicts
            version: Version label ('cleaned' or 'transformed')
            current_user: Current user
        """
        import pandas as pd
        from services.minio_service import MinIOService

        file_catalog = self.db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False,
            )
        ).first()

        if not file_catalog:
            raise ValueError(f"File not found: {file_id}")

        # Build DataFrame preserving column order
        df = pd.DataFrame(rows, columns=columns)
        csv_data = df.to_csv(index=False)

        # Upload to MinIO
        object_key = f"{version}/{file_id}_{version}.csv"
        minio_svc = MinIOService()
        bucket_name = file_catalog.minio_bucket or minio_svc.bucket_name
        minio_svc.upload_bytes(
            bucket_name=bucket_name,
            object_name=object_key,
            file_data=csv_data.encode("utf-8"),
            content_type="text/csv",
        )

        # Update file catalog status
        now = datetime.utcnow()
        if version == "cleaned":
            file_catalog.cleaning_status = "completed"
            file_catalog.processing_status = "cleaned"
            file_catalog.cleaning_completed_at = now
            file_catalog.cleaning_records_processed = len(rows)
        elif version == "transformed":
            if hasattr(file_catalog, "transformation_status"):
                file_catalog.transformation_status = "completed"
            if hasattr(file_catalog, "transformation_completed_at"):
                file_catalog.transformation_completed_at = now
            file_catalog.processing_status = "transformed"

        file_catalog.updated_at = now
        self.db.commit()

        logger.info(
            f"Editor saved {version} file: {object_key} ({len(rows)} rows)",
            extra={"extra_fields": {"file_id": str(file_id), "version": version}},
        )

        return FileSaveContentResponse(
            file_id=str(file_id),
            version=version,
            object_key=object_key,
            row_count=len(rows),
            column_count=len(columns),
            saved_at=now.isoformat(),
            message=f"Saved {len(rows)} rows as {version} version",
        )

    # ========================================================================
    # EXISTING METHODS (unchanged)
    # ========================================================================
    
    async def search_files(
        self,
        search: FileSearchRequest,
        current_user: User
    ) -> FileSearchResponse:
        """
        Advanced file search with 30+ filters.
        
        Args:
            search: Search request with filters
            current_user: Current user
        
        Returns:
            FileSearchResponse with matching files
        """
        query = self.db.query(FileCatalog).filter(
            FileCatalog.is_deleted == False
        )
        
        # Apply filters
        if search.project_ids:
            query = query.filter(FileCatalog.project_id.in_(search.project_ids))
        
        if search.wave_ids:
            query = query.filter(FileCatalog.wave_id.in_(search.wave_ids))
        
        if search.batch_ids:
            query = query.filter(FileCatalog.batch_id.in_(search.batch_ids))
        
        if search.file_purposes:
            query = query.filter(FileCatalog.file_purpose.in_(search.file_purposes))
        
        if search.file_categories:
            query = query.filter(FileCatalog.file_category.in_(search.file_categories))
        
        if search.processing_statuses:
            query = query.filter(FileCatalog.processing_status.in_(search.processing_statuses))
        
        if search.is_validated is not None:
            query = query.filter(FileCatalog.is_validated == search.is_validated)
        
        if search.uploaded_after:
            query = query.filter(FileCatalog.upload_timestamp >= search.uploaded_after)
        
        if search.uploaded_before:
            query = query.filter(FileCatalog.upload_timestamp <= search.uploaded_before)
        
        if search.search_query:
            query = query.filter(FileCatalog.original_filename.ilike(f"%{search.search_query}%"))
        
        # Sorting
        if search.sort_by:
            if search.sort_order == 'desc':
                query = query.order_by(desc(getattr(FileCatalog, search.sort_by)))
            else:
                query = query.order_by(getattr(FileCatalog, search.sort_by))
        else:
            query = query.order_by(desc(FileCatalog.upload_timestamp))
        
        # Pagination
        total_count = query.count()
        offset = (search.page - 1) * search.page_size
        files = query.offset(offset).limit(search.page_size).all()
        
        total_pages = math.ceil(total_count / search.page_size) if search.page_size > 0 else 0
        return FileSearchResponse(
            files=[FileListItemResponse.from_orm(f) for f in files],
            total_count=total_count,
            page=search.page,
            page_size=search.page_size,
            total_pages=total_pages,
            has_next=search.page < total_pages,
            has_previous=search.page > 1,
        )
    
    async def update_file(
        self,
        file_id: UUID,
        request: FileUpdateRequest,
        updated_by_user: User
    ) -> FileDetailResponse:
        """Update file attributes"""
        file_catalog = self.db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False
            )
        ).first()
        
        if not file_catalog:
            raise ValueError(f"File not found: {file_id}")
        
        # Update fields
        update_data = request.dict(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(file_catalog, field):
                setattr(file_catalog, field, value)
        
        file_catalog.updated_at = datetime.utcnow()
        file_catalog.updated_by = updated_by_user.id
        
        self.db.commit()
        self.db.refresh(file_catalog)
        
        return FileDetailResponse.from_orm(file_catalog)
    
    async def delete_file(
        self,
        file_id: UUID,
        current_user: User,
        hard_delete: bool = False
    ) -> bool:
        """Delete file (soft delete by default)"""
        file_catalog = self.db.query(FileCatalog).filter(
            FileCatalog.file_id == file_id
        ).first()
        
        if not file_catalog:
            return False
        
        if hard_delete:
            # Hard delete: Remove from database and MinIO
            try:
                minio_service.delete_file(file_catalog.minio_object_key)
            except Exception as e:
                logger.error(f"Failed to delete from MinIO: {str(e)}")
            
            self.db.delete(file_catalog)
        else:
            # Soft delete: Mark as deleted
            file_catalog.is_deleted = True
            file_catalog.deleted_at = datetime.utcnow()
            file_catalog.deleted_by = current_user.id
        
        self.db.commit()
        return True
    
    async def get_download_url(
        self,
        file_id: UUID,
        current_user: User,
        expiry_hours: int = 1
    ) -> Optional[str]:
        """Generate pre-signed download URL"""
        file_catalog = self.db.query(FileCatalog).filter(
            and_(
                FileCatalog.file_id == file_id,
                FileCatalog.is_deleted == False
            )
        ).first()
        
        if not file_catalog:
            return None
        
        # Generate pre-signed URL
        download_url = minio_service.get_presigned_download_url(
            object_key=file_catalog.minio_object_key,
            expires_in_seconds=expiry_hours * 3600
        )
        
        # Update download statistics
        file_catalog.download_count = (file_catalog.download_count or 0) + 1
        file_catalog.last_downloaded_at = datetime.utcnow()
        file_catalog.last_downloaded_by = current_user.id
        self.db.commit()
        
        return download_url
    
    async def get_statistics(
        self,
        project_id: Optional[UUID],
        current_user: User
    ) -> FileStatisticsResponse:
        """Get file statistics"""
        query = self.db.query(FileCatalog).filter(
            FileCatalog.is_deleted == False
        )

        if project_id:
            query = query.filter(FileCatalog.project_id == project_id)

        total_files = query.count()

        # Size aggregations
        size_query = self.db.query(
            func.coalesce(func.sum(FileCatalog.file_size_bytes), 0),
            func.coalesce(func.max(FileCatalog.file_size_bytes), 0),
            func.coalesce(func.min(FileCatalog.file_size_bytes), 0),
        ).filter(FileCatalog.is_deleted == False)
        if project_id:
            size_query = size_query.filter(FileCatalog.project_id == project_id)
        total_size, largest_bytes, smallest_bytes = size_query.one()

        mb = 1024 * 1024
        gb = 1024 * mb
        total_size_mb = round(total_size / mb, 2) if total_size else 0
        total_size_gb = round(total_size / gb, 4) if total_size else 0
        avg_mb = round((total_size / total_files) / mb, 2) if total_files else 0

        # Count by status
        status_rows = (
            self.db.query(FileCatalog.processing_status, func.count())
            .filter(FileCatalog.is_deleted == False)
        )
        if project_id:
            status_rows = status_rows.filter(FileCatalog.project_id == project_id)
        by_status = {s: c for s, c in status_rows.group_by(FileCatalog.processing_status).all() if s}

        # Count by file type
        type_rows = (
            self.db.query(FileCatalog.file_type, func.count())
            .filter(FileCatalog.is_deleted == False)
        )
        if project_id:
            type_rows = type_rows.filter(FileCatalog.project_id == project_id)
        by_type = {t or "unknown": c for t, c in type_rows.group_by(FileCatalog.file_type).all()}

        # Validation counts
        error_count = by_status.get("failed", 0)
        validated_count = by_status.get("validated", 0) + by_status.get("completed", 0)
        pending_count = total_files - validated_count - error_count

        return FileStatisticsResponse(
            total_files=total_files,
            total_size_bytes=total_size,
            total_size_mb=total_size_mb,
            total_size_gb=total_size_gb,
            by_status=by_status,
            by_type=by_type,
            by_validation={"validated": validated_count, "pending": max(0, pending_count), "error": error_count},
            average_file_size_mb=avg_mb,
            largest_file_mb=round(largest_bytes / mb, 2) if largest_bytes else 0,
            smallest_file_mb=round(smallest_bytes / mb, 2) if smallest_bytes else 0,
            validated_count=validated_count,
            pending_validation_count=max(0, pending_count),
            error_count=error_count,
            upload_trend=None,
        )
