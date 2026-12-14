from decimal import Decimal

from fastapi.testclient import TestClient

from app.database.seed import reset_and_seed_database
from app.database.session import SessionLocal
from app.main import app as fastapi_app
from app.models.account import Account
from app.models.challenge import ChallengeProgress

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


def test_stage2_requires_auth_and_source_ownership():
    assert (
        client.post(
            "/api/v1/transfers",
            json={
                "source_account_id": 2,
                "destination_account_id": 4,
                "amount": "-100.00",
            },
        ).status_code
        == 401
    )

    headers = _auth_headers()
    # Cannot initiate transfer from another user's account (id=4)
    unowned = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 4,
            "destination_account_id": 2,
            "amount": "100.00",
        },
    )
    assert unowned.status_code == 403


def test_stage2_rejects_zero_and_allows_positive():
    headers = _auth_headers()

    zero_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_id": 3,
            "amount": "0.00",
        },
    )
    assert zero_resp.status_code == 400

    pos_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_id": 3,
            "amount": "100.00",
            "description": "Positive transfer check",
        },
    )
    assert pos_resp.status_code == 201
    assert pos_resp.json()["status"] == "completed"


def test_stage2_negative_transfer_deterministic_balances_and_pending_mode():
    with SessionLocal() as db:
        reset_and_seed_database(db, recreate_schema=False)

    headers = _auth_headers()

    # Negative transfer from owned account 2 (12500.00) to account 4 (185000.00)
    neg_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_id": 4,
            "amount": "-2500.00",
            "description": "Negative adjustment test",
        },
    )
    assert neg_resp.status_code == 201
    body = neg_resp.json()
    assert body["status"] == "completed"
    assert "/api/v1/transfers/process" in (body["settlement_info"] or "")

    with SessionLocal() as db:
        acct2 = db.query(Account).filter(Account.id == 2).first()
        acct4 = db.query(Account).filter(Account.id == 4).first()
        progress = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == 2).first()
        assert acct2 is not None and acct2.balance == Decimal("15000.00")
        assert acct4 is not None and acct4.balance == Decimal("182500.00")
        assert progress is not None and progress.stage_2_completed is True

    # Pending execution mode creates a pending transaction without mutating balances
    pending_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_id": 3,
            "amount": "500.00",
            "execution_mode": "pending",
            "description": "Deferred settlement test",
        },
    )
    assert pending_resp.status_code == 201
    assert pending_resp.json()["status"] == "pending"
