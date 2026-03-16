"""
API Endpoints for Rule Field Selections.

Users must explicitly select which source columns each rule targets
before TRANSFORMATION mode is allowed.

Location: api/v1/endpoints/rule_field_selections.py
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session

from src.core.database import get_db
from api.dependencies import get_client_data_session

from schemas.rule_field_selection_schemas import (
    RuleRequiredFieldsResponse,
    FieldSuggestionsResponse,
    RuleFieldSelectionCreate,
    RuleFieldSelectionResponse,
    SourceColumnInfo,
)
from services.rule_field_selection_service import RuleFieldSelectionService

import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/rule-field-selections",
    tags=["Rule Field Selections"],
)


@router.get(
    "/required-fields/{rule_id}",
    response_model=RuleRequiredFieldsResponse,
    summary="Get required fields for a rule",
)
def get_required_fields(
    rule_id: UUID,
    db: Session = Depends(get_db),
):
    """Returns the fields the handler expects from the rule config."""
    svc = RuleFieldSelectionService(db)
    result = svc.get_required_fields(rule_id)
    return result


@router.get(
    "/suggestions",
    response_model=FieldSuggestionsResponse,
    summary="Get auto-suggested field mappings",
)
def get_suggestions(
    rule_id: UUID = Query(..., description="Rule ID"),
    source_table_id: UUID = Query(..., description="Source table ID"),
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Returns thesaurus-based suggestions for field mappings."""
    svc = RuleFieldSelectionService(db, clientdata_db)
    result = svc.get_suggestions(rule_id, source_table_id)
    return result


@router.get(
    "/source-columns/{source_table_id}",
    response_model=List[SourceColumnInfo],
    summary="Get source table column names",
)
def get_source_columns(
    source_table_id: UUID,
    clientdata_db: Session = Depends(get_client_data_session),
    db: Session = Depends(get_db),
):
    """Returns list of actual column names from the source table."""
    svc = RuleFieldSelectionService(db, clientdata_db)
    return svc.get_source_columns(source_table_id)


@router.put(
    "/",
    response_model=RuleFieldSelectionResponse,
    summary="Create or update a field selection",
)
def upsert_selection(
    body: RuleFieldSelectionCreate,
    db: Session = Depends(get_db),
    clientdata_db: Session = Depends(get_client_data_session),
):
    """Creates or updates a field selection. Set is_confirmed=true to allow TRANSFORMATION."""
    svc = RuleFieldSelectionService(db, clientdata_db)
    return svc.upsert_selection(
        project_id=body.project_id,
        rule_id=body.rule_id,
        source_table_id=body.source_table_id,
        field_mappings=body.field_mappings,
        is_confirmed=body.is_confirmed,
    )


@router.get(
    "/{project_id}/{source_table_id}",
    response_model=List[RuleFieldSelectionResponse],
    summary="List field selections for a project + source table",
)
def list_selections(
    project_id: UUID,
    source_table_id: UUID,
    db: Session = Depends(get_db),
):
    """Returns all field selections for this project + source table."""
    svc = RuleFieldSelectionService(db)
    return svc.list_selections(project_id, source_table_id)
