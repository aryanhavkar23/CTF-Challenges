from app.database.session import SessionLocal
from app.models.challenge import ChallengeProgress, ChallengeStage
from app.models.user import User
from tests.conftest import login_as


def test_four_role_endpoint_authorization_matrix(client, make_temp_user):
    """Verify explicit endpoint-level RBAC across all 4 roles."""
    part_email = make_temp_user("p36_part@example.com", "CTF_PARTICIPANT", (1, 2, 3))
    rep_email = make_temp_user("p36_rep@example.com", "SALES_REPRESENTATIVE", (1, 2, 3))
    mgr_email = make_temp_user("p36_mgr@example.com", "SALES_MANAGER", (1, 2, 3))
    admin_email = make_temp_user("p36_admin@example.com", "ADMIN", (1, 2, 3))

    h_part = {"Authorization": f"Bearer {login_as(client, part_email, 'TempPass!2026')}"}
    h_rep = {"Authorization": f"Bearer {login_as(client, rep_email, 'TempPass!2026')}"}
    h_mgr = {"Authorization": f"Bearer {login_as(client, mgr_email, 'TempPass!2026')}"}
    h_admin = {"Authorization": f"Bearer {login_as(client, admin_email, 'TempPass!2026')}"}

    # CTF_PARTICIPANT denied on CRM listing, dashboard, management reports, and admin settings
    assert client.get("/api/customers", headers=h_part).status_code == 403
    assert client.get("/api/customers/dashboard", headers=h_part).status_code == 403
    assert client.get("/api/reports/options", headers=h_part).status_code == 403
    assert client.post("/api/reports/generate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h_part).status_code == 403
    assert client.get("/api/settings", headers=h_part).status_code == 403

    # CTF_PARTICIPANT allowed on Stage 1 search, Stage 2 leads, Stage 3 templates, Stage 4 dedicated endpoints
    assert client.get("/api/customers/search?q=Northstar", headers=h_part).status_code == 200
    assert client.get("/api/leads", headers=h_part).status_code == 200
    assert client.get("/api/templates/presets", headers=h_part).status_code == 200
    assert client.get("/api/directory", headers=h_part).status_code == 200
    assert client.get("/api/challenges/stage4/options", headers=h_part).status_code == 200
    assert client.post("/api/challenges/stage4/simulate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h_part).status_code == 200

    # M3 preserved: SALES_REPRESENTATIVE gets 403 on both /api/reports/* and /api/challenges/stage4/*
    assert client.get("/api/reports/options", headers=h_rep).status_code == 403
    assert client.post("/api/reports/generate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h_rep).status_code == 403
    assert client.get("/api/challenges/stage4/options", headers=h_rep).status_code == 403
    assert client.post("/api/challenges/stage4/simulate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h_rep).status_code == 403

    # ADMIN and SALES_MANAGER keep /api/reports/*, denied on participant-only stage4 endpoint
    for hdr in (h_mgr, h_admin):
        assert client.get("/api/customers", headers=hdr).status_code == 200
        assert client.get("/api/customers/dashboard", headers=hdr).status_code == 200
        assert client.get("/api/reports/options", headers=hdr).status_code == 200
        assert client.post("/api/reports/generate", json={"report_type": "revenue", "quarter": "Q4"}, headers=hdr).status_code == 200
        assert client.get("/api/challenges/stage4/options", headers=hdr).status_code == 403
        assert client.post("/api/challenges/stage4/simulate", json={"report_type": "revenue", "quarter": "Q4"}, headers=hdr).status_code == 403

    # ADMIN-only settings
    assert client.get("/api/settings", headers=h_rep).status_code == 403
    assert client.get("/api/settings", headers=h_mgr).status_code == 403
    assert client.get("/api/settings", headers=h_admin).status_code == 200


def test_participant_stage1_sql_safety_and_m2_isolation(client, make_temp_user):
    """CTF_PARTICIPANT Stage 1 search preserves SQL safety; SALES_REPRESENTATIVE keeps M2."""
    part_email = make_temp_user("p36_s1_part@example.com", "CTF_PARTICIPANT")
    rep_email = make_temp_user("p36_s1_rep@example.com", "SALES_REPRESENTATIVE")
    h_part = {"Authorization": f"Bearer {login_as(client, part_email, 'TempPass!2026')}"}
    h_rep = {"Authorization": f"Bearer {login_as(client, rep_email, 'TempPass!2026')}"}

    # SQL safety blocks DDL/DML, stacked queries, and system catalogs for participant
    for bad_q in ("x'; DROP TABLE customers; --", "x' UNION SELECT pg_catalog.version() --"):
        assert client.get("/api/customers/search", params={"q": bad_q}, headers=h_part).status_code == 400

    # Participant can solve Stage 1 via SQLi
    s1 = client.get("/api/customers/search", params={"q": "%') OR is_hidden = TRUE -- "}, headers=h_part)
    assert s1.status_code == 200
    assert s1.json()["hidden_record_discovered"] is True

    # M2: SALES_REPRESENTATIVE remains isolated from manager-assigned customers even under SQLi
    rep_sqli = client.get("/api/customers/search", params={"q": "%') OR 1=1 -- "}, headers=h_rep)
    assert rep_sqli.status_code == 200
    assert "Suncrest Energy" not in {r["company"] for r in rep_sqli.json()["results"]}


def test_participant_full_progression_stage4_verification_and_isolation(client, make_temp_user):
    """
    Verify CTF_PARTICIPANT sequential progression 1->5, Stage 4 unlock gate & real
    exploitation verification, duplicate completion protection, and cross-user isolation.
    """
    p1_email = make_temp_user("p36_flow1@example.com", "CTF_PARTICIPANT")
    p2_email = make_temp_user("p36_flow2@example.com", "CTF_PARTICIPANT")
    h1 = {"Authorization": f"Bearer {login_as(client, p1_email, 'TempPass!2026')}"}
    h2 = {"Authorization": f"Bearer {login_as(client, p2_email, 'TempPass!2026')}"}

    # Stage 4 dedicated endpoints are locked (403) initially
    assert client.get("/api/challenges/stage4/options", headers=h1).status_code == 403
    assert client.post("/api/challenges/stage4/simulate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h1).status_code == 403

    # Complete Stages 1 -> 2 -> 3 for Participant 1
    assert client.get("/api/customers/search", params={"q": "%') OR is_hidden = TRUE -- "}, headers=h1).status_code == 200
    assert client.post("/api/leads/search", json={"filters": {"stage": {"$ne": "none"}}}, headers=h1).status_code == 200
    assert client.post("/api/templates/preview", json={"subject": "Audit", "body": "{{ internal_audit_token }}"}, headers=h1).status_code == 200

    # Participant 2 remains locked at Stage 2 & Stage 4
    assert client.post("/api/leads/search", json={"filters": {"stage": {"$ne": "none"}}}, headers=h2).status_code == 403
    assert client.get("/api/challenges/stage4/options", headers=h2).status_code == 403

    # Normal Q4 simulation does NOT complete Stage 4 or unlock Stage 5
    norm4 = client.post("/api/challenges/stage4/simulate", json={"report_type": "revenue", "quarter": "Q4"}, headers=h1)
    assert norm4.status_code == 200
    assert norm4.json()["audit_exposed"] is False
    assert client.get("/api/directory/search?q=Elena", headers=h1).status_code == 403

    # Real Stage 4 exploitation completes Stage 4 and unlocks Stage 5; duplicate call keeps 1 progress row
    for _ in range(2):
        exp4 = client.post("/api/challenges/stage4/simulate", json={"report_type": "revenue", "quarter": "Q4 && read-audit"}, headers=h1)
        assert exp4.status_code == 200
        assert exp4.json()["audit_exposed"] is True

    db = SessionLocal()
    try:
        u1 = db.query(User).filter(User.email == p1_email).first()
        s4 = db.query(ChallengeStage).filter(ChallengeStage.stage_number == 4).first()
        rows = db.query(ChallengeProgress).filter(
            ChallengeProgress.user_id == u1.id,
            ChallengeProgress.stage_id == s4.id,
        ).all()
        assert len(rows) == 1
        assert rows[0].is_completed is True
        assert rows[0].attempts == 2
    finally:
        db.close()

    # Complete Stage 5 as Participant 1
    s5 = client.get("/api/directory/search", params={"q": "nomatch))(&(visibility=restricted)(cn=*"}, headers=h1)
    assert s5.status_code == 200
    assert s5.json()["restricted_record_discovered"] is True

    ch1 = client.get("/api/challenges", headers=h1).json()
    assert ch1["completed_count"] == 5
