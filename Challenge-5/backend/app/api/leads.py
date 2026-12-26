from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.database.session import get_db
from app.models.customer import Lead
from app.models.user import User
from app.schemas.lead import LeadOut, LeadSearchRequest, LeadSearchResponse
from app.services.lead_search_service import search_leads_secure, search_leads_vulnerable
from app.services.progression_service import mark_stage_completed, require_stage_unlocked

router = APIRouter(prefix="/api/leads", tags=["Leads"])

CRM_ROLES = ("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE")


@router.get("", response_model=List[LeadOut])
def list_leads(
    current_user: User = Depends(
        require_roles("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE", "CTF_PARTICIPANT")
    ),
    db: Session = Depends(get_db),
) -> List[LeadOut]:
    """List visible CRM sales leads."""
    leads = (
        db.query(Lead)
        .filter(Lead.is_hidden.is_(False))
        .order_by(Lead.id.asc())
        .all()
    )
    return [LeadOut.model_validate(lead) for lead in leads]


@router.post("/search", response_model=LeadSearchResponse)
def search_leads(
    payload: LeadSearchRequest,
    current_user: User = Depends(
        require_roles("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE", "CTF_PARTICIPANT")
    ),
    _stage_user: User = Depends(require_stage_unlocked(2)),
    db: Session = Depends(get_db),
) -> LeadSearchResponse:
    """
    Search sales leads using the simulated NoSQL filter processor (Stage 2).
    """
    results = search_leads_vulnerable(db, payload.filters)
    hidden_discovered = any(item.is_hidden for item in results)
    if hidden_discovered and isinstance(payload.filters.get("stage"), dict):
        # Differential check: confirm secure scalar-only search rejects operator injection
        try:
            search_leads_secure(db, payload.filters)
        except HTTPException:
            mark_stage_completed(db, current_user.id, 2)
    return LeadSearchResponse(
        applied_filter_keys=list(payload.filters.keys()),
        total=len(results),
        hidden_record_discovered=hidden_discovered,
        results=results,
    )
