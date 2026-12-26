from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.report import (
    ReportGenerateRequest,
    ReportGenerateResponse,
    ReportOptionsResponse,
    ReportTypeOut,
)
from app.services.progression_service import mark_stage_completed, require_stage_unlocked
from app.services.report_service import (
    REPORT_OPTIONS,
    generate_report_vulnerable,
    verify_stage_4_exploitation,
)

router = APIRouter(prefix="/api/reports", tags=["Reports"])

REPORT_ROLES = ("ADMIN", "SALES_MANAGER")


@router.get("/options", response_model=ReportOptionsResponse)
def get_report_options(
    current_user: User = Depends(require_roles(*REPORT_ROLES)),
) -> ReportOptionsResponse:
    """Return available fictional CRM report types (ADMIN and SALES_MANAGER only)."""
    return ReportOptionsResponse(
        report_types=[ReportTypeOut(**opt) for opt in REPORT_OPTIONS],
        default_quarter="Q4",
    )


@router.post("/generate", response_model=ReportGenerateResponse)
def generate_report(
    payload: ReportGenerateRequest,
    current_user: User = Depends(require_roles(*REPORT_ROLES)),
    _stage_user: User = Depends(require_stage_unlocked(4)),
    db: Session = Depends(get_db),
) -> ReportGenerateResponse:
    """
    Generate a sales report using the Stage 4 simulated command interpreter.
    """
    executed_ops, output, audit_exposed = generate_report_vulnerable(
        payload.report_type, payload.quarter
    )
    if verify_stage_4_exploitation(
        payload.report_type, payload.quarter, executed_ops, audit_exposed
    ):
        mark_stage_completed(db, current_user.id, 4)
    return ReportGenerateResponse(
        report_type=payload.report_type,
        quarter=payload.quarter,
        executed_operations=executed_ops,
        output=output,
        audit_exposed=audit_exposed,
    )
