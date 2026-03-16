"""
Load Method Service
Business logic for managing load methods and executing data loads.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from src.models.organization_models import EntityType
from src.models.dataset_models import DatasetVersion, Dataset
from schemas.load_method import (
    ConfigureLoadRequest,
    UpdateLoadMethodConfigRequest,
    LoadMethodInfo,
    ExecuteLoadRequest
)


class LoadMethodService:
    """Service for managing load methods and data load execution."""
    
    @staticmethod
    def get_entity_type_load_methods(
        db: Session,
        entity_type_id: str
    ) -> Dict[str, Any]:
        """
        Get all supported load methods for an entity type.
        
        Args:
            db: Database session
            entity_type_id: Entity type ID
            
        Returns:
            Dictionary with load method information
        """
        entity_type = db.query(EntityType).filter(EntityType.id == entity_type_id).first()
        if not entity_type:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Entity type with ID '{entity_type_id}' not found"
            )
        
        # Build methods list
        methods = []
        supported_methods = entity_type.supported_load_methods or []
        configs = entity_type.load_method_configs or {}
        
        for method in supported_methods:
            methods.append({
                "method": method,
                "is_default": method == entity_type.default_load_method,
                "config": configs.get(method, {})
            })
        
        return {
            "entity_type_id": entity_type.id,
            "entity_code": entity_type.entity_code,
            "entity_name": entity_type.entity_name,
            "default_load_method": entity_type.default_load_method,
            "supported_load_methods": supported_methods,
            "load_method_configs": configs,
            "methods": methods
        }
    
    @staticmethod
    def update_entity_type_load_config(
        db: Session,
        entity_type_id: str,
        update: UpdateLoadMethodConfigRequest,
        user_id: str
    ) -> EntityType:
        """
        Update load method configuration for an entity type.
        
        Args:
            db: Database session
            entity_type_id: Entity type ID
            update: Update data
            user_id: User making the update
            
        Returns:
            Updated entity type
        """
        entity_type = db.query(EntityType).filter(EntityType.id == entity_type_id).first()
        if not entity_type:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Entity type with ID '{entity_type_id}' not found"
            )
        
        # Update fields
        if update.default_load_method is not None:
            # Validate it's in supported methods
            supported = update.supported_load_methods or entity_type.supported_load_methods or []
            if update.default_load_method and update.default_load_method not in supported:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Default load method '{update.default_load_method}' must be in supported methods"
                )
            entity_type.default_load_method = update.default_load_method
        
        if update.supported_load_methods is not None:
            entity_type.supported_load_methods = update.supported_load_methods
        
        if update.load_method_configs is not None:
            entity_type.load_method_configs = update.load_method_configs
        
        entity_type.updated_by = user_id
        
        db.commit()
        db.refresh(entity_type)
        
        return entity_type
    
    @staticmethod
    def configure_version_load(
        db: Session,
        version_id: str,
        config: ConfigureLoadRequest,
        user_id: str
    ) -> DatasetVersion:
        """
        Configure load method for a dataset version.
        
        Args:
            db: Database session
            version_id: Dataset version ID
            config: Load configuration
            user_id: User configuring the load
            
        Returns:
            Updated dataset version
        """
        version = db.query(DatasetVersion).filter(DatasetVersion.id == version_id).first()
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset version with ID '{version_id}' not found"
            )
        
        # Cannot configure locked or archived versions
        if version.status in ['LOCKED', 'ARCHIVED']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot configure load for {version.status} version"
            )
        
        # Get entity type to validate load method
        dataset = version.dataset
        if dataset and dataset.entity_type_id:
            entity_type = db.query(EntityType).filter(
                EntityType.id == dataset.entity_type_id
            ).first()
            
            if entity_type:
                supported_methods = entity_type.supported_load_methods or []
                if config.load_method not in supported_methods:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Load method '{config.load_method}' not supported for entity type '{entity_type.entity_code}'. "
                               f"Supported methods: {', '.join(supported_methods)}"
                    )
        
        # Build load config
        load_config = config.load_config or {}
        
        # Add method-specific fields
        if config.template_name:
            load_config['template_name'] = config.template_name
        if config.import_process:
            load_config['import_process'] = config.import_process
        if config.batch_size:
            load_config['batch_size'] = config.batch_size
        if config.endpoint:
            load_config['endpoint'] = config.endpoint
        if config.method:
            load_config['http_method'] = config.method
        if config.business_object:
            load_config['business_object'] = config.business_object
        if config.notification_email:
            load_config['notification_email'] = config.notification_email
        if config.auto_submit is not None:
            load_config['auto_submit'] = config.auto_submit
        
        # Update version
        version.load_method = config.load_method
        version.load_config = load_config
        version.updated_by = user_id
        
        db.commit()
        db.refresh(version)
        
        return version
    
    @staticmethod
    def generate_fbdi_file(
        db: Session,
        version_id: str,
        include_validation: bool = True,
        compress: bool = True,
        file_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate FBDI file for a dataset version.
        
        Args:
            db: Database session
            version_id: Dataset version ID
            include_validation: Include validation sheet
            compress: Create ZIP file
            file_name: Custom file name
            
        Returns:
            Dictionary with file information
        """
        version = db.query(DatasetVersion).filter(DatasetVersion.id == version_id).first()
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset version with ID '{version_id}' not found"
            )
        
        # Validate load method is FBDI
        if version.load_method != 'FBDI':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Version load method must be FBDI, got '{version.load_method}'"
            )
        
        # Get load config
        load_config = version.load_config or {}
        template_name = load_config.get('template_name')
        
        if not template_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="FBDI template name not configured"
            )
        
        # Generate file path
        dataset_code = version.dataset.dataset_code if version.dataset else 'unknown'
        generated_file_name = file_name or f"{dataset_code}_v{version.version_number}.xlsx"
        if compress:
            generated_file_name = generated_file_name.replace('.xlsx', '.zip')
        
        file_path = f"/uploads/fbdi/{datetime.now().strftime('%Y/%m')}/{generated_file_name}"
        
        # TODO: Actual file generation logic would go here
        # This would involve:
        # 1. Reading data from the version
        # 2. Loading FBDI template
        # 3. Populating template with data
        # 4. Adding validation sheet if requested
        # 5. Compressing if requested
        # 6. Saving to object storage
        
        # Update version with file path
        version.load_file_path = file_path
        db.commit()
        
        return {
            "version_id": version_id,
            "file_path": file_path,
            "file_name": generated_file_name,
            "file_size_bytes": 0,  # Would be actual size
            "record_count": version.record_count,
            "generated_at": datetime.now(timezone.utc),
            "download_url": f"/api/v1/dataset-versions/{version_id}/download"
        }
    
    @staticmethod
    def execute_load(
        db: Session,
        version_id: str,
        execute_request: ExecuteLoadRequest,
        user_id: str
    ) -> Dict[str, Any]:
        """
        Execute data load for a dataset version.
        
        Args:
            db: Database session
            version_id: Dataset version ID
            execute_request: Execution parameters
            user_id: User executing the load
            
        Returns:
            Dictionary with execution information
        """
        version = db.query(DatasetVersion).filter(DatasetVersion.id == version_id).first()
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset version with ID '{version_id}' not found"
            )
        
        # Validate version is ready
        if version.status != 'READY':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Version must be READY to execute load, current status: {version.status}"
            )
        
        # Validate load is configured
        if not version.load_method:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Load method not configured for this version"
            )
        
        # Generate load file if not exists (for FBDI/HDL)
        if version.load_method in ['FBDI', 'HDL'] and not version.load_file_path:
            if version.load_method == 'FBDI':
                file_info = LoadMethodService.generate_fbdi_file(db, version_id)
                version.load_file_path = file_info['file_path']
        
        # Update version with execution tracking
        version.load_status = 'PENDING'
        version.load_started_at = datetime.now(timezone.utc)
        
        # Generate job ID (in real implementation, this would come from ERP)
        import uuid
        version.load_job_id = f"LOAD_{uuid.uuid4().hex[:12].upper()}"
        
        version.updated_by = user_id
        db.commit()
        db.refresh(version)
        
        # TODO: Actual load execution would happen here
        # This would involve:
        # 1. For FBDI: Upload file to ERP and submit import process
        # 2. For REST API: Make API calls with data
        # 3. For HDL: Upload HDL file and submit process
        # 4. Monitor job status
        # 5. Update load_status, load_records_processed, etc.
        
        message = f"Load initiated successfully"
        if execute_request.validate_only:
            message = "Validation started"
        
        return {
            "version_id": version_id,
            "load_job_id": version.load_job_id,
            "load_status": version.load_status,
            "load_file_path": version.load_file_path,
            "load_started_at": version.load_started_at,
            "message": message
        }
    
    @staticmethod
    def get_load_status(
        db: Session,
        version_id: str
    ) -> Dict[str, Any]:
        """
        Get load execution status for a dataset version.
        
        Args:
            db: Database session
            version_id: Dataset version ID
            
        Returns:
            Dictionary with load status
        """
        version = db.query(DatasetVersion).filter(DatasetVersion.id == version_id).first()
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset version with ID '{version_id}' not found"
            )
        
        # Calculate duration
        duration_seconds = None
        if version.load_started_at:
            end_time = version.load_completed_at or datetime.now(timezone.utc)
            duration_seconds = (end_time - version.load_started_at).total_seconds()
        
        return {
            "version_id": version_id,
            "version_number": version.version_number,
            "dataset_code": version.dataset.dataset_code if version.dataset else None,
            "load_method": version.load_method,
            "load_status": version.load_status,
            "load_job_id": version.load_job_id,
            "load_file_path": version.load_file_path,
            "load_started_at": version.load_started_at,
            "load_completed_at": version.load_completed_at,
            "load_error_message": version.load_error_message,
            "load_records_processed": version.load_records_processed,
            "load_records_success": version.load_records_success,
            "load_records_failed": version.load_records_failed,
            "duration_seconds": duration_seconds
        }
