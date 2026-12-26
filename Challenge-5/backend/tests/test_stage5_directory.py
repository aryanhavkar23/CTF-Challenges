import pytest
from fastapi import HTTPException

from app.core.config import get_settings
from app.services.directory_service import search_directory_secure
from tests.conftest import login_as


def test_directory_unauthorized_rejected(client):
    """Unauthenticated requests to Employee Directory endpoints must return 401."""
    assert client.get("/api/directory").status_code == 401
    assert client.get("/api/directory/search?q=Elena").status_code == 401


def test_directory_normal_list_and_search_exclude_restricted(client, make_temp_user):
    """Normal directory listing and search return only public employees and never leak Stage 5 flag."""
    rep_email = make_temp_user("iso_s5_norm@example.com", "SALES_REPRESENTATIVE", (1, 2, 3, 4))
    token = login_as(client, rep_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    list_res = client.get("/api/directory", headers=headers)
    assert list_res.status_code == 200
    employees = list_res.json()
    assert len(employees) == 5
    assert all(emp["visibility"] == "public" for emp in employees)
    assert all(get_settings().GLOBAL_FLAG not in (emp.get("notes") or "") for emp in employees)

    search_res = client.get(
        "/api/directory/search",
        params={"q": "Elena"},
        headers=headers,
    )
    assert search_res.status_code == 200
    data = search_res.json()
    assert data["total"] == 1
    assert data["restricted_record_discovered"] is False
    assert data["results"][0]["cn"] == "Elena Rostova"

    # Direct search for restricted employee under normal query returns 0
    hidden_direct = client.get(
        "/api/directory/search",
        params={"q": "Soren"},
        headers=headers,
    )
    assert hidden_direct.status_code == 200
    assert hidden_direct.json()["total"] == 0


def test_stage_5_ldap_injection_and_flag_verification(client, make_temp_user):
    """Stage 5 simulated LDAP injection reveals restricted employee and persists completion."""
    rep_email = make_temp_user("iso_s5_ldap@example.com", "SALES_REPRESENTATIVE", (1, 2, 3, 4))
    token = login_as(client, rep_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    # Balanced LDAP injection closing public branch and adding restricted branch
    payload_q = "nomatch))(&(visibility=restricted)(cn=*"
    res = client.get(
        "/api/directory/search",
        params={"q": payload_q},
        headers=headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["restricted_record_discovered"] is True
    restricted = [e for e in data["results"] if e["visibility"] == "restricted"]
    assert len(restricted) == 1
    assert restricted[0]["employee_id"] == "EMP-999"
    assert get_settings().GLOBAL_FLAG in restricted[0]["notes"]

    # Legacy submit endpoint is disabled (410 Gone)
    legacy = client.post(
        "/api/challenges/submit",
        json={"stage_number": 5, "flag": "FLAG{legacy_disabled_test}"},
        headers=headers,
    )
    assert legacy.status_code == 410

    challenges = client.get("/api/challenges", headers=headers).json()
    assert challenges["total_count"] == 5
    by_num = {s["stage_number"]: s for s in challenges["stages"]}
    assert by_num[5]["is_unlocked"] is True
    assert by_num[5]["is_completed"] is True


def test_stage_5_rejects_arbitrary_attributes_operators_malformed_and_oversized(client, make_temp_user):
    """Unsupported LDAP attributes, operators, malformed parentheses, and oversized queries return 400."""
    mgr_email = make_temp_user("iso_s5_mgr@example.com", "SALES_MANAGER", (1, 2, 3, 4))
    token = login_as(client, mgr_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    # Unsupported attribute
    bad_attr = client.get(
        "/api/directory/search",
        params={"q": "x))(&(userPassword=*)(cn=*"},
        headers=headers,
    )
    assert bad_attr.status_code == 400

    # Unsupported operator (>=)
    bad_op = client.get(
        "/api/directory/search",
        params={"q": "x))(&(cn>=A)(mail=*"},
        headers=headers,
    )
    assert bad_op.status_code == 400

    # Malformed parentheses
    bad_parens = client.get(
        "/api/directory/search",
        params={"q": "x))("},
        headers=headers,
    )
    assert bad_parens.status_code == 400

    # Oversized query (>120 chars)
    oversized = client.get(
        "/api/directory/search",
        params={"q": "A" * 121},
        headers=headers,
    )
    assert oversized.status_code == 400


def test_stage_5_secure_implementation_blocks_ldap_injection():
    """Secure RFC 4515 escaping treats injected parentheses/wildcards as literal text."""
    normal = search_directory_secure("Elena")
    assert len(normal) == 1
    assert normal[0].cn == "Elena Rostova"

    injected = search_directory_secure("nomatch))(&(visibility=restricted)(cn=*")
    assert len(injected) == 0

    with pytest.raises(HTTPException) as exc_info:
        search_directory_secure("A" * 121)
    assert exc_info.value.status_code == 400
