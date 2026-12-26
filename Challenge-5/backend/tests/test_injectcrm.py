from sqlalchemy import text

from app.database.session import ctf_search_engine, engine
from tests.conftest import login_as


def test_database_connection_and_migrations():
    """Verify primary and restricted CTF PostgreSQL connections and migrated tables."""
    with engine.connect() as conn:
        tables = {
            row[0]
            for row in conn.execute(
                text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
                )
            ).fetchall()
        }
    expected = {
        "roles",
        "users",
        "customers",
        "leads",
        "challenge_stages",
        "challenge_flags",
        "challenge_progress",
        "alembic_version",
    }
    assert expected.issubset(tables)

    with ctf_search_engine.connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar() == 1


def test_unauthorized_access_rejected(client):
    """Unauthenticated requests to protected endpoints must return 401."""
    assert client.get("/api/customers").status_code == 401
    assert client.get("/api/customers/search?q=Northstar").status_code == 401
    assert client.get("/api/challenges").status_code == 401
    assert client.get("/api/settings").status_code == 401


def test_authentication_and_me(client):
    """Verify valid login, invalid login rejection, and /api/auth/me."""
    bad = client.post(
        "/api/auth/login",
        json={"email": "rep@example.com", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401

    token = login_as(client, "rep@example.com", "RepPass!2026")
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"]["name"] == "SALES_REPRESENTATIVE"


def test_role_based_authorization(client):
    """Verify backend RBAC on /api/settings (ADMIN only) and /api/customers."""
    rep_token = login_as(client, "rep@example.com", "RepPass!2026")
    mgr_token = login_as(client, "manager@example.com", "ManagerPass!2026")
    admin_token = login_as(client, "admin@example.com", "AdminPass!2026")

    assert (
        client.get("/api/settings", headers={"Authorization": f"Bearer {rep_token}"}).status_code
        == 403
    )
    assert (
        client.get("/api/settings", headers={"Authorization": f"Bearer {mgr_token}"}).status_code
        == 403
    )
    admin_res = client.get(
        "/api/settings", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert admin_res.status_code == 200
    assert admin_res.json()["active_ctf_stages"] == [1, 2, 3, 4, 5]

    rep_customers = client.get(
        "/api/customers", headers={"Authorization": f"Bearer {rep_token}"}
    ).json()
    mgr_customers = client.get(
        "/api/customers", headers={"Authorization": f"Bearer {mgr_token}"}
    ).json()
    assert len(mgr_customers) > len(rep_customers)
    assert all(not c["is_hidden"] for c in mgr_customers)


def test_normal_customer_search_excludes_hidden(client):
    """Normal search returns matching visible customers and never exposes hidden records."""
    token = login_as(client, "rep@example.com", "RepPass!2026")
    res = client.get(
        "/api/customers/search",
        params={"q": "Northstar"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["hidden_record_discovered"] is False
    assert data["results"][0]["company"] == "Northstar Logistics"

    # Direct search for hidden company name under normal query should return 0
    hidden_direct = client.get(
        "/api/customers/search",
        params={"q": "BlackVault"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert hidden_direct.status_code == 200
    assert hidden_direct.json()["total"] == 0


def test_stage_1_sqli_retrieves_hidden_record_and_blocks_destructive(client, make_temp_user):
    """Stage 1 SQLi reveals hidden customer record while blocking destructive/catalog queries."""
    mgr_email = make_temp_user("iso_s1_sqli@example.com", "SALES_MANAGER")
    token = login_as(client, mgr_email, "TempPass!2026")

    # Safety policy blocks destructive or catalog queries
    blocked = client.get(
        "/api/customers/search",
        params={"q": "x'; DROP TABLE customers; --"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert blocked.status_code == 400

    catalog_blocked = client.get(
        "/api/customers/search",
        params={"q": "x' UNION SELECT pg_catalog.version() --"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert catalog_blocked.status_code == 400

    # Controlled SQLi bypassing is_hidden = FALSE condition
    sqli_res = client.get(
        "/api/customers/search",
        params={"q": "%') OR is_hidden = TRUE -- "},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sqli_res.status_code == 200
    payload = sqli_res.json()
    assert payload["hidden_record_discovered"] is True
    hidden_rows = [r for r in payload["results"] if r["is_hidden"]]
    assert len(hidden_rows) == 1
    assert "BlackVault Holdings" in hidden_rows[0]["company"]


def test_flag_verification_and_progress_persistence(client, make_temp_user):
    """Legacy /api/challenges/submit is disabled (410) and Stage 1 completes via SQLi."""
    mgr_email = make_temp_user("iso_s1_persist@example.com", "SALES_MANAGER")
    token = login_as(client, mgr_email, "TempPass!2026")
    headers = {"Authorization": f"Bearer {token}"}

    # Legacy flag submission is disabled (410 Gone)
    legacy_res = client.post(
        "/api/challenges/submit",
        json={"stage_number": 1, "flag": "FLAG{legacy_disabled_test}"},
        headers=headers,
    )
    assert legacy_res.status_code == 410

    # Stage 1 completes via actual SQLi verification and persists in /api/challenges
    sqli_res = client.get(
        "/api/customers/search",
        params={"q": "%') OR is_hidden = TRUE -- "},
        headers=headers,
    )
    assert sqli_res.status_code == 200
    assert sqli_res.json()["hidden_record_discovered"] is True

    challenges = client.get("/api/challenges", headers=headers).json()
    stage1 = next(s for s in challenges["stages"] if s["stage_number"] == 1)
    assert stage1["is_completed"] is True
    assert stage1["completed_at"] is not None


def test_m2_customer_search_role_isolation_and_sqli_containment(client, make_temp_user):
    """
    Verify M2 customer isolation on GET /api/customers/search:
    - ADMIN and SALES_MANAGER can search all non-hidden customers (including mgr-assigned).
    - SALES_REPRESENTATIVE can search assigned customers, cannot see other reps' customers,
      and SQL injection cannot bypass representative-level assignment isolation.
    - Stage 1 SQLi still works for manager and admin within permitted scope.
    """
    rep_email = make_temp_user("iso_m2_rep@example.com", "SALES_REPRESENTATIVE")
    mgr_email = make_temp_user("iso_m2_mgr@example.com", "SALES_MANAGER")
    admin_email = make_temp_user("iso_m2_admin@example.com", "ADMIN")
    rep_token = login_as(client, rep_email, "TempPass!2026")
    mgr_token = login_as(client, mgr_email, "TempPass!2026")
    admin_token = login_as(client, admin_email, "TempPass!2026")

    # 1. Manager & Admin can search manager-assigned customer (Suncrest Energy)
    for tok in (mgr_token, admin_token):
        res = client.get(
            "/api/customers/search",
            params={"q": "Suncrest"},
            headers={"Authorization": f"Bearer {tok}"},
        )
        assert res.status_code == 200
        assert res.json()["total"] == 1
        assert res.json()["results"][0]["company"] == "Suncrest Energy"

    # 2. Rep cannot search manager-assigned customer (Suncrest Energy)
    rep_other = client.get(
        "/api/customers/search",
        params={"q": "Suncrest"},
        headers={"Authorization": f"Bearer {rep_token}"},
    )
    assert rep_other.status_code == 200
    assert rep_other.json()["total"] == 0

    # 3. SQL injection as Rep cannot expose manager-assigned customers
    rep_sqli = client.get(
        "/api/customers/search",
        params={"q": "%') OR 1=1 -- "},
        headers={"Authorization": f"Bearer {rep_token}"},
    )
    assert rep_sqli.status_code == 200
    rep_companies = {r["company"] for r in rep_sqli.json()["results"]}
    for mgr_only_company in ("Suncrest Energy", "SilverLeaf Foods", "Apexia Bio", "Oakwood Financial"):
        assert mgr_only_company not in rep_companies

    # 4. Manager & Admin can still retrieve hidden Stage 1 record via SQLi
    for tok in (mgr_token, admin_token):
        sqli_res = client.get(
            "/api/customers/search",
            params={"q": "%') OR is_hidden = TRUE -- "},
            headers={"Authorization": f"Bearer {tok}"},
        )
        assert sqli_res.status_code == 200
        assert sqli_res.json()["hidden_record_discovered"] is True
