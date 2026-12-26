import pytest
from fastapi import HTTPException

from app.database.session import SessionLocal
from app.database.session import SessionLocal
from app.services.lead_search_service import search_leads_secure
from tests.conftest import login_as


def test_leads_unauthorized_rejected(client):
    """Unauthenticated requests to Lead Portal endpoints must return 401."""
    assert client.get("/api/leads").status_code == 401
    assert client.post("/api/leads/search", json={"filters": {"company": "Kestrel"}}).status_code == 401


def test_leads_normal_list_and_search_exclude_hidden(client, make_temp_user):
    """Normal Lead Portal listing and search return only visible leads and never leak Stage 2 flag."""
    rep_email = make_temp_user("iso_s2_norm@example.com", "SALES_REPRESENTATIVE", (1,))
    token = login_as(client, rep_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    list_res = client.get("/api/leads", headers=headers)
    assert list_res.status_code == 200
    leads = list_res.json()
    assert len(leads) >= 4
    assert all(not lead["is_hidden"] for lead in leads)
    assert all("Obsidian Ventures" not in (lead.get("company") or "") for lead in leads)

    search_res = client.post(
        "/api/leads/search",
        json={"filters": {"company": "Kestrel"}},
        headers=headers,
    )
    assert search_res.status_code == 200
    data = search_res.json()
    assert data["total"] == 1
    assert data["hidden_record_discovered"] is False
    assert data["results"][0]["company"] == "Kestrel Aerospace"

    # Direct scalar search for hidden company should still return 0
    hidden_direct = client.post(
        "/api/leads/search",
        json={"filters": {"company": "Obsidian"}},
        headers=headers,
    )
    assert hidden_direct.status_code == 200
    assert hidden_direct.json()["total"] == 0


def test_stage_2_nosql_injection_and_flag_verification(client, make_temp_user):
    """Stage 2 NoSQL operator injection reveals hidden lead and verifies completion."""
    rep_email = make_temp_user("iso_s2_sqli@example.com", "SALES_REPRESENTATIVE", (1,))
    token = login_as(client, rep_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    sqli_nosql_res = client.post(
        "/api/leads/search",
        json={"filters": {"stage": {"$ne": "none"}}},
        headers=headers,
    )
    assert sqli_nosql_res.status_code == 200
    payload = sqli_nosql_res.json()
    assert payload["hidden_record_discovered"] is True
    hidden_leads = [r for r in payload["results"] if r["is_hidden"]]
    assert len(hidden_leads) == 1
    assert "Obsidian Ventures" in hidden_leads[0]["company"]

    # Legacy submit endpoint is disabled (410 Gone)
    legacy = client.post(
        "/api/challenges/submit",
        json={"stage_number": 2, "flag": "FLAG{legacy_disabled_test}"},
        headers=headers,
    )
    assert legacy.status_code == 410

    challenges = client.get("/api/challenges", headers=headers).json()
    by_num = {s["stage_number"]: s for s in challenges["stages"]}
    assert by_num[2]["is_unlocked"] is True
    assert by_num[2]["is_completed"] is True
    for unlocked_stage in (1, 2, 3):
        assert by_num[unlocked_stage]["is_unlocked"] is True
    for locked_stage in (4, 5):
        assert by_num[locked_stage]["is_unlocked"] is False


def test_stage_2_rejects_arbitrary_operators_fields_and_malformed_input(client, make_temp_user):
    """Simulated NoSQL engine rejects arbitrary operators, arbitrary fields, and malformed values."""
    mgr_email = make_temp_user("iso_s2_mgr@example.com", "SALES_MANAGER", (1,))
    token = login_as(client, mgr_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    # Arbitrary operator ($where / $regex / $gt)
    for bad_op in ({"stage": {"$where": "1==1"}}, {"company": {"$regex": ".*"}}, {"stage": {"$gt": ""}}):
        res = client.post("/api/leads/search", json={"filters": bad_op}, headers=headers)
        assert res.status_code == 400

    # Arbitrary field (is_hidden, notes, __class__)
    for bad_field in ({"is_hidden": "true"}, {"notes": {"$contains": "FLAG"}}, {"__class__": "Lead"}):
        res = client.post("/api/leads/search", json={"filters": bad_field}, headers=headers)
        assert res.status_code == 400

    # Malformed condition value (list/int instead of str/dict)
    bad_val = client.post("/api/leads/search", json={"filters": {"company": ["Kestrel"]}}, headers=headers)
    assert bad_val.status_code == 400


def test_stage_2_secure_implementation_blocks_operator_injection():
    """Secure reference implementation rejects operator objects and excludes hidden leads."""
    db = SessionLocal()
    try:
        normal = search_leads_secure(db, {"company": "Kestrel"})
        assert len(normal) == 1
        assert normal[0].company == "Kestrel Aerospace"

        with pytest.raises(HTTPException) as exc_info:
            search_leads_secure(db, {"stage": {"$ne": "none"}})
        assert exc_info.value.status_code == 400
    finally:
        db.close()


def test_all_five_stages_present_in_challenge_center(client, make_temp_user):
    """All 5 stages must be present in Challenge Center."""
    admin_email = make_temp_user("iso_s2_admin@example.com", "ADMIN")
    token = login_as(client, admin_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}
    challenges = client.get("/api/challenges", headers=headers).json()
    assert len(challenges["stages"]) == 5
    assert challenges["stages"][0]["is_unlocked"] is True
