from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.banking import AccountIdorOut, AccountOut, AccountSummaryOut
from app.services.banking_service import get_owned_account_summary, list_user_accounts
from app.services.challenge_service import get_account_by_id_vulnerable

router = APIRouter(prefix="/api/v1/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountOut])
def read_accounts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AccountOut]:
    accounts = list_user_accounts(db, user_id=current_user.id)
    return [AccountOut.model_validate(a) for a in accounts]


@router.get("/{account_id}/summary", response_model=AccountSummaryOut)
def read_account_summary(
    account_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccountSummaryOut:
    return get_owned_account_summary(db, account_id=account_id, current_user=current_user)


@router.get("/{account_id}", response_model=AccountIdorOut)
def read_account_by_id(
    account_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccountIdorOut:
    # INTENTIONAL VULNERABILITY (Stage 1 - IDOR / BOLA):
    # Legacy detail endpoint omits object-level ownership verification.
    account = get_account_by_id_vulnerable(db, account_id=account_id, current_user=current_user)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    return AccountIdorOut.model_validate(account)
