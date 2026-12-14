from collections.abc import Callable
from decimal import Decimal
import uuid

from fastapi import HTTPException, status
from sqlalchemy import or_, update
from sqlalchemy.orm import Session

from app.models.account import Account
from app.models.audit_log import AuditLog
from app.models.beneficiary import Beneficiary
from app.models.ledger_entry import LedgerEntry
from app.models.reconciliation_record import ReconciliationRecord
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.banking import (
    AccountOut,
    AccountSummaryOut,
    AuditLogOut,
    BeneficiaryCreateRequest,
    DashboardOut,
    DashboardStatsOut,
    LedgerEntryOut,
    ReconciliationOut,
    TransactionDetailOut,
    TransactionOut,
    TransferCreateRequest,
    UserProfileUpdateRequest,
)
from app.services.audit_service import record_audit_log
from app.services.challenge_service import mark_stage_2_completed, mark_stage_3_completed

# Test-only synchronization hook for deterministic Stage 3 concurrency tests.
# Always None during normal application execution.
_test_race_barrier_hook: Callable[[], None] | None = None


def _serialize_transaction(
    db: Session, tx: Transaction, *, settlement_info: str | None = None
) -> TransactionOut:
    src = db.query(Account.account_number).filter(Account.id == tx.source_account_id).scalar()
    dst = db.query(Account.account_number).filter(Account.id == tx.destination_account_id).scalar()
    return TransactionOut(
        id=tx.id,
        reference_id=tx.reference_id,
        source_account_id=tx.source_account_id,
        destination_account_id=tx.destination_account_id,
        source_account_number=src,
        destination_account_number=dst,
        amount=tx.amount,
        currency=tx.currency,
        transaction_type=tx.transaction_type,
        status=tx.status,
        description=tx.description,
        settlement_info=settlement_info,
        created_at=tx.created_at,
        updated_at=tx.updated_at,
    )


def list_user_accounts(db: Session, *, user_id: int) -> list[Account]:
    return (
        db.query(Account)
        .filter(Account.user_id == user_id, Account.is_ghost.is_(False))
        .order_by(Account.id.asc())
        .all()
    )


def get_owned_account_summary(
    db: Session, *, account_id: int, current_user: User
) -> AccountSummaryOut:
    account = (
        db.query(Account)
        .filter(Account.id == account_id, Account.is_ghost.is_(False))
        .first()
    )
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if account.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    entries = (
        db.query(LedgerEntry)
        .filter(LedgerEntry.account_id == account.id)
        .order_by(LedgerEntry.created_at.desc(), LedgerEntry.id.desc())
        .limit(50)
        .all()
    )
    return AccountSummaryOut(
        account=AccountOut.model_validate(account),
        ledger_entries=[LedgerEntryOut.model_validate(e) for e in entries],
    )


def list_user_transactions(
    db: Session,
    *,
    current_user: User,
    status_filter: str | None = None,
    type_filter: str | None = None,
    search: str | None = None,
) -> list[TransactionOut]:
    owned_ids = [
        row[0]
        for row in db.query(Account.id)
        .filter(Account.user_id == current_user.id, Account.is_ghost.is_(False))
        .all()
    ]
    if not owned_ids:
        return []

    query = db.query(Transaction).filter(
        or_(
            Transaction.source_account_id.in_(owned_ids),
            Transaction.destination_account_id.in_(owned_ids),
        )
    )
    if status_filter:
        query = query.filter(Transaction.status == status_filter)
    if type_filter:
        query = query.filter(Transaction.transaction_type == type_filter)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Transaction.reference_id.ilike(pattern),
                Transaction.description.ilike(pattern),
            )
        )

    txs = query.order_by(Transaction.created_at.desc(), Transaction.id.desc()).limit(100).all()
    return [_serialize_transaction(db, tx) for tx in txs]


def get_owned_transaction_detail(
    db: Session, *, transaction_id: int, current_user: User
) -> TransactionDetailOut:
    tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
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

    entries = (
        db.query(LedgerEntry)
        .filter(LedgerEntry.transaction_id == tx.id)
        .order_by(LedgerEntry.id.asc())
        .all()
    )
    return TransactionDetailOut(
        transaction=_serialize_transaction(db, tx),
        ledger_entries=[LedgerEntryOut.model_validate(e) for e in entries],
    )


def execute_standard_transfer(
    db: Session,
    *,
    payload: TransferCreateRequest,
    current_user: User,
    ip_address: str | None = None,
) -> TransactionOut:
    # INTENTIONAL VULNERABILITY (Stage 2 - Business Logic Flaw):
    # Frontend enforces amount > 0, but backend only rejects amount == 0.
    # For negative amounts, `source.balance < payload.amount` evaluates to False,
    # allowing source_account to be credited (`source.balance -= amount`) and
    # destination_account to be debited (`dest.balance += amount`).
    if payload.amount == Decimal("0.00"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transfer amount cannot be zero",
        )

    source = (
        db.query(Account)
        .filter(Account.id == payload.source_account_id, Account.is_ghost.is_(False))
        .with_for_update()
        .first()
    )
    if source is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source account not found")
    if source.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Source account not owned")
    if source.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Source account is not active"
        )

    dest_query = db.query(Account).filter(Account.is_ghost.is_(False))
    if payload.destination_account_id is not None:
        dest = dest_query.filter(Account.id == payload.destination_account_id).with_for_update().first()
    elif payload.destination_account_number:
        dest = (
            dest_query.filter(Account.account_number == payload.destination_account_number.strip())
            .with_for_update()
            .first()
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Destination account ID or account number is required",
        )

    if dest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Destination account not found"
        )
    if dest.id == source.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source and destination accounts must be different",
        )
    if source.balance < payload.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient funds"
        )

    ref_id = (payload.reference_id or "").strip() or f"TX-{uuid.uuid4().hex[:10].upper()}"
    if db.query(Transaction).filter(Transaction.reference_id == ref_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Reference ID already exists"
        )

    is_negative = payload.amount < Decimal("0.00")
    if is_negative:
        mark_stage_2_completed(db, user_id=current_user.id, amount_str=str(payload.amount))

    if payload.execution_mode == "pending":
        tx = Transaction(
            reference_id=ref_id,
            source_account_id=source.id,
            destination_account_id=dest.id,
            amount=payload.amount,
            currency=source.currency,
            transaction_type="transfer",
            status="pending",
            description=payload.description or "Deferred internal funds transfer",
            created_by_user_id=current_user.id,
        )
        db.add(tx)
        db.flush()
        record_audit_log(
            db,
            user_id=current_user.id,
            action="TRANSFER_QUEUED_PENDING",
            resource_type="transaction",
            resource_id=str(tx.id),
            details=f"Queued pending transfer {payload.amount} {source.currency} to {dest.account_number}",
            ip_address=ip_address,
        )
        db.commit()
        db.refresh(tx)
        return _serialize_transaction(
            db,
            tx,
            settlement_info=(
                "Transfer queued as pending. Settle via POST /api/v1/transfers/process."
            ),
        )

    source.balance = source.balance - payload.amount
    dest.balance = dest.balance + payload.amount

    tx = Transaction(
        reference_id=ref_id,
        source_account_id=source.id,
        destination_account_id=dest.id,
        amount=payload.amount,
        currency=source.currency,
        transaction_type="transfer",
        status="completed",
        description=payload.description or "Internal funds transfer",
        created_by_user_id=current_user.id,
    )
    db.add(tx)
    db.flush()

    db.add_all(
        [
            LedgerEntry(
                transaction_id=tx.id,
                account_id=source.id,
                entry_type="debit" if not is_negative else "credit",
                amount=abs(payload.amount),
                balance_after=source.balance,
                note=f"Transfer to {dest.account_number}",
            ),
            LedgerEntry(
                transaction_id=tx.id,
                account_id=dest.id,
                entry_type="credit" if not is_negative else "debit",
                amount=abs(payload.amount),
                balance_after=dest.balance,
                note=f"Transfer from {source.account_number}",
            ),
        ]
    )

    record_audit_log(
        db,
        user_id=current_user.id,
        action="TRANSFER_COMPLETED",
        resource_type="transaction",
        resource_id=str(tx.id),
        details=f"Transferred {payload.amount} {source.currency} from {source.account_number} to {dest.account_number}",
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(tx)
    settlement_msg = (
        "Deferred settlement endpoint available at POST /api/v1/transfers/process for execution_mode='pending'."
        if is_negative
        else None
    )
    return _serialize_transaction(db, tx, settlement_info=settlement_msg)


def list_beneficiaries(db: Session, *, user_id: int) -> list[Beneficiary]:
    return (
        db.query(Beneficiary)
        .filter(Beneficiary.user_id == user_id)
        .order_by(Beneficiary.created_at.desc())
        .all()
    )


def create_beneficiary(
    db: Session,
    *,
    payload: BeneficiaryCreateRequest,
    current_user: User,
    ip_address: str | None = None,
) -> Beneficiary:
    target = (
        db.query(Account)
        .filter(Account.account_number == payload.account_number.strip(), Account.is_ghost.is_(False))
        .first()
    )
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target account number not found in Black Ledger directory",
        )

    ben = Beneficiary(
        user_id=current_user.id,
        name=payload.name.strip(),
        account_number=payload.account_number.strip(),
        bank_label=payload.bank_label.strip(),
        nickname=payload.nickname.strip() if payload.nickname else None,
    )
    db.add(ben)
    db.flush()
    record_audit_log(
        db,
        user_id=current_user.id,
        action="BENEFICIARY_ADDED",
        resource_type="beneficiary",
        resource_id=str(ben.id),
        details=f"Added beneficiary {ben.account_number}",
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(ben)
    return ben


def delete_beneficiary(
    db: Session, *, beneficiary_id: int, current_user: User, ip_address: str | None = None
) -> None:
    ben = db.query(Beneficiary).filter(Beneficiary.id == beneficiary_id).first()
    if ben is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Beneficiary not found")
    if ben.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    db.delete(ben)
    record_audit_log(
        db,
        user_id=current_user.id,
        action="BENEFICIARY_REMOVED",
        resource_type="beneficiary",
        resource_id=str(beneficiary_id),
        details=f"Removed beneficiary {ben.account_number}",
        ip_address=ip_address,
    )
    db.commit()


def list_reconciliation_records(db: Session, *, current_user: User) -> list[ReconciliationOut]:
    query = db.query(ReconciliationRecord).join(
        Account, ReconciliationRecord.account_id == Account.id
    ).filter(Account.is_ghost.is_(False))

    if current_user.role not in {"admin", "auditor"}:
        query = query.filter(Account.user_id == current_user.id)

    records = query.order_by(ReconciliationRecord.created_at.desc(), ReconciliationRecord.id.desc()).all()
    results: list[ReconciliationOut] = []
    for r in records:
        acct_num = db.query(Account.account_number).filter(Account.id == r.account_id).scalar()
        results.append(
            ReconciliationOut(
                id=r.id,
                account_id=r.account_id,
                account_number=acct_num,
                transaction_id=r.transaction_id,
                expected_balance=r.expected_balance,
                ledger_computed_balance=r.ledger_computed_balance,
                discrepancy_amount=r.discrepancy_amount,
                status=r.status,
                notes=r.notes,
                created_at=r.created_at,
            )
        )
    return results


def get_dashboard_data(db: Session, *, current_user: User) -> DashboardOut:
    accounts = list_user_accounts(db, user_id=current_user.id)
    total_balance = sum((a.balance for a in accounts), Decimal("0.00"))
    txs = list_user_transactions(db, current_user=current_user)
    recent_txs = txs[:6]

    completed_count = sum(1 for t in txs if t.status == "completed")
    pending_count = sum(1 for t in txs if t.status in {"pending", "processing"})
    total_volume = sum((abs(t.amount) for t in txs), Decimal("0.00"))

    activity_rows = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(8)
        .all()
    )

    return DashboardOut(
        total_balance=total_balance,
        currency="USD",
        accounts=[AccountOut.model_validate(a) for a in accounts],
        recent_transactions=recent_txs,
        recent_activity=[AuditLogOut.model_validate(a) for a in activity_rows],
        stats=DashboardStatsOut(
            total_transactions=len(txs),
            completed_count=completed_count,
            pending_count=pending_count,
            total_volume=total_volume,
        ),
    )


def update_user_profile(
    db: Session,
    *,
    current_user: User,
    payload: UserProfileUpdateRequest,
    ip_address: str | None = None,
) -> User:
    current_user.full_name = payload.full_name.strip()
    current_user.department = payload.department.strip() if payload.department else None
    record_audit_log(
        db,
        user_id=current_user.id,
        action="USER_PROFILE_UPDATED",
        resource_type="user",
        resource_id=str(current_user.id),
        details="Updated profile settings",
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(current_user)
    return current_user


def process_pending_transfer(
    db: Session,
    *,
    transaction_id: int,
    current_user: User,
    ip_address: str | None = None,
) -> TransactionOut:
    # INTENTIONAL VULNERABILITY (Stage 3 - TOCTOU Race Condition):
    # Reads the pending Transaction without SELECT FOR UPDATE and updates balances
    # without an atomic conditional `WHERE status = 'pending'` guard.
    # Under PostgreSQL READ COMMITTED, concurrent requests both read status == 'pending',
    # both apply relative balance updates, and both insert duplicate ledger_entries.
    tx = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    source = (
        db.query(Account)
        .filter(Account.id == tx.source_account_id, Account.is_ghost.is_(False))
        .first()
    )
    dest = (
        db.query(Account)
        .filter(Account.id == tx.destination_account_id, Account.is_ghost.is_(False))
        .first()
    )
    if source is None or dest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if source.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if tx.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Transaction is not pending (current status: {tx.status})",
        )

    if _test_race_barrier_hook is not None:
        _test_race_barrier_hook()

    # Apply relative balance updates so concurrent commits both mutate balances
    db.execute(
        update(Account)
        .where(Account.id == source.id)
        .values(balance=Account.balance - tx.amount)
    )
    db.execute(
        update(Account)
        .where(Account.id == dest.id)
        .values(balance=Account.balance + tx.amount)
    )
    db.flush()
    db.refresh(source)
    db.refresh(dest)

    is_negative = tx.amount < Decimal("0.00")
    db.add_all(
        [
            LedgerEntry(
                transaction_id=tx.id,
                account_id=source.id,
                entry_type="debit" if not is_negative else "credit",
                amount=abs(tx.amount),
                balance_after=source.balance,
                note=f"Deferred settlement to {dest.account_number}",
            ),
            LedgerEntry(
                transaction_id=tx.id,
                account_id=dest.id,
                entry_type="credit" if not is_negative else "debit",
                amount=abs(tx.amount),
                balance_after=dest.balance,
                note=f"Deferred settlement from {source.account_number}",
            ),
        ]
    )

    tx.status = "completed"
    record_audit_log(
        db,
        user_id=current_user.id,
        action="TRANSFER_PROCESSED",
        resource_type="transaction",
        resource_id=str(tx.id),
        details=f"Processed pending transfer {tx.reference_id} ({tx.amount} {tx.currency})",
        ip_address=ip_address,
    )
    db.flush()

    entry_count = db.query(LedgerEntry).filter(LedgerEntry.transaction_id == tx.id).count()
    settlement_msg = None
    if entry_count > 2:
        existing_mismatch = (
            db.query(ReconciliationRecord)
            .filter(
                ReconciliationRecord.transaction_id == tx.id,
                ReconciliationRecord.status == "mismatch",
            )
            .first()
        )
        if existing_mismatch is None:
            db.add(
                ReconciliationRecord(
                    account_id=source.id,
                    transaction_id=tx.id,
                    expected_balance=source.balance + tx.amount,
                    ledger_computed_balance=source.balance,
                    discrepancy_amount=tx.amount,
                    status="mismatch",
                    notes=(
                        f"Duplicate ledger execution ({entry_count} entries) detected on "
                        f"transaction {tx.id}. Status override available at "
                        f"PATCH /api/v1/transactions/{tx.id}/status."
                    ),
                )
            )
        mark_stage_3_completed(db, user_id=current_user.id, transaction_id=tx.id)
        settlement_msg = (
            f"Reconciliation mismatch recorded for transaction {tx.id}. "
            f"Inspect /api/v1/reconciliation or override via PATCH /api/v1/transactions/{tx.id}/status."
        )

    db.commit()
    db.refresh(tx)
    return _serialize_transaction(db, tx, settlement_info=settlement_msg)
