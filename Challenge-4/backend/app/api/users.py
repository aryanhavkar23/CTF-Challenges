from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.banking import DashboardOut, UserProfileUpdateRequest
from app.services.banking_service import get_dashboard_data, update_user_profile

router = APIRouter(prefix="/api/v1", tags=["dashboard-and-users"])


@router.get("/dashboard", response_model=DashboardOut)
def read_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardOut:
    return get_dashboard_data(db, current_user=current_user)


@router.patch("/users/me", response_model=UserOut)
def patch_user_profile(
    payload: UserProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    ip_address = request.client.host if request.client else None
    updated = update_user_profile(
        db, current_user=current_user, payload=payload, ip_address=ip_address
    )
    return UserOut.model_validate(updated)
