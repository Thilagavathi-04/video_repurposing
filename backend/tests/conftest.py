from __future__ import annotations

from pathlib import Path
import pytest

from app.config import Settings
from app.pipeline.orchestrator import PipelineOrchestrator
from app.storage.artifacts import ArtifactStore
from app.storage.db import JobDatabase


@pytest.fixture
def dry_settings(tmp_path: Path) -> Settings:
    repo_root = Path(__file__).resolve().parents[2]
    settings = Settings(
        DRY_RUN=True,
        APP_ENV="test",
        DATA_DIR=tmp_path / "data",
        ARTIFACT_DIR=tmp_path / "data" / "artifacts",
        UPLOAD_DIR=tmp_path / "data" / "uploads",
        SQLITE_DB_PATH=tmp_path / "data" / "test.db",
        CONFIG_PATH=repo_root / "config" / "app.yaml",
        PROMPTS_PATH=repo_root / "config" / "prompts.yaml",
        TWELVELABS_API_KEY="",
        GEMINI_API_KEY="",
    )
    settings.ensure_directories()
    return settings


@pytest.fixture
def orchestrator(dry_settings: Settings) -> PipelineOrchestrator:
    db = JobDatabase(dry_settings.sqlite_db_path)
    artifacts = ArtifactStore(dry_settings.artifact_dir)
    return PipelineOrchestrator(settings=dry_settings, db=db, artifact_store=artifacts)
