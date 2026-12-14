from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.banking import (
    TransactionDetailOut,
    TransactionIdorOut,
    TransactionOut,
    TransactionStatusOverrideOut,
    TransactionStatusUpdateRequest,
)
from app.services.banking_service import get_owned_transaction_detail, list_user_transactions
from app.services.challenge_service import get_transaction_by_id_vulnerable
from app.services.reconciliation_service import override_transaction_status

router = APIRouter(prefix="/api/v1/transactions", tags=["transactions"])


@router.get("", response_model=list[TransactionOut])
def read_transactions(
    status: str | None = Query(default=None),
    transaction_type: str | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TransactionOut]:
    return list_user_transactions(
        db,
        current_user=current_user,
        status_filter=status,
        type_filter=transaction_type,
        search=search,
    )


@router.get("/{transaction_id}/detail", response_model=TransactionDetailOut)
def read_transaction_detail(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionDetailOut:
    return get_owned_transaction_detail(
        db, transaction_id=transaction_id, current_user=current_user
    )


@router.get("/{transaction_id}", response_model=TransactionIdorOut)
def read_transaction_by_id(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionIdorOut:
    # INTENTIONAL VULNERABILITY (Stage 1 - IDOR / BOLA):
    # Legacy transaction lookup omits account ownership verification.
    tx = get_transaction_by_id_vulnerable(
        db, transaction_id=transaction_id, current_user=current_user
    )
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return TransactionIdorOut.model_validate(tx)


@router.patch("/{transaction_id}/status", response_model=TransactionStatusOverrideOut)
def patch_transaction_status(
    transaction_id: int,
    payload: TransactionStatusUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionStatusOverrideOut:
    ip_address = request.client.host if request.client else None
    return override_transaction_status(
        db,
        transaction_id=transaction_id,
        new_status=payload.status,
        reason=payload.reason,
        current_user=current_user,
        ip_address=ip_address,
    )
