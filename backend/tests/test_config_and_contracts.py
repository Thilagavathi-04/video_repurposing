from __future__ import annotations

from pathlib import Path
import pytest

from app.config import Settings
from app.pipeline.ingestion import IngestionLayer
from app.providers.dry_run import DryRunTwelveLabsAnalyzer


def test_settings_default_dry_run(dry_settings: Settings) -> None:
    assert dry_settings.dry_run is True
    assert dry_settings.twelvelabs_api_key == ""
    assert dry_settings.gemini_api_key == ""
    assert dry_settings.artifact_dir.exists()


def test_ingestion_rejects_unsupported_extension(tmp_path: Path) -> None:
    layer = IngestionLayer(DryRunTwelveLabsAnalyzer())
    with pytest.raises(ValueError, match="Unsupported source format"):
        layer.validate_and_create_manifest(
            source_id="SRC-001",
            filename="archive.zip",
            file_path=tmp_path / "archive.zip",
            dry_run=True,
        )
