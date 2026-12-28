from __future__ import annotations

import logging
import httpx

from app.config import Settings
from app.models.contracts import SourceManifest, SourceTimeline, TimelineSegment
from app.providers.base import VideoAnalyzerProvider
from app.providers.dry_run import DryRunTwelveLabsAnalyzer

logger = logging.getLogger(__name__)


class TwelveLabsVideoAnalyzer(VideoAnalyzerProvider):
    """TwelveLabs API v1.3 video understanding adapter with automatic dry-run support."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._dry_run = DryRunTwelveLabsAnalyzer()

    async def analyze_video(self, manifest: SourceManifest) -> SourceTimeline:
        if self.settings.dry_run or not self.settings.twelvelabs_api_key:
            logger.info("Using DryRunTwelveLabsAnalyzer for %s", manifest.source_id)
            return await self._dry_run.analyze_video(manifest)

        headers = {"x-api-key": self.settings.twelvelabs_api_key}
        base_url = self.settings.twelvelabs_base_url.rstrip("/")

        async with httpx.AsyncClient(timeout=120.0) as client:
            index_id = self.settings.twelvelabs_index_id
            if not index_id:
                resp = await client.post(
                    f"{base_url}/indexes",
                    headers=headers,
                    json={
                        "index_name": f"repurposing-{manifest.source_id}",
                        "models": [
                            {
                                "model_name": self.settings.twelvelabs_model_name,
                                "model_options": ["visual", "audio"],
                            }
                        ],
                    },
                )
                resp.raise_for_status()
                index_id = resp.json()["_id"]

            # Upload video task
            with open(manifest.file_path, "rb") as f:
                task_resp = await client.post(
                    f"{base_url}/tasks",
                    headers=headers,
                    data={"index_id": index_id},
                    files={"video_file": (manifest.filename, f, "video/mp4")},
                )
                task_resp.raise_for_status()
                video_id = task_resp.json()["video_id"]

            # Request structured chapters/highlights via /generate
            gen_resp = await client.post(
                f"{base_url}/generate",
                headers=headers,
                json={
                    "video_id": video_id,
                    "prompt": (
                        "Extract timestamped segments with speaker, transcript, "
                        "visual description, and key on-screen text."
                    ),
                },
            )
            gen_resp.raise_for_status()
            data = gen_resp.json()

        segment = TimelineSegment(
            segment_id=f"{manifest.source_id}-SEG-001",
            source_id=manifest.source_id,
            start_seconds=0.0,
            end_seconds=manifest.duration_seconds or 60.0,
            speaker="Speaker",
            transcript=data.get("data", ""),
            visual_description="Extracted via TwelveLabs Pegasus",
            confidence=0.9,
        )
        return SourceTimeline(
            source_id=manifest.source_id,
            duration_seconds=manifest.duration_seconds or 60.0,
            segments=[segment],
            global_summary=data.get("data", "")[:500],
            provider="twelvelabs",
        )
