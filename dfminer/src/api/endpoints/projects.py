"""
DFMiner — Projects Endpoint (read-only)
Lists DASM projects for DFMiner's project context selector.
"""
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from src.core.auth import get_current_user_id
from src.core.database import get_db
from src.models.dasm_project import DASMProject

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_code: str
    project_name: str
    description: str | None = None
    status: str | None = None


@router.get("", response_model=list[ProjectSummary])
async def list_projects(
    db: Session = Depends(get_db),
    _user_id: str = Depends(get_current_user_id),
):
    """List non-completed DASM projects for the reference table dialog."""
    projects = (
        db.query(DASMProject)
        .filter(DASMProject.status != "completed")
        .order_by(DASMProject.project_code)
        .all()
    )
    return [ProjectSummary.model_validate(p) for p in projects]
