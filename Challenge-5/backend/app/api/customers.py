from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.database.session import get_ctf_search_db, get_db
from app.models.challenge import ChallengeProgress, ChallengeStage
from app.models.customer import Customer, Lead
from app.models.user import User
from app.schemas.customer import CustomerOut, CustomerSearchResponse, DashboardSummary
from app.services.customer_search_service import (
    search_customers_secure,
    search_customers_vulnerable,
)
from app.services.progression_service import mark_stage_completed

router = APIRouter(prefix="/api/customers", tags=["Customers"])

CRM_ROLES = ("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE")


@router.get("/dashboard", response_model=DashboardSummary)
def get_dashboard_summary(
    current_user: User = Depends(require_roles(*CRM_ROLES)),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    """Return CRM dashboard KPIs and recent visible customer records."""
    visible_query = db.query(Customer).filter(Customer.is_hidden.is_(False))
    total_customers = visible_query.count()
    active_customers = visible_query.filter(Customer.status == "Active").count()
    enterprise_accounts = visible_query.filter(Customer.account_tier == "Enterprise").count()

    open_leads = db.query(Lead).filter(Lead.is_hidden.is_(False)).count()
    pipeline_value = float(
        db.query(func.coalesce(func.sum(Lead.estimated_value), 0))
        .filter(Lead.is_hidden.is_(False))
        .scalar()
        or 0
    )

    total_stages = db.query(ChallengeStage).count()
    stages_completed = (
        db.query(ChallengeProgress)
        .filter(
            ChallengeProgress.user_id == current_user.id,
            ChallengeProgress.is_completed.is_(True),
        )
        .count()
    )

    recent_customers = (
        visible_query.order_by(Customer.created_at.desc()).limit(5).all()
    )

    return DashboardSummary(
        total_customers=total_customers,
        active_customers=active_customers,
        enterprise_accounts=enterprise_accounts,
        open_leads=open_leads,
        pipeline_value=pipeline_value,
        stages_completed=stages_completed,
        total_stages=total_stages,
        recent_customers=[CustomerOut.model_validate(c) for c in recent_customers],
    )


@router.get("", response_model=List[CustomerOut])
def list_customers(
    current_user: User = Depends(require_roles(*CRM_ROLES)),
    db: Session = Depends(get_db),
) -> List[CustomerOut]:
    """List visible customers scoped by the user's CRM role."""
    query = db.query(Customer).filter(Customer.is_hidden.is_(False))
    if current_user.role.name == "SALES_REPRESENTATIVE":
        query = query.filter(Customer.assigned_rep_id == current_user.id)
    customers = query.order_by(Customer.id.asc()).all()
    return [CustomerOut.model_validate(c) for c in customers]


@router.get("/search", response_model=CustomerSearchResponse)
def search_customers(
    q: str = Query(default="", max_length=250, description="Search by name, email, or company"),
    current_user: User = Depends(
        require_roles("ADMIN", "SALES_MANAGER", "SALES_REPRESENTATIVE", "CTF_PARTICIPANT")
    ),
    db: Session = Depends(get_db),
    ctf_db: Session = Depends(get_ctf_search_db),
) -> CustomerSearchResponse:
    """
    Search customer records by name, email, or company.
    Contains the Stage 1 intentional SQL Injection vulnerability (isolated to `customers`).
    SALES_REPRESENTATIVE is strictly scoped to assigned customers.
    """
    assigned_rep_id = (
        current_user.id if current_user.role.name == "SALES_REPRESENTATIVE" else None
    )
    results = search_customers_vulnerable(ctf_db, q, assigned_rep_id=assigned_rep_id)
    hidden_discovered = any(item.is_hidden for item in results)
    if hidden_discovered:
        # Differential check: confirm parameterized secure query does not expose hidden rows
        safe_results = search_customers_secure(db, q, assigned_rep_id=assigned_rep_id)
        if not any(item.is_hidden for item in safe_results):
            mark_stage_completed(db, current_user.id, 1)
    return CustomerSearchResponse(
        query=q,
        total=len(results),
        hidden_record_discovered=hidden_discovered,
        results=results,
    )
