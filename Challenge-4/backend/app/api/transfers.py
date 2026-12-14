from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.banking import ProcessTransferRequest, TransactionOut, TransferCreateRequest
from app.services.banking_service import execute_standard_transfer, process_pending_transfer

router = APIRouter(prefix="/api/v1/transfers", tags=["transfers"])


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transfer(
    payload: TransferCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionOut:
    ip_address = request.client.host if request.client else None
    return execute_standard_transfer(
        db, payload=payload, current_user=current_user, ip_address=ip_address
    )


@router.post("/process", response_model=TransactionOut)
def process_transfer(
    payload: ProcessTransferRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionOut:
    ip_address = request.client.host if request.client else None
    return process_pending_transfer(
        db,
        transaction_id=payload.transaction_id,
        current_user=current_user,
        ip_address=ip_address,
    )
