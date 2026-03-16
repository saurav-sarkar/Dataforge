"""
DataForge AI - Data Cleaning Service
Service layer for managing data cleaning operations

🔧 FIX (2026-01-21): Corrected FileCatalog import and attribute usage
   - CHANGED: from src.models.file_catalog → from src.models.file_model
   - CHANGED: FileCatalog.id → FileCatalog.file_id
   - CHANGED: file_record.id → file_record.file_id
"""
from uuid import UUID
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, Depends
import logging

# ✅ FIXED: Correct import path (was: from src.models.file_catalog)
from src.models.file_model import FileCatalog
from src.core.database import get_platform_db
from src.workers.data_cleaning_tasks import clean_file_task
from services.minio_service import MinIOService

logger = logging.getLogger(__name__)


class DataCleaningService:
    """Service for managing data cleaning operations"""
    
    def __init__(
        self, 
        db: AsyncSession = Depends(get_platform_db),
        minio_service: MinIOService = Depends()
    ):
        self.db = db
        self.minio_service = minio_service
    
    async def start_cleaning(
        self, 
        file_id: UUID, 
        user_id: UUID,
        rules_to_apply: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Start data cleaning process for a file
        
        Args:
            file_id: UUID of file to clean
            user_id: UUID of user requesting cleaning
            rules_to_apply: Optional list of rule IDs to apply
            
        Returns:
            Dict with task_id and status
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is not ready for cleaning
        """
        logger.info(f"🧹 Starting cleaning service for file {file_id}")
        
        # 1. Verify file exists
        # ✅ FIXED: Use file_id attribute (was: FileCatalog.id)
        result = await self.db.execute(
            select(FileCatalog).where(FileCatalog.file_id == file_id)
        )
        file_record = result.scalar_one_or_none()
        
        if not file_record:
            raise FileNotFoundError(f"File {file_id} not found")
        
        # 2. Check if file is ready for cleaning
        # Note: Using file_path instead of storage_path to match FileCatalog model
        if not file_record.file_path:
            raise ValueError("File has not been uploaded to storage yet")
        
        # 3. Check if cleaning is already in progress
        if file_record.cleaning_status == "processing":
            raise ValueError("Cleaning is already in progress for this file")
        
        # 4. Update status to queued
        file_record.cleaning_status = "queued"
        await self.db.commit()
        await self.db.refresh(file_record)
        
        # 5. Dispatch Celery task
        logger.info(f"📤 Dispatching Celery task for file {file_id}")
        task = clean_file_task.delay(
            str(file_id),
            str(user_id),
            rules_to_apply or []
        )
        
        logger.info(f"✅ Celery task dispatched: {task.id}")
        
        return {
            "task_id": task.id,
            "file_id": str(file_id),
            "status": "queued",
            "message": "Data cleaning task queued successfully",
            "estimated_duration": 60  # seconds
        }
    
    async def get_cleaning_status(self, file_id: UUID) -> Optional[Dict]:
        """
        Get status of cleaning for a file
        
        Args:
            file_id: UUID of file
            
        Returns:
            Dict with status information or None if not found
        """
        # ✅ FIXED: Use file_id attribute (was: FileCatalog.id)
        result = await self.db.execute(
            select(FileCatalog).where(FileCatalog.file_id == file_id)
        )
        file_record = result.scalar_one_or_none()
        
        if not file_record:
            return None
        
        # ✅ FIXED: Use file_id attribute (was: file_record.id)
        return {
            "file_id": str(file_record.file_id),
            "filename": file_record.original_filename,
            "cleaning_status": file_record.cleaning_status,
            "quality_score": float(file_record.quality_score) if file_record.quality_score else None,
            "started_at": file_record.cleaning_started_at.isoformat() if file_record.cleaning_started_at else None,
            "completed_at": file_record.cleaning_completed_at.isoformat() if file_record.cleaning_completed_at else None,
            "duration_seconds": file_record.cleaning_duration_seconds,
            "records_processed": file_record.cleaning_records_processed,
            "records_modified": file_record.cleaning_records_modified,
            "error_message": file_record.cleaning_error_message
        }
    
    async def get_cleaned_file(self, file_id: UUID) -> Dict[str, Any]:
        """
        Get cleaned file for download
        
        Args:
            file_id: UUID of file
            
        Returns:
            Dict with file data and metadata
            
        Raises:
            FileNotFoundError: If file or cleaned version doesn't exist
            ValueError: If cleaning hasn't completed yet
        """
        # 1. Get file record
        # ✅ FIXED: Use file_id attribute (was: FileCatalog.id)
        result = await self.db.execute(
            select(FileCatalog).where(FileCatalog.file_id == file_id)
        )
        file_record = result.scalar_one_or_none()
        
        if not file_record:
            raise FileNotFoundError(f"File {file_id} not found")
        
        # 2. Check cleaning status
        if file_record.cleaning_status != "completed":
            raise ValueError(
                f"File cleaning not completed. Current status: {file_record.cleaning_status or 'not started'}"
            )
        
        # 3. Get cleaned file path
        # Note: Using convention for cleaned file path
        cleaned_file_path = f"cleaned/{file_id}_cleaned.csv"
        
        # 4. Download from MinIO
        logger.info(f"📥 Downloading cleaned file from MinIO: {cleaned_file_path}")
        
        try:
            file_content = self.minio_service.download_file(cleaned_file_path)
            
            if not file_content:
                raise FileNotFoundError("Cleaned file not found in storage")
            
            return {
                "filename": file_record.original_filename.replace(
                    f'.{file_record.file_extension}',
                    f'_cleaned.{file_record.file_extension}'
                ) if file_record.file_extension else f"{file_record.original_filename}_cleaned",
                "content": file_content,
                "content_type": file_record.mime_type or "text/csv",
                "size_bytes": len(file_content)
            }
            
        except Exception as e:
            logger.error(f"Failed to download cleaned file: {str(e)}")
            raise FileNotFoundError(f"Failed to retrieve cleaned file: {str(e)}")
