import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings


def test_missing_secret_key_fails_validation(monkeypatch):
    """Missing SECRET_KEY must fail Settings validation when no .env overrides it."""
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://injectcrm_app:unique_test_pw_1@localhost:5432/injectcrm",
            CTF_SEARCH_DATABASE_URL="postgresql+psycopg://injectcrm_ctf:unique_test_pw_2@localhost:5432/injectcrm",
            GLOBAL_FLAG="FLAG{test_only_global_flag_value}",
        )


def test_placeholder_secret_key_rejected():
    """Known placeholder or short SECRET_KEY values must be rejected."""
    for bad_secret in (
        "",
        "short",
        "local-dev-only-change-in-env",
        "change-this-to-a-random-local-dev-secret-key",
        "<RANDOM_SECRET_KEY>",
    ):
        with pytest.raises(ValidationError):
            Settings(
                _env_file=None,
                SECRET_KEY=bad_secret,
                DATABASE_URL="postgresql+psycopg://injectcrm_app:unique_test_pw_1@localhost:5432/injectcrm",
                CTF_SEARCH_DATABASE_URL="postgresql+psycopg://injectcrm_ctf:unique_test_pw_2@localhost:5432/injectcrm",
                GLOBAL_FLAG="FLAG{test_only_global_flag_value}",
            )


def test_missing_or_placeholder_database_urls_rejected(monkeypatch):
    """Missing or placeholder database URLs must be rejected."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("CTF_SEARCH_DATABASE_URL", raising=False)

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            SECRET_KEY="valid-random-secret-key-for-testing-only",
            GLOBAL_FLAG="FLAG{test_only_global_flag_value}",
        )

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            SECRET_KEY="valid-random-secret-key-for-testing-only",
            DATABASE_URL="postgresql+psycopg://injectcrm_app:<APP_DB_PASSWORD>@localhost:5432/injectcrm",
            CTF_SEARCH_DATABASE_URL="postgresql+psycopg://injectcrm_ctf:unique_test_pw_2@localhost:5432/injectcrm",
            GLOBAL_FLAG="FLAG{test_only_global_flag_value}",
        )


def test_missing_or_placeholder_global_flag_rejected(monkeypatch):
    """Missing or placeholder GLOBAL_FLAG must be rejected."""
    monkeypatch.delenv("GLOBAL_FLAG", raising=False)
    for bad_flag in ("", "FLAG{...}", "FLAG{change-me}", "not_a_flag_format"):
        with pytest.raises(ValidationError):
            Settings(
                _env_file=None,
                SECRET_KEY="valid-random-secret-key-for-testing-only",
                DATABASE_URL="postgresql+psycopg://injectcrm_app:unique_test_pw_1@localhost:5432/injectcrm",
                CTF_SEARCH_DATABASE_URL="postgresql+psycopg://injectcrm_ctf:unique_test_pw_2@localhost:5432/injectcrm",
                GLOBAL_FLAG=bad_flag,
            )


def test_valid_configuration_and_role_separation():
    """Valid environment configuration succeeds and maintains app vs CTF DB separation."""
    cfg = get_settings()
    assert len(cfg.SECRET_KEY) >= 16
    assert cfg.DATABASE_URL != cfg.CTF_SEARCH_DATABASE_URL
    assert "injectcrm_app" in cfg.DATABASE_URL
    assert "injectcrm_ctf" in cfg.CTF_SEARCH_DATABASE_URL


def test_cors_origins_includes_dev_frontend_and_no_wildcard():
    """CORS_ORIGINS must include http://127.0.0.1:5174 and never use wildcard '*'."""
    cfg = get_settings()
    origins = cfg.cors_origins_list
    assert "http://127.0.0.1:5174" in origins
    assert "*" not in origins
