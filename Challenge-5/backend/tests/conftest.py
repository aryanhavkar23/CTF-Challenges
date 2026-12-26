import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.security import get_password_hash
from app.database.session import SessionLocal, ctf_search_engine, engine
from app.main import app
from app.models.challenge import ChallengeProgress
from app.models.user import Role, User
from app.services.progression_service import mark_stage_completed
from app.services.seed_service import seed_database


@pytest.fixture(scope="session", autouse=True)
def ensure_seeded_db():
    """Verify PostgreSQL connectivity and ensure seed data is present."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


@pytest.fixture()
def client():
    return TestClient(app)


def login_as(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture()
def make_temp_user():
    """Create temporary isolated test users and clean up only those users and their progress."""
    created_emails: list[str] = []

    def _create(email: str, role_name: str, completed_stages: tuple[int, ...] = ()) -> str:
        db = SessionLocal()
        try:
            role = db.query(Role).filter(Role.name == role_name).first()
            assert role is not None
            existing = db.query(User).filter(User.email == email).first()
            if existing:
                db.query(ChallengeProgress).filter(ChallengeProgress.user_id == existing.id).delete()
                db.delete(existing)
                db.commit()

            user = User(
                email=email,
                full_name=f"Temp {role_name}",
                hashed_password=get_password_hash("TempPass!2026"),
                is_active=True,
                role_id=role.id,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            created_emails.append(email)

            for st in completed_stages:
                mark_stage_completed(db, user.id, st)
            return email
        finally:
            db.close()

    yield _create

    db = SessionLocal()
    try:
        for email in created_emails:
            u = db.query(User).filter(User.email == email).first()
            if u:
                db.query(ChallengeProgress).filter(ChallengeProgress.user_id == u.id).delete()
                db.delete(u)
        db.commit()
    finally:
        db.close()
