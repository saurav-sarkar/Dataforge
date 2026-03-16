"""
Oracle Template Service
Business logic for Oracle payload template management
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import or_
from fastapi import HTTPException, status
import logging
import json

from src.models.oracle_models import OraclePayloadTemplate, OracleAPIConfig
from schemas.oracle_template_schemas import (
    OraclePayloadTemplateCreate,
    OraclePayloadTemplateUpdate,
    ValidateTemplateResponse,
    PreviewTemplateResponse
)

logger = logging.getLogger(__name__)


class OracleTemplateService:
    """Service for managing Oracle payload templates"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # CRUD Operations
    # ========================================================================
    
    @staticmethod
    def create_template(
        db: Session,
        template: OraclePayloadTemplateCreate,
        user_id: str
    ) -> OraclePayloadTemplate:
        """
        Create a new Oracle payload template
        
        Args:
            db: Database session
            template: Template data
            user_id: User creating the template
            
        Returns:
            Created OraclePayloadTemplate
        """
        # Verify Oracle config exists
        config = db.query(OracleAPIConfig).filter(
            OracleAPIConfig.id == template.oracle_api_config_id
        ).first()
        
        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Oracle API Config '{template.oracle_api_config_id}' not found"
            )
        
        # Check for duplicate
        existing = db.query(OraclePayloadTemplate).filter(
            OraclePayloadTemplate.entity_type == template.entity_type,
            OraclePayloadTemplate.oracle_cloud_version == template.oracle_cloud_version,
            OraclePayloadTemplate.rest_api_version == template.rest_api_version,
            OraclePayloadTemplate.template_name == template.template_name
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Template '{template.template_name}' for {template.entity_type} "
                       f"(version {template.oracle_cloud_version}/{template.rest_api_version}) already exists"
            )
        
        # Validate template structure
        validation_result = OracleTemplateService._validate_template_structure(
            template.payload_template,
            template.field_mappings
        )
        
        if not validation_result['valid']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid template structure: {', '.join(validation_result['errors'])}"
            )
        
        # Create template
        db_template = OraclePayloadTemplate(
            **template.model_dump(exclude_unset=True),
            created_by=user_id,
            updated_by=user_id
        )
        
        db.add(db_template)
        db.commit()
        db.refresh(db_template)
        
        logger.info(f"Created template: {db_template.template_name} (ID: {db_template.id})")
        
        return db_template
    
    @staticmethod
    def get_template(db: Session, template_id: UUID) -> Optional[OraclePayloadTemplate]:
        """Get template by ID"""
        return db.query(OraclePayloadTemplate).filter(
            OraclePayloadTemplate.id == template_id
        ).first()
    
    @staticmethod
    def get_template_or_404(db: Session, template_id: UUID) -> OraclePayloadTemplate:
        """Get template by ID or raise 404"""
        template = OracleTemplateService.get_template(db, template_id)
        if not template:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Template with ID '{template_id}' not found"
            )
        return template
    
    @staticmethod
    def list_templates(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        entity_type: Optional[str] = None,
        oracle_cloud_version: Optional[str] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None
    ) -> tuple[List[OraclePayloadTemplate], int]:
        """List templates with filtering"""
        query = db.query(OraclePayloadTemplate)
        
        # Apply filters
        if entity_type:
            query = query.filter(OraclePayloadTemplate.entity_type == entity_type.upper())
        
        if oracle_cloud_version:
            query = query.filter(OraclePayloadTemplate.oracle_cloud_version == oracle_cloud_version)
        
        if is_active is not None:
            query = query.filter(OraclePayloadTemplate.is_active == is_active)
        
        if search:
            search_filter = or_(
                OraclePayloadTemplate.template_name.ilike(f"%{search}%"),
                OraclePayloadTemplate.description.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)
        
        # Get total count
        total = query.count()
        
        # Get paginated results
        templates = query.order_by(
            OraclePayloadTemplate.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        return templates, total
    
    @staticmethod
    def update_template(
        db: Session,
        template_id: UUID,
        template_update: OraclePayloadTemplateUpdate,
        user_id: str
    ) -> OraclePayloadTemplate:
        """Update a template"""
        template = OracleTemplateService.get_template_or_404(db, template_id)
        
        # Get update data
        update_data = template_update.model_dump(exclude_unset=True, exclude_none=True)
        
        # If payload_template or field_mappings are being updated, validate
        if 'payload_template' in update_data or 'field_mappings' in update_data:
            payload_template = update_data.get('payload_template', template.payload_template)
            field_mappings = update_data.get('field_mappings', template.field_mappings)
            
            validation_result = OracleTemplateService._validate_template_structure(
                payload_template,
                field_mappings
            )
            
            if not validation_result['valid']:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid template structure: {', '.join(validation_result['errors'])}"
                )
        
        # Update fields
        for field, value in update_data.items():
            setattr(template, field, value)
        
        template.updated_by = user_id
        
        db.commit()
        db.refresh(template)
        
        logger.info(f"Updated template: {template.template_name} (ID: {template.id})")
        
        return template
    
    @staticmethod
    def delete_template(db: Session, template_id: UUID) -> bool:
        """Delete a template"""
        template = OracleTemplateService.get_template_or_404(db, template_id)
        
        db.delete(template)
        db.commit()
        
        logger.info(f"Deleted template: {template.template_name} (ID: {template.id})")
        
        return True
    
    # ========================================================================
    # Template Validation
    # ========================================================================
    
    @staticmethod
    def validate_template(
        db: Session,
        template_id: UUID,
        sample_data: Dict[str, Any],
        validate_oracle_rules: bool = True
    ) -> ValidateTemplateResponse:
        """
        Validate a template against sample data
        
        Args:
            db: Database session
            template_id: Template ID
            sample_data: Sample CSV row data
            validate_oracle_rules: Whether to validate against Oracle field rules
            
        Returns:
            ValidateTemplateResponse
        """
        template = OracleTemplateService.get_template_or_404(db, template_id)
        
        validation_errors = []
        validation_warnings = []
        missing_required_fields = []
        invalid_field_values = {}
        field_length_violations = {}
        
        # Check required fields are in sample data
        for field in template.required_fields:
            if field not in sample_data or not sample_data[field]:
                missing_required_fields.append(field)
        
        # Validate field values if Oracle rules are provided
        if validate_oracle_rules and template.value_set_validations:
            for field, valid_values in template.value_set_validations.items():
                if field in sample_data and sample_data[field]:
                    if sample_data[field] not in valid_values:
                        invalid_field_values[field] = f"Value '{sample_data[field]}' not in valid set: {valid_values}"
        
        # Validate field lengths
        if validate_oracle_rules and template.field_max_lengths:
            for field, max_length in template.field_max_lengths.items():
                if field in sample_data and sample_data[field]:
                    value_length = len(str(sample_data[field]))
                    if value_length > max_length:
                        field_length_violations[field] = {
                            "current_length": value_length,
                            "max_length": max_length
                        }
        
        # Try to generate payload
        generated_payload = None
        try:
            from services.oracle_field_mapper import OracleFieldMapper
            mapper = OracleFieldMapper(template)
            generated_payload = mapper.map_data_to_payload(sample_data)
        except Exception as e:
            validation_errors.append(f"Failed to generate payload: {str(e)}")
        
        # Determine if valid
        is_valid = (
            len(validation_errors) == 0 and
            len(missing_required_fields) == 0 and
            len(invalid_field_values) == 0
        )
        
        return ValidateTemplateResponse(
            is_valid=is_valid,
            validation_errors=validation_errors,
            validation_warnings=validation_warnings,
            missing_required_fields=missing_required_fields,
            invalid_field_values=invalid_field_values,
            field_length_violations=field_length_violations,
            generated_payload=generated_payload
        )
    
    # ========================================================================
    # Template Preview
    # ========================================================================
    
    @staticmethod
    def preview_template(
        db: Session,
        template_id: UUID,
        sample_data: List[Dict[str, Any]],
        include_validation: bool = True
    ) -> PreviewTemplateResponse:
        """
        Preview payload generation with sample data
        
        Args:
            db: Database session
            template_id: Template ID
            sample_data: List of sample CSV rows (max 10)
            include_validation: Include validation in preview
            
        Returns:
            PreviewTemplateResponse
        """
        template = OracleTemplateService.get_template_or_404(db, template_id)
        
        from services.oracle_field_mapper import OracleFieldMapper
        
        generated_payloads = []
        errors = []
        warnings = []
        validation_summary = None
        
        # Limit to 10 samples
        sample_data = sample_data[:10]
        
        # Generate payloads for each sample
        mapper = OracleFieldMapper(template)
        
        for idx, row_data in enumerate(sample_data):
            try:
                payload = mapper.map_data_to_payload(row_data)
                generated_payloads.append(payload)
            except Exception as e:
                errors.append(f"Row {idx + 1}: {str(e)}")
        
        # Include validation summary if requested
        if include_validation and sample_data:
            valid_count = 0
            invalid_count = 0
            
            for row_data in sample_data:
                validation_result = OracleTemplateService.validate_template(
                    db, template_id, row_data, validate_oracle_rules=True
                )
                if validation_result.is_valid:
                    valid_count += 1
                else:
                    invalid_count += 1
            
            validation_summary = {
                "total_samples": len(sample_data),
                "valid_count": valid_count,
                "invalid_count": invalid_count,
                "validation_rate": (valid_count / len(sample_data)) * 100 if sample_data else 0
            }
        
        return PreviewTemplateResponse(
            total_records=len(sample_data),
            generated_payloads=generated_payloads,
            validation_summary=validation_summary,
            errors=errors,
            warnings=warnings
        )
    
    # ========================================================================
    # Query by Entity
    # ========================================================================
    
    @staticmethod
    def get_templates_by_entity(
        db: Session,
        entity_type: str,
        oracle_cloud_version: Optional[str] = None
    ) -> List[OraclePayloadTemplate]:
        """Get all templates for a specific entity type"""
        query = db.query(OraclePayloadTemplate).filter(
            OraclePayloadTemplate.entity_type == entity_type.upper(),
            OraclePayloadTemplate.is_active == True
        )
        
        if oracle_cloud_version:
            query = query.filter(
                OraclePayloadTemplate.oracle_cloud_version == oracle_cloud_version
            )
        
        return query.order_by(OraclePayloadTemplate.created_at.desc()).all()
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    @staticmethod
    def _validate_template_structure(
        payload_template: Dict[str, Any],
        field_mappings: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Validate template structure
        
        Returns:
            {
                'valid': bool,
                'errors': List[str]
            }
        """
        errors = []
        
        # Check payload_template is valid JSON structure
        if not isinstance(payload_template, dict):
            errors.append("payload_template must be a JSON object")
        
        # Check field_mappings is valid
        if not isinstance(field_mappings, dict):
            errors.append("field_mappings must be a JSON object")
        
        # Check all field_mapping values are strings
        for key, value in field_mappings.items():
            if not isinstance(value, str):
                errors.append(f"field_mapping for '{key}' must be a string path")
        
        # Check for placeholder variables in template
        template_str = json.dumps(payload_template)
        placeholders = OracleTemplateService._extract_placeholders(template_str)
        
        # Check all placeholders have mappings
        for placeholder in placeholders:
            if placeholder not in field_mappings:
                errors.append(f"Placeholder '${{{placeholder}}}' in template has no field mapping")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    @staticmethod
    def _extract_placeholders(template_str: str) -> List[str]:
        """Extract placeholder variables from template string"""
        import re
        # Find all ${variable_name} patterns
        pattern = r'\$\{([a-zA-Z0-9_]+)\}'
        matches = re.findall(pattern, template_str)
        return list(set(matches))  # Unique placeholders
