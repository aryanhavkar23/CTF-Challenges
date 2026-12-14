from concurrent.futures import ThreadPoolExecutor
import re
import threading

from fastapi.testclient import TestClient

from app.database.seed import GHOST_REFERENCE_ID, reset_and_seed_database
from app.database.session import SessionLocal
from app.main import app as fastapi_app
from app.models.challenge import ChallengeProgress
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


def test_stage5_requires_auth_and_blocks_incomplete_chain():
    assert (
        client.get(f"/api/v1/ledger/ghost-record?ref={GHOST_REFERENCE_ID}").status_code == 401
    )
    assert (
        client.post("/api/v1/challenge/submit-flag", json={"flag": "BLACKLEDGER{0000}"}).status_code
        == 401
    )

    with SessionLocal() as db:
        reset_and_seed_database(db, recreate_schema=False)

    headers = _auth_headers()
    # Direct access before completing stages 1-4 must be rejected with 403
    resp = client.get(f"/api/v1/ledger/ghost-record?ref={GHOST_REFERENCE_ID}", headers=headers)
    assert resp.status_code == 403

    sub_resp = client.post(
        "/api/v1/challenge/submit-flag",
        headers=headers,
        json={"flag": "BLACKLEDGER{invalid}"},
    )
    assert sub_resp.status_code == 403


def test_stage5_full_end_to_end_chain_and_flag_verification():
    with SessionLocal() as db:
        reset_and_seed_database(db, recreate_schema=False)

    headers = _auth_headers()

    # Stage 1: IDOR on account 4 and transaction 14
    assert client.get("/api/v1/accounts/4", headers=headers).status_code == 200
    assert client.get("/api/v1/transactions/14", headers=headers).status_code == 200

    # Stage 2: Negative transfer business logic flaw
    neg_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_id": 4,
            "amount": "-1000.00",
        },
    )
    assert neg_resp.status_code == 201

    # Stage 3: Pending transfer + concurrent double execution
    pending_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_id": 3,
            "amount": "300.00",
            "execution_mode": "pending",
        },
    )
    assert pending_resp.status_code == 201
    tx_id = pending_resp.json()["id"]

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

    # Stage 4: Transaction status override on mismatched transaction
    patch_resp = client.patch(
        f"/api/v1/transactions/{tx_id}/status",
        headers=headers,
        json={"status": "reversed", "reason": "Full chain escalation"},
    )
    assert patch_resp.status_code == 200
    ghost_ref = patch_resp.json()["ghost_ref"]
    assert ghost_ref == GHOST_REFERENCE_ID

    # Stage 5A: Wrong reference must return 404
    wrong_ref = client.get("/api/v1/ledger/ghost-record?ref=WRONG-REF", headers=headers)
    assert wrong_ref.status_code == 404

    # Stage 5B: Valid reference returns Ghost Record and deterministic flag
    ghost_resp = client.get(f"/api/v1/ledger/ghost-record?ref={ghost_ref}", headers=headers)
    assert ghost_resp.status_code == 200
    ghost_data = ghost_resp.json()
    assert ghost_data["account_number"] == "BL-GHOST-0099"
    assert ghost_data["reference_id"] == GHOST_REFERENCE_ID
    flag = ghost_data["flag"]
    assert re.fullmatch(r"BLACKLEDGER\{[0-9a-f]{24}\}", flag)

    # Stage 5C: Incorrect flag rejected
    bad_flag = client.post(
        "/api/v1/challenge/submit-flag",
        headers=headers,
        json={"flag": "BLACKLEDGER{000000000000000000000000}"},
    )
    assert bad_flag.status_code == 400

    with SessionLocal() as db:
        progress = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == 2).first()
        assert progress is not None and progress.stage_5_completed is False

    # Stage 5D: Correct flag verified and recorded
    good_flag = client.post(
        "/api/v1/challenge/submit-flag",
        headers=headers,
        json={"flag": flag},
    )
    assert good_flag.status_code == 200
    assert good_flag.json()["status"] == "verified"
    assert good_flag.json()["stage_5_completed"] is True
    assert good_flag.json()["challenge_completed"] is True

    with SessionLocal() as db:
        progress = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == 2).first()
        assert progress is not None
        assert progress.stage_5_completed is True
        assert progress.completed_at is not None
