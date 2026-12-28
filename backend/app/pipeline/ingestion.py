from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from app.models.contracts import SourceManifest, SourceTimeline
from app.providers.base import VideoAnalyzerProvider


def _probe_media(file_path: Path) -> tuple[float, int, int]:
    """Use ffprobe to inspect real video duration and resolution when available."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe or not file_path.exists() or file_path.stat().st_size < 1024:
        return 0.0, 1920, 1080
    try:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=width,height",
                "-of",
                "json",
                str(file_path),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
            check=False,
        )
        if proc.returncode != 0:
            return 0.0, 1920, 1080
        data = json.loads(proc.stdout.decode("utf-8"))
        duration = float(data.get("format", {}).get("duration", 0.0) or 0.0)
        width, height = 1920, 1080
        for stream in data.get("streams", []):
            if "width" in stream and "height" in stream:
                width = int(stream["width"])
                height = int(stream["height"])
                break
        return duration, width, height
    except Exception:
        return 0.0, 1920, 1080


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
            raise ValueError(
                f"Unsupported source format '{suffix}'. Supported: {sorted(self.SUPPORTED_EXTENSIONS)}"
            )

        size_bytes = file_path.stat().st_size if file_path.exists() else 0
        if not dry_run and not file_path.exists():
            raise FileNotFoundError(f"Source file not found: {file_path}")

        modality = "video"
        if suffix in {".mp3", ".wav"}:
            modality = "audio"
        elif suffix in {".txt", ".md"}:
            modality = "document"

        probed_dur, width, height = _probe_media(file_path)
        duration = probed_dur if probed_dur > 0 else (700.0 if dry_run else 0.0)

        return SourceManifest(
            source_id=source_id,
            filename=filename,
            file_path=str(file_path),
            modality=modality,
            duration_seconds=duration,
            width=width,
            height=height,
            size_bytes=size_bytes,
        )

    async def extract_timeline(self, manifest: SourceManifest) -> SourceTimeline:
        return await self.analyzer.analyze_video(manifest)
