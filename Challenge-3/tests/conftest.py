"""Pytest test fixtures and configuration for ARCHIVE // 09."""
import os
import tempfile
import pytest
from app import create_app
from app.database import init_database


@pytest.fixture
def app():
    """Create and configure a clean application instance for testing."""
    # Create a temporary file to isolate the database
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)

    # Initialize schema and seed data in test database
    init_database(db_path)

    app_instance = create_app({
        'TESTING': True,
        'DATABASE': db_path,
        'SECRET_KEY': 'test-secret-key-archive-09',
        'WTF_CSRF_ENABLED': False
    })

    yield app_instance

    # Cleanup temporary test database
    if os.path.exists(db_path):
        try:
            os.unlink(db_path)
        except OSError:
            pass


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """A test CLI runner for the app."""
    return app.test_cli_runner()


class AuthActions:
    """Helper methods for authentication actions in tests."""
    def __init__(self, client):
        self._client = client

    def login(self, username='archivist', password='archive2026'):
        return self._client.post(
            '/login',
            data={'username': username, 'password': password},
            follow_redirects=True
        )

    def logout(self):
        return self._client.get('/logout', follow_redirects=True)


@pytest.fixture
def auth(client):
    """Authentication helper fixture."""
    return AuthActions(client)
