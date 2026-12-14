import re

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import get_settings
from app.database.seed import generate_deterministic_flag
from app.database.session import Base, engine
from app.main import app as fastapi_app
import app.models  # noqa: F401


EXPECTED_TABLES = {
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
}


def test_orm_metadata_contains_all_ten_tables():
    assert EXPECTED_TABLES.issubset(set(Base.metadata.tables.keys()))


def test_settings_bind_localhost_only():
    settings = get_settings()
    assert settings.APP_HOST in {"127.0.0.1", "localhost"}
    assert settings.POSTGRES_DB == "black_ledger"
    assert settings.POSTGRES_USER == "black_ledger_user"


def test_deterministic_flag_format_and_stability():
    flag1 = generate_deterministic_flag()
    flag2 = generate_deterministic_flag()
    assert flag1 == flag2
    assert re.fullmatch(r"BLACKLEDGER\{[0-9a-f]{24}\}", flag1)


def test_postgres_connectivity_and_seeded_tables():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT current_database(), current_user")).fetchone()
        assert result is not None
        assert result[0] == "black_ledger"
        assert result[1] == "black_ledger_user"

        rows = conn.execute(
            text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public'"
            )
        ).fetchall()
        existing_tables = {row[0] for row in rows}
        assert EXPECTED_TABLES.issubset(existing_tables)

        user_count = conn.execute(text("SELECT COUNT(*) FROM users")).scalar_one()
        account_count = conn.execute(text("SELECT COUNT(*) FROM accounts")).scalar_one()
        flag_count = conn.execute(text("SELECT COUNT(*) FROM challenge_flags")).scalar_one()
        assert user_count == 4
        assert account_count == 5
        assert flag_count == 1


def test_health_endpoint():
    client = TestClient(fastapi_app)
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["database"] == "connected"
