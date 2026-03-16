"""
Data Cleaning Schemas
=====================

Pydantic models for data cleaning API requests and responses.

Author: DataForge AI
Date: 2026-01-12
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, List, Any
from datetime import datetime
from uuid import UUID


class CleaningRequest(BaseModel):
    """Request to start data cleaning"""
    
    entity_type: str = Field(
        default="CUSTOMER",
        description="Entity type (CUSTOMER, SUPPLIER, EMPLOYEE)"
    )
    project_id: Optional[UUID] = Field(
        default=None,
        description="Optional project ID for project-specific rules"
    )
    config: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional configuration overrides"
    )
    
    @validator("entity_type")
    def validate_entity_type(cls, v):
        allowed = ["CUSTOMER", "SUPPLIER", "EMPLOYEE"]
        if v.upper() not in allowed:
            raise ValueError(f"entity_type must be one of: {', '.join(allowed)}")
        return v.upper()
    
    class Config:
        json_schema_extra = {
            "example": {
                "entity_type": "CUSTOMER",
                "project_id": "123e4567-e89b-12d3-a456-426614174000",
                "config": {
                    "caps_mode": True,
                    "enable_osm": True
                }
            }
        }


class CleaningProgress(BaseModel):
    """Current cleaning progress"""
    
    task_id: str
    status: str = Field(description="Status: PENDING, RUNNING, COMPLETED, FAILED")
    current: int = Field(default=0, description="Current record number")
    total: int = Field(default=0, description="Total records")
    percentage: float = Field(default=0.0, description="Progress percentage")
    current_rule: Optional[str] = Field(default=None, description="Currently executing rule")
    elapsed_seconds: Optional[float] = Field(default=None, description="Elapsed time")
    
    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "celery-task-id",
                "status": "RUNNING",
                "current": 5450,
                "total": 11987,
                "percentage": 45.5,
                "current_rule": "DC_ADDR_002 - Extract Suite/Unit",
                "elapsed_seconds": 125.5
            }
        }


class TransformationSummary(BaseModel):
    """Summary of a specific transformation"""
    
    transformation: str
    count: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "transformation": "multiline_split",
                "count": 2493
            }
        }


class RuleExecutionSummary(BaseModel):
    """Summary of a rule execution"""
    
    rule_code: str
    rule_name: str
    execution_order: int
    records_affected: Optional[int] = 0
    
    class Config:
        json_schema_extra = {
            "example": {
                "rule_code": "DC_ENTITY_001",
                "rule_name": "Preserve Institutional Entity Names",
                "execution_order": 1,
                "records_affected": 150
            }
        }


class CleaningStatistics(BaseModel):
    """Cleaning execution statistics"""
    
    records_processed: int
    records_modified: int
    execution_duration_ms: int
    average_quality_score: float
    transformations: Dict[str, int] = Field(description="Transformation counts")
    errors: List[str] = Field(default_factory=list, description="Top errors")
    
    class Config:
        json_schema_extra = {
            "example": {
                "records_processed": 11987,
                "records_modified": 11450,
                "execution_duration_ms": 245000,
                "average_quality_score": 94.5,
                "transformations": {
                    "multiline_split": 2493,
                    "entity_cleaned": 11987,
                    "suite_extracted": 1500,
                    "osm_validated": 11800
                },
                "errors": []
            }
        }


class CleaningResult(BaseModel):
    """Complete cleaning result"""
    
    execution_id: Optional[UUID] = None
    file_id: UUID
    status: str
    quality_score: Optional[float] = None
    statistics: Optional[CleaningStatistics] = None
    rules_executed: Optional[List[RuleExecutionSummary]] = None
    download_url: Optional[str] = None
    message: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "execution_id": "exec-uuid",
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "status": "COMPLETED",
                "quality_score": 94.5,
                "statistics": {
                    "records_processed": 11987,
                    "records_modified": 11450,
                    "execution_duration_ms": 245000,
                    "average_quality_score": 94.5,
                    "transformations": {
                        "multiline_split": 2493
                    },
                    "errors": []
                },
                "download_url": "/api/v1/data-cleaning/download/123e4567..."
            }
        }


class RuleExecutionDetailResponse(BaseModel):
    """Detailed rule execution information"""
    
    rule_code: str
    rule_name: str
    records_modified: int
    avg_confidence: float
    sample_changes: List[Dict[str, Any]] = Field(default_factory=list)
    
    class Config:
        json_schema_extra = {
            "example": {
                "rule_code": "DC_ENTITY_001",
                "rule_name": "Preserve Institutional Entity Names",
                "records_modified": 150,
                "avg_confidence": 100.0,
                "sample_changes": [
                    {
                        "record_id": "1",
                        "field": "entity_name_clean",
                        "before": "University of Baltimore",
                        "after": "UNIVERSITY OF BALTIMORE"
                    }
                ]
            }
        }


class ExecutionHistoryResponse(BaseModel):
    """Execution history for a file"""
    
    file_id: UUID
    executions: List[RuleExecutionDetailResponse]
    total_records: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "executions": [],
                "total_records": 11987
            }
        }


class QualityReport(BaseModel):
    """Data quality report"""
    
    file_id: UUID
    overall_score: float
    completeness_score: float
    validity_score: float
    consistency_score: float
    field_scores: Dict[str, float] = Field(default_factory=dict)
    issues_by_type: Dict[str, int] = Field(default_factory=dict)
    recommendations: List[str] = Field(default_factory=list)
    
    class Config:
        json_schema_extra = {
            "example": {
                "file_id": "123e4567-e89b-12d3-a456-426614174000",
                "overall_score": 94.5,
                "completeness_score": 95.0,
                "validity_score": 93.5,
                "consistency_score": 95.0,
                "field_scores": {
                    "entity_name": 100.0,
                    "address1": 95.0,
                    "city": 98.0
                },
                "issues_by_type": {
                    "missing_city": 12,
                    "invalid_zip": 8
                },
                "recommendations": [
                    "Review 12 records with missing city",
                    "Validate 8 ZIP codes"
                ]
            }
        }


class ErrorResponse(BaseModel):
    """Error response"""
    
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Invalid file format",
                "details": {
                    "expected": "CSV or Excel",
                    "received": "PDF"
                }
            }
        }
