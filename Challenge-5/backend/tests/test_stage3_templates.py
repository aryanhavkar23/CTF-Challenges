import pytest
from fastapi import HTTPException

from app.services.template_service import STAGE_3_AUDIT_TOKEN, render_template_secure
from tests.conftest import login_as


def test_templates_unauthorized_rejected(client):
    """Unauthenticated requests to Email Template Preview endpoints must return 401."""
    assert client.get("/api/templates/presets").status_code == 401
    assert (
        client.post(
            "/api/templates/preview",
            json={"subject": "Hi {{ recipient_name }}", "body": "Body"},
        ).status_code
        == 401
    )


def test_templates_normal_presets_and_variable_substitution(client, make_temp_user):
    """Normal presets and public variable substitution work without leaking Stage 3 flag."""
    rep_email = make_temp_user("iso_s3_norm@example.com", "SALES_REPRESENTATIVE", (1, 2))
    token = login_as(client, rep_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    presets_res = client.get("/api/templates/presets", headers=headers)
    assert presets_res.status_code == 200
    presets_data = presets_res.json()
    assert "internal_audit_token" not in presets_data["recipient_context"]
    assert STAGE_3_AUDIT_TOKEN not in str(presets_data)

    preview_res = client.post(
        "/api/templates/preview",
        json={
            "subject": "Review for {{ company }}",
            "body": "Hello {{ recipient_name }}, tier={{ account_tier }}, rep={{ sender_name }}",
        },
        headers=headers,
    )
    assert preview_res.status_code == 200
    data = preview_res.json()
    assert data["rendered_subject"] == "Review for Northstar Logistics"
    assert data["rendered_body"] == "Hello Liam Thornton, tier=Enterprise, rep=Jordan Hayes"
    assert data["hidden_value_exposed"] is False
    assert STAGE_3_AUDIT_TOKEN not in str(data)


def test_templates_invalid_syntax_and_oversized_rejected(client, make_temp_user):
    """Malformed template syntax and oversized templates return 400."""
    rep_email = make_temp_user("iso_s3_bad@example.com", "SALES_REPRESENTATIVE", (1, 2))
    token = login_as(client, rep_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    for bad_body in ("Hello {{ unclosed", "Hello }}", "Hello {{ {{ nested }} }}", "Hello {{ }}"):
        res = client.post(
            "/api/templates/preview",
            json={"subject": "Valid", "body": bad_body},
            headers=headers,
        )
        assert res.status_code == 400

    oversized = client.post(
        "/api/templates/preview",
        json={"subject": "Valid", "body": "A" * 2001},
        headers=headers,
    )
    assert oversized.status_code == 400


def test_stage_3_ssti_reveals_hidden_value_and_verifies_flag(client, make_temp_user):
    """Stage 3 simulated SSTI reveals internal key/flag and persists challenge completion."""
    rep_email = make_temp_user("iso_s3_ssti@example.com", "SALES_REPRESENTATIVE", (1, 2))
    token = login_as(client, rep_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    # Harmless probe
    probe = client.post(
        "/api/templates/preview",
        json={"subject": "Probe {{ 7*7 }}", "body": "Keys: {{ context_keys }}"},
        headers=headers,
    )
    assert probe.status_code == 200
    assert probe.json()["rendered_subject"] == "Probe 49"
    assert "internal_audit_token" in probe.json()["rendered_body"]

    # Retrieve hidden internal value
    exploit = client.post(
        "/api/templates/preview",
        json={"subject": "Audit", "body": "Token: {{ internal_audit_token }}"},
        headers=headers,
    )
    assert exploit.status_code == 200
    assert exploit.json()["hidden_value_exposed"] is True
    assert STAGE_3_AUDIT_TOKEN in exploit.json()["rendered_body"]

    # Legacy submit endpoint is disabled (410 Gone)
    legacy = client.post(
        "/api/challenges/submit",
        json={"stage_number": 3, "flag": "FLAG{legacy_disabled_test}"},
        headers=headers,
    )
    assert legacy.status_code == 410

    challenges = client.get("/api/challenges", headers=headers).json()
    by_num = {s["stage_number"]: s for s in challenges["stages"]}
    assert by_num[3]["is_unlocked"] is True
    assert by_num[3]["is_completed"] is True
    assert by_num[4]["is_unlocked"] is True
    assert by_num[5]["is_unlocked"] is False


def test_stage_3_blocks_dangerous_expressions_and_traversal(client, make_temp_user):
    """Attribute traversal, imports, includes, and code execution attempts are rejected."""
    mgr_email = make_temp_user("iso_s3_mgr@example.com", "SALES_MANAGER", (1, 2))
    token = login_as(client, mgr_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    dangerous_payloads = [
        "{{ __import__('os').system('whoami') }}",
        "{{ recipient_name.__class__ }}",
        "{{ config.__globals__ }}",
        "{% include 'secret.html' %}",
        "{% import 'os' as os %}",
        "{{ open('/etc/passwd').read() }}",
        "{{ os.environ }}",
    ]
    for payload in dangerous_payloads:
        res = client.post(
            "/api/templates/preview",
            json={"subject": "Test", "body": payload},
            headers=headers,
        )
        assert res.status_code == 400


def test_stage_3_secure_renderer_blocks_expressions_and_hidden_value():
    """Secure renderer allows public variables only and blocks expressions/internal values."""
    subj, body = render_template_secure("Hi {{ recipient_name }}", "Plan: {{ account_tier }}")
    assert subj == "Hi Liam Thornton"
    assert body == "Plan: Enterprise"

    for blocked in ("{{ 7*7 }}", "{{ context_keys }}", "{{ internal_audit_token }}"):
        with pytest.raises(HTTPException) as exc_info:
            render_template_secure("Hi", blocked)
        assert exc_info.value.status_code == 400
