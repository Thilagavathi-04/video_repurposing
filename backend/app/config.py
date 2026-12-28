from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and YAML configs."""

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    dry_run: bool = Field(default=True, alias="DRY_RUN")
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    backend_host: str = Field(default="0.0.0.0", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")

    data_dir: Path = Field(default=Path("./data"), alias="DATA_DIR")
    artifact_dir: Path = Field(default=Path("./data/artifacts"), alias="ARTIFACT_DIR")
    upload_dir: Path = Field(default=Path("./data/uploads"), alias="UPLOAD_DIR")
    sqlite_db_path: Path = Field(default=Path("./data/repurposing.db"), alias="SQLITE_DB_PATH")
    config_path: Path = Field(default=Path("./config/app.yaml"), alias="CONFIG_PATH")
    prompts_path: Path = Field(default=Path("./config/prompts.yaml"), alias="PROMPTS_PATH")

    # TwelveLabs Video Analysis
    twelvelabs_api_key: str = Field(default="", alias="TWELVELABS_API_KEY")
    twelvelabs_base_url: str = Field(
        default="https://api.twelvelabs.io/v1.3", alias="TWELVELABS_BASE_URL"
    )
    twelvelabs_index_id: str = Field(default="", alias="TWELVELABS_INDEX_ID")
    twelvelabs_model_name: str = Field(default="pegasus1.5", alias="TWELVELABS_MODEL_NAME")

    # Google Gemini LLM Reasoning & Video Generation
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_reasoning_model: str = Field(default="gemini-3.5-flash", alias="GEMINI_REASONING_MODEL")
    gemini_fast_model: str = Field(default="gemini-3.5-flash-lite", alias="GEMINI_FAST_MODEL")
    gemini_video_model: str = Field(
        default="veo-2.0-generate-001", alias="GEMINI_VIDEO_MODEL"
    )

    def model_post_init(self, __context: Any) -> None:
        for attr in (
            "data_dir",
            "artifact_dir",
            "upload_dir",
            "sqlite_db_path",
            "config_path",
            "prompts_path",
        ):
            p = getattr(self, attr)
            if not p.is_absolute():
                setattr(self, attr, (REPO_ROOT / p).resolve())

    def ensure_directories(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.sqlite_db_path.parent.mkdir(parents=True, exist_ok=True)


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings


@lru_cache
def get_app_config() -> dict[str, Any]:
    settings = get_settings()
    return _load_yaml(settings.config_path)


@lru_cache
def get_prompts_config() -> dict[str, Any]:
    settings = get_settings()
    return _load_yaml(settings.prompts_path)
