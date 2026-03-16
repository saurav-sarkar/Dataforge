"""
Oracle Payload Template Schemas
Pydantic models for Oracle payload template validation
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID


# ============================================================================
# Oracle Payload Template Schemas
# ============================================================================

class OraclePayloadTemplateBase(BaseModel):
    """Base schema for Oracle Payload Template"""
    template_name: str = Field(..., max_length=200, description="Template name")
    oracle_api_config_id: UUID = Field(..., description="Oracle API Config ID")
    
    # Version Tracking
    oracle_cloud_version: str = Field(..., max_length=50, description="Oracle Cloud Version")
    rest_api_version: str = Field(..., max_length=50, description="REST API Version")
    
    # Entity Hierarchy
    entity_type: str = Field(..., max_length=100, description="SUPPLIER, CUSTOMER, ITEM, etc.")
    sub_entity_type: Optional[str] = Field(None, max_length=100, description="SITE, CONTACT, etc.")
    
    # Payload Structure
    payload_template: Dict[str, Any] = Field(..., description="Oracle JSON payload template")
    sample_payload: Optional[Dict[str, Any]] = Field(None, description="Example filled payload")
    
    # Field Mappings
    field_mappings: Dict[str, str] = Field(
        ..., 
        description="CSV column to Oracle JSON path mappings",
        examples=[{
            "supplier_name": "Supplier",
            "tax_id": "TaxpayerId",
            "site_name": "SupplierSites[0].SupplierSiteName"
        }]
    )
    
    # Validation
    required_fields: List[str] = Field(..., description="Required fields for this template")
    optional_fields: Optional[List[str]] = Field(None, description="Optional fields")
    conditional_fields: Optional[Dict[str, Any]] = Field(
        None, 
        description="Fields required based on conditions",
        examples=[{
            "bank_account_number": {
                "condition": "payment_method == 'EFT'",
                "required": True
            }
        }]
    )
    default_values: Optional[Dict[str, Any]] = Field(
        None,
        description="Default values for fields",
        examples=[{
            "SupplierType": "VENDOR",
            "TaxOrganizationType": "CORPORATION"
        }]
    )
    
    # Oracle-Specific Rules
    field_max_lengths: Optional[Dict[str, int]] = Field(
        None,
        description="Oracle field size limits",
        examples=[{
            "Supplier": 360,
            "TaxpayerId": 30,
            "EmailAddress": 2000
        }]
    )
    field_data_types: Optional[Dict[str, str]] = Field(
        None,
        description="Expected data types",
        examples=[{
            "Supplier": "string",
            "TaxpayerId": "string",
            "PurchasingSiteFlag": "boolean"
        }]
    )
    value_set_validations: Optional[Dict[str, List[str]]] = Field(
        None,
        description="Valid values per field",
        examples=[{
            "SupplierType": ["VENDOR", "CONTRACTOR", "EMPLOYEE"],
            "SitePurpose": ["ORDERING", "PAY", "RFQ"]
        }]
    )
    
    # Compatibility
    min_api_version: Optional[str] = Field(None, max_length=50, description="Minimum API version required")
    max_api_version: Optional[str] = Field(None, max_length=50, description="Maximum API version supported")
    deprecated_fields: Optional[List[str]] = Field(None, description="Deprecated fields")
    new_fields_in_version: Optional[Dict[str, str]] = Field(
        None,
        description="New fields introduced in specific API versions",
        examples=[{
            "12.0.0.0": "NewField1",
            "20.1.0.0": "NewField2"
        }]
    )
    
    # Template Metadata
    description: Optional[str] = Field(None, description="Template description")
    documentation_url: Optional[str] = Field(None, max_length=500)
    
    @field_validator('entity_type')
    @classmethod
    def validate_entity_type(cls, v):
        """Validate entity type"""
        valid_types = ['SUPPLIER', 'CUSTOMER', 'ITEM', 'INVOICE', 'PURCHASE_ORDER', 
                      'SALES_ORDER', 'PAYMENT', 'RECEIPT', 'JOURNAL']
        if v.upper() not in valid_types:
            raise ValueError(f"Entity type must be one of: {', '.join(valid_types)}")
        return v.upper()


class OraclePayloadTemplateCreate(OraclePayloadTemplateBase):
    """Schema for creating Oracle Payload Template"""
    pass


class OraclePayloadTemplateUpdate(BaseModel):
    """Schema for updating Oracle Payload Template"""
    template_name: Optional[str] = Field(None, max_length=200)
    oracle_cloud_version: Optional[str] = Field(None, max_length=50)
    rest_api_version: Optional[str] = Field(None, max_length=50)
    entity_type: Optional[str] = Field(None, max_length=100)
    sub_entity_type: Optional[str] = Field(None, max_length=100)
    payload_template: Optional[Dict[str, Any]] = None
    sample_payload: Optional[Dict[str, Any]] = None
    field_mappings: Optional[Dict[str, str]] = None
    required_fields: Optional[List[str]] = None
    optional_fields: Optional[List[str]] = None
    conditional_fields: Optional[Dict[str, Any]] = None
    default_values: Optional[Dict[str, Any]] = None
    field_max_lengths: Optional[Dict[str, int]] = None
    field_data_types: Optional[Dict[str, str]] = None
    value_set_validations: Optional[Dict[str, List[str]]] = None
    min_api_version: Optional[str] = Field(None, max_length=50)
    max_api_version: Optional[str] = Field(None, max_length=50)
    deprecated_fields: Optional[List[str]] = None
    new_fields_in_version: Optional[Dict[str, str]] = None
    description: Optional[str] = None
    documentation_url: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class OraclePayloadTemplateResponse(OraclePayloadTemplateBase):
    """Schema for Oracle Payload Template response"""
    id: UUID
    is_active: bool
    created_at: datetime
    created_by: str
    updated_at: datetime
    updated_by: str
    
    class Config:
        from_attributes = True


class OraclePayloadTemplateList(BaseModel):
    """Schema for list of Oracle Payload Templates"""
    templates: List[OraclePayloadTemplateResponse]
    total: int
    skip: int
    limit: int


# ============================================================================
# Template Validation Schemas
# ============================================================================

class ValidateTemplateRequest(BaseModel):
    """Schema for validating a template"""
    sample_data: Dict[str, Any] = Field(..., description="Sample CSV row data")
    validate_oracle_rules: Optional[bool] = Field(True, description="Validate against Oracle field rules")


class ValidateTemplateResponse(BaseModel):
    """Schema for template validation result"""
    is_valid: bool
    validation_errors: List[str] = Field(default_factory=list)
    validation_warnings: List[str] = Field(default_factory=list)
    missing_required_fields: List[str] = Field(default_factory=list)
    invalid_field_values: Dict[str, str] = Field(default_factory=dict)
    field_length_violations: Dict[str, Dict[str, int]] = Field(default_factory=dict)
    generated_payload: Optional[Dict[str, Any]] = None


# ============================================================================
# Template Preview Schemas
# ============================================================================

class PreviewTemplateRequest(BaseModel):
    """Schema for previewing template transformation"""
    sample_data: List[Dict[str, Any]] = Field(
        ..., 
        description="Sample CSV rows",
        max_length=10
    )
    include_validation: Optional[bool] = Field(True, description="Include validation in preview")


class PreviewTemplateResponse(BaseModel):
    """Schema for template preview result"""
    total_records: int
    generated_payloads: List[Dict[str, Any]]
    validation_summary: Optional[Dict[str, Any]] = None
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


# ============================================================================
# Pre-configured Template Examples
# ============================================================================

class TemplateExamples:
    """Pre-configured template examples for common Oracle entities"""
    
    SUPPLIER_TEMPLATE = {
        "template_name": "Oracle Fusion Supplier with Sites and Contacts",
        "entity_type": "SUPPLIER",
        "payload_template": {
            "Supplier": "${supplier_name}",
            "TaxOrganizationType": "${tax_org_type}",
            "TaxpayerId": "${tax_id}",
            "SupplierType": "${supplier_type}",
            "SupplierSites": [
                {
                    "SupplierSiteName": "${site_name}",
                    "PurchasingSiteFlag": True,
                    "PaySiteFlag": "${is_pay_site}",
                    "SupplierAddress": {
                        "AddressLine1": "${address_line_1}",
                        "City": "${city}",
                        "State": "${state}",
                        "PostalCode": "${postal_code}",
                        "Country": "${country}"
                    },
                    "SupplierSiteContacts": [
                        {
                            "FirstName": "${contact_first_name}",
                            "LastName": "${contact_last_name}",
                            "EmailAddress": "${contact_email}",
                            "PhoneNumber": "${contact_phone}"
                        }
                    ]
                }
            ]
        },
        "field_mappings": {
            "supplier_name": "Supplier",
            "tax_id": "TaxpayerId",
            "supplier_type": "SupplierType",
            "site_name": "SupplierSites[0].SupplierSiteName",
            "address_line_1": "SupplierSites[0].SupplierAddress.AddressLine1",
            "city": "SupplierSites[0].SupplierAddress.City",
            "state": "SupplierSites[0].SupplierAddress.State",
            "postal_code": "SupplierSites[0].SupplierAddress.PostalCode",
            "country": "SupplierSites[0].SupplierAddress.Country",
            "contact_first_name": "SupplierSites[0].SupplierSiteContacts[0].FirstName",
            "contact_last_name": "SupplierSites[0].SupplierSiteContacts[0].LastName",
            "contact_email": "SupplierSites[0].SupplierSiteContacts[0].EmailAddress",
            "contact_phone": "SupplierSites[0].SupplierSiteContacts[0].PhoneNumber"
        },
        "required_fields": [
            "supplier_name", "tax_id", "site_name", "address_line_1", 
            "city", "state", "postal_code", "country",
            "contact_first_name", "contact_last_name", "contact_email"
        ],
        "optional_fields": ["contact_phone", "supplier_type"],
        "default_values": {
            "SupplierType": "VENDOR",
            "TaxOrganizationType": "CORPORATION"
        }
    }
