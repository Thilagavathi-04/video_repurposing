from __future__ import annotations

from pathlib import Path

from app.models.contracts import SourceManifest, SourceTimeline
from app.providers.base import VideoAnalyzerProvider


class IngestionLayer:
    """Layer 1: Input validation, manifest creation, and TwelveLabs source understanding."""

    SUPPORTED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".mp3", ".wav", ".txt", ".md"}

    def __init__(self, analyzer: VideoAnalyzerProvider) -> None:
        self.analyzer = analyzer

    def validate_and_create_manifest(
        self,
        source_id: str,
        filename: str,
        file_path: Path,
        dry_run: bool = True,
    ) -> SourceManifest:
        suffix = Path(filename).suffix.lower() or ".mp4"
        if suffix not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported source format '{suffix}'. Supported: {sorted(self.SUPPORTED_EXTENSIONS)}")

        size_bytes = file_path.stat().st_size if file_path.exists() else 0
        if not dry_run and not file_path.exists():
            raise FileNotFoundError(f"Source file not found: {file_path}")

        modality = "video"
        if suffix in {".mp3", ".wav"}:
            modality = "audio"
        elif suffix in {".txt", ".md"}:
            modality = "document"

        return SourceManifest(
            source_id=source_id,
            filename=filename,
            file_path=str(file_path),
            modality=modality,
            duration_seconds=700.0 if dry_run else 0.0,
            width=1920,
            height=1080,
            size_bytes=size_bytes,
        )

    async def extract_timeline(self, manifest: SourceManifest) -> SourceTimeline:
        return await self.analyzer.analyze_video(manifest)
