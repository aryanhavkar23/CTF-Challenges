from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.banking import ReconciliationOut
from app.services.banking_service import list_reconciliation_records

router = APIRouter(prefix="/api/v1/reconciliation", tags=["reconciliation"])


@router.get("", response_model=list[ReconciliationOut])
def read_reconciliation_records(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReconciliationOut]:
    return list_reconciliation_records(db, current_user=current_user)
