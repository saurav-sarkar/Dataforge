"""
DataForge AI - File Service
Orchestrates file upload, storage, and attribute management
"""
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
import math

from fastapi import UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

# FIXED IMPORTS - All models from correct locations
from src.models.dataset_models import File, Dataset
from src.models.platform_models import Batch, Project, Wave
from src.models.organization_models import (
    OperatingCompany, ERPSystem, ERPModule, EntityType
)
from src.models.oracle_fusion_models import OracleFusionEndpoint
from src.models.oracle_models import OracleAPIConfig
from src.models.user_models import User
from schemas.file import (
    FileAttributesInput,
    FileUploadResponse,
    FileDetailResponse,
    FileListResponse
)
from services.minio_service import minio_service
from src.core.logging import get_logger
from src.utils.audit import log_audit_event

logger = get_logger(__name__)


class FileService:
    """Service for file management operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def upload_file(
        self,
        file: UploadFile,
        attributes: FileAttributesInput,
        uploaded_by_user: User,
        auto_profile: bool = True
    ) -> FileUploadResponse:
        """
        Upload file to MinIO and create database record with attributes.
        
        Args:
            file: UploadFile object
            attributes: File attributes
            uploaded_by_user: Current user (auto-assigned)
            auto_profile: Whether to auto-profile the file
        
        Returns:
            FileUploadResponse
        """
        try:
            # Validate project exists
            project = self.db.query(Project).filter(
                Project.id == attributes.project_id
            ).first()
            
            if not project:
                raise ValueError(f"Project not found: {attributes.project_id}")
            
            # Validate all foreign key references
            await self._validate_attributes(attributes)
            
            # Get or create batch
            batch = await self._get_or_create_batch(
                attributes.project_id,
                attributes.batch_id,
                attributes.batch_name,
                uploaded_by_user.id
            )
            
            # Upload to MinIO
            upload_timestamp = datetime.utcnow()
            minio_result = await minio_service.upload_file(
                file=file,
                project_code=project.project_code,
                timestamp=upload_timestamp
            )
            
            # Determine file type - use FileType enum from platform_models
            from src.models.platform_models import FileType
            
            file_extension = file.filename.split('.')[-1].upper()
            
            # Map extension to FileType enum
            if file_extension == 'CSV':
                file_type = FileType.CSV
            elif file_extension in ('XLSX', 'XLS'):
                file_type = FileType.XLSX
            elif file_extension == 'XML':
                file_type = FileType.XML
            elif file_extension == 'JSON':
                file_type = FileType.JSON
            else:
                file_type = FileType.CSV  # Default fallback
            
            # ================================================================
            # ERP Module Resolution - Derive or fetch erp_module_id
            # ================================================================
            erp_module_id = getattr(attributes, 'erp_module_id', None)
            erp_module_name = None
            
            # Auto-derive erp_module_id from entity_type if not provided
            if not erp_module_id and attributes.entity_type_id:
                entity_type = self.db.query(EntityType).filter(
                    EntityType.id == attributes.entity_type_id
                ).first()
                if entity_type and entity_type.erp_module_id:
                    erp_module_id = entity_type.erp_module_id
                    # Get module name via relationship or separate query
                    if entity_type.erp_module:
                        erp_module_name = entity_type.erp_module.module_name
                    else:
                        # Fallback: query directly
                        erp_module = self.db.query(ERPModule).filter(
                            ERPModule.id == erp_module_id
                        ).first()
                        erp_module_name = erp_module.module_name if erp_module else None
                    logger.info(f"Auto-derived erp_module_id={erp_module_id} from entity_type_id={attributes.entity_type_id}")
            
            # If erp_module_id is explicitly provided, fetch the module name
            elif erp_module_id:
                erp_module = self.db.query(ERPModule).filter(
                    ERPModule.id == erp_module_id
                ).first()
                erp_module_name = erp_module.module_name if erp_module else None
            
            # Create file record
            file_record = File(
                batch_id=batch.id,
                original_filename=file.filename,
                file_type=file_type,
                mime_type=minio_result['mime_type'],
                file_size_bytes=minio_result['file_size_bytes'],
                sha256_hash=minio_result['sha256_hash'],
                row_count=0,  # Will be updated during profiling
                encoding='UTF-8',  # Default, will be detected during profiling
                object_store_url=minio_result['object_url'],
                object_store_bucket=minio_result['bucket'],
                object_store_key=minio_result['object_key'],
                # status will use default from model (FileStatus.INGESTED)
                # Optional attributes
                oracle_fusion_endpoint_id=attributes.oracle_fusion_endpoint_id,
                oracle_api_config_id=attributes.oracle_api_config_id,
                dataset_id=attributes.dataset_id,
                target_entity_type_id=attributes.entity_type_id,
                intended_load_method=attributes.intended_load_method,
                target_environment=attributes.target_environment,
                expected_record_count=attributes.expected_record_count,
                data_quality_threshold=attributes.data_quality_threshold,
                upload_purpose=attributes.upload_purpose,
                business_priority=attributes.business_priority,
                required_by_date=attributes.required_by_date,
                depends_on_file_id=attributes.depends_on_file_id,
                dependency_type=attributes.dependency_type
            )
            
            # ================================================================
            # Set ERP Module fields on file record (if model supports them)
            # ================================================================
            # Note: These fields are added by migration 20260201_0020
            if hasattr(file_record, 'erp_module_id'):
                file_record.erp_module_id = erp_module_id
            if hasattr(file_record, 'erp_module_name'):
                file_record.erp_module_name = erp_module_name
            
            self.db.add(file_record)
            self.db.flush()  # Get the ID
            
            # Log audit event
            log_audit_event(
                db=self.db,
                event_type="FILE_UPLOAD",
                entity_type="FILE",
                entity_id=file_record.id,
                user_id=uploaded_by_user.id,
                user_name=uploaded_by_user.username,
                action="CREATE",
                description=f"File uploaded: {file.filename}",
                after_state={
                    "filename": file.filename,
                    "file_size_bytes": minio_result['file_size_bytes'],
                    "project_id": str(attributes.project_id),
                    "batch_id": str(batch.id),
                    "erp_module_id": str(erp_module_id) if erp_module_id else None,
                    "erp_module_name": erp_module_name
                }
            )
            
            # Commit transaction
            self.db.commit()
            self.db.refresh(file_record)

            from services.notification_helpers import notify_file_uploaded
            notify_file_uploaded(self.db, file_record, uploaded_by_user_id=getattr(uploaded_by_user, 'username', str(uploaded_by_user.id)))

            # Build response
            response_data = await self._build_file_response(
                file_record,
                attributes,
                uploaded_by_user,
                project
            )
            
            # Trigger profiling if requested
            if auto_profile:
                # TODO: Trigger Celery task for profiling
                logger.info(f"Auto-profiling requested for file: {file_record.id}")
            
            return FileUploadResponse(
                success=True,
                message="File uploaded successfully",
                data=response_data
            )
            
        except ValueError as e:
            self.db.rollback()
            logger.error(f"Validation error: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"File upload failed: {str(e)}", exc_info=True)
            raise
    
    async def _validate_attributes(self, attributes: FileAttributesInput):
        """Validate all foreign key references"""
        # Validate wave belongs to project
        if attributes.wave_id:
            wave = self.db.query(Wave).filter(
                and_(
                    Wave.id == attributes.wave_id,
                    Wave.project_id == attributes.project_id
                )
            ).first()
            if not wave:
                raise ValueError(f"Wave not found or doesn't belong to project: {attributes.wave_id}")
        
        # Validate operating company belongs to project
        if attributes.operating_company_id:
            opco = self.db.query(OperatingCompany).filter(
                and_(
                    OperatingCompany.id == attributes.operating_company_id,
                    OperatingCompany.project_id == attributes.project_id
                )
            ).first()
            if not opco:
                raise ValueError(f"Operating company not found or doesn't belong to project")
        
        # Validate ERP hierarchy
        erp_module_id = getattr(attributes, 'erp_module_id', None)
        erp_system_id = getattr(attributes, 'erp_system_id', None)
        
        if erp_module_id and erp_system_id:
            module = self.db.query(ERPModule).filter(
                and_(
                    ERPModule.id == erp_module_id,
                    ERPModule.erp_system_id == erp_system_id
                )
            ).first()
            if not module:
                raise ValueError(f"ERP module doesn't belong to specified system")
        
        if attributes.entity_type_id and erp_module_id:
            entity = self.db.query(EntityType).filter(
                and_(
                    EntityType.id == attributes.entity_type_id,
                    EntityType.erp_module_id == erp_module_id
                )
            ).first()
            if not entity:
                raise ValueError(f"Entity type doesn't belong to specified module")
        
        # Validate Oracle endpoint is active
        if attributes.oracle_fusion_endpoint_id:
            endpoint = self.db.query(OracleFusionEndpoint).filter(
                and_(
                    OracleFusionEndpoint.id == attributes.oracle_fusion_endpoint_id,
                    OracleFusionEndpoint.is_active == True
                )
            ).first()
            if not endpoint:
                raise ValueError(f"Oracle endpoint not found or inactive")
        
        # Validate Oracle API config
        if attributes.oracle_api_config_id:
            config = self.db.query(OracleAPIConfig).filter(
                and_(
                    OracleAPIConfig.id == attributes.oracle_api_config_id,
                    OracleAPIConfig.is_active == True
                )
            ).first()
            if not config:
                raise ValueError(f"Oracle API config not found or inactive")
        
        # Validate dataset belongs to project
        if attributes.dataset_id:
            dataset = self.db.query(Dataset).filter(
                and_(
                    Dataset.id == attributes.dataset_id,
                    Dataset.project_id == attributes.project_id
                )
            ).first()
            if not dataset:
                raise ValueError(f"Dataset not found or doesn't belong to project")
        
        # Validate dependency file exists
        if attributes.depends_on_file_id:
            dep_file = self.db.query(File).filter(
                File.id == attributes.depends_on_file_id
            ).first()
            if not dep_file:
                raise ValueError(f"Dependent file not found: {attributes.depends_on_file_id}")
    
    async def _get_or_create_batch(
        self,
        project_id: UUID,
        batch_id: Optional[UUID],
        batch_name: Optional[str],
        user_id: UUID
    ) -> Batch:
        """Get existing batch or create new one"""
        if batch_id:
            batch = self.db.query(Batch).filter(Batch.id == batch_id).first()
            if not batch:
                raise ValueError(f"Batch not found: {batch_id}")
            return batch
        
        # Create new batch
        if not batch_name:
            batch_name = f"Batch_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Import BatchStatus enum
        from src.models.platform_models import BatchStatus
        
        batch = Batch(
            project_id=project_id,
            batch_name=batch_name,
            received_date=datetime.utcnow().date(),
            status=BatchStatus.RECEIVED,  # FIXED: Use RECEIVED (not RECEIVING)
            file_count=0,
            total_record_count=0,
            uploader_user_id=user_id,
            created_by=user_id
        )
        
        self.db.add(batch)
        self.db.flush()
        
        return batch
    
    async def _build_file_response(
        self,
        file_record: File,
        attributes: FileAttributesInput,
        user: User,
        project: Project
    ) -> Dict[str, Any]:
        """Build comprehensive file response"""
        # Get related entities
        wave = None
        if attributes.wave_id:
            wave = self.db.query(Wave).filter(Wave.id == attributes.wave_id).first()
        
        opco = None
        if attributes.operating_company_id:
            opco = self.db.query(OperatingCompany).filter(
                OperatingCompany.id == attributes.operating_company_id
            ).first()
        
        batch = self.db.query(Batch).filter(Batch.id == file_record.batch_id).first()
        
        # Get ERP hierarchy info
        erp_system = None
        erp_system_id = getattr(attributes, 'erp_system_id', None)
        if erp_system_id:
            erp_system = self.db.query(ERPSystem).filter(
                ERPSystem.id == erp_system_id
            ).first()
        
        erp_module = None
        erp_module_id = getattr(attributes, 'erp_module_id', None)
        # Also check if it was derived and stored on file_record
        if not erp_module_id and hasattr(file_record, 'erp_module_id'):
            erp_module_id = file_record.erp_module_id
        if erp_module_id:
            erp_module = self.db.query(ERPModule).filter(
                ERPModule.id == erp_module_id
            ).first()
        
        entity_type = None
        if attributes.entity_type_id:
            entity_type = self.db.query(EntityType).filter(
                EntityType.id == attributes.entity_type_id
            ).first()
        
        oracle_endpoint = None
        if attributes.oracle_fusion_endpoint_id:
            oracle_endpoint = self.db.query(OracleFusionEndpoint).filter(
                OracleFusionEndpoint.id == attributes.oracle_fusion_endpoint_id
            ).first()
        
        oracle_config = None
        if attributes.oracle_api_config_id:
            oracle_config = self.db.query(OracleAPIConfig).filter(
                OracleAPIConfig.id == attributes.oracle_api_config_id
            ).first()
        
        dataset = None
        if attributes.dataset_id:
            dataset = self.db.query(Dataset).filter(
                Dataset.id == attributes.dataset_id
            ).first()
        
        # Build response
        response = {
            "file": {
                "id": str(file_record.id),
                "original_filename": file_record.original_filename,
                "file_type": str(file_record.file_type.value) if hasattr(file_record.file_type, 'value') else str(file_record.file_type),
                "mime_type": file_record.mime_type,
                "file_size_bytes": file_record.file_size_bytes,
                "sha256_hash": file_record.sha256_hash,
                "row_count": file_record.row_count,
                "status": str(file_record.status.value) if hasattr(file_record.status, 'value') else str(file_record.status),
                "object_store_url": file_record.object_store_url,
                "object_store_bucket": file_record.object_store_bucket,
                "object_store_key": file_record.object_store_key
            },
            "context": {
                "project": {
                    "id": str(project.id),
                    "project_code": project.project_code,
                    "project_name": project.project_name
                },
                "wave": {
                    "id": str(wave.id),
                    "wave_name": wave.wave_name,
                    "wave_sequence": wave.wave_sequence
                } if wave else None,
                "operating_company": {
                    "id": str(opco.id),
                    "opco_code": opco.opco_code,
                    "opco_name": opco.opco_name
                } if opco else None,
                "batch": {
                    "id": str(batch.id),
                    "batch_name": batch.batch_name
                } if batch else None,
                "erp_system": {
                    "id": str(erp_system.id),
                    "system_code": erp_system.system_code,
                    "system_name": erp_system.system_name,
                    "vendor": erp_system.vendor
                } if erp_system else None,
                "erp_module": {
                    "id": str(erp_module.id),
                    "module_code": erp_module.module_code,
                    "module_name": erp_module.module_name,
                    "functional_area": erp_module.functional_area
                } if erp_module else None,
                "entity_type": {
                    "id": str(entity_type.id),
                    "entity_code": entity_type.entity_code,
                    "entity_name": entity_type.entity_name,
                    "domain": entity_type.domain,
                    "category": entity_type.category
                } if entity_type else None,
                "oracle_endpoint": {
                    "id": str(oracle_endpoint.id),
                    "endpoint_code": oracle_endpoint.endpoint_code,
                    "endpoint_name": oracle_endpoint.endpoint_name,
                    "protocol": oracle_endpoint.protocol,
                    "load_sequence": oracle_endpoint.load_sequence
                } if oracle_endpoint else None,
                "oracle_api_config": {
                    "id": str(oracle_config.id),
                    "config_name": oracle_config.config_name,
                    "environment": oracle_config.environment,
                    "instance_url": oracle_config.instance_url,
                    "oracle_cloud_version": oracle_config.oracle_cloud_version
                } if oracle_config else None,
                "dataset": {
                    "id": str(dataset.id),
                    "dataset_code": dataset.dataset_code,
                    "dataset_name": dataset.dataset_name
                } if dataset else None,
                "load_config": {
                    "intended_load_method": attributes.intended_load_method,
                    "target_environment": attributes.target_environment,
                    "expected_record_count": attributes.expected_record_count,
                    "data_quality_threshold": attributes.data_quality_threshold
                } if any([
                    attributes.intended_load_method,
                    attributes.target_environment,
                    attributes.expected_record_count,
                    attributes.data_quality_threshold
                ]) else None,
                "intent": {
                    "upload_purpose": attributes.upload_purpose,
                    "business_priority": attributes.business_priority,
                    "required_by_date": attributes.required_by_date.isoformat() if attributes.required_by_date else None
                } if any([
                    attributes.upload_purpose,
                    attributes.business_priority,
                    attributes.required_by_date
                ]) else None
            },
            "uploaded_by": {
                "id": str(user.id),
                "username": user.username,
                "full_name": user.full_name,
                "email": user.email
            },
            "uploaded_at": file_record.created_at.isoformat() if file_record.created_at else None,
            "next_actions": {
                "can_profile": True,
                "can_validate": False,
                "can_load": False,
                "required_dependencies": []
            }
        }
        
        return response
    
    async def get_file_details(
        self,
        file_id: UUID,
        user: User
    ) -> Optional[FileDetailResponse]:
        """Get detailed file information"""
        file_record = self.db.query(File).filter(File.id == file_id).first()
        if not file_record:
            return None
        
        # Build detailed response
        # TODO: Implement full detail response with all relationships
        return file_record
    
    async def list_files(
        self,
        user: User,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        batch_id: Optional[UUID] = None,
        status: Optional[str] = None,
        erp_module_id: Optional[UUID] = None,  # NEW: Filter by ERP module
        page: int = 1,
        page_size: int = 50
    ) -> FileListResponse:
        """List files with filtering and pagination"""
        # Build query
        query = self.db.query(File)
        
        # Apply filters
        if project_id:
            query = query.join(Batch).filter(Batch.project_id == project_id)
        if wave_id:
            query = query.join(Batch).filter(Batch.wave_id == wave_id)
        if batch_id:
            query = query.filter(File.batch_id == batch_id)
        if status:
            query = query.filter(File.status == status)
        
        # NEW: Filter by ERP module
        if erp_module_id and hasattr(File, 'erp_module_id'):
            query = query.filter(File.erp_module_id == erp_module_id)
        
        # Get total count
        total_count = query.count()
        
        # Apply pagination
        offset = (page - 1) * page_size
        files = query.offset(offset).limit(page_size).all()
        
        # Build response
        total_pages = math.ceil(total_count / page_size)
        
        return FileListResponse(
            success=True,
            data={
                "files": [self._file_to_summary(f) for f in files],
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_records": total_count,
                    "total_pages": total_pages,
                    "has_next": page < total_pages,
                    "has_previous": page > 1
                },
                "summary": {
                    "total_files": total_count,
                    "total_size_bytes": sum(f.file_size_bytes for f in files),
                    "by_status": {}  # TODO: Implement status counts
                }
            }
        )
    
    def _file_to_summary(self, file: File) -> Dict[str, Any]:
        """Convert file record to summary"""
        summary = {
            "file_id": str(file.id),
            "original_filename": file.original_filename,
            "file_type": str(file.file_type.value) if hasattr(file.file_type, 'value') else str(file.file_type),
            "file_size_bytes": file.file_size_bytes,
            "status": str(file.status.value) if hasattr(file.status, 'value') else str(file.status),
            "row_count": file.row_count,
            "uploaded_at": file.created_at.isoformat() if file.created_at else None
        }
        
        # Add ERP module info if available
        if hasattr(file, 'erp_module_id') and file.erp_module_id:
            summary["erp_module_id"] = str(file.erp_module_id)
        if hasattr(file, 'erp_module_name') and file.erp_module_name:
            summary["erp_module_name"] = file.erp_module_name
        
        return summary
    
    async def update_file_attributes(
        self,
        file_id: UUID,
        attributes: FileAttributesInput,
        updated_by_user: User
    ) -> Optional[FileUploadResponse]:
        """Update file attributes"""
        file_record = self.db.query(File).filter(File.id == file_id).first()
        if not file_record:
            return None
        
        try:
            # Update ERP module if provided
            erp_module_id = getattr(attributes, 'erp_module_id', None)
            erp_module_name = None
            
            if erp_module_id:
                erp_module = self.db.query(ERPModule).filter(
                    ERPModule.id == erp_module_id
                ).first()
                if erp_module:
                    erp_module_name = erp_module.module_name
                    if hasattr(file_record, 'erp_module_id'):
                        file_record.erp_module_id = erp_module_id
                    if hasattr(file_record, 'erp_module_name'):
                        file_record.erp_module_name = erp_module_name
            
            # Update other attributes as needed
            if attributes.entity_type_id:
                file_record.target_entity_type_id = attributes.entity_type_id
            if attributes.dataset_id:
                file_record.dataset_id = attributes.dataset_id
            if attributes.oracle_fusion_endpoint_id:
                file_record.oracle_fusion_endpoint_id = attributes.oracle_fusion_endpoint_id
            if attributes.oracle_api_config_id:
                file_record.oracle_api_config_id = attributes.oracle_api_config_id
            if attributes.intended_load_method:
                file_record.intended_load_method = attributes.intended_load_method
            if attributes.target_environment:
                file_record.target_environment = attributes.target_environment
            if attributes.expected_record_count:
                file_record.expected_record_count = attributes.expected_record_count
            if attributes.data_quality_threshold:
                file_record.data_quality_threshold = attributes.data_quality_threshold
            if attributes.upload_purpose:
                file_record.upload_purpose = attributes.upload_purpose
            if attributes.business_priority:
                file_record.business_priority = attributes.business_priority
            if attributes.required_by_date:
                file_record.required_by_date = attributes.required_by_date
            
            self.db.commit()
            self.db.refresh(file_record)
            
            # Log audit
            log_audit_event(
                db=self.db,
                event_type="FILE_UPDATE",
                entity_type="FILE",
                entity_id=file_id,
                user_id=updated_by_user.id,
                user_name=updated_by_user.username,
                action="UPDATE",
                description=f"File attributes updated: {file_record.original_filename}",
                after_state={
                    "erp_module_id": str(erp_module_id) if erp_module_id else None,
                    "erp_module_name": erp_module_name
                }
            )
            
            return FileUploadResponse(
                success=True,
                message="File attributes updated successfully",
                data={"file_id": str(file_id)}
            )
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update file attributes: {str(e)}", exc_info=True)
            raise
    
    async def delete_file(
        self,
        file_id: UUID,
        user: User
    ) -> bool:
        """Delete file from storage and database"""
        file_record = self.db.query(File).filter(File.id == file_id).first()
        if not file_record:
            return False
        
        try:
            # Delete from MinIO
            minio_service.delete_file(file_record.object_store_key)
            
            # Delete from database
            self.db.delete(file_record)
            self.db.commit()
            
            # Log audit
            log_audit_event(
                db=self.db,
                event_type="FILE_DELETE",
                entity_type="FILE",
                entity_id=file_id,
                user_id=user.id,
                user_name=user.username,
                action="DELETE",
                description=f"File deleted: {file_record.original_filename}"
            )
            
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to delete file: {str(e)}", exc_info=True)
            raise
    
    async def get_download_url(
        self,
        file_id: UUID,
        user: User
    ) -> Optional[str]:
        """Get pre-signed download URL"""
        file_record = self.db.query(File).filter(File.id == file_id).first()
        if not file_record:
            return None
        
        return minio_service.get_presigned_download_url(
            object_key=file_record.object_store_key,
            expires_in_seconds=3600
        )
