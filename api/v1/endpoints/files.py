"""
DataForge AI - File Management API Endpoints
Comprehensive file catalog with 110+ attributes

MIGRATED: Now uses FileCatalog model and comprehensive schemas

🔧 FIX (2026-01-20): Added current_user parameter to get_file() calls
🔧 NEW (2026-01-20): Added download and content endpoints
   - GET /files/{file_id}/download - Stream raw file (any version)
   - GET /files/{file_id}/content - Parsed JSON data with pagination
   - GET /files/{file_id}/presigned-url - Get presigned download URL
"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import UUID
import json

from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException, status, Request, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from src.core.database import get_db
from api.dependencies.auth import get_current_user
from src.models.user_models import User

# MIGRATED: Use comprehensive file catalog schemas
from schemas.file_schemas import (
    FileUploadRequest,
    FileUploadResponse,
    FileDetailResponse,
    FileSearchRequest,
    FileSearchResponse,
    FileUpdateRequest,
    FileStatisticsResponse,
    FileSaveContentRequest,
    FileSaveContentResponse,
)

# MIGRATED: Use new FileCatalogService
from services.file_catalog_service import FileCatalogService
from services.minio_service import MinIOService
from src.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/files", tags=["File Management"])


# ============================================================================
# 🔧 NEW (2026-01-20): FILE DOWNLOAD & CONTENT ENDPOINTS
# ============================================================================

@router.get(
    "/{file_id}/download",
    summary="Download file",
    description="""
    Download file as a binary stream.
    
    **Versions available:**
    - `raw`: Original uploaded file
    - `cleaned`: After data cleaning (if completed)
    - `transformed`: After transformation (if completed)
    - `enriched`: After OSM validation (if completed)
    
    **Returns:** Binary file stream with appropriate content-type header
    """
)
async def download_file(
    file_id: UUID,
    version: Optional[str] = Query(
        "raw",
        description="File version to download: 'raw', 'cleaned', 'transformed', 'enriched'"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Download file as binary stream"""
    logger.info(f"File download requested: {file_id}, version={version}, user={current_user.username}")
    
    try:
        service = FileCatalogService(db)
        
        # Get file bytes and metadata
        result = await service.download_file_bytes(
            file_id=file_id,
            current_user=current_user,
            version=version
        )
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {file_id} not found"
            )
        
        file_data, filename, content_type = result
        
        logger.info(f"File download successful: {file_id}, version={version}, size={file_data.getbuffer().nbytes}")
        
        # Return streaming response
        return StreamingResponse(
            file_data,
            media_type=content_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(file_data.getbuffer().nbytes)
            }
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"File download failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File download failed: {str(e)}"
        )


@router.get(
    "/{file_id}/content",
    summary="Get parsed file content as JSON",
    description="""
    Get file content parsed as JSON records.
    
    **Use Cases:**
    - Preview file contents in UI
    - API consumption for data processing
    
    **Pagination:**
    - Use `offset` and `limit` for large files
    - Default returns first 1000 records
    
    **Returns:** JSON with records, columns, and metadata
    """
)
async def get_file_content(
    file_id: UUID,
    version: Optional[str] = Query(
        "raw",
        description="File version: 'raw', 'cleaned', 'transformed', 'enriched'"
    ),
    offset: int = Query(0, ge=0, description="Starting row offset"),
    limit: int = Query(1000, ge=1, le=10000, description="Maximum rows to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get parsed file content as JSON"""
    logger.info(f"File content requested: {file_id}, version={version}, offset={offset}, limit={limit}")
    
    try:
        service = FileCatalogService(db)
        
        # Get parsed content
        content = await service.get_file_content(
            file_id=file_id,
            current_user=current_user,
            version=version,
            offset=offset,
            limit=limit
        )
        
        if content is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {file_id} not found"
            )
        
        return content
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"File content retrieval failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get file content: {str(e)}"
        )


@router.put(
    "/{file_id}/content",
    response_model=FileSaveContentResponse,
    summary="Save modified file content",
    description="""
    Save edited file content from the UI data editor back to MinIO.

    Creates a new file version (e.g. 'cleaned') from the editor's row data.
    Updates file catalog status accordingly.
    """
)
async def save_file_content(
    file_id: UUID,
    request: FileSaveContentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Save modified file content from editor"""
    logger.info(
        f"File content save requested: {file_id}, version={request.version}, "
        f"rows={len(request.rows)}, cols={len(request.columns)}"
    )

    try:
        service = FileCatalogService(db)
        result = await service.save_file_content_from_editor(
            file_id=file_id,
            columns=request.columns,
            rows=request.rows,
            version=request.version,
            current_user=current_user,
        )
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"File content save failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file content: {str(e)}",
        )


@router.get(
    "/{file_id}/presigned-url",
    summary="Get presigned download URL",
    description="""
    Generate a time-limited presigned URL for direct file download.
    
    **Use Cases:**
    - Direct browser downloads
    - Sharing file links externally
    - Integration with download managers
    
    **Security:** URL expires after specified duration (default 1 hour)
    """
)
async def get_presigned_download_url(
    file_id: UUID,
    expires_hours: int = Query(1, ge=1, le=24, description="URL expiry time in hours"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate presigned URL for file download"""
    logger.info(f"Presigned URL requested: {file_id}, expires_hours={expires_hours}")
    
    try:
        service = FileCatalogService(db)
        
        # Get presigned URL
        download_url = await service.get_download_url(
            file_id=file_id,
            current_user=current_user,
            expiry_hours=expires_hours
        )
        
        if not download_url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {file_id} not found"
            )
        
        return {
            "file_id": str(file_id),
            "download_url": download_url,
            "expires_in_hours": expires_hours,
            "expires_at": (datetime.utcnow() + timedelta(hours=expires_hours)).isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Presigned URL generation failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate download URL: {str(e)}"
        )


# ============================================================================
# EXISTING ENDPOINTS (unchanged)
# ============================================================================

@router.post(
    "/upload",
    response_model=FileUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload file to catalog",
    description="""
    Upload a file to the comprehensive file catalog with 110+ attributes.
    
    **Comprehensive Context Captured:**
    - Organizational hierarchy (Project, Wave, OpCo, Batch, Dataset)
    - File identification & storage (MinIO details, hashes)
    - Classification & purpose (category, tags, purpose)
    - Processing & validation status
    - Quality metrics
    - Business context (owners, stewards)
    - Oracle Fusion context (ERP, module, load method)
    - Security & access control
    - Complete audit trail
    
    **Auto-assigned:**
    - uploaded_by: From current logged-in user
    - upload_timestamp: Current timestamp
    - processing_status: 'uploaded'
    - file_id: Auto-generated UUID
    """
)
async def upload_file(
    request: Request,
    file: UploadFile = File(..., description="File to upload"),
    
    # Required: Project Context
    project_id: UUID = Form(..., description="Project ID"),
    
    # Optional: Organizational Context
    wave_id: Optional[UUID] = Form(None, description="Wave ID"),
    batch_id: Optional[UUID] = Form(None, description="Existing batch ID"),
    batch_name: Optional[str] = Form(None, description="New batch name (auto-created if not provided)"),
    operating_company_id: Optional[UUID] = Form(None, description="Operating company ID"),
    dataset_id: Optional[UUID] = Form(None, description="Dataset ID"),
    entity_type_id: Optional[UUID] = Form(None, description="Entity type ID"),
    
    # Optional: File Classification
    file_purpose: Optional[str] = Form(None, description="File purpose (e.g., 'migration', 'validation', 'test')"),
    file_category: Optional[str] = Form(None, description="File category (e.g., 'master_data', 'transactions')"),
    file_type: Optional[str] = Form(None, description="File type (e.g., 'csv', 'xlsx', 'json')"),
    file_description: Optional[str] = Form(None, description="File description"),
    file_tags: Optional[str] = Form(None, description="JSON string of tags, e.g. '{\"key\":\"value\"}'"),
    
    # Optional: Oracle Fusion Context
    target_erp_system_id: Optional[UUID] = Form(None, description="Target ERP system ID"),
    target_module: Optional[str] = Form(None, description="Target Oracle module (e.g., 'GL', 'AP', 'AR')"),
    target_object: Optional[str] = Form(None, description="Target Oracle object (e.g., 'Suppliers', 'Invoices')"),
    load_method: Optional[str] = Form(None, description="Load method: REST, SOAP, or FBDI"),
    load_template: Optional[str] = Form(None, description="FBDI template name"),
    
    # Optional: Source System
    source_system: Optional[str] = Form(None, description="Source system name"),
    
    # Optional: Business Context
    business_owner_id: Optional[UUID] = Form(None, description="Business owner user ID"),
    technical_owner_id: Optional[UUID] = Form(None, description="Technical owner user ID"),
    data_steward_id: Optional[UUID] = Form(None, description="Data steward user ID"),
    
    # Dependencies
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload file with comprehensive context capture"""
    logger.info(f"File upload initiated: {file.filename} by user {current_user.username}")
    
    try:
        # Parse file_tags from JSON string to dict
        parsed_file_tags = None
        if file_tags:
            try:
                parsed_file_tags = json.loads(file_tags)
            except (json.JSONDecodeError, TypeError):
                parsed_file_tags = None

        # Build upload request
        upload_request = FileUploadRequest(
            # Required
            project_id=project_id,

            # Organizational
            wave_id=wave_id,
            batch_id=batch_id,
            batch_name=batch_name,
            operating_company_id=operating_company_id,
            dataset_id=dataset_id,
            entity_type_id=entity_type_id,

            # Classification
            file_purpose=file_purpose,
            file_category=file_category,
            file_type=file_type,
            file_description=file_description,
            file_tags=parsed_file_tags,
            
            # Oracle Context
            target_erp_system_id=target_erp_system_id,
            target_module=target_module,
            target_object=target_object,
            load_method=load_method,
            load_template=load_template,
            
            # Source System
            source_system=source_system,
            
            # Business Context
            business_owner_id=business_owner_id,
            technical_owner_id=technical_owner_id,
            data_steward_id=data_steward_id
        )
        
        # Upload file
        service = FileCatalogService(db)
        result = await service.upload_file(file, upload_request, current_user)
        
        logger.info(f"File uploaded successfully: {result.file_id}")
        return result
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except IntegrityError as e:
        error_msg = str(e.orig) if hasattr(e, 'orig') else str(e)
        if 'sha256_hash' in error_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A file with identical content (same SHA-256 hash) already exists in the catalog"
            )
        logger.error(f"File upload integrity error: {error_msg}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"File upload conflict: {error_msg}"
        )
    except Exception as e:
        logger.error(f"File upload failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File upload failed: {str(e)}"
        )


@router.get(
    "/{file_id}",
    response_model=FileDetailResponse,
    summary="Get file details",
    description="Retrieve comprehensive details for a specific file from the catalog"
)
async def get_file(
    file_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get detailed information about a file"""
    logger.info(f"File details requested: {file_id}")
    
    service = FileCatalogService(db)
    
    # ═══════════════════════════════════════════════════════════════
    # 🔧 FIX: Pass current_user to get_file()
    # ═══════════════════════════════════════════════════════════════
    file_record = await service.get_file(file_id, current_user)
    
    if not file_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File {file_id} not found"
        )
    
    return file_record


@router.patch(
    "/{file_id}",
    response_model=FileDetailResponse,
    summary="Update file metadata",
    description="Update file catalog attributes. Does not modify the actual file."
)
async def update_file(
    file_id: UUID,
    update_request: FileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update file metadata"""
    logger.info(f"File update requested: {file_id}")
    
    service = FileCatalogService(db)
    
    try:
        result = await service.update_file(file_id, update_request, current_user)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"File update failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File update failed: {str(e)}"
        )


@router.delete(
    "/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete file",
    description="Soft delete a file from the catalog"
)
async def delete_file(
    file_id: UUID,
    hard_delete: bool = Query(False, description="Permanently delete file and remove from storage"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete file from catalog"""
    logger.info(f"File deletion requested: {file_id}, hard_delete={hard_delete}")
    
    service = FileCatalogService(db)
    
    success = await service.delete_file(file_id, current_user, hard_delete=hard_delete)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File {file_id} not found"
        )
    
    return None


@router.post(
    "/search",
    response_model=FileSearchResponse,
    summary="Search files",
    description="Advanced file search with 30+ filter options"
)
async def search_files(
    search: FileSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Search files with advanced filters"""
    logger.info(f"File search initiated with {search.dict(exclude_unset=True)}")
    
    service = FileCatalogService(db)
    return await service.search_files(search, current_user)


@router.get(
    "/statistics/overview",
    response_model=FileStatisticsResponse,
    summary="Get file statistics",
    description="Get overall file catalog statistics"
)
async def get_file_statistics(
    project_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get file statistics"""
    logger.info(f"File statistics requested for project: {project_id}")
    
    service = FileCatalogService(db)
    return await service.get_statistics(project_id, current_user)


@router.get(
    "/{file_id}/minio-status",
    summary="Get MinIO storage status",
    description="Check existence and status of all file versions in MinIO storage"
)
async def get_minio_status(
    file_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed MinIO storage status for a file and all its versions.
    
    Returns status for:
    - raw: Original uploaded file
    - cleaned: Cleaned version (if cleaning completed)
    - transformed: Transformed version (if transformation completed)
    - enriched: OSM enriched version (if validation completed)
    """
    try:
        file_service = FileCatalogService(db)
        
        # ═══════════════════════════════════════════════════════════════
        # 🔧 FIX: Pass current_user to get_file()
        # ═══════════════════════════════════════════════════════════════
        file_record = await file_service.get_file(file_id, current_user)
        
        if not file_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File {file_id} not found"
            )
        
        # 2. Check MinIO status for each file version
        minio_service = MinIOService()
        
        status_response = {
            "file_id": str(file_id),
            "original_filename": file_record.original_filename,
            "versions": {}
        }
        
        # Check raw file
        if file_record.file_path:
            raw_status = await _check_minio_object(minio_service, file_record.file_path)
            status_response["versions"]["raw"] = {
                "exists": raw_status["exists"],
                "path": file_record.file_path,
                "size_bytes": raw_status.get("size"),
                "last_modified": raw_status.get("last_modified"),
                "download_url": raw_status.get("download_url")
            }
        else:
            status_response["versions"]["raw"] = {"exists": False, "path": None}
        
        # Check cleaned file
        cleaning_status = getattr(file_record, 'cleaning_status', None)
        if cleaning_status in ("completed", "COMPLETED"):
            cleaned_path = f"cleaned/{file_id}_cleaned.csv"
            cleaned_status = await _check_minio_object(minio_service, cleaned_path)
            status_response["versions"]["cleaned"] = {
                "exists": cleaned_status["exists"],
                "path": cleaned_path,
                "size_bytes": cleaned_status.get("size"),
                "last_modified": cleaned_status.get("last_modified"),
                "download_url": cleaned_status.get("download_url"),
                "cleaning_status": cleaning_status
            }
        else:
            status_response["versions"]["cleaned"] = {
                "exists": False,
                "path": None,
                "cleaning_status": cleaning_status
            }
        
        # Check transformed file
        transformation_status = getattr(file_record, 'transformation_status', None)
        transformed_file_path = getattr(file_record, 'transformed_file_path', None)
        if transformed_file_path:
            transformed_status = await _check_minio_object(minio_service, transformed_file_path)
            status_response["versions"]["transformed"] = {
                "exists": transformed_status["exists"],
                "path": transformed_file_path,
                "size_bytes": transformed_status.get("size"),
                "last_modified": transformed_status.get("last_modified"),
                "download_url": transformed_status.get("download_url"),
                "transformation_status": transformation_status,
                "records_modified": getattr(file_record, 'transformation_records_processed', None)
            }
        else:
            status_response["versions"]["transformed"] = {
                "exists": False,
                "path": None,
                "transformation_status": transformation_status
            }
        
        # Check enriched file (OSM validated)
        osm_validation_status = getattr(file_record, 'osm_validation_status', None)
        osm_enriched_file_path = getattr(file_record, 'osm_enriched_file_path', None)
        if osm_enriched_file_path:
            enriched_status = await _check_minio_object(minio_service, osm_enriched_file_path)
            status_response["versions"]["enriched"] = {
                "exists": enriched_status["exists"],
                "path": osm_enriched_file_path,
                "size_bytes": enriched_status.get("size"),
                "last_modified": enriched_status.get("last_modified"),
                "download_url": enriched_status.get("download_url"),
                "validation_status": osm_validation_status,
                "addresses_enriched": getattr(file_record, 'osm_addresses_enriched', None)
            }
        else:
            status_response["versions"]["enriched"] = {
                "exists": False,
                "path": None,
                "validation_status": osm_validation_status
            }
        
        # 3. Add summary
        status_response["summary"] = {
            "total_versions": sum(1 for v in status_response["versions"].values() if v.get("exists")),
            "workflow_stage": _determine_workflow_stage(file_record),
            "ready_for_download": (
                osm_validation_status in ("completed", "COMPLETED") or 
                transformation_status in ("completed", "COMPLETED") or
                cleaning_status in ("completed", "COMPLETED")
            )
        }
        
        return status_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting MinIO status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get MinIO status: {str(e)}"
        )


@router.get(
    "/",
    response_model=FileSearchResponse,
    summary="List files (legacy)",
    description="Legacy endpoint - use POST /search for better capabilities"
)
async def list_files(
    project_id: Optional[UUID] = None,
    wave_id: Optional[UUID] = None,
    batch_id: Optional[UUID] = None,
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Legacy list endpoint. 
    
    DEPRECATED: Use POST /search instead for better filtering capabilities.
    """
    # Convert to search request
    search = FileSearchRequest(
        project_ids=[project_id] if project_id else None,
        wave_ids=[wave_id] if wave_id else None,
        batch_ids=[batch_id] if batch_id else None,
        processing_statuses=[status] if status else None,
        page=page,
        page_size=page_size
    )
    
    service = FileCatalogService(db)
    return await service.search_files(search, current_user)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def _check_minio_object(minio_service: MinIOService, object_path: str) -> Dict[str, Any]:
    """
    Check if an object exists in MinIO and get its metadata
    
    Returns:
        {
            "exists": bool,
            "size": int,
            "last_modified": datetime,
            "download_url": str
        }
    """
    try:
        # Check if object exists and get metadata
        metadata = await minio_service.get_object_metadata(object_path)
        
        if metadata:
            # Generate presigned URL
            download_url = await minio_service.get_presigned_url(object_path, expires_seconds=3600)
            
            return {
                "exists": True,
                "size": metadata.get("size"),
                "last_modified": metadata.get("last_modified"),
                "download_url": download_url
            }
        else:
            return {"exists": False}
            
    except Exception as e:
        logger.warning(f"Error checking MinIO object {object_path}: {str(e)}")
        return {"exists": False}


def _determine_workflow_stage(file_record) -> str:
    """
    Determine the current workflow stage based on file status
    
    Returns: "uploaded", "cleaned", "transformed", "enriched", or "failed"
    """
    # Safe attribute access
    cleaning_status = getattr(file_record, 'cleaning_status', None)
    transformation_status = getattr(file_record, 'transformation_status', None)
    osm_validation_status = getattr(file_record, 'osm_validation_status', None)
    
    # Check for failures first
    if any(s in ("failed", "FAILED") for s in [cleaning_status, transformation_status, osm_validation_status] if s):
        return "failed"
    
    # Check completion status in reverse order (most advanced first)
    if osm_validation_status in ("completed", "COMPLETED"):
        return "enriched"
    elif transformation_status in ("completed", "COMPLETED"):
        return "transformed"
    elif cleaning_status in ("completed", "COMPLETED"):
        return "cleaned"
    else:
        return "uploaded"
