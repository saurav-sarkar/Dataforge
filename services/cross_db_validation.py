"""
Cross-Database Validation Helpers

Application-level referential integrity for UUID references that span
Platform DB and Client Data DB. PostgreSQL cannot enforce FK constraints
across databases, so these helpers validate references before writes.
"""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.models.platform_models import Project
from src.models.organization_models import EntityType, ERPModule, OperatingCompany


def validate_project_exists(platform_db: Session, project_id: UUID) -> Project:
    """Validate that a project exists in Platform DB."""
    project = platform_db.get(Project, str(project_id))
    if not project:
        raise HTTPException(404, f"Project {project_id} not found")
    return project


def validate_entity_type_exists(platform_db: Session, entity_type_id: UUID) -> EntityType:
    """Validate that an entity type exists in Platform DB."""
    entity = platform_db.get(EntityType, str(entity_type_id))
    if not entity:
        raise HTTPException(404, f"EntityType {entity_type_id} not found")
    return entity


def validate_erp_module_exists(platform_db: Session, erp_module_id: UUID) -> ERPModule:
    """Validate that an ERP module exists in Platform DB."""
    module = platform_db.get(ERPModule, str(erp_module_id))
    if not module:
        raise HTTPException(404, f"ERPModule {erp_module_id} not found")
    return module


def validate_operating_company_exists(platform_db: Session, opco_id: UUID) -> OperatingCompany:
    """Validate that an operating company exists in Platform DB."""
    opco = platform_db.get(OperatingCompany, str(opco_id))
    if not opco:
        raise HTTPException(404, f"OperatingCompany {opco_id} not found")
    return opco
