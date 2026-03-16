"""
DFMiner — MinIO Client
Lightweight MinIO client for uploading DFMiner export files to DASM's object store.
Reuses the same bucket and credential env vars as the DASM API.
"""
import io
import logging
from typing import Optional

from minio import Minio
from minio.error import S3Error

from src.core.config import settings

logger = logging.getLogger(__name__)


class MinIOClient:
    """Lazy-initialized MinIO client for file uploads."""

    def __init__(self) -> None:
        self._client: Optional[Minio] = None

    @property
    def client(self) -> Minio:
        if self._client is None:
            self._client = Minio(
                endpoint=settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE,
            )
        return self._client

    def upload_bytes(
        self,
        object_name: str,
        data: bytes,
        content_type: str = "text/csv",
        bucket_name: Optional[str] = None,
    ) -> dict:
        """
        Upload raw bytes to MinIO.

        Returns:
            {
                'bucket': str,
                'object_key': str,
                'file_size_bytes': int,
            }
        """
        bucket = bucket_name or settings.MINIO_BUCKET
        stream = io.BytesIO(data)
        size = len(data)

        self.client.put_object(
            bucket_name=bucket,
            object_name=object_name,
            data=stream,
            length=size,
            content_type=content_type,
        )

        logger.info(
            "Uploaded %s to %s/%s (%d bytes)",
            object_name, bucket, object_name, size,
        )

        return {
            "bucket": bucket,
            "object_key": object_name,
            "file_size_bytes": size,
        }

    def file_exists(self, object_name: str, bucket_name: Optional[str] = None) -> bool:
        """Check if a file exists in MinIO."""
        bucket = bucket_name or settings.MINIO_BUCKET
        try:
            self.client.stat_object(bucket, object_name)
            return True
        except S3Error:
            return False


# Module-level singleton
minio_client = MinIOClient()
