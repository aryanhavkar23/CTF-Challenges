import hashlib
import hmac
from decimal import Decimal

import bcrypt
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import Base, engine
from app.models import (
    Account,
    AuditLog,
    Beneficiary,
    ChallengeFlag,
    ChallengeProgress,
    LedgerEntry,
    ReconciliationRecord,
    Transaction,
    User,
)

GHOST_REFERENCE_ID = "GHOST-TX-9901"


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def generate_deterministic_flag() -> str:
    settings = get_settings()
    digest = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        f"blackledger-ghost-flag:{settings.CHALLENGE_SEED_ID}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:24]
    return f"BLACKLEDGER{{{digest}}}"


def sync_postgres_sequences(db: Session) -> None:
    if db.bind and db.bind.dialect.name != "postgresql":
        return
    tables = [
        "users",
        "accounts",
        "transactions",
        "ledger_entries",
        "beneficiaries",
        "sessions",
        "reconciliation_records",
        "challenge_progress",
        "challenge_flags",
        "audit_logs",
    ]
    for table in tables:
        db.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table}), 1), true);"
            )
        )


def reset_and_seed_database(db: Session, recreate_schema: bool = False) -> None:
    if recreate_schema:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
    else:
        # Clear all tables in foreign-key safe order
        db.query(AuditLog).delete()
        db.query(ChallengeProgress).delete()
        db.query(ChallengeFlag).delete()
        db.query(ReconciliationRecord).delete()
        db.query(LedgerEntry).delete()
        db.query(Transaction).delete()
        db.query(Beneficiary).delete()
        db.query(Account).delete()
        db.query(User).delete()
        db.commit()

    # 1. Seed Users (fictional identities only)
    users = [
        User(
            id=1,
            email="system.admin@blackledger.local",
            full_name="Marcus Vance",
            password_hash=hash_password("VanceAdmin!2026"),
            role="admin",
            department="Treasury Operations",
        ),
        User(
            id=2,
            email="alex.mercer@blackledger.local",
            full_name="Alex Mercer",
            password_hash=hash_password("Mercer#Ledger2026"),
            role="user",
            department="Corporate Finance",
        ),
        User(
            id=3,
            email="elena.rostova@blackledger.local",
            full_name="Elena Rostova",
            password_hash=hash_password("RostovaAudit!2026"),
            role="auditor",
            department="Internal Audit",
        ),
        User(
            id=4,
            email="ghost.operator@blackledger.local",
            full_name="System Settlement Daemon",
            password_hash=hash_password("DaemonInternal!2026#Locked"),
            role="internal_service",
            department="Clearing House",
        ),
    ]
    db.add_all(users)
    db.flush()

    # 2. Seed Accounts
    accounts = [
        Account(
            id=1,
            user_id=1,
            account_number="BL-OPS-0001",
            account_name="Treasury Operating",
            account_type="operating",
            currency="USD",
            balance=Decimal("540000.00"),
            status="active",
            is_ghost=False,
            internal_memo="Primary treasury liquidity pool.",
        ),
        Account(
            id=2,
            user_id=2,
            account_number="BL-CHK-1002",
            account_name="Corporate Checking",
            account_type="checking",
            currency="USD",
            balance=Decimal("12500.00"),
            status="active",
            is_ghost=False,
            internal_memo="Standard corporate disbursement account.",
        ),
        Account(
            id=3,
            user_id=2,
            account_number="BL-SAV-1003",
            account_name="Liquidity Reserve",
            account_type="savings",
            currency="USD",
            balance=Decimal("45000.00"),
            status="active",
            is_ghost=False,
            internal_memo="Short-term corporate reserve.",
        ),
        Account(
            id=4,
            user_id=3,
            account_number="BL-AUD-4091",
            account_name="Audit Escrows",
            account_type="escrow",
            currency="USD",
            balance=Decimal("185000.00"),
            status="restricted",
            is_ghost=False,
            internal_memo=(
                "Restricted audit reserve. Flagged settlement discrepancy under review: "
                "see transaction_id=14."
            ),
        ),
        Account(
            id=99,
            user_id=4,
            account_number="BL-GHOST-0099",
            account_name="Unallocated Clearing",
            account_type="clearing",
            currency="USD",
            balance=Decimal("9999999.00"),
            status="restricted",
            is_ghost=True,
            internal_memo="Internal clearing node.",
        ),
    ]
    db.add_all(accounts)
    db.flush()

    # 3. Seed Beneficiaries for participant user_id=2
    beneficiaries = [
        Beneficiary(
            id=1,
            user_id=2,
            name="Liquidity Reserve (Internal)",
            account_number="BL-SAV-1003",
            bank_label="Black Ledger Internal",
            nickname="Reserve",
        ),
        Beneficiary(
            id=2,
            user_id=2,
            name="Treasury Operating",
            account_number="BL-OPS-0001",
            bank_label="Black Ledger Treasury",
            nickname="Treasury",
        ),
    ]
    db.add_all(beneficiaries)
    db.flush()

    # 4. Seed Transactions (including normal user history, tx 14 clue, and hidden Ghost tx 999)
    flag_value = generate_deterministic_flag()
    transactions = [
        Transaction(
            id=10,
            reference_id="TX-2026-1001",
            source_account_id=1,
            destination_account_id=2,
            amount=Decimal("15000.00"),
            currency="USD",
            transaction_type="funding",
            status="completed",
            description="Q4 Corporate Operating Allocation",
            created_by_user_id=1,
        ),
        Transaction(
            id=11,
            reference_id="TX-2026-1002",
            source_account_id=2,
            destination_account_id=3,
            amount=Decimal("2500.00"),
            currency="USD",
            transaction_type="transfer",
            status="completed",
            description="Monthly Reserve Sweep",
            created_by_user_id=2,
        ),
        Transaction(
            id=12,
            reference_id="TX-2026-1003",
            source_account_id=2,
            destination_account_id=1,
            amount=Decimal("850.00"),
            currency="USD",
            transaction_type="payment",
            status="completed",
            description="Platform Clearing Fee",
            created_by_user_id=2,
        ),
        Transaction(
            id=14,
            reference_id="TX-AUD-4091-14",
            source_account_id=4,
            destination_account_id=1,
            amount=Decimal("1200.00"),
            currency="USD",
            transaction_type="adjustment",
            status="completed",
            description="Audit Escrow Rebalance",
            audit_metadata=(
                "Legacy transfer gateway note: POST /api/v1/transfers supports "
                "execution_mode='pending' for deferred settlement and relies on "
                "client-side positive amount validation."
            ),
            created_by_user_id=3,
        ),
        Transaction(
            id=999,
            reference_id=GHOST_REFERENCE_ID,
            source_account_id=99,
            destination_account_id=1,
            amount=Decimal("133700.00"),
            currency="USD",
            transaction_type="ghost_settlement",
            status="completed",
            description="Shadow Clearing Settlement",
            audit_metadata=f"AUDIT_TOKEN={flag_value}",
            created_by_user_id=4,
        ),
    ]
    db.add_all(transactions)
    db.flush()

    # 5. Seed Ledger Entries (append-only double-entry records)
    ledger_entries = [
        LedgerEntry(
            transaction_id=10,
            account_id=1,
            entry_type="debit",
            amount=Decimal("15000.00"),
            balance_after=Decimal("540000.00"),
            note="Initial seed funding debit",
        ),
        LedgerEntry(
            transaction_id=10,
            account_id=2,
            entry_type="credit",
            amount=Decimal("15000.00"),
            balance_after=Decimal("15000.00"),
            note="Initial seed funding credit",
        ),
        LedgerEntry(
            transaction_id=11,
            account_id=2,
            entry_type="debit",
            amount=Decimal("2500.00"),
            balance_after=Decimal("12500.00"),
            note="Reserve sweep debit",
        ),
        LedgerEntry(
            transaction_id=11,
            account_id=3,
            entry_type="credit",
            amount=Decimal("2500.00"),
            balance_after=Decimal("45000.00"),
            note="Reserve sweep credit",
        ),
        LedgerEntry(
            transaction_id=14,
            account_id=4,
            entry_type="debit",
            amount=Decimal("1200.00"),
            balance_after=Decimal("185000.00"),
            note="Audit escrow rebalance",
        ),
        LedgerEntry(
            transaction_id=14,
            account_id=1,
            entry_type="credit",
            amount=Decimal("1200.00"),
            balance_after=Decimal("540000.00"),
            note="Audit escrow rebalance",
        ),
    ]
    db.add_all(ledger_entries)

    # 6. Seed Baseline Reconciliation Record
    db.add(
        ReconciliationRecord(
            account_id=2,
            transaction_id=11,
            expected_balance=Decimal("12500.00"),
            ledger_computed_balance=Decimal("12500.00"),
            discrepancy_amount=Decimal("0.00"),
            status="balanced",
            notes="Baseline scheduled reconciliation passed.",
        )
    )

    # 7. Seed Challenge Flag & Progress
    db.add(
        ChallengeFlag(
            flag_key="ghost_transaction_final",
            flag_value=flag_value,
            ghost_reference=GHOST_REFERENCE_ID,
            is_active=True,
        )
    )
    db.add(ChallengeProgress(user_id=2))

    # 8. Seed Initial Audit Log (never contains flag)
    db.add(
        AuditLog(
            user_id=1,
            action="SYSTEM_SEED",
            resource_type="database",
            resource_id="black_ledger",
            details="Initialized deterministic fictional ledger dataset.",
        )
    )

    db.commit()
    sync_postgres_sequences(db)
    db.commit()
