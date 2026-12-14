from fastapi.testclient import TestClient

from app.database.seed import reset_and_seed_database
from app.database.session import SessionLocal
from app.main import app as fastapi_app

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
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_dashboard_and_accounts_scoped_to_user():
    headers = _auth_headers()
    dash = client.get("/api/v1/dashboard", headers=headers)
    assert dash.status_code == 200
    data = dash.json()
    assert len(data["accounts"]) == 2
    assert float(data["total_balance"]) == 57500.00

    # Standard summary endpoint must block access to another user's account (id=4)
    forbidden = client.get("/api/v1/accounts/4/summary", headers=headers)
    assert forbidden.status_code == 403

    # Ghost account (id=99) must not be disclosed
    ghost = client.get("/api/v1/accounts/99/summary", headers=headers)
    assert ghost.status_code == 404


def test_standard_transfer_and_transaction_history():
    headers = _auth_headers()
    # Positive transfer between owned accounts 2 -> 3
    tx_resp = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_number": "BL-SAV-1003",
            "amount": "500.00",
            "description": "Phase 3 standard transfer test",
        },
    )
    assert tx_resp.status_code == 201
    tx = tx_resp.json()
    assert tx["status"] == "completed"
    assert float(tx["amount"]) == 500.00

    # Zero transfer must be rejected
    bad_tx = client.post(
        "/api/v1/transfers",
        headers=headers,
        json={
            "source_account_id": 2,
            "destination_account_number": "BL-SAV-1003",
            "amount": "0.00",
        },
    )
    assert bad_tx.status_code == 400

    # Transaction detail for own transaction succeeds, foreign transaction (id=14) returns 403
    own_detail = client.get(f"/api/v1/transactions/{tx['id']}/detail", headers=headers)
    assert own_detail.status_code == 200
    assert len(own_detail.json()["ledger_entries"]) == 2

    foreign_detail = client.get("/api/v1/transactions/14/detail", headers=headers)
    assert foreign_detail.status_code == 403


def test_beneficiaries_reconciliation_and_profile():
    headers = _auth_headers()
    add_ben = client.post(
        "/api/v1/beneficiaries",
        headers=headers,
        json={
            "name": "Ops Clearing",
            "account_number": "BL-OPS-0001",
            "bank_label": "Black Ledger Treasury",
        },
    )
    assert add_ben.status_code == 201
    ben_id = add_ben.json()["id"]

    list_ben = client.get("/api/v1/beneficiaries", headers=headers)
    assert list_ben.status_code == 200
    assert any(b["id"] == ben_id for b in list_ben.json())

    del_ben = client.delete(f"/api/v1/beneficiaries/{ben_id}", headers=headers)
    assert del_ben.status_code == 204

    recon = client.get("/api/v1/reconciliation", headers=headers)
    assert recon.status_code == 200
    assert len(recon.json()) >= 1

    prof = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Alex Mercer", "department": "Treasury Risk"},
    )
    assert prof.status_code == 200
    assert prof.json()["department"] == "Treasury Risk"
