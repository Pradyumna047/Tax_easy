from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> backend/
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    google_api_key: str = ""

    # gemini-2.5-flash is retired for new API keys ("no longer available to new users"),
    # so this pins the current Flash generation. Use "gemini-flash-latest" instead if you
    # would rather auto-follow future Flash releases than pin an exact version.
    gemini_model: str = "gemini-3.6-flash"
    embedding_model: str = "gemini-embedding-001"
    llm_temperature: float = 0.1

    data_dir: Path = BACKEND_DIR / "data"
    chroma_path: Path = BACKEND_DIR / "data" / "chroma"
    chroma_collection: str = "tax_knowledge_de"

    @field_validator("data_dir", "chroma_path", mode="after")
    @classmethod
    def _anchor_to_backend_dir(cls, value: Path) -> Path:
        # A relative path (e.g. from .env's "./data") must not depend on the
        # process's current working directory - anchor it to backend/ instead.
        if value.is_absolute():
            return value
        return (BACKEND_DIR / value).resolve()

    retrieval_top_k: int = 8

    # Collection of submitted user input for later analysis. Set ANALYTICS_ENABLED=false
    # to turn it off entirely (the app keeps working, nothing is written).
    analytics_enabled: bool = True

    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def raw_laws_dir(self) -> Path:
        return self.data_dir / "raw" / "laws"

    @property
    def raw_rulings_dir(self) -> Path:
        return self.data_dir / "raw" / "rulings"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def state_file(self) -> Path:
        return self.data_dir / "state.json"

    @property
    def analytics_db_path(self) -> Path:
        return self.data_dir / "analytics.sqlite3"

    @property
    def static_dir(self) -> Path:
        """Built frontend, served by this app in production so one service covers UI + API.

        The Docker build copies frontend/dist here; in local development it doesn't exist
        and the Vite dev server serves the UI instead.
        """
        return BACKEND_DIR / "static"


settings = Settings()
