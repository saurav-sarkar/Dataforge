"""
DataForge AI - MinIO Service
Handles all file storage operations with existing MinIO setup

UPDATED: Added async methods for Phase 2 MinIO status endpoint
🔧 NEW (2026-01-20): Added download_file() and upload_bytes() for cleaning workflow
"""
import os
import hashlib
import time
from datetime import datetime, timedelta
from typing import Optional, BinaryIO, Dict, Any, Tuple
from io import BytesIO

from minio import Minio
from minio.error import S3Error
from fastapi import UploadFile
from urllib3.exceptions import MaxRetryError

from src.core.logging import get_logger

logger = get_logger(__name__)


class MinIOService:
    """Service for MinIO file storage operations"""
    
    def __init__(self):
        """Initialize MinIO service with lazy connection"""
        # Get configuration from environment (already set in your .env)
        # These match your docker-compose.yml and .env settings
        self.endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000")
        self.access_key = os.getenv("MINIO_ACCESS_KEY", "minioadmin")  # ← Fixed: was MINIO_ROOT_USER
        self.secret_key = os.getenv("MINIO_SECRET_KEY", "minioadmin")  # ← Fixed: was MINIO_ROOT_PASSWORD
        self.bucket_name = os.getenv("MINIO_BUCKET", "dataforge-files")
        self.secure = os.getenv("MINIO_SECURE", "false").lower() == "true"
        
        # Lazy initialization - don't connect immediately
        self._client: Optional[Minio] = None
        self._initialized = False
        
        logger.info(
            f"MinIO service configured: endpoint={self.endpoint}, bucket={self.bucket_name}",
            extra={'extra_fields': {
                'endpoint': self.endpoint,
                'bucket': self.bucket_name,
                'secure': self.secure
            }}
        )
    
    @property
    def client(self) -> Minio:
        """Lazy initialization of MinIO client with retry logic"""
        if self._client is None:
            logger.info(
                f"Initializing MinIO client: endpoint={self.endpoint}, bucket={self.bucket_name}",
                extra={'extra_fields': {
                    'endpoint': self.endpoint,
                    'bucket': self.bucket_name
                }}
            )
            
            self._client = Minio(
                self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.secure
            )
            
            # Ensure bucket exists with retry logic
            if not self._initialized:
                self._ensure_bucket_exists()
                self._initialized = True
        
        return self._client
    
    def _ensure_bucket_exists(self, max_retries: int = 5, retry_delay: int = 2):
        """
        Ensure bucket exists with retry logic for MinIO initialization timing.
        
        Args:
            max_retries: Maximum number of retry attempts (default: 5)
            retry_delay: Seconds to wait between retries (default: 2)
        """
        for attempt in range(1, max_retries + 1):
            try:
                # Check if bucket exists
                if not self._client.bucket_exists(self.bucket_name):
                    logger.info(
                        f"Creating MinIO bucket: {self.bucket_name}",
                        extra={'extra_fields': {
                            'bucket': self.bucket_name,
                            'attempt': attempt
                        }}
                    )
                    self._client.make_bucket(self.bucket_name)
                    logger.info(
                        f"✅ Created MinIO bucket: {self.bucket_name}",
                        extra={'extra_fields': {'bucket': self.bucket_name}}
                    )
                else:
                    logger.info(
                        f"✅ MinIO bucket exists: {self.bucket_name}",
                        extra={'extra_fields': {'bucket': self.bucket_name}}
                    )
                
                # Success - break retry loop
                return
                
            except S3Error as e:
                if e.code == "SignatureDoesNotMatch":
                    if attempt < max_retries:
                        logger.warning(
                            f"⏳ MinIO authentication not ready (attempt {attempt}/{max_retries}), "
                            f"retrying in {retry_delay}s...",
                            extra={'extra_fields': {
                                'attempt': attempt,
                                'max_retries': max_retries,
                                'error_code': e.code
                            }}
                        )
                        time.sleep(retry_delay)
                        continue
                    else:
                        logger.error(
                            f"❌ MinIO authentication failed after {max_retries} attempts",
                            extra={'extra_fields': {
                                'error_code': e.code,
                                'error_message': str(e),
                                'bucket': self.bucket_name
                            }}
                        )
                        raise
                else:
                    logger.error(
                        f"❌ Error checking/creating bucket: {e}",
                        extra={'extra_fields': {
                            'error_code': e.code,
                            'error_message': str(e),
                            'bucket': self.bucket_name
                        }}
                    )
                    raise
            
            except MaxRetryError as e:
                if attempt < max_retries:
                    logger.warning(
                        f"⏳ MinIO not responding (attempt {attempt}/{max_retries}), "
                        f"retrying in {retry_delay}s...",
                        extra={'extra_fields': {
                            'attempt': attempt,
                            'max_retries': max_retries
                        }}
                    )
                    time.sleep(retry_delay)
                    continue
                else:
                    logger.error(
                        f"❌ MinIO connection failed after {max_retries} attempts",
                        extra={'extra_fields': {
                            'error': str(e),
                            'endpoint': self.endpoint
                        }}
                    )
                    raise
            
            except Exception as e:
                logger.error(
                    f"❌ Unexpected error during bucket initialization: {str(e)}",
                    extra={'extra_fields': {
                        'error_type': type(e).__name__,
                        'error': str(e)
                    }}
                )
                raise
    
    def _generate_object_key(
        self,
        project_code: str,
        original_filename: str,
        timestamp: Optional[datetime] = None
    ) -> str:
        """
        Generate MinIO object key with timestamp.
        
        Format: {project_code}/{YYYYMMDD_HHMMSS}/{filename}
        Example: PROJ001/20240105_103045/customer_master.xlsx
        """
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
        object_key = f"{project_code}/{timestamp_str}/{original_filename}"
        
        return object_key
    
    def _calculate_sha256(self, file_data: bytes) -> str:
        """Calculate SHA256 hash of file data"""
        return hashlib.sha256(file_data).hexdigest()
    
    # ========================================================================
    # FILE UPLOAD METHODS
    # ========================================================================
    
    async def upload_file(
        self,
        file: UploadFile,
        project_code: str,
        timestamp: Optional[datetime] = None
    ) -> dict:
        """
        Upload file to MinIO.
        
        Args:
            file: FastAPI UploadFile object
            project_code: Project code for organizing files
            timestamp: Optional timestamp (defaults to now)
        
        Returns:
            dict with upload details:
            {
                'object_key': str,
                'object_url': str,
                'bucket': str,
                'file_size_bytes': int,
                'sha256_hash': str,
                'mime_type': str
            }
        """
        try:
            # Read file content
            file_data = await file.read()
            file_size = len(file_data)
            
            # Calculate hash
            sha256_hash = self._calculate_sha256(file_data)
            
            # Generate object key with timestamp
            object_key = self._generate_object_key(
                project_code=project_code,
                original_filename=file.filename,
                timestamp=timestamp
            )
            
            # Create file stream
            file_stream = BytesIO(file_data)
            
            # Determine content type
            content_type = file.content_type or 'application/octet-stream'
            
            # Upload to MinIO
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_key,
                data=file_stream,
                length=file_size,
                content_type=content_type
            )
            
            logger.info(
                f"✅ File uploaded to MinIO: {object_key} "
                f"({file_size} bytes, hash: {sha256_hash[:16]}...)",
                extra={'extra_fields': {
                    'object_key': object_key,
                    'size_bytes': file_size,
                    'sha256': sha256_hash[:16]
                }}
            )
            
            # Generate object URL
            protocol = "https" if self.secure else "http"
            object_url = f"{protocol}://{self.endpoint}/{self.bucket_name}/{object_key}"
            
            return {
                'object_key': object_key,
                'object_url': object_url,
                'bucket': self.bucket_name,
                'file_size_bytes': file_size,
                'sha256_hash': sha256_hash,
                'mime_type': content_type
            }
            
        except S3Error as e:
            logger.error(
                f"❌ MinIO upload error: {e}",
                extra={'extra_fields': {'error': str(e)}}
            )
            raise Exception(f"Failed to upload file to storage: {str(e)}")
        except Exception as e:
            logger.error(
                f"❌ File upload error: {e}",
                extra={'extra_fields': {'error': str(e)}},
                exc_info=True
            )
            raise
    
    # ========================================================================
    # 🔧 NEW (2026-01-20): upload_bytes() for cleaning tasks
    # ========================================================================
    def upload_bytes(
        self,
        bucket_name: Optional[str] = None,
        object_name: str = None,
        file_data: bytes = None,
        content_type: str = "application/octet-stream"
    ) -> dict:
        """
        Upload raw bytes data to MinIO.
        
        Used by cleaning/transformation tasks to store processed files.
        
        Args:
            bucket_name: MinIO bucket name (defaults to configured bucket)
            object_name: Object key/path in MinIO
            file_data: Raw bytes to upload
            content_type: MIME type of the file
        
        Returns:
            dict with upload details:
            {
                'object_key': str,
                'bucket': str,
                'file_size_bytes': int
            }
        """
        try:
            bucket = bucket_name or self.bucket_name
            file_size = len(file_data)
            
            # Ensure bucket exists
            if not self.client.bucket_exists(bucket):
                logger.info(f"Creating bucket: {bucket}")
                self.client.make_bucket(bucket)
            
            logger.info(
                f"Uploading bytes to MinIO: bucket={bucket}, object={object_name}, size={file_size}",
                extra={'extra_fields': {
                    'bucket': bucket,
                    'object_name': object_name,
                    'size_bytes': file_size
                }}
            )
            
            file_stream = BytesIO(file_data)
            
            self.client.put_object(
                bucket_name=bucket,
                object_name=object_name,
                data=file_stream,
                length=file_size,
                content_type=content_type
            )
            
            logger.info(
                f"✅ Bytes uploaded to MinIO: {object_name} ({file_size} bytes)",
                extra={'extra_fields': {
                    'object_name': object_name,
                    'size_bytes': file_size
                }}
            )
            
            return {
                'object_key': object_name,
                'bucket': bucket,
                'file_size_bytes': file_size
            }
            
        except S3Error as e:
            logger.error(
                f"❌ MinIO upload_bytes error: {e}",
                extra={'extra_fields': {'error': str(e), 'object_name': object_name}}
            )
            raise Exception(f"Failed to upload bytes to storage: {str(e)}")
        except Exception as e:
            logger.error(f"❌ Bytes upload error: {e}", exc_info=True)
            raise
    
    # ========================================================================
    # 🔧 NEW (2026-01-20): download_file() for file retrieval
    # ========================================================================
    def download_file(
        self,
        bucket_name: Optional[str] = None,
        object_name: str = None
    ) -> BytesIO:
        """
        Download file from MinIO and return as BytesIO stream.
        
        Used by:
        - File download endpoints (GET /files/{id}/download)
        - FileCatalogService.download_file_bytes()
        - DataCleaningOrchestrator for getting file data
        - Celery tasks for processing files
        
        Args:
            bucket_name: MinIO bucket name (defaults to configured bucket)
            object_name: Object key/path in MinIO
        
        Returns:
            BytesIO stream containing the file data
        
        Raises:
            Exception: If download fails or file doesn't exist
        """
        try:
            bucket = bucket_name or self.bucket_name
            
            logger.info(
                f"Downloading file from MinIO: bucket={bucket}, object={object_name}",
                extra={'extra_fields': {
                    'bucket': bucket,
                    'object_name': object_name
                }}
            )
            
            response = self.client.get_object(
                bucket_name=bucket,
                object_name=object_name
            )
            
            try:
                # Read all data into BytesIO
                file_data = BytesIO(response.read())
                file_data.seek(0)  # Reset position to start
                
                logger.info(
                    f"✅ File downloaded from MinIO: {object_name} ({file_data.getbuffer().nbytes} bytes)",
                    extra={'extra_fields': {
                        'object_name': object_name,
                        'size_bytes': file_data.getbuffer().nbytes
                    }}
                )
                
                return file_data
                
            finally:
                # Always close and release the connection
                response.close()
                response.release_conn()
                
        except S3Error as e:
            logger.error(
                f"❌ MinIO download error: {e}",
                extra={'extra_fields': {
                    'error_code': e.code,
                    'bucket': bucket_name,
                    'object_name': object_name
                }}
            )
            if e.code == "NoSuchKey":
                raise Exception(f"File not found in storage: {object_name}")
            raise Exception(f"Failed to download file from storage: {str(e)}")
        except Exception as e:
            logger.error(f"❌ File download error: {e}", exc_info=True)
            raise
    
    # ========================================================================
    # URL GENERATION METHODS
    # ========================================================================
    
    def get_presigned_download_url(
        self,
        object_key: str,
        expires_in_seconds: int = 3600
    ) -> str:
        """
        Generate pre-signed URL for file download.
        
        Args:
            object_key: MinIO object key
            expires_in_seconds: URL expiration time (default: 1 hour)
        
        Returns:
            Pre-signed URL string
        """
        try:
            url = self.client.presigned_get_object(
                bucket_name=self.bucket_name,
                object_name=object_key,
                expires=timedelta(seconds=expires_in_seconds)
            )
            
            logger.debug(
                f"Generated pre-signed URL for: {object_key}",
                extra={'extra_fields': {'object_key': object_key}}
            )
            return url
            
        except S3Error as e:
            logger.error(
                f"❌ Error generating pre-signed URL: {e}",
                extra={'extra_fields': {'error': str(e)}}
            )
            raise Exception(f"Failed to generate download URL: {str(e)}")
    
    # ========================================================================
    # FILE MANAGEMENT METHODS
    # ========================================================================
    
    def delete_file(self, object_key: str) -> bool:
        """
        Delete file from MinIO.
        
        Args:
            object_key: MinIO object key
        
        Returns:
            True if successful
        """
        try:
            self.client.remove_object(
                bucket_name=self.bucket_name,
                object_name=object_key
            )
            
            logger.info(
                f"✅ File deleted from MinIO: {object_key}",
                extra={'extra_fields': {'object_key': object_key}}
            )
            return True
            
        except S3Error as e:
            logger.error(
                f"❌ Error deleting file from MinIO: {e}",
                extra={'extra_fields': {'error': str(e)}}
            )
            raise Exception(f"Failed to delete file: {str(e)}")
    
    def file_exists(self, object_key: str) -> bool:
        """
        Check if file exists in MinIO.
        
        Args:
            object_key: MinIO object key
        
        Returns:
            True if file exists
        """
        try:
            self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=object_key
            )
            return True
        except S3Error:
            return False
    
    def get_file_metadata(self, object_key: str) -> dict:
        """
        Get file metadata from MinIO.
        
        Args:
            object_key: MinIO object key
        
        Returns:
            dict with metadata
        """
        try:
            stat = self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=object_key
            )
            
            return {
                'size': stat.size,
                'etag': stat.etag,
                'content_type': stat.content_type,
                'last_modified': stat.last_modified,
                'metadata': stat.metadata
            }
            
        except S3Error as e:
            logger.error(
                f"❌ Error getting file metadata: {e}",
                extra={'extra_fields': {'error': str(e)}}
            )
            raise Exception(f"Failed to get file metadata: {str(e)}")
    
    def list_project_files(
        self,
        project_code: str,
        prefix: Optional[str] = None
    ) -> list:
        """
        List all files for a project.
        
        Args:
            project_code: Project code
            prefix: Optional additional prefix
        
        Returns:
            List of object names
        """
        try:
            search_prefix = f"{project_code}/"
            if prefix:
                search_prefix = f"{project_code}/{prefix}"
            
            objects = self.client.list_objects(
                bucket_name=self.bucket_name,
                prefix=search_prefix,
                recursive=True
            )
            
            return [obj.object_name for obj in objects]
            
        except S3Error as e:
            logger.error(
                f"❌ Error listing project files: {e}",
                extra={'extra_fields': {'error': str(e)}}
            )
            raise Exception(f"Failed to list files: {str(e)}")
    
    def get_storage_stats(self, project_code: str) -> dict:
        """
        Get storage statistics for a project.
        
        Args:
            project_code: Project code
        
        Returns:
            dict with stats
        """
        try:
            objects = self.client.list_objects(
                bucket_name=self.bucket_name,
                prefix=f"{project_code}/",
                recursive=True
            )
            
            total_files = 0
            total_size = 0
            
            for obj in objects:
                total_files += 1
                total_size += obj.size
            
            return {
                'total_files': total_files,
                'total_size_bytes': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2)
            }
            
        except S3Error as e:
            logger.error(
                f"❌ Error getting storage stats: {e}",
                extra={'extra_fields': {'error': str(e)}}
            )
            raise Exception(f"Failed to get storage stats: {str(e)}")
    
    # ========================================================================
    # Async Methods for MinIO Status Endpoint
    # ========================================================================
    
    async def get_object_metadata(self, object_path: str) -> Optional[Dict[str, Any]]:
        """
        Get MinIO object metadata (async wrapper for files endpoint).
        
        This method is used by the GET /files/{file_id}/minio-status endpoint
        to check if file versions exist and get their metadata.
        
        Args:
            object_path: Path to object in MinIO (e.g., "raw/file-uuid/data.xlsx")
        
        Returns:
            Dict with metadata if object exists:
            {
                'size': int (bytes),
                'last_modified': datetime,
                'etag': str
            }
            None if object doesn't exist (graceful handling)
        
        Note:
            This method returns None instead of raising an exception when
            the object doesn't exist, which is required by the files endpoint
            to gracefully handle missing file versions.
        """
        try:
            stat = self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=object_path
            )
            
            return {
                'size': stat.size,
                'last_modified': stat.last_modified,
                'etag': stat.etag
            }
            
        except S3Error as e:
            # If file doesn't exist, return None (not an error for this use case)
            if e.code == "NoSuchKey":
                logger.debug(
                    f"Object not found in MinIO: {object_path}",
                    extra={'extra_fields': {'object_path': object_path}}
                )
                return None
            
            # For other S3 errors, log and return None
            logger.error(
                f"❌ Error getting object metadata: {e}",
                extra={'extra_fields': {
                    'error_code': e.code,
                    'error': str(e),
                    'object_path': object_path
                }}
            )
            return None
            
        except Exception as e:
            logger.error(
                f"❌ Unexpected error getting object metadata: {e}",
                extra={'extra_fields': {
                    'error_type': type(e).__name__,
                    'error': str(e),
                    'object_path': object_path
                }}
            )
            return None
    
    async def get_presigned_url(
        self,
        object_path: str,
        expires_seconds: int = 3600
    ) -> str:
        """
        Generate presigned URL for downloading object (async wrapper).
        
        This method wraps the existing get_presigned_download_url() method
        to provide an async interface with the correct parameter name expected
        by the files endpoint.
        
        Args:
            object_path: Path to object in MinIO
            expires_seconds: URL expiration time in seconds (default: 1 hour = 3600s)
        
        Returns:
            Presigned URL string that can be used to download the file
            URL is valid for the specified expiration time
        
        Raises:
            Exception: If URL generation fails (file doesn't exist, network error, etc.)
        
        Example:
            url = await minio_service.get_presigned_url(
                "raw/file-uuid/data.xlsx",
                expires_seconds=3600
            )
            # Returns: "http://localhost:9000/dataforge-files/raw/file-uuid/data.xlsx?X-Amz-..."
        """
        # Reuse existing synchronous method (just different parameter name)
        return self.get_presigned_download_url(
            object_key=object_path,
            expires_in_seconds=expires_seconds
        )


# Singleton instance with lazy initialization
# The actual MinIO connection will only be established when first used
minio_service = MinIOService()
