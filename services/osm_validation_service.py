"""
DataForge AI - OSM Validation Service (PRODUCTION)
Database operations for osm_validation_results table

Stage 2: Real implementation with SQLAlchemy ORM
"""
from typing import Optional, List, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.models.osm_validation_models import OSMValidationResults
from src.core.logging import get_logger

logger = get_logger(__name__)


class OSMValidationService:
    """
    Service for managing OSM validation results.
    
    Provides database operations for the osm_validation_results table:
    - Query by execution ID (Celery task ID)
    - Query by file ID (single or multiple results)
    - Create new result records
    - Update existing result records
    """
    
    def __init__(self, db: Session):
        """
        Initialize OSM validation service.
        
        Args:
            db: SQLAlchemy database session (from get_platform_db)
        """
        self.db = db
        logger.debug("OSMValidationService initialized")
    
    async def get_by_execution_id(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """
        Get OSM validation result by Celery execution ID.
        
        Args:
            execution_id: Celery task ID
            
        Returns:
            OSM validation result dict or None if not found
        """
        try:
            result = self.db.query(OSMValidationResults).filter(
                OSMValidationResults.execution_id == execution_id
            ).first()
            
            if not result:
                logger.debug(
                    f"No OSM validation result found for execution_id: {execution_id}",
                    extra={'extra_fields': {'execution_id': execution_id}}
                )
                return None
            
            logger.debug(
                f"Found OSM validation result: {execution_id}",
                extra={'extra_fields': {
                    'execution_id': execution_id,
                    'status': result.status
                }}
            )
            
            return result.to_dict()
            
        except Exception as e:
            logger.error(
                f"Error getting OSM validation result by execution_id: {e}",
                extra={'extra_fields': {'execution_id': execution_id}},
                exc_info=True
            )
            raise
    
    async def get_latest_by_file_id(self, file_id: UUID) -> Optional[Dict[str, Any]]:
        """
        Get most recent OSM validation result for a file.
        
        Args:
            file_id: File UUID
            
        Returns:
            Latest OSM validation result dict or None if not found
        """
        try:
            result = self.db.query(OSMValidationResults).filter(
                OSMValidationResults.file_id == file_id
            ).order_by(
                desc(OSMValidationResults.created_at)
            ).first()
            
            if not result:
                logger.debug(
                    f"No OSM validation results found for file_id: {file_id}",
                    extra={'extra_fields': {'file_id': str(file_id)}}
                )
                return None
            
            logger.debug(
                f"Found latest OSM validation result for file: {file_id}",
                extra={'extra_fields': {
                    'file_id': str(file_id),
                    'execution_id': result.execution_id,
                    'status': result.status
                }}
            )
            
            return result.to_dict()
            
        except Exception as e:
            logger.error(
                f"Error getting latest OSM validation result: {e}",
                extra={'extra_fields': {'file_id': str(file_id)}},
                exc_info=True
            )
            raise
    
    async def get_all_by_file_id(self, file_id: UUID) -> List[Dict[str, Any]]:
        """
        Get all OSM validation results for a file.
        
        Args:
            file_id: File UUID
            
        Returns:
            List of OSM validation result dicts (ordered by created_at DESC)
        """
        try:
            results = self.db.query(OSMValidationResults).filter(
                OSMValidationResults.file_id == file_id
            ).order_by(
                desc(OSMValidationResults.created_at)
            ).all()
            
            logger.debug(
                f"Found {len(results)} OSM validation results for file: {file_id}",
                extra={'extra_fields': {
                    'file_id': str(file_id),
                    'count': len(results)
                }}
            )
            
            return [result.to_dict() for result in results]
            
        except Exception as e:
            logger.error(
                f"Error getting all OSM validation results: {e}",
                extra={'extra_fields': {'file_id': str(file_id)}},
                exc_info=True
            )
            raise
    
    async def create_result(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create new OSM validation result record.
        
        Args:
            data: Result data to insert (must include execution_id, file_id, status)
            
        Returns:
            Created result dict
            
        Raises:
            ValueError: If required fields missing
            Exception: If database operation fails
        """
        try:
            # Validate required fields - CORRECTED: 'execution_status' not 'status'
            required_fields = ['execution_id', 'file_id', 'execution_status']
            missing_fields = [field for field in required_fields if field not in data]
            if missing_fields:
                raise ValueError(f"Missing required fields: {missing_fields}")
            
            # Create new result
            result = OSMValidationResults(**data)
            self.db.add(result)
            self.db.commit()
            self.db.refresh(result)
            
            logger.info(
                f"✅ Created OSM validation result: {result.execution_id}",
                extra={'extra_fields': {
                    'execution_id': result.execution_id,
                    'file_id': str(result.file_id),
                    'status': result.execution_status  # CORRECTED: use execution_status
                }}
            )

            if result.execution_status in ("completed", "failed"):
                from services.notification_helpers import notify_task_completed, notify_task_failed
                if result.execution_status == "completed":
                    notify_task_completed(
                        self.db, task_type="osm_validation",
                        task_id=result.execution_id,
                        result_summary=f"Validation finished for file {result.file_id}",
                        user_id=str(getattr(result, 'created_by', 'system')),
                        file_id=str(result.file_id),
                    )
                else:
                    notify_task_failed(
                        self.db, task_type="osm_validation",
                        task_id=result.execution_id,
                        error_message=str(getattr(result, 'error_message', 'Unknown error')),
                        user_id=str(getattr(result, 'created_by', 'system')),
                        file_id=str(result.file_id),
                    )

            return result.to_dict()
            
        except ValueError as e:
            logger.error(f"Validation error creating OSM validation result: {e}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(
                f"❌ Error creating OSM validation result: {e}",
                extra={'extra_fields': {'data_keys': list(data.keys())}},
                exc_info=True
            )
            raise
    
    async def update_result(
        self,
        execution_id: str,
        data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Update OSM validation result by execution ID.
        
        Args:
            execution_id: Celery task ID
            data: Data to update (partial update supported)
            
        Returns:
            Updated result dict or None if not found
        """
        try:
            # Find existing result
            result = self.db.query(OSMValidationResults).filter(
                OSMValidationResults.execution_id == execution_id
            ).first()
            
            if not result:
                logger.warning(
                    f"OSM validation result not found for update: {execution_id}",
                    extra={'extra_fields': {'execution_id': execution_id}}
                )
                return None
            
            # Update fields
            for key, value in data.items():
                if hasattr(result, key):
                    setattr(result, key, value)
            
            self.db.commit()
            self.db.refresh(result)
            
            logger.info(
                f"✅ Updated OSM validation result: {execution_id}",
                extra={'extra_fields': {
                    'execution_id': execution_id,
                    'updated_fields': list(data.keys()),
                    'status': result.status
                }}
            )

            if data.get('execution_status') in ("completed", "failed"):
                from services.notification_helpers import notify_task_completed, notify_task_failed
                if data['execution_status'] == "completed":
                    notify_task_completed(
                        self.db, task_type="osm_validation",
                        task_id=execution_id,
                        result_summary=f"Validation finished for file {getattr(result, 'file_id', 'unknown')}",
                        user_id=str(getattr(result, 'created_by', 'system')),
                        file_id=str(getattr(result, 'file_id', '')),
                    )
                else:
                    notify_task_failed(
                        self.db, task_type="osm_validation",
                        task_id=execution_id,
                        error_message=str(data.get('error_message', 'Unknown error')),
                        user_id=str(getattr(result, 'created_by', 'system')),
                        file_id=str(getattr(result, 'file_id', '')),
                    )

            return result.to_dict()
            
        except Exception as e:
            self.db.rollback()
            logger.error(
                f"❌ Error updating OSM validation result: {e}",
                extra={'extra_fields': {
                    'execution_id': execution_id,
                    'data_keys': list(data.keys())
                }},
                exc_info=True
            )
            raise
    
    async def delete_result(self, execution_id: str) -> bool:
        """
        Delete OSM validation result by execution ID.
        
        Args:
            execution_id: Celery task ID
            
        Returns:
            True if deleted, False if not found
        """
        try:
            result = self.db.query(OSMValidationResults).filter(
                OSMValidationResults.execution_id == execution_id
            ).first()
            
            if not result:
                logger.warning(
                    f"OSM validation result not found for deletion: {execution_id}",
                    extra={'extra_fields': {'execution_id': execution_id}}
                )
                return False
            
            self.db.delete(result)
            self.db.commit()
            
            logger.info(
                f"✅ Deleted OSM validation result: {execution_id}",
                extra={'extra_fields': {'execution_id': execution_id}}
            )
            
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(
                f"❌ Error deleting OSM validation result: {e}",
                extra={'extra_fields': {'execution_id': execution_id}},
                exc_info=True
            )
            raise


__all__ = ['OSMValidationService']
