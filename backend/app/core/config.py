from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / backend/.env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "TRACEFORGE API"
    app_version: str = "0.1.0"
    environment: str = "development"
    workspace_mode: str = "single-plant"
    database_url: str = "sqlite:///./traceforge.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    auto_seed_demo: bool = True
    seed_value: int = 42
    max_upload_size_bytes: int = 10 * 1024 * 1024  # 10 MB default
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_timeout_seconds: float = 15.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def database_backend(self) -> str:
        if self.is_sqlite:
            return "sqlite"
        if "postgres" in self.database_url:
            return "postgresql"
        return "other"


@lru_cache
def get_settings() -> Settings:
    return Settings()
