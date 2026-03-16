"""
DFSecure — Data Security Policy Template Endpoints
Read-only templates for Oracle Fusion data security policies.
"""
from fastapi import APIRouter, Query

from src.services.data_security_template_service import DataSecurityTemplateService

router = APIRouter(prefix="/data-security-templates", tags=["data-security-templates"])


@router.get("")
def list_templates(
    module: str | None = None,
    security_context: str | None = None,
):
    """List all data security policy templates."""
    templates = DataSecurityTemplateService.list_templates(module, security_context)
    return {"items": templates, "total": len(templates)}


@router.get("/contexts")
def list_security_contexts():
    """List distinct security context types."""
    contexts = DataSecurityTemplateService.get_security_contexts()
    return {"items": contexts}


@router.get("/for-role/{role_code}")
def get_templates_for_role(role_code: str):
    """Get all templates applicable to a specific role."""
    templates = DataSecurityTemplateService.get_for_role(role_code)
    return {"items": templates, "total": len(templates)}
