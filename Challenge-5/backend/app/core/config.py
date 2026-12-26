from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_SECRETS = {
    "change-this-to-a-random-local-dev-secret-key",
    "local-dev-only-change-in-env",
    "<random_secret_key>",
    "changeme",
    "secret",
}

_PLACEHOLDER_DB_TOKENS = (
    "<app_db_password>",
    "<ctf_db_password>",
    "<password>",
    "injectcrm_dev_pass",
    "injectcrm_ctf_pass",
    "change-this",
)


class Settings(BaseSettings):
    """Application settings loaded from environment variables (.env)."""

    APP_NAME: str = "CRM"
    APP_ENV: str = "development"
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    DATABASE_URL: str
    CTF_SEARCH_DATABASE_URL: str
    GLOBAL_FLAG: str

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:5174"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 16:
            raise ValueError("SECRET_KEY must be at least 16 characters long.")
        if cleaned.lower() in _PLACEHOLDER_SECRETS:
            raise ValueError("SECRET_KEY cannot use a known placeholder or default value.")
        return cleaned

    @field_validator("DATABASE_URL", "CTF_SEARCH_DATABASE_URL")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Database URL must not be empty.")
        lowered = cleaned.lower()
        for token in _PLACEHOLDER_DB_TOKENS:
            if token in lowered:
                raise ValueError("Database URL must not contain a placeholder or default password.")
        return cleaned

    @field_validator("GLOBAL_FLAG")
    @classmethod
    def validate_global_flag(cls, value: str) -> str:
        cleaned = value.strip()
        lowered = cleaned.lower()
        if (
            len(cleaned) < 12
            or not (cleaned.startswith("FLAG{") and cleaned.endswith("}"))
            or lowered in {"flag{...}", "flag{change-me}", "flag{placeholder}", "<global_flag>"}
        ):
            raise ValueError("GLOBAL_FLAG must be a non-placeholder FLAG{...} value of at least 12 characters.")
        return cleaned

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
