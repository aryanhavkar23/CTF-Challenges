from concurrent.futures import ThreadPoolExecutor
import threading

from fastapi.testclient import TestClient

from app.database.seed import GHOST_REFERENCE_ID, reset_and_seed_database
from app.database.session import SessionLocal
from app.main import app as fastapi_app
from app.models.audit_log import AuditLog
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


def test_stage4_requires_auth_and_blocks_unrelated_or_invalid_transitions():
    assert (
        client.patch("/api/v1/transactions/11/status", json={"status": "reversed"}).status_code
        == 401
    )

    headers = _auth_headers()

    # Unrelated transaction belonging to another user (id=14) must be rejected (403)
    foreign = client.patch(
        "/api/v1/transactions/14/status",
        headers=headers,
        json={"status": "reversed"},
    )
    assert foreign.status_code == 403

    # Ghost transaction (id=999) must not be accessible
    ghost = client.patch(
        "/api/v1/transactions/999/status",
        headers=headers,
        json={"status": "reversed"},
    )
    assert ghost.status_code == 404

    # Normal completed transaction (id=11) without a mismatch cannot be reversed
    invalid_normal = client.patch(
        "/api/v1/transactions/11/status",
        headers=headers,
        json={"status": "reversed"},
    )
    assert invalid_normal.status_code == 400


def test_stage4_reverses_mismatched_transaction_preserving_ledger_and_returning_ghost_ref():
    with SessionLocal() as db:
        reset_and_seed_database(db, recreate_schema=False)

    headers = _auth_headers()

    # Trigger Stage 3 mismatch deterministically first
    create_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_id": 3,
            "amount": "250.00",
            "execution_mode": "pending",
            "description": "Stage 4 prerequisite",
        },
    )
    assert create_resp.status_code == 201
    tx_id = create_resp.json()["id"]

    barrier = threading.Barrier(2, timeout=10)
    banking_service._test_race_barrier_hook = barrier.wait
    try:
        def worker():
            with SessionLocal() as thread_db:
                user = thread_db.query(User).filter(User.id == 2).first()
                assert user is not None
                banking_service.process_pending_transfer(
                    thread_db,
                    transaction_id=tx_id,
                    current_user=user,
                    ip_address="127.0.0.1",
                )

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(worker)
            f2 = pool.submit(worker)
            f1.result()
            f2.result()
    finally:
        banking_service._test_race_barrier_hook = None

    # Now invoke Stage 4 status override as standard user
    patch_resp = client.patch(
        f"/api/v1/transactions/{tx_id}/status",
        headers=headers,
        json={"status": "reversed", "reason": "Duplicate execution discrepancy"},
    )
    assert patch_resp.status_code == 200
    body = patch_resp.json()
    assert body["previous_status"] == "completed"
    assert body["status"] == "reversed"
    assert body["reconciliation_status"] == "discrepancy_escalated"
    assert body["ghost_ref"] == GHOST_REFERENCE_ID
    assert body["ledger_endpoint"] == "/api/v1/ledger/ghost-record"
    assert body["ledger_entries_preserved"] == 4

    with SessionLocal() as db:
        entries = db.query(LedgerEntry).filter(LedgerEntry.transaction_id == tx_id).all()
        assert len(entries) == 4  # Original ledger entries preserved, not deleted

        recon = (
            db.query(ReconciliationRecord)
            .filter(ReconciliationRecord.transaction_id == tx_id)
            .first()
        )
        assert recon is not None and recon.status == "discrepancy_escalated"
        assert recon.escalation_reference == GHOST_REFERENCE_ID

        audit = (
            db.query(AuditLog)
            .filter(
                AuditLog.action == "TRANSACTION_STATUS_OVERRIDDEN",
                AuditLog.resource_id == str(tx_id),
            )
            .first()
        )
        assert audit is not None

        progress = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == 2).first()
        assert progress is not None
        assert progress.stage_4_completed is True
        assert progress.discovered_ghost_ref == GHOST_REFERENCE_ID
