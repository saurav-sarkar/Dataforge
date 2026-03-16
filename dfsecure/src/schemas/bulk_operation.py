"""
DFSecure — Bulk Operation Schemas
"""
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class BulkOperationItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    bulk_operation_id: str
    fusion_user_id: str | None = None
    username: str
    role_code: str
    action: str
    status: str
    approval_request_id: str | None = None
    error_message: str | None = None
    processed_at: datetime | None = None


class BulkOperationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    connection_id: str
    operation_type: str
    status: str
    total_items: int
    items_processed: int
    items_succeeded: int
    items_failed: int
    source_file_name: str | None = None
    result_summary: dict | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_by: str
    created_at: datetime
    updated_at: datetime


class BulkOperationListResponse(BaseModel):
    items: list[BulkOperationResponse]
    total: int


class BulkOperationDetailResponse(BulkOperationResponse):
    items: list[BulkOperationItemResponse] = []


class BulkUploadPreviewRow(BaseModel):
    row_number: int
    username: str
    role_code: str
    action: str
    valid: bool
    error: str | None = None


class BulkUploadPreviewResponse(BaseModel):
    file_name: str
    total_rows: int
    valid_rows: int
    invalid_rows: int
    rows: list[BulkUploadPreviewRow]


class BulkUploadConfirmRequest(BaseModel):
    connection_id: str
    file_name: str
    rows: list[dict]  # validated rows from preview
    justification: str | None = None
