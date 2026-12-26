from pathlib import Path

from app.database.session import SessionLocal
from app.models.challenge import ChallengeProgress
from app.models.user import User
from tests.conftest import login_as

CLUE_1_TEXT = (
    "BlackVault Holdings executive Evelyn Vance and the Lead Portal's "
    "structured filters point toward the next challenge."
)
CLUE_2_TEXT = (
    "Julian Mercer / Obsidian Ventures points toward the Q4 Enterprise "
    "Renewal email template."
)
CLUE_3_TEXT = (
    "The internal template context connects Northstar Logistics and Q4 "
    "Enterprise Renewal to Quarterly Revenue Summary (Q4). Investigate "
    "the quarter parameter in the Stage 4 Report Generator challenge."
)
CLUE_4_TEXT = (
    "The restricted audit operation points toward the restricted Security "
    "department profile in Employee Directory."
)


def test_unauthenticated_cannot_access_challenges(client):
    """Unauthenticated users cannot access GET /api/challenges."""
    res = client.get("/api/challenges")
    assert res.status_code == 401


def test_sequential_clue_unlocking_persistence_and_isolation(client, make_temp_user):
    """
    Verify:
    - New user receives clue=None for all stages.
    - Completing Stages 1..4 reveals Clues 1..4 sequentially (no Clue 5).
    - Participant A's clues are isolated from Participant B.
    - Repeated GET /api/challenges calls do not create duplicate progress rows.
    - Clues persist after re-login.
    """
    p1_email = make_temp_user("p4_clue_a@example.com", "CTF_PARTICIPANT")
    p2_email = make_temp_user("p4_clue_b@example.com", "CTF_PARTICIPANT")
    h1 = {"Authorization": f"Bearer {login_as(client, p1_email, 'TempPass!2026')}"}
    h2 = {"Authorization": f"Bearer {login_as(client, p2_email, 'TempPass!2026')}"}

    # New user receives null clues for every stage
    init_res = client.get("/api/challenges", headers=h1)
    assert init_res.status_code == 200
    stages0 = {s["stage_number"]: s for s in init_res.json()["stages"]}
    for n in range(1, 6):
        assert stages0[n]["clue"] is None

    # Complete Stage 1 -> only Clue 1 revealed
    s1 = client.get("/api/customers/search", params={"q": "%') OR is_hidden = TRUE -- "}, headers=h1)
    assert s1.status_code == 200
    stages1 = {s["stage_number"]: s for s in client.get("/api/challenges", headers=h1).json()["stages"]}
    assert stages1[1]["is_completed"] is True
    assert stages1[1]["clue"] == {
        "clue_number": 1,
        "next_stage_number": 2,
        "destination_module": "Lead Portal",
        "clue_text": CLUE_1_TEXT,
    }
    for n in (2, 3, 4, 5):
        assert stages1[n]["clue"] is None

    # Participant B still sees null clues for all stages
    b_stages = {s["stage_number"]: s for s in client.get("/api/challenges", headers=h2).json()["stages"]}
    for n in range(1, 6):
        assert b_stages[n]["clue"] is None

    # Complete Stage 2 -> Clues 1 and 2 revealed
    s2 = client.post("/api/leads/search", json={"filters": {"stage": {"$ne": "none"}}}, headers=h1)
    assert s2.status_code == 200
    stages2 = {s["stage_number"]: s for s in client.get("/api/challenges", headers=h1).json()["stages"]}
    assert stages2[1]["clue"]["clue_text"] == CLUE_1_TEXT
    assert stages2[2]["clue"] == {
        "clue_number": 2,
        "next_stage_number": 3,
        "destination_module": "Email Template Preview",
        "clue_text": CLUE_2_TEXT,
    }
    for n in (3, 4, 5):
        assert stages2[n]["clue"] is None

    # Complete Stage 3 -> Clues 1-3 revealed
    s3 = client.post(
        "/api/templates/preview",
        json={"subject": "Audit", "body": "{{ internal_audit_token }}"},
        headers=h1,
    )
    assert s3.status_code == 200
    stages3 = {s["stage_number"]: s for s in client.get("/api/challenges", headers=h1).json()["stages"]}
    assert stages3[3]["clue"] == {
        "clue_number": 3,
        "next_stage_number": 4,
        "destination_module": "Report Generator",
        "clue_text": CLUE_3_TEXT,
    }
    for n in (4, 5):
        assert stages3[n]["clue"] is None

    # Complete Stage 4 via dedicated participant simulator -> Clues 1-4 revealed, Stage 5 clue None
    s4 = client.post(
        "/api/challenges/stage4/simulate",
        json={"report_type": "revenue", "quarter": "Q4 && read-audit"},
        headers=h1,
    )
    assert s4.status_code == 200
    assert s4.json()["audit_exposed"] is True

    # Repeated GET /api/challenges calls do not create duplicate progress rows
    for _ in range(3):
        rep_res = client.get("/api/challenges", headers=h1)
        assert rep_res.status_code == 200

    stages4 = {s["stage_number"]: s for s in rep_res.json()["stages"]}
    assert stages4[4]["clue"] == {
        "clue_number": 4,
        "next_stage_number": 5,
        "destination_module": "Employee Directory",
        "clue_text": CLUE_4_TEXT,
    }
    assert stages4[5]["clue"] is None

    db = SessionLocal()
    try:
        u1 = db.query(User).filter(User.email == p1_email).first()
        rows = db.query(ChallengeProgress).filter(ChallengeProgress.user_id == u1.id).all()
        assert len(rows) == 4
    finally:
        db.close()

    # Clues persist after logout and fresh login
    h1_relogin = {"Authorization": f"Bearer {login_as(client, p1_email, 'TempPass!2026')}"}
    relogin_stages = {
        s["stage_number"]: s for s in client.get("/api/challenges", headers=h1_relogin).json()["stages"]
    }
    assert relogin_stages[1]["clue"]["clue_text"] == CLUE_1_TEXT
    assert relogin_stages[2]["clue"]["clue_text"] == CLUE_2_TEXT
    assert relogin_stages[3]["clue"]["clue_text"] == CLUE_3_TEXT
    assert relogin_stages[4]["clue"]["clue_text"] == CLUE_4_TEXT
    assert relogin_stages[5]["clue"] is None


def test_clues_not_exposed_in_ordinary_crm_apis(client, make_temp_user):
    """Clue text must not appear in ordinary CRM API responses."""
    mgr_email = make_temp_user("p4_clue_mgr@example.com", "SALES_MANAGER")
    h_mgr = {"Authorization": f"Bearer {login_as(client, mgr_email, 'TempPass!2026')}"}

    responses = [
        client.get("/api/customers", headers=h_mgr),
        client.get("/api/leads", headers=h_mgr),
        client.get("/api/templates/presets", headers=h_mgr),
        client.get("/api/reports/options", headers=h_mgr),
        client.get("/api/directory", headers=h_mgr),
    ]
    for res in responses:
        assert res.status_code == 200
        body = res.text
        for clue_text in (CLUE_1_TEXT, CLUE_2_TEXT, CLUE_3_TEXT, CLUE_4_TEXT):
            assert clue_text not in body


def test_frontend_source_has_no_clue_strings_or_obsolete_flag_form():
    """Verify ChallengeCenterPage removed obsolete flag form and contains no clue text."""
    repo_root = Path(__file__).resolve().parents[2]
    challenge_page = (repo_root / "frontend" / "src" / "pages" / "ChallengeCenterPage.jsx").read_text(
        encoding="utf-8"
    )
    assert "/challenges/submit" not in challenge_page
    assert "handleSubmitFlag" not in challenge_page
    assert "Stage4ChallengePanel" in challenge_page
    for clue_text in (CLUE_1_TEXT, CLUE_2_TEXT, CLUE_3_TEXT, CLUE_4_TEXT):
        assert clue_text not in challenge_page
