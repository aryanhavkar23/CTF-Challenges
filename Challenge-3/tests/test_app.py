"""Unit and integration tests for ARCHIVE // 09 Phase 2."""


def test_app_startup(client):
    """Test that application starts and unauthenticated index redirects to login."""
    response = client.get('/', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.headers['Location']

    # Follow redirect to login page
    login_response = client.get('/login')
    assert login_response.status_code == 200
    assert b"LEGACY ARCHIVE" in login_response.data


def test_login_page_renders(client):
    """Test that login page contains the required elements."""
    response = client.get('/login')
    assert response.status_code == 200
    assert b"LEGACY ARCHIVE" in response.data
    assert b"Username" in response.data
    assert b"Password" in response.data
    assert b"Sign In" in response.data


def test_login_valid_credentials(client, auth):
    """Test successful authentication with designated analyst credentials."""
    response = auth.login('archivist', 'archive2026')
    assert response.status_code == 200
    assert b"ARCHIVE CONTROL" in response.data
    assert b"archivist" in response.data


def test_login_invalid_credentials(client, auth):
    """Test authentication failure with incorrect credentials."""
    # Invalid password
    response = client.post(
        '/login',
        data={'username': 'archivist', 'password': 'wrongpassword123'},
        follow_redirects=True
    )
    assert response.status_code == 401
    assert b"Invalid username or security credentials" in response.data

    # Nonexistent user
    response = client.post(
        '/login',
        data={'username': 'unknown_user', 'password': 'archive2026'},
        follow_redirects=True
    )
    assert response.status_code == 401
    assert b"Invalid username or security credentials" in response.data

    # Missing credentials
    response = client.post(
        '/login',
        data={'username': '', 'password': ''},
        follow_redirects=True
    )
    assert response.status_code == 400


def test_authenticated_search(client, auth):
    """Test that search requires authentication and works once authenticated."""
    # Unauthenticated search request must redirect to login
    unauth_response = client.get('/control?q=reactor', follow_redirects=False)
    assert unauth_response.status_code == 302
    assert '/login' in unauth_response.headers['Location']

    # Authenticate
    auth.login('archivist', 'archive2026')

    # Authenticated search should succeed
    auth_response = client.get('/control?q=reactor')
    assert auth_response.status_code == 200
    assert b"ARCHIVE CONTROL" in auth_response.data
    assert b"Search records" in auth_response.data


def test_empty_search(client, auth):
    """Test default listing when search query is empty."""
    auth.login('archivist', 'archive2026')

    # Access without query param
    resp1 = client.get('/control')
    assert resp1.status_code == 200
    assert b"Operational Records Index" in resp1.data
    assert b"REC-0101" in resp1.data

    # Access with empty string
    resp2 = client.get('/control?q=')
    assert resp2.status_code == 200
    assert b"Operational Records Index" in resp2.data
    assert b"REC-0101" in resp2.data


def test_normal_search(client, auth):
    """Test normal searches for expected operational categories."""
    auth.login('archivist', 'archive2026')

    # Search for 'reactor'
    resp_reactor = client.get('/control?q=reactor')
    assert resp_reactor.status_code == 200
    assert b"Reactor Core Flux Distribution" in resp_reactor.data

    # Search for 'maintenance'
    resp_maint = client.get('/control?q=maintenance')
    assert resp_maint.status_code == 200
    assert b"Maintenance" in resp_maint.data

    # Search for 'security'
    resp_sec = client.get('/control?q=security')
    assert resp_sec.status_code == 200
    assert b"Security" in resp_sec.data

    # Search for 'backup'
    resp_backup = client.get('/control?q=backup')
    assert resp_backup.status_code == 200
    assert b"Backup" in resp_backup.data

    # Search for 'network'
    resp_net = client.get('/control?q=network')
    assert resp_net.status_code == 200
    assert b"Network" in resp_net.data


def test_normal_results(client, auth):
    """Test that search result structure exposes only useful columns (ID, Title, Category)."""
    auth.login('archivist', 'archive2026')

    response = client.get('/control?q=reactor')
    assert response.status_code == 200

    # Ensure table headers expose ID, Title, Category
    assert b">ID<" in response.data or b"RECORD ID" in response.data or b">ID</th>" in response.data
    assert b">TITLE<" in response.data or b"RECORD TITLE" in response.data or b">TITLE</th>" in response.data
    assert b">CATEGORY<" in response.data or b">CATEGORY</th>" in response.data

    # Ensure sensitive items are NOT leaked in search table
    assert b"password" not in response.data.lower() or b"type=\"password\"" not in response.data
    assert b"secret_key" not in response.data.lower()
    assert b"flag{" not in response.data.lower()
    assert b"owasp{" not in response.data.lower()
    assert b"CTF{" not in response.data.lower()


def test_malformed_search(client, auth):
    """Test that malformed input produces a realistic database error and not custom disclosure."""
    auth.login('archivist', 'archive2026')

    # Single quote input
    response = client.get("/control?q='")
    assert response.status_code == 200

    # Realistic legacy database error message
    assert b"sqlite3.OperationalError" in response.data or b"unrecognized token" in response.data or b"ARCHIVE DATABASE SUBSYSTEM FAILURE" in response.data

    # Ensure it does NOT say "SQL injection detected"
    assert b"SQL injection detected" not in response.data
    assert b"sqli detected" not in response.data.lower()


def test_other_endpoints_protected(client, auth):
    """Test that other endpoints (/records/<id>, /archive, /system-events) are protected and not vulnerable."""
    # Unauthenticated access redirects
    assert client.get('/records/REC-0101').status_code == 302
    assert client.get('/archive').status_code == 302
    assert client.get('/system-events').status_code == 302

    # Authenticate
    auth.login('archivist', 'archive2026')

    # /records/<id> valid record
    rec_resp = client.get('/records/REC-0101')
    assert rec_resp.status_code == 200
    assert b"Primary Cooling Loop Thermal Gradient Scan" in rec_resp.data

    # /records/<id> invalid record returns 404
    rec_404 = client.get('/records/NONEXISTENT_REC')
    assert rec_404.status_code == 404

    # /records/<id> malformed input does NOT crash or execute SQL
    rec_malformed = client.get("/records/' OR 1=1 --")
    assert rec_malformed.status_code == 404

    # /archive catalog
    archive_resp = client.get('/archive')
    assert archive_resp.status_code == 200
    assert b"ARCHIVED CATALOG" in archive_resp.data

    # /system-events log
    events_resp = client.get('/system-events')
    assert events_resp.status_code == 200
    assert b"SYSTEM EVENTS" in events_resp.data
