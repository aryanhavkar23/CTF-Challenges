from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.directory import DirectorySearchResponse, EmployeeOut
from app.services.directory_service import (
    list_public_employees,
    search_directory_vulnerable,
    verify_stage_5_exploitation,
)
from app.services.progression_service import mark_stage_completed, require_stage_unlocked

router = APIRouter(prefix="/api/directory", tags=["Employee Directory"])

CRM_ROLES = ("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE")


@router.get("", response_model=List[EmployeeOut])
def get_directory(
    current_user: User = Depends(
        require_roles("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE", "CTF_PARTICIPANT")
    ),
) -> List[EmployeeOut]:
    """List public fictional employees in the internal directory."""
    return list_public_employees()


@router.get("/search", response_model=DirectorySearchResponse)
def search_directory(
    q: str = Query(default="", max_length=150, description="Search employee by name or email"),
    current_user: User = Depends(
        require_roles("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE", "CTF_PARTICIPANT")
    ),
    _stage_user: User = Depends(require_stage_unlocked(5)),
    db: Session = Depends(get_db),
) -> DirectorySearchResponse:
    """
    Search the employee directory using the Stage 5 simulated LDAP filter engine.
    """
    results = search_directory_vulnerable(q)
    restricted_discovered = any(emp.visibility == "restricted" for emp in results)
    if restricted_discovered and verify_stage_5_exploitation(q, results):
        mark_stage_completed(db, current_user.id, 5)
    return DirectorySearchResponse(
        query=q,
        total=len(results),
        restricted_record_discovered=restricted_discovered,
        results=results,
    )
