from datetime import timedelta

import jwt
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.seed import reset_and_seed_database
from app.database.session import SessionLocal
from app.main import app as fastapi_app
from app.models.session import UserSession
from app.models.user import User

client = TestClient(fastapi_app)

PARTICIPANT_EMAIL = "alex.mercer@blackledger.local"
PARTICIPANT_PASSWORD = "Mercer#Ledger2026"


def setup_module():
    with SessionLocal() as db:
        reset_and_seed_database(db, recreate_schema=False)


def test_bcrypt_hashing_and_verification():
    hashed = hash_password("TestSecret!2026")
    assert hashed.startswith("$2b$") or hashed.startswith("$2a$")
    assert verify_password("TestSecret!2026", hashed) is True
    assert verify_password("WrongSecret", hashed) is False


def test_login_success_and_me_endpoint():
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": PARTICIPANT_EMAIL, "password": PARTICIPANT_PASSWORD},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == PARTICIPANT_EMAIL
    assert body["user"]["role"] == "user"
    assert "password_hash" not in body["user"]

    token = body["access_token"]
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == PARTICIPANT_EMAIL


def test_login_invalid_password_and_unknown_user():
    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": PARTICIPANT_EMAIL, "password": "WrongPassword123"},
    )
    assert bad_pw.status_code == 401

    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@blackledger.local", "password": PARTICIPANT_PASSWORD},
    )
    assert unknown.status_code == 401


def test_protected_route_missing_token():
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_protected_route_invalid_and_tampered_token():
    resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert resp.status_code == 401

    # Unsigned 'none' algorithm token must be rejected
    none_token = jwt.encode({"sub": "2", "jti": "fake"}, key="", algorithm="none")
    resp_none = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {none_token}"},
    )
    assert resp_none.status_code == 401

    # Wrong-secret token must be rejected
    wrong_secret = jwt.encode(
        {"sub": "2", "jti": "fake", "iat": 1700000000, "exp": 9999999999},
        key="wrong-secret-key",
        algorithm="HS256",
    )
    resp_wrong = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {wrong_secret}"},
    )
    assert resp_wrong.status_code == 401


def test_protected_route_expired_token():
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == PARTICIPANT_EMAIL).first()
        assert user is not None
        expired_token, jti, expires_at = create_access_token(
            user_id=user.id,
            email=user.email,
            role=user.role,
            expires_delta=timedelta(seconds=-30),
        )
        db.add(
            UserSession(
                user_id=user.id,
                jti=jti,
                is_revoked=False,
                expires_at=expires_at,
            )
        )
        db.commit()

    resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert resp.status_code == 401


def test_logout_revokes_session_and_blocks_reuse():
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": PARTICIPANT_EMAIL, "password": PARTICIPANT_PASSWORD},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    sessions_resp = client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sessions_resp.status_code == 200
    assert len(sessions_resp.json()) >= 1

    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logout_resp.status_code == 200
    assert logout_resp.json()["detail"] == "Session terminated"

    # Reusing token after logout must fail
    after_logout = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert after_logout.status_code == 401
