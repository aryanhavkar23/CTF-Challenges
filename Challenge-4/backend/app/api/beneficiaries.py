from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.banking import BeneficiaryCreateRequest, BeneficiaryOut
from app.services.banking_service import (
    create_beneficiary,
    delete_beneficiary,
    list_beneficiaries,
)

router = APIRouter(prefix="/api/v1/beneficiaries", tags=["beneficiaries"])


@router.get("", response_model=list[BeneficiaryOut])
def read_beneficiaries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BeneficiaryOut]:
    rows = list_beneficiaries(db, user_id=current_user.id)
    return [BeneficiaryOut.model_validate(r) for r in rows]


@router.post("", response_model=BeneficiaryOut, status_code=status.HTTP_201_CREATED)
def add_beneficiary(
    payload: BeneficiaryCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BeneficiaryOut:
    ip_address = request.client.host if request.client else None
    row = create_beneficiary(
        db, payload=payload, current_user=current_user, ip_address=ip_address
    )
    return BeneficiaryOut.model_validate(row)


@router.delete("/{beneficiary_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_beneficiary(
    beneficiary_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    ip_address = request.client.host if request.client else None
    delete_beneficiary(
        db, beneficiary_id=beneficiary_id, current_user=current_user, ip_address=ip_address
    )
