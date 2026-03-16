"""
Oracle Payload Generator Service
Transforms CSV data into Oracle-ready JSON payloads
"""
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import logging
import pandas as pd

from src.models.oracle_models import OraclePayloadTemplate
from src.models.dataset_models import Dataset
from schemas.oracle_payload_schemas import (
    GeneratePayloadResponse,
    BatchGeneratePayloadResponse,
    ValidatePayloadResponse,
    PreviewPayloadResponse
)

logger = logging.getLogger(__name__)


class OraclePayloadGenerator:
    """Service for generating Oracle payloads from datasets"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Payload Generation
    # ========================================================================
    
    @staticmethod
    def generate_payload(
        db: Session,
        dataset_id: UUID,
        template_id: UUID,
        batch_size: Optional[int] = None,
        start_row: int = 0,
        end_row: Optional[int] = None,
        validate_before_generate: bool = True
    ) -> GeneratePayloadResponse:
        """
        Generate Oracle JSON payload from dataset
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            template_id: Template ID
            batch_size: Batch size for processing
            start_row: Start row number
            end_row: End row number (None for all)
            validate_before_generate: Validate data before generating
            
        Returns:
            GeneratePayloadResponse
        """
        # Get dataset
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset '{dataset_id}' not found"
            )
        
        # Get template
        template = db.query(OraclePayloadTemplate).filter(
            OraclePayloadTemplate.id == template_id
        ).first()
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Template '{template_id}' not found"
            )
        
        # Load CSV data
        try:
            csv_data = OraclePayloadGenerator._load_csv_from_dataset(dataset)
        except Exception as e:
            logger.error(f"Failed to load CSV from dataset {dataset_id}: {str(e)}")
            return GeneratePayloadResponse(
                success=False,
                total_records=0,
                records_processed=0,
                records_succeeded=0,
                records_failed=0,
                errors=[{"error": f"Failed to load CSV: {str(e)}"}]
            )
        
        # Apply row filtering
        if end_row:
            csv_data = csv_data.iloc[start_row:end_row]
        else:
            csv_data = csv_data.iloc[start_row:]
        
        total_records = len(csv_data)
        
        if total_records == 0:
            return GeneratePayloadResponse(
                success=True,
                total_records=0,
                records_processed=0,
                records_succeeded=0,
                records_failed=0,
                payload={"items": []},
                payload_size_kb=0
            )
        
        # Generate payloads
        from services.oracle_field_mapper import OracleFieldMapper
        
        mapper = OracleFieldMapper(template)
        
        payloads = []
        errors = []
        warnings = []
        records_succeeded = 0
        records_failed = 0
        
        for idx, row in csv_data.iterrows():
            row_data = row.to_dict()
            
            try:
                # Validate if requested
                if validate_before_generate:
                    from services.oracle_template_service import OracleTemplateService
                    validation = OracleTemplateService.validate_template(
                        db, template_id, row_data, validate_oracle_rules=True
                    )
                    
                    if not validation.is_valid:
                        records_failed += 1
                        errors.append({
                            "row_number": idx + 1,
                            "errors": validation.validation_errors,
                            "missing_fields": validation.missing_required_fields
                        })
                        continue
                
                # Generate payload
                payload = mapper.map_data_to_payload(row_data)
                payloads.append(payload)
                records_succeeded += 1
                
            except Exception as e:
                records_failed += 1
                errors.append({
                    "row_number": idx + 1,
                    "error": str(e)
                })
        
        # Construct final payload
        final_payload = {
            "items": payloads
        }
        
        # Calculate payload size
        import json
        payload_json = json.dumps(final_payload)
        payload_size_kb = len(payload_json.encode('utf-8')) // 1024
        
        # Validation summary
        validation_summary = None
        if validate_before_generate:
            validation_summary = {
                "validated": True,
                "valid_records": records_succeeded,
                "invalid_records": records_failed,
                "validation_rate": (records_succeeded / total_records) * 100 if total_records > 0 else 0
            }
        
        return GeneratePayloadResponse(
            success=records_succeeded > 0,
            total_records=total_records,
            records_processed=records_succeeded + records_failed,
            records_succeeded=records_succeeded,
            records_failed=records_failed,
            payload=final_payload,
            payload_size_kb=payload_size_kb,
            validation_summary=validation_summary,
            errors=errors,
            warnings=warnings,
            generated_at=datetime.utcnow()
        )
    
    # ========================================================================
    # Batch Generation
    # ========================================================================
    
    @staticmethod
    def batch_generate_payloads(
        db: Session,
        dataset_id: UUID,
        template_id: UUID,
        batch_size: int = 100,
        max_batches: Optional[int] = None,
        validate_before_generate: bool = True
    ) -> BatchGeneratePayloadResponse:
        """
        Generate multiple payloads in batches
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            template_id: Template ID
            batch_size: Records per batch
            max_batches: Maximum number of batches (None for all)
            validate_before_generate: Validate before generating
            
        Returns:
            BatchGeneratePayloadResponse
        """
        # Get dataset
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset '{dataset_id}' not found"
            )
        
        # Load CSV data
        csv_data = OraclePayloadGenerator._load_csv_from_dataset(dataset)
        total_records = len(csv_data)
        
        # Calculate number of batches
        num_batches = (total_records + batch_size - 1) // batch_size
        if max_batches:
            num_batches = min(num_batches, max_batches)
        
        batch_payloads = []
        errors = []
        total_succeeded = 0
        total_failed = 0
        
        for batch_num in range(num_batches):
            start_row = batch_num * batch_size
            end_row = min(start_row + batch_size, total_records)
            
            try:
                batch_result = OraclePayloadGenerator.generate_payload(
                    db=db,
                    dataset_id=dataset_id,
                    template_id=template_id,
                    start_row=start_row,
                    end_row=end_row,
                    validate_before_generate=validate_before_generate
                )
                
                if batch_result.success:
                    batch_payloads.append({
                        "batch_number": batch_num + 1,
                        "start_row": start_row + 1,
                        "end_row": end_row,
                        "records": batch_result.records_succeeded,
                        "payload": batch_result.payload
                    })
                    total_succeeded += batch_result.records_succeeded
                    total_failed += batch_result.records_failed
                else:
                    errors.extend(batch_result.errors)
                    total_failed += batch_result.records_failed
                    
            except Exception as e:
                logger.error(f"Batch {batch_num + 1} generation failed: {str(e)}")
                errors.append(f"Batch {batch_num + 1}: {str(e)}")
        
        return BatchGeneratePayloadResponse(
            success=len(batch_payloads) > 0,
            total_batches=num_batches,
            batches_generated=len(batch_payloads),
            total_records=total_records,
            records_succeeded=total_succeeded,
            records_failed=total_failed,
            batch_payloads=batch_payloads,
            errors=errors,
            generated_at=datetime.utcnow()
        )
    
    # ========================================================================
    # Payload Validation
    # ========================================================================
    
    @staticmethod
    def validate_payload(
        db: Session,
        payload: Dict[str, Any],
        template_id: UUID,
        strict_validation: bool = True
    ) -> ValidatePayloadResponse:
        """
        Validate a generated payload against template rules
        
        Args:
            db: Database session
            payload: Payload to validate
            template_id: Template ID for validation rules
            strict_validation: Enable strict validation
            
        Returns:
            ValidatePayloadResponse
        """
        template = db.query(OraclePayloadTemplate).filter(
            OraclePayloadTemplate.id == template_id
        ).first()
        
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Template '{template_id}' not found"
            )
        
        validation_errors = []
        validation_warnings = []
        field_errors = {}
        missing_required_fields = []
        invalid_data_types = {}
        field_length_violations = {}
        value_set_violations = {}
        
        # Validate payload structure
        if not isinstance(payload, dict):
            validation_errors.append("Payload must be a JSON object")
            return ValidatePayloadResponse(
                is_valid=False,
                validation_errors=validation_errors,
                validated_at=datetime.utcnow()
            )
        
        # Extract items if present
        items = payload.get('items', [payload])
        
        for idx, item in enumerate(items):
            # Check required fields
            for field in template.required_fields:
                oracle_path = template.field_mappings.get(field)
                if oracle_path:
                    value = OraclePayloadGenerator._get_value_by_path(item, oracle_path)
                    if value is None or value == '':
                        missing_required_fields.append(f"Item {idx}: {oracle_path}")
            
            # Validate field lengths
            if strict_validation and template.field_max_lengths:
                for csv_field, oracle_path in template.field_mappings.items():
                    max_length = template.field_max_lengths.get(csv_field)
                    if max_length:
                        value = OraclePayloadGenerator._get_value_by_path(item, oracle_path)
                        if value and len(str(value)) > max_length:
                            field_length_violations[f"{oracle_path} (Item {idx})"] = {
                                "current_length": len(str(value)),
                                "max_length": max_length
                            }
            
            # Validate value sets
            if strict_validation and template.value_set_validations:
                for csv_field, valid_values in template.value_set_validations.items():
                    oracle_path = template.field_mappings.get(csv_field)
                    if oracle_path:
                        value = OraclePayloadGenerator._get_value_by_path(item, oracle_path)
                        if value and value not in valid_values:
                            if oracle_path not in value_set_violations:
                                value_set_violations[oracle_path] = []
                            value_set_violations[oracle_path].append(f"Item {idx}: '{value}' not in {valid_values}")
        
        # Determine if valid
        is_valid = (
            len(validation_errors) == 0 and
            len(missing_required_fields) == 0 and
            (not strict_validation or (len(field_length_violations) == 0 and len(value_set_violations) == 0))
        )
        
        return ValidatePayloadResponse(
            is_valid=is_valid,
            validation_errors=validation_errors,
            validation_warnings=validation_warnings,
            field_errors=field_errors,
            missing_required_fields=missing_required_fields,
            invalid_data_types=invalid_data_types,
            field_length_violations=field_length_violations,
            value_set_violations=value_set_violations,
            validated_at=datetime.utcnow()
        )
    
    # ========================================================================
    # Payload Preview
    # ========================================================================
    
    @staticmethod
    def preview_payload(
        db: Session,
        dataset_id: UUID,
        template_id: UUID,
        preview_count: int = 5,
        include_validation: bool = True
    ) -> PreviewPayloadResponse:
        """
        Preview payload transformation
        
        Args:
            db: Database session
            dataset_id: Dataset ID
            template_id: Template ID
            preview_count: Number of records to preview
            include_validation: Include validation in preview
            
        Returns:
            PreviewPayloadResponse
        """
        # Generate payload for preview records
        result = OraclePayloadGenerator.generate_payload(
            db=db,
            dataset_id=dataset_id,
            template_id=template_id,
            start_row=0,
            end_row=preview_count,
            validate_before_generate=include_validation
        )
        
        # Get dataset total
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        csv_data = OraclePayloadGenerator._load_csv_from_dataset(dataset)
        total_records = len(csv_data)
        
        # Calculate field coverage
        field_coverage = {}
        if result.payload and result.payload.get('items'):
            items = result.payload['items']
            for item in items:
                OraclePayloadGenerator._calculate_field_coverage(item, field_coverage, len(items))
        
        return PreviewPayloadResponse(
            total_records_in_dataset=total_records,
            preview_count=len(result.payload.get('items', [])) if result.payload else 0,
            sample_payloads=result.payload.get('items', []) if result.payload else [],
            validation_summary=result.validation_summary,
            field_coverage=field_coverage,
            previewed_at=datetime.utcnow()
        )
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    @staticmethod
    def _load_csv_from_dataset(dataset: Dataset) -> pd.DataFrame:
        """Load CSV data from dataset file"""
        # Get file path from dataset
        file_path = dataset.file.file_path if dataset.file else None
        
        if not file_path:
            raise ValueError("Dataset has no associated file")
        
        # Load CSV
        df = pd.read_csv(file_path)
        
        return df
    
    @staticmethod
    def _get_value_by_path(data: Dict[str, Any], path: str) -> Any:
        """
        Get value from nested dictionary using path
        
        Example: "SupplierSites[0].SupplierAddress.City"
        """
        import re
        
        parts = re.split(r'\.|\[|\]', path)
        parts = [p for p in parts if p]  # Remove empty strings
        
        current = data
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list):
                try:
                    idx = int(part)
                    current = current[idx] if idx < len(current) else None
                except (ValueError, IndexError):
                    return None
            else:
                return None
            
            if current is None:
                return None
        
        return current
    
    @staticmethod
    def _calculate_field_coverage(
        item: Dict[str, Any],
        coverage: Dict[str, int],
        total_items: int,
        prefix: str = ""
    ):
        """Recursively calculate field coverage percentage"""
        for key, value in item.items():
            field_path = f"{prefix}.{key}" if prefix else key
            
            if value is not None and value != '':
                if field_path not in coverage:
                    coverage[field_path] = 0
                coverage[field_path] += 1
            
            if isinstance(value, dict):
                OraclePayloadGenerator._calculate_field_coverage(
                    value, coverage, total_items, field_path
                )
            elif isinstance(value, list) and value and isinstance(value[0], dict):
                OraclePayloadGenerator._calculate_field_coverage(
                    value[0], coverage, total_items, f"{field_path}[0]"
                )
        
        # Convert counts to percentages
        for field in coverage:
            if isinstance(coverage[field], int):
                coverage[field] = int((coverage[field] / total_items) * 100) if total_items > 0 else 0
