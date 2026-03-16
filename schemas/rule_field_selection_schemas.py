"""
Pydantic schemas for Rule Field Selections.

Users must explicitly map rule fields to source table columns
before TRANSFORMATION mode execution is allowed.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


class RuleRequiredField(BaseModel):
    """A field that a rule handler expects."""
    field_key: str = Field(..., description="Config key (e.g. 'source_field', 'target_field')")
    field_label: str = Field(..., description="Human-readable label")
    current_value: Optional[str] = Field(None, description="Current value from rule config")
    is_multi: bool = Field(False, description="True if field accepts a list of columns")


class RuleRequiredFieldsResponse(BaseModel):
    """Fields a rule handler expects from config."""
    rule_id: UUID
    rule_code: str
    rule_name: str
    required_fields: List[RuleRequiredField]


class FieldSuggestion(BaseModel):
    """Auto-suggested mapping from thesaurus."""
    field_key: str = Field(..., description="Config key (e.g. 'source_field')")
    suggested_column: Optional[str] = Field(None, description="Suggested source column")
    all_candidates: List[str] = Field(default_factory=list, description="All matching columns via thesaurus")
    confidence: str = Field("low", description="Suggestion confidence: high/medium/low")


class FieldSuggestionsResponse(BaseModel):
    """Auto-suggestions from thesaurus for a rule + source table."""
    rule_id: UUID
    source_table_id: UUID
    suggestions: List[FieldSuggestion]


class RuleFieldSelectionCreate(BaseModel):
    """Create or update a rule field selection."""
    project_id: UUID
    rule_id: UUID
    source_table_id: UUID
    field_mappings: Dict[str, Any] = Field(default_factory=dict)
    is_confirmed: bool = False


class RuleFieldSelectionResponse(BaseModel):
    """Rule field selection response."""
    id: UUID
    project_id: UUID
    rule_id: UUID
    source_table_id: UUID
    field_mappings: Dict[str, Any]
    is_confirmed: bool
    auto_suggestions: Optional[Dict[str, Any]] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SourceColumnInfo(BaseModel):
    """Info about a source table column."""
    name: str
    position: Optional[int] = None
    data_type: Optional[str] = None
