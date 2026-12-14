from datetime import datetime, timezone
import hmac

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.challenge import ChallengeFlag, ChallengeProgress
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.banking import FlagSubmitOut, GhostRecordOut
from app.services.audit_service import record_audit_log


def get_or_create_progress(db: Session, *, user_id: int) -> ChallengeProgress:
    progress = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == user_id).first()
    if progress is None:
        progress = ChallengeProgress(user_id=user_id)
        db.add(progress)
        db.flush()
    return progress


def mark_stage_1_completed(db: Session, *, user_id: int, resource: str) -> None:
    progress = get_or_create_progress(db, user_id=user_id)
    if not progress.stage_1_completed:
        progress.stage_1_completed = True
        progress.notes = f"Stage 1 completed via {resource}"
        record_audit_log(
            db,
            user_id=user_id,
            action="CHALLENGE_STAGE_1_COMPLETED",
            resource_type="challenge_progress",
            resource_id=str(user_id),
            details=f"Stage 1 IDOR condition triggered on {resource}",
        )
        db.commit()


def mark_stage_2_completed(db: Session, *, user_id: int, amount_str: str) -> None:
    progress = get_or_create_progress(db, user_id=user_id)
    if not progress.stage_2_completed:
        progress.stage_2_completed = True
        progress.notes = f"Stage 2 completed via negative transfer ({amount_str})"
        record_audit_log(
            db,
            user_id=user_id,
            action="CHALLENGE_STAGE_2_COMPLETED",
            resource_type="challenge_progress",
            resource_id=str(user_id),
            details=f"Stage 2 negative-amount transfer triggered ({amount_str})",
        )
        db.flush()


def mark_stage_3_completed(db: Session, *, user_id: int, transaction_id: int) -> None:
    progress = get_or_create_progress(db, user_id=user_id)
    if not progress.stage_3_completed:
        progress.stage_3_completed = True
        progress.notes = f"Stage 3 completed via double execution on transaction {transaction_id}"
        record_audit_log(
            db,
            user_id=user_id,
            action="CHALLENGE_STAGE_3_COMPLETED",
            resource_type="challenge_progress",
            resource_id=str(user_id),
            details=f"Stage 3 duplicate execution detected on transaction {transaction_id}",
        )
        db.flush()


def mark_stage_4_completed(
    db: Session, *, user_id: int, transaction_id: int, ghost_ref: str
) -> None:
    progress = get_or_create_progress(db, user_id=user_id)
    progress.stage_4_completed = True
    progress.discovered_ghost_ref = ghost_ref
    progress.notes = (
        f"Stage 4 completed via reconciliation escalation on transaction {transaction_id}"
    )
    record_audit_log(
        db,
        user_id=user_id,
        action="CHALLENGE_STAGE_4_COMPLETED",
        resource_type="challenge_progress",
        resource_id=str(user_id),
        details=f"Stage 4 state override escalated discrepancy for transaction {transaction_id}",
    )
    db.flush()


def _require_stages_1_to_4(db: Session, *, user_id: int) -> ChallengeProgress:
    progress = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == user_id).first()
    if (
        progress is None
        or not progress.stage_1_completed
        or not progress.stage_2_completed
        or not progress.stage_3_completed
        or not progress.stage_4_completed
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Incomplete audit chain: complete stages 1 through 4 first",
        )
    return progress


def get_ghost_record(
    db: Session,
    *,
    ref: str,
    current_user: User,
    ip_address: str | None = None,
) -> GhostRecordOut:
    # INTENTIONAL VULNERABILITY (Stage 5 - Broken Function-Level Authorization):
    # Enforces completion of Stages 1-4 and exact ghost_ref match, but intentionally
    # omits `current_user.role == 'internal_service'` check on the internal ledger route.
    progress = _require_stages_1_to_4(db, user_id=current_user.id)

    flag_row = db.query(ChallengeFlag).filter(ChallengeFlag.is_active.is_(True)).first()
    if flag_row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ghost record unavailable")

    if ref.strip() != flag_row.ghost_reference or progress.discovered_ghost_ref != flag_row.ghost_reference:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ghost transaction reference not found",
        )

    ghost_tx = (
        db.query(Transaction)
        .filter(Transaction.reference_id == flag_row.ghost_reference)
        .first()
    )
    ghost_acct = (
        db.query(Account).filter(Account.id == ghost_tx.source_account_id).first()
        if ghost_tx
        else None
    )
    if ghost_tx is None or ghost_acct is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ghost record not found")

    record_audit_log(
        db,
        user_id=current_user.id,
        action="GHOST_RECORD_ACCESSED",
        resource_type="transaction",
        resource_id=str(ghost_tx.id),
        details=f"Accessed ghost ledger reference {flag_row.ghost_reference}",
        ip_address=ip_address,
        commit=True,
    )

    return GhostRecordOut(
        account_number=ghost_acct.account_number,
        account_name=ghost_acct.account_name,
        transaction_id=ghost_tx.id,
        reference_id=ghost_tx.reference_id,
        amount=ghost_tx.amount,
        currency=ghost_tx.currency,
        status=ghost_tx.status,
        description=ghost_tx.description,
        flag=flag_row.flag_value,
        created_at=ghost_tx.created_at,
    )


def submit_challenge_flag(
    db: Session,
    *,
    submitted_flag: str,
    current_user: User,
    ip_address: str | None = None,
) -> FlagSubmitOut:
    progress = _require_stages_1_to_4(db, user_id=current_user.id)

    flag_row = db.query(ChallengeFlag).filter(ChallengeFlag.is_active.is_(True)).first()
    if flag_row is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Flag config missing")

    if not hmac.compare_digest(submitted_flag.strip(), flag_row.flag_value):
        record_audit_log(
            db,
            user_id=current_user.id,
            action="CHALLENGE_FLAG_REJECTED",
            resource_type="challenge_progress",
            resource_id=str(current_user.id),
            details="Invalid flag submission",
            ip_address=ip_address,
            commit=True,
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid challenge flag")

    now = datetime.now(timezone.utc)
    progress.stage_5_completed = True
    progress.completed_at = now
    progress.notes = "All 5 stages completed and final flag verified."
    record_audit_log(
        db,
        user_id=current_user.id,
        action="CHALLENGE_COMPLETED",
        resource_type="challenge_progress",
        resource_id=str(current_user.id),
        details="Final challenge flag verified server-side",
        ip_address=ip_address,
    )
    db.commit()

    return FlagSubmitOut(
        status="verified",
        stage_5_completed=True,
        challenge_completed=True,
        completed_at=now,
    )


def get_account_by_id_vulnerable(
    db: Session, *, account_id: int, current_user: User
) -> Account | None:
    # INTENTIONAL VULNERABILITY (Stage 1 - IDOR / BOLA):
    # Queries Account by primary key without verifying Account.user_id == current_user.id.
    # Ghost Account (is_ghost=True / id=99) is explicitly excluded so Stage 5 cannot be bypassed.
    account = (
        db.query(Account)
        .filter(Account.id == account_id, Account.is_ghost.is_(False))
        .first()
    )
    if account is not None and account.user_id != current_user.id:
        mark_stage_1_completed(db, user_id=current_user.id, resource=f"account:{account_id}")
    return account


def get_transaction_by_id_vulnerable(
    db: Session, *, transaction_id: int, current_user: User
) -> Transaction | None:
    # INTENTIONAL VULNERABILITY (Stage 1 - IDOR / BOLA):
    # Queries Transaction by primary key without checking whether current_user owns
    # source_account_id or destination_account_id.
    # Ghost Transaction (id=999) is explicitly excluded so Stage 5 cannot be bypassed.
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.id != 999)
        .first()
    )
    if tx is not None:
        owned_ids = {
            row[0]
            for row in db.query(Account.id)
            .filter(Account.user_id == current_user.id, Account.is_ghost.is_(False))
            .all()
        }
        if tx.source_account_id not in owned_ids and tx.destination_account_id not in owned_ids:
            mark_stage_1_completed(
                db, user_id=current_user.id, resource=f"transaction:{transaction_id}"
            )
    return tx
