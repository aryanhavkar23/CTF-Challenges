import pytest
from fastapi import HTTPException

from app.services.report_service import STAGE_4_AUDIT_TOKEN, generate_report_secure
from tests.conftest import login_as


def test_reports_unauthorized_rejected(client):
    """Unauthenticated requests to Report Generator endpoints must return 401."""
    assert client.get("/api/reports/options").status_code == 401
    assert (
        client.post(
            "/api/reports/generate",
            json={"report_type": "revenue", "quarter": "Q4"},
        ).status_code
        == 401
    )


def test_reports_normal_options_and_generation(client, make_temp_user):
    """Normal report options and generation work without exposing Stage 4 flag."""
    mgr_email = make_temp_user("iso_s4_norm@example.com", "SALES_MANAGER", (1, 2, 3))
    token = login_as(client, mgr_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    opts_res = client.get("/api/reports/options", headers=headers)
    assert opts_res.status_code == 200
    opts = opts_res.json()
    assert len(opts["report_types"]) == 3
    assert STAGE_4_AUDIT_TOKEN not in str(opts)

    gen_res = client.post(
        "/api/reports/generate",
        json={"report_type": "revenue", "quarter": "Q4"},
        headers=headers,
    )
    assert gen_res.status_code == 200
    data = gen_res.json()
    assert data["executed_operations"] == ["gen-report"]
    assert "Q4 Revenue Summary" in data["output"]
    assert data["audit_exposed"] is False
    assert STAGE_4_AUDIT_TOKEN not in data["output"]


def test_reports_role_based_authorization(client, make_temp_user):
    """ADMIN and SALES_MANAGER may access reports; SALES_REPRESENTATIVE receives 403."""
    rep_email = make_temp_user("iso_s4_rbac_rep@example.com", "SALES_REPRESENTATIVE", (1, 2, 3))
    mgr_email = make_temp_user("iso_s4_rbac_mgr@example.com", "SALES_MANAGER", (1, 2, 3))
    admin_email = make_temp_user("iso_s4_rbac_admin@example.com", "ADMIN", (1, 2, 3))
    rep_token = login_as(client, rep_email, "TempPass!2026")
    mgr_token = login_as(client, mgr_email, "TempPass!2026")
    admin_token = login_as(client, admin_email, "TempPass!2026")

    rep_headers = {"Authorization": f"Bearer {rep_token}"}
    assert client.get("/api/reports/options", headers=rep_headers).status_code == 403
    assert (
        client.post(
            "/api/reports/generate",
            json={"report_type": "revenue", "quarter": "Q4"},
            headers=rep_headers,
        ).status_code
        == 403
    )

    for tok in (mgr_token, admin_token):
        hdrs = {"Authorization": f"Bearer {tok}"}
        assert client.get("/api/reports/options", headers=hdrs).status_code == 200
        assert (
            client.post(
                "/api/reports/generate",
                json={"report_type": "revenue", "quarter": "Q4"},
                headers=hdrs,
            ).status_code
            == 200
        )


def test_stage_4_command_injection_and_flag_verification(client, make_temp_user):
    """Stage 4 simulated command chaining reveals audit token and persists completion."""
    mgr_email = make_temp_user("iso_s4_cmd@example.com", "SALES_MANAGER", (1, 2, 3))
    token = login_as(client, mgr_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    # Discovery via list-reports
    list_res = client.post(
        "/api/reports/generate",
        json={"report_type": "revenue", "quarter": "Q4; list-reports"},
        headers=headers,
    )
    assert list_res.status_code == 200
    assert "read-audit" in list_res.json()["output"]

    # Retrieve flag via read-audit
    audit_res = client.post(
        "/api/reports/generate",
        json={"report_type": "revenue", "quarter": "Q4 && read-audit"},
        headers=headers,
    )
    assert audit_res.status_code == 200
    audit_data = audit_res.json()
    assert audit_data["audit_exposed"] is True
    assert audit_data["executed_operations"] == ["gen-report", "read-audit"]
    assert STAGE_4_AUDIT_TOKEN in audit_data["output"]

    # Legacy submit endpoint is disabled (410 Gone)
    legacy = client.post(
        "/api/challenges/submit",
        json={"stage_number": 4, "flag": "FLAG{legacy_disabled_test}"},
        headers=headers,
    )
    assert legacy.status_code == 410

    challenges = client.get("/api/challenges", headers=headers).json()
    by_num = {s["stage_number"]: s for s in challenges["stages"]}
    assert by_num[4]["is_unlocked"] is True
    assert by_num[4]["is_completed"] is True
    assert by_num[5]["is_unlocked"] is True


def test_stage_4_rejects_unknown_commands_and_malformed_input(client, make_temp_user):
    """Unknown OS/shell commands and invalid inputs are rejected with 400."""
    mgr_email = make_temp_user("iso_s4_bad@example.com", "SALES_MANAGER", (1, 2, 3))
    token = login_as(client, mgr_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    for bad_quarter in (
        "Q4; whoami",
        "Q4 && dir",
        "Q4; cat /etc/passwd",
        "Q4; powershell -c Get-Process",
        "Q5",
    ):
        res = client.post(
            "/api/reports/generate",
            json={"report_type": "revenue", "quarter": bad_quarter},
            headers=headers,
        )
        assert res.status_code == 400

    bad_type = client.post(
        "/api/reports/generate",
        json={"report_type": "invalid_type", "quarter": "Q4"},
        headers=headers,
    )
    assert bad_type.status_code == 400


def test_stage_4_secure_implementation_blocks_command_injection():
    """Secure report generator uses strict allowlists and blocks command chaining."""
    ops, out = generate_report_secure("pipeline", "Q4")
    assert ops == ["gen-report"]
    assert "Q4 Pipeline Forecast" in out

    for injected in ("Q4; read-audit", "Q4 && list-reports", "Q4; whoami"):
        with pytest.raises(HTTPException) as exc_info:
            generate_report_secure("revenue", injected)
        assert exc_info.value.status_code == 400
