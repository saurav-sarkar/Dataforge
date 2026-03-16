"""
DFSecure — EBS Import Endpoints
Oracle EBS user-responsibility import and Fusion role mapping.
"""

import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.services.ebs_import_service import EBSImportService
from src.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ebs", tags=["EBS Import"])


class MappingCreateInput(BaseModel):
    ebs_responsibility_name: str
    ebs_responsibility_key: Optional[str] = None
    fusion_role_code: Optional[str] = None
    mapping_status: str = "MAPPED"
    notes: Optional[str] = None


class MappingResponse(BaseModel):
    id: str
    ebs_responsibility_name: str
    ebs_responsibility_key: Optional[str]
    fusion_role_code: Optional[str]
    mapping_status: str
    confidence: Optional[float]
    notes: Optional[str]
    created_at: Optional[str]


def _to_response(m) -> dict:
    return {
        "id": m.id,
        "ebs_responsibility_name": m.ebs_responsibility_name,
        "ebs_responsibility_key": m.ebs_responsibility_key,
        "fusion_role_code": m.fusion_role_code,
        "mapping_status": m.mapping_status,
        "confidence": m.confidence,
        "notes": m.notes,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


@router.get("/mappings")
def list_mappings(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List EBS → Fusion role mappings."""
    svc = EBSImportService(db)
    items, total = svc.list_mappings(skip, limit)
    return {"items": [_to_response(m) for m in items], "total": total}


@router.post("/mappings", response_model=MappingResponse)
def create_mapping(data: MappingCreateInput, db: Session = Depends(get_db)):
    """Create or update an EBS → Fusion role mapping."""
    svc = EBSImportService(db)
    mapping = svc.create_or_update_mapping(data.model_dump())
    db.commit()
    return _to_response(mapping)


@router.post("/mappings/seed")
def seed_mappings(db: Session = Depends(get_db)):
    """Seed default EBS → Fusion mappings from JSON data."""
    try:
        import os
        seed_path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "seed_data", "ebs_to_fusion_mappings.json")
        with open(seed_path) as f:
            seed_data = json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Seed data file not found")

    svc = EBSImportService(db)
    result = svc.seed_mappings(seed_data)

    AuditService(db).log(
        user_id=None,
        action="EBS_MAPPINGS_SEEDED",
        resource_type="ebs_role_mapping",
        detail=result,
    )
    db.commit()
    return result


@router.post("/upload")
async def upload_ebs_extract(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload EBS user-responsibility extract (CSV) and parse."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files supported")

    content = (await file.read()).decode("utf-8")
    svc = EBSImportService(db)
    records = svc.parse_ebs_extract(content)

    if not records:
        raise HTTPException(status_code=400, detail="No records found in CSV. Expected columns: RESPONSIBILITY_NAME, RESPONSIBILITY_KEY, USER_NAME")

    # Auto-create UNMAPPED entries for new responsibilities
    new_resps = 0
    for r in records:
        key = r.get("ebs_responsibility_key") or r.get("ebs_responsibility_name")
        existing = (
            db.query(EBSImportService).filter(False).first()  # placeholder
        )
        # Just use the service
        from src.models.ebs_role_mapping import DFSecureEBSRoleMapping
        existing = db.query(DFSecureEBSRoleMapping).filter(
            (DFSecureEBSRoleMapping.ebs_responsibility_key == key) |
            (DFSecureEBSRoleMapping.ebs_responsibility_name == r["ebs_responsibility_name"])
        ).first()
        if not existing:
            svc.create_or_update_mapping({
                "ebs_responsibility_name": r["ebs_responsibility_name"],
                "ebs_responsibility_key": r.get("ebs_responsibility_key"),
                "mapping_status": "UNMAPPED",
            })
            new_resps += 1

    db.commit()

    return {
        "filename": file.filename,
        "total_records": len(records),
        "unique_users": len({r["username"] for r in records if r.get("username")}),
        "unique_responsibilities": len({r["ebs_responsibility_key"] or r["ebs_responsibility_name"] for r in records}),
        "new_responsibilities_created": new_resps,
        "records": records[:50],  # Preview first 50
    }


@router.post("/generate-plan")
async def generate_plan(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Generate a provisioning plan from EBS extract."""
    content = (await file.read()).decode("utf-8")
    svc = EBSImportService(db)
    records = svc.parse_ebs_extract(content)

    if not records:
        raise HTTPException(status_code=400, detail="No records found")

    plan = svc.generate_plan(records)
    return plan


@router.post("/ai-suggest")
async def ai_suggest_mapping(
    ebs_responsibility_name: str,
    db: Session = Depends(get_db),
):
    """AI-suggest a Fusion role for an unmapped EBS responsibility."""
    svc = EBSImportService(db)
    result = await svc.ai_suggest_mapping(ebs_responsibility_name)

    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])

    # Optionally save the suggestion
    if result.get("suggested_fusion_role_code"):
        svc.create_or_update_mapping({
            "ebs_responsibility_name": ebs_responsibility_name,
            "fusion_role_code": result["suggested_fusion_role_code"],
            "mapping_status": "AI_SUGGESTED",
            "confidence": result.get("confidence"),
            "notes": result.get("reasoning"),
        })
        db.commit()

    return result
