from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# The .env file lives in the repository root (backend/app/core -> three levels up).
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    app_name: str = "Intelligent Virtual Teaching and Classroom Monitoring System"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change_me"
    allowed_origins: str = "http://localhost:5500,http://127.0.0.1:5500"
    llm_api_key: str = ""
    llm_url: str = "https://api.groq.com/openai/v1/chat/completions"
    llm_model: str = "openai/gpt-oss-120b"
    # Used in this order when the limit of llm_model is reached. On free plans every
    # model has its own limit, so three models give three times the lessons a day.
    llm_fallback_models: str = "qwen/qwen3.8-27b,openai/gpt-oss-20b"

    # Voice of the virtual teacher (online service, see app/services/speech.py)
    tts_enabled: bool = True
    speech_dir: str = "media/speech"

    # JWT authentication
    log_level: str = "INFO"
    log_file: str = "logs/app.log"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Database: SQLite by default. For MySQL, only DATABASE_URL needs to change.
    database_url: str = "sqlite:///./dev.sqlite3"
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_recycle: int = 1800  # seconds
    db_echo: bool = False

    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
