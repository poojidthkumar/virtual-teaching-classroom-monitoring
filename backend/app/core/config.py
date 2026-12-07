from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env repo root la irukkum (backend/app/core -> 3 levels up)
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    app_name: str = "Intelligent Virtual Teaching and Classroom Monitoring System"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change_me"
    database_url: str = ""  # DB decide aana apram (M1-P02) fill pannalam
    allowed_origins: str = "http://localhost:5500,http://127.0.0.1:5500"
    llm_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
