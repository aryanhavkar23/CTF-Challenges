from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import threading

from fastapi.testclient import TestClient

from app.database.seed import reset_and_seed_database
from app.database.session import SessionLocal
from app.main import app as fastapi_app
from app.models.account import Account
from app.models.challenge import ChallengeProgress
from app.models.ledger_entry import LedgerEntry
from app.models.reconciliation_record import ReconciliationRecord
from app.models.user import User
import app.services.banking_service as banking_service

client = TestClient(fastapi_app)

PARTICIPANT_EMAIL = "alex.mercer@blackledger.local"
PARTICIPANT_PASSWORD = "Mercer#Ledger2026"


def setup_module():
    with SessionLocal() as db:
        reset_and_seed_database(db, recreate_schema=False)


def _auth_headers() -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": PARTICIPANT_EMAIL, "password": PARTICIPANT_PASSWORD},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_stage3_process_requires_auth_and_ownership():
    assert client.post("/api/v1/transfers/process", json={"transaction_id": 14}).status_code == 401

    headers = _auth_headers()
    # Transaction 14 belongs to account 4 (Elena Rostova) -> 403 Forbidden
    resp = client.post(
        "/api/v1/transfers/process",
        headers=headers,
        json={"transaction_id": 14},
    )
    assert resp.status_code == 403


def test_stage3_concurrent_double_execution_with_barrier():
    with SessionLocal() as db:
        reset_and_seed_database(db, recreate_schema=False)

    headers = _auth_headers()

    # Create a pending transfer of 500.00 from account 2 (12500.00) to account 3 (45000.00)
    create_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_id": 3,
            "amount": "500.00",
            "execution_mode": "pending",
            "description": "Stage 3 concurrent test",
        },
    )
    assert create_resp.status_code == 201
    tx_id = create_resp.json()["id"]

    barrier = threading.Barrier(2, timeout=10)
    banking_service._test_race_barrier_hook = barrier.wait
    try:
        def worker():
            # Independent PostgreSQL session per concurrent thread
            with SessionLocal() as thread_db:
                user = thread_db.query(User).filter(User.id == 2).first()
                assert user is not None
                return banking_service.process_pending_transfer(
                    thread_db,
                    transaction_id=tx_id,
                    current_user=user,
                    ip_address="127.0.0.1",
                )

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(worker)
            f2 = pool.submit(worker)
            res1 = f1.result()
            res2 = f2.result()
    finally:
        banking_service._test_race_barrier_hook = None

    assert res1.status == "completed"
    assert res2.status == "completed"

    with SessionLocal() as db:
        acct2 = db.query(Account).filter(Account.id == 2).first()
        acct3 = db.query(Account).filter(Account.id == 3).first()
        entries = db.query(LedgerEntry).filter(LedgerEntry.transaction_id == tx_id).all()
        mismatch = (
            db.query(ReconciliationRecord)
            .filter(ReconciliationRecord.transaction_id == tx_id)
            .first()
        )
        progress = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == 2).first()

        # Double balance application: 12500 - 2*500 = 11500, 45000 + 2*500 = 46000
        assert acct2 is not None and acct2.balance == Decimal("11500.00")
        assert acct3 is not None and acct3.balance == Decimal("46000.00")
        # Duplicate ledger entries: 4 rows instead of 2
        assert len(entries) == 4
        assert mismatch is not None and mismatch.status == "mismatch"
        assert progress is not None and progress.stage_3_completed is True
