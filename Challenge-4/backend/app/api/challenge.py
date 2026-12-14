from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.banking import FlagSubmitOut, FlagSubmitRequest, GhostRecordOut
from app.services.challenge_service import get_ghost_record, submit_challenge_flag

router = APIRouter(prefix="/api/v1", tags=["challenge"])


@router.get("/ledger/ghost-record", response_model=GhostRecordOut)
def read_ghost_record(
    request: Request,
    ref: str = Query(..., min_length=1, max_length=64),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GhostRecordOut:
    ip_address = request.client.host if request.client else None
    return get_ghost_record(db, ref=ref, current_user=current_user, ip_address=ip_address)


@router.post("/challenge/submit-flag", response_model=FlagSubmitOut)
def post_submit_flag(
    payload: FlagSubmitRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FlagSubmitOut:
    ip_address = request.client.host if request.client else None
    return submit_challenge_flag(
        db,
        submitted_flag=payload.flag,
        current_user=current_user,
        ip_address=ip_address,
    )
