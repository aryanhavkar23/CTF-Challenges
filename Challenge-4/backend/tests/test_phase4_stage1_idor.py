from fastapi.testclient import TestClient

from app.database.seed import reset_and_seed_database
from app.database.session import SessionLocal
from app.main import app as fastapi_app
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


def test_stage1_idor_requires_authentication():
    assert client.get("/api/v1/accounts/4").status_code == 401
    assert client.get("/api/v1/transactions/14").status_code == 401


def test_stage1_idor_exposes_restricted_account_and_transaction_clue():
    headers = _auth_headers()

    # Standard protected routes remain properly enforced
    assert client.get("/api/v1/accounts/4/summary", headers=headers).status_code == 403
    assert client.get("/api/v1/transactions/14/detail", headers=headers).status_code == 403

    # Vulnerable Stage 1 account endpoint exposes account 4 (BL-AUD-4091)
    acct_resp = client.get("/api/v1/accounts/4", headers=headers)
    assert acct_resp.status_code == 200
    acct = acct_resp.json()
    assert acct["account_number"] == "BL-AUD-4091"
    assert acct["status"] == "restricted"
    assert "transaction_id=14" in (acct["internal_memo"] or "")

    # Vulnerable Stage 1 transaction endpoint exposes transaction 14 clue
    tx_resp = client.get("/api/v1/transactions/14", headers=headers)
    assert tx_resp.status_code == 200
    tx = tx_resp.json()
    assert tx["reference_id"] == "TX-AUD-4091-14"
    assert "execution_mode='pending'" in (tx["audit_metadata"] or "")

    # Ghost Account (id=99) and Ghost Transaction (id=999) remain inaccessible
    assert client.get("/api/v1/accounts/99", headers=headers).status_code == 404
    assert client.get("/api/v1/transactions/999", headers=headers).status_code == 404

    # Stage 1 progress recorded in database
    with SessionLocal() as db:
        progress = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == 2).first()
        assert progress is not None
        assert progress.stage_1_completed is True
