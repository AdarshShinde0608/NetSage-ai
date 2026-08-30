"""
Core Configuration — NetSage AI
Centralises all environment variable access using Pydantic BaseSettings.
No more scattered os.getenv() calls across the codebase.
"""
import os
from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Gemini AI
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"

    # Database
    db_path: str = os.path.join(
        os.path.dirname(__file__), "..", "..", "data", "netsage.sqlite"
    )

    # Server
    port: int = 3001
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Logging
    log_dir: str = os.path.join(
        os.path.dirname(__file__), "..", "..", "logs"
    )

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(__file__), "..", "..", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def resolved_db_path(self) -> str:
        return os.path.abspath(self.db_path)

    def resolved_log_dir(self) -> str:
        return os.path.abspath(self.log_dir)

    def is_gemini_configured(self) -> bool:
        return bool(
            self.gemini_api_key
            and len(self.gemini_api_key) > 20
            and not self.gemini_api_key.startswith("placeholder")
            and not self.gemini_api_key.startswith("your_api_key_here")
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
