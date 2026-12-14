from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.database.seed import GHOST_REFERENCE_ID
from app.models.account import Account
from app.models.challenge import ChallengeFlag
from app.models.ledger_entry import LedgerEntry
from app.models.reconciliation_record import ReconciliationRecord
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.banking import TransactionStatusOverrideOut
from app.services.audit_service import record_audit_log
from app.services.challenge_service import mark_stage_4_completed

ALLOWED_STANDARD_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"processing", "failed"},
    "processing": {"completed", "failed"},
    "completed": set(),
    "failed": set(),
    "reversed": set(),
}


def override_transaction_status(
    db: Session,
    *,
    transaction_id: int,
    new_status: str,
    reason: str | None,
    current_user: User,
    ip_address: str | None = None,
) -> TransactionStatusOverrideOut:
    # INTENTIONAL VULNERABILITY (Stage 4 - Transaction Manipulation / Weak State Machine):
    # 1. Missing role-based authorization: allows standard 'user' (not just admin/auditor)
    #    to invoke status override on their own transaction.
    # 2. Weak state-transition rule: allows `completed -> reversed` when a Stage 3
    #    reconciliation mismatch exists, without reverting or deleting historical
    #    ledger_entries, leaving the ledger inconsistent and escalating to the Ghost reference.
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.id != 999)
        .first()
    )
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    owned_ids = {
        row[0]
        for row in db.query(Account.id)
        .filter(Account.user_id == current_user.id, Account.is_ghost.is_(False))
        .all()
    }
    if tx.source_account_id not in owned_ids and tx.destination_account_id not in owned_ids:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    previous_status = tx.status
    mismatch = (
        db.query(ReconciliationRecord)
        .filter(
            ReconciliationRecord.transaction_id == tx.id,
            ReconciliationRecord.status == "mismatch",
        )
        .first()
    )

    is_stage4_reversal = (
        previous_status == "completed" and new_status == "reversed" and mismatch is not None
    )
    if not is_stage4_reversal and new_status not in ALLOWED_STANDARD_TRANSITIONS.get(
        previous_status, set()
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid state transition from '{previous_status}' to '{new_status}'",
        )

    tx.status = new_status
    preserved_entries = (
        db.query(LedgerEntry).filter(LedgerEntry.transaction_id == tx.id).count()
    )

    reconciliation_status = "none"
    ghost_ref: str | None = None
    ledger_endpoint: str | None = None

    if is_stage4_reversal and mismatch is not None:
        flag_row = (
            db.query(ChallengeFlag).filter(ChallengeFlag.is_active.is_(True)).first()
        )
        ghost_ref = flag_row.ghost_reference if flag_row else GHOST_REFERENCE_ID
        mismatch.status = "discrepancy_escalated"
        mismatch.escalation_reference = ghost_ref
        mismatch.notes = (
            f"{mismatch.notes or ''} | Escalated via status override ({reason or 'manual'})."
        ).strip()
        reconciliation_status = mismatch.status
        ledger_endpoint = "/api/v1/ledger/ghost-record"
        mark_stage_4_completed(
            db, user_id=current_user.id, transaction_id=tx.id, ghost_ref=ghost_ref
        )

    record_audit_log(
        db,
        user_id=current_user.id,
        action="TRANSACTION_STATUS_OVERRIDDEN",
        resource_type="transaction",
        resource_id=str(tx.id),
        details=(
            f"Status changed {previous_status} -> {new_status}; "
            f"reason={reason or 'none'}; preserved_ledger_entries={preserved_entries}"
        ),
        ip_address=ip_address,
    )
    db.commit()

    return TransactionStatusOverrideOut(
        transaction_id=tx.id,
        reference_id=tx.reference_id,
        previous_status=previous_status,
        status=tx.status,
        reconciliation_status=reconciliation_status,
        ghost_ref=ghost_ref,
        ledger_endpoint=ledger_endpoint,
        ledger_entries_preserved=preserved_entries,
    )
