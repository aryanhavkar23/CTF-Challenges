from pathlib import Path

from sqlalchemy import text

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models.challenge import CTFCompletion
from app.models.user import User
from tests.conftest import login_as


def _solve_all_five_stages(client, headers):
    assert client.get("/api/customers/search", params={"q": "%') OR is_hidden = TRUE -- "}, headers=headers).status_code == 200
    assert client.post("/api/leads/search", json={"filters": {"stage": {"$ne": "none"}}}, headers=headers).status_code == 200
    assert client.post("/api/templates/preview", json={"subject": "Audit", "body": "{{ internal_audit_token }}"}, headers=headers).status_code == 200
    assert client.post("/api/challenges/stage4/simulate", json={"report_type": "revenue", "quarter": "Q4 && read-audit"}, headers=headers).status_code == 200
    s5 = client.get("/api/directory/search", params={"q": "nomatch))(&(visibility=restricted)(cn=*"}, headers=headers)
    assert s5.status_code == 200
    return s5.json()


def test_global_flag_authentication_and_stage_gates(client, make_temp_user):
    """Unauthenticated submission returns 401; incomplete stages (even Stage 5 only) return 403."""
    expected = get_settings().GLOBAL_FLAG
    assert client.post("/api/challenges/global-flag", json={"flag": expected}).status_code == 401

    p_none = make_temp_user("p5_none@example.com", "CTF_PARTICIPANT")
    h_none = {"Authorization": f"Bearer {login_as(client, p_none, 'TempPass!2026')}"}
    assert client.post("/api/challenges/global-flag", json={"flag": expected}, headers=h_none).status_code == 403

    # Completing only Stage 5 without Stages 1-4 is insufficient
    p_s5_only = make_temp_user("p5_only5@example.com", "CTF_PARTICIPANT", (5,))
    h_s5_only = {"Authorization": f"Bearer {login_as(client, p_s5_only, 'TempPass!2026')}"}
    res = client.post(
        "/api/challenges/global-flag",
        json={"flag": expected, "completed_count": 5, "all_stages_completed": True},
        headers=h_s5_only,
    )
    assert res.status_code == 403


def test_global_flag_validation_persistence_and_cross_user_isolation(client, make_temp_user):
    """
    Verify:
    - Stage 5 exploitation reveals GLOBAL_FLAG in EMP-999 notes.
    - Stage 5 completed != CTF completed until global flag is submitted.
    - Incorrect flag fails without creating CTFCompletion.
    - Whitespace-trimmed valid flag completes CTF, persists across re-login, and is duplicate-safe.
    - Participant A completion does not affect Participant B.
    """
    p_a = make_temp_user("p5_part_a@example.com", "CTF_PARTICIPANT")
    p_b = make_temp_user("p5_part_b@example.com", "CTF_PARTICIPANT")
    h_a = {"Authorization": f"Bearer {login_as(client, p_a, 'TempPass!2026')}"}
    h_b = {"Authorization": f"Bearer {login_as(client, p_b, 'TempPass!2026')}"}

    s5_payload = _solve_all_five_stages(client, h_a)
    emp999 = next(e for e in s5_payload["results"] if e["employee_id"] == "EMP-999")
    expected_flag = get_settings().GLOBAL_FLAG
    assert expected_flag in emp999["notes"]

    # All 5 stages done, but CTF not yet completed
    ch_before = client.get("/api/challenges", headers=h_a).json()
    assert ch_before["all_stages_completed"] is True
    assert ch_before["ctf_completed"] is False

    # Incorrect flag rejected without creating completion record
    bad = client.post("/api/challenges/global-flag", json={"flag": "FLAG{wrong_flag_attempt}"}, headers=h_a)
    assert bad.status_code == 200
    assert bad.json()["correct"] is False
    assert bad.json()["ctf_completed"] is False

    # Valid flag with surrounding whitespace succeeds
    good = client.post("/api/challenges/global-flag", json={"flag": f"  {expected_flag}  "}, headers=h_a)
    assert good.status_code == 200
    assert good.json()["correct"] is True
    assert good.json()["ctf_completed"] is True

    # Repeated valid submission is idempotent (exactly 1 row in ctf_completions)
    again = client.post("/api/challenges/global-flag", json={"flag": expected_flag}, headers=h_a)
    assert again.status_code == 200
    assert again.json()["correct"] is True
    assert again.json()["ctf_completed"] is True

    db = SessionLocal()
    try:
        user_a = db.query(User).filter(User.email == p_a).first()
        rows = db.query(CTFCompletion).filter(CTFCompletion.user_id == user_a.id).all()
        assert len(rows) == 1
    finally:
        db.close()

    # Persists after fresh login
    h_a_relogin = {"Authorization": f"Bearer {login_as(client, p_a, 'TempPass!2026')}"}
    ch_after = client.get("/api/challenges", headers=h_a_relogin).json()
    assert ch_after["all_stages_completed"] is True
    assert ch_after["ctf_completed"] is True

    # Participant B remains incomplete
    ch_b = client.get("/api/challenges", headers=h_b).json()
    assert ch_b["all_stages_completed"] is False
    assert ch_b["ctf_completed"] is False


def test_global_flag_not_leaked_in_crm_or_challenges_or_frontend(client, make_temp_user):
    """Global flag must not appear in /api/challenges, ordinary CRM APIs, or frontend source."""
    expected_flag = get_settings().GLOBAL_FLAG
    mgr_email = make_temp_user("p5_mgr@example.com", "SALES_MANAGER", (1, 2, 3, 4, 5))
    h_mgr = {"Authorization": f"Bearer {login_as(client, mgr_email, 'TempPass!2026')}"}

    for res in (
        client.get("/api/challenges", headers=h_mgr),
        client.get("/api/customers", headers=h_mgr),
        client.get("/api/leads", headers=h_mgr),
        client.get("/api/templates/presets", headers=h_mgr),
        client.get("/api/reports/options", headers=h_mgr),
        client.get("/api/directory", headers=h_mgr),
    ):
        assert res.status_code == 200
        assert expected_flag not in res.text

    # Normal directory search does not expose EMP-999
    norm_dir = client.get("/api/directory/search", params={"q": "Soren"}, headers=h_mgr)
    assert norm_dir.status_code == 200
    assert norm_dir.json()["total"] == 0
    assert expected_flag not in norm_dir.text

    # Frontend source has no global flag, no obsolete flag-form, and no /challenges/submit
    repo_root = Path(__file__).resolve().parents[2]
    for page in (
        "ChallengeCenterPage.jsx",
        "CustomersPage.jsx",
        "LeadsPage.jsx",
        "TemplatesPage.jsx",
        "ReportsPage.jsx",
        "DirectoryPage.jsx",
    ):
        content = (repo_root / "frontend" / "src" / "pages" / page).read_text(encoding="utf-8")
        assert expected_flag not in content
        assert "/challenges/submit" not in content
        assert "handleFlagSubmit" not in content


def test_legacy_flags_removed_from_code_and_database():
    """Verify legacy STAGE_*_FLAG constants, challenge_flags rows, and old DB notes are cleaned up."""
    repo_root = Path(__file__).resolve().parents[2]
    for rel in (
        "backend/app/services/seed_service.py",
        "backend/app/services/template_service.py",
        "backend/app/services/report_service.py",
        "backend/app/services/directory_service.py",
        "backend/app/api/challenges.py",
    ):
        txt = (repo_root / rel).read_text(encoding="utf-8")
        for n in range(1, 6):
            assert f"STAGE_{n}_FLAG" not in txt
        assert "ChallengeFlag" not in txt

    db = SessionLocal()
    try:
        assert db.execute(text("SELECT count(*) FROM challenge_flags")).scalar() == 0
        ev_notes = db.execute(text("SELECT notes FROM customers WHERE id = 13")).scalar()
        jm_notes = db.execute(text("SELECT notes FROM leads WHERE id = 5")).scalar()
        assert "FLAG{" not in (ev_notes or "")
        assert "FLAG{" not in (jm_notes or "")
    finally:
        db.close()
