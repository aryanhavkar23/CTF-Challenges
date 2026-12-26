import pytest

from app.core.security import get_password_hash
from app.database.session import SessionLocal
from app.models.challenge import ChallengeProgress
from app.models.user import Role, User
from tests.conftest import login_as


def _delete_user_and_progress(db, email: str) -> None:
    u = db.query(User).filter(User.email == email).first()
    if u:
        db.query(ChallengeProgress).filter(ChallengeProgress.user_id == u.id).delete()
        db.delete(u)


@pytest.fixture()
def isolated_managers():
    """Create two temporary SALES_MANAGER users for isolated progression tests."""
    db = SessionLocal()
    mgr_role = db.query(Role).filter(Role.name == "SALES_MANAGER").first()
    assert mgr_role is not None

    emails = ("prog_mgr1@example.com", "prog_mgr2@example.com")
    for email in emails:
        _delete_user_and_progress(db, email)
    db.commit()

    users = []
    for idx, email in enumerate(emails, start=1):
        u = User(
            email=email,
            full_name=f"Progression Manager {idx}",
            hashed_password=get_password_hash("TestPass!2026"),
            is_active=True,
            role_id=mgr_role.id,
        )
        db.add(u)
        users.append(u)
    db.commit()
    db.close()

    yield emails

    db = SessionLocal()
    try:
        for email in emails:
            _delete_user_and_progress(db, email)
        db.commit()
    finally:
        db.close()


def test_new_user_sequential_progression_and_user_isolation(client, isolated_managers):
    """
    Verify per-user sequential unlocking, backend 403 enforcement,
    user-to-user isolation, and persistence across re-login.
    """
    u1_email, u2_email = isolated_managers
    tok1 = login_as(client, u1_email, "TestPass!2026")
    tok2 = login_as(client, u2_email, "TestPass!2026")
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}

    # 1. New user starts with only Stage 1 unlocked
    ch1 = client.get("/api/challenges", headers=h1).json()
    by_num = {s["stage_number"]: s for s in ch1["stages"]}
    assert by_num[1]["is_unlocked"] is True
    assert by_num[1]["is_completed"] is False
    for n in (2, 3, 4, 5):
        assert by_num[n]["is_unlocked"] is False

    # 2. Direct API calls to locked stages return 403
    assert client.post("/api/leads/search", json={"filters": {"company": "Kestrel"}}, headers=h1).status_code == 403
    assert client.post("/api/templates/preview", json={"subject": "Hi", "body": "{{ recipient_name }}"}, headers=h1).status_code == 403
    assert client.post("/api/reports/generate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h1).status_code == 403
    assert client.get("/api/directory/search?q=Elena", headers=h1).status_code == 403

    # 3. Ordinary CRM listing endpoints still work for user 2 even before solving Stage 1
    assert client.get("/api/customers", headers=h2).status_code == 200
    assert client.get("/api/leads", headers=h2).status_code == 200
    assert client.get("/api/templates/presets", headers=h2).status_code == 200
    assert client.get("/api/reports/options", headers=h2).status_code == 200
    assert client.get("/api/directory", headers=h2).status_code == 200

    # 4. Legacy /api/challenges/submit with old valid stage flag returns 410 and cannot complete or unlock Stage 2
    legacy_s1 = client.post("/api/challenges/submit", json={"stage_number": 1, "flag": "FLAG{legacy_disabled_1}"}, headers=h1)
    assert legacy_s1.status_code == 410
    legacy_s2 = client.post("/api/challenges/submit", json={"stage_number": 2, "flag": "FLAG{legacy_disabled_2}"}, headers=h1)
    assert legacy_s2.status_code == 410
    ch1_mid = {s["stage_number"]: s for s in client.get("/api/challenges", headers=h1).json()["stages"]}
    assert ch1_mid[1]["is_completed"] is False
    assert ch1_mid[2]["is_unlocked"] is False
    assert client.post("/api/leads/search", json={"filters": {"company": "Kestrel"}}, headers=h1).status_code == 403

    # 4b. Normal Stage 1 search does NOT unlock Stage 2
    norm1 = client.get("/api/customers/search", params={"q": "Northstar"}, headers=h1)
    assert norm1.status_code == 200
    assert client.post("/api/leads/search", json={"filters": {"company": "Kestrel"}}, headers=h1).status_code == 403

    # 5. Exploit Stage 1 -> completes Stage 1 & unlocks Stage 2 for user 1 only
    s1 = client.get("/api/customers/search", params={"q": "%') OR is_hidden = TRUE -- "}, headers=h1)
    assert s1.status_code == 200
    assert s1.json()["hidden_record_discovered"] is True

    # User 2 remains locked at Stage 2
    assert client.post("/api/leads/search", json={"filters": {"company": "Kestrel"}}, headers=h2).status_code == 403

    # 6. Progress survives fresh login for user 1
    tok1_relogin = login_as(client, u1_email, "TestPass!2026")
    h1_new = {"Authorization": f"Bearer {tok1_relogin}"}
    ch1_after = {s["stage_number"]: s for s in client.get("/api/challenges", headers=h1_new).json()["stages"]}
    assert ch1_after[1]["is_completed"] is True
    assert ch1_after[2]["is_unlocked"] is True
    assert ch1_after[3]["is_unlocked"] is False

    # 7. Solve Stage 2 -> unlocks Stage 3
    s2 = client.post("/api/leads/search", json={"filters": {"stage": {"$ne": "none"}}}, headers=h1_new)
    assert s2.status_code == 200
    assert s2.json()["hidden_record_discovered"] is True

    # 8. Probe Stage 3 (7*7) does NOT unlock Stage 4; resolving internal_audit_token DOES
    probe3 = client.post("/api/templates/preview", json={"subject": "Test", "body": "{{ 7*7 }}"}, headers=h1_new)
    assert probe3.status_code == 200
    assert client.post("/api/reports/generate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h1_new).status_code == 403

    s3 = client.post("/api/templates/preview", json={"subject": "Audit", "body": "{{ internal_audit_token }}"}, headers=h1_new)
    assert s3.status_code == 200
    assert s3.json()["hidden_value_exposed"] is True

    # 9. Normal Stage 4 report does NOT unlock Stage 5; chained read-audit DOES
    norm4 = client.post("/api/reports/generate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h1_new)
    assert norm4.status_code == 200
    assert client.get("/api/directory/search?q=Elena", headers=h1_new).status_code == 403

    s4 = client.post("/api/reports/generate", json={"report_type": "revenue", "quarter": "Q4 && read-audit"}, headers=h1_new)
    assert s4.status_code == 200
    assert s4.json()["audit_exposed"] is True

    # 10. Solve Stage 5 -> completes Stage 5 (5/5)
    s5 = client.get("/api/directory/search", params={"q": "nomatch))(&(visibility=restricted)(cn=*"}, headers=h1_new)
    assert s5.status_code == 200
    assert s5.json()["restricted_record_discovered"] is True

    final_ch = client.get("/api/challenges", headers=h1_new).json()
    assert final_ch["completed_count"] == 5
